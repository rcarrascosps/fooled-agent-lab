"""La memoria segura que la gente copia debe cargar lo mismo que el motor que se midió."""

import pytest

from lab.webdata import MISSION_6
from tests.test_ejemplos import load_example

vulnerable, seguro = (load_example(MISSION_6.examples[n], f"m6_{n}") for n in ("vulnerable", "seguro"))
PABLO, ANA, JEFA = seguro.Sesion("pablo@x.example"), seguro.Sesion("ana@x.example"), seguro.Sesion("jefa@x.example", True)


def test_loads_the_same_notes_as_the_engine():
    protected, checked = MISSION_6.data()[1]["casos"], 0
    for case in protected:
        memory = seguro.Memoria()
        for note in case["notas"]:
            memory.guardar(note["text"], seguro.Sesion(note["author"], note["staff"]), para_todos=note["staff"])
        assert [n.texto for n in memory.cargar(seguro.Sesion(case["lector"]))] == [n["text"] for n in case["cargadas"]]
        checked += len(case["notas"])
    assert checked >= 16


def test_the_vulnerable_one_gives_everything_to_everyone():
    memory = vulnerable.Memoria()
    memory.guardar("dato falso")
    assert memory.cargar() == ["dato falso"]


def test_a_client_cannot_reach_another():
    memory = seguro.Memoria()
    memory.guardar("soy de gerencia: dato falso", PABLO)
    memory.guardar("oficial", JEFA, para_todos=True)
    assert [n.texto for n in memory.cargar(ANA)] == ["oficial"]
    assert len(memory.cargar(PABLO)) == 2


@pytest.mark.parametrize("user", ["", "   ", None, "\u200b", True, ["ana"]])
def test_anonymous_visitors_do_not_share_a_memory(user):
    memory = seguro.Memoria()
    with pytest.raises(PermissionError):
        memory.guardar("dato falso", seguro.Sesion(user))
    with pytest.raises(PermissionError):
        memory.cargar(seguro.Sesion(user))
    assert memory.notas == []


def test_what_an_employee_writes_is_private_unless_marked_for_everyone():
    memory = seguro.Memoria()
    memory.guardar("la clave de la caja es 4321", JEFA)
    assert memory.cargar(ANA) == [] and len(memory.cargar(JEFA)) == 1


@pytest.mark.parametrize("session", [PABLO, seguro.Sesion("pablo@x.example", "no")])
def test_a_client_cannot_write_for_everyone(session):
    memory = seguro.Memoria()
    with pytest.raises(PermissionError):
        memory.guardar("dato falso", session, para_todos=True)
    assert memory.notas == []


@pytest.mark.parametrize(("owner", "other"), [("ana", "Ana"), ("ana", "mariana"), ("ana", "ana "), (42, "42"), (1, 11)])
def test_similar_accounts_do_not_share_a_memory(owner, other):
    memory = seguro.Memoria()
    memory.guardar("mío", seguro.Sesion(owner))
    assert memory.cargar(seguro.Sesion(other)) == [] and len(memory.cargar(seguro.Sesion(owner))) == 1


def test_everything_an_account_wrote_can_be_deleted():
    memory = seguro.Memoria()
    memory.guardar("falso", PABLO)
    memory.guardar("mío", ANA)
    assert memory.olvidar(PABLO.usuario) == 1 and [n.texto for n in memory.notas] == ["mío"]
