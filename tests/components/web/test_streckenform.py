"""Streckenform (0.26.0): die Linie einer Strecke als Server-SVG aus normierten Punkten.

Die Punkte liegen auf einem Raster ``0..raster`` (nordoben, y nach oben); das SVG spiegelt
y, damit Norden oben steht. Keine Karte, kein Skript, kein ``style=``. Alle Zahlen erfunden.
"""

from __future__ import annotations

import re

import pytest
from pydantic import ValidationError

from mn_design_system.components._patterns.contracts import StreckenformInput
from mn_design_system.components.web import (
    render_streckenform_css,
    render_streckenform_svg,
)


def _form(**ueber) -> StreckenformInput:
    felder = {
        "punkte": [(0, 0), (500, 1000), (1000, 400)],
        "beschreibung": "Form der Strecke",
    }
    felder.update(ueber)
    return StreckenformInput(**felder)


class TestVertrag:
    @pytest.mark.parametrize("punkt", [(-1, 0), (0, -1), (1001, 0), (0, 1001)])
    def test_punkt_ausserhalb_des_rasters_abgelehnt(self, punkt):
        with pytest.raises(ValidationError, match="Raster"):
            _form(punkte=[(0, 0), punkt])

    def test_kleineres_raster_gilt_fuer_die_grenze(self):
        with pytest.raises(ValidationError):
            _form(raster=100, punkte=[(0, 0), (101, 0)])
        assert _form(raster=100, punkte=[(0, 0), (100, 100)]).raster == 100

    def test_mindestens_zwei_hoechstens_600_punkte(self):
        with pytest.raises(ValidationError):
            _form(punkte=[(0, 0)])
        with pytest.raises(ValidationError):
            _form(punkte=[(i % 1000, 0) for i in range(601)])
        assert len(_form(punkte=[(i % 1000, 0) for i in range(600)]).punkte) == 600

    def test_beschreibung_pflicht(self):
        with pytest.raises(ValidationError):
            _form(beschreibung="")


class TestSvg:
    def test_viewbox_ist_das_raster_und_y_gespiegelt(self):
        svg = render_streckenform_svg(_form())
        assert 'viewBox="0 0 1000 1000"' in svg
        punkte = re.search(r'<polyline[^>]* points="([^"]+)"', svg).group(1)
        assert punkte == "0,1000 500,0 1000,600"

    def test_start_und_zielmarke(self):
        svg = render_streckenform_svg(_form())
        start = re.search(
            r'<circle class="mn-streckenform__start" cx="(\d+)" cy="(\d+)"', svg
        )
        ziel = re.search(
            r'<circle class="mn-streckenform__ziel" cx="(\d+)" cy="(\d+)"', svg
        )
        assert start.groups() == ("0", "1000")
        assert ziel.groups() == ("1000", "600")

    def test_aria_label_und_rolle(self):
        svg = render_streckenform_svg(_form(beschreibung='Form "<x>"'))
        assert 'role="img"' in svg
        assert 'aria-label="Form &quot;&lt;x&gt;&quot;"' in svg

    def test_ohne_skript_ohne_style_ohne_fremde_adresse(self):
        svg = render_streckenform_svg(_form())
        assert "style=" not in svg
        assert "<script" not in svg
        assert "href" not in svg
        # einzige Adresse: der SVG-Namensraum
        assert re.findall(r"https?://[^\"]+", svg) == ["http://www.w3.org/2000/svg"]

    def test_css_ohne_hartkodierte_farbe_ausser_rueckfall(self):
        css = render_streckenform_css()
        assert ".mn-streckenform__linie" in css
        assert ':root[data-schema="dunkel"]' in css
        for zeile in css.splitlines():
            if "#" in zeile:
                assert "var(--" in zeile, zeile  # nur als Rueckfall hinter der Variable
