"""Web-Renderer Profil-Menue — HTML + CSS, 0.24.0 (Welle 1, Plan T24).

Konsumiert ProfilMenueInput aus `_patterns.contracts`. Das Menue gehoert zum Profil-Knopf des
Kopfes (`MastheadInput.profil`): „Darstellung“ mit drei Knoepfen (Automatisch · Hell · Dunkel,
`data-schema-wahl`, `aria-pressed`), seit 0.30.0 „Schriftgröße“ mit den Stufen des Schriftreglers
(`data-schrift-wahl`, `SCHRIFT_STUFEN`), seit 0.31.0 auf Wunsch (`breite=True`) „Zeilenbreite“
(`data-breite-wahl`, `BREITE_STUFEN`) und der Link „Profil ansehen“. Seit 0.36.0 traegt es auf Wunsch eigene
Eintraege (`ProfilMenueInput.eintraege`: Links oder ein POST-Formular wie „Abmelden“) untereinander am Ende; Seiten
mit eigenem Kopf setzen den Knopf mit `masthead.render_profil_knopf_html()`. Bedient wird es vom
Schema-Skript (`render_schema_js`); die Wahl liegt nur im Browser.

Ohne Skript bedienbar, mit Rueckfall (wie der Raumplan):
- Das HTML ist ein `<div id="profilmenue" popover>`; der Profil-Knopf oeffnet es per
  `popovertarget`.
- NUR wenn der Browser `:popover-open` kennt (`@supports selector(:popover-open)`), wird es ein
  schwebendes Menue am Knopf. Sonst steht es als sichtbarer Abschnitt dort, wo der Konsument es
  platziert (am Seitenende), und der Knopf ist ein Link auf `#profilmenue`.

`render_profilmenue_css()` traegt auch die Regeln des Profil-Knopfes im Kopf und das Verbergen der
Chips am Handy (kompakte Form mit Profil): die Ausgabe von `render_masthead_css()` bleibt so
byte-gleich zu 0.23.0.
CSS-Strategie: nur var(--…) mit Rueckfall, keine Literalfarbe, keine rohen Masse.
"""

from __future__ import annotations

from collections.abc import Iterable
from html import escape

from mn_design_system.components._patterns.contracts import (
    ProfilMenueEintrag,
    ProfilMenueInput,
)
from mn_design_system.components.web.breite import BREITE_STANDARD, BREITE_STUFEN
from mn_design_system.components.web.schrift import SCHRIFT_STUFEN
from mn_design_system.tokens import get

_WAHL = (("auto", "Automatisch"), ("hell", "Hell"), ("dunkel", "Dunkel"))


def wahl_gruppe(
    kennung: str,
    titel: str,
    attribut: str,
    stufen: Iterable[tuple[str, str]],
    standard: str,
) -> str:
    """Eine Gruppe von Wahlknoepfen des Menues: Titel `<p id="profilmenue-<kennung>">` und Knoepfe
    `<button data-<attribut>="<wert>" aria-pressed>`; gedrueckt ist anfangs `standard` (das Skript setzt die Wahl)."""
    knoepfe = "".join(
        f'<button type="button" class="mn-profilmenue__wahl" {attribut}="{wert}" '
        f'aria-pressed="{"true" if wert == standard else "false"}">{label}</button>'
        for wert, label in stufen
    )
    return (
        f'<p id="profilmenue-{kennung}" class="mn-profilmenue__titel">{titel}</p>'
        '<div class="mn-profilmenue__wahlen" role="group" '
        f'aria-labelledby="profilmenue-{kennung}">{knoepfe}</div>'
    )


def schrift_gruppe() -> str:
    """Gruppe „Schriftgröße“ (0.30.0, `SCHRIFT_STUFEN`)."""
    return wahl_gruppe(
        "schrift",
        "Schriftgröße",
        "data-schrift-wahl",
        ((w, n) for w, n, _ in SCHRIFT_STUFEN),
        "normal",
    )


def breite_gruppe() -> str:
    """Gruppe „Zeilenbreite“ (0.31.0, `BREITE_STUFEN`)."""
    return wahl_gruppe(
        "breite",
        "Zeilenbreite",
        "data-breite-wahl",
        ((w, n) for w, n, _ in BREITE_STUFEN),
        BREITE_STANDARD,
    )


def _eintrag_html(eintrag: ProfilMenueEintrag) -> str:
    """Ein eigener Eintrag (0.36.0): Link, bei `methode="post"` ein Formular mit Absende-Knopf in der Link-Klasse."""
    href = escape(eintrag.href, quote=True)
    label = escape(eintrag.label)
    if eintrag.methode == "post":
        return (
            f'<form class="mn-profilmenue__formular" method="post" action="{href}">'
            f'<button type="submit" class="mn-profilmenue__link">{label}</button></form>'
        )
    return f'<a class="mn-profilmenue__link" href="{href}">{label}</a>'


def _ausgaenge_html(input: ProfilMenueInput) -> str:
    """„Profil ansehen“ und die eigenen Eintraege. Ohne Eintraege steht der Link allein wie bis 0.35 (byte-gleich);
    mit Eintraegen stehen alle in `.mn-profilmenue__eintraege` untereinander."""
    profil = (
        ""
        if input.profil_href is None
        else f'<a class="mn-profilmenue__link" href="{escape(input.profil_href, quote=True)}">'
        "Profil ansehen</a>"
    )
    if not input.eintraege:
        return profil
    return (
        '<div class="mn-profilmenue__eintraege">'
        + profil
        + "".join(_eintrag_html(e) for e in input.eintraege)
        + "</div>"
    )


def render_profilmenue_html(
    input: ProfilMenueInput, *, inline_css: bool = False, breite: bool = False
) -> str:
    """Profil-Menue als `<div id="profilmenue" class="mn-profilmenue" popover>`.

    `breite=True` (0.31.0) setzt die Gruppe „Zeilenbreite“ hinter „Schriftgröße“; ohne das Argument bleibt die
    Ausgabe byte-gleich zu 0.30.0. `input.eintraege` (0.36.0) setzt eigene Eintraege ans Ende; ohne sie bleibt die
    Ausgabe byte-gleich zu 0.35. Zu Eintraegen gehoert `render_profilmenue_css(eintraege=True)`.
    """
    knoepfe = "".join(
        f'<button type="button" class="mn-profilmenue__wahl" data-schema-wahl="{wert}" '
        f'aria-pressed="{"true" if wert == "auto" else "false"}">{label}</button>'
        for wert, label in _WAHL
    )
    html = (
        '<div id="profilmenue" class="mn-profilmenue" popover '
        'aria-labelledby="profilmenue-titel">'
        f'<p id="profilmenue-titel" class="mn-profilmenue__titel">{escape(input.titel)}</p>'
        f'<div class="mn-profilmenue__wahlen" role="group" '
        f'aria-labelledby="profilmenue-titel">{knoepfe}</div>'
        + schrift_gruppe()
        + (breite_gruppe() if breite else "")
        + _ausgaenge_html(input)
        + "</div>"
    )
    if inline_css:
        return f"<style>{render_profilmenue_css()}</style>{html}"
    return html


#: Regeln der eigenen Eintraege (0.36.0): untereinander und linksbuendig, jeder in der Link-Gestaltung (Hoehe der
#: Tippflaeche aus `.mn-profilmenue__link`); die Gruppe haelt den Abstand des einzelnen Links zu den Wahlen, die
#: Eintraege folgen ohne weiteren Abstand. Der Absende-Knopf eines Formulars ohne Rahmen, Flaeche und Innenrand.
_EINTRAEGE_CSS = """
.mn-profilmenue__eintraege {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  margin-top: var(--space-2, 8px);
}
.mn-profilmenue__eintraege .mn-profilmenue__link {
  margin-top: 0;
}
.mn-profilmenue__formular {
  margin: 0;
}
.mn-profilmenue__formular .mn-profilmenue__link {
  padding: 0;
  font: inherit;
  background: transparent;
  border: 0;
  cursor: pointer;
}
"""


_KOMPAKT_CSS = """
.mn-profilmenue__titel {
  margin-bottom: var(--space-1, 4px);
}
.mn-profilmenue__wahlen + .mn-profilmenue__titel {
  margin-top: var(--space-3, 12px);
}
.mn-profilmenue__wahlen {
  gap: calc(var(--space-1, 4px) * 1.5);
}
.mn-profilmenue__wahl {
  position: relative;
  min-height: calc(var(--bedien-hoehe, 1.75rem) + var(--space-1, 4px) / 2);
  padding-inline: calc(var(--space-1, 4px) * 2.5);
}
.mn-profilmenue__eintraege {
  flex-direction: row;
  flex-wrap: wrap;
  justify-content: space-between;
  column-gap: var(--space-4, 16px);
  margin-top: var(--space-3, 12px);
  padding-top: var(--space-2, 8px);
  border-top: var(--web-stroke-line, 1px) solid var(--web-color-separator, #b4bcc8);
}
.mn-profilmenue__link,
.mn-profilmenue__eintraege .mn-profilmenue__link {
  position: relative;
  min-height: var(--bedien-hoehe, 1.75rem);
}
@media (any-pointer: coarse) {
  .mn-profilmenue__wahlen + .mn-profilmenue__titel {
    margin-top: var(--space-4, 16px);
  }
  .mn-profilmenue__eintraege {
    margin-top: var(--space-4, 16px);
  }
  .mn-profilmenue :is(.mn-profilmenue__wahl, .mn-profilmenue__link)::after {
    content: "";
    position: absolute;
    inset-inline: 0;
    top: 50%;
    height: var(--web-touch-target, 44px);
    transform: translateY(-50%);
  }
}
@supports selector(:popover-open) {
  .mn-profilmenue {
    padding: var(--space-3, 12px) var(--space-3, 12px) var(--space-2, 8px);
  }
}
"""


def render_profilmenue_css(*, eintraege: bool = False, kompakt: bool = False) -> str:
    """Komponenten-CSS — Menue, Profil-Knopf im Kopf, Chips am Handy verborgen.

    `eintraege=True` (0.36.0) haengt die Regeln der eigenen Eintraege an; ohne das Argument byte-gleich zu 0.35.
    `kompakt=True` (0.43.0) zeichnet die Schalter 30 px hoch und die Eintraege in einer Zeile; am Finger bleibt die
    Tippflaeche unsichtbar 44 px hoch. Ohne das Argument byte-gleich zu 0.42."""
    return (
        _basis_css()
        + (_EINTRAEGE_CSS.rstrip() if eintraege else "")
        + (_KOMPAKT_CSS.rstrip() if kompakt else "")
    )


def _basis_css() -> str:
    bp_mobile = get("web.layout.bp-mobile")
    return f"""
.mn-masthead__profil,
.mn-masthead__profil-link {{
  box-sizing: border-box;
  align-items: center;
  justify-content: center;
  min-width: var(--web-touch-target, 44px);
  min-height: var(--web-touch-target, 44px);
  padding: 0;
  font: inherit;
  color: var(--color-dark-text, #f5f5f7);
  text-decoration: none;
  background: transparent;
  border: 0;
  border-radius: var(--radius-round, 9999px);
  cursor: pointer;
}}
.mn-masthead__profil {{
  display: none;
  anchor-name: --mn-profil;
}}
.mn-masthead__profil-link {{
  display: inline-flex;
  anchor-name: --mn-profil;
}}
.mn-masthead__profil:hover,
.mn-masthead__profil-link:hover {{
  background: var(--web-color-separator-on-dark, rgba(255, 255, 255, 0.16));
}}
.mn-masthead__profil:focus-visible,
.mn-masthead__profil-link:focus-visible {{
  outline: var(--web-stroke-focus, 2px) solid var(--web-color-focus-ring, #4F46E5);
  outline-offset: var(--space-1, 4px);
}}
@media (max-width: {bp_mobile}) {{
  .mn-masthead--kompakt.mn-masthead--profil .mn-masthead__chip {{
    display: none;
  }}
}}
.mn-profilmenue {{
  display: block;
  box-sizing: border-box;
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  color: var(--color-light-text, #1e1b4b);
  background: var(--color-light-surface, #ffffff);
  padding: var(--space-4, 16px) var(--web-layout-page-inset, 44px);
}}
.mn-profilmenue__titel {{
  margin: 0 0 var(--space-2, 8px);
  font-size: var(--web-text-caption, 12px);
  font-weight: 600;
  text-transform: uppercase;
  color: var(--color-light-text-muted, #6b7280);
}}
.mn-profilmenue__wahlen + .mn-profilmenue__titel {{
  margin-top: var(--space-3, 12px);
}}
.mn-profilmenue__wahlen {{
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2, 8px);
}}
.mn-profilmenue__wahl {{
  box-sizing: border-box;
  min-height: var(--web-touch-target, 44px);
  padding-inline: var(--space-3, 12px);
  font: inherit;
  color: var(--color-light-text, #1e1b4b);
  background: transparent;
  border: var(--web-stroke-line, 1px) solid var(--web-color-separator, #b4bcc8);
  border-radius: var(--radius-round, 9999px);
  cursor: pointer;
}}
.mn-profilmenue__wahl[aria-pressed="true"] {{
  color: var(--color-light-surface, #ffffff);
  background: var(--color-light-accent, #4F46E5);
  border-color: var(--color-light-accent, #4F46E5);
}}
.mn-profilmenue__link {{
  display: inline-flex;
  align-items: center;
  min-height: var(--web-touch-target, 44px);
  margin-top: var(--space-2, 8px);
  color: var(--color-light-accent, #4F46E5);
  text-decoration: none;
}}
.mn-profilmenue__link:hover {{
  text-decoration: underline;
}}
.mn-profilmenue__wahl:focus-visible,
.mn-profilmenue__link:focus-visible {{
  outline: var(--web-stroke-focus, 2px) solid var(--web-color-focus-ring, #4F46E5);
  outline-offset: var(--space-1, 4px);
}}
@supports selector(:popover-open) {{
  .mn-masthead__profil {{
    display: inline-flex;
  }}
  .mn-masthead__profil-link {{
    display: none;
  }}
  .mn-profilmenue {{
    position: fixed;
    inset: auto;
    top: calc(var(--web-touch-target, 44px) + var(--space-2, 8px));
    right: var(--web-layout-page-inset, 16px);
    margin: 0;
    padding: var(--space-4, 16px);
    max-width: calc(100% - 2 * var(--web-layout-page-inset, 16px));
    border: var(--web-stroke-line, 1px) solid var(--web-color-separator, #b4bcc8);
    border-radius: var(--radius-card, 4px);
  }}
  .mn-profilmenue:not(:popover-open) {{
    display: none;
  }}
}}
@supports (top: anchor(bottom)) {{
  .mn-profilmenue {{
    position-anchor: --mn-profil;
    top: calc(anchor(bottom) + var(--space-1, 4px));
    right: anchor(right);
  }}
}}
""".strip()
