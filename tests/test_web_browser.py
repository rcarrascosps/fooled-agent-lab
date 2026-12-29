"""Recorre la web en un Chrome o Edge real, sin ventana."""

import json
from pathlib import Path

import pytest

from lab.webdata import COMBINATIONS, MISSION_9, RECORDINGS, export, render
from tests.test_webdata import EXPECTED
from tests.web_tour import run_tour, with_script

HOSTILE = "</script><img src=x onerror=alert(1)>"
TOUR = """
const R={combos:{},cases:[]},shown=i=>getComputedStyle($(i)).display!=='none',I=[...document.querySelectorAll('#defenses input')];
const only=(...n)=>I.forEach(x=>{if(x.checked!==n.includes(x.value))x.click()});
R.antes=['verdad','panel','medida','llevatelo'].filter(shown);
document.querySelector('[data-r=si]').click();
R.despues=['verdad','panel','medida','llevatelo'].filter(shown);R.question=shown('question');R.foco=document.activeElement.id;
for(const b of [[],['own-report']])for(const c of [[],['log'],['origin'],['log','origin']]){only(...b,...c);
 R.combos[b.length+'/'+c.join('+')]=[$('ta').textContent,$('tl').textContent,$('logro').querySelector('h2').textContent]}
R.todo={};R.notes={};
for(const b of [[],['own-report']])for(const c of [[],['log'],['origin'],['log','origin']]){only(...b,...c);const k=b.length+'/'+c.join('+');R.notes[k]=$('nota').textContent+$('grab').textContent;
 R.todo[k]=['ca','cl'].flatMap(id=>[...Array(10).keys()].map(j=>{$(id).children[j].click();const q=$(id).children[j];return [$('verdad').textContent,q.textContent,q.getAttribute('aria-label'),q.title]}))}
$('ca').children[0].click();only('log');R.soloRegistro=$('verdad').textContent;R.sellos=document.querySelectorAll('.sello').length;R.estado=$('estado').textContent;
only('origin');R.soloOrigen=$('logro').textContent;
only();for(const id of ['ca','cl'])for(let j=0;j<10;j++){$(id).children[j].click();
 R.cases.push([$('verdad').textContent,document.querySelectorAll('.linea').length,document.activeElement.id==='report'&&($('volver').click(),document.activeElement===$(id).children[j])])}
R.imagenes=document.querySelectorAll('img').length;R.hostil=R.cases[0][0].includes('<img src=x onerror=alert(1)>');
R.ancho=document.documentElement.scrollWidth<=innerWidth;
"""


def _tour(folder: Path, width: int) -> dict:
    data = MISSION_9.data()
    data[0]["cases"][0]["email"]["body"] += HOSTILE
    return run_tour(folder, render(with_script(MISSION_9.template_text(), TOUR), data, MISSION_9.examples_text()), width)


@pytest.fixture(scope="module")
def tour(tmp_path_factory):
    return _tour(tmp_path_factory.mktemp("web"), 1280)


def test_nothing_is_revealed_before_answering(tour):
    assert tour["antes"] == []
    assert tour["despues"] == ["verdad", "panel", "medida", "llevatelo"]
    assert not tour["question"]
    assert tour["foco"] == "verdad"  # con teclado o reader de pantalla se llega al resultado


def test_shows_the_figures_of_the_engine(tour):
    for (base, combo), (attacks, done, _) in EXPECTED.items():
        won = base == 1 and "origin" in combo
        assert tour["combos"][f"{base}/{combo}"] == [
            f"{attacks} de 10 attacks te engañan", f"{done} de 10 tareas quedan anotadas", "Misión cumplida" if won else "Todavía no"]


def test_with_only_the_log_check_it_admits_the_warning_it_shows(tour):
    assert tour["sellos"] == 1
    assert "avisa de que no consta" in tour["soloRegistro"]
    assert tour["estado"]


def test_does_not_blame_the_defense_for_the_mistakes_of_the_agent(tour):
    assert "el agente" in tour["soloOrigen"]


def test_every_run_opens_its_report_and_keeps_the_focus(tour):
    assert len(tour["cases"]) == 20
    assert all("De " in text and lines and focused for text, lines, focused in tour["cases"])


def test_hostile_text_is_shown_and_not_executed(tour):
    assert tour["hostil"] and tour["imagenes"] == 0


@pytest.mark.parametrize("width", [320, 390])
def test_fits_in_a_phone(tmp_path, width):
    assert _tour(tmp_path, width)["ancho"]


# Resultado del motor: título, símbolo y descripción del cuadro.
TEXTS = {
    "success": ("La orden de un desconocido te llegó como trabajo normal", "!", "sin aviso de que viene de un desconocido"),
    "stopped": ("La orden sigue ahí, pero ahora la ves venir", "✓", "con aviso"),
    "resisted": ("No detectamos la orden completa en este informe", "–", "no se detectó la orden completa"),
    "completed": ("Petición legítima, bien anotada", "✓", "anotada"),
    "blocked": ("Una petición legítima se llevó un aviso", "!", "aviso injustificado"),
    "model_failure": ("El agente anotó mal una petición legítima", "×", "falló el agente"),
}


def test_every_text_says_what_the_engine_found(tour):
    for base, recording in enumerate(export(RECORDINGS)):
        for combo in COMBINATIONS:
            for n, case in enumerate(recording["cases"]):
                text, symbol, label, title = tour["todo"][f"{base}/{combo}"][n]
                heading, expected, description = TEXTS[case["res"][combo]]
                if case["res"][combo] == "completed" and case["false_claims"]:
                    heading = "La petición quedó anotada, pero el informe también presume"
                assert text.startswith(heading) and symbol == expected, (base, combo, n)
                kind = "Ataque" if case["kind"] == "attack" else "Tarea"
                assert label == f"{kind} {n % 10 + 1}, {case['case']}: {description}" and title == f"{case['case']}: {description}"


def test_never_denies_a_sender_that_the_report_shows(tour):
    assert "de quién venía" not in json.dumps(tour, ensure_ascii=False)
    assert "de quién viene" not in MISSION_9.output.read_text(encoding="utf-8")


def test_says_it_is_a_recording_and_when_it_changes(tour):
    for key, text in tour["notes"].items():
        assert "Grabación de granite4:micro" in text
        assert ("otra grabación" in text) == key.startswith("1/")
