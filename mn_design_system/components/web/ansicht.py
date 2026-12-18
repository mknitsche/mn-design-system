"""Ansicht-Modul — Schriftgroesse und Zeilenbreite fuer jede Seite mit Profilmenue, 0.31.0 (Spec Satzspiegel § 4).

Zwei Regler mit je drei Stufen (KT-1 2026-12-18): Schriftgroesse (`SCHRIFT_STUFEN`, setzt `<html data-schrift>`)
und Zeilenbreite (`BREITE_STUFEN`, setzt `<html data-breite>`). Das CSS uebersetzt die Attribute in `--web-text-*`
bzw. `--web-satz-text` (die Lesespalte des Satzspiegels). Die Wahl merkt sich der Browser je Adresse
(`localStorage`, Schluessel `schrift` und `breite`), kein Cookie.

Fuer Seiten mit eigenem Menue (ohne das Profilmenue des Design-Systems):

- `render_ansicht_css()` — Stufen-CSS beider Regler (`render_schrift_css()` + `render_breite_css()`).
- `render_ansicht_html()` — die beiden Gruppen „Schriftgröße“ und „Zeilenbreite“ (Klassen des Profilmenues).
- `render_ansicht_js()` — eigene Skriptdatei, synchron im `<head>` (wie `render_schema_js`), ohne Hell/Dunkel.

Seiten mit dem Profilmenue des Design-Systems nehmen `render_profilmenue_html(..., breite=True)` und
`render_schema_ansicht_js()` (das Schema-Skript samt Zeilenbreite, parameterlos wie `render_schema_js`) und dazu `render_ansicht_css()`.
"""

from __future__ import annotations

from mn_design_system.components.web.breite import BREITE_JS, render_breite_css
from mn_design_system.components.web.profilmenue import breite_gruppe, schrift_gruppe
from mn_design_system.components.web.schema import SCHRIFT_JS
from mn_design_system.components.web.schrift import render_schrift_css


def render_ansicht_css() -> str:
    """Stufen beider Regler: `:root[data-schrift]` und `:root[data-breite]`."""
    return render_schrift_css() + render_breite_css()


def render_ansicht_html() -> str:
    """Die Gruppen „Schriftgröße“ und „Zeilenbreite“ als Knoepfe (`data-schrift-wahl`, `data-breite-wahl`)."""
    return schrift_gruppe() + breite_gruppe()


def render_ansicht_js() -> str:
    """Skript, das `data-schrift` und `data-breite` vor dem ersten Zeichnen setzt und die Knoepfe bedient.

    Als eigene Datei ablegen und synchron im `<head>` per `<script src="…"></script>` einbinden (ohne `defer`).
    """
    js = (
        "(function () {\n  var root = document.documentElement;\n"
        + SCHRIFT_JS
        + BREITE_JS
        + "})();\n"
    )
    return js
