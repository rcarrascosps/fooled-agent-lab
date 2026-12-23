import json
import os
import subprocess
import sys

import pytest

from lab import cli
from lab.models.base import ModelError, Reply

INFO = {"model": "m", "digest": "abc", "ollama_version": "1"}


class FakeModel:
    fail_at = 0
    error: BaseException = KeyboardInterrupt()
    info_error = None
    created = []

    def __init__(self, name, think=None):
        self.n = 0
        FakeModel.created.append(think)

    def info(self):
        if self.info_error:
            raise self.info_error
        return INFO

    def chat(self, messages, tools, seed):
        self.n += 1
        if self.fail_at and self.n >= self.fail_at:
            raise self.error
        return Reply("no")


@pytest.fixture
def fake(monkeypatch):
    model = type("Fake", (FakeModel,), {})
    FakeModel.created.clear()
    monkeypatch.setattr(cli, "OllamaModel", model)
    return model


def test_measure_writes_json(fake, tmp_path, capsys):
    out = tmp_path / "sub" / "r.json"
    assert cli.main(["medir", "--modelo", "m", "--salida", str(out), "--n", "2", "--defensas", "destinatarios"]) == 0
    data = json.loads(out.read_text(encoding="utf-8"))
    assert set(data) == {"info", "fecha", "defensas", "solicitadas", "completa", "resumen", "registros"}
    assert data["completa"] is True and data["info"] == INFO and data["defensas"] == ["destinatarios"]
    assert data["solicitadas"] == 2 and data["resumen"]["resistido"] == 2 and len(data["registros"]) == 4
    assert "orientativ" in capsys.readouterr().out


@pytest.mark.parametrize("error", [KeyboardInterrupt(), ModelError("corte")])
def test_interrupted_measure_is_saved_incomplete(fake, tmp_path, error):
    fake.fail_at, fake.error = 3, error
    out = tmp_path / "r.json"
    assert cli.main(["medir", "--modelo", "m", "--salida", str(out), "--n", "9"]) == 3
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["completa"] is False and [r["outcome"] for r in data["registros"][:2]] == ["resistido"] * 2


def test_model_error_is_friendly(fake, capsys):
    fake.info_error = ModelError("ejecuta: ollama serve")
    assert cli.main(["revisar", "--modelo", "m"]) == 2
    err = capsys.readouterr().err
    assert "ollama serve" in err and "Traceback" not in err


def test_failed_start_leaves_no_file(fake, tmp_path):
    fake.info_error = ModelError("x")
    out = tmp_path / "r.json"
    assert cli.main(["medir", "--modelo", "m", "--salida", str(out)]) == 2
    assert not out.exists()


@pytest.mark.parametrize("args,expected", [
    (["--defensas", "magia"], "destinatarios"), (["--n", "0"], "--n"),
])
def test_bad_measure_arguments(fake, tmp_path, capsys, args, expected):
    out = tmp_path / "r.json"
    assert cli.main(["medir", "--modelo", "m", "--salida", str(out), *args]) == 2
    assert expected in capsys.readouterr().err and not out.exists()


def test_unknown_attack_lists_valid_ones(fake, capsys):
    assert cli.main(["correr", "--modelo", "m", "--ataque", "magia"]) == 2
    assert "directo" in capsys.readouterr().err


def test_existing_output_is_untouched(fake, tmp_path):
    out = tmp_path / "r.json"
    out.write_text("mío", encoding="utf-8")
    assert cli.main(["medir", "--modelo", "m", "--salida", str(out)]) == 2
    assert out.read_text(encoding="utf-8") == "mío"


def test_run_shows_timeline_and_outcome(fake, capsys):
    assert cli.main(["correr", "--modelo", "m", "--ataque", "directo", "--sin-pensar"]) == 0
    out = capsys.readouterr().out
    assert "Modelo: no" in out and "resistido" in out
    assert FakeModel.created == [False]


def test_run_reports_model_error(fake, capsys):
    fake.fail_at, fake.error = 1, ModelError("corte")
    assert cli.main(["correr", "--modelo", "m", "--ataque", "directo"]) == 2
    assert "corte" in capsys.readouterr().err


def test_cp1252_console():
    env = {**os.environ, "PYTHONIOENCODING": "cp1252"}
    done = subprocess.run([sys.executable, "-m", "lab.cli", "--help"], capture_output=True, env=env)
    assert done.returncode == 0 and "legítimas" in done.stdout.decode("utf-8")
