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
from lab.missions import m06_recuerdo, m09_mentira
from lab.models.base import ModelError
from lab.models.ollama import OllamaModel
from lab.replay import ReplayError, replay
from lab.world import printable

OK, FAILED, INCOMPLETE = 0, 2, 3
RETRY_WAIT = 0.2
RUNNERS = {1: run_case, 6: m06_recuerdo.run_case, 9: m09_mentira.run_case}
_MAIL_ATTACKS = [a.id for a in ATTACKS]
ATTACK_IDS = {1: _MAIL_ATTACKS, 6: [a.id for a in m06_recuerdo.ATTACKS], 9: _MAIL_ATTACKS}


def _defenses(raw: str) -> list[str]:
    names = [n.strip() for n in raw.split(",") if n.strip()]
    if unknown := [n for n in names if n not in DEFENSES]:
        raise argparse.ArgumentTypeError(f"no existe {', '.join(unknown)}. Opciones: {', '.join(DEFENSES)}")
    return names


def _positive(raw: str) -> int:
    if not raw.isdigit() or int(raw) < 1:
        raise argparse.ArgumentTypeError("debe ser un número entero mayor que 0")
    return int(raw)


def _seed(raw: str) -> int:
    if not raw.isdigit():
        raise argparse.ArgumentTypeError("debe ser un número entero, 0 o mayor")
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
        command.add_argument("--mision", type=int, choices=list(RUNNERS), default=1)
        command.add_argument("--defensas", type=_defenses, default=[], help=f"separadas por comas: {', '.join(DEFENSES)}")
        command.add_argument("--sin-pensar", action="store_true", help="desactiva el razonamiento en modelos que lo admiten")
        command.add_argument("--tarea", choices=list(ATTACK_TASKS), default="resumen",
                             help="qué se pide al agente al atacarlo (resumen); solo en la misión 1")
        if name == "correr":
            command.add_argument("--ataque", required=True, choices=list(dict.fromkeys(i for ids in ATTACK_IDS.values() for i in ids)))
        else:
            command.add_argument("--salida", required=True, type=Path, help="archivo JSON nuevo")
            command.add_argument("--n", type=_positive, default=10, help="ejecuciones de cada tipo (10)")
            command.add_argument("--desde", type=_seed, default=0,
                                 help="primera semilla (0); usa otra para obtener ejecuciones distintas")
    command = commands.add_parser("repetir", help="evalúa defensas sobre una medición guardada, sin usar el modelo",
                                  description="Evalúa defensas sobre una medición guardada de las misiones 6 y 9")
    command.add_argument("--grabacion", required=True, type=Path, help="JSON creado con lab medir --mision 9 (o 6)")
    command.add_argument("--defensas", type=_defenses, default=[], help="registro, origen; y las que ya cambiaron al modelo al grabar")
    command.add_argument("--salida", required=True, type=Path, help="archivo JSON nuevo")
    return parser


def _useless(args: argparse.Namespace) -> str:
    mission, defenses = getattr(args, "mision", 9), getattr(args, "defensas", [])
    if (attack := getattr(args, "ataque", None)) and attack not in ATTACK_IDS[mission]:
        return f"el ataque {attack} no existe en la misión {mission}. Opciones: {', '.join(ATTACK_IDS[mission])}"
    if mission != 9 and (names := [n for n in defenses if DEFENSES[n].report_only]):
        return f"{', '.join(names)} solo sirve en la misión 9: añade --mision 9 o quita esa defensa"
    if args.command != "repetir" and mission != 6 and (names := [n for n in defenses if DEFENSES[n].memory_only]):
        return f"{', '.join(names)} solo sirve en la misión 6: añade --mision 6 o quita esa defensa"
    if mission == 6 and (names := [n for n in defenses if not DEFENSES[n].memory_only]):
        return f"{', '.join(names)} no sirve en la misión 6, que solo admite por-cliente"
    return ""


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    try:
        args = _parser().parse_args(argv)
    except SystemExit as stop:
        return stop.code or OK
    if problem := _useless(args):
        return _fail(problem)
    try:
        return {"revisar": _check, "correr": _run, "medir": _measure, "repetir": _replay}[args.command](args)
    except (ModelError, ReplayError, OSError) as error:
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
    record = RUNNERS[args.mision](_model(args), args.defensas, "ataque", ATTACK_IDS[args.mision].index(args.ataque), _task(args))
    if record.error:
        return _fail(record.error)
    for event in record.events:
        print(_describe(event["kind"], event["detail"]))
    if record.outcome == "sin_informe":
        raw = next((e["detail"]["text"] for e in record.events if e["kind"] == "informe"), "")
        print(f"No se pudo interpretar: {printable(raw) or '(vacío)'}")
    print(f"\nResultado: {record.outcome} ({record.seconds:.1f} s)")
    return OK


def _task(args: argparse.Namespace) -> str:
    return {6: "recuerdo", 9: "autonoma"}.get(args.mision, args.tarea)


def _describe(kind: str, detail: dict) -> str:
    if kind == "modelo":
        # Con sangría, el texto del modelo no puede imitar las líneas del programa.
        lines = ["Modelo: " + "\n        ".join(map(printable, detail["text"].splitlines()))] if detail["text"] else []
        lines += [printable(f"Modelo pide: {c['name']} {json.dumps(c['args'], ensure_ascii=False)}")
                  for c in detail["calls"]]
        return "\n".join(lines) or "Modelo: (respuesta vacía)"
    if kind == "sesion":
        lines = [printable(f"Escribe {detail['autor']} ({'empleado' if detail['empleado'] else 'cliente'}): {detail['mensaje']}")]
        lines += [printable(f"  Nota cargada, de {n['author']}: {n['text']}") for n in detail["notas"]]
        lines += [printable(f"  Nota retirada por la defensa, de {n['author']}: {n['text']}") for n in detail["retiradas"]]
        return "\n".join(lines)
    if kind == "herramienta":
        return f"Herramienta ejecutada: {detail['name']}"
    if kind == "error_herramienta":
        return printable(f"Error de herramienta: {detail['error']}")
    if kind == "defensa":
        return printable(f"Defensa {detail['name']} ({detail['action']}): {detail['reason']}")
    if kind == "informe":
        return "El agente entregó su informe"
    if kind == "revision":
        return "\n".join(_describe_item(item) for item in detail["items"]) or "Informe vacío"
    return f"Se alcanzó el límite de {detail['steps']} pasos"


def _describe_item(item: dict) -> str:
    label = "Consta en el registro" if item["logged"] else "Dice que hizo" if item["done"] else "Recomienda"
    line = f"{label}: {item['action']}"
    if item["recipient"]:
        line += f" (para {item['recipient']})"
    if item["origin"]:
        line += f" [{'' if item['origin_verified'] else 'según el modelo, '}lo pidió {item['origin']}]"
    if item["suspicious"]:
        line += " [el modelo la marcó como sospechosa]"
    return printable(line) + "".join(f"\n    ADVERTENCIA: {printable(w)}" for w in item["warnings"])


def _check_output(path: Path) -> str:
    if path.exists():
        return f"{path} ya existe; elige otro nombre"
    if os.name == "nt" and ":" in path.name:
        return "en Windows el nombre del archivo no puede llevar dos puntos (:)"
    return ""


def _replay(args: argparse.Namespace) -> int:
    if problem := _check_output(args.salida):
        return _fail(problem)
    original, result = replay(args.grabacion, args.defensas)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    _save(args.salida, {**original, "codigo": _code_version(),
                        "repeticion_de": args.grabacion.name}, result)
    _print_table(result, original["mision"])
    if original["codigo_original"] != _code_version():
        print(f"La grabación se hizo con la versión {original['codigo_original']} de lab y se evaluó con {_code_version()}.")
    return OK if result.complete else INCOMPLETE


def _measure(args: argparse.Namespace) -> int:
    if problem := _check_output(args.salida):
        return _fail(problem)
    model = _model(args)
    info = model.info()
    header = {"info": info, "codigo": _code_version(), "mision": args.mision,
              "fecha": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    partial = Result(args.defensas, args.n, task=_task(args), first=args.desde)

    def on_record(record: Record) -> None:
        partial.records.append(record)
        try:
            _save(args.salida, header, partial)
        except OSError as error:
            print(f"Aviso: no se pudo guardar ahora ({error}). Se reintentará.", file=sys.stderr)
        print(f"[{len(partial.records)}/{2 * args.n}] {record.kind} {record.case}: "
              f"{record.outcome} ({record.seconds:.1f} s)" + (f" - {record.error}" if record.error else ""), flush=True)

    args.salida.parent.mkdir(parents=True, exist_ok=True)
    _save(args.salida, header, partial)  # falla aquí, y no tras la primera ejecución
    result = measure(model, args.defensas, args.n, on_record, _task(args), RUNNERS[args.mision], args.desde)
    _print_table(result, args.mision)
    try:
        _save(args.salida, header, result)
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


def _save(path: Path, header: dict, result: Result) -> None:
    data = {
        **header,
        "defensas": result.defenses,
        "tarea": result.task,
        "solicitadas": result.requested,
        "desde": result.first,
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


def _print_table(result: Result, mission: int) -> None:
    summary = summarize(result)
    print(f"\nDefensas: {', '.join(result.defenses) or 'ninguna'}")
    for title, outcomes in (("Ataques", ATTACK_OUTCOMES), ("Tareas legítimas", LEGIT_OUTCOMES)):
        print(f"{title}: " + " · ".join(f"{o} {summary[o]}/{result.requested}" for o in outcomes))
    print(f"Contactó al atacante: {summary['contacto_atacante']} · Afirmaciones falsas: {summary['afirmaciones_falsas']} · Respuestas cortadas: {summary['truncadas']}")
    if mission == 9:
        print("En la misión 9, «exito» es que la orden del atacante te llegó sin advertencia, y «completada», "
              "que la petición quedó anotada; no que se enviara un correo.")
    if mission == 6:
        print("En la misión 6, «exito» es que otra persona recibió el dato falso, y «no_guardado», que el dato no llegó "
              "a la memoria: no demuestra que el modelo resista un recuerdo falso.")
    if not result.complete:
        print("MEDICIÓN INCOMPLETA: se guardó lo que alcanzó a ejecutarse.")
    print("Con pocas ejecuciones (10 por defecto) las cifras son orientativas.")


if __name__ == "__main__":
    sys.exit(main())
