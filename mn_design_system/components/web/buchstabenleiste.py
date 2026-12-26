"""Web-Renderer Buchstabenleiste — HTML, CSS und Skript, 0.44.0.

Konsumiert BuchstabenleisteInput aus `_patterns.contracts`. Eine schmale Spalte rechts neben einer
langen Liste: ein Zeichen je vorhandenem Abschnitt, sie bleibt beim Rollen stehen.

Ohne Skript sind es Links auf die Abschnitte. `render_buchstabenleiste_js()` (eigene Datei, CSP
`script-src 'self'`) laesst den Finger darueber ziehen, setzt den Tastaturfokus an den Abschnitt und
haelt den Verlauf des Browsers frei von Spruengen. Es bewegt die Seite ohne Animation.
"""

from __future__ import annotations

from html import escape

from mn_design_system.components._patterns.contracts import BuchstabenleisteInput


def render_buchstabenleiste_html(input: BuchstabenleisteInput) -> str:
    """Die Leiste als `<nav>` mit einem Link je Abschnitt; ohne Eintraege ist sie verborgen."""
    zeichen = "".join(
        f'<a class="mn-buchstaben__zeichen" href="#{escape(e.ziel, quote=True)}">'
        f"{escape(e.zeichen)}</a>"
        for e in input.eintraege
    )
    return (
        f'<nav class="mn-buchstaben" aria-label="{escape(input.aria_label, quote=True)}"'
        f"{'' if input.eintraege else ' hidden'}>{zeichen}</nav>"
    )


def render_buchstabenleiste_css() -> str:
    """CSS der Leiste und ihres Rahmens `mn-mit-buchstaben` (Liste links, Leiste rechts)."""
    return """
.mn-mit-buchstaben {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
}
.mn-mit-buchstaben > * {
  grid-column: 1;
  min-width: 0;
}
.mn-mit-buchstaben > .mn-buchstaben {
  grid-column: 2;
  grid-row: 1;
}
.mn-buchstaben {
  --buchstabe: var(--bedien-buchstabe-hoehe, 1.125rem);
  position: sticky;
  top: max(var(--space-2, 8px), (100dvh - 26 * var(--buchstabe)) / 2);
  align-self: start;
  display: flex;
  flex-direction: column;
  max-height: calc(100dvh - 2 * var(--space-2, 8px));
  margin-inline-start: var(--space-1, 4px);
  touch-action: none;
  -webkit-user-select: none;
  user-select: none;
  -webkit-touch-callout: none;
}
.mn-buchstaben[hidden] {
  display: none;
}
.mn-buchstaben__zeichen {
  flex: 0 1 var(--buchstabe);
  display: grid;
  place-items: center;
  min-height: 0;
  width: var(--bedien-hoehe, 1.75rem);
  border-radius: var(--mn-r-bedien, 9999px);
  font-family: var(--web-font-sans, "Geist"), system-ui, sans-serif;
  font-size: var(--web-text-caption, 12px);
  font-weight: 500;
  line-height: 1;
  text-decoration: none;
  color: light-dark(var(--color-light-accent, #4F46E5), var(--color-dark-accent, #818cf8));
}
.mn-buchstaben__zeichen:hover {
  text-decoration: none;
  background: color-mix(in srgb, currentColor 12%, transparent);
}
.mn-buchstaben__zeichen[aria-current="true"] {
  color: light-dark(var(--color-light-surface, #ffffff), var(--color-dark-surface, #14141a));
  background: light-dark(var(--color-light-accent, #4F46E5), var(--color-dark-accent, #818cf8));
}
.mn-buchstaben__zeichen:focus-visible {
  outline: var(--web-stroke-focus, 2px) solid var(--web-color-focus-ring, #4F46E5);
  outline-offset: 0;
}
@media (pointer: coarse) {
  .mn-buchstaben {
    --buchstabe: var(--bedien-buchstabe-hoehe-touch, 1.5rem);
  }
}
@media print {
  .mn-buchstaben {
    display: none;
  }
}
""".strip()


_JS = """
(function () {
  "use strict";
  if (window.mnBuchstaben) return;
  var zug = null, geendet = -Infinity;

  function leisteVon(e) {
    return e.target.closest ? e.target.closest(".mn-buchstaben") : null;
  }
  function ort(zeichen) {
    return document.getElementById(zeichen.getAttribute("href").slice(1));
  }
  function springe(zeichen) {
    var ziel = ort(zeichen);
    if (ziel) ziel.scrollIntoView({ block: "start", behavior: "instant" });
  }
  // Tastatur und Vorlesehilfe machen am Abschnitt weiter, nicht in der Leiste.
  function weiterAb(zeichen) {
    var ziel = ort(zeichen);
    if (!ziel) return;
    if (ziel.tabIndex < 0) ziel.setAttribute("tabindex", "-1");
    ziel.focus({ preventScroll: true });
  }

  // Gemessen am Aufsetzen: rollt die Seite unter dem Daumen, wandert die Leiste, sein Weg nicht.
  function ziehen(y) {
    var n = zug.zeichen.length;
    var i = Math.floor(((y - zug.rahmen.top) / zug.rahmen.height) * n);
    var da = zug.zeichen[Math.min(n - 1, Math.max(0, i))];
    if (da === zug.bei) return;
    if (zug.bei) zug.bei.removeAttribute("aria-current");
    zug.bei = da;
    da.setAttribute("aria-current", "true");
    springe(da);
  }

  document.addEventListener("pointerdown", function (e) {
    var leiste = leisteVon(e);
    if (!leiste || zug || !e.isPrimary || e.button || e.ctrlKey || e.metaKey || e.shiftKey) return;
    var zeichen = Array.from(leiste.querySelectorAll(".mn-buchstaben__zeichen"));
    if (!zeichen.length) return;
    leiste.setPointerCapture(e.pointerId);
    zug = { zeiger: e.pointerId, zeichen: zeichen, rahmen: leiste.getBoundingClientRect(), bei: null };
    ziehen(e.clientY);
  });
  document.addEventListener("pointermove", function (e) {
    if (zug && e.pointerId === zug.zeiger) ziehen(e.clientY);
  });
  ["pointerup", "pointercancel"].forEach(function (art) {
    document.addEventListener(art, function (e) {
      if (!zug || e.pointerId !== zug.zeiger) return;
      var bei = zug.bei;
      zug = null;
      geendet = e.timeStamp;
      bei.removeAttribute("aria-current");
      if (art === "pointerup") weiterAb(bei);
    });
  });
  // Sonst zoege die Maus den Link statt des Zeigers und naehme den Fokus zurueck.
  document.addEventListener("mousedown", function (e) {
    if (leisteVon(e)) e.preventDefault();
  });
  // Langes Halten oeffnete sonst das Menue des Links.
  document.addEventListener("contextmenu", function (e) {
    if (zug && leisteVon(e)) e.preventDefault();
  });
  document.addEventListener("click", function (e) {
    var leiste = leisteVon(e);
    if (!leiste || e.ctrlKey || e.metaKey || e.shiftKey) return;
    // Mit dem Zeiger ist der Sprung schon getan.
    if (e.detail && e.timeStamp - geendet < 500) return e.preventDefault();
    var zeichen = e.target.closest(".mn-buchstaben__zeichen");
    if (!zeichen || !ort(zeichen)) return;
    e.preventDefault();
    springe(zeichen);
    weiterAb(zeichen);
  });

  window.mnBuchstaben = {
    setze: function (leiste, eintraege) {
      leiste.replaceChildren.apply(leiste, eintraege.map(function (e) {
        var a = document.createElement("a");
        a.className = "mn-buchstaben__zeichen";
        a.setAttribute("href", "#" + e.ziel);
        a.textContent = e.zeichen;
        return a;
      }));
      leiste.hidden = !eintraege.length;
    }
  };
})();
"""


def render_buchstabenleiste_js() -> str:
    """Skript der Leiste als eigene Datei (`<script src="…" defer>`), nie als Inline-Skript.

    Es hoert am Dokument, gilt also auch fuer Leisten, die spaeter dazukommen.
    `window.mnBuchstaben.setze(leiste, [{zeichen, ziel}, …])` tauscht die Zeichen, etwa nach einem
    Filter; eine leere Liste verbirgt die Leiste.
    """
    return _JS.strip() + "\n"
