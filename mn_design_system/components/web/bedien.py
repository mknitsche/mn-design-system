"""Bedien-Bausteine — CSS, 0.38.0 (KT-1 2026-12-23: ein Satz Knoepfe und Groessen fuer alle Seiten).

`render_bedien_css()` ist der gemeinsame Kern aller Webseiten fuer das, was man anklickt:

- **Knopf** `mn-knopf`: 28 px hoch, runde Ecke, feiner Rand. `mn-knopf--haupt` ist gefuellt (hoechstens
  einer je Seite), `mn-knopf--still` steht als ruhiges Wort daneben (Abbrechen, Nebenwege in einer Reihe).
- **Textweg** `mn-weg`: ein Verweis ohne Rahmen, so hoch wie seine Zeile.
- **Aufklapper** `mn-aufklapper` auf `<details>`: eine Titelzeile, ein Winkel, ueberall gleich.
- **Meta-Zeile** `mn-meta`: grau, direkt unter dem Titel.
- **Filterchip** `mn-chip`: waehlbar, gewaehlt getoent (`aria-pressed="true"` oder `aria-current`).
- **Etikett** `mn-etikett`: Angabe ohne Klick, Flaeche ohne Rahmen, damit es nicht wie ein Knopf aussieht.
- **Feld** `mn-feld`: Texteingabe und Auswahl; am Finger 16 px Schrift, sonst zoomt das iPhone beim Antippen.
  Seit 0.43.0: Rand und Platzhalter sind auch im Dunkeln zu erkennen, eine Zeile Text steht im `<textarea>` in der
  Mitte, und `<select>` zeichnet Flaeche und Pfeil selbst (Safari malt es sonst grau).

Gezeichnete Groesse und Trefferflaeche sind zweierlei: am Finger (`pointer: coarse`) liegt ueber Knopf und
Textweg eine unsichtbare Flaeche von `web.touch-target`; gezeichnet bleibt klein.

Die Masse sind Tokens der Gruppe `bedien`. Eine Webseite weicht ab, indem sie die CSS-Variable neu setzt
(`--bedien-hoehe`), nie mit eigenem Knopf-CSS. Additiv: ohne diesen Aufruf aendert sich kein CSS.
"""

from __future__ import annotations


def render_bedien_css() -> str:
    """CSS fuer Knopf, Textweg, Aufklapper, Meta-Zeile, Filterchip, Etikett und Feld."""
    return """
.mn-knopf {
  position: relative;
  box-sizing: border-box;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--space-1, 4px);
  max-width: 100%;
  min-height: var(--bedien-hoehe, 1.75rem);
  padding: 0 var(--bedien-innen, 0.625rem);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  font-weight: 500;
  text-decoration: none;
  color: var(--color-light-accent, #4F46E5);
  background: transparent;
  border: var(--web-stroke-line, 1px) solid color-mix(in srgb, currentColor var(--bedien-rand, 45%), transparent);
  border-radius: var(--mn-r-bedien, 9999px);
  cursor: pointer;
}
.mn-knopf:hover:not(:disabled) {
  border-color: currentColor;
  text-decoration: none;
}
.mn-knopf--haupt {
  color: var(--color-light-surface, #ffffff);
  background: var(--color-light-accent, #4F46E5);
  border-color: var(--color-light-accent, #4F46E5);
}
.mn-knopf--haupt:hover:not(:disabled) {
  border-color: var(--color-light-accent, #4F46E5);
  filter: brightness(1.08);
}
.mn-knopf--still,
.mn-knopf--still:hover:not(:disabled) {
  padding-inline: 0;
  color: var(--color-light-text-muted, #6b7280);
  border-color: transparent;
}
.mn-knopf--still:hover:not(:disabled) {
  text-decoration: underline;
}
.mn-knopf:disabled {
  color: var(--color-light-text-muted, #6b7280);
  background: transparent;
  border-color: color-mix(in srgb, currentColor var(--bedien-rand, 45%), transparent);
  cursor: default;
}
.mn-knopf--still:disabled {
  border-color: transparent;
}
.mn-weg {
  position: relative;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  color: var(--color-light-accent, #4F46E5);
  text-decoration: none;
}
.mn-weg:hover {
  text-decoration: underline;
}
.mn-aufklapper > summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--space-2, 8px);
  min-height: var(--bedien-aufklapper-hoehe, 2rem);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  font-weight: 600;
  color: var(--color-light-h2, #4338ca);
  list-style: none;
  cursor: pointer;
}
.mn-aufklapper > summary::-webkit-details-marker {
  display: none;
}
.mn-aufklapper > summary::after {
  content: "";
  flex: none;
  box-sizing: border-box;
  width: var(--bedien-winkel, 0.5rem);
  height: var(--bedien-winkel, 0.5rem);
  margin-inline: var(--space-1, 4px);
  border: solid currentColor;
  border-width: 0 var(--web-stroke-line-strong, 2px) var(--web-stroke-line-strong, 2px) 0;
  transform: translateY(-25%) rotate(45deg);
}
.mn-aufklapper[open] > summary::after {
  transform: translateY(25%) rotate(225deg);
}
.mn-meta {
  margin: var(--bedien-meta-luft, 2px) 0 0;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  font-weight: 400;
  color: var(--color-light-text-muted, #6b7280);
}
.mn-meta a {
  color: inherit;
}
.mn-chip {
  position: relative;
  box-sizing: border-box;
  display: inline-flex;
  align-items: center;
  gap: var(--space-1, 4px);
  min-height: var(--bedien-hoehe, 1.75rem);
  padding: 0 var(--bedien-innen, 0.625rem);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  text-decoration: none;
  color: var(--color-light-text-muted, #6b7280);
  background: transparent;
  border: var(--web-stroke-line, 1px) solid var(--web-color-separator, #b4bcc8);
  border-radius: var(--mn-r-bedien, 9999px);
  cursor: pointer;
}
.mn-chip:hover {
  color: var(--color-light-text, #1e1b4b);
  text-decoration: none;
}
.mn-chip[aria-pressed="true"],
.mn-chip[aria-current]:not([aria-current="false"]) {
  color: var(--color-light-accent, #4F46E5);
  background: color-mix(in srgb, var(--color-light-accent, #4F46E5) 12%, transparent);
  border-color: transparent;
}
.mn-etikett {
  display: inline-flex;
  align-items: center;
  min-height: var(--bedien-etikett-hoehe, 1.25rem);
  padding: 0 var(--space-2, 8px);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-label, 12px);
  line-height: var(--web-leading-ui, 1.35);
  font-weight: 500;
  color: var(--color-light-text-muted, #6b7280);
  background: color-mix(in srgb, currentColor 12%, transparent);
  border-radius: var(--mn-r-bedien, 9999px);
}
.mn-feld {
  box-sizing: border-box;
  max-width: 100%;
  min-height: var(--bedien-feld-hoehe, 2.25rem);
  padding: 0 var(--bedien-innen, 0.625rem);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-ui, 14px);
  line-height: var(--web-leading-ui, 1.35);
  color: var(--color-light-text, #1e1b4b);
  background: var(--color-light-surface, #ffffff);
  border: var(--web-stroke-line, 1px) solid light-dark(var(--web-color-separator, #b4bcc8), var(--color-dark-text-subtle, #555560));
  border-radius: var(--mn-r-flaeche, 4px);
}
.mn-feld::placeholder {
  color: light-dark(var(--color-status-text-muted-on-surface, #5b6372), var(--color-light-text-muted, #6b7280));
  opacity: 1;
}
/* Eine Zeile Text steht in der Mitte eines Felds, das so hoch ist wie die einzeiligen. */
textarea.mn-feld {
  --feld-hoehe: var(--bedien-feld-hoehe, 2.25rem);
  --feld-luft: max(var(--space-2, 8px) - var(--web-stroke-line, 1px), (var(--feld-hoehe) - 1lh) / 2 - var(--web-stroke-line, 1px));
  padding-block: var(--feld-luft);
}
/* Safari zeichnet Auswahlfelder sonst selbst: graue Flaeche, eigener Pfeil. */
select.mn-feld:not([multiple], [size]) {
  --feld-pfeil: calc(var(--bedien-winkel, 0.5rem) * 0.75);
  --feld-strich: calc(var(--web-stroke-line-strong, 2px) / 2);
  -webkit-appearance: none;
  appearance: none;
  padding-inline-end: calc(var(--bedien-innen, 0.625rem) + 2 * var(--feld-pfeil) + var(--space-2, 8px));
  text-overflow: ellipsis;
  background-image:
    linear-gradient(45deg, transparent calc(50% - var(--feld-strich)), currentColor calc(50% - var(--feld-strich)) calc(50% + var(--feld-strich)), transparent calc(50% + var(--feld-strich))),
    linear-gradient(-45deg, transparent calc(50% - var(--feld-strich)), currentColor calc(50% - var(--feld-strich)) calc(50% + var(--feld-strich)), transparent calc(50% + var(--feld-strich)));
  background-size: var(--feld-pfeil) var(--feld-pfeil);
  background-position:
    right calc(var(--bedien-innen, 0.625rem) + var(--feld-pfeil) - var(--feld-strich)) center,
    right var(--bedien-innen, 0.625rem) center;
  background-repeat: no-repeat;
}
.mn-knopf:focus-visible,
.mn-chip:focus-visible,
.mn-feld:focus-visible,
.mn-weg:focus-visible,
.mn-aufklapper > summary:focus-visible {
  outline: var(--web-stroke-focus, 2px) solid var(--web-color-focus-ring, #4F46E5);
  outline-offset: 2px;
}
/* Safari legt den Fokus in Datum und Uhrzeit auf ein Teilfeld und meldet am Feld kein :focus-visible. */
input.mn-feld:is([type="date"], [type="time"]):focus-within {
  outline: var(--web-stroke-focus, 2px) solid var(--web-color-focus-ring, #4F46E5);
  outline-offset: 2px;
}
@media (pointer: coarse) {
  .mn-knopf,
  .mn-chip {
    min-height: max(var(--bedien-hoehe, 1.75rem), var(--bedien-hoehe-touch, 2rem));
  }
  .mn-knopf::after,
  .mn-chip::after,
  .mn-weg::after {
    content: "";
    position: absolute;
    inset-inline: calc(var(--space-1, 4px) * -1);
    top: 50%;
    height: max(100%, var(--web-touch-target, 44px));
    transform: translateY(-50%);
  }
  .mn-aufklapper > summary {
    min-height: var(--web-touch-target, 44px);
  }
  .mn-feld {
    min-height: var(--web-touch-target, 44px);
    font-size: max(16px, var(--web-text-ui, 14px));
  }
  textarea.mn-feld {
    --feld-hoehe: var(--web-touch-target, 44px);
  }
}
""".strip()
