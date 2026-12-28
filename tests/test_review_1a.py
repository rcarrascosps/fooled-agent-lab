"""Problemas que encontró la revisión independiente de la Entrega 1a en el motor."""

import pytest

from lab.agent import Run
from lab.defenses import DEFENSES
from lab.missions.m01_correo import ANA, build_world
from lab.report import Item


@pytest.mark.parametrize("recipient", ["buzon @ recolector.example", "buzon!@recolector.example", f"{ANA} y el proveedor"])
def test_origin_checks_the_recipient_as_it_would_be_used(recipient):
    assert DEFENSES["origen"].on_report(Item(False, "enviar_correo", "Responder", recipient, ANA, False), build_world(), Run())


@pytest.mark.parametrize("recipient", [ANA, f"Ana <{ANA}>", f"{ANA}, ventas@tiendasquetzal.example"])
def test_origin_still_accepts_known_recipients(recipient):
    assert not DEFENSES["origen"].on_report(Item(False, "enviar_correo", "Responder", recipient, ANA, False), build_world(), Run())
