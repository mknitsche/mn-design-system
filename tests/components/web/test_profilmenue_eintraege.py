"""Profil-Menue mit eigenen Eintraegen und oeffentlicher Profil-Knopf (0.36.0).

Schutzgut: falsche Information und Daten nach aussen. Seiten ausser mkn-desk.com (Potentialentfaltung) tragen
denselben Knopf und dasselbe Menue, brauchen aber statt „Profil ansehen“ eigene Eintraege („Profil“, „Passwort
ändern“ und „Abmelden“ als POST-Formular — ein GET-Link wuerde das Abmelden einem Vorlader oder Fremdlink
ueberlassen). Alle bisherigen Aufrufe bleiben byte-gleich (Golden-Dateien 0.23/0.30/0.31); die Eintraege stehen
untereinander in der Link-Gestaltung des Menues, der Abmelde-Knopf sieht aus wie ein Link.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from mn_design_system.components._patterns.contracts import (
    MastheadEmblem,
    MastheadInput,
    MastheadTierItem,
    ProfilMenueEintrag,
    ProfilMenueInput,
    WebTier,
)
from mn_design_system.components.web import (
    render_foundation_css,
    render_masthead_css,
    render_masthead_html,
    render_profil_knopf_html,
    render_profilmenue_css,
    render_profilmenue_html,
)

_EINTRAEGE = (
    ProfilMenueEintrag(label="Profil", href="/reflexion/profil"),
    ProfilMenueEintrag(label="Passwort ändern", href="/passwort"),
    ProfilMenueEintrag(label="Abmelden", href="/abmelden", methode="post"),
)


def _menue(**kw) -> str:
    return render_profilmenue_html(ProfilMenueInput(**kw), breite=True)


def test_eintraege_statt_profil_ansehen():
    """Ohne `profil_href` entfaellt „Profil ansehen“; die Eintraege stehen in einer Gruppe am Ende, ein Eintrag mit
    `methode="post"` ist ein Formular mit Absende-Knopf in der Link-Klasse."""
    menue = _menue(eintraege=_EINTRAEGE)
    assert "Profil ansehen" not in menue
    assert menue.endswith(
        '<div class="mn-profilmenue__eintraege">'
        '<a class="mn-profilmenue__link" href="/reflexion/profil">Profil</a>'
        '<a class="mn-profilmenue__link" href="/passwort">Passwort ändern</a>'
        '<form class="mn-profilmenue__formular" method="post" action="/abmelden">'
        '<button type="submit" class="mn-profilmenue__link">Abmelden</button></form>'
        "</div></div>"
    )
    # Darstellung, Schriftgroesse, Zeilenbreite unveraendert davor
    ohne = _menue(profil_href="/start/profil/")
    kopf = ohne.split('<a class="mn-profilmenue__link"')[0]
    assert menue.startswith(kopf)


def test_profil_ansehen_und_eintraege_zusammen():
    menue = _menue(profil_href="/start/profil/", eintraege=_EINTRAEGE[1:2])
    assert menue.endswith(
        '<div class="mn-profilmenue__eintraege">'
        '<a class="mn-profilmenue__link" href="/start/profil/">Profil ansehen</a>'
        '<a class="mn-profilmenue__link" href="/passwort">Passwort ändern</a>'
        "</div></div>"
    )


def test_ohne_eintraege_byte_gleich_wie_bisher():
    """Ohne Eintraege keine Gruppe: genau die Ausgabe von 0.35.1 (der Golden-Test haelt sie zusaetzlich fest)."""
    menue = _menue(profil_href="/start/profil/")
    assert "mn-profilmenue__eintraege" not in menue
    assert menue.endswith(
        '<a class="mn-profilmenue__link" href="/start/profil/">Profil ansehen</a></div>'
    )


def test_beschriftung_wird_maskiert():
    menue = _menue(eintraege=(ProfilMenueEintrag(label="A <b> & C", href="/a"),))
    assert ">A &lt;b&gt; &amp; C</a>" in menue


@pytest.mark.parametrize(
    "kw",
    [
        {},  # ein Menue ohne jeden Ausgang
        {"eintraege": ()},
        {"eintraege": ({"label": "X", "href": "https://fremd.example/"},)},
        {"eintraege": ({"label": "X", "href": "//fremd.example/"},)},
        {"eintraege": ({"label": "", "href": "/a"},)},
        {"eintraege": ({"label": "X", "href": "/a", "methode": "delete"},)},
    ],
)
def test_vertrag_weist_ungueltiges_ab(kw):
    with pytest.raises(ValidationError):
        ProfilMenueInput(**kw)


def test_profil_knopf_oeffentlich_und_gleich_dem_kopf():
    """Seiten mit eigenem Kopf setzen denselben Knopf wie der Masthead (Knopf und Rueckfall-Link)."""
    knopf = render_profil_knopf_html()
    assert knopf.startswith('<button class="mn-masthead__profil" type="button"')
    assert '<a class="mn-masthead__profil-link" href="#profilmenue"' in knopf
    kopf = render_masthead_html(
        MastheadInput(
            emblem=MastheadEmblem(src="/l.svg", alt="L", href="/"),
            wordmark="W",
            tier_items=[MastheadTierItem(label="S", href="/", tier=WebTier.START)],
            profil=ProfilMenueInput(profil_href="/p/"),
        )
    )
    assert knopf in kopf


def test_css_der_eintraege_nur_auf_wunsch():
    basis = render_profilmenue_css()
    mit = render_profilmenue_css(eintraege=True)
    assert mit.startswith(basis)
    zusatz = mit[len(basis) :]
    for klasse in (".mn-profilmenue__eintraege", ".mn-profilmenue__formular"):
        assert klasse in zusatz
    assert "mn-profilmenue__eintraege" not in basis


def test_eintraege_untereinander_und_abmelden_wie_ein_link(seite_laden):
    """Wirkung im Browser: die Eintraege stehen untereinander, linksbuendig, je 44 px hoch und ohne Luecke (eine Liste
    von Tippflaechen); der erste steht so weit unter den Wahlen wie „Profil ansehen“ allein. Der Abmelde-Knopf hat
    Schrift, Farbe und Hoehe der Links, keinen Rahmen und keine Flaeche."""
    css = (
        render_foundation_css()
        + render_masthead_css(kompakt=True)
        + render_profilmenue_css(eintraege=True)
    )
    koerper = render_profil_knopf_html() + _menue(eintraege=_EINTRAEGE)
    ctx, page = seite_laden(koerper, css, breite=1180, hoehe=820)
    try:
        page.click(".mn-masthead__profil")
        m = page.evaluate(
            """() => [...document.querySelectorAll('.mn-profilmenue__eintraege .mn-profilmenue__link')].map(e => {
              const b = e.getBoundingClientRect(), c = getComputedStyle(e);
              return {l: Math.round(b.left), t: Math.round(b.top), u: Math.round(b.bottom), h: Math.round(b.height),
                      farbe: c.color,
                      fs: c.fontSize, ff: c.fontFamily, rand: c.borderTopWidth, flaeche: c.backgroundColor,
                      deko: c.textDecorationLine}; })"""
        )
        wahlen_unten = page.evaluate(
            "() => [...document.querySelectorAll('.mn-profilmenue__wahlen')].at(-1).getBoundingClientRect().bottom"
        )
    finally:
        ctx.close()
    ctx, page = seite_laden(
        render_profil_knopf_html() + _menue(profil_href="/p/"),
        css,
        breite=1180,
        hoehe=820,
    )
    try:
        page.click(".mn-masthead__profil")
        allein = page.evaluate(
            """() => document.querySelector('.mn-profilmenue__link').getBoundingClientRect().top
              - [...document.querySelectorAll('.mn-profilmenue__wahlen')].at(-1).getBoundingClientRect().bottom"""
        )
    finally:
        ctx.close()
    assert len(m) == 3
    assert m[1]["t"] == m[0]["u"], m  # ohne Luecke
    assert m[2]["t"] == m[1]["u"], m
    assert round(m[0]["t"] - wahlen_unten) == round(allein), (m, wahlen_unten, allein)
    assert len({e["l"] for e in m}) == 1, m  # eine linke Kante
    assert m[0]["t"] < m[1]["t"] < m[2]["t"], m  # untereinander
    assert all(e["h"] >= 44 for e in m), m
    link, knopf = m[0], m[2]
    for k in ("farbe", "fs", "ff", "deko"):
        assert knopf[k] == link[k], (k, link, knopf)
    assert knopf["rand"] == "0px"
    assert knopf["flaeche"] == "rgba(0, 0, 0, 0)"
