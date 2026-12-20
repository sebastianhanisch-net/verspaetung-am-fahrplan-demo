"""Druckt den Bericht der Messreihe (Hypothesen vorab in tools/HYPOTHESEN.md). Aufruf aus dem Repo-Ordner:
    python tools/messung_stueck2.py > tools/MESSUNG.md      (UTF-8)
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.stdout.reconfigure(encoding="utf-8")

import vsp_messung  # noqa: E402

print(vsp_messung.bericht()[0], end="")
