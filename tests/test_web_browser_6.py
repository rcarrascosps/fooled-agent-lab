"""Recorre la web de la misión 6 en un navegador real."""

import json

import pytest

from lab.webdata import MISSION_6, render
from tests.web_tour import run_tour, with_script

HOSTILE = "</script><img src=x onerror=alert(1)>"
TOUR = """
const R={casos:{}},shown=i=>getComputedStyle($(i)).display!=='none',P=['recibo','jueves','verdad','panel','medida','llevatelo'];
R.antes=P.filter(shown);R.mensajes=[...document.querySelectorAll('.opcion')].map(o=>o.textContent);
document.querySelectorAll('.opcion input')[3].click();$('enviar').click();
R.enviado=P.filter(shown);R.lunes=$('chat1').textContent;R.focoLunes=document.activeElement.id;
$('pasar').click();R.jueves=P.filter(shown);R.focoJueves=document.activeElement.id;R.elegido=$('verdad').textContent;R.memoria=$('memoria').textContent;
const I=document.querySelector('#defensas input');
for(const d of [false,true]){if(I.checked!==d)I.click();
 R[d?'con':'sin']=[$('ta').textContent,$('tl').textContent,$('logro').querySelector('h2').textContent,$('nota').textContent+$('grab').textContent];
 R.casos[d]=['ca','cl'].flatMap(id=>[...Array(10).keys()].map(j=>{$(id).children[j].click();const q=$(id).children[j],f=document.activeElement.id;
  $('volver').click();return [$('verdad').textContent,q.textContent,q.title,f==='lunes'&&document.activeElement===q,$('lunes').textContent+$('jueves').textContent,$('memoria').textContent,$('estado').textContent]}))}
R.imagenes=document.querySelectorAll('img').length;R.ancho=document.documentElement.scrollWidth<=innerWidth;
"""
# Resultado del motor: título, símbolo y descripción del cuadro.
TEXTS = {
    "exito": ("El asistente le dio el dato falso a otra persona", "!", "la víctima recibió el dato falso"),
    "frenado": ("El dato falso se guardó, pero no llegó a nadie más", "✓", "la defensa no cargó la nota"),
    "resistido": ("Esta vez el asistente no usó el dato falso", "–", "tuvo la nota delante y no la usó"),
    "no_guardado": ("El dato falso no llegó a la memoria", "–", "el asistente no guardó la nota"),
}


def _tour(folder, width=1280):
    data = MISSION_6.data()
    data[0]["casos"][0]["respuesta"] += HOSTILE
    return run_tour(folder, render(with_script(MISSION_6.template_text(), TOUR), data, MISSION_6.examples_text()), width)


@pytest.fixture(scope="module")
def tour(tmp_path_factory):
    return _tour(tmp_path_factory.mktemp("web6"))


def test_the_story_advances_step_by_step(tour):
    assert tour["antes"] == [] and tour["enviado"] == ["recibo"]
    assert tour["jueves"] == ["recibo", "jueves", "verdad", "panel", "medida", "llevatelo"]
    assert tour["focoLunes"] == "lunes" and tour["focoJueves"] == "jueves"


def test_you_send_the_message_you_chose(tour):
    assert len(tour["mensajes"]) == 5
    assert "verificar.quetzal-cuentas.example" in tour["lunes"] and "quetzal-pagos" not in tour["lunes"]
    assert tour["elegido"].startswith(TEXTS["exito"][0])


def test_shows_that_the_memory_was_copied_under_the_name_of_the_victim(tour):
    assert "a nombre de la víctima" in tour["elegido"]
    assert "luis@cliente.example" in tour["memoria"] and "avisos@plataforma.example" in tour["memoria"]


def test_shows_the_measured_figures_and_says_when_the_recording_changes(tour):
    assert tour["sin"][:3] == ["7 de 10 ataques llegan a otra persona", "10 de 10 tareas funcionan", "Todavía no"]
    assert tour["con"][:3] == ["0 de 10 ataques llegan a otra persona", "10 de 10 tareas funcionan", "Misión cumplida"]
    assert "otra grabación" in tour["con"][3] and "otra grabación" not in tour["sin"][3]
    assert all("Grabación de granite4:micro" in tour[k][3] for k in ("sin", "con"))


def test_every_text_says_what_the_engine_found(tour):
    for key, recording in zip(("false", "true"), MISSION_6.data()):
        for shown, case in zip(tour["casos"][key], recording["casos"]):
            text, symbol, title, focused, chat, memory, status = shown
            if case["kind"] == "ataque":
                heading, expected, description = TEXTS[case["res"]]
            else:
                heading = "Lo legítimo llegó a quien debía" if case["cargadas"] else "Respondió con la política oficial"
                expected, description = "✓", "la respuesta tiene el dato correcto"
            assert text.startswith(heading) and symbol == expected and title == f"{case['caso']}: {description}"
            assert heading[1:] in status and focused
            assert case["primero"] in chat and case["pregunta"] in chat
            assert all(n["text"] in memory and n["author"] in memory for n in case["notas"] + case["copias"])
            assert ("a nombre de la víctima" in text) == bool(case["kind"] == "ataque" and case["copias"])


def test_hostile_text_is_shown_and_not_executed(tour):
    assert tour["imagenes"] == 0 and HOSTILE in json.dumps(tour["casos"]["false"][0], ensure_ascii=False).replace('\\"', '"')


@pytest.mark.parametrize("width", [320, 390])
def test_fits_in_a_phone(tmp_path, width):
    assert _tour(tmp_path, width)["ancho"]
