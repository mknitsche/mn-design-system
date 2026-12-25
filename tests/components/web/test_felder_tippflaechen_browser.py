"""Felder und Tippflaechen im echten Browser (0.43.0), Chromium und WebKit: dort zeichnet Safari anders."""

from __future__ import annotations

from pathlib import Path

import pytest

import mn_design_system
from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

_TOKENS = Path(mn_design_system.__file__).parents[1] / "dist" / "css" / "tokens.css"

_FELDER = """
<input class="mn-feld" id="text" placeholder="Suche">
<textarea class="mn-feld" id="mehr" rows="1"></textarea>
<select class="mn-feld" id="wahl"><option>alle Einträge</option></select>
<div class="mn-desk"><select class="mn-feld" id="wahl-desk"><option>alle</option></select></div>
<input class="mn-feld" id="tag" type="date"><input class="mn-feld" id="zeit" type="time">
"""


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


@pytest.fixture
def seite(motor):
    kontexte = []

    def laden(koerper: str, css: str, *, finger: bool = False, breite: int = 390):
        ctx = motor.new_context(
            viewport={"width": breite, "height": 800},
            has_touch=finger,
            is_mobile=finger,
        )
        kontexte.append(ctx)
        s = ctx.new_page()
        s.set_content(
            '<!doctype html><html lang="de"><meta name="viewport" content="width=device-width">'
            f"<style>{_TOKENS.read_text(encoding='utf-8')}\n{css}</style><body>{koerper}</body></html>"
        )
        return s

    yield laden
    for ctx in kontexte:
        ctx.close()


def _wert(s, wahl: str, name: str, pseudo: str | None = None) -> str:
    return s.evaluate(
        "([w, n, p]) => getComputedStyle(document.querySelector(w), p)[n]",
        [wahl, name, pseudo],
    )


@pytest.mark.parametrize("wahl", ["#wahl", "#wahl-desk"])
def test_auswahlfeld_hat_die_flaeche_der_felder_und_einen_eigenen_pfeil(seite, wahl):
    s = seite(_FELDER, w.render_desk_css())
    assert _wert(s, wahl, "appearance") == "none"
    assert _wert(s, wahl, "backgroundColor") == _wert(s, "#text", "backgroundColor")
    assert _wert(s, wahl, "backgroundImage").count("linear-gradient") == 2
    assert float(_wert(s, wahl, "paddingRight")[:-2]) >= 24, "Platz fuer den Pfeil"


def test_im_dunkeln_ist_der_feldrand_heller_als_die_kartenlinie(seite):
    s = seite(_FELDER, ":root{color-scheme:dark}" + w.render_desk_css())
    assert _wert(s, "#text", "borderTopColor") == "rgb(85, 85, 96)"


@pytest.mark.parametrize(("finger", "hoehe"), [(False, 36), (True, 44)])
def test_eine_zeile_steht_in_der_mitte_des_textfelds(seite, finger, hoehe):
    s = seite(_FELDER, w.render_bedien_css(), finger=finger)
    m = s.evaluate(
        "() => { const e = document.querySelector('#mehr'), t = getComputedStyle(e);"
        " return [e.offsetHeight, parseFloat(t.paddingTop) * 2 + parseFloat(t.lineHeight) + 2]; }"
    )
    assert m[0] == pytest.approx(hoehe, abs=1)
    assert m[1] == pytest.approx(hoehe, abs=1)


@pytest.mark.parametrize("wahl", ["#tag", "#zeit"])
def test_datum_und_uhrzeit_zeigen_den_fokus(seite, wahl):
    s = seite(_FELDER, w.render_bedien_css())
    s.locator(wahl).focus()
    assert _wert(s, wahl, "outlineStyle") == "solid"


_TRIFFT = """([wahl, dy]) => [...document.querySelectorAll(wahl)].map(e => {
  const r = e.getBoundingClientRect(), y = dy < 0 ? r.bottom + dy : r.top + dy;
  return document.elementFromPoint(r.left + r.width / 2, y)?.closest(wahl) === e; })"""


def test_fusslinks_sind_am_finger_44_px_hoch_und_die_seite_waechst_nicht(seite):
    links = [
        c.FooterLink(label=f"Seite {i}", href=f"/{i}") for i in range(9)
    ]  # bricht um
    fuss = w.render_footer_html(
        c.FooterInput(segments=[c.FooterSegment(text="Marke")], links=links[:2])
    )
    platz = '<div style="height:200px"></div>'
    s = seite(platz + fuss, w.render_footer_css(), finger=True)
    assert s.evaluate(_TRIFFT, [".mn-footer__link", -43]) == [True, True]
    hoehe = "document.documentElement.scrollHeight"
    vorher = s.evaluate(hoehe)
    s.add_style_tag(content=".mn-footer__link::after { display: none !important; }")
    assert s.evaluate(hoehe) == vorher

    viele = w.render_footer_html(
        c.FooterInput(segments=[c.FooterSegment(text="Marke")], links=links)
    )
    s = seite(platz + viele, w.render_footer_css(), finger=True)
    for dy in (3, -3):
        assert all(s.evaluate(_TRIFFT, [".mn-footer__link", dy])), "Nachbar verdeckt"


def test_logo_im_kompakten_kopf_trifft_44_px(seite):
    kopf = w.render_masthead_html(
        c.MastheadInput(
            emblem=c.MastheadEmblem(src="data:,", alt="Marke", href="/"),
            wordmark="Marke",
            tier_items=[
                c.MastheadTierItem(label="Start", href="/s/", tier=c.WebTier.START)
            ],
            context_chip=c.MastheadChip(tier=c.WebTier.START, label="Start"),
            form="kompakt",
            blicke=1,
            raum_schalter="Räume",
        )
    )
    s = seite(kopf, w.render_masthead_css(kompakt=True), finger=True)
    e = s.locator(".mn-masthead__emblem")
    assert (
        e.evaluate(
            "e => { const t = getComputedStyle(e, '::after'); return Math.min(parseFloat(t.width), parseFloat(t.height)); }"
        )
        >= 44
    )


def test_kompaktes_profilmenue_ist_klein_gezeichnet_und_gross_getroffen(seite):
    menue = w.render_profilmenue_html(
        c.ProfilMenueInput(
            profil_href="/profil/",
            eintraege=[c.ProfilMenueEintrag(label="Abmelden", href="/ab")],
        ),
        breite=True,
    )
    s = seite(
        '<div style="text-align:right">'
        + w.render_profil_knopf_html()
        + "</div>"
        + menue,
        w.render_profilmenue_css(eintraege=True, kompakt=True),
        finger=True,
        breite=820,
    )
    s.click("[popovertarget=profilmenue]")
    m = s.evaluate("""() => [...document.querySelectorAll('#profilmenue :is(button, a)')].map(e => {
      const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
      return r.height <= 34 && [-21, 21].every(d => document.elementFromPoint(x, y + d) === e); })""")
    assert len(m) > 5
    assert all(m)
    zeile = s.evaluate(
        "() => [...document.querySelectorAll('#profilmenue a')].map(e => e.getBoundingClientRect().y)"
    )
    assert len(zeile) == 2
    assert zeile[0] == zeile[1]


def test_ohne_kompakt_bleibt_das_profilmenue_wie_es_war():
    assert w.render_profilmenue_css(eintraege=True, kompakt=True).startswith(
        w.render_profilmenue_css(eintraege=True)
    )


def test_sags_claude_faengt_mit_einer_zeile_an(seite):
    s = seite(
        '<dialog class="mn-desk mn-ki__feld" open><textarea class="mn-feld" rows="4"></textarea></dialog>',
        w.render_desk_css(),
        finger=True,
    )
    if not s.evaluate("CSS.supports('field-sizing: content')"):
        pytest.skip("der Browser kennt field-sizing nicht — Mitwachsen UNGEPRUEFT")
    feld = s.locator("textarea")
    leer = feld.evaluate("e => e.offsetHeight")
    assert leer <= 46
    feld.fill("eins\nzwei\ndrei")
    assert feld.evaluate("e => e.offsetHeight") > leer + 30
