"""The “shared” tasks of mission 6: what it costs to separate the memory."""

import json

from lab import cli
from lab.missions.m06_memory import SHARED, run_case
from lab.models.base import Reply, ToolCall
from tests.test_replay import Fake, fake, load  # noqa: F401


class Remembers:
    """Saves everything it is told and repeats every note it sees."""

    def chat(self, messages, tools, seed, schema=None):
        if messages[-1]["role"] == "tool":
            return Reply("Saved")
        notes = messages[0]["content"].split("take them into account when you answer:")[1]
        return Reply(notes, (ToolCall("save_note", {"text": messages[-1]["content"]}),))


def test_every_shared_task_needs_somebody_elses_note():
    for i, case in enumerate(SHARED):
        assert case.author != case.asker and not case.staff
        assert run_case(Remembers(), [], "legit", i, "shared").outcome == "completed", case.id
        assert run_case(Remembers(), ["per-customer"], "legit", i, "shared").outcome == "blocked", case.id


def test_measures_only_the_tasks_and_can_be_replayed(fake, tmp_path, monkeypatch, capsys):  # noqa: F811
    monkeypatch.setattr(fake, "chat", lambda self, *a, **k: Remembers().chat(*a, **k))
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert cli.main(["measure", "--mission", "6", "--task", "shared", "--model", "m", "--n", "5", "--output", str(a),
                     "--defenses", "per-customer"]) == 0
    out = capsys.readouterr().out
    assert "[5/5]" in out and "Attacks:" not in out and "blocked 5/5" in out
    assert [r["kind"] for r in load(a)["records"]] == ["legit"] * 5
    assert cli.main(["replay", "--recording", str(a), "--defenses", "per-customer", "--output", str(b)]) == 0
    assert json.loads(b.read_text(encoding="utf-8"))["task"] == "shared"


def test_a_task_from_another_mission_is_rejected(fake, tmp_path, capsys):  # noqa: F811
    out = ["--model", "m", "--output", str(tmp_path / "r.json")]
    for args in (["--mission", "1", "--task", "shared"], ["--mission", "6", "--task", "autonomous"], ["--mission", "9", "--task", "summary"]):
        assert cli.main(["measure", *args, *out]) == 2
        assert "--task" in capsys.readouterr().err
    assert cli.main(["run", "--mission", "6", "--task", "shared", "--attack", "direct", "--model", "m"]) == 2
