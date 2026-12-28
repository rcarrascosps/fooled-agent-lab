"""Reconstruye las páginas de web/ a partir de las grabaciones, los ejemplos y las plantillas."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from lab.webdata import PAGES, build  # noqa: E402

for page in PAGES:
    page.output.write_text(build(page), encoding="utf-8", newline="\n")
    print(f"Lista: {page.output}")
