"""Opens a page in a windowless Chrome or Edge, runs a tour and returns what it noted down."""

import base64
import json
import os
import re
import shutil
import subprocess
import time
from pathlib import Path

import pytest

REPORT = "\nconsole.log('LAB '+btoa(unescape(encodeURIComponent(JSON.stringify(R)))));\n"


def _browser() -> str | None:
    names = ("google-chrome", "chrome", "chromium", "chromium-browser", "msedge", "microsoft-edge")
    paths = [Path(root) / tail for root in (os.environ.get("PROGRAMFILES", ""), os.environ.get("PROGRAMFILES(X86)", "")) if root
             for tail in ("Google/Chrome/Application/chrome.exe", "Microsoft/Edge/Application/msedge.exe")]
    paths.append(Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"))
    return next((found for n in names if (found := shutil.which(n))), None) or next((str(p) for p in paths if p.exists()), None)


def with_script(template: str, script: str) -> str:
    """Adds the tour to the page's own script, so that the content policy allows it."""
    head, tail = template.rsplit("</script>", 1)
    return f"{head}{script}{REPORT}</script>{tail}"


def run_tour(folder: Path, html_text: str, width: int = 1280) -> dict:
    browser = _browser()
    if not browser:
        if os.environ.get("CI"):
            pytest.fail("en CI hace falta Chrome o Edge")
        pytest.skip("Chrome or Edge not found")
    page, narrow, log = folder / "web.html", folder / "estrecha.html", folder / "chrome.log"
    page.write_text(html_text, encoding="utf-8", newline="\n")
    # Chrome does not allow windows as narrow as a phone
    narrow.write_text(f'<iframe src="web.html" style="border:0;height:800px;width:{width}px">', encoding="utf-8")
    # On Windows, Chrome returns before finishing and does not write to standard output: its log is read instead.
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-sandbox", "--enable-logging",
                    f"--log-file={log}", f"--user-data-dir={folder / 'perfil'}", f"--window-size={max(width, 600)},900",
                    f"--screenshot={folder / 'web.png'}", (narrow if width < 500 else page).as_uri()],
                   capture_output=True, timeout=60)
    text = ""
    for _ in range(150):
        text = log.read_text(encoding="utf-8", errors="replace") if log.exists() else ""
        if found := re.search(r"LAB ([A-Za-z0-9+/=]+)", text):
            return json.loads(base64.b64decode(found[1]))
        if "Uncaught" in text:
            break
        time.sleep(0.2)
    pytest.fail(f"the page did not finish the tour:\n{text[-2000:]}")
