"""Walks through the checklist in a real browser."""

import re

import pytest

from lab.webdata import CHECKLIST, render
from tests.web_tour import run_tour, with_script

TOUR = """
const R={},shown=e=>getComputedStyle(e).display!=='none',pick=(i,v)=>document.querySelector('input[name=a'+i+'][value='+v+']').click();
const whys=()=>asks.map(a=>shown(a.querySelector('.why'))),result=()=>[shown($('result')),$('count').textContent,$('result').className,[...$('todo').children].map(x=>x.textContent)];
R.start=[whys(),result()[0]];
for(let i=0;i<asks.length-1;i++)pick(i,'yes');R.almost=result()[0];
pick(asks.length-1,'yes');R.good=[whys(),result()];
pick(0,'no');pick(2,'unsure');R.mixed=[whys(),result()];
R.fits=document.documentElement.scrollWidth<=innerWidth;
"""


@pytest.mark.parametrize("width", [320, 1280])
def test_the_checklist_lists_what_was_not_a_yes(tmp_path, width):
    tour = run_tour(tmp_path, render(with_script(CHECKLIST.template_text(), TOUR), [], {}), width)
    assert not any(tour["start"][0]) and not tour["start"][1] and not tour["almost"]
    assert not any(tour["good"][0]) and tour["good"][1] == [True, "You have the basics covered", "truth good", []]
    whys, (shown, count, style, todo) = tour["mixed"]
    assert [i for i, on in enumerate(whys) if on] == [0, 2]
    assert shown and count == "2 of 11 to work on" and style == "truth bad"
    tasks = re.findall(r'data-do="(.*?)"', CHECKLIST.template_text())
    assert todo == [tasks[0], tasks[2]] and tour["fits"]
