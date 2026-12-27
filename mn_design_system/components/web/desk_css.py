"""Gemeinsame Regeln für Desk. Alle Farben und Maße kommen aus dem Kern oder desk.*."""

from mn_design_system.components.web.auswahl_chip import render_auswahl_chip_css
from mn_design_system.components.web.bedien import render_bedien_css
from mn_design_system.tokens import get


def render_anhang_css() -> str:
    """Büroklammer mit Dateiliste einschließlich Bedien-Bausteinen und Schema."""
    return f"{render_bedien_css()}\n{_BASIS}\n{_ANHANG}".replace(
        "BP_MOBIL", get("web.layout.bp-mobile")
    )


def render_ki_knopf_css() -> str:
    """Einzelner KI-Knopf einschließlich Bedien-Bausteinen, Schema und Anhang."""
    return f"{render_bedien_css()}\n{_BASIS}\n{_DIALOG}\n{_KI}\n{_ANHANG}".replace(
        "BP_MOBIL", get("web.layout.bp-mobile")
    )


def render_blatt_css() -> str:
    """Einzelnes Blatt einschließlich Bedien-Bausteinen, Schema und Auswahl-Chip."""
    return f"{render_bedien_css()}\n{_BASIS}\n{_DIALOG}\n{render_auswahl_chip_css()}\n{_BLATT}".replace(
        "BP_MOBIL", get("web.layout.bp-mobile")
    )


def render_desk_css() -> str:
    """Alle Desk-Bausteine einschließlich KI-Knopf, Blatt, Rückmeldezeile, Leerzeile und Bedien-Bausteinen."""
    return (
        (
            f"{render_ki_knopf_css()}\n{_GRAFIK}\n{_KARTEN}\n{render_auswahl_chip_css()}\n{_BLATT}\n{_RUECKMELDUNG}\n{_LEERZEILE}"
        )
        .replace("BP_MOBIL", get("web.layout.bp-mobile"))
        .replace("BP_BUEHNE", get("web.satz.umbruch"))
    )


_BASIS = """
.mn-desk {
  color-scheme: light;
  --d-text: light-dark(var(--color-light-text, #1e1b4b), var(--color-dark-text, #f5f5f7));
  --d-meta: light-dark(var(--color-status-text-muted-on-surface, #5b6372), var(--color-grey-300, #cbd5e1));
  --d-grund: light-dark(var(--color-light-surface, #ffffff), var(--color-dark-surface, #14141a));
  --d-rand: light-dark(var(--color-light-border-subtle, #e5e7eb), var(--color-dark-border, #2d2d38));
  --d-ton: light-dark(var(--color-light-row-alt, #f0f4ff), var(--color-dark-surface-elev, #1f1f29));
  --d-jetzt: light-dark(var(--color-light-h2, #4338ca), var(--color-dark-h2, #a5b4fc));
  --d-fertig: light-dark(var(--color-status-success, #2e7d32), var(--color-dark-status-success, #5cb68d));
  --d-offen: light-dark(var(--color-light-text-muted, #6b7280), var(--color-dark-text-muted, #888894));
  box-sizing: border-box;
  min-width: 0;
  color: var(--d-text);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  overflow-wrap: anywhere;
}
:root[data-schema="dunkel"] .mn-desk { color-scheme: dark; }
@media (prefers-color-scheme: dark) {
  :root:not([data-schema="hell"]) .mn-desk { color-scheme: dark; }
}
.mn-desk-kopf, .mn-desk-aktionen {
  display: flex;
  align-items: center;
  gap: var(--space-3, 12px);
}
.mn-desk-kopf { justify-content: space-between; }
.mn-desk-kopf > * { min-width: 0; }
.mn-desk-kopf > .mn-ki { min-width: min-content; }
.mn-desk-aktionen { flex-wrap: wrap; }
.mn-desk-meta {
  display: block;
  margin-top: var(--bedien-meta-luft, 2px);
  color: var(--d-meta);
  font-weight: 400;
}
.mn-desk .mn-knopf, .mn-desk.mn-aufklapper > summary {
  color: var(--d-jetzt);
  border-color: var(--d-offen);
}
.mn-desk .mn-knopf--haupt {
  color: var(--d-grund);
  background: var(--d-jetzt);
  border-color: var(--d-jetzt);
}
.mn-desk .mn-knopf--still, .mn-desk .mn-knopf--still:hover:not(:disabled) {
  color: var(--d-meta);
  border-color: transparent;
}
.mn-desk .mn-feld {
  color: var(--d-text);
  background-color: var(--d-grund);
}
.mn-desk .mn-feld::placeholder { color: var(--d-meta); }
.mn-desk .mn-knopf:disabled { color: var(--d-meta); background: var(--d-ton); border-color: var(--d-offen); }
.mn-desk :is(.mn-knopf, .mn-feld, summary):focus-visible {
  outline-color: var(--d-jetzt);
}
@media (pointer: coarse), (max-width: BP_MOBIL) {
  .mn-desk .mn-knopf { min-width: var(--web-touch-target, 44px); }
  .mn-desk .mn-knopf::after {
    content: "";
    position: absolute;
    inset-inline: 0;
    top: 50%;
    height: max(100%, var(--web-touch-target, 44px));
    transform: translateY(-50%);
  }
  .mn-desk-kopf, .mn-desk-aktionen, .mn-desk.mn-aufklapper > summary {
    min-height: var(--web-touch-target, 44px);
  }
  .mn-desk-aktionen { row-gap: var(--space-4, 16px); }
}
""".strip()

# Rahmen von Blatt und „Sag’s Claude“: am Knopf (--x, --y aus dem Skript), am Telefon von oben über die ganze Breite.
_DIALOG = """
:is(.mn-blatt, .mn-ki__feld) {
  box-sizing: border-box;
  position: fixed;
  inset: var(--y, 0) auto auto var(--x, 0);
  margin: 0;
  width: min(var(--blatt-breite), 100%);
  max-width: 100%;
  max-height: calc(100dvh - 2 * var(--space-4, 16px));
  overflow: auto;
  overscroll-behavior: contain;
  padding: var(--space-4, 16px);
  border: var(--web-stroke-line, 1px) solid var(--d-offen);
  border-radius: var(--mn-r-flaeche, var(--radius-card, 4px));
  color: var(--d-text);
  background: var(--d-grund);
  text-align: left;
  box-shadow: 0 var(--space-2, 8px) var(--space-8, 32px) color-mix(in srgb, var(--color-dark-bg, #0a0a0d) 16%, transparent);
}
:is(.mn-blatt, .mn-ki__feld)::backdrop { background: transparent; }
:is(.mn-blatt, .mn-ki__feld):focus { outline: none; }
@media (max-width: BP_MOBIL) {
  :is(.mn-blatt, .mn-ki__feld) {
    --blatt: 1;
    inset: 0 0 auto;
    width: 100%;
    padding-block: calc(var(--space-3, 12px) + env(safe-area-inset-top)) var(--space-3, 12px);
    border-radius: 0 0 var(--radius-card, 4px) var(--radius-card, 4px);
  }
  :is(.mn-blatt, .mn-ki__feld)::backdrop { background: color-mix(in srgb, var(--color-dark-bg, #0a0a0d) 36%, transparent); }
}
""".strip()

_BLATT = """
.mn-blatt { --blatt-breite: 20rem; overflow: hidden; }
.mn-blatt--breit { --blatt-breite: 26rem; }
/* Kopf und Fuss stehen, dazwischen rollt es. */
.mn-blatt[open], .mn-blatt__form { display: flex; flex-direction: column; min-height: 0; }
.mn-blatt__form { flex: 0 1 auto; margin: 0; gap: var(--space-2, 8px); }
.mn-blatt .mn-desk-kopf { flex: none; min-height: 0; }
.mn-blatt .mn-desk-kopf > .mn-knopf { flex: none; }
/* Die Luft ringsum laesst dem Fokusrahmen Platz, der Gegenrand haelt die Kante. */
.mn-blatt__inhalt {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-3, 12px);
  min-height: 0;
  overflow: auto;
  overscroll-behavior: contain;
  padding: var(--space-1, 4px);
  margin: calc(-1 * var(--space-1, 4px));
}
.mn-blatt__inhalt > .mn-feld { width: 100%; }
.mn-blatt textarea.mn-feld { field-sizing: content; min-height: calc(2lh + 2 * var(--space-2, 8px)); max-height: var(--text-hoehe, 40dvh); resize: vertical; }
@supports (field-sizing: content) { .mn-blatt textarea.mn-feld { resize: none; } }
.mn-blatt__reihe { display: flex; flex-wrap: wrap; align-items: center; gap: var(--space-1, 4px) var(--space-3, 12px); color: var(--d-meta); }
.mn-blatt__wahl { display: flex; flex-wrap: wrap; gap: var(--space-2, 8px); min-width: 0; }
.mn-blatt__wahl .mn-chip { padding-inline: var(--space-2, 8px); font-size: var(--web-text-caption, 12px); }
.mn-blatt__fuss { margin-top: var(--space-1, 4px); }
.mn-blatt__fuss > [role="status"] { flex: 1; color: var(--d-meta); font-size: var(--web-text-caption, 12px); }
@media (max-width: BP_MOBIL) { .mn-blatt .mn-feld { font-size: var(--web-text-body, 17px); } }
/* Am Finger endet das Blatt bei 40 % der Hoehe, darunter liegt die Tastatur. Im Querformat bleibt es bedienbar. */
@media (pointer: coarse) {
  .mn-blatt { max-height: max(calc(40dvh - 2 * var(--space-4, 16px)), 12rem); }
  .mn-blatt .mn-feld { font-size: var(--web-text-body, 17px); }
  .mn-blatt__wahl { row-gap: var(--space-3, 12px); }
  /* Die Tippflaeche der Chips steht 6 px ueber, sonst rollte es darum. */
  .mn-blatt__inhalt { padding-block: var(--space-2, 8px); margin-block: calc(-1 * var(--space-2, 8px)); }
}
@media (pointer: coarse) and (max-width: BP_MOBIL) { .mn-blatt { max-height: max(40dvh, 12rem); } }
""".strip()

_RUECKMELDUNG = """
.mn-rueckmeldung {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0 var(--space-2, 8px);
  width: fit-content;
  max-width: 100%;
  min-height: var(--bedien-hoehe, 1.75rem);
  padding-inline: var(--space-3, 12px);
  border-radius: var(--mn-r-flaeche, var(--radius-card, 4px));
  background: var(--d-ton);
}
.mn-rueckmeldung:focus { outline: none; }
.mn-rueckmeldung .mn-knopf.mn-knopf--still { color: var(--d-jetzt); }
.mn-rueckmeldung .mn-knopf[aria-disabled="true"] { opacity: .6; cursor: default; }
/* Leer nimmt die Zeile keinen Platz ein und bleibt der Vorlesehilfe doch bekannt. */
.mn-rueckmeldung[data-leer]:not(.mn-rueckmeldung--platz) { position: absolute; min-height: 0; padding: 0; }
.mn-rueckmeldung[data-leer] { background: transparent; }
.mn-hervor {
  --hervor: color-mix(in srgb, var(--d-jetzt, var(--color-light-accent, #4F46E5)) 12%, transparent);
  border-radius: var(--mn-r-flaeche, var(--radius-card, 4px));
  box-shadow: inset 0 0 0 100vmax var(--hervor), 0 0 0 var(--space-1, 4px) var(--hervor);
}
@media (pointer: coarse) { .mn-rueckmeldung { min-height: var(--bedien-hoehe-touch, 2rem); } }
""".strip()

_LEERZEILE = """
.mn-leerzeile { display: flex; align-items: center; justify-content: space-between; gap: var(--space-3, 12px); }
.mn-leerzeile > * { min-width: 0; }
.mn-leerzeile > span { flex: none; max-width: 60%; color: var(--d-meta); font-size: var(--web-text-caption, 12px); text-align: right; }
.mn-leerzeile--karte {
  padding: var(--space-3, 12px) var(--space-5, 20px);
  background: var(--d-grund);
  border: var(--web-stroke-line, 1px) solid var(--d-rand);
  border-radius: var(--mn-r-flaeche, var(--radius-card, 4px));
}
.mn-leerzeile > :is(h2, h3) { font-size: var(--web-text-body, 17px); line-height: var(--web-leading-ui, 1.35); }
.mn-leerzeile--aufklapper { min-height: var(--bedien-aufklapper-hoehe, 2rem); }
.mn-leerzeile--aufklapper > :is(h2, h3) { color: var(--d-jetzt); font-size: var(--web-text-ui, 14px); font-weight: 600; }
@media (max-width: BP_BUEHNE) { .mn-leerzeile--karte { padding-inline: var(--space-4, 16px); } }
@media (pointer: coarse) { .mn-leerzeile--aufklapper { min-height: var(--web-touch-target, 44px); } }
""".strip()

_KI = """
.mn-ki { flex: none; display: inline-flex; }
.mn-ki .mn-ki__auf { white-space: nowrap; font-size: var(--web-text-caption, 12px); }
.mn-ki .mn-ki__auf:hover { color: var(--d-jetzt); }
.mn-ki--klein .mn-ki__auf span, .mn-ki [hidden] { display: none; }
.mn-ki--klein .mn-ki__auf { width: var(--bedien-hoehe, 1.75rem); }
.mn-ki__feld { --blatt-breite: var(--desk-buehne-spalte, 22rem); }
.mn-ki__feld b, .mn-ki__feld .mn-desk-kopf > .mn-knopf { flex: none; }
.mn-ki__feld .mn-desk-kopf > .mn-desk-meta { flex: 1; margin: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mn-ki__feld .mn-desk-kopf > [role="status"] { flex: 1; }
.mn-ki__feld .mn-desk-kopf:has(> :is([data-aufnehmen], .mn-anhang__knopf:not([hidden]))) { flex-wrap: wrap; justify-content: flex-start; min-height: 0; gap: var(--space-2, 8px); }
.mn-ki__feld .mn-desk-kopf:has(> :is([data-aufnehmen], .mn-anhang__knopf:not([hidden]))) > [role="status"]:not(:empty) { order: 1; flex: 1 0 100%; }
.mn-ki__feld :is([data-aufnehmen], .mn-anhang__knopf) ~ [data-senden] { margin-inline-start: auto; }
/* Die Tippflaeche der Knoepfe reicht unsichtbar in die Luecken, die Reihen sind darum so hoch wie die Knoepfe. */
.mn-ki__feld.mn-ki__feld :is(.mn-desk-kopf, .mn-desk-aktionen) { min-height: 0; row-gap: var(--space-2, 8px); }
.mn-ki__feld .mn-desk-aktionen { column-gap: var(--space-2, 8px); }
.mn-ki__feld > .mn-desk-aktionen { margin-top: var(--space-2, 8px); }
.mn-ki__feld > .mn-desk-kopf:has(> [data-senden]) { margin-top: var(--space-3, 12px); }
.mn-ki__feld .mn-feld {
  display: block;
  margin-top: var(--space-2, 8px);
  width: 100%;
  resize: vertical;
}
/* Faengt mit einer Zeile an und waechst beim Schreiben und Diktieren, bis die Knoepfe darunter noch im Bild bleiben; dann rollt es. */
.mn-ki__feld textarea.mn-feld { field-sizing: content; min-height: calc(1lh + 2 * var(--space-1, 4px)); max-height: var(--text-hoehe, 40dvh); }
@supports (field-sizing: content) { .mn-ki__feld textarea.mn-feld { resize: none; } }
.mn-ki__feld [role="status"] { color: var(--d-meta); }
@media (pointer: coarse) { .mn-ki__feld { --blatt-breite: 30rem; } }
@media (max-width: BP_MOBIL) {
  .mn-ki__feld .mn-feld { font-size: var(--web-text-body, 17px); }
}
/* Unter 16 px vergrößert iOS beim Tippen die ganze Seite. */
@media (pointer: coarse) { .mn-ki__feld .mn-feld { font-size: var(--web-text-body, 17px); } }
@media (prefers-reduced-motion: reduce) {
  .mn-desk, .mn-desk * { animation: none; transition: none; scroll-behavior: auto; }
}
""".strip()

_ANHANG = """
.mn-anhang [hidden], .mn-anhang__knopf[hidden] { display: none; }
.mn-anhang__knopf { flex: none; width: var(--bedien-hoehe, 1.75rem); padding: 0; }
.mn-anhang__liste { list-style: none; margin: 0; padding: 0; }
.mn-anhang__liste:not(:empty) { margin-top: var(--space-2, 8px); }
.mn-anhang__datei {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  align-items: center;
  column-gap: var(--space-3, 12px);
  padding-block: var(--space-2, 8px);
  border-top: var(--web-stroke-line, 1px) solid var(--d-rand);
}
.mn-anhang__name { grid-area: 1 / 1; display: flex; min-width: 0; white-space: pre; }
a.mn-anhang__name { color: var(--d-jetzt); text-decoration: none; }
a.mn-anhang__name:hover { text-decoration: underline; }
a.mn-anhang__name::after { content: ""; position: absolute; inset: 0; }
a.mn-anhang__name:focus-visible { outline: none; }
a.mn-anhang__name:focus-visible::after { outline: var(--web-stroke-focus, 2px) solid var(--d-jetzt); }
.mn-anhang__name > span { flex: none; }
.mn-anhang__name > span:first-child { flex: 0 1 auto; min-width: 0; overflow: hidden; text-overflow: ellipsis; }
.mn-anhang__datei > .mn-desk-meta { grid-area: 2 / 1; font-variant-numeric: tabular-nums; }
.mn-anhang__knoepfe { grid-area: 1 / 2 / span 2; display: flex; gap: var(--space-3, 12px); }
.mn-anhang__balken, .mn-anhang__satz { grid-column: 1 / -1; }
.mn-anhang__balken {
  appearance: none;
  display: block;
  width: 100%;
  height: var(--space-1, 4px);
  margin-top: var(--space-1, 4px);
  border: 0;
  border-radius: var(--radius-subtle, 2px);
  overflow: hidden;
  background: var(--d-rand);
}
.mn-anhang__balken::-webkit-progress-bar { background: var(--d-rand); }
.mn-anhang__balken::-webkit-progress-value { background: var(--d-jetzt); }
.mn-anhang__balken::-moz-progress-bar { background: var(--d-jetzt); }
.mn-anhang__satz { color: light-dark(var(--color-status-error-on-surface, #a43439), var(--color-dark-status-error, #f15f97)); }
.mn-anhang__satz:empty { display: none; }
.mn-anhang__stand { display: block; color: var(--d-meta); }
.mn-anhang__stand:not(:empty) { margin-top: var(--space-2, 8px); }
[data-ablegen] { outline: var(--web-stroke-focus, 2px) dashed var(--web-color-focus-ring, #4F46E5); }
@media (pointer: coarse), (max-width: BP_MOBIL) {
  .mn-anhang__datei { min-height: var(--web-touch-target, 44px); }
}
""".strip()

_GRAFIK = """
.mn-desk-vorlesen {
  position: absolute;
  width: var(--web-stroke-line, 1px);
  height: var(--web-stroke-line, 1px);
  clip-path: inset(50%);
  overflow: hidden;
  white-space: nowrap;
}
.mn-kreis {
  width: var(--desk-kreis-gross, 9rem);
  max-width: 100%;
  flex: none;
  display: grid;
  place-items: center;
  font-variant-numeric: tabular-nums;
}
.mn-kreis--mittel { width: var(--desk-kreis-mittel, 7.5rem); }
.mn-kreis--klein { width: var(--desk-kreis-klein, 6rem); }
.mn-kreis > * { grid-area: 1 / 1; text-align: center; }
.mn-kreis svg { width: 100%; transform: rotate(-90deg); fill: none; }
.mn-kreis circle { stroke-width: var(--desk-kreis-strich, 9); }
.mn-kreis__offen { stroke: var(--d-offen); }
.mn-kreis__fertig { stroke: var(--d-fertig); }
.mn-kreis__dran { stroke: var(--d-jetzt); }
.mn-kreis strong, .mn-anzeige strong {
  display: block;
  font-size: var(--web-text-h1, 33px);
  line-height: var(--web-leading-display, 1.1);
}
.mn-kreis span { color: var(--d-meta); }
.mn-kreis--klein strong { font-size: var(--web-text-h3, 23px); }
.mn-kreis--klein span { font-size: var(--web-text-caption, 12px); }
.mn-ziellinie svg {
  display: block;
  box-sizing: border-box;
  height: var(--space-8, 32px);
  padding-inline: var(--space-3, 12px);
  overflow: visible;
  stroke: var(--d-offen);
  stroke-width: var(--desk-linie-strich, 3px);
}
.mn-ziellinie line:first-child { stroke-dasharray: var(--space-1, 4px) var(--space-1, 4px); }
.mn-ziellinie line + line { stroke: var(--d-fertig); }
.mn-ziellinie circle { r: calc(var(--desk-linie-marke-klein, 0.75rem) / 2); fill: var(--d-grund); }
.mn-ziellinie .mn-ziellinie__heute {
  r: calc(var(--desk-linie-marke, 1.1875rem) / 2);
  fill: var(--d-jetzt);
  stroke: var(--d-grund);
}
.mn-ziellinie > div {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  gap: var(--space-2, 8px);
  color: var(--d-meta);
}
.mn-ziellinie b { color: var(--d-text); }
.mn-ziellinie span { display: flex; align-items: center; gap: var(--space-1, 4px); }
.mn-ziellinie span::before {
  content: "";
  flex: none;
  width: var(--space-2, 8px);
  height: var(--space-2, 8px);
  border: var(--web-stroke-line-strong, 2px) solid var(--d-offen);
  border-radius: 50%;
}
.mn-ziellinie .mn-ziellinie__stand::before { background: currentColor; border-color: currentColor; }
.mn-ziellinie__stand, .mn-ziellinie__stand b { color: var(--d-jetzt); }
.mn-etappenlinie, .mn-wochen, .mn-liste {
  padding: 0;
  margin: 0;
  list-style: none;
}
.mn-etappenlinie {
  --marke: var(--desk-linie-marke, 1.1875rem);
  display: flex;
}
.mn-etappenlinie--klein { --marke: var(--desk-linie-marke-klein, 0.75rem); font-size: var(--web-text-caption, 12px); }
.mn-etappenlinie > li {
  position: relative;
  min-width: 0;
  flex: 1;
  padding-top: calc(var(--marke) + var(--space-2, 8px));
  text-align: center;
}
.mn-etappenlinie > li::before, .mn-etappenlinie > li::after {
  content: "";
  position: absolute;
  left: 50%;
  top: calc(var(--marke) / 2);
  box-sizing: border-box;
  background: var(--d-offen);
}
.mn-etappenlinie > li:not(:last-child)::before {
  width: 100%;
  height: var(--desk-linie-strich, 3px);
  transform: translateY(-50%);
}
.mn-etappenlinie > li:last-child::before { content: none; }
.mn-etappenlinie > li::after {
  transform: translate(-50%, -50%);
  height: var(--marke);
  width: var(--marke);
  background: var(--d-grund);
  border: var(--desk-linie-strich, 3px) solid var(--d-offen);
  border-radius: 50%;
}
.mn-etappenlinie .mn-etappenlinie__fertig::before, .mn-etappenlinie .mn-etappenlinie__fertig::after {
  background: var(--d-fertig);
  border-color: var(--d-fertig);
}
.mn-etappenlinie .mn-etappenlinie__jetzt::after {
  background: var(--d-jetzt);
  border-color: var(--d-jetzt);
  box-shadow: 0 0 0 var(--space-1, 4px) color-mix(in srgb, var(--d-jetzt) 18%, transparent);
}
.mn-etappenlinie b { display: block; font-weight: 500; padding-inline: var(--space-1, 4px); }
.mn-etappenlinie [aria-current] b { color: var(--d-jetzt); font-weight: 700; }
.mn-wochen { display: flex; flex-wrap: wrap; gap: var(--desk-woche-abstand, 0.375rem); }
.mn-woche {
  box-sizing: border-box;
  width: var(--desk-woche-kante, 1rem);
  height: var(--desk-woche-kante, 1rem);
  border-radius: var(--radius-subtle, 2px);
  border: var(--web-stroke-line, 1px) solid var(--d-offen);
}
.mn-woche--an { background: var(--d-fertig); border-color: var(--d-fertig); }
""".strip()

_KARTEN = """
.mn-ohne-versalien :is(.mn-kachel__kicker, .mn-datei-zeile__kennung, .mn-datei-zeile__etikett,
    .mn-datei-zeile__neu, .mn-kpi-card__label, .mn-masthead__edition, .mn-profilmenue__titel) {
  text-transform: none;
  letter-spacing: normal;
}
.mn-kartenraster, .mn-anzeigen {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, var(--desk-raster-min, 19rem)), 1fr));
  gap: var(--space-4, 16px);
}
.mn-anzeigen { grid-template-columns: repeat(4, minmax(0, 1fr)); }
.mn-anzeigen:where(:has(> :last-child:nth-child(3))) { grid-template-columns: repeat(3, minmax(0, 1fr)); }
.mn-anzeigen:where(:has(> :last-child:nth-child(2))) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
.mn-anzeigen:has(> :only-child) { grid-template-columns: minmax(0, 1fr); }
.mn-karte, .mn-buehne, .mn-anzeige {
  display: grid;
  align-content: start;
  gap: var(--space-4, 16px);
  padding: var(--space-5, 20px);
  background: var(--d-grund);
  border: var(--web-stroke-line, 1px) solid var(--d-rand);
  border-radius: var(--mn-r-flaeche, var(--radius-card, 4px));
}
.mn-karte:has(> .mn-kreis:nth-child(2):last-child) {
  grid-template-columns: auto minmax(0, 1fr);
  align-items: center;
}
.mn-karte > .mn-kreis:nth-child(2):last-child { grid-area: 1 / 1; }
.mn-karte:has(> .mn-kreis:nth-child(2):last-child) .mn-desk-kopf { flex-wrap: wrap; }
.mn-karte > *, .mn-buehne__inhalt > * { min-width: 0; }
.mn-desk :is(h2,h3,p) { margin: 0; color: inherit; }
.mn-karte h2, .mn-schritt--klein h3 {
  font-size: var(--web-text-body, 17px);
  line-height: var(--web-leading-ui, 1.35);
}
.mn-buehne { grid-template-columns: minmax(0, var(--desk-buehne-spalte, 22rem)) minmax(0, 1fr); padding: 0; gap: 0; }
.mn-buehne__bild { position: relative; }
.mn-buehne__bild img {
  position: absolute;
  width: 100%;
  height: 100%;
  object-fit: cover;
  border-radius: var(--radius-card, 4px) 0 0 var(--radius-card, 4px);
}
.mn-buehne__inhalt {
  display: grid;
  align-content: center;
  gap: var(--space-4, 16px);
  padding: var(--space-6, 24px);
  min-width: 0;
}
.mn-buehne__inhalt > .mn-desk-kopf { gap: var(--space-4, 16px); justify-content: start; }
.mn-buehne__inhalt > .mn-desk-kopf > .mn-ki { margin-inline-start: auto; }
.mn-buehne h2 { font-size: var(--web-text-h2, 28px); line-height: var(--web-leading-h2, 1.22); }
.mn-buehne .mn-desk-meta { margin-top: var(--space-2, 8px); }
.mn-schritt {
  display: grid;
  gap: var(--space-2, 8px);
  background: var(--d-ton);
  padding: var(--space-4, 16px);
  border-radius: var(--mn-r-flaeche, var(--radius-card, 4px));
}
.mn-schritt:not(.mn-schritt--klein) h3 { font-size: var(--web-text-h3, 23px); line-height: var(--web-leading-h3, 1.3); }
.mn-schritt p b { color: var(--d-jetzt); font-weight: 500; }
.mn-schritt--klein { background: transparent; padding-block: 0; }
.mn-schritt .mn-desk-aktionen { margin-top: var(--space-1, 4px); }
.mn-anzeige { gap: var(--space-1, 4px); padding-block: var(--space-4, 16px); }
.mn-anzeige .mn-desk-kopf:empty { display: none; }
.mn-liste li {
  display: flex;
  align-items: center;
  gap: var(--space-3, 12px);
  padding-block: var(--space-2, 8px);
  min-height: var(--bedien-hoehe, 1.75rem);
}
.mn-liste li + li { border-top: var(--web-stroke-line, 1px) solid var(--d-rand); }
.mn-liste li > div:first-child { flex: 1; min-width: 0; }
.mn-liste li > :is(.mn-desk-meta, .mn-knopf) { max-width: 40%; }
.mn-liste b { font-weight: 500; }
.mn-liste-rest[open] > summary span:first-child, .mn-liste-rest:not([open]) > summary span:last-child { display: none; }
.mn-karte > .mn-liste + .mn-liste-rest { margin-top: calc(-1 * var(--space-3, 12px)); }
@media (max-width: BP_BUEHNE) {
  .mn-buehne { grid-template-columns: minmax(0, 1fr); }
  .mn-buehne__bild { height: var(--desk-buehne-bild-mobil, 9.5rem); }
  .mn-buehne__bild img { object-position: 50% 38%; border-radius: var(--radius-card, 4px) var(--radius-card, 4px) 0 0; }
  .mn-buehne__inhalt, .mn-karte { padding: var(--space-4, 16px); }
  .mn-buehne h2 { font-size: var(--web-text-h3, 23px); }
  .mn-buehne .mn-kreis { width: var(--desk-kreis-klein, 6rem); }
  .mn-buehne .mn-kreis strong { font-size: var(--web-text-h3, 23px); }
  .mn-buehne__inhalt > .mn-desk-kopf { flex-wrap: wrap; gap: var(--space-2, 8px); }
  .mn-buehne__inhalt > .mn-desk-kopf > div:not(.mn-kreis, .mn-ki) { flex: 1 1 45%; }
  .mn-anzeigen:not(:has(> :only-child)) { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .mn-anzeigen, .mn-kartenraster { gap: var(--space-3, 12px); }

  .mn-ziellinie span { flex-direction: column; align-items: start; gap: 0; }
  .mn-ziellinie span::before { display: none; }
  .mn-anzeige { padding: var(--space-3, 12px); }
  .mn-anzeige .mn-desk-kopf { gap: var(--space-1, 4px); }
  .mn-anzeige strong { font-size: var(--web-text-h2, 28px); }
}
""".strip()
