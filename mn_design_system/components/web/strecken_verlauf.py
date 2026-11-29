"""Web-Renderer Strecken-Verlauf — Diagramm mit Streckenachse (km) auf Apache ECharts (0.26.0).

Konsumiert ``StreckenVerlaufInput`` aus ``_patterns.contracts``. Gegenstueck zum Verlauf-Chart:
dieselbe Figur, dieselbe Bibliothek, derselbe Loader (``render_verlauf_chart_js``) und dasselbe
CSS (``render_verlauf_chart_css``) — nur ist die waagerechte Achse eine Strecke in km (Zahl ab 0)
statt einer Zeit. Eine Pause erscheint so nicht als Strecke; ein fehlender Wert (``None``) ist
eine Luecke und wird nie gezeichnet.

- ``strecken_verlauf_option(input)`` — die ECharts-Option als REINES JSON: keine Farbe, keine
  Funktion. Farben kommen aus dem Theme, das Zahlenformat setzt der Loader.
- ``render_strecken_verlauf_html(input, kennung=…)`` — ``<figure>`` mit Flaeche, Datenblock
  (``<script type="application/json">``, wird nie ausgefuehrt) und Textlegende. Die Figur traegt
  ``data-achse="strecke"`` und ``data-wertformat``; daran erkennt der Loader die Streckenachse.
"""

from __future__ import annotations

from html import escape

from mn_design_system.components._patterns.contracts import (
    StreckenReihe,
    StreckenVerlaufInput,
)
from mn_design_system.components.web.verlauf_chart import (
    _KENNUNG,
    _SYMBOLE_BIS,
    _json_fuer_script,
)

#: Hinweis in einem Diagramm ohne einen einzigen Wert (die Achse steht trotzdem).
_LEER = "keine Werte"


def _reihe_option(reihe: StreckenReihe) -> dict[str, object]:
    serie: dict[str, object] = {
        "type": "line",
        "name": reihe.label,
        "data": [[p.x, p.wert] for p in reihe.punkte],
        # Eine Luecke (None) bleibt Luecke: nie ueber eine Pause hinweg verbinden.
        "connectNulls": False,
    }
    if reihe.art == "gleitend":
        serie["lineStyle"] = {"type": "dashed"}
        serie["symbol"] = "none"
        serie["showSymbol"] = False
    else:
        serie["showSymbol"] = len(reihe.punkte) <= _SYMBOLE_BIS
    return serie


def strecken_verlauf_option(chart: StreckenVerlaufInput) -> dict[str, object]:
    """ECharts-Option fuer das Diagramm — reines JSON, deterministisch, ohne Farben.

    Streckenachse ``value`` von 0 bis ``chart.achsenende()`` (km). Werteachse mit freier Skala,
    bei ``invertiert`` umgekehrt (``inverse``). Ohne einen einzigen Wert steht die Achse mit dem
    Hinweis „keine Werte“ und ohne Zoom. Achsenbeschriftung, Tooltip und die Farbe der
    Streckenachse setzt der Loader (``data-achse="strecke"``).
    """
    werteachse: dict[str, object] = {
        "type": "value",
        "scale": True,
        "inverse": chart.invertiert,
    }
    if chart.einheit:
        werteachse["name"] = chart.einheit
        werteachse["nameLocation"] = "end"
        werteachse["nameTextStyle"] = {"align": "left"}

    option: dict[str, object] = {
        "animationDuration": 300,
        "aria": {"enabled": True, "label": {"description": chart.beschreibung_text()}},
        "grid": {"left": 48, "right": 28, "top": 32, "bottom": 56},
        "xAxis": {
            "type": "value",
            "min": 0,
            "max": chart.achsenende(),
            "name": "km",
            "nameLocation": "end",
            "splitLine": {"show": False},
            "axisLabel": {"hideOverlap": True},
        },
        "yAxis": werteachse,
        "series": [_reihe_option(r) for r in chart.reihen],
        "tooltip": {"trigger": "axis", "renderMode": "richText", "confine": True},
    }
    if len(chart.reihen) > 1:
        option["legend"] = {"show": True, "top": 0, "right": 12}
    if chart.hat_werte():
        option["dataZoom"] = [
            {"type": "inside", "zoomOnMouseWheel": "ctrl"},
            {"type": "slider", "height": 18, "bottom": 6},
        ]
    else:
        option["graphic"] = {
            "type": "text",
            "left": "center",
            "top": "middle",
            "silent": True,
            "style": {"text": _LEER, "fontSize": 14},
        }
    return option


def _legende(chart: StreckenVerlaufInput) -> str:
    teile = [
        f"{r.label} (gestrichelt)" if r.art == "gleitend" else r.label
        for r in chart.reihen
    ]
    return " · ".join(teile) + " — über die Strecke in km"


def render_strecken_verlauf_html(chart: StreckenVerlaufInput, *, kennung: str) -> str:
    """``<figure>`` mit Zeichenflaeche, Datenblock und Textlegende.

    kennung: Bezeichner dieses Diagramms auf der Seite (nur ``a-z``, ``0-9``, ``-``), eindeutig
    auf der Seite; eine andere Schreibweise ist ein ``ValueError``. Der Konsument bindet dieselben
    Dateien ein wie fuer den Verlauf-Chart (Bibliothek, dann ``render_verlauf_chart_js()``;
    CSS ``render_verlauf_chart_css()``).
    """
    if not _KENNUNG.fullmatch(kennung):
        raise ValueError(
            f"kennung darf nur a-z, 0-9 und '-' enthalten (und nicht leer sein), "
            f"nicht {kennung!r}"
        )
    option = strecken_verlauf_option(chart)
    return (
        f'<figure class="verlauf-chart" data-verlauf-chart="{kennung}" '
        f'data-achse="strecke" data-wertformat="{chart.wertformat}" '
        f'data-dezimalstellen="{chart.dezimalstellen}">'
        f'<div class="verlauf-chart__flaeche verlauf-chart__flaeche--h{chart.hoehe}" '
        f'role="img" aria-label="{escape(chart.beschreibung_text(), quote=True)}">'
        f"</div>"
        f'<script type="application/json" id="{kennung}-daten">'
        f"{_json_fuer_script(option)}</script>"
        f"<figcaption>{escape(_legende(chart))}</figcaption>"
        f"</figure>"
    )
