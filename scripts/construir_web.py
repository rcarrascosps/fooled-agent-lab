"""Reconstruye web/mision-9.html a partir de las grabaciones, los ejemplos y la plantilla."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from lab.webdata import PAGE, build  # noqa: E402

PAGE.write_text(build(), encoding="utf-8", newline="\n")
print(f"Lista: {PAGE}")
