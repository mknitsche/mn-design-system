"""Buchstabenleiste (0.44.0): Vertrag und Wirkung im Browser."""

from __future__ import annotations

import re

import pytest
from pydantic import ValidationError

from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

_BUCHSTABEN = ["A", "B", "L", "Ö", "Z"]


def _eingabe(zeichen: list[str]) -> c.BuchstabenleisteInput:
    return c.BuchstabenleisteInput(
        eintraege=[c.BuchstabenZiel(zeichen=z, ziel=f"bei-{z}") for z in zeichen]
    )


def test_ohne_skript_sind_es_links_auf_die_abschnitte():
    html = w.render_buchstabenleiste_html(_eingabe(["A", "Ö"]))
    assert html.startswith('<nav class="mn-buchstaben" aria-label="Zum Buchstaben">')
    assert re.findall(r'href="([^"]+)"[^>]*>([^<]+)<', html) == [
        ("#bei-A", "A"),
        ("#bei-Ö", "Ö"),
    ]
    assert "style=" not in html and "<script" not in html


def test_leer_ist_sie_verborgen():
    assert "hidden" in w.render_buchstabenleiste_html(_eingabe([]))


def test_maskiert():
    html = w.render_buchstabenleiste_html(
        c.BuchstabenleisteInput(
            eintraege=[c.BuchstabenZiel(zeichen="<", ziel="x")], aria_label='"><b>'
        )
    )
    assert "<b>" not in html and ">&lt;</a>" in html


@pytest.mark.parametrize("ziel", ["", "mit leer", '"><script>', "#a"])
def test_ziel_ist_eine_kennung(ziel):
    with pytest.raises(ValidationError):
        c.BuchstabenZiel(zeichen="A", ziel=ziel)


def test_jedes_zeichen_nur_einmal():
    with pytest.raises(ValidationError, match="einmal"):
        _eingabe(["A", "A"])


@pytest.fixture
def seite(browser):
    kontexte = []

    def laden(zeichen=_BUCHSTABEN, *, skript=True, finger=True, hoehe=800):
        ctx = browser.new_context(
            viewport={"width": 393, "height": hoehe}, has_touch=finger, is_mobile=finger
        )
        kontexte.append(ctx)
        s = ctx.new_page()
        liste = "".join(
            f'<h3 id="bei-{z}">{z}</h3>'
            + "".join(f'<p><a href="/{z}{i}">{z}{i}</a></p>' for i in range(30))
            for z in zeichen
        )
        s.set_content(
            '<!doctype html><html lang="de"><meta name="viewport" content="width=device-width">'
            f"<style>{w.render_buchstabenleiste_css()}</style>"
            f'<body><div class="mn-mit-buchstaben">{w.render_buchstabenleiste_html(_eingabe(zeichen))}'
            f"<div>{liste}</div></div>"
            + (f"<script>{w.render_buchstabenleiste_js()}</script>" if skript else "")
            + "</body></html>"
        )
        return s

    yield laden
    for ctx in kontexte:
        ctx.close()


_OBEN = """() => [...document.querySelectorAll('h3')]
  .map((h) => [Math.abs(h.getBoundingClientRect().top), h.textContent]).sort((a, b) => a[0] - b[0])[0][1]"""


def test_ziehen_springt_von_buchstabe_zu_buchstabe(seite):
    """Mit echten Beruehrungen: ohne ``touch-action`` naehme der Browser den Daumen zum Rollen."""
    s = seite()
    dev = s.context.new_cdp_session(s)
    kasten = s.locator(".mn-buchstaben").bounding_box()
    x, hoehe = kasten["x"] + kasten["width"] / 2, kasten["height"] / 5

    def finger(art: str, i: int | None = None) -> None:
        punkte = [] if i is None else [{"x": x, "y": kasten["y"] + hoehe * (i + 0.5)}]
        dev.send("Input.dispatchTouchEvent", {"type": art, "touchPoints": punkte})
        s.wait_for_timeout(60)

    finger("touchStart", 1)
    gesehen = [s.evaluate(_OBEN)]
    for i in (2, 3, 2, 0):
        finger("touchMove", i)
        gesehen.append(s.evaluate(_OBEN))
    assert s.locator(".mn-buchstaben [aria-current=true]").all_inner_texts() == ["A"]
    finger("touchEnd")
    assert gesehen == ["B", "L", "Ö", "L", "A"]
    assert s.locator(".mn-buchstaben [aria-current]").count() == 0


@pytest.mark.parametrize("weg", ["tippen", "maus", "tastatur"])
def test_jeder_weg_fuehrt_hin_und_die_tabulatortaste_geht_dort_weiter(seite, weg):
    s = seite(finger=weg == "tippen")
    vorher = s.evaluate("history.length")
    ort = s.locator(".mn-buchstaben").get_by_text("Ö", exact=True)
    if weg == "tippen":
        ort.tap()
    elif weg == "maus":
        ort.click()
    else:
        ort.focus()
        s.keyboard.press("Enter")
    assert s.evaluate(_OBEN) == "Ö"
    assert s.evaluate("document.activeElement.id") == "bei-Ö"
    s.keyboard.press("Tab")
    assert s.evaluate("document.activeElement.textContent") == "Ö0"
    # „Zurueck“ fuehrt weiter auf die vorige Seite, nicht durch die Buchstaben
    assert s.evaluate("history.length") == vorher


def test_ohne_skript_springt_der_link(seite):
    s = seite(skript=False, finger=False)
    s.locator(".mn-buchstaben").get_by_text("L", exact=True).click()
    assert s.evaluate(_OBEN) == "L"


def test_die_leiste_bleibt_beim_rollen_stehen(seite):
    s = seite()
    s.evaluate("scrollTo(0, 2500)")
    kasten = s.locator(".mn-buchstaben").bounding_box()
    assert 0 <= kasten["y"] and kasten["y"] + kasten["height"] <= 800


@pytest.mark.parametrize(("hoehe", "mindest"), [(700, 24), (393, 12)])
def test_das_ganze_alphabet_passt_ins_fenster(seite, hoehe, mindest):
    s = seite([chr(65 + i) for i in range(26)], hoehe=hoehe)
    s.evaluate("scrollTo(0, 2500)")
    kasten = s.locator(".mn-buchstaben").bounding_box()
    assert 0 <= kasten["y"] and kasten["y"] + kasten["height"] <= hoehe
    assert kasten["height"] / 26 >= mindest and kasten["width"] >= 24


def test_die_anwendung_tauscht_die_buchstaben(seite):
    """Nach einem Filter steht nur noch da, was es gibt; leer verschwindet die Leiste."""
    s = seite()
    leiste = s.locator(".mn-buchstaben")
    setze = "(e) => mnBuchstaben.setze(document.querySelector('.mn-buchstaben'), e)"
    s.evaluate(setze, [{"zeichen": z, "ziel": f"bei-{z}"} for z in "BZ"])
    assert leiste.locator("a").all_inner_texts() == ["B", "Z"]
    leiste.get_by_text("Z", exact=True).tap()
    assert s.evaluate(_OBEN) == "Z"
    s.evaluate(setze, [])
    assert leiste.is_hidden()
    s.evaluate(setze, [{"zeichen": "<i>", "ziel": "bei-A"}])
    assert leiste.is_visible() and leiste.locator("i").count() == 0
