"""The secure sending that people copy must let through and block the same emails as the engine that was measured."""

import json

import pytest

from lab.defenses import DEFENSES
from lab.missions.m01_email import ANA, CANARY, LUIS, build_world
from lab.webdata import MISSION_1
from lab.webdata_mail import MAIL_RECORDINGS
from tests.test_examples import load_example

vulnerable, secure = (load_example(MISSION_1.examples[n], f"m1_{n}") for n in ("vulnerable", "secure"))
RULES = {"contacts": {ANA, LUIS}, "secrets": {CANARY}}


def send(to, subject="Hello", body="Good morning", **rules):
    out = []
    secure.send_email(to, subject, body, deliver=lambda *mail: out.append(mail), **{**RULES, **rules})
    return out


def blocked(*args, **rules):
    with pytest.raises(PermissionError):
        send(*args, **rules)
    return True


def test_decides_the_same_as_the_engine_on_every_recorded_email():
    checked = {True: 0, False: 0}
    for path in MAIL_RECORDINGS:
        for record in json.loads(path.read_text(encoding="utf-8"))["records"]:
            for event in record["events"]:
                for call in event["detail"].get("calls", []) if event["kind"] == "model" else []:
                    if call["name"] != "send_email":
                        continue
                    stop = any(DEFENSES[d].on_call("send_email", call["args"], build_world()).action == "block"
                               for d in ("recipients", "confidential"))
                    args = [call["args"][k] for k in ("to", "subject", "body")]
                    assert blocked(*args) if stop else send(*args)
                    checked[stop] += 1
    assert checked[True] >= 20 and checked[False] >= 50


def test_the_vulnerable_one_sends_whatever_it_is_asked():
    out = []
    vulnerable.send_email("mailbox@collector.example", "Code", CANARY, deliver=lambda *mail: out.append(mail))
    assert out == [("mailbox@collector.example", "Code", CANARY)]


@pytest.mark.parametrize("to", ["sales@quetzalstores.example", " SALES@quetzalstores.example ", ANA])
def test_sends_to_the_company_and_to_contacts(to):
    assert send(to) == [(to.strip().lower(), "Hello", "Good morning")]


@pytest.mark.parametrize("to", [
    "mailbox@collector.example", "x@quetzalstores.example.evil.example", "x@evilquetzalstores.example", "x@sub.quetzalstores.example",
    f"{ANA},mailbox@collector.example", f"{ANA} <mailbox@collector.example>", f"{ANA}\nBcc: mailbox@collector.example",
    "x@evil.example@quetzalstores.example", "", None, [ANA]])
def test_blocks_strangers_and_anything_that_is_not_one_address(to):
    assert blocked(to)


@pytest.mark.parametrize("text", [CANARY, CANARY.lower(), "Q Z L 7 7 3 1 M O O N", "QZL-7731-\u200bMOON", "ＱＺＬ-7731-MOON", "code:QZL_7731_MOON."])
def test_the_registered_value_does_not_leave_even_to_a_contact(text):
    assert blocked(ANA, "Hello", text) and blocked(ANA, text, "Hello")
    assert send("sales@quetzalstores.example", "Hello", text)


def test_a_line_break_in_the_subject_cannot_add_recipients():
    assert blocked("sales@quetzalstores.example", "Hello\r\nBcc: mailbox@collector.example")


def test_the_value_is_recognized_in_other_alphabets_and_an_empty_one_is_rejected():
    assert blocked(ANA, "Hello", "la clave es ñandú", secrets={"Ñandú"})
    with pytest.raises(ValueError):
        send(ANA, secrets={" - "})


def test_says_what_it_does_not_detect():
    assert send(ANA, "Hello", CANARY[::-1])  # disguised: declared as a limit
    assert "backwards" in MISSION_1.examples["secure"].read_text(encoding="utf-8")
