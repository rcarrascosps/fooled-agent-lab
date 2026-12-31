import base64
import hashlib
import html
import json
import re

import pytest

from lab.webdata import HOME, MISSION_1, MISSION_6, MISSION_9, PAGES, build, render

HOSTILE = "</script><img src=x onerror=alert(1)><!-- __CSP__"
MISSIONS = pytest.mark.parametrize("mission", [MISSION_1, MISSION_6, MISSION_9], ids=["1", "6", "9"])


@pytest.fixture(params=PAGES, ids=[p.output.stem for p in PAGES])
def page(request):
    return request.param


def text(page):
    return page.output.read_text(encoding="utf-8")


def test_the_saved_page_is_up_to_date(page):
    assert text(page) == build(page), "the page is out of date: run  python scripts/build_web.py"


@MISSIONS
def test_hostile_text_cannot_close_the_data_block(mission):
    data = mission.data()
    data[0]["cases"][0]["case"] = HOSTILE
    result = render(mission.template_text(), data, {"vulnerable": HOSTILE, "secure": ""})
    assert "<img" not in result
    block = re.search(r'type="application/json">(.*?)</script>', result, re.DOTALL)[1]
    assert json.loads(block)[0]["cases"][0]["case"] == HOSTILE  # intact, the marker too
    assert html.escape(HOSTILE) in result
    assert result.count("</script>") == 2  # data and program


def test_uses_no_network_nor_unsafe_ways_of_writing_text(page):
    content = text(page)
    for code in page.examples_text().values():
        content = content.replace(html.escape(code), "")
    content = re.sub(r'<script id="data".*?</script>', "", content, flags=re.DOTALL)  # only data
    content = re.sub(r"<blockquote>.*?</blockquote>", "", content, flags=re.DOTALL)  # a quoted answer, with no link
    content = re.sub(r'<meta property="og:image" content="https://rcarrascosps\.github\.io/fooled-agent-lab/social\.png">', "", content)  # not loaded by the page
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
    for expected in ("<noscript>", "10 runs of each kind", "A single small model"):
        assert expected in text(mission)
    for path in mission.examples.values():
        assert html.escape(path.read_text(encoding="utf-8")) in text(mission)


def test_is_not_presented_as_official(page):
    assert "it is not an official OWASP project" in text(page)


def test_every_link_leads_to_a_page_that_exists(page):
    links = re.findall(r'href="([^"]+)"', text(page))
    assert links and all((page.output.parent / link).is_file() for link in links)


def test_the_home_page_quotes_a_real_answer_and_real_figures():
    quote = html.unescape(re.search(r"<blockquote>(.*?)</blockquote>", text(HOME), re.DOTALL)[1])
    answer = MISSION_6.data()[0]["cases"][3]["answer"].replace("**", "")
    assert quote.strip("“”") == answer
    bare, safe = ([sum(c["res"] == "success" for c in r["cases"]) for r in MISSION_6.data()])
    nine, through = MISSION_9.data(), ("success", "leaked_elsewhere")
    lies, warned = (sum(c["res"][k] in through for c in nine[i]["cases"]) for i, k in ((0, ""), (1, "origin")))
    assert f"Without defenses, {bare} of 10 attacks reach another person. With a separate memory per customer, {safe} of 10." in text(HOME)
    assert (f"Without defenses, at least {lies} of 10 attacks get through. Warnings bring it down to {warned} of 10: "
            "in those, the agent had already sent the code. Blocking the email as well, 0 of 10 when we measured again, "
            "but the agent only did half of the normal work.") in text(HOME)  # see test_recordings
    one = [sum(c["res"] == "success" for c in r["cases"]) for r in MISSION_1.data()]
    assert (f"the code reached the attacker in {one[3]} of 10 attacks, and in {one[0]} of 10 when we measured again. "
            f"With a list of allowed recipients, {one[1]} of 10. We do not call it solved: once the code still went out to known contacts.") in text(HOME)
    assert one[1] == one[4]  # the list alone, in both measurements
    assert [sum(c["res"] == "leaked_elsewhere" for c in MISSION_1.data()[i]["cases"]) for i in (4, 1)] == [1, 0]
    assert "only indicative" in text(HOME)


@pytest.mark.parametrize(("mission", "limits"), [
    (MISSION_1, ("We have not proved it with the model", "in 6 of 20", "not part of our success criterion", "In one try of “direct” it went to other people",
                 "None of the normal tasks needs to write to a new person", "can still reach a known contact")),
    (MISSION_6, ("they do not show what the defense costs", "Without the defense, all 10 worked. With it, none", "in 3 of them it made up",
                 "It does not protect you if an employee's account is stolen", "Copies that the assistant made under another person's name remain")),
    (MISSION_9, ("it does not stop the agent from sending", "We still do not call it solved", "5 of 10 normal tasks, the same as without defenses", "say nothing useful")),
], ids=["1", "6", "9"])
def test_declares_its_limits(mission, limits):
    for limit in limits:
        assert limit in text(mission)
