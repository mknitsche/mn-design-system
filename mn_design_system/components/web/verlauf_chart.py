"""Web-Renderer Verlauf-Chart — Zeitreihen-Diagramm auf Apache ECharts (0.17.0; Bild 0.40.0).

Konsumiert ``VerlaufChartInput`` aus ``_patterns.contracts``. Die Komponente trennt
vier Dinge, damit jedes einzeln pruefbar bleibt:

- ``verlauf_chart_option(input)``  — die ECharts-Option als REINES JSON: keine Farbe,
  keine Funktion. Farben kommen aus dem Theme, Zahlen- und Datumsformat aus dem Loader;
  Schluessel mit Vorsatz ``mn`` sind Auftraege an ihn (Farbplatz, Endwert, leise Form).
- ``render_verlauf_chart_html(input, kennung=…)`` — ``<figure>`` mit der Flaeche, der
  Option als Datenblock (``<script type="application/json">``, wird nie ausgefuehrt und
  braucht keinen Nonce) und der Legende (HTML mit Farbmarken).
- ``echarts_theme(schema)`` — das Theme aus den Design-Tokens (hell / dunkel).
- ``render_verlauf_chart_js()`` / ``render_verlauf_chart_css()`` — Loader und Layout, vom
  Konsumenten als EIGENE Dateien ausgeliefert (CSP ``script-src 'self'``, kein
  Inline-Skript, kein ``style=``).

Die Bibliothek selbst liegt vendort unter ``vendor_js_dir()``; der Konsument kopiert sie
unter dem versionierten Namen ``echarts-<ECHARTS_VERSION>.min.js`` in sein
Auslieferverzeichnis und bindet BEIDE Skripte ein (Bibliothek zuerst, dann den Loader).
Fehlt die Bibliothek, beendet sich der Loader ohne Fehler — die Tabelle, die der
Konsument unter das Diagramm legt, bleibt dann die Darstellung.
"""

from __future__ import annotations

import json
import math
import re
from datetime import datetime, time, timedelta
from html import escape
from typing import Literal

from mn_design_system.components._patterns._verlauf import berlin_wanduhr
from mn_design_system.components._patterns._zahl import zahl_de, zahl_de_kurz
from mn_design_system.components._patterns.contracts import (
    VerlaufChartInput,
    VerlaufReihe,
)
from mn_design_system.components.web.foundation import css_font_stack
from mn_design_system.tokens import get as token_get

_KENNUNG = re.compile(r"[a-z0-9-]+")

#: Darunter zeichnet die Reihe Datenpunkt-Symbole, darueber nur die Linie.
_SYMBOLE_BIS = 60

#: Eine Linie bricht ab, wo zwei Nachbarpunkte weiter auseinander liegen als das
#: `_LUECKE_FAKTOR`-fache des ueblichen Abstands (Median), mindestens `_LUECKE_MIN`.
_LUECKE_FAKTOR = 4
_LUECKE_MIN = timedelta(days=3)

#: Ab so vielen Punkten liegt unter einer einzelnen Linie eine zarte Flaeche.
_FLAECHE_AB = 12

#: Bis zu dieser Fensterlaenge (Tage) beschriftet die Zeitachse Tage, darueber Monate.
_TAGESACHSE_BIS = 62
_MONAT_MS = 28 * 24 * 3600 * 1000

#: Oberer Rand mit Ereignis-Marken: eine Zeile fuer ihre Beschriftung, eine fuer die Einheit.
_OBEN_MIT_MARKEN = 46

#: Rund so viele Abschnitte hat die Werteachse (wenige runde Werte).
_ACHSEN_TEILE = 4

#: Groesse der Hintergrund-Punkte nach Zahl der Punkte (bis … Punkte: … px).
_PUNKT_STUFEN: tuple[tuple[float, int], ...] = ((45, 5), (200, 4), (math.inf, 3))

#: Form "spanne" nach Zahl der Paare: (bis … Paare, Strichbreite, Groesse der Endpunkte).
_STRICH_STUFEN: tuple[tuple[float, int, int], ...] = (
    (20, 4, 8),
    (40, 3, 6),
    (math.inf, 2, 5),
)

_HOEHEN_STUFEN: tuple[int, ...] = (180, 220, 260, 320, 400, 600)

_LEERES_FENSTER = "keine Werte im Fenster"

#: Beschriftung der Zeitachse je Stufe (deutsche Schreibweise, Monatsnamen aus dem Loader;
#: ECharts waehlt die Stufe nach der Spanne). `none` ist der Rueckfall fuer ungewoehnliche Stufen.
_ZEIT_FORMAT: dict[str, str] = {
    "year": "{yyyy}",
    "month": "{MMM}",
    "day": "{d}. {MMM}",
    "hour": "{HH}:{mm}",
    "minute": "{HH}:{mm}",
    "second": "{HH}:{mm}:{ss}",
    "millisecond": "{HH}:{mm}:{ss}",
    "none": "{d}.{M}.{yyyy}",
}


# ---------------------------------------------------------------------------
# Option
# ---------------------------------------------------------------------------


def _iso(t: datetime) -> str:
    """Berliner Wanduhr als ISO-8601 ohne Zone (ECharts liest sie als Ortszeit); ein
    Tageswert bleibt ein reines Datum."""
    if t.time() == time.min:
        return t.date().isoformat()
    return t.isoformat(timespec="seconds")


def _im_fenster(t: datetime, chart: VerlaufChartInput) -> bool:
    """Ganze Tage, `bis` einschliesslich — auch ein Zeitpunkt am letzten Tag zaehlt."""
    return chart.von <= t.date() <= chart.bis


def _punkte(
    reihe: VerlaufReihe, chart: VerlaufChartInput
) -> list[tuple[datetime, float]]:
    """Punkte im Fenster, nach Berliner Wanduhr aufsteigend."""
    punkte = [(berlin_wanduhr(p.t), p.wert) for p in reihe.punkte]
    return sorted((p for p in punkte if _im_fenster(p[0], chart)), key=lambda p: p[0])


def _luecken_grenze(punkte: list[tuple[datetime, float]]) -> timedelta | None:
    """Ab welchem Abstand zweier Nachbarpunkte die Linie abbricht: das Vierfache des
    ueblichen Abstands (Median), mindestens drei Tage. Unter drei Punkten gibt es keinen
    ueblichen Abstand und keine Luecke."""
    if len(punkte) < 3:
        return None
    abstaende = sorted(b[0] - a[0] for a, b in zip(punkte, punkte[1:], strict=False))
    return max(abstaende[len(abstaende) // 2] * _LUECKE_FAKTOR, _LUECKE_MIN)


def _daten(
    punkte: list[tuple[datetime, float]], *, mit_luecken: bool
) -> list[list[object]]:
    """``[iso, wert]``-Paare; mit ``mit_luecken`` steht in einer grossen Luecke ein Paar
    ohne Wert, an dem die Linie abbricht (``connectNulls`` ist aus) — sie behauptet dann
    keinen Verlauf, den niemand gemessen hat."""
    grenze = _luecken_grenze(punkte) if mit_luecken else None
    daten: list[list[object]] = []
    for i, (t, wert) in enumerate(punkte):
        if grenze is not None and i and t - punkte[i - 1][0] > grenze:
            vor = punkte[i - 1][0]
            daten.append([(vor + (t - vor) / 2).isoformat(timespec="seconds"), None])
        daten.append([_iso(t), wert])
    return daten


def _hat_einzelpunkt(daten: list[list[object]]) -> bool:
    """Steht ein Wert allein zwischen zwei Luecken (oder am Rand)? Ohne Symbol waere er
    unsichtbar: eine Linie braucht zwei Punkte."""
    werte = [d[1] is not None for d in daten]
    return any(
        w and not (i and werte[i - 1]) and not (i + 1 < len(werte) and werte[i + 1])
        for i, w in enumerate(werte)
    )


def _letzter_punkt(punkte: list[tuple[datetime, float]]) -> dict[str, object]:
    """Der juengste Wert als hervorgehobener Punkt (den Ring setzt der Loader)."""
    t, wert = punkte[-1]
    return {
        "symbol": "circle",
        "symbolSize": 9,
        "silent": True,
        "label": {"show": False},
        "data": [{"coord": [_iso(t), wert]}],
    }


def _punktgroesse(anzahl: int) -> int:
    return next(g for grenze, g in _PUNKT_STUFEN if anzahl <= grenze)


def _farbplaetze(reihen: list[VerlaufReihe]) -> list[int]:
    """Platz jeder Reihe in der Farbfolge: Messreihen zaehlen durch; die k-te Glaettung
    traegt die Farbe der k-ten Messreihe (sie ist dieselbe Groesse, nur ruhiger — das
    Mittel der ersten Quelle also deren Farbe). Ohne Messreihe zaehlen Glaettungen selbst."""
    messreihen = sum(1 for r in reihen if r.art == "messung")
    plaetze: list[int] = []
    messung = glaettung = 0
    for reihe in reihen:
        if reihe.art == "gleitend":
            plaetze.append(min(glaettung, messreihen - 1) if messreihen else glaettung)
            glaettung += 1
        else:
            plaetze.append(messung)
            messung += 1
    return plaetze


def _reihe_option(
    reihe: VerlaufReihe,
    punkte: list[tuple[datetime, float]],
    *,
    farbe: int,
    hintergrund: bool,
    flaeche: bool,
    endwert: bool,
) -> dict[str, object]:
    """Eine Reihe in einer von drei Rollen.

    - Hintergrund (``hintergrund``): eine Messreihe NEBEN einer Glaettung — nur kleine,
      helle Punkte, keine Linie. Die Glaettung traegt das Bild.
    - Glaettung (``art="gleitend"``): kraeftige, ruhige Linie ohne Symbole.
    - Messreihe allein: Linie, bis ``_SYMBOLE_BIS`` Punkte mit Symbolen.

    ``endwert`` laesst den Loader den juengsten Wert an das Ende der Linie schreiben;
    ``flaeche`` legt eine zarte Flaeche unter die Linie.
    """
    serie: dict[str, object] = {
        "type": "line",
        "name": reihe.label,
        "connectNulls": False,
        "mnFarbe": farbe,
    }
    if hintergrund:
        serie["data"] = _daten(punkte, mit_luecken=False)
        serie["showSymbol"] = True
        serie["showAllSymbol"] = True
        serie["symbolSize"] = _punktgroesse(len(punkte))
        serie["lineStyle"] = {"opacity": 0}
        serie["mnForm"] = "hintergrund"
        serie["z"] = 2
    else:
        daten = _daten(punkte, mit_luecken=True)
        serie["data"] = daten
        serie["z"] = 4 if reihe.art == "gleitend" else 3
        if reihe.art == "gleitend":
            serie["lineStyle"] = {"width": 2.5}
            serie["smooth"] = True
            serie["smoothMonotone"] = "x"
            serie["showSymbol"] = _hat_einzelpunkt(daten)
            serie["symbolSize"] = 3
        elif len(punkte) <= _SYMBOLE_BIS:
            serie["showSymbol"] = True
            serie["symbolSize"] = 7 if len(punkte) <= 12 else 5
        else:
            serie["showSymbol"] = _hat_einzelpunkt(daten)
            serie["symbolSize"] = 3
        if flaeche and all(d[1] is not None for d in daten):
            # nur unter einer durchgehenden Linie: in Stuecken wirkt die Flaeche wie Balken
            serie["areaStyle"] = {"opacity": 0.08}
        if punkte:
            serie["markPoint"] = _letzter_punkt(punkte)
            if endwert:
                serie["mnEndwert"] = True
    if reihe.achse == "rechts":
        serie["yAxisIndex"] = 1
    return serie


def _spanne_option(
    chart: VerlaufChartInput, punkte: list[list[tuple[datetime, float]]]
) -> list[dict[str, object]]:
    """Form "spanne": je Zeitpunkt ein senkrechter Strich vom unteren zum oberen Wert, an
    beiden Enden ein Punkt. Drei Reihen: die Striche (stumm, ohne Tooltip) und je eine
    Punktreihe fuer oben und unten — ein Wert ohne Gegenstueck bleibt als Punkt stehen."""
    oben, unten = punkte
    unten_je_t = dict(unten)
    striche: list[list[object]] = []
    for t, wert in oben:
        if t in unten_je_t:
            iso = _iso(t)
            striche += [[iso, unten_je_t[t]], [iso, wert], [iso, None]]
    paare = len(striche) // 3
    breite, punkt = next((b, p) for grenze, b, p in _STRICH_STUFEN if paare <= grenze)
    series: list[dict[str, object]] = [
        {
            "type": "line",
            "name": "Spanne",
            "mnFarbe": 0,
            "mnForm": "spanne",
            "data": striche,
            "connectNulls": False,
            "symbol": "none",
            "showSymbol": False,
            "silent": True,
            "lineStyle": {"width": breite, "cap": "round"},
            "tooltip": {"show": False},
            "z": 1,
        }
    ]
    for platz, (reihe, pkt) in enumerate(zip(chart.reihen, punkte, strict=True)):
        serie: dict[str, object] = {
            "type": "line",
            "name": reihe.label,
            "mnFarbe": platz,
            "data": _daten(pkt, mit_luecken=False),
            "connectNulls": False,
            "showSymbol": True,
            "showAllSymbol": True,
            "symbolSize": punkt,
            "lineStyle": {"opacity": 0},
            "z": 3,
        }
        if pkt:
            serie["markPoint"] = _letzter_punkt(pkt)
            serie["mnEndwert"] = True
        series.append(serie)
    return series


def _schritt(spanne: float, teile: int) -> float:
    """Runder Achsenschritt (1, 2, 5 x 10^n), mit dem ``spanne`` selbst in hoechstens
    ``teile`` Abschnitte zerfaellt."""
    roh = spanne / teile
    zehner = 10 ** math.floor(math.log10(roh))
    return next(f * zehner for f in (1, 2, 5, 10) if roh <= f * zehner)


def _runde_grenzen(tief: float, hoch: float) -> tuple[float, float, float]:
    """Achsengrenzen mit etwas Luft und der Schritt dazwischen: wenige runde Werte
    (rund ``_ACHSEN_TEILE`` Abschnitte), die Grenzen Vielfache des Schritts — sonst
    setzt ECharts an die krumme Untergrenze ein eigenes Label (77,5 neben 78). Liegt nichts
    unter null, beginnt die Achse nie unter null."""
    spanne = (hoch - tief) or abs(hoch) * 0.1 or 1.0
    rand = spanne * 0.08
    schritt = _schritt(spanne + 2 * rand, _ACHSEN_TEILE)
    unten = math.floor((tief - rand) / schritt) * schritt
    oben = math.ceil((hoch + rand) / schritt) * schritt
    if tief >= 0:
        unten = max(unten, 0.0)
    return round(unten, 6), round(oben, 6), round(schritt, 6)


def _werteachse(chart: VerlaufChartInput, alle_werte: list[float]) -> dict[str, object]:
    achse: dict[str, object] = {
        "type": "value",
        "scale": True,
        "splitNumber": _ACHSEN_TEILE - 1,
    }
    if chart.einheit:
        achse["name"] = chart.einheit
        achse["nameLocation"] = "end"
        achse["nameTextStyle"] = {"align": "left"}
    if chart.zielband_min is not None and chart.zielband_max is not None:
        # markArea erweitert die Achse nicht: ohne feste Grenzen wuerde ein Zielband
        # ausserhalb der Daten abgeschnitten.
        werte = [*alle_werte, chart.zielband_min, chart.zielband_max]
        achse["min"], achse["max"], achse["interval"] = _runde_grenzen(
            min(werte), max(werte)
        )
    return achse


def _rechte_werteachse(chart: VerlaufChartInput) -> dict[str, object]:
    """Zweite Werteachse (0.18.0) fuer Reihen mit ``achse="rechts"``: eigene, freie Skala,
    dieselbe Einheit, kein zweites Gitter (es lege sich schief ueber das erste).

    0.18.1: OHNE Achsennamen — die Einheit ist dieselbe wie links (dort steht sie). Welche
    Reihe rechts liegt, sagt die Legende unter dem Diagramm („rechte Achse")."""
    return {
        "type": "value",
        "scale": True,
        "position": "right",
        "splitNumber": _ACHSEN_TEILE - 1,
        "splitLine": {"show": False},
    }


def _zeitachse_stufen(chart: VerlaufChartInput) -> dict[str, object]:
    """Beschriftung der Zeitachse: bis ``_TAGESACHSE_BIS`` Tage tagesgenau („5. Dez", auch
    am Monatsersten), darueber nur Monate („Okt", „Nov"; am Jahreswechsel das Jahr) — eine
    Mischung aus beidem liest sich unruhig."""
    stufen = dict(_ZEIT_FORMAT)
    # Das Achsenende (23:59:59 des letzten Tags) bekommt nie ein eigenes Label.
    label: dict[str, object] = {
        "formatter": stufen,
        "hideOverlap": True,
        "showMaxLabel": False,
    }
    if (chart.bis - chart.von).days <= _TAGESACHSE_BIS:
        stufen["month"] = stufen["day"]
        return {"axisLabel": label}
    return {"minInterval": _MONAT_MS, "axisLabel": label}


def _endwert_breite(text: str) -> int:
    """Platz rechts der Zeichenflaeche fuer die Beschriftung des juengsten Werts (geschaetzt
    aus der Zeichenzahl; die Schrift ist ``web.text.caption`` plus eins, halbfett)."""
    return 16 + math.ceil(len(text) * 7.4)


def _rechter_rand(
    chart: VerlaufChartInput, series: list[dict[str, object]], hat_rechte_achse: bool
) -> int:
    if hat_rechte_achse:
        return 48
    breiten = [16]
    for serie in series:
        if serie.get("mnEndwert"):
            wert = serie["markPoint"]["data"][0]["coord"][1]  # type: ignore[index]
            breiten.append(_endwert_breite(zahl_de(wert, chart.dezimalstellen)))
    return max(breiten)


def verlauf_chart_option(chart: VerlaufChartInput) -> dict[str, object]:
    """ECharts-Option fuer das Diagramm — reines JSON, deterministisch, ohne Farben.

    Zeitfenster: ganze Tage von ``von`` bis einschliesslich ``bis``; Punkte ausserhalb
    fehlen. Zeitpunkte erscheinen als Berliner Wanduhr (ein ``date`` bleibt Datum).
    Zahlen- und Datumsformat von Achse und Tooltip setzt der Loader.

    Bild (0.40.0): EINE Linie traegt das Diagramm. Gibt es eine Glaettung, ist sie die
    kraeftige Linie, die Messwerte stehen als kleine helle Punkte dahinter; sonst ist die
    Messreihe selbst die Linie. Der juengste Wert ist als Punkt hervorgehoben und, wenn es
    nur eine Linie gibt, am rechten Rand beschriftet (bei mehreren Linien steht er in der
    Legende unter dem Diagramm). Eine grosse Luecke in den Daten unterbricht die Linie. Form "spanne": senkrechte Striche zwischen zwei Reihen.

    Schluessel mit Vorsatz ``mn`` sind Auftraege an den Loader, kein ECharts: ``mnFarbe``
    (Platz in der Farbfolge des Themes), ``mnEndwert`` (juengsten Wert beschriften) und
    ``mnForm`` (``hintergrund`` = helle Punkte, ``spanne`` = helle Striche ohne Tooltip; die
    Deckkraft haengt am Schema). Er setzt sie um und entfernt sie.

    Zweite Werteachse (0.18.0): liegt mindestens eine Reihe auf ``achse="rechts"``, ist
    ``yAxis`` eine Liste aus linker und rechter Achse, und jene Reihen zeigen mit
    ``yAxisIndex: 1`` auf die rechte; sonst bleibt ``yAxis`` ein einzelnes Objekt. Zielband
    und Achsengrenzen gelten nur fuer die linke Achse; der juengste Wert wird dann nicht
    beschriftet (dort steht die rechte Achse).
    """
    punkte = [_punkte(r, chart) for r in chart.reihen]
    hat_rechte_achse = any(r.achse == "rechts" for r in chart.reihen)
    if chart.form == "spanne":
        series = _spanne_option(chart, punkte)
    else:
        hat_glaettung = any(r.art == "gleitend" for r in chart.reihen)
        linien = [r for r in chart.reihen if r.art == "gleitend" or not hat_glaettung]
        allein = len(chart.reihen) == 1
        series = [
            _reihe_option(
                r,
                p,
                farbe=platz,
                hintergrund=hat_glaettung and r.art == "messung",
                flaeche=allein and chart.zielband_min is None and len(p) > _FLAECHE_AB,
                endwert=len(linien) == 1 and not hat_rechte_achse,
            )
            for r, p, platz in zip(
                chart.reihen, punkte, _farbplaetze(chart.reihen), strict=True
            )
        ]
    erste = series[0]

    if chart.zielband_min is not None and chart.zielband_max is not None:
        erste["markArea"] = {
            "silent": True,
            "data": [[{"yAxis": chart.zielband_min}, {"yAxis": chart.zielband_max}]],
        }
    marken = [m for m in chart.markierungen if _im_fenster(berlin_wanduhr(m.t), chart)]
    if marken:
        erste["markLine"] = {
            "silent": True,
            "symbol": "none",
            "data": [
                {
                    "xAxis": _iso(berlin_wanduhr(m.t)),
                    "label": {"formatter": m.label, "position": "end"},
                }
                for m in marken
            ],
        }

    # Die linke Achse (mit ihrem Zielband) richtet sich nur nach den linken Reihen: eine
    # Summe in anderer Groessenordnung auf der rechten Achse blaeht sie nicht auf.
    links = _werteachse(
        chart,
        [
            w
            for reihe, pkt in zip(chart.reihen, punkte, strict=True)
            if reihe.achse == "links"
            for _, w in pkt
        ],
    )

    option: dict[str, object] = {
        "animationDuration": 300,
        "aria": {
            "enabled": True,
            "label": {"description": chart.beschreibung_text()},
        },
        "grid": {
            "left": 44,
            "right": _rechter_rand(chart, series, hat_rechte_achse),
            "top": _OBEN_MIT_MARKEN if marken else 30 if chart.einheit else 14,
            "bottom": 28,
        },
        "xAxis": {
            "type": "time",
            "min": chart.von.isoformat(),
            "max": f"{chart.bis.isoformat()}T23:59:59",
            "axisTick": {"show": False},
            **_zeitachse_stufen(chart),
        },
        "yAxis": [links, _rechte_werteachse(chart)] if hat_rechte_achse else links,
        "series": series,
        "tooltip": {"trigger": "axis", "renderMode": "richText", "confine": True},
    }
    if any(punkte):
        # Kein Schieberegler: den Zeitraum waehlt die Seite (Knoepfe), mit zwei Fingern
        # oder Strg+Mausrad laesst sich hineinzoomen, ein Doppeltipp setzt zurueck (Loader).
        option["dataZoom"] = [{"type": "inside", "zoomOnMouseWheel": "ctrl"}]
    else:
        # Ohne Werte gibt es nichts zu zoomen: nur die Achse und der Hinweis.
        option["graphic"] = {
            "type": "text",
            "left": "center",
            "top": "middle",
            "silent": True,
            "style": {"text": _LEERES_FENSTER, "fontSize": 14},
        }
    if marken and chart.einheit:
        # Die Marken sind ueber der Zeichenflaeche beschriftet: die Einheit rueckt darueber.
        links["nameGap"] = _OBEN_MIT_MARKEN - 16
    return option


# ---------------------------------------------------------------------------
# HTML
# ---------------------------------------------------------------------------


def _json_fuer_script(option: dict[str, object]) -> str:
    """JSON fuer einen ``<script type="application/json">``-Block: ``<`` als ``\\u003c``,
    damit weder ``</script`` noch ``<!--`` im Block entstehen koennen."""
    return json.dumps(option, ensure_ascii=False, separators=(",", ":")).replace(
        "<", "\\u003c"
    )


def _legende(chart: VerlaufChartInput) -> str:
    """Legende als HTML: je Reihe ein Eintrag mit Farbmarke (Klasse ``--f<platz>``, dieselbe
    Farbfolge wie im Diagramm), Hintergrund-Messwerte mit Punkt statt Strich, bei mehreren
    Linien mit dem juengsten Wert im Fenster; danach das Zielband mit seinen Grenzen. Text bleibt Text (Screenreader, Ausfall der Bibliothek)."""
    hat_glaettung = any(r.art == "gleitend" for r in chart.reihen)
    # Mehrere Linien nebeneinander: der juengste Wert steht hier, nicht im Bild (dort
    # laegen die Beschriftungen aufeinander).
    mit_wert = chart.form == "linie" and not hat_glaettung and len(chart.reihen) > 1
    teile = []
    for r, platz in zip(chart.reihen, _farbplaetze(chart.reihen), strict=True):
        punkt = chart.form == "spanne" or (hat_glaettung and r.art == "messung")
        klassen = f"verlauf-chart__reihe verlauf-chart__reihe--f{platz}"
        if punkt:
            klassen += " verlauf-chart__reihe--punkt"
        text = escape(f"{r.label} (rechte Achse)" if r.achse == "rechts" else r.label)
        punkte = _punkte(r, chart) if mit_wert else []
        if punkte:
            wert = zahl_de(punkte[-1][1], chart.dezimalstellen)
            text += f' <b class="verlauf-chart__wert">{escape(wert)}</b>'
        teile.append(f'<span class="{klassen}">{text}</span>')
    if chart.zielband_min is not None and chart.zielband_max is not None:
        # Ohne ueberfluessige Nullen: „70–74 kg", nicht „70,0–74,0 kg".
        grenzen = (
            f"{zahl_de_kurz(chart.zielband_min, chart.dezimalstellen)}–"
            f"{zahl_de_kurz(chart.zielband_max, chart.dezimalstellen)}"
        )
        einheit = f" {chart.einheit}" if chart.einheit else ""
        teile.append(
            f'<span class="verlauf-chart__band">{escape(f"Zielband {grenzen}{einheit}")}'
            f"</span>"
        )
    return "".join(teile)


def render_verlauf_chart_html(chart: VerlaufChartInput, *, kennung: str) -> str:
    """``<figure>`` mit Zeichenflaeche, Datenblock und Textlegende.

    kennung: Bezeichner dieses Diagramms auf der Seite (nur ``a-z``, ``0-9``, ``-``);
    er verbindet Figur und Datenblock (``<kennung>-daten``) und muss auf der Seite
    eindeutig sein. Eine andere Schreibweise ist ein ``ValueError`` — der Wert landet
    in Attributen und wird nicht stillschweigend bereinigt.
    """
    if not _KENNUNG.fullmatch(kennung):
        raise ValueError(
            f"kennung darf nur a-z, 0-9 und '-' enthalten (und nicht leer sein), "
            f"nicht {kennung!r}"
        )
    option = verlauf_chart_option(chart)
    return (
        f'<figure class="verlauf-chart" data-verlauf-chart="{kennung}" '
        f'data-form="{chart.form}" data-dezimalstellen="{chart.dezimalstellen}">'
        f'<div class="verlauf-chart__flaeche verlauf-chart__flaeche--h{chart.hoehe}" '
        f'role="img" aria-label="{escape(chart.beschreibung_text(), quote=True)}">'
        f"</div>"
        f'<script type="application/json" id="{kennung}-daten">'
        f"{_json_fuer_script(option)}</script>"
        f"<figcaption>{_legende(chart)}</figcaption>"
        f"</figure>"
    )


# ---------------------------------------------------------------------------
# Theme
# ---------------------------------------------------------------------------

#: Reihenfarben in fester Reihenfolge (Token-Familien color.diagram.*).
_REIHEN_FARBEN: tuple[str, ...] = ("indigo", "teal", "amber", "azure")


def echarts_theme(schema: Literal["hell", "dunkel"]) -> dict[str, object]:
    """ECharts-Theme aus den Design-Tokens; jede Farbe ist ein ``token_get``-Wert.

    Text und Gitter liegen auf den Tokens fuer GEDAEMPFTEN Text (``text-muted``, AA
    gegen die Flaeche) statt auf ``color.grey.600`` (#999999, nur 2,8:1) — die Beschriftung
    einer Messreihe muss lesbar bleiben.
    """
    if schema not in ("hell", "dunkel"):
        raise ValueError(f"schema muss 'hell' oder 'dunkel' sein, nicht {schema!r}")
    seite = "light" if schema == "hell" else "dark"
    text = token_get(f"color.{seite}.text-muted")
    tinte = token_get(f"color.{seite}.text")
    flaeche = token_get(
        f"color.{seite}.surface" if schema == "hell" else "color.dark.surface-elev"
    )
    rand = token_get(f"color.{seite}.border")
    gitter = token_get("color.grey.200" if schema == "hell" else "color.dark.border")
    groesse = int(token_get("web.text.caption").removesuffix("px"))

    zeitachse = {
        "axisLine": {"lineStyle": {"color": gitter}},
        "axisTick": {"lineStyle": {"color": gitter}},
        "axisLabel": {"color": text, "fontSize": groesse},
        "splitLine": {"show": False, "lineStyle": {"color": gitter}},
        "axisPointer": {"lineStyle": {"color": rand}},
    }
    werteachse = {
        "axisLine": {"show": False},
        "axisTick": {"show": False},
        "axisLabel": {"color": text, "fontSize": groesse},
        "nameTextStyle": {"color": text, "fontSize": groesse},
        "splitLine": {"show": True, "lineStyle": {"color": gitter}},
    }
    if schema == "hell":
        zielband = {"color": token_get("color.status.success-bg")}
    else:
        # Auf dunklem Grund wuerde das helle success-bg blenden: gleicher Ton wie
        # `color.status.success`, aber mit Deckkraft statt eigener Farbe.
        zielband = {"color": token_get("color.status.success"), "opacity": 0.14}

    return {
        "color": [token_get(f"color.diagram.{n}.base") for n in _REIHEN_FARBEN],
        "backgroundColor": "transparent",
        "textStyle": {
            "color": text,
            "fontFamily": css_font_stack("sans"),
            "fontSize": groesse,
        },
        "line": {
            "smooth": False,
            "symbol": "circle",
            "symbolSize": 6,
            "lineStyle": {"width": 2},
        },
        "timeAxis": zeitachse,
        "valueAxis": werteachse,
        "tooltip": {
            "backgroundColor": flaeche,
            "borderColor": rand,
            "borderWidth": 1,
            "padding": [8, 12],
            "textStyle": {"color": tinte, "fontSize": groesse},
            "axisPointer": {"lineStyle": {"color": rand}},
        },
        "markArea": {"itemStyle": zielband},
        "markLine": {
            "lineStyle": {"color": text, "type": "dashed", "width": 1},
            "label": {"color": text, "fontSize": groesse},
        },
    }


# ---------------------------------------------------------------------------
# Loader (JS)
# ---------------------------------------------------------------------------

_LOADER = """
"use strict";
(function () {
  if (!window.echarts) return;
  var echarts = window.echarts;
  var THEMES = {};
  THEMES["mn-hell"] = __THEME_HELL__;
  THEMES["mn-dunkel"] = __THEME_DUNKEL__;
  echarts.registerTheme("mn-hell", THEMES["mn-hell"]);
  echarts.registerTheme("mn-dunkel", THEMES["mn-dunkel"]);

  // Deckkraft der leisen Formen je Schema (auf dunklem Grund braucht es mehr).
  var LEISE = {
    "mn-hell": {hintergrund: 0.42, spanne: 0.22},
    "mn-dunkel": {hintergrund: 0.6, spanne: 0.34}
  };
  var RING = {"mn-hell": __RING_HELL__, "mn-dunkel": __RING_DUNKEL__};
  var SPRACHE = "de-DE";
  var MONATE = ["Januar", "Februar", "März", "April", "Mai", "Juni", "Juli", "August",
    "September", "Oktober", "November", "Dezember"];
  var TAGE = ["Sonntag", "Montag", "Dienstag", "Mittwoch", "Donnerstag", "Freitag",
    "Samstag"];
  // Nur die Zeitangaben; alles andere erbt ECharts aus seiner Grundsprache.
  echarts.registerLocale("DE", {
    time: {
      month: MONATE,
      monthAbbr: ["Jan", "Feb", "Mär", "Apr", "Mai", "Jun", "Jul", "Aug", "Sep", "Okt",
        "Nov", "Dez"],
      dayOfWeek: TAGE,
      dayOfWeekAbbr: ["So", "Mo", "Di", "Mi", "Do", "Fr", "Sa"]
    }
  });

  function zahl(wert, minimum, maximum) {
    return Number(wert).toLocaleString(SPRACHE, {
      minimumFractionDigits: minimum,
      maximumFractionDigits: maximum
    });
  }

  function zeitText(ms) {
    var d = new Date(ms);
    var tag = d.toLocaleDateString(SPRACHE, {
      day: "2-digit", month: "2-digit", year: "numeric"
    });
    if (d.getHours() === 0 && d.getMinutes() === 0) return tag;
    return tag + " " + d.toLocaleTimeString(SPRACHE, {
      hour: "2-digit", minute: "2-digit"
    });
  }

  function tooltipText(params, einheit, dezimalstellen, stumm) {
    var zeilen = [];
    params.forEach(function (p) {
      var w = p.value[1];
      // eine Luecke (Paar ohne Wert) und die Striche der Spanne tragen keine Zeile
      if (stumm[p.seriesIndex] || w === null || w === undefined || w === "-") return;
      if (!zeilen.length) zeilen.push(zeitText(p.axisValue));
      zeilen.push(
        p.marker + " " + p.seriesName + ": " +
        zahl(p.value[1], dezimalstellen, dezimalstellen) +
        (einheit ? " " + einheit : "")
      );
    });
    return zeilen.join("\\n");
  }

  // Auftraege aus der Option (Schluessel mit Vorsatz mn) in ECharts uebersetzen: Farbe aus
  // dem Theme, Beschriftung des juengsten Werts, Ring um den hervorgehobenen Punkt.
  // Liefert die Reihen, die im Tooltip schweigen (Striche der Spanne).
  function gestalten(option, schema, dezimalstellen) {
    var thema = THEMES[schema];
    var stumm = {};
    option.series.forEach(function (s, i) {
      var farbe;
      if (s.mnFarbe !== undefined) {
        farbe = thema.color[s.mnFarbe % thema.color.length];
        s.lineStyle = s.lineStyle || {};
        s.lineStyle.color = farbe;
        s.itemStyle = s.itemStyle || {};
        s.itemStyle.color = farbe;
        if (s.areaStyle) s.areaStyle.color = farbe;
        delete s.mnFarbe;
      }
      if (s.markPoint) {
        s.markPoint.itemStyle = {
          color: farbe, borderColor: RING[schema], borderWidth: 2, opacity: 1
        };
      }
      if (s.mnEndwert) {
        s.endLabel = {
          show: true,
          distance: 9,
          color: thema.tooltip.textStyle.color,
          fontSize: thema.textStyle.fontSize + 1,
          fontWeight: 600,
          formatter: function (p) {
            return zahl(p.value[1], dezimalstellen, dezimalstellen);
          }
        };
        delete s.mnEndwert;
      }
      if (s.mnForm === "spanne") {
        stumm[i] = true;
        s.lineStyle.opacity = LEISE[schema].spanne;
      } else if (s.mnForm === "hintergrund") {
        s.itemStyle = s.itemStyle || {};
        s.itemStyle.opacity = LEISE[schema].hintergrund;
      }
      delete s.mnForm;
    });
    return stumm;
  }

  // Streckenachse (0.26.0, data-achse="strecke"): x ist eine Strecke in km.
  function minSek(wert) {
    var s = Math.round(Number(wert));
    var m = Math.floor(s / 60);
    var rest = s - m * 60;
    return m + ":" + (rest < 10 ? "0" : "") + rest;
  }

  function streckenTooltip(params, einheit, wertText) {
    if (!params.length) return "";
    var zeilen = [zahl(params[0].axisValue, 0, 2) + " km"];
    params.forEach(function (p) {
      var w = p.value[1];
      if (w === null || w === undefined || w === "-") return;  // Luecke: kein Wert
      zeilen.push(
        p.marker + " " + p.seriesName + ": " + wertText(w) +
        (einheit ? " " + einheit : "")
      );
    });
    return zeilen.join("\\n");
  }

  function streckeStarten(option, figur, schema) {
    var dezimalstellen = parseInt(figur.getAttribute("data-dezimalstellen"), 10);
    var format = figur.getAttribute("data-wertformat");
    var wertText = format === "min_sek"
      ? minSek
      : function (w) { return zahl(w, 0, dezimalstellen); };
    var einheit = option.yAxis.name || "";
    var rand = THEMES[schema].timeAxis.axisLine.lineStyle.color;
    option.yAxis.axisLabel = {formatter: wertText};
    option.xAxis.axisLabel = {
      hideOverlap: true,
      formatter: function (wert) { return zahl(wert, 0, 2); }
    };
    option.xAxis.axisLine = {show: true, lineStyle: {color: rand}};
    option.xAxis.axisTick = {show: true, lineStyle: {color: rand}};
    option.tooltip.formatter = function (params) {
      return streckenTooltip(params, einheit, wertText);
    };
  }

  function start(figur) {
    var flaeche = figur.querySelector(".verlauf-chart__flaeche");
    var daten = document.getElementById(
      figur.getAttribute("data-verlauf-chart") + "-daten"
    );
    if (!flaeche || !daten) return;
    var option = JSON.parse(daten.textContent);
    var dezimalstellen = parseInt(figur.getAttribute("data-dezimalstellen"), 10);
    var achsen = Array.isArray(option.yAxis) ? option.yAxis : [option.yAxis];
    var einheit = achsen[0].name || "";
    var dunkel = document.documentElement.dataset.schema === 'dunkel';
    var schema = dunkel ? "mn-dunkel" : "mn-hell";

    if (figur.getAttribute("data-achse") === "strecke") {
      streckeStarten(option, figur, schema);
    } else {
      var stumm = gestalten(option, schema, dezimalstellen);
      achsen.forEach(function (achse) {
        achse.axisLabel = {
          formatter: function (wert) { return zahl(wert, 0, dezimalstellen); }
        };
      });
      option.tooltip.formatter = function (params) {
        return tooltipText(params, einheit, dezimalstellen, stumm);
      };
    }
    if (option.graphic) {
      option.graphic.style.fill = THEMES[schema].textStyle.color;
      option.graphic.style.fontFamily = THEMES[schema].textStyle.fontFamily;
    }
    if (window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      option.animation = false;
    }

    var chart = echarts.init(flaeche, schema, {renderer: 'canvas', locale: "DE"});
    chart.setOption(option);
    if (option.dataZoom) {
      // Doppeltipp oder Doppelklick: zurueck zum ganzen Zeitraum.
      chart.getZr().on("dblclick", function () {
        chart.dispatchAction({type: "dataZoom", start: 0, end: 100});
      });
    }
    if (window.ResizeObserver) {
      new ResizeObserver(function () { chart.resize(); }).observe(flaeche);
    } else {
      window.addEventListener("resize", function () { chart.resize(); });
    }
    if (document.fonts && document.fonts.ready) {
      document.fonts.ready.then(function () { chart.resize(); });
    }
  }

  function alle() {
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-verlauf-chart]"), start
    );
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", alle);
  } else {
    alle();
  }
})();
"""


def render_verlauf_chart_js() -> str:
    """Loader-Skript: registriert beide Themes und startet jedes ``[data-verlauf-chart]``.

    Der Konsument legt den Text als eigene Datei ab (z. B. ``mn-verlauf-chart.js``) und
    bindet sie NACH der Bibliothek ein: ``<script src="…" defer>`` (unter einer
    Nonce-CSP traegt das Tag das Nonce der Antwort). NIE als Inline-Skript.

    Verhalten: liest die Option aus dem Datenblock ``#<kennung>-daten``, setzt die Auftraege
    mit Vorsatz ``mn`` um (Farbe aus dem Theme, Beschriftung des juengsten Werts, Ring um
    seinen Punkt, Deckkraft der leisen Formen) und entfernt sie, registriert die deutschen
    Monatsnamen, setzt bei Doppeltipp den Zoom zurueck, setzt das
    deutsche Zahlenformat (``Intl``, aus ``data-dezimalstellen`` und der Einheit der
    Werteachse) in Achse und Tooltip, waehlt das Theme ``mn-dunkel`` nur bei
    ``<html data-schema="dunkel">`` (die Seitenhuelle setzt es heute nicht), zeichnet auf
    Canvas, folgt der Containerbreite per ``ResizeObserver`` und schaltet bei
    ``prefers-reduced-motion`` die Animation ab. Fehlt ``window.echarts``, tut der Loader
    nichts. Kein ``eval``, kein ``innerHTML``, keine URL.

    Streckenachse (0.26.0): eine Figur mit ``data-achse="strecke"``
    (``render_strecken_verlauf_html``) bekommt eine deutsch beschriftete Streckenachse in
    km, einen Tooltip mit „<km> km“ in der ersten Zeile (eine Luecke ohne Zeile), das
    Wertformat aus ``data-wertformat`` (``min_sek``: Sekunden als Minuten:Sekunden) und
    Achslinie und Striche der Streckenachse in der Randfarbe des Themes. Jede andere Figur
    verhaelt sich wie zuvor.
    """
    loader = (
        _LOADER.replace(
            "__THEME_HELL__", json.dumps(echarts_theme("hell"), ensure_ascii=False)
        )
        .replace(
            "__THEME_DUNKEL__", json.dumps(echarts_theme("dunkel"), ensure_ascii=False)
        )
        .replace("__RING_HELL__", json.dumps(token_get("color.light.surface")))
        .replace("__RING_DUNKEL__", json.dumps(token_get("color.dark.surface")))
    )
    return loader.strip() + "\n"


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------


def render_verlauf_chart_css() -> str:
    """Komponenten-CSS — Layout, Hoehenstufen als Klassen, Legende mit Farbmarken
    (``--f0`` … ``--f3`` in der Farbfolge des Themes; dunkel bei ``data-schema="dunkel"``).

    Die Hoehe kommt NIE als ``style=``-Attribut, sondern ueber eine Klasse je Stufe
    (``--h180`` … ``--h600``), die eine Custom Property setzt. ``touch-action: pan-y``
    laesst die Seite senkrecht scrollen, waehrend waagerechtes Ziehen und Pinch beim
    Diagramm ankommen.
    """
    stufen = "\n".join(
        f".verlauf-chart__flaeche--h{h} {{\n  --verlauf-hoehe: {h}px;\n}}"
        for h in _HOEHEN_STUFEN
    )
    farben = "\n".join(
        f".verlauf-chart__reihe--f{i} {{\n"
        f"  --verlauf-farbe: var(--color-diagram-{n}-base, "
        f"{token_get(f'color.diagram.{n}.base')});\n}}"
        for i, n in enumerate(_REIHEN_FARBEN)
    )
    return (
        """
.verlauf-chart {
  margin: 0;
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
}
.verlauf-chart__flaeche {
  width: 100%;
  height: var(--verlauf-hoehe, 260px);
  touch-action: pan-y;
}
.verlauf-chart figcaption {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-1, 4px) var(--space-4, 16px);
  margin-top: var(--space-2, 8px);
  font-size: var(--web-text-caption, 12px);
  line-height: var(--web-leading-caption, 1.4);
  color: var(--color-light-text-muted, #6b7280);
}
.verlauf-chart__reihe,
.verlauf-chart__band {
  display: inline-flex;
  align-items: center;
  gap: 6px;
}
.verlauf-chart__reihe::before,
.verlauf-chart__band::before {
  content: "";
  flex: none;
  width: 14px;
  height: 3px;
  border-radius: 2px;
  background: var(--verlauf-farbe, currentColor);
}
.verlauf-chart__wert {
  font-weight: 600;
  color: var(--color-light-text, #1e1b4b);
}
:root[data-schema="dunkel"] .verlauf-chart__wert {
  color: var(--color-dark-text, #f5f5f7);
}
.verlauf-chart__reihe--punkt::before {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  opacity: 0.55;
}
.verlauf-chart[data-form="spanne"] .verlauf-chart__reihe--punkt::before {
  opacity: 1;
}
.verlauf-chart__band::before {
  height: 10px;
  background: var(--color-status-success-bg, #e8f5e9);
}
:root[data-schema="dunkel"] .verlauf-chart figcaption {
  color: var(--color-dark-text-muted, #888894);
}
:root[data-schema="dunkel"] .verlauf-chart__band::before {
  background: var(--color-status-success, #2e7d32);
  opacity: 0.35;
}
__FARBEN__
""".strip().replace("__FARBEN__", farben)
        + "\n"
        + stufen
    )
