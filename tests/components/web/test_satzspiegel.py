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


#: 0.35.0 (KT-1 2026-12-19): bis Fensterbreite 1366 px (iPad quer) wie bisher 32/36/40em, darueber waechst die
#: Lesespalte mit dem Fenster bis zur Obergrenze.
_STUFEN_0_35 = [
    ("schmal", "clamp(32em, calc(32em + (100vw - 1366px) * 1), 40em)"),
    ("normal", "clamp(36em, calc(36em + (100vw - 1366px) * 1.2), 46em)"),
    ("breit", "clamp(40em, calc(40em + (100vw - 1366px) * 1.4), 54em)"),
]


def test_satz_tokens_aus_spec():
    assert TOKENS["web.satz.text"] == _STUFEN_0_35[1][1]
    assert [
        (k.removeprefix("web.satz.text-stufen."), v)
        for k, v in TOKENS.items()
        if k.startswith("web.satz.text-stufen.")
    ] == _STUFEN_0_35
    assert TOKENS["web.satz.text-stufen.normal"] == TOKENS["web.satz.text"]
    assert TOKENS["web.satz.wachsen-ab"] == "1366px"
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
            " rand: document.querySelector('.mn-satz__rand').getBoundingClientRect().width,"
            " links: document.querySelector('.mn-satz > p').getBoundingClientRect().left,"
            " rechts: document.querySelector('.mn-satz__rand').getBoundingClientRect().right})"
        )
    finally:
        ctx.close()


def test_randspalte_laeuft_nie_ueber(seite_laden):
    """Schutzgut falsche Information: ueber `web.satz.umbruch` drueckte das Raster die Randspalte auf 0–118 px,
    die Seite lief seitlich ueber (iPad hochkant 768 px, Review 0.31.1). Die Randspalte behaelt ihre Mindestbreite,
    die Lesespalte gibt nach."""
    for breite in (761, 768, 820, 900, 1024, 1470, 1920):
        for schrift, text in (
            ("17px", TOKENS["web.satz.text"]),
            ("19.125px", TOKENS["web.satz.text"]),
            ("21.25px", TOKENS["web.satz.text-stufen.breit"]),
        ):
            m = _rand_messung(seite_laden, breite, schrift, text)
            assert m["scroll"] <= m["fenster"], (breite, schrift, text, m)
            assert m["rand"] >= 160, (breite, schrift, text, m)


def test_randspalte_bleibt_in_der_werkbreite(seite_laden):
    """Schutzgut falsche Information (Critic 0.35.0): mit Schrift sehr gross und Zeilenbreite breit wurde die
    Lesespalte ab rund 1510 px breiter als Werkbreite minus Spalt minus Randspalte; das Raster wuchs ueber die
    Werkbreite, der Inhalt stand links vor der Kopfkante. Lesespalte und Randspalte bleiben in der Werkbreite."""
    for breite in (1470, 1600, 1920, 2560):
        for schrift in ("17px", "21.25px"):
            m = _rand_messung(
                seite_laden, breite, schrift, TOKENS["web.satz.text-stufen.breit"]
            )
            kante = (breite - 1280) / 2
            assert m["links"] >= kante - 0.5, (breite, schrift, m)
            assert m["rechts"] <= breite - kante + 0.5, (breite, schrift, m)


def _lesespalte(seite_laden, breite: int, stufe: str, schrift: str = "17px") -> float:
    """Breite der Lesespalte (Anker Mitte, ohne Werkbreite) in px bei `breite` px Fenster und Stufe `stufe`."""
    from mn_design_system.components.web import (
        render_breite_css,
        render_satzspiegel_css,
    )

    css = (
        render_satzspiegel_css()
        + render_breite_css()
        + f" body {{ margin: 0; font-size: {schrift}; }}"
    )
    koerper = (
        '<main class="mn-satz"><p id="lese">Lesetext ' + "Wort " * 200 + "</p></main>"
    )
    ctx, page = seite_laden(koerper, css, breite=breite)
    try:
        if stufe != "normal":
            page.evaluate(
                f"document.documentElement.setAttribute('data-breite', '{stufe}')"
            )
        return page.evaluate(
            "document.getElementById('lese').getBoundingClientRect().width"
        )
    finally:
        ctx.close()


def test_lesespalte_waechst_erst_ueber_dem_ipad(seite_laden):
    """Schutzgut falsche Information (KT-1 2026-12-19: „auf dem iPad gut, auf dem Mac viel zu schmal“): bis 1366 px
    Fenster (iPad quer 1180) bleibt die Lesespalte bei 32/36/40em, darueber waechst sie mit dem Fenster
    (MacBook 1470 px) bis zur Obergrenze 40/46/54em. Gemessen im Browser mit dist/css/tokens.css."""
    soll = {
        # Fenster: (Schmal, Normal, Breit) in px bei 17px Grundschrift
        1024: (544, 612, 680),
        1180: (544, 612, 680),
        1366: (544, 612, 680),
        1470: (648, 736.8, 825.6),
        2560: (680, 782, 918),
    }
    for breite, (schmal, normal, breit) in soll.items():
        ist = tuple(
            _lesespalte(seite_laden, breite, s) for s in ("schmal", "normal", "breit")
        )
        for w, i in zip((schmal, normal, breit), ist, strict=True):
            assert abs(i - w) < 0.6, (breite, (schmal, normal, breit), ist)


def test_lesespalte_groessere_schrift_ipad_unveraendert(seite_laden):
    """Die Stufen bleiben in em: bei groesserer Schrift (Schriftregler gross) waechst die Spalte in px wie bisher."""
    assert abs(_lesespalte(seite_laden, 1180, "normal", "19.125px") - 36 * 19.125) < 0.6
