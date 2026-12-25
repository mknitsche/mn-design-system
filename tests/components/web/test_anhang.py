"""Anhang: Vertrag, HTML und CSS."""

import re

import pytest
from pydantic import ValidationError

from mn_design_system import TOKENS
from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

ANHANG = c.AnhangInput(adresse="/annahme", zweck='a"b', mb=100, dateien=4)


def test_html_traegt_die_angaben_und_jede_dateiart():
    html = w.render_anhang_html(ANHANG)
    assert 'data-adresse="/annahme"' in html and 'data-zweck="a&quot;b"' in html
    assert 'data-mb="100"' in html and 'data-dateien="4"' in html
    assert '<input type="file" multiple hidden' in html and "accept" not in html
    assert 'aria-label="Dateien anhängen"' in html and 'role="status"' in html
    assert "style" not in html and "<script" not in html
    # Ohne Skript kann die Büroklammer nichts: Sie erscheint erst mit ihm.
    assert re.search(r"<button[^>]* hidden>", html)


def test_ohne_grenze_keine_angabe():
    html = w.render_anhang_html(c.AnhangInput(adresse="/annahme", zweck="auftrag"))
    assert "data-mb" not in html and 'data-dateien="8"' in html


@pytest.mark.parametrize(
    "falsch",
    [
        {"adresse": "//fremd.example/annahme"},
        {"adresse": "https://fremd.example"},
        {"zweck": " "},
        {"mb": 0},
        {"dateien": 0},
    ],
)
def test_vertrag_weist_ab(falsch):
    with pytest.raises(ValidationError):
        c.AnhangInput(**{"adresse": "/annahme", "zweck": "auftrag", **falsch})


def test_css_nennt_nur_vorhandene_tokens_und_kommt_mit_dem_ki_knopf():
    css = w.render_anhang_css()
    eigen = css[css.index(".mn-anhang") :]
    erlaubt = {"--" + name.replace(".", "-") for name in TOKENS}
    genannt = set(re.findall(r"var\((--(?!d-|mn-r-)[\w-]+)", eigen))
    assert genannt <= erlaubt, genannt - erlaubt
    assert not re.search(r"(?<!, )#[0-9a-fA-F]{3,8}\b", eigen)
    assert eigen in w.render_ki_knopf_css() and eigen in w.render_desk_css()


def test_js_ist_eingesetzt_und_traegt_die_schnittstelle():
    js = w.render_anhang_js()
    assert "VORLAGE" not in js and "mn-anhang__knopf" in js
    for name in ("uebernehmen", "get dateien()", "annehmen", "leeren()", "zeigen"):
        assert name in js


def test_ki_knopf_html_bleibt_ohne_bueroklammer():
    html = w.render_ki_knopf_html(c.KiKnopfInput(bezug="b", art="karte"))
    assert "anhang" not in html
    assert w.render_anhang_js() in w.render_ki_knopf_js()
