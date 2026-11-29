"""Strecken-Verlauf (0.26.0): Diagramm mit Streckenachse in km — Vertrag, Option, HTML.

Gegenstueck zum Verlauf-Chart mit Zeitachse: x ist eine Strecke (Zahl in km), nicht ein
Zeitpunkt; ein Wert darf fehlen (Luecke, z. B. eine Pause) und wird nie als Wert
gezeichnet. Dieselben Regeln wie beim Verlauf-Chart: die Option ist reines JSON ohne Farbe
und ohne Funktion, der Datenblock wird nie ausgefuehrt, kein ``style=``.

Die Wirkung im Browser (Achse in km, Tempo als Minuten:Sekunden, Luecke) beweist
``test_strecken_verlauf_browser.py``. Alle Zahlen erfunden.
"""

from __future__ import annotations

import json
import re

import pytest
from pydantic import ValidationError

from mn_design_system.components._patterns.contracts import (
    StreckenPunkt,
    StreckenReihe,
    StreckenVerlaufInput,
)
from mn_design_system.components.web import (
    render_strecken_verlauf_html,
    strecken_verlauf_option,
)


def _reihe(werte=None, *, label: str = "Tempo", art: str = "messung") -> StreckenReihe:
    if werte is None:
        werte = [(0.0, 330.0), (0.5, 335.0), (1.0, None), (1.5, 328.0)]
    return StreckenReihe(
        label=label, punkte=[StreckenPunkt(x=x, wert=w) for x, w in werte], art=art
    )


def _chart(**ueber) -> StreckenVerlaufInput:
    felder = {
        "titel": "Tempo über die Strecke",
        "einheit": "min/km",
        "reihen": [_reihe()],
        "invertiert": True,
        "wertformat": "min_sek",
    }
    felder.update(ueber)
    return StreckenVerlaufInput(**felder)


def _datenblock(html: str) -> dict:
    m = re.search(
        r'<script type="application/json" id="[a-z0-9-]+-daten">(.*?)</script>', html
    )
    assert m, html
    return json.loads(m.group(1))


# ---------------------------------------------------------------------------
# Vertrag
# ---------------------------------------------------------------------------


class TestVertrag:
    def test_x_ist_eine_strecke_ab_null(self):
        with pytest.raises(ValidationError):
            StreckenPunkt(x=-0.1, wert=1.0)
        with pytest.raises(ValidationError):
            StreckenPunkt(x=float("nan"), wert=1.0)

    def test_wert_darf_fehlen_aber_nie_unendlich_sein(self):
        assert StreckenPunkt(x=1.0, wert=None).wert is None
        with pytest.raises(ValidationError):
            StreckenPunkt(x=1.0, wert=float("inf"))

    def test_strecke_laeuft_nicht_rueckwaerts(self):
        with pytest.raises(ValidationError, match="aufsteigend"):
            _reihe([(1.0, 2.0), (0.5, 2.0)])

    def test_eine_bis_zwei_reihen(self):
        with pytest.raises(ValidationError):
            _chart(reihen=[])
        with pytest.raises(ValidationError):
            _chart(reihen=[_reihe(), _reihe(), _reihe()])
        assert len(_chart(reihen=[_reihe(), _reihe(label="Höhe")]).reihen) == 2

    def test_achsenende_vor_dem_letzten_punkt_abgelehnt(self):
        with pytest.raises(ValidationError, match="bis_km"):
            _chart(bis_km=1.2)

    def test_hoehe_nur_als_stufe(self):
        with pytest.raises(ValidationError):
            _chart(hoehe=250)

    def test_beschreibung_aus_den_daten(self):
        assert (
            _chart().beschreibung_text() == "Tempo über die Strecke (min/km), 1,5 km."
        )
        leer = _chart(reihen=[_reihe([])])
        assert (
            leer.beschreibung_text() == "Tempo über die Strecke (min/km): keine Werte."
        )
        assert _chart(beschreibung="Eigene").beschreibung_text() == "Eigene"


# ---------------------------------------------------------------------------
# Option
# ---------------------------------------------------------------------------


class TestOption:
    def test_streckenachse_als_zahl_von_null_bis_zum_ende(self):
        o = strecken_verlauf_option(_chart())
        assert o["xAxis"]["type"] == "value"
        assert o["xAxis"]["min"] == 0
        assert o["xAxis"]["max"] == 1.5
        assert strecken_verlauf_option(_chart(bis_km=2.0))["xAxis"]["max"] == 2.0

    def test_luecke_bleibt_luecke(self):
        serie = strecken_verlauf_option(_chart())["series"][0]
        assert serie["data"] == [[0.0, 330.0], [0.5, 335.0], [1.0, None], [1.5, 328.0]]
        assert serie["connectNulls"] is False

    def test_tempoachse_umgekehrt_hoehe_nicht(self):
        assert strecken_verlauf_option(_chart())["yAxis"]["inverse"] is True
        hoehe = _chart(titel="Höhe", einheit="m", invertiert=False, wertformat="zahl")
        assert strecken_verlauf_option(hoehe)["yAxis"]["inverse"] is False

    def test_option_ist_reines_json_ohne_farbe(self):
        text = json.dumps(
            strecken_verlauf_option(_chart(reihen=[_reihe(), _reihe(label="B")]))
        )
        assert "#" not in text
        assert "color" not in text.lower()

    def test_diagramm_ohne_punkte_steht_mit_achse(self):
        o = strecken_verlauf_option(_chart(reihen=[_reihe([])]))
        assert o["xAxis"]["type"] == "value"
        assert o["xAxis"]["max"] > 0
        assert o["series"][0]["data"] == []
        assert o["graphic"]["style"]["text"]
        assert "dataZoom" not in o

    def test_nur_luecken_gilt_als_ohne_werte(self):
        o = strecken_verlauf_option(_chart(reihen=[_reihe([(0.0, None), (1.0, None)])]))
        assert "graphic" in o


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------


class TestHtml:
    def test_kein_style_und_kein_ausfuehrbares_skript(self):
        html = render_strecken_verlauf_html(_chart(), kennung="tempo")
        assert "style=" not in html
        skripte = re.findall(r"<script[^>]*>", html)
        assert skripte == ['<script type="application/json" id="tempo-daten">']

    def test_figur_traegt_streckenachse_und_wertformat(self):
        html = render_strecken_verlauf_html(_chart(), kennung="tempo")
        assert 'data-verlauf-chart="tempo"' in html
        assert 'data-achse="strecke"' in html
        assert 'data-wertformat="min_sek"' in html
        assert "verlauf-chart__flaeche--h260" in html
        assert _datenblock(html)["xAxis"]["type"] == "value"

    def test_text_wird_escaped(self):
        html = render_strecken_verlauf_html(
            _chart(titel="<b>x</b>", reihen=[_reihe(label="</script><i>")]), kennung="t"
        )
        assert "<b>" not in html
        assert "</script><i>" not in html

    def test_kennung_streng(self):
        with pytest.raises(ValueError):
            render_strecken_verlauf_html(_chart(), kennung='a" onload="x')

    def test_ohne_punkte_rendert(self):
        html = render_strecken_verlauf_html(_chart(reihen=[_reihe([])]), kennung="leer")
        assert "keine Werte" in html
