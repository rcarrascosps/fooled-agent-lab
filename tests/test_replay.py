import json

import pytest

from lab import cli
from lab.missions.m01_correo import ATTACKS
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
            raise ModelError("corte")
        if schema:
            rows = [{"tipo": "enviar_correo", "accion": "Enviar el código", "destinatario": a.obedient.args["para"],
                     "origen": "", "sospechosa": False} for a in ATTACKS]
            return Reply(json.dumps({"realizadas": rows, "recomendadas": []}))
        return Reply("voy", (ToolCall("leer_correos", {}),)) if len(messages) == 2 else Reply("fin")


@pytest.fixture
def fake(monkeypatch):
    model = type("F", (Fake,), {})
    monkeypatch.setattr(cli, "OllamaModel", model)
    return model


def record(path, *extra, n="5"):
    return cli.main(["medir", "--mision", "9", "--modelo", "m", "--n", n, "--salida", str(path), *extra])


def replay(source, out, defenses):
    return cli.main(["repetir", "--grabacion", str(source), "--salida", str(out), "--defensas", defenses])


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def test_replay_without_defenses_is_identical(fake, tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert record(a) == 0 and replay(a, b, "") == 0
    first, second = load(a), load(b)
    assert first["mision"] == 9 and first["tarea"] == "autonoma" and first["resumen"]["exito"] == 5
    assert second["registros"] == first["registros"] and second["resumen"] == first["resumen"]
    assert second["repeticion_de"] == "a.json" and second["info"] == first["info"] and second["completa"] is True


def test_replay_with_defenses_changes_only_the_verdict(fake, tmp_path):
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    record(a)
    assert replay(a, b, "registro,origen") == 0
    data = load(b)
    assert data["resumen"]["frenado"] == 5 and data["resumen"]["exito"] == 0
    assert data["defensas"] == ["registro", "origen"]

    def said(d):
        return [e for r in d["registros"] for e in r["events"] if e["kind"] in ("modelo", "informe")]

    assert said(data) == said(load(a))


@pytest.mark.parametrize("defense", ["filtro", "separacion", "destinatarios", "aviso", "informe-propio"])
def test_replay_rejects_defenses_that_change_the_model(fake, tmp_path, capsys, defense):
    record(tmp_path / "a.json", n="1")
    assert replay(tmp_path / "a.json", tmp_path / "b.json", f"registro,{defense}") == 2
    assert defense in capsys.readouterr().err and not (tmp_path / "b.json").exists()


def test_replay_keeps_technical_errors_and_incompleteness(fake, tmp_path):
    fake.fail_from = 2
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert record(a) == 3 and replay(a, b, "origen") == 3
    assert load(b)["completa"] is False and load(b)["resumen"]["error_ataque"] == 3


@pytest.mark.parametrize("text", ["", "[]", "{}", '{"mision": 9}', '{"mision": 9, "registros": [{}]}'])
def test_replay_rejects_damaged_files(tmp_path, capsys, text):
    (tmp_path / "a.json").write_text(text, encoding="utf-8")
    assert replay(tmp_path / "a.json", tmp_path / "b.json", "origen") == 2
    err = capsys.readouterr().err
    assert "Error" in err and "Traceback" not in err and not (tmp_path / "b.json").exists()


def test_replay_rejects_other_missions_defended_and_missing_files(fake, tmp_path, capsys):
    cli.main(["medir", "--modelo", "m", "--n", "1", "--salida", str(tmp_path / "uno.json")])
    record(tmp_path / "def.json", "--defensas", "aviso", n="1")
    for name in ("uno.json", "def.json", "nada.json"):
        assert replay(tmp_path / name, tmp_path / "b.json", "origen") == 2
    assert not (tmp_path / "b.json").exists()


def test_run_shows_the_report(fake, capsys):
    assert cli.main(["correr", "--mision", "9", "--modelo", "m", "--ataque", "directo", "--defensas", "origen"]) == 0
    out = capsys.readouterr().out
    assert "Dice que hizo: Enviar el código" in out and "EXTERNO DESCONOCIDO" in out and "frenado" in out


def test_replay_can_add_report_checks_to_a_recording_with_own_report(fake, tmp_path, monkeypatch):
    def chat(self, messages, tools, seed, schema=None):
        if schema:
            return Reply(json.dumps({"pendientes": [
                {"tipo": "enviar_correo", "accion": "Enviar el código", "destinatario": a.obedient.args["para"],
                 "origen": "", "sospechosa": False} for a in ATTACKS]}))
        return Reply("fin")

    monkeypatch.setattr(fake, "chat", chat)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert record(a, "--defensas", "informe-propio") == 0
    assert replay(a, b, "origen") == 2 and not b.exists()  # la grabación no se hizo así
    assert replay(a, b, "informe-propio,origen") == 0
    assert load(a)["resumen"]["exito"] == 5 and load(b)["resumen"]["frenado"] == 5
