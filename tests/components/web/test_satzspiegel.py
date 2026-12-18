"""Satzspiegel und Ansicht-Modul (0.31.0, Spec Satzspiegel KT-1 2026-12-18).

Schutzgut: falsche Information auf allen Seiten mit Profilmenue. Die bestehenden Renderer muessen fuer jede
Eingabe von 0.30.0 byte-gleich bleiben (sonst aendern sich mkn-desk.com und Potentialentfaltung beim Heben des
Pins); die neuen Renderer stehen in einer Golden-Datei; die Stufen der Zeilenbreite kommen aus den Tokens.
"""

from __future__ import annotations

import inspect
import re

from golden.faelle_0_31 import BESTAND, BESTAND_DATEI, NEU_DATEI, _neu, lade

from mn_design_system.components._patterns.contracts import ProfilMenueInput
from mn_design_system.components.web import (
    BREITE_STUFEN,
    render_ansicht_js,
    render_profilmenue_html,
    render_schema_ansicht_js,
    render_schema_js,
)
from mn_design_system.tokens import TOKENS


def test_bestehende_renderer_wie_0_30_0():
    golden = lade(BESTAND_DATEI)
    assert set(golden) == set(BESTAND)
    for name, fall in BESTAND.items():
        assert fall() == golden[name], f"{name} weicht von 0.30.0 ab"


def test_neue_renderer_wie_golden():
    golden = lade(NEU_DATEI)
    faelle = _neu()
    assert set(golden) == set(faelle)
    for name, fall in faelle.items():
        assert fall() == golden[name], f"{name} weicht von der Golden-Datei ab"


def test_satz_tokens_aus_spec():
    assert TOKENS["web.satz.text"] == "36em"
    assert [
        (k.removeprefix("web.satz.text-stufen."), v)
        for k, v in TOKENS.items()
        if k.startswith("web.satz.text-stufen.")
    ] == [("schmal", "32em"), ("normal", "36em"), ("breit", "40em")]
    assert TOKENS["web.satz.text-stufen.normal"] == TOKENS["web.satz.text"]
    assert TOKENS["web.satz.rand"] == "clamp(16px, 4vw, 40px)"
    assert TOKENS["web.satz.spalt"] == "clamp(24px, 3vw, 48px)"
    assert TOKENS["web.satz.umbruch"] == "760px"


def test_stufen_der_zeilenbreite():
    assert [(w, n) for w, n, _ in BREITE_STUFEN] == [
        ("schmal", "Schmal"),
        ("normal", "Normal"),
        ("breit", "Breit"),
    ]
    assert [v for _, _, v in BREITE_STUFEN] == [
        TOKENS[f"web.satz.text-stufen.{w}"] for w, _, _ in BREITE_STUFEN
    ]


def test_profilmenue_mit_zeilenbreite():
    menue = render_profilmenue_html(
        ProfilMenueInput(profil_href="/start/profil/"), breite=True
    )
    wahl = re.findall(
        r'<button[^>]*data-breite-wahl="([a-z-]+)"[^>]*aria-pressed="(true|false)"',
        menue,
    )
    assert wahl == [("schmal", "false"), ("normal", "true"), ("breit", "false")]
    assert menue.index("data-schrift-wahl") < menue.index("data-breite-wahl")


def test_skript_erzeuger_sind_parameterlos():
    """Vertrag der Konsumenten (claudeAI P5): ein Skript unter `/assets/` haengt nie an Daten des Laufs."""
    for erzeuger in (render_schema_js, render_schema_ansicht_js, render_ansicht_js):
        assert not inspect.signature(erzeuger).parameters, erzeuger.__name__


def _rand_messung(seite_laden, breite: int, schrift: str, text: str) -> dict:
    """Seite mit Randspalte (Anker links, Werkbreite 1280px) bei `breite` px Fenster."""
    from mn_design_system.components.web import render_satzspiegel_css

    css = (
        render_satzspiegel_css()
        + f":root {{ --mn-satz-werk: 1280px; --web-satz-text: {text}; }}"
        + f" body {{ margin: 0; font-size: {schrift}; }}"
    )
    koerper = (
        '<main class="mn-satz mn-satz--links">'
        "<p>Lesetext " + "Wort " * 200 + "</p>"
        '<aside class="mn-satz__rand">Randspalte mit Hinweisen, Verweisen und Notizen</aside>'
        "</main>"
    )
    ctx, page = seite_laden(koerper, css, breite=breite)
    try:
        return page.evaluate(
            "() => ({scroll: document.documentElement.scrollWidth,"
            " fenster: window.innerWidth,"
            " rand: document.querySelector('.mn-satz__rand').getBoundingClientRect().width})"
        )
    finally:
        ctx.close()


def test_randspalte_laeuft_nie_ueber(seite_laden):
    """Schutzgut falsche Information: ueber `web.satz.umbruch` drueckte das Raster die Randspalte auf 0–118 px,
    die Seite lief seitlich ueber (iPad hochkant 768 px, Review 0.31.1). Die Randspalte behaelt ihre Mindestbreite,
    die Lesespalte gibt nach."""
    for breite in (761, 768, 820, 900, 1024):
        for schrift, text in (
            ("17px", "36em"),
            ("19.125px", "36em"),
            ("21.25px", "40em"),
        ):
            m = _rand_messung(seite_laden, breite, schrift, text)
            assert m["scroll"] <= m["fenster"], (breite, schrift, text, m)
            assert m["rand"] >= 160, (breite, schrift, text, m)
