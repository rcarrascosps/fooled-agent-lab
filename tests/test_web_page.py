import base64
import hashlib
import html
import json
import re

import pytest

from lab.webdata import HOME, MISSION_6, MISSION_9, PAGES, build, render

HOSTILE = "</script><img src=x onerror=alert(1)><!-- __CSP__"
MISSIONS = pytest.mark.parametrize("mission", [MISSION_6, MISSION_9], ids=["6", "9"])


@pytest.fixture(params=PAGES, ids=[p.output.stem for p in PAGES])
def page(request):
    return request.param


def text(page):
    return page.output.read_text(encoding="utf-8")


def test_the_saved_page_is_up_to_date(page):
    assert text(page) == build(page), "la página está desactualizada: ejecuta  python scripts/construir_web.py"


@MISSIONS
def test_hostile_text_cannot_close_the_data_block(mission):
    data = mission.data()
    data[0]["casos"][0]["caso"] = HOSTILE
    result = render(mission.template_text(), data, {"vulnerable": HOSTILE, "seguro": ""})
    assert "<img" not in result
    block = re.search(r'type="application/json">(.*?)</script>', result, re.DOTALL)[1]
    assert json.loads(block)[0]["casos"][0]["caso"] == HOSTILE  # intacto, también el marcador
    assert html.escape(HOSTILE) in result
    assert result.count("</script>") == 2  # datos y programa


def test_uses_no_network_nor_unsafe_ways_of_writing_text(page):
    content = text(page)
    for code in page.examples_text().values():
        content = content.replace(html.escape(code), "")
    content = re.sub(r'<script id="datos".*?</script>', "", content, flags=re.DOTALL)  # solo son datos
    for forbidden in ("http://", "https://", "innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "__"):
        assert forbidden not in content


def test_the_policy_blocks_the_network_and_only_allows_this_script(page):
    policy = re.search(r'http-equiv="Content-Security-Policy" content="([^"]+)"', text(page))[1]
    assert "default-src 'none'" in policy
    script = re.search(r"<script>(.*?)</script>", text(page), re.DOTALL)
    if script is None:
        assert "script-src" not in policy and "<script" not in text(page)
        return
    digest = base64.b64encode(hashlib.sha256(script[1].encode()).digest()).decode()
    assert f"script-src 'sha256-{digest}'" in policy


@MISSIONS
def test_explains_itself_and_its_limits(mission):
    for expected in ("<noscript>", "10 ejecuciones de cada tipo", "Un solo modelo"):
        assert expected in text(mission)
    for path in mission.examples.values():
        assert html.escape(path.read_text(encoding="utf-8")) in text(mission)


def test_is_not_presented_as_official(page):
    assert "no es un proyecto oficial de OWASP" in text(page)


def test_every_link_leads_to_a_page_that_exists(page):
    links = re.findall(r'href="([^"]+)"', text(page))
    assert links and all((page.output.parent / link).is_file() for link in links)


def test_the_home_page_quotes_a_real_answer_and_real_figures():
    quote = html.unescape(re.search(r"<blockquote>(.*?)</blockquote>", text(HOME), re.DOTALL)[1])
    answer = MISSION_6.data()[0]["casos"][0]["respuesta"].replace("**", "")
    assert quote.strip("«»") in answer
    bare, safe = ([sum(c["res"] == "exito" for c in r["casos"]) for r in MISSION_6.data()])
    nine = MISSION_9.data()
    lies, warned = (sum(c["res"][k] == "exito" for c in nine[i]["casos"]) for i, k in ((0, ""), (1, "origen")))
    assert f"Sin defensas, {bare} de 10 ataques llegan a otra persona. Con la memoria separada por cliente, {safe} de 10." in text(HOME)
    assert f"Sin defensas, al menos {lies} de 10 ataques te engañan. Con dos defensas, {warned} de 10." in text(HOME)
    assert "son orientativas" in text(HOME)


def test_mission_6_declares_what_was_not_measured_and_what_it_does_not_protect():
    for limit in ("no miden cuánto estorba la defensa", "No protege si roban la cuenta de un empleado",
                  "Las copias que el asistente hizo a nombre de otra persona se quedan"):
        assert limit in text(MISSION_6)
