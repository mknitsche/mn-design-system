"""Auswahl-Chip (0.44.0): Vertrag und Wirkung im Browser."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c


def _chip(**kw) -> str:
    return w.render_auswahl_chip_html(
        c.AuswahlChipInput(**{"label": "Offen", "wert": "offen", **kw})
    )


def test_ist_ein_knopf_mit_zustand():
    html = _chip()
    assert html.startswith('<button type="button" class="mn-chip mn-auswahl"')
    assert 'data-wert="offen"' in html and 'aria-pressed="false"' in html
    assert 'aria-pressed="true"' in _chip(an=True)
    assert "style=" not in html and "<script" not in html


def test_maskiert():
    html = _chip(label="<b>x</b>", wert='"><i>')
    assert "<b>" not in html and "<i>" not in html


@pytest.mark.parametrize("feld", ["label", "wert"])
def test_leer_wird_abgewiesen(feld):
    with pytest.raises(ValidationError):
        _chip(**{feld: ""})


@pytest.fixture
def seite(browser):
    kontexte = []

    def laden(koerper: str, *, finger=False, schema="light", kontrast="none"):
        ctx = browser.new_context(
            viewport={"width": 393, "height": 800},
            has_touch=finger,
            is_mobile=finger,
            color_scheme=schema,
            forced_colors=kontrast,
        )
        kontexte.append(ctx)
        s = ctx.new_page()
        s.set_content(
            '<!doctype html><html lang="de"><meta name="viewport" content="width=device-width">'
            "<style>:root { color-scheme: light dark; }"
            f"{w.render_bedien_css()}{w.render_auswahl_chip_css()}</style><body>{koerper}"
            "<script>window.gemeldet = []; document.addEventListener('mn-auswahl', "
            "(e) => gemeldet.push([e.detail.wert, e.detail.an, e.target.className]));</script>"
            f"<script>{w.render_auswahl_chip_js()}</script></body></html>"
        )
        return s

    yield laden
    for ctx in kontexte:
        ctx.close()


@pytest.mark.parametrize("weg", ["klick", "Enter", "Space"])
def test_schaltet_um_und_meldet_es(seite, weg):
    s = seite(_chip() + _chip(label="Fertig", wert="fertig"))
    chip = s.get_by_role("button", name="Offen")
    for an in (True, False):
        if weg == "klick":
            chip.click()
        else:
            chip.focus()
            s.keyboard.press(weg)
        assert chip.get_attribute("aria-pressed") == str(an).lower()
    assert s.evaluate("gemeldet") == [
        ["offen", True, "mn-chip mn-auswahl"],
        ["offen", False, "mn-chip mn-auswahl"],
    ]
    assert s.locator('[data-wert="fertig"]').get_attribute("aria-pressed") == "false"


def test_ein_gewoehnlicher_filterchip_bleibt_unberuehrt(seite):
    s = seite('<button class="mn-chip" aria-pressed="false">Alt</button>')
    s.locator("button").click()
    assert s.locator("button").get_attribute("aria-pressed") == "false"
    assert s.evaluate("gemeldet") == []


def test_am_finger_klein_gezeichnet_und_44_px_zu_treffen(seite):
    s = seite(f'<div style="padding:40px">{_chip()}</div>', finger=True)
    kasten = s.locator("button").bounding_box()
    assert kasten["height"] <= 32
    x, mitte = kasten["x"] + 10, kasten["y"] + kasten["height"] / 2
    for dy in (-21, 21):
        s.touchscreen.tap(x, mitte + dy)
    assert len(s.evaluate("gemeldet")) == 2


def test_ein_langer_name_wird_gekuerzt_statt_umzubrechen(seite):
    s = seite(_chip(label="Sehr langer Name eines Filters " * 4))
    kasten = s.locator("button").bounding_box()
    assert kasten["height"] <= 32 and kasten["x"] + kasten["width"] <= 393


_KONTRAST = """() => {
  const k = new OffscreenCanvas(1, 1).getContext('2d');
  const farbe = (f, grund) => { k.fillStyle = grund; k.fillRect(0, 0, 1, 1); k.fillStyle = f; k.fillRect(0, 0, 1, 1);
    return [...k.getImageData(0, 0, 1, 1).data].slice(0, 3); };
  const hell = (c) => { const [r, g, b] = c.map((v) => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4);
    return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const grund = matchMedia('(prefers-color-scheme: dark)').matches ? '#14141a' : '#ffffff';
  return [...document.querySelectorAll('button')].map((e) => {
    const t = getComputedStyle(e), a = hell(farbe(t.color, grund)), b = hell(farbe(t.backgroundColor, grund));
    return (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05); });
}"""


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_lesbar_hell_und_dunkel(seite, schema):
    s = seite(_chip() + _chip(an=True), schema=schema)
    assert min(s.evaluate(_KONTRAST)) >= 4.5


def test_bei_erzwungenen_farben_bleibt_an_erkennbar(seite):
    s = seite(_chip() + _chip(an=True), kontrast="active")
    aus, an = s.evaluate(
        "() => [...document.querySelectorAll('button')].map(e => getComputedStyle(e).backgroundColor)"
    )
    assert aus != an
