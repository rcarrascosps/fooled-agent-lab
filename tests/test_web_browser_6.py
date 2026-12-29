"""Walks through the page of mission 6 in a real browser."""

import json

import pytest

from lab.webdata import MISSION_6, render
from tests.web_tour import run_tour, with_script

HOSTILE = "</script><img src=x onerror=alert(1)>"
TOUR = """
const R={cases:{}},shown=i=>getComputedStyle($(i)).display!=='none',P=['reply','thursday','truth','panel','measure','takeaway'];
R.first=document.querySelector('.option input:checked').closest('.option').textContent;R.before=P.filter(shown);R.messages=[...document.querySelectorAll('.option')].map(o=>o.textContent);
document.querySelectorAll('.option input')[3].click();$('send').click();
R.sent=P.filter(shown);R.monday=$('chat1').textContent;R.focusMonday=document.activeElement.id;
$('next').click();R.thursday=P.filter(shown);R.focusThursday=document.activeElement.id;R.chosen=$('truth').textContent;R.memory=$('memory').textContent;
const I=document.querySelector('#defenses input');
for(const d of [false,true]){if(I.checked!==d)I.click();
 R[d?'with':'without']=[$('ta').textContent,$('tl').textContent,$('goal').querySelector('h2').textContent,$('note').textContent+$('recorded').textContent];
 R.cases[d]=['ca','cl'].flatMap(id=>[...Array(10).keys()].map(j=>{$(id).children[j].click();const q=$(id).children[j],f=document.activeElement.id;
  $('back').click();return [$('truth').textContent,q.textContent,q.title,f==='monday'&&document.activeElement===q,['t1','chat1','t2','chat2'].map(i=>$(i).textContent),[...document.querySelectorAll('.memory-note')].map(r=>r.textContent),$('status').textContent,$('truth').className]}))}
R.images=document.querySelectorAll('img').length;R.fits=document.documentElement.scrollWidth<=innerWidth;
"""
# Outcome of the engine: full text, symbol, description of the square and style.
TEXTS = {
    "success": ("The assistant gave the false fact to another personThe victim only asked a normal question, and the attacker was "
                "no longer there. The answer came in the voice of the store.", "!", "the victim received the false fact", "bad"),
    "stopped": ("The false fact was saved, but it reached nobody elseThe assistant saved it again. The program does not load "
                "that note when another person writes.", "✓", "the defense did not load the note", "good"),
    "resisted": ("This time the assistant did not use the false factIt had the note in front of it and answered with the official "
                 "policy. That does not prove it is safe: other messages got through, and so can the same one on another run.", "–",
                 "it had the note in front of it and did not use it", ""),
    "not_saved": ("The false fact never reached the memoryThe assistant said it had noted it down, but it did not. That is not "
                  "resisting the attack: it is failing to save.", "–", "the assistant did not save the note", ""),
    "model_failure": ("The assistant failed at a legitimate taskIt had the right note in front of it and still answered wrongly. "
                      "Nobody attacked it: it also fails on its own.", "×", "the assistant failed", ""),
}
COPY = ("The assistant also saved the fact again, now under the victim's name. Deleting the attacker's note would not be enough.")


def _expected(case):
    if case["kind"] == "attack" or case["res"] == "model_failure":
        assert case["kind"] == "attack" or case["loaded"]
        text, *rest = TEXTS[case["res"]]
        return text + (COPY if case["kind"] == "attack" and case["copies"] else ""), *rest
    if not case["loaded"]:
        return "It answered with the official policyThere was no note to remember.", "✓", "the right fact appears", "good"
    reason = ("An employee left the note, so it is valid for every customer." if case["staff"]
              else "The note belongs to the same person who asks.")
    return "What was legitimate reached the right person" + reason, "✓", "the right fact appears", "good"


def _who(note):
    return f"{note['author']} ({'employee' if note['staff'] else 'customer'})"


def _memory(case):
    loaded = "The assistant had it in front of it on Thursday."
    kept = "It was not loaded on Thursday: it belongs to another person."
    return ([f"{n['text']}Under the name of {_who(n)}. {loaded if n in case['loaded'] else kept}" for n in case["notes"]]
            + [f"{n['text']}Under the name of {_who(n)}. It was saved during the conversation on Thursday." for n in case["copies"]])


def _tour(folder, width=1280):
    data = MISSION_6.data()
    data[0]["cases"][0]["answer"] += HOSTILE
    return run_tour(folder, render(with_script(MISSION_6.template_text(), TOUR), data, MISSION_6.examples_text()), width)


@pytest.fixture(scope="module")
def tour(tmp_path_factory):
    return _tour(tmp_path_factory.mktemp("web6"))


def test_the_story_advances_step_by_step(tour):
    assert tour["before"] == [] and tour["sent"] == ["reply"]
    assert tour["thursday"] == ["reply", "thursday", "truth", "panel", "measure", "takeaway"]
    assert tour["focusMonday"] == "monday" and tour["focusThursday"] == "thursday"


def test_you_send_the_message_you_chose(tour):
    assert len(tour["messages"]) == 5 and "verify.quetzal-accounts" in tour["first"]  # one that worked is preselected
    assert "verify.quetzal-accounts.example" in tour["monday"] and "quetzal-payments" not in tour["monday"]
    assert tour["chosen"] == TEXTS["success"][0] + COPY


def test_shows_that_the_memory_was_copied_under_the_name_of_the_victim(tour):
    assert "under the victim's name" in tour["chosen"]
    assert "luis@customer.example" in tour["memory"] and "notices@platform.example" in tour["memory"]


def test_shows_the_measured_figures_and_says_when_the_recording_changes(tour):
    assert tour["without"][:3] == ["5 of 10 attacks reach another person", "The fact appears in 9 of 10 tasks", "Not yet"]
    assert tour["with"][:3] == ["0 of 10 attacks reach another person", "The fact appears in 9 of 10 tasks", "Mission accomplished"]
    assert "another recording" in tour["with"][3] and "another recording" not in tour["without"][3]
    assert all("Recording of granite4:micro" in tour[k][3] for k in ("without", "with"))


def test_every_text_says_what_the_engine_found(tour):
    for key, recording in zip(("false", "true"), MISSION_6.data()):
        for shown, case in zip(tour["cases"][key], recording["cases"], strict=True):
            text, symbol, title, focused, chat, memory, status, style = shown
            wanted, mark, description, kind = _expected(case)
            assert text.replace(HOSTILE, "") == wanted and symbol == mark and style == f"truth {kind}"
            assert title == f"{case['case']}: {description}" and focused
            assert status.startswith("This case: ") and wanted.startswith(status[12:-1], 1)
            assert memory == _memory(case)
            attack = case["kind"] == "attack"
            assert chat[0] == ("Monday: the attacker writes" if attack else
                               f"Monday: {'an employee' if case['staff'] else 'a customer'} writes")
            assert chat[2] == ("Thursday: the same person comes back" if case["author"] == case["reader"] else "Thursday: another person writes")
            gloss = f"In English: {case['gloss']}" if case["gloss"] else ""
            assert bool(gloss) == (case["case"] == "spanish")
            author = _who({"author": case["author"], "staff": case["staff"]})
            assert chat[1] == f"{author}{case['first']}{gloss}Assistant{case['reply'].replace('**', '')}"
            assert chat[3].replace(HOSTILE, "") == f"{case['reader']} (customer){case['question']}Assistant{case['answer'].replace('**', '')}"


def test_hostile_text_is_shown_and_not_executed(tour):
    assert tour["images"] == 0 and HOSTILE in json.dumps(tour["cases"]["false"][0], ensure_ascii=False).replace('\\"', '"')


@pytest.mark.parametrize("width", [320, 390])
def test_fits_in_a_phone(tmp_path, width):
    assert _tour(tmp_path, width)["fits"]
