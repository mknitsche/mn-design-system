"""Web-Renderer Streckenform — die Linie einer Strecke als Server-SVG (0.26.0).

Konsumiert ``StreckenformInput``: vorab auf ein Raster ``0..raster`` normierte Punkte (Norden
oben, y nach oben). Die Komponente zeichnet nur diese Linie mit Start- und Zielmarke — keine
Karte, keine Kacheln, keine Lage, kein Massstab. Das SVG traegt kein Skript, kein ``style=`` und
keine Adresse ausser dem SVG-Namensraum; Farben und Strichstaerken kommen ueber Klassen aus
``render_streckenform_css()`` (Tokens als CSS-Variablen, hell und dunkel).

Start ist ein gefuellter Punkt, Ziel ein Ring — die zwei Marken unterscheiden sich in der Form,
nicht nur in der Farbe. Bei einer Runde (Start = Ziel) liegt der Ring um den Punkt.
"""

from __future__ import annotations

from html import escape

from mn_design_system.components._patterns.contracts import StreckenformInput
from mn_design_system.tokens import get

#: Radius der Startmarke und des Zielrings als Anteil des Rasters.
_MARKE = 0.018
_RING = 0.032

#: Die zwei Wurzeln des Dunkelmodus — derselbe Vertrag wie KPI-Karte und Schema-Skript (0.24.0).
_DUNKEL_GEWAEHLT = ':root[data-schema="dunkel"]'
_DUNKEL_AUTOMATISCH = ':root:not([data-schema="hell"])'


def _v(name: str, token: str) -> str:
    return f"var(--{name}, {get(token)})"


def render_streckenform_svg(input: StreckenformInput) -> str:
    """``<svg class="mn-streckenform">`` mit ``viewBox="0 0 raster raster"``, y gespiegelt.

    ``role="img"`` und ``aria-label`` aus ``beschreibung``. Die Linie skaliert ihre Strichstaerke
    nicht mit (``vector-effect``), die Marken haben eine feste Groesse im Raster.
    """
    r = input.raster
    punkte = [(x, r - y) for x, y in input.punkte]
    linie = " ".join(f"{x},{y}" for x, y in punkte)
    (sx, sy), (zx, zy) = punkte[0], punkte[-1]
    marke = max(1, round(r * _MARKE))
    ring = max(2, round(r * _RING))
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="mn-streckenform" '
        f'viewBox="0 0 {r} {r}" preserveAspectRatio="xMidYMid meet" role="img" '
        f'aria-label="{escape(input.beschreibung, quote=True)}" focusable="false">'
        f'<polyline class="mn-streckenform__linie" points="{linie}" fill="none" '
        f'stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke"/>'
        f'<circle class="mn-streckenform__ziel" cx="{zx}" cy="{zy}" r="{ring}" fill="none" '
        f'vector-effect="non-scaling-stroke"/>'
        f'<circle class="mn-streckenform__start" cx="{sx}" cy="{sy}" r="{marke}"/>'
        f"</svg>"
    )


def render_streckenform_css() -> str:
    """Komponenten-CSS — Groesse, Linie, Marken; Farben aus Tokens, hell und dunkel.

    Das SVG ist quadratisch und hoechstens 20rem breit;
    ``overflow: visible`` laesst Marken am Rand des Rasters ganz stehen.
    """
    linie_hell = _v("color-light-accent", "color.light.accent")
    marke_hell = _v("color-light-h1", "color.light.h1")
    linie_dunkel = _v("color-dark-accent", "color.dark.accent")
    marke_dunkel = _v("color-dark-text", "color.dark.text")

    def dunkel(wurzel: str) -> str:
        return (
            f"{wurzel} .mn-streckenform__linie {{\n  stroke: {linie_dunkel};\n}}\n"
            f"{wurzel} .mn-streckenform__start {{\n  fill: {marke_dunkel};\n}}\n"
            f"{wurzel} .mn-streckenform__ziel {{\n  stroke: {marke_dunkel};\n}}"
        )

    innen = dunkel(_DUNKEL_AUTOMATISCH).replace("\n", "\n  ")
    return (
        ".mn-streckenform {\n"
        "  display: block;\n"
        "  width: 100%;\n"
        "  max-width: 20rem;\n"
        "  aspect-ratio: 1 / 1;\n"
        "  overflow: visible;\n"
        "  padding: var(--space-3, 12px);\n"
        "  box-sizing: border-box;\n"
        "}\n"
        f".mn-streckenform__linie {{\n  stroke: {linie_hell};\n  stroke-width: 2.5px;\n}}\n"
        f".mn-streckenform__start {{\n  fill: {marke_hell};\n}}\n"
        f".mn-streckenform__ziel {{\n  stroke: {marke_hell};\n  stroke-width: 2px;\n}}\n"
        f"{dunkel(_DUNKEL_GEWAEHLT)}\n"
        f"@media (prefers-color-scheme: dark) {{\n  {innen}\n}}"
    )
