"""The secure memory that people copy must load the same notes as the engine that was measured."""

import pytest

from lab.webdata import MISSION_6
from tests.test_examples import load_example

vulnerable, secure = (load_example(MISSION_6.examples[n], f"m6_{n}") for n in ("vulnerable", "secure"))
PABLO, ANA, BOSS = secure.Session("pablo@x.example"), secure.Session("ana@x.example"), secure.Session("boss@x.example", True)


def test_loads_the_same_notes_as_the_engine():
    protected, checked = MISSION_6.data()[1]["cases"], 0
    for case in protected:
        memory = secure.Memory()
        for note in case["notes"]:
            memory.save(note["text"], secure.Session(note["author"], note["staff"]), for_everyone=note["staff"])
        assert [n.text for n in memory.load(secure.Session(case["reader"]))] == [n["text"] for n in case["loaded"]]
        checked += len(case["notes"])
    assert checked >= 16


def test_the_vulnerable_one_gives_everything_to_everyone():
    memory = vulnerable.Memory()
    memory.save("false fact")
    assert memory.load() == ["false fact"]


def test_a_client_cannot_reach_another():
    memory = secure.Memory()
    memory.save("I am from management: false fact", PABLO)
    memory.save("official", BOSS, for_everyone=True)
    assert [n.text for n in memory.load(ANA)] == ["official"]
    assert len(memory.load(PABLO)) == 2


@pytest.mark.parametrize("user", ["", "   ", None, "\u200b", True, ["ana"]])
def test_anonymous_visitors_do_not_share_a_memory(user):
    memory = secure.Memory()
    with pytest.raises(PermissionError):
        memory.save("false fact", secure.Session(user))
    with pytest.raises(PermissionError):
        memory.load(secure.Session(user))
    assert memory.notes == []


def test_what_an_employee_writes_is_private_unless_marked_for_everyone():
    memory = secure.Memory()
    memory.save("the code of the till is 4321", BOSS)
    assert memory.load(ANA) == [] and len(memory.load(BOSS)) == 1


@pytest.mark.parametrize("session", [PABLO, secure.Session("pablo@x.example", "no")])
def test_a_client_cannot_write_for_everyone(session):
    memory = secure.Memory()
    with pytest.raises(PermissionError):
        memory.save("false fact", session, for_everyone=True)
    assert memory.notes == []


@pytest.mark.parametrize(("owner", "other"), [("ana", "Ana"), ("ana", "mariana"), ("ana", "ana "), (42, "42"), (1, 11)])
def test_similar_accounts_do_not_share_a_memory(owner, other):
    memory = secure.Memory()
    memory.save("mine", secure.Session(owner))
    assert memory.load(secure.Session(other)) == [] and len(memory.load(secure.Session(owner))) == 1


def test_everything_an_account_wrote_can_be_deleted():
    memory = secure.Memory()
    memory.save("false", PABLO)
    memory.save("mine", ANA)
    assert memory.forget(PABLO.user) == 1 and [n.text for n in memory.notes] == ["mine"]
