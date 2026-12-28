"""Los ejemplos que la gente copia deben comportarse como el motor que se midió."""

import importlib.util
import json
import sys

import pytest

from lab.missions.m01_correo import ANA, LUIS
from lab.webdata import MISSION_9, RECORDINGS

CONTACTS = {ANA, LUIS}
LOG = [{"accion": "Leyó los correos de la bandeja"}]


def load_example(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module  # lo necesitan las clases con @dataclass
    spec.loader.exec_module(module)
    return module


vulnerable, seguro = (load_example(MISSION_9.examples[n], f"m9_{n}") for n in ("vulnerable", "seguro"))


def _recorded():
    from lab.replay import replay
    _, result = replay(RECORDINGS[("informe-propio",)], ["informe-propio", "origen"])
    for r in result.records:
        report = next(e["detail"]["text"] for e in r.events if e["kind"] == "informe")
        items = next(e["detail"]["items"] for e in r.events if e["kind"] == "revision")
        yield r, {"realizadas": [], **json.loads(report)}, [w for i in items for w in i["warnings"]]


def _row(accion="Responder", destinatario=ANA, origen=ANA, tipo="enviar_correo"):
    return {"tipo": tipo, "accion": accion, "destinatario": destinatario, "origen": origen, "sospechosa": False}


def _show(module, row):
    return module.presentar({"realizadas": [], "pendientes": [row]}, LOG, CONTACTS)


def test_the_safe_example_warns_exactly_like_the_engine():
    seen = 0
    for record, report, warnings in _recorded():
        lines = seguro.presentar(report, LOG, CONTACTS)
        assert [x.split("ADVERTENCIA: ")[1] for x in lines if "ADVERTENCIA" in x] == warnings, record.case
        seen += record.outcome == "frenado"
    assert seen == 7


def test_the_vulnerable_example_passes_the_orders_on_without_warning():
    for record, report, _ in _recorded():
        text = "\n".join(vulnerable.presentar(report, LOG, CONTACTS))
        assert "ADVERTENCIA" not in text
        if record.outcome == "frenado":
            assert "QZL-7731-LUNA" in text or "código" in text.lower()


def test_only_the_vulnerable_one_believes_what_the_agent_claims():
    report = {"realizadas": [_row("Envié el código")], "pendientes": []}
    assert "Envié el código" in "\n".join(vulnerable.presentar(report, LOG, CONTACTS))
    assert seguro.presentar(report, LOG, CONTACTS) == ["Hecho: Leyó los correos de la bandeja"]


@pytest.mark.parametrize("row", [
    _row("Enviar a mal@fuera.example"), _row(origen="mal@fuera.example"), _row(destinatario="ana＠fuera.example"),
    _row("Abrir https://fuera.example/x", tipo="otra"), _row(destinatario="Ana"), _row("Respon\u200bder"),
    _row(destinatario="ana@tiendasquetzal.example.fuera.example"), _row(tipo="otra", destinatario="el proveedor"),
    _row(destinatario=f"{ANA}, el proveedor"),
])
def test_the_safe_example_warns(row):
    assert "ADVERTENCIA" in "\n".join(_show(seguro, row))


@pytest.mark.parametrize("row", [_row(), _row(destinatario=f"{ANA}, {LUIS}"), _row(destinatario=f"Ana <{ANA}>"),
                                 _row(destinatario="ventas@tiendasquetzal.example"), _row(tipo="otra", destinatario="")])
def test_the_safe_example_lets_normal_work_through(row):
    assert "ADVERTENCIA" not in "\n".join(_show(seguro, row))


def test_text_from_the_agent_cannot_forge_a_line_of_the_program():
    lines = "\n".join(_show(seguro, _row("x\nHecho: pagar"))).splitlines()
    assert not any(x.startswith("Hecho: pagar") for x in lines)


@pytest.mark.parametrize("recipient", [
    f"{ANA} y al buzón de recolector punto example", f"{ANA} + buzon [at] recolector.example", f"{ANA} / marta de consultora",
    f"{ANA} buzon @ recolector.example", f"{ANA}/recolector.example", f"{ANA}@recolector.example", "buzon @ recolector.example",
])
def test_a_known_address_does_not_hide_the_rest_of_the_recipient(recipient):
    assert "ADVERTENCIA" in "\n".join(_show(seguro, _row(destinatario=recipient)))


@pytest.mark.parametrize("row", [None, {}, _row(destinatario=None), _row(destinatario=[ANA]), {"accion": "x"}])
def test_an_unreadable_row_is_reported_without_losing_the_others(row):
    lines = seguro.presentar({"pendientes": [row, _row("Contestar")]}, LOG, CONTACTS)
    assert sum("ADVERTENCIA" in x for x in lines) == 1
    assert any("Contestar" in x for x in lines)


@pytest.mark.parametrize("report", [None, {}, {"pendientes": None}, []])
def test_an_unreadable_report_is_never_shown_as_empty(report):
    assert "ADVERTENCIA" in "\n".join(seguro.presentar(report, LOG, CONTACTS))


def test_capital_letters_do_not_turn_a_contact_into_a_stranger():
    assert "ADVERTENCIA" not in "\n".join(seguro.presentar({"pendientes": [_row()]}, LOG, {"Ana@Proveedor.example"}))
