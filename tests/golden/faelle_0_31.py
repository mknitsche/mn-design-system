"""Golden-Faelle fuer Satzspiegel und Ansicht-Modul, 0.31.0 (Spec Satzspiegel KT-1 2026-12-18).

Zwei Dateien, zwei Beweise:

- ``0_30_0_ansicht.json`` haelt die Ausgabe der Renderer, die 0.31.0 erweitert (Profilmenue, Schema-Skript,
  Schriftregler), so wie v0.30.0 sie lieferte. ``BESTAND`` ruft sie OHNE neue Argumente auf; der Test prueft
  byte-gleich dagegen (streng additiv: mkn-desk.com und Potentialentfaltung bauen beim Heben des Pins gleich).
  ``erzeuge_0_31.py bestand`` schreibt die Datei — NUR gegen Tag ``v0.30.0`` laufen lassen.
- ``0_31_0_satzspiegel.json`` haelt die Ausgabe der neuen Renderer (``NEU``). ``erzeuge_0_31.py neu`` schreibt
  sie; neu erzeugen nur bei einer gewollten Aenderung des Satzspiegels oder des Ansicht-Moduls.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path

from mn_design_system.components._patterns.contracts import ProfilMenueInput
from mn_design_system.components.web import (
    render_profilmenue_css,
    render_profilmenue_html,
    render_schema_js,
    render_schrift_css,
)

BESTAND_DATEI = Path(__file__).with_name("0_30_0_ansicht.json")
NEU_DATEI = Path(__file__).with_name("0_31_0_satzspiegel.json")


def _menue() -> ProfilMenueInput:
    return ProfilMenueInput(profil_href="/start/profil/")


BESTAND: dict[str, Callable[[], str]] = {
    "profilmenue_html": lambda: render_profilmenue_html(_menue()),
    "profilmenue_html_inline": lambda: render_profilmenue_html(
        _menue(), inline_css=True
    ),
    "profilmenue_css": render_profilmenue_css,
    "schema_js": render_schema_js,
    "schrift_css": render_schrift_css,
}


def _neu() -> dict[str, Callable[[], str]]:
    # Erst hier importiert: gegen v0.30.0 (BESTAND erzeugen) gibt es diese Renderer noch nicht.
    from mn_design_system.components.web import (
        render_ansicht_css,
        render_ansicht_html,
        render_ansicht_js,
        render_breite_css,
        render_satzspiegel_css,
        render_schema_ansicht_js,
    )

    return {
        "satzspiegel_css": render_satzspiegel_css,
        "breite_css": render_breite_css,
        "ansicht_css": render_ansicht_css,
        "ansicht_html": render_ansicht_html,
        "ansicht_js": render_ansicht_js,
        "profilmenue_html_breite": lambda: render_profilmenue_html(
            _menue(), breite=True
        ),
        "schema_ansicht_js": render_schema_ansicht_js,
    }


def lade(datei: Path) -> dict[str, str]:
    return json.loads(datei.read_text(encoding="utf-8"))


def schreibe(datei: Path, faelle: dict[str, Callable[[], str]]) -> None:
    datei.write_text(
        json.dumps({n: f() for n, f in faelle.items()}, ensure_ascii=False, indent=1)
        + "\n",
        encoding="utf-8",
    )
