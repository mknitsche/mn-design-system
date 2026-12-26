"""Unterleiste ohne Gruppen bis sieben Reiter (0.44.0): schieben, Randhinweis, aktiver Reiter im Blick.

In Chromium und WebKit: Safari kennt ``scroll-initial-target`` nicht und braucht das Skript.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

import mn_design_system
from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

_TOKENS = Path(mn_design_system.__file__).parents[1] / "dist" / "css" / "tokens.css"
_KURZ = ["Heute", "Aufgaben", "Projekte", "Notizen", "Ablage", "Skizzen", "Suche"]
_LANG = [f"{n} und mehr" for n in _KURZ]


def _leiste(namen: list[str], aktiv: int = 0) -> c.SubNavInput:
    return c.SubNavInput(
        tier=c.WebTier.ATELIER,
        form="kompakt",
        tabs=[
            c.SubNavTab(label=n, href=f"/{i}/", active=i == aktiv)
            for i, n in enumerate(namen)
        ],
    )


def test_acht_reiter_ohne_gruppen_werden_abgewiesen():
    with pytest.raises(ValidationError, match="sieben"):
        _leiste([*_KURZ, "Archiv"])


@pytest.mark.parametrize("gruppen", [None, []])
def test_sieben_reiter_ohne_gruppen_sind_erlaubt(gruppen):
    basis = _leiste(_KURZ)
    c.SubNavInput(**{**basis.model_dump(), "gruppen": gruppen})


def test_mit_gruppen_bleibt_es_bei_fuenf():
    with pytest.raises(ValidationError, match="fuenf"):
        c.SubNavInput(
            tier=c.WebTier.ATELIER,
            form="kompakt",
            tabs=_leiste(_KURZ[:5]).tabs,
            gruppen=[
                c.SubNavGruppe(label="G", tabs=[c.SubNavTab(label="A", href="/a/")])
            ],
        )


@pytest.fixture(scope="module", params=("chromium", "webkit"))
def motor(request):
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            b = getattr(p, request.param).launch()
        except sync_api.Error as exc:
            pytest.skip(f"{request.param} fehlt — Wirkung UNGEPRUEFT ({exc!s:.80})")
        yield b
        b.close()


_MESSEN = """() => {
  const i = document.querySelector('.mn-sub-nav__inner'), rand = i.getBoundingClientRect();
  const tabs = [...i.querySelectorAll('.mn-sub-nav__tab')].map((t) => t.getBoundingClientRect());
  const an = i.querySelector('.is-active').getBoundingClientRect();
  return {
    schieben: i.scrollWidth > i.clientWidth + 1,
    gerollt: i.scrollLeft,
    zeilen: new Set(tabs.map((t) => Math.round(t.top))).size,
    hoehe: Math.min(...tabs.map((t) => t.height)),
    schrift: parseFloat(getComputedStyle(i.querySelector('.mn-sub-nav__tab')).fontSize),
    aktiv_im_blick: an.left >= rand.left - 1 && an.right <= rand.right + 1,
    seite_breiter: document.documentElement.scrollWidth > innerWidth,
  };
}"""


@pytest.fixture
def messen(motor, tmp_path):
    kontexte = []

    def oeffnen(eingabe: c.SubNavInput, breite: int):
        ctx = motor.new_context(viewport={"width": breite, "height": 800})
        kontexte.append(ctx)
        css = (
            _TOKENS.read_text(encoding="utf-8")
            + w.render_font_face(w.web_font_dir().as_uri() + "/")
            + w.render_foundation_css()
            + w.render_sub_nav_css(kompakt=True)
            + "body { margin: 0; }"
        )
        datei = tmp_path / "seite.html"
        datei.write_text(
            '<!doctype html><html lang="de"><meta charset="utf-8">'
            f"<style>{css}</style><script>{w.render_sub_nav_js()}</script>"
            f"<body>{w.render_sub_nav_html(eingabe)}</body></html>",
            encoding="utf-8",
        )
        s = ctx.new_page()
        s.goto(datei.as_uri())
        s.evaluate("() => document.fonts.ready")
        return s

    yield oeffnen
    for ctx in kontexte:
        ctx.close()


def test_kurze_namen_passen_am_telefon_ganz_hinein(messen):
    m = messen(_leiste(_KURZ), 393).evaluate(_MESSEN)
    assert not m["schieben"], m
    assert m["zeilen"] == 1 and m["hoehe"] >= 44 and m["schrift"] >= 12, m


@pytest.mark.parametrize("breite", [320, 393, 700])
@pytest.mark.parametrize("aktiv", [0, 3, 6])
def test_lange_namen_lassen_sich_schieben_und_der_aktive_ist_zu_sehen(
    messen, breite, aktiv
):
    m = messen(_leiste(_LANG, aktiv), breite).evaluate(_MESSEN)
    assert m["schieben"] and not m["seite_breiter"], m
    assert m["zeilen"] == 1 and m["hoehe"] >= 44 and m["schrift"] >= 12, m
    assert m["aktiv_im_blick"], m
    assert (m["gerollt"] > 0) == (aktiv > 0), m


def _raender(s) -> list[int]:
    """Farben des Pixels am linken und rechten Rand der Leiste, unter der Schrift."""
    bild = s.locator(".mn-sub-nav__inner").screenshot()
    return s.evaluate(
        """async (b64) => {
          const bild = await createImageBitmap(await (await fetch('data:image/png;base64,' + b64)).blob());
          const k = new OffscreenCanvas(bild.width, bild.height).getContext('2d');
          k.drawImage(bild, 0, 0);
          return [1, bild.width - 2].map((x) => k.getImageData(x, 4, 1, 1).data[0]);
        }""",
        __import__("base64").b64encode(bild).decode(),
    )


@pytest.mark.parametrize("anzahl", [5, 7])
def test_der_rand_zeigt_nur_dort_etwas_wo_es_weitergeht(messen, anzahl):
    s = messen(_leiste(_LANG[:anzahl]), 320)
    links, rechts = _raender(s)
    assert links == 255 and rechts < 245
    s.evaluate(
        "() => { document.querySelector('.mn-sub-nav__inner').scrollLeft = 1e4; }"
    )
    links, rechts = _raender(s)
    assert links < 245 and rechts == 255


def test_ohne_ueberlauf_kein_hinweis(messen):
    assert _raender(messen(_leiste(_KURZ[:4]), 393)) == [255, 255]
