"""Schema-Skript (Hell / Dunkel / Automatisch) — JS, 0.24.0 (Welle 1, Plan T24).

`render_schema_js()` ist parameterlos und liefert EINE externe Skriptdatei (CSP `script-src 'self'`,
nie Inline). Sie steht synchron im `<head>`, VOR dem Stylesheet und dem Diagramm-Loader, damit beim
ersten Zeichnen nichts aufblitzt. Sie loest `mn-schema.js` der Connector-Seiten ab.

Die Wahl liegt nur im Browser (`localStorage`, Schluessel `mn-schema`: `auto`, `hell` oder
`dunkel`; ohne oder mit ungueltigem Wert gilt `auto`). Das Skript setzt `data-schema` auf `<html>`:
`dunkel`, wenn die Seite dunkel ist (Wahl dunkel, oder Wahl auto bei dunkler Systemeinstellung —
so liest es der Diagramm-Loader), `hell` bei ausdruecklicher Wahl hell, sonst entfaellt das
Attribut. Es bedient die Knoepfe `[data-schema-wahl]` des Profil-Menues (`aria-pressed`). Eine
Aenderung der Darstellung laedt die Seite neu, wenn Diagramme auf ihr stehen (sie zeichnen ihre
Farben einmal beim Laden); sonst nicht.

Seit 0.30.0 setzt es ebenso `data-schrift` auf `<html>` (Schluessel `schrift`: `normal`, `gross` oder
`sehr-gross`; bei `normal` entfaellt das Attribut) und bedient die Knoepfe `[data-schrift-wahl]`. Die Werte je
Stufe liefert `render_schrift_css()`.

Seit 0.31.1 liefert `render_schema_ansicht_js()` dasselbe Skript samt Regler Zeilenbreite (`data-breite`, Schluessel `breite`,
Knoepfe `[data-breite-wahl]`, Teil `breite.BREITE_JS`). Beide Erzeuger sind parameterlos (Vertrag der
Konsumenten: ein Skript unter `/assets/` haengt nie an Daten); `render_schema_js()` ist byte-gleich zu 0.30.0.
Seiten ohne Hell/Dunkel nehmen `ansicht.render_ansicht_js()` (Schrift und Zeilenbreite).
"""

from __future__ import annotations

from mn_design_system.components.web.breite import BREITE_JS

_KOPF = """
(function () {
  var KEY = "mn-schema";
  var root = document.documentElement;
  var mq = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)") : null;
  function wahl() {
    var w = "auto";
    try { w = window.localStorage.getItem(KEY) || "auto"; } catch (e) {}
    return w === "hell" || w === "dunkel" ? w : "auto";
  }
  function wirkung(w) {
    if (w === "dunkel") return "dunkel";
    if (w === "hell") return "hell";
    return mq && mq.matches ? "dunkel" : "";
  }
  function anwenden() {
    var w = wahl();
    var s = wirkung(w);
    if (s) root.setAttribute("data-schema", s);
    else root.removeAttribute("data-schema");
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-schema-wahl]"),
      function (knopf) {
        knopf.setAttribute(
          "aria-pressed",
          String(knopf.getAttribute("data-schema-wahl") === w)
        );
      }
    );
  }
  function hatDiagramme() {
    return !!document.querySelector("[data-verlauf-chart]");
  }
  anwenden();
  if (mq && mq.addEventListener) {
    mq.addEventListener("change", function () {
      if (wahl() !== "auto") return;
      anwenden();
      if (hatDiagramme()) window.location.reload();
    });
  }
"""

#: Schriftregler (0.30.0): `data-schrift` aus `localStorage` (Schluessel `schrift`), Knoepfe `[data-schrift-wahl]`.
#: Auch Teil des Ansicht-Skripts (`ansicht.render_ansicht_js`). Erwartet `root` aus dem umgebenden Skript.
SCHRIFT_JS = """  var SCHRIFT = "schrift";
  function schrift() {
    var s = "normal";
    try { s = window.localStorage.getItem(SCHRIFT) || "normal"; } catch (e) {}
    return s === "gross" || s === "sehr-gross" ? s : "normal";
  }
  function schriftAnwenden() {
    var s = schrift();
    if (s === "normal") root.removeAttribute("data-schrift");
    else root.setAttribute("data-schrift", s);
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-schrift-wahl]"),
      function (knopf) {
        knopf.setAttribute(
          "aria-pressed",
          String(knopf.getAttribute("data-schrift-wahl") === s)
        );
      }
    );
  }
  schriftAnwenden();
  document.addEventListener("click", function (ereignis) {
    var ziel = ereignis.target;
    var knopf = ziel && ziel.closest ? ziel.closest("[data-schrift-wahl]") : null;
    if (!knopf) return;
    var neu = knopf.getAttribute("data-schrift-wahl");
    if (neu !== "normal" && neu !== "gross" && neu !== "sehr-gross") return;
    try { window.localStorage.setItem(SCHRIFT, neu); } catch (e) {}
    schriftAnwenden();
  });
  window.addEventListener("storage", function (ereignis) {
    if (ereignis.key === SCHRIFT) schriftAnwenden();
  });
  document.addEventListener("DOMContentLoaded", schriftAnwenden);
"""

_SCHEMA_FUSS = """  document.addEventListener("click", function (ereignis) {
    var ziel = ereignis.target;
    var knopf = ziel && ziel.closest ? ziel.closest("[data-schema-wahl]") : null;
    if (!knopf) return;
    var neu = knopf.getAttribute("data-schema-wahl");
    if (neu !== "auto" && neu !== "hell" && neu !== "dunkel") return;
    var vorher = wirkung(wahl());
    try { window.localStorage.setItem(KEY, neu); } catch (e) {}
    anwenden();
    if (wirkung(neu) !== vorher && hatDiagramme()) window.location.reload();
  });
  document.addEventListener("DOMContentLoaded", anwenden);
})();
"""


def render_schema_js() -> str:
    """Skript, das `data-schema` vor dem ersten Zeichnen setzt und die drei Knoepfe bedient.

    Einbindung wie `render_sub_nav_js()`: als eigene Datei ablegen und synchron im `<head>` per
    `<script src="…"></script>` einbinden (ohne `defer`, damit es vor dem ersten Zeichnen laeuft).
    """
    return (_KOPF + SCHRIFT_JS + _SCHEMA_FUSS).strip() + "\n"


def render_schema_ansicht_js() -> str:
    """Wie `render_schema_js()`, dazu der Regler Zeilenbreite (0.31.1): `data-breite` aus `localStorage`
    (Schluessel `breite`), Knoepfe `[data-breite-wahl]` (siehe `render_breite_css`). Einbindung gleich."""
    return (_KOPF + SCHRIFT_JS + BREITE_JS + _SCHEMA_FUSS).strip() + "\n"
