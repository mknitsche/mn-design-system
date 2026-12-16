"""Schriftregler — Stufen und CSS, 0.30.0 (KT-1 2026-12-16).

Drei Stufen (`web.schrift.*`: Normal, Groß, Sehr groß) vergroessern alle Schriftstufen `web.text.*` um ihren
Faktor. `render_schrift_css()` setzt sie unter `:root[data-schrift="<stufe>"]`, am Telefon (<= bp-mobile) aus
den kleineren Mobilwerten (`foundation.mobil_text()`), damit dort nicht die Ueberschriften des Rechners
vergroessert werden. Das Attribut setzt das Schema-Skript (`render_schema_js`) aus der Wahl im Profilmenue
(`localStorage`, Schluessel `schrift`). Auf ganze Pixel gerundet, halbe aufwaerts.
"""

from __future__ import annotations

from mn_design_system.components.web.foundation import mobil_text
from mn_design_system.tokens import get

#: (Wert, Beschriftung, Faktor) je Stufe, in der Reihenfolge des Profilmenues.
SCHRIFT_STUFEN: tuple[tuple[str, str, float], ...] = tuple(
    (wert, name, float(get(f"web.schrift.{wert}")))
    for wert, name in (
        ("normal", "Normal"),
        ("gross", "Groß"),
        ("sehr-gross", "Sehr groß"),
    )
)

#: Die Schriftstufen, die der Regler mitnimmt (alle `--web-text-*`).
SCHRIFT_TOKENS = ("caption", "ui", "body", "lead", "h3", "h2", "h1", "display")


def _px(wert: str) -> float:
    if not wert.endswith("px"):
        raise ValueError(f"Schriftstufe ohne px: {wert}")
    return float(wert.removesuffix("px"))


def _block(
    selektor: str, werte: dict[str, float], faktor: float, einzug: str = ""
) -> str:
    zeilen = "".join(
        f"{einzug}  --web-text-{k}: {int(v * faktor + 0.5)}px;\n"
        for k, v in werte.items()
    )
    return f"{einzug}{selektor} {{\n{zeilen}{einzug}}}\n"


def render_schrift_css() -> str:
    """Je Stufe ausser „normal“ alle `--web-text-*` mal Faktor, auf dem Rechner und am Telefon."""
    rechner = {k: _px(get(f"web.text.{k}")) for k in SCHRIFT_TOKENS}
    telefon = {**rechner, **{k: _px(v) for k, v in mobil_text().items()}}
    bp = get("web.layout.bp-mobile")
    teile = []
    for wert, _, faktor in SCHRIFT_STUFEN:
        if faktor == 1.0:
            continue
        sel = f':root[data-schrift="{wert}"]'
        teile.append(_block(sel, rechner, faktor))
        teile.append(
            f"@media (max-width: {bp}) {{\n"
            + _block(sel, telefon, faktor, "  ")
            + "}\n"
        )
    return "".join(teile)
