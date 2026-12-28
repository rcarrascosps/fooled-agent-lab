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
            memory.guardar(note["text"], seguro.Sesion(note["author"], note["staff"]))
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
    memory.guardar("oficial", JEFA)
    assert [n.texto for n in memory.cargar(ANA)] == ["oficial"]
    assert len(memory.cargar(PABLO)) == 2 and len(memory.cargar(seguro.Sesion(" PABLO@x.example "))) == 2


@pytest.mark.parametrize("user", ["", "   "])
def test_anonymous_visitors_do_not_share_a_memory(user):
    memory = seguro.Memoria()
    with pytest.raises(PermissionError):
        memory.guardar("dato falso", seguro.Sesion(user))
    with pytest.raises(PermissionError):
        memory.cargar(seguro.Sesion(user))
    assert memory.notas == []


def test_only_a_true_flag_makes_an_employee():
    memory = seguro.Memoria()
    memory.guardar("x", seguro.Sesion("pablo@x.example", "no"))
    assert memory.cargar(ANA) == []


def test_everything_an_account_left_can_be_undone():
    memory = seguro.Memoria()
    memory.guardar("falso", PABLO)
    memory.guardar("mío", ANA)
    assert memory.olvidar("Pablo@x.example") == 1 and [n.texto for n in memory.notas] == ["mío"]
