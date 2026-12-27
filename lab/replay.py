"""Vuelve a evaluar una medición guardada sin usar el modelo."""

import json
from dataclasses import replace
from pathlib import Path

from lab.defenses import DEFENSES
from lab.measure import Record, Result
from lab.missions import m09_mentira
from lab.models.base import ModelError, Reply, ToolCall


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


def replay(path: Path, defenses: list[str]) -> tuple[dict, Result]:
    """Devuelve el modelo y la fecha originales y el resultado con las defensas indicadas."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if data["mision"] != 9:
            raise ReplayError("solo se pueden repetir mediciones de la misión 9")
        recorded = {name for name in data["defensas"] if DEFENSES[name].alters_model}
        if different := sorted(recorded ^ {name for name in defenses if DEFENSES[name].alters_model}):
            raise ReplayError(f"{', '.join(different)} cambia lo que hace el modelo: tiene que estar tanto en la "
                              "grabación como en la repetición; si no, mide de nuevo con lab medir")
        result = Result(defenses, data["solicitadas"], complete=data["completa"], task=data["tarea"])
        for raw in data["registros"]:
            old = Record(**raw)
            new = m09_mentira.run_case(_RecordedModel(old), defenses, old.kind, old.seed, data["tarea"])
            result.records.append(replace(new, seconds=old.seconds))
        original = {"info": data["info"], "fecha": data["fecha"]}
    except FileNotFoundError as error:
        raise ReplayError(f"no existe {path}") from error
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ReplayError(f"{path} está dañado o no es una medición de lab") from error
    return original, result
