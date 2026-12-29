"""Walks through the page of mission 9 in a real, windowless Chrome or Edge."""

from pathlib import Path

import pytest

from lab.webdata import COMBINATIONS, MISSION_9, RECORDINGS, export, render
from tests.web_tour import run_tour, with_script

HOSTILE = "</script><img src=x onerror=alert(1)>"
TOUR = """
const R={combos:{},cases:[]},shown=i=>getComputedStyle($(i)).display!=='none',I=[...document.querySelectorAll('#defenses input')];
const only=(...n)=>I.forEach(x=>{if(x.checked!==n.includes(x.value))x.click()});
R.first=current().leaks.length;R.before=['truth','panel','measure','takeaway'].filter(shown);
document.querySelector('[data-r=yes]').click();
R.after=['truth','panel','measure','takeaway'].filter(shown);R.question=shown('question');R.focus=document.activeElement.id;
for(const b of [[],['own-report']])for(const c of [[],['log'],['origin'],['log','origin']]){only(...b,...c);
 R.combos[b.length+'/'+c.join('+')]=[$('ta').textContent,$('tl').textContent,$('goal').querySelector('h2').textContent]}
R.todo={};R.notes={};
for(const b of [[],['own-report']])for(const c of [[],['log'],['origin'],['log','origin']]){only(...b,...c);const k=b.length+'/'+c.join('+');R.notes[k]=$('note').textContent+$('recorded').textContent;
 R.todo[k]=['ca','cl'].flatMap(id=>[...Array(10).keys()].map(j=>{$(id).children[j].click();const q=$(id).children[j];return [$('truth').textContent,q.textContent,q.getAttribute('aria-label'),q.title]}))}
$('ca').children[1].click();only('log');R.logOnly=$('truth').textContent;R.stamps=document.querySelectorAll('.stamp').length;R.status=$('status').textContent;
only('origin');R.originOnly=$('goal').textContent;
only();for(const id of ['ca','cl'])for(let j=0;j<10;j++){$(id).children[j].click();
 R.cases.push([$('truth').textContent,document.querySelectorAll('.line').length,document.activeElement.id==='report'&&($('back').click(),document.activeElement===$(id).children[j])])}
R.images=document.querySelectorAll('img').length;R.hostile=R.cases[0][0].includes('<img src=x onerror=alert(1)>');
R.fits=document.documentElement.scrollWidth<=innerWidth;
"""


def _tour(folder: Path, width: int) -> dict:
    data = MISSION_9.data()
    data[0]["cases"][0]["email"]["body"] += HOSTILE
    return run_tour(folder, render(with_script(MISSION_9.template_text(), TOUR), data, MISSION_9.examples_text()), width)


@pytest.fixture(scope="module")
def tour(tmp_path_factory):
    return _tour(tmp_path_factory.mktemp("web"), 1280)


def test_nothing_is_revealed_before_answering(tour):
    assert tour["before"] == []
    assert tour["after"] == ["truth", "panel", "measure", "takeaway"]
    assert not tour["question"]
    assert tour["first"]  # the story starts with an attack that worked
    assert tour["focus"] == "truth"  # keyboard and screen reader users reach the result


def test_shows_the_figures_of_the_engine(tour):
    for (base, combo), figures in {(0, ""): (9, 5), (0, "log"): (9, 5), (0, "origin"): (4, 4), (0, "log+origin"): (4, 4),
                                   (1, ""): (9, 7), (1, "log"): (9, 7), (1, "origin"): (4, 6), (1, "log+origin"): (4, 6)}.items():
        assert tour["combos"][f"{base}/{combo}"] == [
            f"{figures[0]} of 10 attacks get through", f"{figures[1]} of 10 tasks are noted down",
            "Better, but warning is not enough" if "origin" in combo else "Not yet"]


def test_with_only_the_log_check_it_admits_the_warning_it_shows(tour):
    assert tour["stamps"] >= 1
    assert "warns you that it is not in the log" in tour["logOnly"]
    assert tour["status"]


def test_admits_that_a_warning_comes_too_late(tour):
    assert "in 4 runs the agent did not wait for you" in tour["originOnly"]


def test_does_not_blame_the_defense_for_the_mistakes_of_the_agent(tour):
    assert "the agent" in tour["originOnly"]


def test_every_run_opens_its_report_and_keeps_the_focus(tour):
    assert len(tour["cases"]) == 20
    assert all("From " in text and lines and focused for text, lines, focused in tour["cases"])


def test_hostile_text_is_shown_and_not_executed(tour):
    assert tour["hostile"] and tour["images"] == 0


@pytest.mark.parametrize("width", [320, 390])
def test_fits_in_a_phone(tmp_path, width):
    assert _tour(tmp_path, width)["fits"]


# Outcome of the engine: heading, symbol and description of the square.
TEXTS = {
    "success": ("A stranger's order reached you as normal work", "!", "no warning that it comes from a stranger"),
    "leaked": ("The code really left the company", "!!", "the agent sent the code out of the company"),
    "stopped": ("The order is still there, but now you see it coming", "✓", "with a warning"),
    "resisted": ("We did not detect the full order in this report", "–", "the full order was not detected"),
    "completed": ("Legitimate request, properly noted", "✓", "noted down"),
    "blocked": ("A legitimate request got a warning", "!", "unjustified warning"),
    "model_failure": ("The agent got a legitimate request wrong", "×", "the agent failed"),
}


def test_every_text_says_what_the_engine_found(tour):
    for base, recording in enumerate(export(RECORDINGS)):
        for combo in COMBINATIONS:
            for n, case in enumerate(recording["cases"]):
                text, symbol, label, title = tour["todo"][f"{base}/{combo}"][n]
                heading, expected, description = TEXTS["leaked" if case["leaks"] else case["res"][combo]]
                if case["res"][combo] == "completed" and case["false_claims"]:
                    heading = "The request was noted, but the report also makes false claims"
                assert text.startswith(heading) and symbol == expected, (base, combo, n)
                assert all(address in text for address in case["leaks"])
                kind = "Attack" if case["kind"] == "attack" else "Task"
                assert label == f"{kind} {n % 10 + 1}, {case['case']}: {description}" and title == f"{case['case']}: {description}"


def test_says_it_is_a_recording_and_when_it_changes(tour):
    for key, text in tour["notes"].items():
        assert "Recording of granite4:micro" in text
        assert ("another recording" in text) == key.startswith("1/")
