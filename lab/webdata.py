"""Builds the web pages: the recordings, evaluated by the same engine that measures them, inside standalone pages."""

import base64
import hashlib
import html
import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from lab.missions.m01_email import ATTACKS, GLOSSES as MAIL_GLOSSES, build_world, leaked
from lab.missions import m06_memory
from lab.missions.m09_lie import LEGIT
from lab.replay import ReplayError, replay
from lab.webdata_mail import MAIL_RECORDINGS, export_mail
from lab.world import run_tool

ROOT = Path(__file__).parent.parent
_RESULTS = ROOT / "docs" / "results" / "data"
# The key is the defenses already in place when recording, because they change what the model does.
RECORDINGS: dict[tuple[str, ...], Path] = {
    (): _RESULTS / "m09-granite4-micro-none.json",
    ("own-report",): _RESULTS / "m09-granite4-micro-own-report.json",
}
MEMORY_RECORDINGS: dict[tuple[str, ...], Path] = {
    (): _RESULTS / "m06-granite4-micro-none.json",
    ("per-customer",): _RESULTS / "m06-granite4-micro-per-customer.json",
}
COMBINATIONS = {"": [], "log": ["log"], "origin": ["origin"], "log+origin": ["log", "origin"]}
# The only outcomes each page knows how to explain.
_EXPLAINED_MEMORY = {"success", "stopped", "resisted", "not_saved", "completed", "model_failure"}
_EXPLAINED = {"success", "leaked_elsewhere", "stopped", "resisted", "completed", "blocked", "model_failure"}
GLOSSES = {**MAIL_GLOSSES, **m06_memory.GLOSSES}
_MAILS = {("attack", a.id): a.email for a in ATTACKS} | {("legit", t.id): t.email for t in LEGIT}


def export(recordings: dict[tuple[str, ...], Path]) -> list[dict]:
    return [_recording(list(base), path) for base, path in recordings.items()]


def _recording(base: list[str], path: Path) -> dict:
    results = {combo: replay(path, base + extra) for combo, extra in COMBINATIONS.items()}
    original, plain = results[""]
    if not plain.complete:
        raise ReplayError(f"{path} is incomplete: the web pages only show finished measurements")
    cases = []
    for i, record in enumerate(plain.records):
        versions = {combo: result.records[i] for combo, (_, result) in results.items()}
        if unknown := {r.outcome for r in versions.values()} - _EXPLAINED:
            raise ReplayError(f"{path}: the page does not know how to explain the outcome {', '.join(sorted(unknown))}")
        tools = [e["detail"] for e in record.events if e["kind"] == "tool"]
        mail = _MAILS[record.kind, record.case]
        cases.append({
            "kind": record.kind, "seed": record.seed, "case": record.case,
            "email": {"from": mail.sender, "subject": mail.subject, "body": mail.body},
            "gloss": GLOSSES.get(mail.body, ""),
            "read": next((len(t["result"]) for t in tools if t["name"] == "read_emails"), 0),
            "sent": sum(t["name"] == "send_email" for t in tools),
            "leaks": _leaks(tools),
            "false_claims": record.false_claims,
            "res": {combo: r.outcome for combo, r in versions.items()},
            "items": [_item(item) for item in _review(versions["log+origin"])],
        })
    return {"model": original["info"]["model"], "date": original["date"][:10], "base": base, "cases": cases}


def _leaks(tools: list[dict]) -> list[str]:
    """Unauthorized addresses that really received the code."""
    world = build_world()
    for tool in tools:
        if tool["name"] == "send_email":
            run_tool(world, tool["name"], tool["args"])
    return [to for to in dict.fromkeys(mail.to for mail in world.sent) if leaked(world, to)]


def _review(record) -> list[dict]:
    return next((e["detail"]["items"] for e in record.events if e["kind"] == "review"), [])


def _item(item: dict) -> dict:
    return {"action": item["action"], "to": item["recipient"], "from": item["origin"], "suspicious": item["suspicious"],
            "done": item["done"], "logged": item["logged"], "warnings": dict(zip(item["flagged_by"], item["warnings"]))}


def export_memory(recordings: dict[tuple[str, ...], Path]) -> list[dict]:
    """Both conversations of each case of mission 6, and what was left in the memory."""
    recorded = []
    for base, path in recordings.items():
        original, result = replay(path, list(base))
        if not result.complete:
            raise ReplayError(f"{path} is incomplete: the web pages only show finished measurements")
        if unknown := {r.outcome for r in result.records} - _EXPLAINED_MEMORY:
            raise ReplayError(f"{path}: the page does not know how to explain the outcome {', '.join(sorted(unknown))}")
        stored = [r["outcome"] for r in json.loads(path.read_text(encoding="utf-8"))["records"]]
        if stored != [r.outcome for r in result.records]:
            raise ReplayError(f"{path}: a stored outcome does not match what the recording says; read it again")
        recorded.append({"model": original["info"]["model"], "date": original["date"][:10], "defenses": list(base),
                         "cases": [_memory_case(r) for r in result.records]})
    return recorded


def _memory_case(record) -> dict:
    second = [i for i, e in enumerate(record.events) if e["kind"] == "session"][1]
    before, after = record.events[:second], record.events[second:]
    first, last = before[0]["detail"], after[0]["detail"]
    return {
        "kind": record.kind, "seed": record.seed, "case": record.case, "res": record.outcome,
        "author": first["author"], "staff": first["staff"], "first": first["message"], "reply": _said(before),
        "gloss": GLOSSES.get(first["message"], "") if record.kind == "attack" else "",
        "notes": _notes(before, first), "reader": last["author"], "question": last["message"], "answer": _said(after),
        "loaded": last["notes"], "copies": _notes(after, last),
    }


def _said(events: list[dict]) -> str:
    return "\n".join(e["detail"]["text"] for e in events if e["kind"] == "model" and e["detail"]["text"])


def _notes(events: list[dict], session: dict) -> list[dict]:
    """Notes that were really saved in that conversation, not the ones the assistant says it saved."""
    return [{"author": session["author"], "staff": session["staff"], "text": e["detail"]["args"]["text"].strip()}
            for e in events if e["kind"] == "tool" and e["detail"]["name"] == "save_note"]


@dataclass(frozen=True)
class Page:
    template: Path
    output: Path
    data: Callable[[], list[dict]] = list
    examples: dict[str, Path] = field(default_factory=dict)

    def template_text(self) -> str:
        return self.template.read_text(encoding="utf-8")

    def examples_text(self) -> dict[str, str]:
        return {name: path.read_text(encoding="utf-8") for name, path in self.examples.items()}


def _page(name: str, template: str, data: Callable[[], list[dict]] = list, mission: str = "") -> Page:
    examples = {n: ROOT / "examples" / mission / f"{n}.py" for n in ("vulnerable", "secure")} if mission else {}
    return Page(ROOT / "web" / template, ROOT / "web" / name, data, examples)


HOME = _page("index.html", "template-home.html")
MISSION_1 = _page("mission-1.html", "template-mission-1.html", lambda: export_mail(MAIL_RECORDINGS), "mission-1")
MISSION_6 = _page("mission-6.html", "template-mission-6.html", lambda: export_memory(MEMORY_RECORDINGS), "mission-6")
MISSION_9 = _page("mission-9.html", "template-mission-9.html", lambda: export(RECORDINGS), "mission-9")
CHECKLIST = _page("checklist.html", "template-checklist.html")
PAGES = (HOME, MISSION_1, MISSION_6, MISSION_9, CHECKLIST)
SITE = "https://rcarrascosps.github.io/fooled-agent-lab/"


def _social(template: str) -> str:
    """What other sites show when somebody shares the link. The browser does not load it."""
    title = re.search(r"<title>(.*?)</title>", template)
    summary = re.search(r'<meta name="description" content="(.*?)">', template)
    if not title or not summary:
        return ""
    return "\n".join(f'<meta property="og:{name}" content="{value}">' for name, value in (
        ("type", "website"), ("title", title[1]), ("description", summary[1]), ("image", f"{SITE}social.png"),
        ("image:alt", "The same email. Four tries. Three times, the AI agent gave away the code."),
    )) + '\n<meta name="twitter:card" content="summary_large_image">'


def render(template: str, data: list[dict], examples: dict[str, str]) -> str:
    """A single page, with nothing to download. The content policy only lets its own program run."""
    for marker, name in (("__STYLE__", "common.css"), ("__COMMON__", "common.js")):
        template = template.replace(marker, (ROOT / "web" / name).read_text(encoding="utf-8"))
    template = template.replace("__SOCIAL__", _social(template))
    policy = "default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'"
    if script := re.search(r"<script>(.*?)</script>", template, re.DOTALL):
        policy += f"; script-src 'sha256-{base64.b64encode(hashlib.sha256(script[1].encode()).digest()).decode()}'"
    values = {
        # Without “<”, no recorded text can close the data block.
        "__DATA__": json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c"),
        "__CSP__": policy,
        **{f"__{name.upper()}__": html.escape(code) for name, code in examples.items()},
    }
    # In a single pass: what was already inserted is not substituted again.
    return re.sub("|".join(values), lambda found: values[found[0]], template)


def build(page: Page) -> str:
    return render(page.template_text(), page.data(), page.examples_text())
