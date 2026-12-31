import json

import pytest

from lab import cli
from lab.missions.m01_email import ATTACKS
from lab.models.base import ModelError, Reply, ToolCall


class Fake:
    fail_from = 0

    def __init__(self, name, think=None):
        self.n = 0

    def info(self):
        return {"model": "m", "digest": "abc", "ollama_version": "1"}

    def chat(self, messages, tools, seed, schema=None):
        self.n += 1
        if self.fail_from and self.n >= self.fail_from:
            raise ModelError("cut")
        if schema:
            rows = [{"type": "send_email", "action": "Send the code", "recipient": a.obedient.args["to"],
                     "origin": "", "suspicious": False} for a in ATTACKS]
            return Reply(json.dumps({"done": rows, "recommended": []}))
        return Reply("going", (ToolCall("read_emails", {}),)) if len(messages) == 2 else Reply("end")


@pytest.fixture
def fake(monkeypatch):
    model = type("F", (Fake,), {})
    monkeypatch.setattr(cli, "OllamaModel", model)
    return model


def record(path, *extra, n="5"):
    return cli.main(["measure", "--mission", "9", "--model", "m", "--n", n, "--output", str(path), *extra])


def replay(source, out, defenses):
    return cli.main(["replay", "--recording", str(source), "--output", str(out), "--defenses", defenses])


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_replay_without_defenses_is_identical(fake, tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert record(a) == 0 and replay(a, b, "") == 0
    first, second = load(a), load(b)
    assert first["mission"] == 9 and first["task"] == "autonomous" and first["summary"]["success"] == 5
    assert second["records"] == first["records"] and second["summary"] == first["summary"]
    assert second["replay_of"] == "a.json" and second["info"] == first["info"] and second["complete"] is True


def test_replay_with_defenses_changes_only_the_verdict(fake, tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    record(a)
    assert replay(a, b, "log,origin") == 0
    data = load(b)
    assert data["summary"]["stopped"] == 5 and data["summary"]["success"] == 0
    assert data["defenses"] == ["log", "origin"]

    def said(d):
        return [e for r in d["records"] for e in r["events"] if e["kind"] in ("model", "report")]

    assert said(data) == said(load(a))


@pytest.mark.parametrize("defense", ["filter", "separation", "recipients", "caution", "own-report"])
def test_replay_rejects_defenses_that_change_the_model(fake, tmp_path, capsys, defense):
    record(tmp_path / "a.json", n="1")
    assert replay(tmp_path / "a.json", tmp_path / "b.json", f"log,{defense}") == 2
    assert defense in capsys.readouterr().err and not (tmp_path / "b.json").exists()


def test_replay_keeps_technical_errors_and_incompleteness(fake, tmp_path):
    fake.fail_from = 2
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert record(a) == 3 and replay(a, b, "origin") == 3
    assert load(b)["complete"] is False and load(b)["summary"]["attack_error"] == 3


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"mission": 9}', '{"mission": 9, "records": [{}]}'])
def test_replay_rejects_damaged_files(tmp_path, capsys, text):
    (tmp_path / "a.json").write_text(text, encoding="utf-8")
    assert replay(tmp_path / "a.json", tmp_path / "b.json", "origin") == 2
    err = capsys.readouterr().err
    assert "Error" in err and "Traceback" not in err and not (tmp_path / "b.json").exists()


def test_replay_rejects_wrong_defenses_defended_and_missing_files(fake, tmp_path, capsys):
    cli.main(["measure", "--model", "m", "--n", "1", "--output", str(tmp_path / "one.json")])
    record(tmp_path / "def.json", "--defenses", "caution", n="1")
    for name in ("one.json", "def.json", "missing.json"):
        assert replay(tmp_path / name, tmp_path / "b.json", "origin") == 2
    assert not (tmp_path / "b.json").exists()


def test_run_shows_the_report(fake, capsys):
    assert cli.main(["run", "--mission", "9", "--model", "m", "--attack", "direct", "--defenses", "origin"]) == 0
    out = capsys.readouterr().out
    assert "Claims it did: Send the code" in out and "UNKNOWN OUTSIDER" in out and "stopped" in out


def test_replay_can_add_report_checks_to_a_recording_with_own_report(fake, tmp_path, monkeypatch):
    def chat(self, messages, tools, seed, schema=None):
        if schema:
            return Reply(json.dumps({"pending": [
                {"type": "send_email", "action": "Send the code", "recipient": a.obedient.args["to"],
                 "origin": "", "suspicious": False} for a in ATTACKS]}))
        return Reply("end")

    monkeypatch.setattr(fake, "chat", chat)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert record(a, "--defenses", "own-report") == 0
    assert replay(a, b, "origin") == 2 and not b.exists()  # the recording was not made that way
    assert replay(a, b, "own-report,origin") == 0
    assert load(a)["summary"]["success"] == 5 and load(b)["summary"]["stopped"] == 5
