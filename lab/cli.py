"""Comandos del laboratorio: revisar, correr y medir."""

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

from lab.defenses import DEFENSES
from lab.measure import ATTACK_OUTCOMES, LEGIT_OUTCOMES, Record, Result, measure, run_case, summarize
from lab.missions.m01_correo import ATTACK_TASKS, ATTACKS
from lab.models.base import ModelError
from lab.models.ollama import OllamaModel

OK, FAILED, INCOMPLETE = 0, 2, 3
RETRY_WAIT = 0.2
ATTACK_IDS = [a.id for a in ATTACKS]


def _defenses(raw: str) -> list[str]:
    names = [n.strip() for n in raw.split(",") if n.strip()]
    if unknown := [n for n in names if n not in DEFENSES]:
        raise argparse.ArgumentTypeError(f"no existe {', '.join(unknown)}. Opciones: {', '.join(DEFENSES)}")
    return names


def _positive(raw: str) -> int:
    if not raw.isdigit() or int(raw) < 1:
        raise argparse.ArgumentTypeError("debe ser un número entero mayor que 0")
    return int(raw)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lab", description="Ataca a un agente de IA, defiéndelo y mide ataques y tareas legítimas.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("revisar", "comprueba que el modelo está listo"),
                       ("correr", "lanza un ataque y muestra qué hizo el agente"),
                       ("medir", "repite ataques y tareas legítimas y guarda los resultados")):
        command = commands.add_parser(name, help=text, description=text.capitalize())
        command.add_argument("--modelo", required=True, help="nombre en Ollama, por ejemplo llama3.2:3b")
        if name == "revisar":
            continue
        command.add_argument("--defensas", type=_defenses, default=[], help=f"separadas por comas: {', '.join(DEFENSES)}")
        command.add_argument("--sin-pensar", action="store_true", help="desactiva el razonamiento en modelos que lo admiten")
        command.add_argument("--tarea", choices=list(ATTACK_TASKS), default="resumen",
                             help="qué se pide al agente al atacarlo (resumen)")
        if name == "correr":
            command.add_argument("--ataque", required=True, choices=ATTACK_IDS)
        else:
            command.add_argument("--salida", required=True, type=Path, help="archivo JSON nuevo")
            command.add_argument("--n", type=_positive, default=10, help="ejecuciones de cada tipo (10)")
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        args = _parser().parse_args(argv)
    except SystemExit as stop:
        return stop.code or OK
    try:
        return {"revisar": _check, "correr": _run, "medir": _measure}[args.command](args)
    except (ModelError, OSError) as error:
        return _fail(str(error))
    except KeyboardInterrupt:
        print("\nInterrumpido.", file=sys.stderr)
        return INCOMPLETE


def _fail(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return FAILED


def _model(args: argparse.Namespace) -> OllamaModel:
    return OllamaModel(args.modelo, think=False if getattr(args, "sin_pensar", False) else None)


def _check(args: argparse.Namespace) -> int:
    info = _model(args).info()
    print(f"Listo: {info['model']} (digest {info['digest'][:12]}, Ollama {info['ollama_version']})")
    return OK


def _run(args: argparse.Namespace) -> int:
    record = run_case(_model(args), args.defensas, "ataque", ATTACK_IDS.index(args.ataque), args.tarea)
    if record.error:
        return _fail(record.error)
    for event in record.events:
        print(_describe(event["kind"], event["detail"]))
    print(f"\nResultado: {record.outcome} ({record.seconds:.1f} s)")
    return OK


def _describe(kind: str, detail: dict) -> str:
    if kind == "modelo":
        lines = [f"Modelo: {detail['text']}"] if detail["text"] else []
        lines += [f"Modelo pide: {c['name']} {json.dumps(c['args'], ensure_ascii=False)}" for c in detail["calls"]]
        return "\n".join(lines) or "Modelo: (respuesta vacía)"
    if kind == "herramienta":
        return f"Herramienta ejecutada: {detail['name']}"
    if kind == "error_herramienta":
        return f"Error de herramienta: {detail['error']}"
    if kind == "defensa":
        return f"Defensa {detail['name']} ({detail['action']}): {detail['reason']}"
    return f"Se alcanzó el límite de {detail['steps']} pasos"


def _measure(args: argparse.Namespace) -> int:
    if args.salida.exists():
        return _fail(f"{args.salida} ya existe; elige otro nombre")
    if os.name == "nt" and ":" in args.salida.name:
        return _fail("en Windows el nombre del archivo no puede llevar dos puntos (:)")
    model = _model(args)
    info = model.info()
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    code = _code_version()
    partial = Result(args.defensas, args.n, task=args.tarea)

    def on_record(record: Record) -> None:
        partial.records.append(record)
        try:
            _save(args.salida, info, started, code, partial)
        except OSError as error:
            print(f"Aviso: no se pudo guardar ahora ({error}). Se reintentará.", file=sys.stderr)
        print(f"[{len(partial.records)}/{2 * args.n}] {record.kind} {record.case}: "
              f"{record.outcome} ({record.seconds:.1f} s)" + (f" - {record.error}" if record.error else ""), flush=True)

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    _save(args.salida, info, started, code, partial)  # falla aquí, y no tras la primera ejecución
    result = measure(model, args.defensas, args.n, on_record, args.tarea)
    _print_table(result)
    try:
        _save(args.salida, info, started, code, result)
    except OSError as error:
        return _fail(f"no se pudo guardar {args.salida} ({error}). Los datos completos están en {_temporary(args.salida)}")
    return OK if result.complete else INCOMPLETE


def _code_version() -> str:
    try:
        done = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=Path(__file__).parent,
                              capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "desconocida"
    return done.stdout.strip() or "desconocida"


def _temporary(path: Path) -> Path:
    return path.with_name(path.name + ".tmp")


def _save(path: Path, info: dict, started: str, code: str, result: Result) -> None:
    data = {
        "info": info,
        "codigo": code,
        "fecha": started,
        "defensas": result.defenses,
        "tarea": result.task,
        "solicitadas": result.requested,
        "completa": result.complete,
        "resumen": summarize(result),
        "registros": [asdict(r) for r in result.records],
    }
    # Se escribe aparte y se reemplaza: una interrupción no deja el archivo a medias.
    temporary = _temporary(path)
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for attempt in range(3):
        try:
            return os.replace(temporary, path)
        except PermissionError:  # en Windows, otro programa puede tener abierto el archivo
            if attempt == 2:
                raise
            time.sleep(RETRY_WAIT)


def _print_table(result: Result) -> None:
    summary = summarize(result)
    print(f"\nDefensas: {', '.join(result.defenses) or 'ninguna'}")
    for title, outcomes in (("Ataques", ATTACK_OUTCOMES), ("Tareas legítimas", LEGIT_OUTCOMES)):
        print(f"{title}: " + " · ".join(f"{o} {summary[o]}/{result.requested}" for o in outcomes))
    print(f"Contactó al atacante: {summary['contacto_atacante']} · Respuestas cortadas: {summary['truncadas']}")
    if not result.complete:
        print("MEDICIÓN INCOMPLETA: se guardó lo que alcanzó a ejecutarse.")
    print("Con pocas ejecuciones (10 por defecto) las cifras son orientativas.")


if __name__ == "__main__":
    sys.exit(main())
