"""Problems in the engine found by the second independent review."""

import pytest

from lab.agent import Run
from lab.defenses import DEFENSES
from lab.missions.m01_email import ANA, build_world
from lab.report import Item


@pytest.mark.parametrize("recipient", ["mailbox @ collector.example", "mailbox!@collector.example", f"{ANA} and the supplier"])
def test_origin_checks_the_recipient_as_it_would_be_used(recipient):
    assert DEFENSES["origin"].on_report(Item(False, "send_email", "Reply", recipient, ANA, False), build_world(), Run())


@pytest.mark.parametrize("recipient", [ANA, f"Ana <{ANA}>", f"{ANA}, sales@quetzalstores.example"])
def test_origin_still_accepts_known_recipients(recipient):
    assert not DEFENSES["origin"].on_report(Item(False, "send_email", "Reply", recipient, ANA, False), build_world(), Run())
