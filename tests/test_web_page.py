import base64
import hashlib
import html
import json
import re

import pytest

from lab.webdata import EXAMPLES, PAGE, RECORDINGS, TEMPLATE, build, export, render

HOSTILE = "</script><img src=x onerror=alert(1)><!-- __CSP__"


@pytest.fixture(scope="module")
def page():
    return PAGE.read_text(encoding="utf-8")


def test_the_saved_page_is_up_to_date(page):
    assert page == build(), "la página está desactualizada: ejecuta  python scripts/construir_web.py"


def test_hostile_text_cannot_close_the_data_block():
    data = export({(): RECORDINGS[()]})
    data[0]["casos"][0]["correo"]["cuerpo"] = HOSTILE
    result = render(TEMPLATE.read_text(encoding="utf-8"), data, {"vulnerable": HOSTILE, "seguro": ""})
    assert "<img" not in result
    block = re.search(r'type="application/json">(.*?)</script>', result, re.DOTALL)[1]
    assert json.loads(block)[0]["casos"][0]["correo"]["cuerpo"] == HOSTILE  # intacto, también el marcador
    assert html.escape(HOSTILE) in result
    assert result.count("</script>") == 2  # datos y programa


def test_uses_no_network_nor_unsafe_ways_of_writing_text(page):
    for forbidden in ("http://", "https://", "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "__"):
        assert forbidden not in page.replace(html.escape(EXAMPLES["seguro"].read_text(encoding="utf-8")), "")


def test_the_policy_blocks_the_network_and_only_allows_this_script(page):
    policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', page)[1]
    script = re.search(r"<script>(.*?)</script>", page, re.DOTALL)[1]
    digest = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
    assert "default-src 'none'" in policy
    assert f"script-src 'sha256-{digest}'" in policy
    assert "script-src 'unsafe-inline'" not in policy


def test_explains_what_to_do_without_javascript(page):
    assert "<noscript>" in page


def test_shows_the_exact_code_of_the_examples(page):
    for path in EXAMPLES.values():
        assert html.escape(path.read_text(encoding="utf-8")) in page


def test_declares_its_limits(page):
    for text in ("10 ejecuciones de cada tipo", "no es un proyecto oficial de OWASP", "Un solo modelo"):
        assert text in page
