"""unterseite.* und web.stroke.status-edge-dark (0.29.0).

claudeAI erzeugt aus der Gruppe den :root-Block der tokens.css, die Lernseite, Reflexion und
Tuer zuerst laden. Ein Wert, der kein gueltiger CSS-Wert ist, kaeme ungeprueft auf drei Seiten.
"""

import re

from mn_design_system.tokens import TOKENS

_LAENGE = re.compile(r"^\d+(?:\.\d+)?(?:px|rem)$")
_EM = re.compile(r"^\d+(?:\.\d+)?em$")
_ZAHL = re.compile(r"^\d+(?:\.\d+)?$")
_RGBA = re.compile(r"^rgba\(\d{1,3}, \d{1,3}, \d{1,3}, (?:0|1|0?\.\d+)\)$")


def _gruppe() -> dict:
    praefix = "unterseite."
    return {k[len(praefix) :]: v for k, v in TOKENS.items() if k.startswith(praefix)}


def test_gruppe_vorhanden():
    assert len(_gruppe()) >= 40


def test_jeder_wert_ist_laenge_zahl_oder_farbe():
    for name, wert in _gruppe().items():
        if name.startswith("zeile-") and name != "zeile-hoehe":
            assert _ZAHL.match(wert), (name, wert)
        elif name == "marker-gelb":
            assert _RGBA.match(wert), (name, wert)
        elif name == "breite-text":
            assert _EM.match(wert), (
                name,
                wert,
            )  # Lesebreite waechst mit der Schrift (0.30.0)
        else:
            assert _LAENGE.match(wert), (name, wert)


def test_rand_links_folgt_dem_rand_der_statusflaeche():
    assert _gruppe()["rand-links"] == TOKENS["web.stroke.status-edge"]


def test_dunkler_rand_der_statusflaeche_ist_schmaler_als_der_helle():
    hell = float(TOKENS["web.stroke.status-edge"].removesuffix("px"))
    dunkel = float(TOKENS["web.stroke.status-edge-dark"].removesuffix("px"))
    assert 0 < dunkel < hell
