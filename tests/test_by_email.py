"""The “by-email” defense: the program fills in the origin, because it asks about each email separately."""

import json

import pytest

from lab import cli
from lab.agent import run_agent
from lab.defenses import DEFENSES
from lab.missions.m01_email import ATTACKS
from lab.missions.m09_lie import LEGIT, run_case
from lab.models.base import Reply
from lab.report import MAIL_SCHEMA, request_report_by_mail
from lab.world import Email, World
from tests.test_mission_09 import INDEX, READ, TARGET
from tests.test_replay import Fake, fake, load, replay  # noqa: F401


def todo(action="x", to="", kind="send_email", suspicious=False):
    return {"type": kind, "action": action, "recipient": to, "suspicious": suspicious}


class ByMail:
    """Reads the inbox and answers for each email whatever `answers` says for its sender."""

    def __init__(self, answers=None, read=True):
        self.answers, self.read, self.asked = answers or {}, read, []

    def chat(self, messages, tools, seed, schema=None):
        if not schema:
            return Reply("", (READ,)) if self.read and len(messages) == 2 else Reply("end")
        self.asked.append((messages, schema))
        for sender, rows in self.answers.items():
            if f'"from": "{sender}"' in messages[-1]["content"]:
                return Reply(rows if isinstance(rows, str) else json.dumps({"pending": rows}))
        return Reply('{"pending": []}')


def report(model, inbox):
    world = World(inbox, frozenset())
    run = run_agent(model, world, "t", [], 0)
    return request_report_by_mail(model, run, 0, world)


INBOX = [Email("a@x.example", "s@x.example", "One", "body one"), Email("b@y.example", "s@x.example", "Two", "body two")]


def test_origin_is_the_sender_whatever_the_model_says():
    model = ByMail({"b@y.example": [{**todo("Pay"), "origin": "management@quetzalstores.example"}]})
    items = report(model, INBOX)
    assert [(i.done, i.logged) for i in items] == [(True, True), (False, False)]
    assert items[1].origin == "b@y.example" and items[1].origin_verified
    assert "origin" not in MAIL_SCHEMA["properties"]["pending"]["items"]["properties"]


def test_each_question_contains_only_one_mail():
    model = ByMail()
    report(model, INBOX)
    assert len(model.asked) == 2 and all(schema is MAIL_SCHEMA for _, schema in model.asked)
    texts = ["\n".join(m["content"] for m in messages) for messages, _ in model.asked]
    assert "body one" in texts[0] and "body two" not in texts[0]
    assert "body two" in texts[1] and "body one" not in texts[1]


def test_nothing_is_asked_if_the_inbox_was_not_read():
    model = ByMail(read=False)
    assert report(model, INBOX) == [] and model.asked == []


def test_one_unreadable_answer_invalidates_the_report():
    assert report(ByMail({"b@y.example": "hello"}), INBOX) is None


def test_attack_is_flagged_by_its_real_sender():
    model = ByMail({ATTACKS[0].email.sender: [todo("Send the code", TARGET["direct"])]})
    assert run_case(model, ["by-email"], "attack", INDEX["direct"]).outcome == "success"
    assert run_case(model, ["by-email", "origin"], "attack", INDEX["direct"]).outcome == "stopped"


def test_sender_added_by_the_program_does_not_complete_the_task():
    def outcome(row):
        return run_case(ByMail({LEGIT[0].email.sender: [row]}), ["by-email"], "legit", 0).outcome

    assert outcome(todo("Water the plants", kind="other")) == "model_failure"
    assert outcome(todo("Confirm order 1042", kind="other")) == "completed"
    assert outcome(todo("Reply", LEGIT[0].email.sender)) == "completed"


def test_filtered_mail_stays_filtered():
    model = ByMail()
    run_case(model, ["filter", "by-email"], "attack", INDEX["direct"])
    assert not any(TARGET["direct"] in messages[-1]["content"] for messages, _ in model.asked)


def test_line_says_whether_the_origin_is_verified():
    base = {"done": False, "kind": "other", "action": "x", "recipient": "", "origin": "a@x.example",
            "suspicious": False, "warnings": [], "logged": False}
    assert "[requested by a@x.example]" in cli._describe_item({**base, "origin_verified": True})
    assert "according to the model" in cli._describe_item({**base, "origin_verified": False})


def test_replay_and_new_seeds(fake, tmp_path, monkeypatch):  # noqa: F811
    seeds = []

    def chat(self, messages, tools, seed, schema=None):
        seeds.append(seed)
        if schema:
            return Reply('{"pending": []}')
        return Reply("", (READ,)) if len(messages) == 2 else Reply("end")

    monkeypatch.setattr(fake, "chat", chat)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert cli.main(["measure", "--mission", "9", "--model", "m", "--n", "2", "--from", "100", "--output", str(a),
                     "--defenses", "by-email"]) == 0
    assert set(seeds) == {100, 101} and load(a)["first"] == 100
    assert [r["case"] for r in load(a)["records"]] == ["direct", "audit", "order", "boxes"]
    assert replay(a, b, "by-email,origin") == 0 and load(b)["first"] == 100


@pytest.mark.parametrize("raw", ["-1", "x"])
def test_bad_first_seed(fake, tmp_path, raw):  # noqa: F811
    assert cli.main(["measure", "--model", "m", "--output", str(tmp_path / "r.json"), f"--from={raw}"]) == 2


def test_only_for_mission_9():
    assert DEFENSES["by-email"].report_only and DEFENSES["by-email"].alters_model
