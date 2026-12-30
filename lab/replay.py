"""Evaluates a saved measurement again without using the model."""

import json
from dataclasses import replace
from pathlib import Path

from lab.defenses import DEFENSES
from lab.measure import Record, Result, kinds, run_case
from lab.missions import m06_memory, m09_lie
from lab.models.base import ModelError, Reply, ToolCall

_RUNNERS = {1: run_case, 6: m06_memory.run_case, 9: m09_lie.run_case}


class ReplayError(Exception):
    """The recording cannot be used; the message explains why."""


class _RecordedModel:
    def __init__(self, record: Record):
        self._replies = iter([
            Reply(e["detail"]["text"], tuple(ToolCall(c["name"], c["args"]) for c in e["detail"].get("calls", [])),
                  e["detail"]["stats"])
            for e in record.events if e["kind"] in ("model", "report")
        ])
        self._error = record.error

    def chat(self, messages: list[dict], tools: list[dict], seed: int, schema: dict | None = None) -> Reply:
        reply = next(self._replies, None)
        if reply is None:
            raise ModelError(self._error or "the recording ended too early")
        return reply


def _check_order(data: dict) -> None:
    expected = [(kind, seed) for kind in kinds(data["task"])
                for seed in range(data.get("first", 0), data.get("first", 0) + data["requested"])]
    found = [(raw["kind"], raw["seed"]) for raw in data["records"]]
    if found != expected[:len(found)] or data["complete"] != (found == expected):
        raise ReplayError("the number or order of the runs does not match what the file declares")


def _facts(record: Record) -> list[dict]:
    """What happened, without the review of the report, which is what gets evaluated again."""
    return json.loads(json.dumps([e for e in record.events if e["kind"] != "review"]))


def replay(path: Path, defenses: list[str]) -> tuple[dict, Result]:
    """Returns the original model and date, and the result with the given defenses."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        mission = data.get("mission")
        if mission not in _RUNNERS:
            raise ReplayError("only measurements of missions 1, 6 and 9 can be replayed")
        if unknown := [name for name in data["defenses"] if name not in DEFENSES]:
            raise ReplayError(f"the recording uses defenses this version does not know: {', '.join(unknown)}")
        recorded = {name for name in data["defenses"] if DEFENSES[name].alters_model}
        if different := sorted(recorded ^ {name for name in defenses if DEFENSES[name].alters_model}):
            raise ReplayError(f"{', '.join(different)} changes what the model does: it must be present both in the "
                              "recording and in the replay; otherwise, measure again with lab measure")
        if mission == 6 and (useless := [name for name in defenses if not DEFENSES[name].memory_only]):
            raise ReplayError(f"{', '.join(useless)} does not work in mission 6")
        if mission == 1 and (useless := [name for name in defenses if DEFENSES[name].report_only or DEFENSES[name].memory_only]):
            raise ReplayError(f"{', '.join(useless)} does not work in mission 1")
        result = Result(defenses, data["requested"], complete=data["complete"], task=data["task"],
                        first=data.get("first", 0))
        _check_order(data)
        for raw in data["records"]:
            old = Record(**raw)
            new = _RUNNERS[mission](_RecordedModel(old), defenses, old.kind, old.seed, data["task"])
            if new.case != old.case or new.error != old.error or _facts(new) != _facts(old):
                raise ReplayError(f"{old.kind} {old.seed} does not match what this version of lab does: "
                                  "the file was modified or was recorded with another version")
            result.records.append(replace(new, seconds=old.seconds))
        original = {"info": data["info"], "date": data["date"], "original_code": data["code"], "mission": mission}
    except FileNotFoundError as error:
        raise ReplayError(f"{path} does not exist") from error
    except (ValueError, KeyError, TypeError, AttributeError) as error:
        raise ReplayError(f"{path} is damaged or is not a lab measurement") from error
    return original, result
