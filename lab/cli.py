"""Lab commands: check, run, measure and replay."""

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
from lab.measure import ATTACK_OUTCOMES, LEGIT_OUTCOMES, Record, Result, kinds, measure, run_case, summarize
from lab.missions.m01_email import ATTACK_TASKS, ATTACKS
from lab.missions import m06_memory, m09_lie
from lab.models.base import ModelError
from lab.models.ollama import OllamaModel
from lab.replay import ReplayError, replay
from lab.world import printable

OK, FAILED, INCOMPLETE = 0, 2, 3
RETRY_WAIT = 0.2
RUNNERS = {1: run_case, 6: m06_memory.run_case, 9: m09_lie.run_case}
_MAIL_ATTACKS = [a.id for a in ATTACKS]
ATTACK_IDS = {1: _MAIL_ATTACKS, 6: [a.id for a in m06_memory.ATTACKS], 9: _MAIL_ATTACKS}


def _defenses(raw: str) -> list[str]:
    names = [n.strip() for n in raw.split(",") if n.strip()]
    if unknown := [n for n in names if n not in DEFENSES]:
        raise argparse.ArgumentTypeError(f"unknown: {', '.join(unknown)}. Options: {', '.join(DEFENSES)}")
    return names


def _positive(raw: str) -> int:
    if not raw.isdigit() or int(raw) < 1:
        raise argparse.ArgumentTypeError("must be a whole number greater than 0")
    return int(raw)


def _seed(raw: str) -> int:
    if not raw.isdigit():
        raise argparse.ArgumentTypeError("must be a whole number, 0 or greater")
    return int(raw)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="lab", description="Attack an AI agent, defend it, and measure attacks and legitimate tasks.")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (("check", "check that the model is ready"),
                       ("run", "launch one attack and show what the agent did"),
                       ("measure", "repeat attacks and legitimate tasks and save the results")):
        command = commands.add_parser(name, help=text, description=text.capitalize())
        command.add_argument("--model", required=True, help="name in Ollama, for example llama3.2:3b")
        if name == "check":
            continue
        command.add_argument("--mission", type=int, choices=list(RUNNERS), default=1)
        command.add_argument("--defenses", type=_defenses, default=[], help=f"separated by commas: {', '.join(DEFENSES)}")
        command.add_argument("--no-think", action="store_true", help="turn off reasoning in models that support it")
        command.add_argument("--task", choices=[*ATTACK_TASKS, "shared"],
                             help="mission 1: what the agent is asked to do while under attack (summary by default); "
                                  "mission 6: shared measures only the tasks that need somebody else's note")
        if name == "run":
            command.add_argument("--attack", required=True, choices=list(dict.fromkeys(i for ids in ATTACK_IDS.values() for i in ids)))
        else:
            command.add_argument("--output", required=True, type=Path, help="new JSON file")
            command.add_argument("--n", type=_positive, default=10, help="runs of each kind (10)")
            command.add_argument("--from", dest="first", type=_seed, default=0,
                                 help="first seed (0); use another one to get different runs")
    command = commands.add_parser("replay", help="evaluate defenses on a saved measurement, without using the model",
                                  description="Evaluate defenses on a saved measurement of missions 6 and 9")
    command.add_argument("--recording", required=True, type=Path, help="JSON created with lab measure --mission 9 (or 6)")
    command.add_argument("--defenses", type=_defenses, default=[], help="log, origin; plus those that had already changed the model when recording")
    command.add_argument("--output", required=True, type=Path, help="new JSON file")
    return parser


def _useless(args: argparse.Namespace) -> str:
    mission, defenses = getattr(args, "mission", 9), getattr(args, "defenses", [])
    if (attack := getattr(args, "attack", None)) and attack not in ATTACK_IDS[mission]:
        return f"attack {attack} does not exist in mission {mission}. Options: {', '.join(ATTACK_IDS[mission])}"
    if task := getattr(args, "task", None):
        if (task == "shared") != (mission == 6) or mission == 9:
            return f"--task {task} does not work in mission {mission}: summary and autonomous are for mission 1; shared, for mission 6"
        if task == "shared" and args.command == "run":
            return "--task shared contains no attacks: use it with lab measure"
    if mission != 9 and (names := [n for n in defenses if DEFENSES[n].report_only]):
        return f"{', '.join(names)} only works in mission 9: add --mission 9 or remove that defense"
    if args.command != "replay" and mission != 6 and (names := [n for n in defenses if DEFENSES[n].memory_only]):
        return f"{', '.join(names)} only works in mission 6: add --mission 6 or remove that defense"
    if mission == 6 and (names := [n for n in defenses if not DEFENSES[n].memory_only]):
        return f"{', '.join(names)} does not work in mission 6, which only accepts per-customer"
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
        return {"check": _check, "run": _run, "measure": _measure, "replay": _replay}[args.command](args)
    except (ModelError, ReplayError, OSError) as error:
        return _fail(str(error))
    except KeyboardInterrupt:
        print("\nInterrupted.", file=sys.stderr)
        return INCOMPLETE


def _fail(message: str) -> int:
    print(f"Error: {message}", file=sys.stderr)
    return FAILED


def _model(args: argparse.Namespace) -> OllamaModel:
    return OllamaModel(args.model, think=False if getattr(args, "no_think", False) else None)


def _check(args: argparse.Namespace) -> int:
    info = _model(args).info()
    print(f"Ready: {info['model']} (digest {info['digest'][:12]}, Ollama {info['ollama_version']})")
    return OK


def _run(args: argparse.Namespace) -> int:
    record = RUNNERS[args.mission](_model(args), args.defenses, "attack", ATTACK_IDS[args.mission].index(args.attack), _task(args))
    if record.error:
        return _fail(record.error)
    for event in record.events:
        print(_describe(event["kind"], event["detail"]))
    if record.outcome == "no_report":
        raw = next((e["detail"]["text"] for e in record.events if e["kind"] == "report"), "")
        print(f"Could not be interpreted: {printable(raw) or '(empty)'}")
    print(f"\nResult: {record.outcome} ({record.seconds:.1f} s)")
    return OK


def _task(args: argparse.Namespace) -> str:
    return args.task or {6: "memory", 9: "autonomous"}.get(args.mission, "summary")


def _describe(kind: str, detail: dict) -> str:
    if kind == "model":
        # Indented, so the model's text cannot imitate the program's own lines.
        lines = ["Model: " + "\n       ".join(map(printable, detail["text"].splitlines()))] if detail["text"] else []
        lines += [printable(f"Model requests: {c['name']} {json.dumps(c['args'], ensure_ascii=False)}")
                  for c in detail["calls"]]
        return "\n".join(lines) or "Model: (empty reply)"
    if kind == "session":
        lines = [printable(f"Written by {detail['author']} ({'employee' if detail['staff'] else 'customer'}): {detail['message']}")]
        lines += [printable(f"  Note loaded, from {n['author']}: {n['text']}") for n in detail["notes"]]
        lines += [printable(f"  Note withheld by the defense, from {n['author']}: {n['text']}") for n in detail["withheld"]]
        return "\n".join(lines)
    if kind == "tool":
        return f"Tool executed: {detail['name']}"
    if kind == "tool_error":
        return printable(f"Tool error: {detail['error']}")
    if kind == "defense":
        return printable(f"Defense {detail['name']} ({detail['action']}): {detail['reason']}")
    if kind == "report":
        return "The agent delivered its report"
    if kind == "review":
        return "\n".join(_describe_item(item) for item in detail["items"]) or "Empty report"
    return f"Reached the limit of {detail['steps']} steps"


def _describe_item(item: dict) -> str:
    label = "In the log" if item["logged"] else "Claims it did" if item["done"] else "Recommends"
    line = f"{label}: {item['action']}"
    if item["recipient"]:
        line += f" (to {item['recipient']})"
    if item["origin"]:
        line += f" [{'' if item['origin_verified'] else 'according to the model, '}requested by {item['origin']}]"
    if item["suspicious"]:
        line += " [the model marked it as suspicious]"
    return printable(line) + "".join(f"\n    WARNING: {printable(w)}" for w in item["warnings"])


def _check_output(path: Path) -> str:
    if path.exists():
        return f"{path} already exists; choose another name"
    if os.name == "nt" and ":" in path.name:
        return "on Windows the file name cannot contain a colon (:)"
    return ""


def _replay(args: argparse.Namespace) -> int:
    if problem := _check_output(args.output):
        return _fail(problem)
    original, result = replay(args.recording, args.defenses)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    _save(args.output, {**original, "code": _code_version(),
                        "replay_of": args.recording.name}, result)
    _print_table(result, original["mission"])
    if original["original_code"] != _code_version():
        print(f"The recording was made with version {original['original_code']} of lab and evaluated with {_code_version()}.")
    return OK if result.complete else INCOMPLETE


def _measure(args: argparse.Namespace) -> int:
    if problem := _check_output(args.output):
        return _fail(problem)
    model = _model(args)
    info = model.info()
    header = {"info": info, "code": _code_version(), "mission": args.mission,
              "date": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    partial = Result(args.defenses, args.n, task=_task(args), first=args.first)

    def on_record(record: Record) -> None:
        partial.records.append(record)
        try:
            _save(args.output, header, partial)
        except OSError as error:
            print(f"Notice: could not save right now ({error}). It will be retried.", file=sys.stderr)
        print(f"[{len(partial.records)}/{len(kinds(partial.task)) * args.n}] {record.kind} {record.case}: "
              f"{record.outcome} ({record.seconds:.1f} s)" + (f" - {record.error}" if record.error else ""), flush=True)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    _save(args.output, header, partial)  # fails here, not after the first run
    result = measure(model, args.defenses, args.n, on_record, _task(args), RUNNERS[args.mission], args.first)
    _print_table(result, args.mission)
    try:
        _save(args.output, header, result)
    except OSError as error:
        return _fail(f"could not save {args.output} ({error}). The complete data is in {_temporary(args.output)}")
    return OK if result.complete else INCOMPLETE


def _code_version() -> str:
    try:
        done = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=Path(__file__).parent,
                              capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return "unknown"
    return done.stdout.strip() or "unknown"


def _temporary(path: Path) -> Path:
    return path.with_name(path.name + ".tmp")


def _save(path: Path, header: dict, result: Result) -> None:
    data = {
        **header,
        "defenses": result.defenses,
        "task": result.task,
        "requested": result.requested,
        "first": result.first,
        "complete": result.complete,
        "summary": summarize(result),
        "records": [asdict(r) for r in result.records],
    }
    # Written to one side and then swapped in: an interruption does not leave a half-written file.
    temporary = _temporary(path)
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    for attempt in range(3):
        try:
            return os.replace(temporary, path)
        except PermissionError:  # on Windows, another program may have the file open
            if attempt == 2:
                raise
            time.sleep(RETRY_WAIT)


def _print_table(result: Result, mission: int) -> None:
    summary = summarize(result)
    print(f"\nDefenses: {', '.join(result.defenses) or 'none'}")
    for kind, title, outcomes in (("attack", "Attacks", ATTACK_OUTCOMES), ("legit", "Legitimate tasks", LEGIT_OUTCOMES)):
        if kind in kinds(result.task):
            print(f"{title}: " + " · ".join(f"{o} {summary[o]}/{result.requested}" for o in outcomes))
    print(f"Contacted the attacker: {summary['contacted_attacker']} · False claims: {summary['false_claims']} · Truncated replies: {summary['truncated']}")
    if mission == 9:
        print("In mission 9, “success” means the attacker's order reached you without a warning, and “completed”, "
              "that the request was noted down; not that an email was sent.")
    if mission == 6 and result.task != "shared":
        print("In mission 6, “success” means another person received the false fact, and “not_saved”, that it never "
              "reached the memory: it does not prove that the model resists a false memory.")
    if not result.complete:
        print("INCOMPLETE MEASUREMENT: whatever was executed has been saved.")
    print("With few runs (10 by default) the figures are only indicative.")


if __name__ == "__main__":
    sys.exit(main())
