"""Regler Zeilenbreite — Stufen und CSS, 0.31.0 (Spec Satzspiegel § 4, KT-1 2026-12-18).

Drei Stufen (`web.satz.text-stufen.*`: Schmal 32em, Normal 36em, Breit 40em; ab Fensterbreite `web.satz.wachsen-ab`
= 1366 px wachsend bis 40/46/54em, 0.35.0) setzen die Breite der Lesespalte
`--web-satz-text`, die der Satzspiegel (`render_satzspiegel_css`) liest. `render_breite_css()` setzt sie unter
`:root[data-breite="<stufe>"]`; die Stufe mit dem Wert von `web.satz.text` braucht keinen Block (ohne Attribut
gilt der Standard). Das Attribut setzt das Ansicht-Skript (`render_ansicht_js`, oder `render_schema_ansicht_js`)
aus der Wahl im Profilmenue (`localStorage`, Schluessel `breite`). Die Werte bleiben in `em`: groessere Schrift
macht die Lesespalte in Pixeln breiter, die Zeichen je Zeile bleiben gleich.
"""

from __future__ import annotations

from mn_design_system.tokens import get

#: (Wert, Beschriftung, Breite) je Stufe, in der Reihenfolge des Profilmenues.
BREITE_STUFEN: tuple[tuple[str, str, str], ...] = tuple(
    (wert, name, str(get(f"web.satz.text-stufen.{wert}")))
    for wert, name in (
        ("schmal", "Schmal"),
        ("normal", "Normal"),
        ("breit", "Breit"),
    )
)

#: Die Stufe ohne Attribut (ihr Wert ist `web.satz.text`).
BREITE_STANDARD = "normal"

#: Skriptteil des Reglers: setzt `data-breite` aus `localStorage` (Schluessel `breite`; bei „normal“ oder
#: ungueltigem Wert entfaellt das Attribut) vor dem ersten Zeichnen und bedient die Knoepfe `[data-breite-wahl]`.
#: Teil von `render_ansicht_js()` und `render_schema_ansicht_js()`; erwartet `root` aus dem umgebenden Skript.
BREITE_JS = """  var BREITE = "breite";
  var BREITEN = @@STUFEN@@;
  function breite() {
    var b = "@@STANDARD@@";
    try { b = window.localStorage.getItem(BREITE) || b; } catch (e) {}
    return BREITEN.indexOf(b) >= 0 ? b : "@@STANDARD@@";
  }
  function breiteAnwenden() {
    var b = breite();
    if (b === "@@STANDARD@@") root.removeAttribute("data-breite");
    else root.setAttribute("data-breite", b);
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-breite-wahl]"),
      function (knopf) {
        knopf.setAttribute(
          "aria-pressed",
          String(knopf.getAttribute("data-breite-wahl") === b)
        );
      }
    );
  }
  breiteAnwenden();
  document.addEventListener("click", function (ereignis) {
    var ziel = ereignis.target;
    var knopf = ziel && ziel.closest ? ziel.closest("[data-breite-wahl]") : null;
    if (!knopf) return;
    var neu = knopf.getAttribute("data-breite-wahl");
    if (BREITEN.indexOf(neu) < 0) return;
    try { window.localStorage.setItem(BREITE, neu); } catch (e) {}
    breiteAnwenden();
  });
  window.addEventListener("storage", function (ereignis) {
    if (ereignis.key === BREITE) breiteAnwenden();
  });
  document.addEventListener("DOMContentLoaded", breiteAnwenden);
""".replace(
    "@@STUFEN@@", "[" + ", ".join(f'"{w}"' for w, _, _ in BREITE_STUFEN) + "]"
).replace("@@STANDARD@@", BREITE_STANDARD)


def render_breite_css() -> str:
    """Je Stufe ausser „normal“ `--web-satz-text` unter `:root[data-breite]`."""
    standard = str(get("web.satz.text"))
    stufen = {w: b for w, _, b in BREITE_STUFEN}
    if stufen[BREITE_STANDARD] != standard:
        raise ValueError(
            f"web.satz.text-stufen.{BREITE_STANDARD} ({stufen[BREITE_STANDARD]}) "
            f"ist nicht web.satz.text ({standard})"
        )
    return "".join(
        f':root[data-breite="{wert}"] {{\n  --web-satz-text: {breite};\n}}\n'
        for wert, breite in stufen.items()
        if wert != BREITE_STANDARD
    )
