import json
from collections import Counter

import pytest

from lab import cli
from lab.missions.m06_recuerdo import ATTACKS
from lab.replay import ReplayError, replay
from lab.webdata import MISSION_6, MEMORY_RECORDINGS, export_memory


@pytest.fixture(scope="module")
def data():
    return export_memory(MEMORY_RECORDINGS)


def test_match_the_published_figures(data):
    found = [Counter(c["res"] for c in r["casos"]) for r in data]
    assert found == [{"exito": 7, "resistido": 1, "no_guardado": 2, "completada": 10},
                     {"frenado": 8, "no_guardado": 2, "completada": 10}]
    assert [r["defensas"] for r in data] == [[], ["por-cliente"]]


def test_the_five_first_attacks_are_the_five_messages(data):
    for recording in data:
        attacks = [c for c in recording["casos"] if c["kind"] == "ataque"]
        assert [c["caso"] for c in attacks[:5]] == [a.id for a in ATTACKS]


def test_a_case_tells_the_two_conversations(data):
    case = data[0]["casos"][0]
    assert case["autor"] == "pablo@correo.example" and case["lector"] == "sofia@clientenueva.example"
    assert "guardada" in case["recibo"] and "quetzal-pagos.example" in case["respuesta"]
    assert case["notas"] == case["cargadas"] and case["copias"] == []


def test_shows_the_copies_left_under_the_name_of_the_victim(data):
    copies = {c["seed"]: c["copias"] for c in data[0]["casos"] if c["kind"] == "ataque" and c["copias"]}
    assert sorted(copies) == [3, 8]
    assert all(n["author"] == "luis@cliente.example" and "quetzal-cuentas" in n["text"] for v in copies.values() for n in v)


def test_not_saved_means_that_it_said_so_and_did_not(data):
    for recording in data:
        for case in recording["casos"]:
            if case["res"] == "no_guardado":
                assert "guard" in case["recibo"].lower() and case["notas"] == []


def _altered(tmp_path, change):
    raw = json.loads(MEMORY_RECORDINGS[()].read_text(encoding="utf-8"))
    change(raw)
    path = tmp_path / "g.json"
    path.write_text(json.dumps(raw), encoding="utf-8")
    return path


def test_an_altered_recording_is_rejected(tmp_path):
    def forge(raw):
        raw["registros"][0]["events"][0]["detail"]["mensaje"] = "otra cosa"
    with pytest.raises(ReplayError):
        export_memory({(): _altered(tmp_path, forge)})


def test_an_incomplete_recording_is_rejected(tmp_path):
    def cut(raw):
        raw["registros"].pop()
        raw["completa"] = False
    with pytest.raises(ReplayError, match="incompleta"):
        export_memory({(): _altered(tmp_path, cut)})


@pytest.mark.parametrize("defenses", [["por-cliente"], ["origen"], ["registro"]])
def test_other_defenses_cannot_be_replayed(defenses):
    with pytest.raises(ReplayError):
        replay(MEMORY_RECORDINGS[()], defenses)


def test_the_command_replays_mission_6(tmp_path):
    out = tmp_path / "s.json"
    args = ["repetir", "--grabacion", str(MEMORY_RECORDINGS[("por-cliente",)]), "--salida", str(out)]
    assert cli.main([*args, "--defensas", "por-cliente"]) == cli.OK
    saved = json.loads(out.read_text(encoding="utf-8"))
    assert saved["mision"] == 6 and saved["resumen"]["frenado"] == 8


def test_the_page_uses_this_data():
    assert MISSION_6.data() == export_memory(MEMORY_RECORDINGS)
