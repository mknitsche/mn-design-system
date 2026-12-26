"""Web-Renderer Sub-Nav — HTML + CSS, UX-Welle v0.2.

Konsumiert SubNavInput aus `_patterns.contracts`. L3 der 3-Layer-Affordance
(Spec §A5/A6): Auswahl-Navigation INNERHALB eines Tiers. Alle Tabs teilen den
Tier-Kontext der Sub-Nav.

CSS-Verhalten (Spec §A5/A6, Hover-Revision cld1-S21):
- Inaktiver Tab: nur Text, transparenter Hintergrund.
- Hover inaktiv: `var(--color-tier-<tier>-border)` — ein klar sichtbarer
  Tier-Tint (analog zum Masthead-Tier-Hover); die Link-Unterstreichung des
  Konsumenten wird im Nav-Kontext unterdrueckt.
- Aktiver Tab (`is-active`): `bg` + `text` des Tiers, dauerhafter Chip-Look —
  das Aktiv-Signal traegt die Tier-Textfarbe, der Hover die Tier-Flaeche.
- `transition: background 120ms`.
- Sub-Nav-Background bleibt weiss (Barrierefreiheit, Spec §A6).

Barrierefreiheit (Spec §A6):
- `<nav>` traegt `aria-label` (Default "Bereichs-Navigation", per
  `SubNavInput.aria_label` ueberschreibbar) — mehrere `<nav>` pro Seite
  (L1 Top-Nav + L3 Sub-Nav) muessen fuer Screenreader unterscheidbar sein.
- Der aktive Tab traegt zusaetzlich `aria-current="page"` — die
  Aktiv-Information ist damit nicht rein visuell.

Schmale Viewports (strikt unter `web.layout.bp-tablet`, 0.14.1/0.14.2):
- Die Tab-Zeile ist eine horizontal scrollbare Leiste INNERHALB der Sub-Nav.
- Rand-Hinweis (reines CSS, kein Skript): an einem Rand zeigt die Leiste einen
  Schatten genau dann, wenn dahinter noch Reiter liegen. Technik: zwei
  mitscrollende Deckflaechen (`background-attachment: local`) in Flaechenfarbe
  verdecken zwei am Rand stehende Schatten (`scroll`); der Schatten erscheint
  erst, wenn die Deckflaeche mit dem Inhalt weggescrollt ist.
- Aktiver Reiter im Ausschnitt: `scroll-initial-target: nearest` am aktiven Tab
  rollt die Leiste (nur sie, nie die Seite) beim ersten Layout dorthin;
  `scroll-snap-align: center` zentriert ihn, so dass beide Nachbarn sichtbar
  bleiben. Die Property kennt nur Chromium (ab 133) — fuer Safari und Firefox
  liefert `render_sub_nav_js()` einen Rueckfall als EXTERNE Skript-Datei (siehe
  dort); der Rand-Hinweis funktioniert in jedem Fall ohne Skript.
- Keine Animation: weder Transition noch weiches Scrollen
  (`prefers-reduced-motion` ist damit von selbst eingehalten).

CSS-Strategie wie kpi_card / wetter_strip: Token-Werte via CSS Custom
Properties, `render_sub_nav_css()` liefert Regeln fuer alle 6 Tiers.
"""

from __future__ import annotations

from html import escape

from mn_design_system.components._patterns.contracts import (
    SUBNAV_MAX_JE_GRUPPE,
    SubNavInput,
    SubNavTab,
    WebTier,
)
from mn_design_system.components.web.foundation import media_max_width_below
from mn_design_system.tokens import get

_TIERS: tuple[WebTier, ...] = (
    WebTier.BIBLIOTHEK,
    WebTier.ATELIER,
    WebTier.KABINETT,
    WebTier.START,
    WebTier.OBSERVATORIUM,
    WebTier.MAGAZIN,
    WebTier.ARCHIV,
)

# var()-Fallback je Tier (bg + border + text) — die ECHTEN color.tier.<tier>.*
# Werte aus tokens.py, damit Hover/Aktiv-Tabs auch ohne geladene tokens.css
# ihren Tier-Ton behalten.
_TIER_FALLBACK: dict[WebTier, tuple[str, str, str]] = {
    WebTier.BIBLIOTHEK: ("#f0fdf4", "#bbf7d0", "#166534"),
    WebTier.ATELIER: ("#fffbeb", "#fde68a", "#92400e"),
    WebTier.KABINETT: ("#fef2f2", "#fecaca", "#991b1b"),
    WebTier.START: ("#f0fdf4", "#bbf7d0", "#166534"),
    WebTier.OBSERVATORIUM: ("#fffbeb", "#fde68a", "#92400e"),
    WebTier.MAGAZIN: ("#f5f5f5", "#e5e7eb", "#374151"),
    WebTier.ARCHIV: ("#f5f5f5", "#e5e7eb", "#374151"),
}


# So viele Zeichen haben sieben Reiter zusammen, die mit engem Abstand noch in ein Telefon ab
# `_ENG_AB` passen (Geist, 12 px). Laengere stehen weiter auseinander und lassen sich schieben:
# eng und abgeschnitten waeren die Namen nicht mehr zu trennen.
_ENG_ZEICHEN = 56
_ENG_AB = "390px"

# Zwei mitrollende Deckflaechen ueber zwei festen Schatten (siehe Modulkopf).
_RANDHINWEIS = """
      linear-gradient(to right, var(--color-light-surface, #ffffff) 50%, transparent),
      linear-gradient(to left, var(--color-light-surface, #ffffff) 50%, transparent),
      linear-gradient(to right, var(--web-color-separator, #b4bcc8), transparent),
      linear-gradient(to left, var(--web-color-separator, #b4bcc8), transparent)"""


def render_sub_nav_html(input: SubNavInput, *, inline_css: bool = False) -> str:
    """Sub-Nav als HTML-Snippet (<nav> mit <a>-Tabs).

    inline_css=True hangt das Komponenten-CSS in einem <style>-Block an —
    fuer Single-Snippet-Embeds.
    """
    if input.form == "kompakt":
        return _render_kompakt_html(input, inline_css=inline_css)
    parts = []
    if inline_css:
        parts.append(f"<style>{render_sub_nav_css()}</style>")

    aria_label = escape(input.aria_label, quote=True)
    parts.append(
        f'<nav class="mn-sub-nav mn-sub-nav--{input.tier.value}" '
        f'aria-label="{aria_label}">'
    )
    parts.append('<div class="mn-sub-nav__inner">')
    for tab in input.tabs:
        classes = ["mn-sub-nav__tab"]
        aria_current = ""
        if tab.active:
            classes.append("is-active")
            aria_current = ' aria-current="page"'
        href = escape(tab.href, quote=True)
        label = escape(tab.label)
        parts.append(
            f'<a class="{" ".join(classes)}" href="{href}"{aria_current}>{label}</a>'
        )
    parts.append("</div>")
    parts.append("</nav>")
    return "".join(parts)


def _tab_html(tab: SubNavTab, *, gruppe_aktiv: bool | None = None) -> str:
    classes = ["mn-sub-nav__tab"]
    aria_current = ""
    if tab.active:
        classes.append("is-active")
        aria_current = ' aria-current="page"'
    marke = "" if gruppe_aktiv is None else _gruppe_aktiv_attr(gruppe_aktiv)
    return (
        f'<a class="{" ".join(classes)}" href="{escape(tab.href, quote=True)}"'
        f"{aria_current}{marke}>{escape(tab.label)}</a>"
    )


def _gruppe_aktiv_attr(aktiv: bool) -> str:
    return f' data-gruppe-aktiv="{"true" if aktiv else "false"}"'


def _aktive_gruppe(input: SubNavInput) -> int:
    """Index der Gruppe des aktiven Reiters; auf einem Reiter vor den Gruppen (der
    Uebersicht) die erste."""
    for i, g in enumerate(input.gruppen or []):
        if any(t.active for t in g.tabs):
            return i
    return 0


def _render_kompakt_html(input: SubNavInput, *, inline_css: bool) -> str:
    """Kompakte Form (0.24.0): Reiter vor den Gruppen, dann je Gruppe Name und Reiter in
    EINER Zeile (Rechner); am Handy zeigt der Schalter die Gruppen, darunter stehen nur
    die Reiter vor den Gruppen und die der aktiven Gruppe (`data-gruppe-aktiv`)."""
    gruppen = input.gruppen or []
    aktiv = _aktive_gruppe(input)
    parts = []
    if inline_css:
        parts.append(f"<style>{render_sub_nav_css(kompakt=True)}</style>")
    aria_label = escape(input.aria_label, quote=True)
    # Nur ohne Gruppen gibt es mehr als fuenf Reiter vor ihnen (Vertrag).
    lang = ""
    if len(input.tabs) > SUBNAV_MAX_JE_GRUPPE:
        lang = " mn-sub-nav--lang"
        if sum(len(t.label) for t in input.tabs) <= _ENG_ZEICHEN:
            lang += " mn-sub-nav--eng"
    parts.append(
        f'<nav class="mn-sub-nav mn-sub-nav--{input.tier.value} mn-sub-nav--kompakt{lang}" '
        f'aria-label="{aria_label}">'
    )
    if gruppen:
        felder = []
        for i, g in enumerate(gruppen):
            klasse = "mn-sub-nav__feld" + (" is-active" if i == aktiv else "")
            current = ' aria-current="true"' if i == aktiv else ""
            felder.append(
                f'<a class="{klasse}" href="{escape(g.tabs[0].href, quote=True)}"'
                f"{current}>{escape(g.label)}</a>"
            )
        parts.append(
            f'<div class="mn-sub-nav__schalter" role="group" aria-label="Gruppe">'
            f"{''.join(felder)}</div>"
        )
    parts.append('<div class="mn-sub-nav__inner">')
    parts.extend(_tab_html(t) for t in input.tabs)
    for i, g in enumerate(gruppen):
        marke = _gruppe_aktiv_attr(i == aktiv)
        parts.append(
            f'<span class="mn-sub-nav__gruppe"{marke}>{escape(g.label)}</span>'
        )
        parts.extend(_tab_html(t, gruppe_aktiv=i == aktiv) for t in g.tabs)
    parts.append("</div>")
    parts.append("</nav>")
    return "".join(parts)


def render_sub_nav_css(*, kompakt: bool = False) -> str:
    """Komponenten-CSS — Layout + 6 Tier-Modifier, Token-Werte via Custom Properties.

    ``kompakt=True`` (0.24.0) haengt die Regeln der kompakten Form an; ohne das Argument
    ist die Ausgabe byte-gleich zu 0.23.0.

    Konsument muss `dist/css/tokens.css` einbinden, damit
    `var(--color-tier-bibliothek-bg)` etc. greift.
    """
    rules = [
        """
.mn-sub-nav {
  background: var(--color-light-surface, #ffffff);
  border-bottom: var(--web-stroke-line, 1px) solid var(--web-color-separator, #b4bcc8);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
}
.mn-sub-nav__inner {
  max-width: var(--web-layout-content-width, 1024px);
  margin-inline: auto;
  padding: var(--space-2, 8px) var(--web-layout-page-inset, 44px);
  display: flex;
  align-items: center;
  gap: var(--space-1, 4px);
}
.mn-sub-nav__tab {
  display: inline-block;
  padding: var(--space-1, 4px) var(--space-3, 12px);
  border-radius: var(--radius-subtle, 2px);
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  font-weight: 500;
  text-decoration: none;
  color: var(--color-light-text, #1e1b4b);
  background: transparent;
  transition: background 120ms;
}
.mn-sub-nav__tab:focus-visible {
  outline: var(--web-stroke-focus, 2px) solid var(--web-color-focus-ring, #4F46E5);
  outline-offset: 2px;
}
@media (%s) {
  .mn-sub-nav__inner {
    overflow-x: auto;
    scrollbar-width: thin;
    scrollbar-color: var(--web-color-separator, #b4bcc8) transparent;
    background-color: var(--color-light-surface, #ffffff);
    background-repeat: no-repeat;
    background-image:%s;
    background-position: left center, right center, left center, right center;
    background-size:
      var(--space-8, 32px) 100%%,
      var(--space-8, 32px) 100%%,
      var(--space-4, 16px) 100%%,
      var(--space-4, 16px) 100%%;
    background-attachment: local, local, scroll, scroll;
  }
  .mn-sub-nav__tab {
    flex: none;
    white-space: nowrap;
  }
  .mn-sub-nav__tab.is-active {
    scroll-snap-align: center;
    scroll-initial-target: nearest;
  }
}
""".strip()
        % (media_max_width_below("web.layout.bp-tablet"), _RANDHINWEIS)
    ]
    for tier in _TIERS:
        t = tier.value
        fb_bg, fb_border, fb_text = _TIER_FALLBACK[tier]
        rules.append(
            f".mn-sub-nav--{t} .mn-sub-nav__tab:not(.is-active):hover {{\n"
            f"  background: var(--color-tier-{t}-border, {fb_border});\n"
            f"  color: var(--color-light-text, #1e1b4b);\n"
            f"  text-decoration: none;\n"
            f"}}"
        )
        rules.append(
            f".mn-sub-nav--{t} .mn-sub-nav__tab.is-active {{\n"
            f"  background: var(--color-tier-{t}-bg, {fb_bg});\n"
            f"  color: var(--color-tier-{t}-text, {fb_text});\n"
            f"}}"
        )
    if kompakt:
        rules.append(_kompakt_css())
    return "\n".join(rules)


def _kompakt_css() -> str:
    """Regeln der kompakten Form (0.24.0); kommen NACH dem Basis-CSS und gewinnen bei
    gleicher Spezifitaet. Am Handy (bis `web.layout.bp-mobile`) EINE Zeile; passt sie nicht,
    laesst sie sich schieben, mit Randhinweis (0.44.0). Sechs und sieben Reiter
    (`mn-sub-nav--lang`) bleiben auch am Tablet in einer Zeile; sind ihre Namen kurz
    (`mn-sub-nav--eng`), stehen sie am Handy so eng, dass sie ganz hineinpassen."""
    bp_mobile = get("web.layout.bp-mobile")
    regeln = [
        """
.mn-sub-nav__schalter {
  display: none;
}
.mn-sub-nav--kompakt .mn-sub-nav__inner {
  flex-wrap: wrap;
  gap: 0;
  padding-block: 0;
}
.mn-sub-nav--kompakt .mn-sub-nav__tab {
  box-sizing: border-box;
  display: inline-flex;
  align-items: center;
  min-height: var(--web-touch-target, 44px);
  padding: 0 var(--space-3, 12px);
  border-radius: 0;
  border-bottom: var(--web-stroke-line-strong, 2px) solid transparent;
  background: transparent;
}
.mn-sub-nav--kompakt .mn-sub-nav__gruppe {
  display: inline-flex;
  align-items: center;
  min-height: var(--web-touch-target, 44px);
  padding-inline: var(--space-3, 12px);
  font-size: var(--web-text-caption, 12px);
  line-height: var(--web-leading-caption, 1.4);
  color: var(--color-light-text-muted, #6b7280);
}"""
    ]
    for tier in _TIERS:
        t = tier.value
        fb_bg, fb_border, fb_text = _TIER_FALLBACK[tier]
        regeln.append(
            f".mn-sub-nav--kompakt.mn-sub-nav--{t} .mn-sub-nav__tab:not(.is-active):hover {{\n"
            f"  background: transparent;\n"
            f"  border-bottom-color: var(--color-tier-{t}-border, {fb_border});\n"
            f"}}"
        )
        regeln.append(
            f".mn-sub-nav--kompakt.mn-sub-nav--{t} .mn-sub-nav__tab.is-active {{\n"
            f"  background: transparent;\n"
            f"  border-bottom-color: var(--color-tier-{t}-text, {fb_text});\n"
            f"  color: var(--color-tier-{t}-text, {fb_text});\n"
            f"}}"
        )
        regeln.append(
            f".mn-sub-nav--kompakt.mn-sub-nav--{t} .mn-sub-nav__feld.is-active {{\n"
            f"  background: var(--color-tier-{t}-bg, {fb_bg});\n"
            f"  color: var(--color-tier-{t}-text, {fb_text});\n"
            f"}}"
        )
    # Unter bp-tablet loest die Basis die Zeile in eine scrollbare Leiste auf; die kompakte
    # Form bricht stattdessen um (Tablet) bzw. bleibt am Handy einzeilig.
    regeln.append(
        f"""
@media ({media_max_width_below("web.layout.bp-tablet")}) {{
  .mn-sub-nav--kompakt .mn-sub-nav__inner {{
    overflow-x: visible;
    background-image: none;
  }}
  .mn-sub-nav--kompakt.mn-sub-nav--lang .mn-sub-nav__inner {{
    flex-wrap: nowrap;
    overflow-x: auto;
    background-image:{_RANDHINWEIS};
  }}
}}
@media (max-width: {bp_mobile}) {{
  .mn-sub-nav--kompakt .mn-sub-nav__schalter {{
    display: flex;
    gap: var(--space-1, 4px);
    padding: var(--space-1, 4px) var(--web-layout-page-inset, 16px) 0;
  }}
  .mn-sub-nav--kompakt .mn-sub-nav__feld {{
    box-sizing: border-box;
    flex: 1 1 0;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    min-height: var(--web-touch-target, 44px);
    border: var(--web-stroke-line, 1px) solid var(--web-color-separator, #b4bcc8);
    border-radius: var(--radius-subtle, 2px);
    font-size: var(--web-text-ui, 14px);
    font-weight: 500;
    text-decoration: none;
    color: var(--color-light-text, #1e1b4b);
  }}
  .mn-sub-nav--kompakt .mn-sub-nav__feld:focus-visible {{
    outline: var(--web-stroke-focus, 2px) solid var(--web-color-focus-ring, #4F46E5);
    outline-offset: var(--space-1, 4px);
  }}
  .mn-sub-nav--kompakt .mn-sub-nav__inner {{
    flex-wrap: nowrap;
    overflow-x: auto;
    scrollbar-width: thin;
    padding-inline: var(--web-layout-page-inset, 16px);
    background-image:{_RANDHINWEIS};
  }}
  .mn-sub-nav--kompakt .mn-sub-nav__tab {{
    flex: 1 1 auto;
    justify-content: center;
    padding-inline: var(--space-1, 4px);
    font-size: var(--web-text-caption, 12px);
    line-height: var(--web-leading-caption, 1.4);
  }}
  .mn-sub-nav--kompakt.mn-sub-nav--lang .mn-sub-nav__inner {{
    padding-inline: var(--space-1, 4px);
  }}
  .mn-sub-nav--kompakt.mn-sub-nav--lang .mn-sub-nav__tab {{
    padding-inline: var(--space-2, 8px);
  }}
  .mn-sub-nav--kompakt .mn-sub-nav__gruppe,
  .mn-sub-nav--kompakt [data-gruppe-aktiv="false"] {{
    display: none;
  }}
}}
@media ({_ENG_AB} <= width <= {bp_mobile}) {{
  .mn-sub-nav--kompakt.mn-sub-nav--eng .mn-sub-nav__tab {{
    padding-inline: calc(var(--space-1, 4px) / 2);
  }}
}}""".strip()
    )
    return "\n".join(regeln)


# Rueckfall fuer Browser ohne `scroll-initial-target` (Safari, Firefox): rollt die
# Leiste so, dass der aktive Tab mittig steht — dieselbe Position, die
# `scroll-initial-target` + `scroll-snap-align: center` im CSS erreicht.
_SUB_NAV_JS = """
(function () {
  function centre(bar) {
    var tab = bar.querySelector(".mn-sub-nav__tab.is-active");
    if (!tab || bar.scrollWidth <= bar.clientWidth) return;
    var b = bar.getBoundingClientRect();
    var t = tab.getBoundingClientRect();
    bar.scrollLeft += t.left + t.width / 2 - (b.left + b.width / 2);
  }
  function run() {
    Array.prototype.forEach.call(
      document.querySelectorAll(".mn-sub-nav__inner"),
      function (bar) {
        centre(bar);
        var placed = bar.scrollLeft;
        if (document.fonts && document.fonts.ready) {
          document.fonts.ready.then(function () {
            if (bar.scrollLeft === placed) centre(bar);
          });
        }
      }
    );
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", run);
  } else {
    run();
  }
})();
"""


def render_sub_nav_js() -> str:
    """Skript, das den aktiven Tab der scrollbaren Sub-Nav mittig ins Bild rollt.

    Nur noetig fuer Browser ohne CSS `scroll-initial-target` (Safari, Firefox);
    Chromium erledigt es allein per CSS (`render_sub_nav_css()`), und das Skript
    ist dort wirkungsgleich. Der Rand-Hinweis braucht das Skript NICHT.

    Einbindung (CSP `script-src 'self'`, kein 'unsafe-inline' noetig):
    der Konsument legt diesen Text als eigene Datei ab (z. B. `mn-sub-nav.js`
    neben seinem CSS) und bindet sie im `<head>` ein:
    `<script src="/pfad/mn-sub-nav.js" defer></script>`. NIE als Inline-Skript.
    Unter einer Nonce-CSP (`script-src 'nonce-…'`, ohne `'self'`) traegt das Tag
    das nonce der Antwort: `<script src="…" nonce="…" defer></script>`.
    `defer` ist Empfehlung, keine Pflicht: steht das Skript im `<head>` ohne
    `defer` (oder am Ende des `<body>`), wartet es selbst auf das fertige Dokument.

    Verhalten: scrollt ausschliesslich `.mn-sub-nav__inner` (`scrollLeft`), nie die
    Seite und keine Vorfahren (kein `scrollIntoView`), und ohne Animation — das
    Skript ist damit `prefers-reduced-motion`-neutral. Eine Leiste ohne Ueberlauf
    bleibt unberuehrt. Nach dem Laden der Schriften wird einmal nachzentriert,
    aber nur, wenn die Leiste in der Zwischenzeit nicht bewegt wurde (dieser
    Teil ist nicht getestet).
    """
    return _SUB_NAV_JS.strip() + "\n"
