"""Schriftregler: Stufen-CSS, Knoepfe im Profilmenue, Skript (0.30.0, KT-1 2026-12-16)."""

from __future__ import annotations

import re

from mn_design_system.components._patterns.contracts import ProfilMenueInput
from mn_design_system.components.web import (
    SCHRIFT_STUFEN,
    render_profilmenue_html,
    render_schema_js,
    render_schrift_css,
)
from mn_design_system.tokens import get


def _bloecke(css: str) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """(Rechner, Telefon): je Stufe die gesetzten --web-text-*-Werte."""
    rechner, telefon = {}, {}
    for m in re.finditer(
        r'(@media \(max-width: [^)]*\) \{\s*)?:root\[data-schrift="([a-z-]+)"\] \{([^}]*)\}',
        css,
    ):
        werte = dict(re.findall(r"--web-text-([a-z0-9]+):\s*([0-9]+px);", m[3]))
        (telefon if m[1] else rechner)[m[2]] = werte
    return rechner, telefon


def test_stufen_aus_den_tokens():
    assert [w for w, _, _ in SCHRIFT_STUFEN] == ["normal", "gross", "sehr-gross"]
    assert [n for _, n, _ in SCHRIFT_STUFEN] == ["Normal", "Groß", "Sehr groß"]
    assert [f for _, _, f in SCHRIFT_STUFEN] == [
        get(f"web.schrift.{w}") for w, _, _ in SCHRIFT_STUFEN
    ]


def test_css_skaliert_jede_stufe_auf_rechner_und_telefon():
    rechner, telefon = _bloecke(render_schrift_css())
    assert (
        set(rechner) == set(telefon) == {"gross", "sehr-gross"}
    )  # normal braucht keinen Block
    for wert, _, faktor in SCHRIFT_STUFEN[1:]:
        assert len(rechner[wert]) == 8
        body = float(get("web.text.body").removesuffix("px"))
        assert rechner[wert]["body"] == f"{int(body * faktor + 0.5)}px"
        # am Telefon wird die kleinere Ueberschrift vergroessert, nicht die des Rechners
        assert telefon[wert]["h1"] == f"{int(27 * faktor + 0.5)}px"
        assert telefon[wert]["body"] == rechner[wert]["body"]


def test_profilmenue_traegt_die_schriftwahl():
    menue = render_profilmenue_html(ProfilMenueInput(profil_href="/start/profil/"))
    wahl = re.findall(
        r'<button[^>]*data-schrift-wahl="([a-z-]+)"[^>]*>([^<]*)</button>', menue
    )
    assert wahl == [
        ("normal", "Normal"),
        ("gross", "Groß"),
        ("sehr-gross", "Sehr groß"),
    ]
    knoepfe = re.findall(r"<button[^>]*data-schrift-wahl[^>]*>", menue)
    assert sum('aria-pressed="true"' in k for k in knoepfe) == 1
    assert "Schriftgröße" in menue
    # die Darstellung bleibt unveraendert davor
    assert menue.index("data-schema-wahl") < menue.index("data-schrift-wahl")


def test_schema_js_bedient_die_schrift():
    js = render_schema_js()
    assert "data-schrift-wahl" in js and "data-schrift" in js
    assert "innerHTML" not in js and "eval(" not in js
