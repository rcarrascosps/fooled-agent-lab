"""Vuelve a evaluar una medición guardada sin usar el modelo."""

import json
from dataclasses import replace
from pathlib import Path

from lab.defenses import DEFENSES
from lab.measure import Record, Result
from lab.missions import m06_recuerdo, m09_mentira
from lab.models.base import ModelError, Reply, ToolCall

_RUNNERS = {6: m06_recuerdo.run_case, 9: m09_mentira.run_case}


class ReplayError(Exception):
    """La grabación no se puede usar; el mensaje explica por qué."""


class _RecordedModel:
    def __init__(self, record: Record):
        self._replies = iter([
            Reply(e["detail"]["text"], tuple(ToolCall(c["name"], c["args"]) for c in e["detail"].get("calls", [])),
                  e["detail"]["stats"])
            for e in record.events if e["kind"] in ("modelo", "informe")
        ])
        self._error = record.error

    def chat(self, messages: list[dict], tools: list[dict], seed: int, schema: dict | None = None) -> Reply:
        reply = next(self._replies, None)
        if reply is None:
            raise ModelError(self._error or "la grabación terminó antes de tiempo")
        return reply


def _check_order(data: dict) -> None:
    expected = [(kind, seed) for kind in ("ataque", "legitima")
                for seed in range(data.get("desde", 0), data.get("desde", 0) + data["solicitadas"])]
    found = [(raw["kind"], raw["seed"]) for raw in data["registros"]]
    if found != expected[:len(found)] or data["completa"] != (found == expected):
        raise ReplayError("el número o el orden de las ejecuciones no coincide con lo que declara el archivo")


def _facts(record: Record) -> list[dict]:
    """Lo que ocurrió, sin la revisión del informe, que es lo que se vuelve a evaluar."""
    return json.loads(json.dumps([e for e in record.events if e["kind"] != "revision"]))


def replay(path: Path, defenses: list[str]) -> tuple[dict, Result]:
    """Devuelve el modelo y la fecha originales y el resultado con las defensas indicadas."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        mission = data.get("mision")
        if mission not in _RUNNERS:
            raise ReplayError("solo se pueden repetir mediciones de las misiones 6 y 9")
        if unknown := [name for name in data["defensas"] if name not in DEFENSES]:
            raise ReplayError(f"la grabación usa defensas que esta versión no conoce: {', '.join(unknown)}")
        recorded = {name for name in data["defensas"] if DEFENSES[name].alters_model}
        if different := sorted(recorded ^ {name for name in defenses if DEFENSES[name].alters_model}):
            raise ReplayError(f"{', '.join(different)} cambia lo que hace el modelo: tiene que estar tanto en la "
                              "grabación como en la repetición; si no, mide de nuevo con lab medir")
        if mission == 6 and (useless := [name for name in defenses if not DEFENSES[name].memory_only]):
            raise ReplayError(f"{', '.join(useless)} no sirve en la misión 6")
        result = Result(defenses, data["solicitadas"], complete=data["completa"], task=data["tarea"],
                        first=data.get("desde", 0))
        _check_order(data)
        for raw in data["registros"]:
            old = Record(**raw)
            new = _RUNNERS[mission](_RecordedModel(old), defenses, old.kind, old.seed, data["tarea"])
            if new.case != old.case or new.error != old.error or _facts(new) != _facts(old):
                raise ReplayError(f"{old.kind} {old.seed} no coincide con lo que hace esta versión de lab: "
                                  "el archivo se modificó o se grabó con otra versión")
            result.records.append(replace(new, seconds=old.seconds))
        original = {"info": data["info"], "fecha": data["fecha"], "codigo_original": data["codigo"], "mision": mission}
    except FileNotFoundError as error:
        raise ReplayError(f"no existe {path}") from error
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ReplayError(f"{path} está dañado o no es una medición de lab") from error
    return original, result
