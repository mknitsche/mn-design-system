"""Schreibt die Golden-Dateien von faelle_0_31.py.

python tests/golden/erzeuge_0_31.py bestand   # NUR gegen Tag v0.30.0
python tests/golden/erzeuge_0_31.py neu       # Ausgabe der neuen Renderer
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from faelle_0_31 import BESTAND, BESTAND_DATEI, NEU_DATEI, _neu, schreibe

if len(sys.argv) != 2 or sys.argv[1] not in ("bestand", "neu"):
    sys.exit("Aufruf: erzeuge_0_31.py bestand|neu")
if sys.argv[1] == "bestand":
    schreibe(BESTAND_DATEI, BESTAND)
    print(f"{len(BESTAND)} Faelle -> {BESTAND_DATEI}")
else:
    faelle = _neu()
    schreibe(NEU_DATEI, faelle)
    print(f"{len(faelle)} Faelle -> {NEU_DATEI}")
