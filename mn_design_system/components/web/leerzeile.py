"""Leerzeile (0.45.0): ein leerer Abschnitt als eine Zeile, Titel links, leises Wort rechts."""

from html import escape

from mn_design_system.components._patterns.contracts import LeerzeileInput


def render_leerzeile_html(input: LeerzeileInput) -> str:
    """Steht an der Stelle der Karte oder des Aufklappers, solange nichts darin ist. Regeln in `render_desk_css()`."""
    kennung = f' id="{input.kennung}"' if input.kennung else ""
    h = f"h{input.ebene}"
    return (
        f'<div class="mn-desk mn-leerzeile mn-leerzeile--{input.form}"{kennung}>'
        f"<{h}>{escape(input.titel)}</{h}><span>{escape(input.wort)}</span></div>"
    )
