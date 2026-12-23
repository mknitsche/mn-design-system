"""Bedien-Bausteine im echten Browser (0.38.0): klein gezeichnet, am Finger gross getroffen."""

from __future__ import annotations

import pytest

from mn_design_system.components.web import (
    render_bedien_css,
    render_zeitraum_leiste_css,
)
from mn_design_system.tokens import TOKENS

_HTML = """
<p style="height:80px"></p>
<button class="mn-knopf" id="k">Erledigt</button>
<p style="height:80px"></p>
<p>Text <a class="mn-weg" id="w" href="#x">Alle Projekte</a></p>
<details class="mn-aufklapper"><summary id="s">Weitere Aufgaben</summary><p>Inhalt</p></details>
<p><button class="mn-chip" id="c" aria-pressed="true">Schlaf</button> <span class="mn-etikett" id="e">Lauf</span></p>
<input class="mn-feld" id="f">
<nav class="mn-zeitraum-leiste"><a class="mn-zeitraum-leiste__option" id="l" href="#y">30 Tage</a></nav>
"""

_MASSE = """() => {
  const hoehe = id => Math.round(document.getElementById(id).getBoundingClientRect().height);
  const r = document.getElementById('k').getBoundingClientRect();
  const mitte = r.left + r.width / 2;
  const trifft = y => document.elementFromPoint(mitte, y)?.id === 'k';
  return {knopf: hoehe('k'), weg: hoehe('w'), zeile: hoehe('s'),
          chip: hoehe('c'), etikett: hoehe('e'), feld: hoehe('f'), leiste: hoehe('l'),
          feld_schrift: getComputedStyle(document.getElementById('f')).fontSize,
          knapp_daneben: trifft(r.top - 5) && trifft(r.bottom + 5), weit_daneben: trifft(r.top - 12)};
}"""


def _masse(browser, *, finger: bool, eigene: str = "") -> dict:
    ctx = browser.new_context(
        viewport={"width": 390, "height": 800}, has_touch=finger, is_mobile=finger
    )
    try:
        page = ctx.new_page()
        page.set_content(
            '<meta name="viewport" content="width=device-width">'
            f"<style>:root{{{eigene}}}{render_bedien_css()}{render_zeitraum_leiste_css()}</style>{_HTML}"
        )
        return page.evaluate(_MASSE)
    finally:
        ctx.close()


def test_rechner_zeichnet_klein(browser):
    m = _masse(browser, finger=False)
    assert (m["knopf"], m["zeile"]) == (28, 32)
    assert m["weg"] <= 20
    assert (m["chip"], m["etikett"], m["feld"], m["leiste"]) == (28, 20, 36, 32)
    assert not m["knapp_daneben"]


def test_finger_trifft_44_px_ohne_groesseren_knopf(browser):
    m = _masse(browser, finger=True)
    assert (m["knopf"], m["zeile"]) == (32, 44)
    assert m["knapp_daneben"] and not m["weit_daneben"]
    assert (m["chip"], m["etikett"], m["feld"], m["leiste"]) == (32, 20, 44, 40)
    assert m["feld_schrift"] == "16px"  # darunter zoomt das iPhone beim Antippen


@pytest.mark.parametrize("finger", [False, True])
def test_webseite_weicht_ueber_ihren_wert_ab(browser, finger):
    """potentialentfaltung.mkn-desk.com: unterseite.bedien-hoehe setzt --bedien-hoehe neu."""
    eigene = f"--bedien-hoehe:{TOKENS['unterseite.bedien-hoehe']}"
    assert _masse(browser, finger=finger, eigene=eigene)["knopf"] == 36
