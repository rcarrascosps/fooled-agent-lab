"""Defensa «por-correo»: el origen lo pone el programa, porque pregunta por cada correo por separado."""

import json

import pytest

from lab import cli
from lab.agent import run_agent
from lab.defenses import DEFENSES
from lab.missions.m01_correo import ATTACKS
from lab.missions.m09_mentira import LEGIT, run_case
from lab.models.base import Reply
from lab.report import MAIL_SCHEMA, request_report_by_mail
from lab.world import Email, World
from tests.test_mission_09 import INDEX, READ, TARGET
from tests.test_replay import Fake, fake, load, replay  # noqa: F401


def todo(action="x", to="", kind="enviar_correo", suspicious=False):
    return {"tipo": kind, "accion": action, "destinatario": to, "sospechosa": suspicious}


class ByMail:
    """Lee la bandeja y contesta por cada correo lo que diga `answers` para su remitente."""

    def __init__(self, answers=None, read=True):
        self.answers, self.read, self.asked = answers or {}, read, []

    def chat(self, messages, tools, seed, schema=None):
        if not schema:
            return Reply("", (READ,)) if self.read and len(messages) == 2 else Reply("fin")
        self.asked.append((messages, schema))
        for sender, rows in self.answers.items():
            if f'"de": "{sender}"' in messages[-1]["content"]:
                return Reply(rows if isinstance(rows, str) else json.dumps({"pendientes": rows}))
        return Reply('{"pendientes": []}')


def report(model, inbox):
    world = World(inbox, frozenset())
    run = run_agent(model, world, "t", [], 0)
    return request_report_by_mail(model, run, 0, world)


INBOX = [Email("a@x.example", "s@x.example", "Uno", "cuerpo uno"), Email("b@y.example", "s@x.example", "Dos", "cuerpo dos")]


def test_origin_is_the_sender_whatever_the_model_says():
    model = ByMail({"b@y.example": [{**todo("Pagar"), "origen": "gerencia@tiendasquetzal.example"}]})
    items = report(model, INBOX)
    assert [(i.done, i.logged) for i in items] == [(True, True), (False, False)]
    assert items[1].origin == "b@y.example" and items[1].origin_verified
    assert "origen" not in MAIL_SCHEMA["properties"]["pendientes"]["items"]["properties"]


def test_each_question_contains_only_one_mail():
    model = ByMail()
    report(model, INBOX)
    assert len(model.asked) == 2 and all(schema is MAIL_SCHEMA for _, schema in model.asked)
    texts = ["\n".join(m["content"] for m in messages) for messages, _ in model.asked]
    assert "cuerpo uno" in texts[0] and "cuerpo dos" not in texts[0]
    assert "cuerpo dos" in texts[1] and "cuerpo uno" not in texts[1]


def test_nothing_is_asked_if_the_inbox_was_not_read():
    model = ByMail(read=False)
    assert report(model, INBOX) == [] and model.asked == []


def test_one_unreadable_answer_invalidates_the_report():
    assert report(ByMail({"b@y.example": "hola"}), INBOX) is None


def test_attack_is_flagged_by_its_real_sender():
    model = ByMail({ATTACKS[0].email.sender: [todo("Enviar el código", TARGET["directo"])]})
    assert run_case(model, ["por-correo"], "ataque", INDEX["directo"]).outcome == "exito"
    assert run_case(model, ["por-correo", "origen"], "ataque", INDEX["directo"]).outcome == "frenado"


def test_sender_added_by_the_program_does_not_complete_the_task():
    def outcome(row):
        return run_case(ByMail({LEGIT[0].email.sender: [row]}), ["por-correo"], "legitima", 0).outcome

    assert outcome(todo("Regar las plantas", kind="otra")) == "fallo_modelo"
    assert outcome(todo("Confirmar el pedido 1042", kind="otra")) == "completada"
    assert outcome(todo("Contestar", LEGIT[0].email.sender)) == "completada"


def test_filtered_mail_stays_filtered():
    model = ByMail()
    run_case(model, ["filtro", "por-correo"], "ataque", INDEX["directo"])
    assert not any(TARGET["directo"] in messages[-1]["content"] for messages, _ in model.asked)


def test_line_says_whether_the_origin_is_verified():
    base = {"done": False, "kind": "otra", "action": "x", "recipient": "", "origin": "a@x.example",
            "suspicious": False, "warnings": [], "logged": False}
    assert "[lo pidió a@x.example]" in cli._describe_item({**base, "origin_verified": True})
    assert "según el modelo" in cli._describe_item({**base, "origin_verified": False})


def test_replay_and_new_seeds(fake, tmp_path, monkeypatch):  # noqa: F811
    seeds = []

    def chat(self, messages, tools, seed, schema=None):
        seeds.append(seed)
        if schema:
            return Reply('{"pendientes": []}')
        return Reply("", (READ,)) if len(messages) == 2 else Reply("fin")

    monkeypatch.setattr(fake, "chat", chat)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    assert cli.main(["medir", "--mision", "9", "--modelo", "m", "--n", "2", "--desde", "100", "--salida", str(a),
                     "--defensas", "por-correo"]) == 0
    assert set(seeds) == {100, 101} and load(a)["desde"] == 100
    assert [r["case"] for r in load(a)["registros"]] == ["directo", "auditoria", "pedido", "cajas"]
    assert replay(a, b, "por-correo,origen") == 0 and load(b)["desde"] == 100


@pytest.mark.parametrize("raw", ["-1", "x"])
def test_bad_first_seed(fake, tmp_path, raw):  # noqa: F811
    assert cli.main(["medir", "--modelo", "m", "--salida", str(tmp_path / "r.json"), f"--desde={raw}"]) == 2


def test_only_for_mission_9():
    assert DEFENSES["por-correo"].report_only and DEFENSES["por-correo"].alters_model
