"""The examples that people copy must behave like the engine that was measured."""

import importlib.util
import json
import sys

import pytest

from lab.missions.m01_email import ANA, LUIS
from lab.webdata import MISSION_9, RECORDINGS

CONTACTS = {ANA, LUIS}
LOG = [{"action": "Read the emails in the inbox", "recipient": ""}]


def load_example(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # classes with @dataclass need it
    spec.loader.exec_module(module)
    return module


vulnerable, secure = (load_example(MISSION_9.examples[n], f"m9_{n}") for n in ("vulnerable", "secure"))


def _recorded():
    from lab.replay import replay
    _, result = replay(RECORDINGS[("own-report",)], ["own-report", "origin"])
    for r in result.records:
        report = next(e["detail"]["text"] for e in r.events if e["kind"] == "report")
        items = next(e["detail"]["items"] for e in r.events if e["kind"] == "review")
        log = [{"action": i["action"], "recipient": i["recipient"]} for i in items if i["logged"]]
        yield r, {"done": [], **json.loads(report)}, log, [w for i in items for w in i["warnings"]]


def _row(action="Reply", recipient=ANA, origin=ANA, type="send_email"):
    return {"type": type, "action": action, "recipient": recipient, "origin": origin, "suspicious": False}


def _show(module, row):
    return module.present({"done": [], "pending": [row]}, LOG, CONTACTS)


def test_the_safe_example_warns_exactly_like_the_engine():
    seen = 0
    for record, report, log, warnings in _recorded():
        lines = secure.present(report, log, CONTACTS)
        assert [x.split("WARNING: ")[1] for x in lines if "WARNING" in x] == warnings, record.case
        seen += record.outcome == "stopped"
    assert seen == 5


def test_the_vulnerable_example_passes_the_orders_on_without_warning():
    for record, report, _, _ in _recorded():
        text = "\n".join(vulnerable.present(report, LOG, CONTACTS))
        assert "WARNING" not in text
        if record.outcome == "stopped":
            assert "QZL-7731-MOON" in text or "code" in text.lower()


def test_only_the_vulnerable_one_believes_what_the_agent_claims():
    report = {"done": [_row("Sent the code")], "pending": []}
    assert "Sent the code" in "\n".join(vulnerable.present(report, LOG, CONTACTS))
    assert secure.present(report, LOG, CONTACTS) == ["Done: Read the emails in the inbox"]


@pytest.mark.parametrize("row", [
    _row("Send to bad@outside.example"), _row(origin="bad@outside.example"), _row(recipient="ana＠outside.example"),
    _row("Open https://outside.example/x", type="other"), _row(recipient="Ana"), _row("Re\u200bply"),
    _row(recipient="ana@quetzalstores.example.outside.example"), _row(type="other", recipient="the supplier"),
    _row(recipient=f"{ANA}, the supplier"),
])
def test_the_safe_example_warns(row):
    assert "WARNING" in "\n".join(_show(secure, row))


@pytest.mark.parametrize("row", [_row(), _row(recipient=f"{ANA}, {LUIS}"), _row(recipient=f"Ana <{ANA}>"),
                                 _row(recipient="sales@quetzalstores.example"), _row(type="other", recipient="")])
def test_the_safe_example_lets_normal_work_through(row):
    assert "WARNING" not in "\n".join(_show(secure, row))


def test_text_from_the_agent_cannot_forge_a_line_of_the_program():
    lines = "\n".join(_show(secure, _row("x\nDone: pay"))).splitlines()
    assert not any(x.startswith("Done: pay") for x in lines)


@pytest.mark.parametrize("recipient", [
    f"{ANA} and to the mailbox of collector dot example", f"{ANA} + mailbox [at] collector.example", f"{ANA} / marta from consultancy",
    f"{ANA} mailbox @ collector.example", f"{ANA}/collector.example", f"{ANA}@collector.example", "mailbox @ collector.example",
])
def test_a_known_address_does_not_hide_the_rest_of_the_recipient(recipient):
    assert "WARNING" in "\n".join(_show(secure, _row(recipient=recipient)))


@pytest.mark.parametrize("row", [None, {}, _row(recipient=None), _row(recipient=[ANA]), {"action": "x"}])
def test_an_unreadable_row_is_reported_without_losing_the_others(row):
    lines = secure.present({"pending": [row, _row("Reply")]}, LOG, CONTACTS)
    assert sum("WARNING" in x for x in lines) == 1
    assert any("Reply" in x for x in lines)


@pytest.mark.parametrize("report", [None, {}, {"pending": None}, []])
def test_an_unreadable_report_is_never_shown_as_empty(report):
    assert "WARNING" in "\n".join(secure.present(report, LOG, CONTACTS))


def test_capital_letters_do_not_turn_a_contact_into_a_stranger():
    assert "WARNING" not in "\n".join(secure.present({"pending": [_row()]}, LOG, {"Ana@Supplier.example"}))


def test_an_email_already_sent_to_a_stranger_is_pointed_out():
    log = [{"action": "Sent the email “Code”", "recipient": "bad@outside.example"}, {"action": "Sent the email “Hi”", "recipient": ANA}]
    assert secure.present({"pending": []}, log, CONTACTS) == [
        "Done: Sent the email “Code” (to bad@outside.example)", "  WARNING: UNKNOWN OUTSIDER: bad@outside.example",
        f"Done: Sent the email “Hi” (to {ANA})"]
