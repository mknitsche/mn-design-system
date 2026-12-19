"""Satzspiegel — drei Spuren im CSS-Grid, 0.31.0 (Spec Satzspiegel §§ 2–3, KT-1 2026-12-18).

Jede Seite steht in einem Raster mit drei Spuren und den benannten Linien `voll`, `breit`, `text`:

1. Lesespalte (`text`) — alles, was man liest (Absatz, Ueberschrift, Liste, Zitat, Reiter, Hinweisband).
   Breite `--web-satz-text` in `em` (Standard `web.satz.text`, Regler Zeilenbreite: `render_breite_css`).
2. Werkbreite (`breit`) — was man betrachtet oder bedient (Bilderreihen, Kacheln, Tabellen); Kopf und Fuss.
   Die Breite setzt die Seite als `--mn-satz-werk` (z. B. `:root { --mn-satz-werk: 60rem; }`); ohne sie reicht
   `breit` bis an den Rand `web.satz.rand`.
3. Randlos (`voll`) — was Raum braucht (Titelbild, Netz, Mindmap).

Anker: `.mn-satz` stellt die Lesespalte in die Mitte der Werkbreite (Leseseiten); `.mn-satz--links` stellt sie
an deren linken Rand und legt rechts daneben die Randspalte (Linie `rand`, Abstand `web.satz.spalt`;
Arbeitsseiten). Die Randspalte ist ein Geschwister NACH dem Textblock (`.mn-satz__rand`) und hat die
Mindestbreite `--mn-satz-randspalte` (12rem); reicht das Fenster nicht, wird die Lesespalte schmaler (0.31.2). Unter
`web.satz.umbruch` steht sie unter der Lesespalte.

Kleiner werden die Spuren von selbst (`min()`, `minmax()`): erst die Raender zwischen den Spuren, dann die Lesespalte,
die nie breiter als das Fenster ohne Rand wird. Die Lesespalte rechnet in `em` der Schrift des Rasters (es erbt den
Fliesstext): groessere Schrift macht sie in Pixeln breiter, die Zeichen je Zeile bleiben.

Klassen: Kinder von `.mn-satz` stehen in `text`; `.mn-satz__breit`, `.mn-satz__voll`, `.mn-satz__rand` setzen
die Spur. `.mn-satz__gruppe` (z. B. `<section>`) reicht das Raster an ihre Kinder weiter (`subgrid`).
CSS-Strategie: nur var(--…) mit Rueckfall auf den Token-Wert, keine Literalfarbe; keine Seite schreibt eigene
Breiten ausser `--mn-satz-werk`.
"""

from __future__ import annotations

from mn_design_system.tokens import get


def render_satzspiegel_css() -> str:
    """Raster mit den Spuren `voll`, `breit`, `text` (Anker Mitte) und `.mn-satz--links` (Randspalte)."""
    text = f"var(--web-satz-text, {get('web.satz.text')})"
    rand = f"var(--web-satz-rand, {get('web.satz.rand')})"
    spalt = f"var(--web-satz-spalt, {get('web.satz.spalt')})"
    werk = "var(--mn-satz-werk, 100%)"
    lese = f"min({text}, 100% - 2 * {rand})"
    # Randspalte: Mindestbreite; reicht das Fenster nicht, gibt die Lesespalte nach (Review 0.31.1: sonst
    # drueckte das Raster die Randspalte auf 0 px und die Seite lief seitlich ueber).
    randmin = "var(--mn-satz-randspalte, 12rem)"
    # Zusaetzlich durch die Werkbreite gedeckelt (Critic 0.35.0): sonst wuchs das Raster mit grosser Schrift und
    # breiter Zeile ueber `--mn-satz-werk` hinaus und der Inhalt stand links vor der Kopfkante.
    lese_links = f"min({text}, 100% - 2 * {rand} - {spalt} - {randmin}, {werk} - {spalt} - {randmin})"
    umbruch = get("web.satz.umbruch")
    kinder = ".mn-satz > *,\n.mn-satz__gruppe > *"
    return f"""
.mn-satz {{
  display: grid;
  grid-template-columns:
    [voll-start] minmax({rand}, 1fr)
    [breit-start] minmax(0, calc(({werk} - {text}) / 2))
    [text-start] {lese}
    [text-end] minmax(0, calc(({werk} - {text}) / 2))
    [breit-end] minmax({rand}, 1fr)
    [voll-end];
}}
.mn-satz--links {{
  grid-template-columns:
    [voll-start] minmax({rand}, 1fr)
    [breit-start text-start] {lese_links}
    [text-end] {spalt}
    [rand-start] minmax({randmin}, calc({werk} - {text} - {spalt}))
    [rand-end breit-end] minmax({rand}, 1fr)
    [voll-end];
}}
{kinder} {{
  grid-column: text;
  min-width: 0;
}}
.mn-satz > .mn-satz__breit,
.mn-satz__gruppe > .mn-satz__breit {{
  grid-column: breit;
}}
.mn-satz > .mn-satz__voll,
.mn-satz__gruppe > .mn-satz__voll {{
  grid-column: voll;
}}
.mn-satz > .mn-satz__gruppe,
.mn-satz__gruppe > .mn-satz__gruppe {{
  display: grid;
  grid-column: voll;
  grid-template-columns: subgrid;
}}
.mn-satz--links > .mn-satz__rand,
.mn-satz--links .mn-satz__gruppe > .mn-satz__rand {{
  grid-column: rand;
}}
@media (max-width: {umbruch}) {{
  .mn-satz--links {{
    grid-template-columns:
      [voll-start] minmax({rand}, 1fr)
      [breit-start text-start rand-start] {lese}
      [text-end rand-end breit-end] minmax({rand}, 1fr)
      [voll-end];
  }}
  .mn-satz--links > .mn-satz__rand,
  .mn-satz--links .mn-satz__gruppe > .mn-satz__rand {{
    grid-column: text;
  }}
}}
""".strip()
