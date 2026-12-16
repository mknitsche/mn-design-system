"""Lesebreite und Schriftstufen (0.30.0, KT-1 2026-12-16).

Schutzgut: falsche Information auf drei Seiten. Die Zeilenlaenge des Fliesstexts steht in em, damit sie mit
dem Schriftregler mitwaechst; die Unterseiten, die Fotoseite und die Alben folgen den Web-Werten, statt eigene
zu tragen. Bricht eine dieser Kopplungen, laufen die Seiten still auseinander.
"""

from mn_design_system.tokens import TOKENS


def _rem(wert: str) -> float:
    assert wert.endswith("rem"), wert
    return float(wert.removesuffix("rem"))


def test_lesebreite_in_em():
    assert TOKENS["web.layout.measure"].endswith("em")
    assert not TOKENS["web.layout.measure"].endswith("rem")


def test_unterseiten_text_folgt_der_lesebreite():
    assert TOKENS["unterseite.breite-text"] == TOKENS["web.layout.measure"]


def test_satz_ist_seite_ohne_innenrand():
    assert (
        _rem(TOKENS["unterseite.breite-seite"]) - _rem(TOKENS["unterseite.breite-satz"])
        == 2
    )


def test_fotoseite_liest_fliesstext_aus_web():
    assert TOKENS["foto.seite.t-text"] == TOKENS["web.text.body"]
    assert TOKENS["foto.alben.t-text"] == TOKENS["web.text.body"]


def test_schriftstufen():
    stufen = {
        k.removeprefix("web.schrift."): v
        for k, v in TOKENS.items()
        if k.startswith("web.schrift.")
    }
    assert list(stufen) == ["normal", "gross", "sehr-gross"]
    assert stufen["normal"] == 1
    assert 1 < stufen["gross"] < stufen["sehr-gross"]
