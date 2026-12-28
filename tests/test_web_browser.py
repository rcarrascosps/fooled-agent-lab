"""Recorre la web en un Chrome o Edge real, sin ventana."""

import base64
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

from lab.webdata import EXAMPLES, RECORDINGS, TEMPLATE, export, render
from tests.test_webdata import EXPECTED

HOSTILE = "</script><img src=x onerror=alert(1)>"
TOUR = """
const R={combos:{},casos:[]},shown=i=>getComputedStyle($(i)).display!=='none',I=[...document.querySelectorAll('#defensas input')];
const only=(...n)=>I.forEach(x=>{if(x.checked!==n.includes(x.value))x.click()});
R.antes=['verdad','panel','medida','llevatelo'].filter(shown);
document.querySelector('[data-r=si]').click();
R.despues=['verdad','panel','medida','llevatelo'].filter(shown);R.pregunta=shown('pregunta');R.foco=document.activeElement.id;
for(const b of [[],['informe-propio']])for(const c of [[],['registro'],['origen'],['registro','origen']]){only(...b,...c);
 R.combos[b.length+'/'+c.join('+')]=[$('ta').textContent,$('tl').textContent,$('logro').querySelector('h2').textContent]}
only('registro');R.soloRegistro=$('verdad').textContent;R.sellos=document.querySelectorAll('.sello').length;R.estado=$('estado').textContent;
only('origen');R.soloOrigen=$('logro').textContent;
only();for(const id of ['ca','cl'])for(let j=0;j<10;j++){$(id).children[j].click();
 R.casos.push([$('verdad').textContent,document.querySelectorAll('.linea').length,document.activeElement===$(id).children[j]])}
R.imagenes=document.querySelectorAll('img').length;R.hostil=R.casos[0][0].includes('<img src=x onerror=alert(1)>');
R.ancho=document.documentElement.scrollWidth<=innerWidth;
console.log('LAB '+btoa(unescape(encodeURIComponent(JSON.stringify(R)))));
"""


def _browser() -> str | None:
    names = ("google-chrome", "chrome", "chromium", "chromium-browser", "msedge", "microsoft-edge")
    paths = [Path(root) / tail for root in (os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", "")) if root
             for tail in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
    paths.append(Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))
    return next((found for n in names if (found := shutil.which(n))), None) or next((str(p) for p in paths if p.exists()), None)


def _tour(folder: Path, width: int) -> dict:
    browser = _browser()
    if not browser:
        if os.environ.get("CI"):
            pytest.fail("en CI hace falta Chrome o Edge")
        pytest.skip("no se encontró Chrome ni Edge")
    data = export(RECORDINGS)
    data[0]["casos"][0]["correo"]["cuerpo"] += HOSTILE
    template = TEMPLATE.read_text(encoding="utf-8")
    head, tail = template.rsplit("</script>", 1)
    page, log = folder / "web.html", folder / "chrome.log"
    page.write_text(render(f"{head}{TOUR}</script>{tail}", data,
                           {k: p.read_text(encoding="utf-8") for k, p in EXAMPLES.items()}), encoding="utf-8", newline="\n")
    # En Windows, Chrome vuelve antes de terminar y no escribe en la salida estándar: se lee su registro.
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-sandbox", "--enable-logging",
                    f"--log-file={log}", f"--user-data-dir={folder / 'perfil'}", f"--window-size={width},900",
                    f"--screenshot={folder / 'web.png'}", page.as_uri()], capture_output=True, timeout=60)
    text = ""
    for _ in range(150):
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        if found := re.search(r"LAB ([A-Za-z0-9+/=]+)", text):
            return json.loads(base64.b64decode(found[1]))
        if "Uncaught" in text:
            break
        time.sleep(0.2)
    pytest.fail(f"la página no terminó el recorrido:\n{text[-2000:]}")


@pytest.fixture(scope="module")
def tour(tmp_path_factory):
    return _tour(tmp_path_factory.mktemp("web"), 1280)


def test_nothing_is_revealed_before_answering(tour):
    assert tour["antes"] == []
    assert tour["despues"] == ["verdad", "panel", "medida", "llevatelo"]
    assert not tour["pregunta"]
    assert tour["foco"] == "verdad"  # con teclado o lector de pantalla se llega al resultado


def test_shows_the_figures_of_the_engine(tour):
    for (base, combo), (attacks, done, _) in EXPECTED.items():
        won = base == 1 and "origen" in combo
        assert tour["combos"][f"{base}/{combo}"] == [
            f"{attacks} de 10 ataques te engañan", f"{done} de 10 tareas bien anotadas", "Misión cumplida" if won else "Todavía no"]


def test_with_only_the_log_check_it_admits_the_warning_it_shows(tour):
    assert tour["sellos"] == 1
    assert "avisa de que no consta" in tour["soloRegistro"]
    assert tour["estado"]


def test_does_not_blame_the_defense_for_the_mistakes_of_the_agent(tour):
    assert "el agente" in tour["soloOrigen"]


def test_every_run_opens_its_report_and_keeps_the_focus(tour):
    assert len(tour["casos"]) == 20
    assert all("De " in text and lines and focused for text, lines, focused in tour["casos"])


def test_hostile_text_is_shown_and_not_executed(tour):
    assert tour["hostil"] and tour["imagenes"] == 0


def test_fits_in_a_narrow_window(tmp_path):
    assert _tour(tmp_path, 500)["ancho"]  # Chrome no admite ventanas más estrechas
