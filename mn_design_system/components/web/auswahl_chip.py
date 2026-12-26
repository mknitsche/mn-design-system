"""Web-Renderer Auswahl-Chip — HTML, CSS und Skript, 0.44.0.

Konsumiert AuswahlChipInput aus `_patterns.contracts`. Ein kleiner Filterschalter, an oder aus: der
Filterchip `mn-chip` aus `render_bedien_css()`, dazu Vertrag, Dunkelmodus und Umschalten. Der Zustand steht
allein in `aria-pressed`, eine Wahrheit fuer Auge und Vorlesehilfe.
"""

from __future__ import annotations

from html import escape

from mn_design_system.components._patterns.contracts import AuswahlChipInput


def render_auswahl_chip_html(input: AuswahlChipInput) -> str:
    """Der Schalter als `<button>`; mehrere stehen in einem Rahmen mit `role="group"`."""
    return (
        '<button type="button" class="mn-chip mn-auswahl" '
        f'data-wert="{escape(input.wert, quote=True)}" '
        f'aria-pressed="{"true" if input.an else "false"}">'
        f'<span class="mn-auswahl__wort">{escape(input.label)}</span></button>'
    )


def render_auswahl_chip_css() -> str:
    """Regeln ueber dem Filterchip; `render_bedien_css()` muss davor stehen."""
    return """
.mn-auswahl {
  max-width: 100%;
}
.mn-auswahl__wort {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.mn-auswahl[aria-pressed="false"] {
  color: light-dark(var(--color-light-text-muted, #6b7280), color-mix(in srgb, var(--color-dark-text-muted, #888894) 82%, var(--color-dark-text, #f5f5f7)));
  border-color: light-dark(var(--web-color-separator, #b4bcc8), var(--color-dark-text-subtle, #555560));
}
.mn-auswahl[aria-pressed="false"]:hover {
  color: light-dark(var(--color-light-text, #1e1b4b), var(--color-dark-text, #f5f5f7));
}
.mn-auswahl[aria-pressed="true"] {
  color: light-dark(var(--color-light-accent, #4F46E5), var(--color-dark-accent, #818cf8));
  background: color-mix(in srgb, currentColor 12%, transparent);
}
@media (forced-colors: active) {
  .mn-auswahl[aria-pressed="true"] {
    forced-color-adjust: none;
    color: HighlightText;
    background: Highlight;
  }
}
""".strip()


_JS = """
(function () {
  "use strict";
  if (window.mnAuswahl) return;
  window.mnAuswahl = true;
  document.addEventListener("click", function (e) {
    var chip = e.target.closest ? e.target.closest("button.mn-auswahl") : null;
    if (!chip) return;
    var an = chip.getAttribute("aria-pressed") !== "true";
    chip.setAttribute("aria-pressed", String(an));
    chip.dispatchEvent(new CustomEvent("mn-auswahl", {
      bubbles: true, detail: { wert: chip.dataset.wert, an: an }
    }));
  });
})();
"""


def render_auswahl_chip_js() -> str:
    """Skript als eigene Datei (`<script src="…" defer>`), nie als Inline-Skript.

    Ein Klick schaltet um und meldet am Schalter das Ereignis `mn-auswahl` mit
    `detail = {wert, an}`; was daraus folgt, entscheidet die Anwendung.
    """
    return _JS.strip() + "\n"
