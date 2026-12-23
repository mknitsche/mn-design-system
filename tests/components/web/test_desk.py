"""Verträge und Verhalten der Desk-Bausteine."""

import pytest
from pydantic import ValidationError

from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c


def test_kreis_teilfolge_und_stand():
    teile = ("fertig", "dran", "offen", "offen")
    html = w.render_kreis_html(c.KreisInput(n=1, m=4, teile=teile))
    assert html.count("<circle ") == 4 and "1 von 4" in html
    assert "fertig, dran, offen, offen" in html
    with pytest.raises(ValidationError):
        c.KreisInput(n=2, m=4, teile=teile)
    assert 'stroke-dasharray="25 100"' in w.render_kreis_html(c.KreisInput(n=1, m=4))


@pytest.mark.parametrize("start,heute,ziel", [(0, 2, 8), (8, 6, 0)])
def test_ziellinie_in_beiden_richtungen(start, heute, ziel):
    html = w.render_ziellinie_html(
        c.ZiellinieInput(start=start, heute=heute, ziel=ziel, etappen=(4,))
    )
    assert 'x2="25%"' in html and 'cx="50%"' in html
    assert f"Heute <b>{heute}</b>" in html
    with pytest.raises(ValidationError):
        c.ZiellinieInput(start=start, heute=heute, ziel=start)


@pytest.mark.parametrize("klein", [True, False])
def test_etappenlinie_beschriftet(klein):
    html = w.render_etappenlinie_html(
        c.EtappenlinieInput(
            klein=klein,
            etappen=(
                c.Etappe(titel="Idee", stand="fertig"),
                c.Etappe(titel="Form", stand="jetzt", nebenzeile="Heute"),
                c.Etappe(titel="Druck", stand="offen"),
            ),
        )
    )
    assert ("mn-etappenlinie--klein" in html) == klein
    assert 'aria-current="step"' in html and all(
        wort in html for wort in ("Idee", "Form", "Heute", "Druck")
    )


def test_wochen_sind_einzeln_lesbar():
    html = w.render_wochenkaestchen_html(
        c.WochenkaestchenInput(label="Übung", wochen=(False, True))
    )
    assert "Woche 1 ohne Eintrag" in html and "Woche 2 mit Eintrag" in html


def test_buehne_maskiert_und_verwirft_fremde_ziele():
    with pytest.raises(ValidationError):
        c.BuehneInput(bild="//extern", titel="Titel")
    html = w.render_buehne_html(
        c.BuehneInput(
            titel="<Titel>",
            bild="bild?a=1&b=2",
            alt='"Bild"',
            kreis=c.KreisInput(n=0, m=1),
        )
    )
    assert (
        "&lt;Titel&gt;" in html and "&quot;Bild&quot;" in html and "a=1&amp;b=2" in html
    )
    assert "0 von 1" in html


def test_karte_mit_liste_und_bezug():
    zeile = c.Listenzeile(titel="Satz", nebenzeile="Entwurf", datum="Heute", bezug="z")
    liste = c.ListeInput(zeilen=(zeile,) * 7)
    html = w.render_karte_html(c.KarteInput(titel="Texte", bezug="k", inhalt=(liste,)))
    assert 'data-bezug="k"' in html and html.count('data-bezug="z"') == 7
    assert "Alle zeigen" not in html and "Heute" in html and "Entwurf" in html
    with pytest.raises(ValidationError):
        c.Listenzeile(
            titel="A", datum="B", knopf=c.DeskKnopf(label="Öffnen", aktion="auf")
        )


def test_anzeige_braucht_aussage():
    with pytest.raises(ValidationError):
        c.AnzeigeInput(zahl="12", satz=" ")
    html = w.render_anzeige_html(c.AnzeigeInput(zahl="<12", satz="Blätter fehlen."))
    assert "&lt;12" in html and "Blätter fehlen." in html


def test_schritt_erklaert_aktion():
    html = w.render_schritt_html(
        c.SchrittInput(
            titel="Prüfen",
            warum="Vor dem Druck.",
            klein=True,
            knoepfe=(c.DeskKnopf(label="Öffnen", aktion='a"b'),),
        )
    )
    assert 'data-aktion="a&quot;b"' in html and "Warum jetzt?" in html
    assert "mn-schritt--klein" in html and 'type="button"' in html


def test_desk_tokens():
    from mn_design_system.tokens import TOKENS

    assert {k: v for k, v in TOKENS.items() if k.startswith("desk.")} == {
        "desk.kreis.gross": "9rem",
        "desk.kreis.mittel": "7.5rem",
        "desk.kreis.klein": "6rem",
        "desk.kreis.strich": 9,
        "desk.linie.strich": "3px",
        "desk.linie.marke": "1.1875rem",
        "desk.linie.marke-klein": "0.75rem",
        "desk.woche.kante": "1rem",
        "desk.woche.abstand": "0.375rem",
        "desk.buehne.spalte": "22rem",
        "desk.buehne.bild-mobil": "9.5rem",
        "desk.raster-min": "19rem",
    }


def test_ziellinie_bei_gleichstand_und_ungeraden_werten():
    html = w.render_ziellinie_html(
        c.ZiellinieInput(start=0, heute=1.5, ziel=7, etappen=(1.5, 2.5), einheit="x&y")
    )
    assert "Heute <b>1,5 x&amp;y</b>" in html
    assert "Etappe <b>1,5 x&amp;y</b>" in html
    for etappen in [(5, 4), (1, 8), (2, 2), (float("nan"),)]:
        with pytest.raises(ValidationError):
            c.ZiellinieInput(start=0, heute=1, ziel=7, etappen=etappen)


def test_schritt_knoepfe_oben():
    html = w.render_schritt_html(
        c.SchrittInput(
            titel="Probe",
            warum="Bald geht es los.",
            knoepfe_oben=True,
            knoepfe=(c.DeskKnopf(label="Öffnen", aktion="auf"),),
        )
    )
    assert html.index("Probe") < html.index("Öffnen") < html.index("Warum jetzt?")
