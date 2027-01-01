"""foto.* (0.28.0): Werte der Fotoseite und der Alben.

claudeAI erzeugt daraus den :root-Block von seite.css und user.css. Ein Wert, der
kein gueltiger CSS-Wert ist, kaeme ungeprueft auf eine oeffentliche Seite.
"""

import re

from mn_design_system.tokens import TOKENS

_HEX = re.compile(r"^#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
_GROESSE = re.compile(r"^(?:\d+(?:\.\d+)?px|clamp\(.+\)|max\(.+\))$")


def _gruppe(name: str) -> dict:
    praefix = f"foto.{name}."
    return {k[len(praefix) :]: v for k, v in TOKENS.items() if k.startswith(praefix)}


def test_beide_gruppen_vorhanden():
    assert len(_gruppe("seite")) >= 40
    assert len(_gruppe("alben")) >= 25


def test_jeder_wert_ist_farbe_groesse_oder_schriftfolge():
    for gruppe in ("seite", "alben"):
        for name, wert in _gruppe(gruppe).items():
            if name in ("sans", "serif", "betont-schrift"):
                assert wert.endswith(("sans-serif", "serif")), (gruppe, name, wert)
            elif name.startswith("t-") or name in (
                "w",
                "pad",
                "pad-tablet",
                "pad-mobil",
                "kopf",
                "kopf-mobil",
                "rand",
            ):
                assert _GROESSE.match(wert), (gruppe, name, wert)
            elif name.startswith("betont-"):
                assert wert == "italic" or re.fullmatch(r"\d(?:\.\d+)?em", wert), (
                    gruppe,
                    name,
                    wert,
                )
            else:
                assert _HEX.match(wert), (gruppe, name, wert)


def test_alben_folgen_der_seite_bis_auf_die_eigenen_werte():
    seite, alben = _gruppe("seite"), _gruppe("alben")
    eigene = {"leiste", "hell-leise", "rand"}
    for name, wert in alben.items():
        if name not in eigene:
            assert wert == seite[name], name


def test_seitenrand_folgt_dem_seiten_einzug_von_mkn_desk():
    """0.33.0 (KT-1 2026-12-19): die Fotoseite und die Alben bekommen denselben wachsenden
    Seitenrand wie mkn-desk.com — iPad quer 78 px statt 32 px, Tablet 32 px, Mobil 16 px."""
    seite = _gruppe("seite")
    assert seite["pad"] == TOKENS["web.layout.page-inset"]
    assert seite["pad-tablet"] == "32px"
    assert seite["pad-mobil"] == "16px"


def _kopf_bei(pad: float) -> float:
    """foto.seite.kopf ausgerechnet fuer einen Seitenrand ``pad`` in px."""
    m = re.fullmatch(
        r"clamp\((\d+)px, var\(--pad\) \* 2 / 3 \+ (\d+)px, (\d+)px\)",
        _gruppe("seite")["kopf"],
    )
    assert m, _gruppe("seite")["kopf"]
    unten, plus, oben = (float(x) for x in m.groups())
    return min(max(unten, pad * 2 / 3 + plus), oben)


def test_kopfleiste_waechst_mit_dem_seitenrand():
    """0.34.0 (KT-1 2026-12-19): der obere Rand war neben dem gewachsenen Seitenrand zu schmal
    (Logo 16 px unter der Oberkante bei 96 px Rand). Ueber und unter dem Logo steht je ein Drittel
    des Seitenrands: MacBook 104 px, iPad quer 92 px, Tablet 80 px, Telefon 72 px."""
    assert _kopf_bei(96) == 104  # MacBook, Rand am Anschlag
    assert _kopf_bei(78) == 96  # iPad quer: Logo 28px unter der Oberkante (KT-1 19.12.)
    assert _kopf_bei(32) == 80  # pad-tablet: die Untergrenze greift
    assert _kopf_bei(10.24 * 10 - 40) >= 80  # am Tablet-Umbruch kein Sprung nach unten
    assert _gruppe("seite")["kopf-mobil"] == "72px"
