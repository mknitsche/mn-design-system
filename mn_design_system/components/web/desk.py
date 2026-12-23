"""Desk-Bausteine. Gemeinsames CSS einmal je Seite oder für einzelne Beispiele inline."""

from __future__ import annotations

from html import escape

from mn_design_system.components._patterns.contracts import (
    AnzeigeInput,
    BuehneInput,
    DeskKnopf,
    EtappenlinieInput,
    KarteInput,
    KiKnopfInput,
    KreisInput,
    ListeInput,
    Listenzeile,
    SchrittInput,
    WochenkaestchenInput,
    ZiellinieInput,
)
from mn_design_system.components.web.desk_css import render_desk_css
from mn_design_system.components.web.ki_knopf import render_ki_knopf_html


def _ausgabe(html: str, inline_css: bool) -> str:
    return f"<style>{render_desk_css()}</style>{html}" if inline_css else html


def _ki(bezug: str | None, art: str, titel: str, klein: bool = False) -> str:
    if not bezug:
        return ""
    return render_ki_knopf_html(
        KiKnopfInput(bezug=bezug, art=art, kontext=titel, klein=klein)
    )


def _knopf(k: DeskKnopf) -> str:
    variante = "" if k.form == "normal" else f" mn-knopf--{k.form}"
    return (
        f'<button type="button" class="mn-knopf{variante}" '
        f'data-aktion="{escape(k.aktion)}">{escape(k.label)}</button>'
    )


def _nebenzeile(text: str | None) -> str:
    return f'<span class="mn-desk-meta">{escape(text)}</span>' if text else ""


def render_kreis_html(input: KreisInput, *, inline_css: bool = False) -> str:
    """Anteile als Kreisbögen auf einer auf 100 normierten Kreislinie."""
    stand = f"{input.n} von {input.m}"
    label = f"{escape(input.label)}: {stand}"
    kreis = '<circle cx="60" cy="60" r="54" pathLength="100"'
    if input.teile:
        label += " · " + ", ".join(input.teile)
        bogen = 100 / input.m
        luft = min(2, bogen / 6) if input.m > 1 else 0
        ring = "".join(
            f'{kreis} class="mn-kreis__{teil}" stroke-dasharray="{bogen - luft:g} 100" '
            f'stroke-dashoffset="{-i * bogen - luft / 2:g}"/>'
            for i, teil in enumerate(input.teile)
        )
    else:
        ring = (
            f'{kreis} class="mn-kreis__offen"/>'
            f'{kreis} class="mn-kreis__fertig" stroke-dasharray="{100 * input.n / input.m:g} 100"/>'
        )
    return _ausgabe(
        f'<div class="mn-desk mn-kreis mn-kreis--{input.groesse}" role="img" aria-label="{label}">'
        f'<svg viewBox="0 0 120 120" aria-hidden="true">{ring}</svg>'
        f"<div><strong>{input.n}</strong><span>von {input.m}</span></div></div>",
        inline_css,
    )


def render_ziellinie_html(input: ZiellinieInput, *, inline_css: bool = False) -> str:
    """Positionen entlang einer numerischen Achse, auch für absteigende Ziele."""

    def position(wert: float) -> str:
        return f"{(wert - input.start) / (input.ziel - input.start) * 100:.8g}%"

    def beschriftung(rolle: str, wert: float) -> str:
        zahl = str(wert).removesuffix(".0").replace(".", ",")
        einheit = " " + escape(input.einheit) if input.einheit else ""
        klasse = ' class="mn-ziellinie__stand"' if rolle == "Heute" else ""
        return f"<span{klasse}>{rolle} <b>{zahl}{einheit}</b></span>"

    heute = position(input.heute)
    marken = "".join(
        f'<circle cx="{position(wert)}" cy="50%"/>' for wert in input.etappen
    )
    punkte = [(wert, "Etappe") for wert in input.etappen] + [(input.heute, "Heute")]
    punkte.sort(key=lambda punkt: abs(punkt[0] - input.start))
    etiketten = "".join(beschriftung(rolle, wert) for wert, rolle in punkte)
    return _ausgabe(
        '<div class="mn-desk mn-ziellinie">'
        '<svg width="100%" aria-hidden="true">'
        f'<line x1="{heute}" x2="100%" y1="50%" y2="50%"/>'
        f'<line x1="0" x2="{heute}" y1="50%" y2="50%"/>'
        f'<circle cx="0" cy="50%"/>{marken}<circle cx="100%" cy="50%"/>'
        f'<circle class="mn-ziellinie__heute" cx="{heute}" cy="50%"/></svg>'
        f"<div>{beschriftung('Start', input.start)}{etiketten}"
        f"{beschriftung('Ziel', input.ziel)}</div></div>",
        inline_css,
    )


def render_etappenlinie_html(
    input: EtappenlinieInput, *, inline_css: bool = False
) -> str:
    """Schritte als beschriftete, geordnete Liste."""
    form = " mn-etappenlinie--klein" if input.klein else ""
    teile = []
    for e in input.etappen:
        aktuell = ' aria-current="step"' if e.stand == "jetzt" else ""
        teile.append(
            f'<li class="mn-etappenlinie__{e.stand}"{aktuell}>'
            f'<span class="mn-desk-vorlesen">{e.stand} · </span>'
            f"<b>{escape(e.titel)}</b>{_nebenzeile(e.nebenzeile)}</li>"
        )
    return _ausgabe(
        f'<ol class="mn-desk mn-etappenlinie{form}">{"".join(teile)}</ol>', inline_css
    )


def render_wochenkaestchen_html(
    input: WochenkaestchenInput, *, inline_css: bool = False
) -> str:
    """Eine Woche je Kästchen, auch ohne Farbe lesbar."""
    wochen = "".join(
        f'<li class="mn-woche{" mn-woche--an" if an else ""}">'
        f'<span class="mn-desk-vorlesen">Woche {i} {"mit" if an else "ohne"} Eintrag</span></li>'
        for i, an in enumerate(input.wochen, 1)
    )
    return _ausgabe(
        f'<ol class="mn-desk mn-wochen" aria-label="{escape(input.label)}">{wochen}</ol>',
        inline_css,
    )


def render_schritt_html(input: SchrittInput, *, inline_css: bool = False) -> str:
    """Nächster Schritt mit Begründung und frei belegbaren Aktionen."""
    form = " mn-schritt--klein" if input.klein else ""
    aktionen = "".join(_knopf(k) for k in input.knoepfe)
    if aktionen:
        aktionen = f'<div class="mn-desk-aktionen">{aktionen}</div>'
    grund = f"<p><b>Warum jetzt?</b> {escape(input.warum)}</p>"
    inhalt = aktionen + grund if input.knoepfe_oben else grund + aktionen
    return _ausgabe(
        f'<article class="mn-desk mn-schritt{form}">'
        f'<div class="mn-desk-kopf"><h3>{escape(input.titel)}</h3>'
        f"{_ki(input.bezug, 'schritt', input.titel, True)}</div>"
        f"{inhalt}</article>",
        inline_css,
    )


def render_buehne_html(input: BuehneInput, *, inline_css: bool = False) -> str:
    """Bild und Tagesstand, darunter die zugehörigen Schritte."""
    kreis = render_kreis_html(input.kreis) if input.kreis else ""
    schritte = "".join(render_schritt_html(s) for s in input.schritte)
    return _ausgabe(
        '<section class="mn-desk mn-buehne">'
        f'<div class="mn-buehne__bild"><img src="{escape(input.bild)}" alt="{escape(input.alt)}"></div>'
        f'<div class="mn-buehne__inhalt"><div class="mn-desk-kopf">{kreis}'
        f"<div><h2>{escape(input.titel)}</h2>{_nebenzeile(input.text)}</div>"
        f"{_ki(input.bezug, 'buehne', input.titel, True)}</div>{schritte}</div></section>",
        inline_css,
    )


def _zeile(z: Listenzeile) -> str:
    rechts = _knopf(z.knopf) if z.knopf else _nebenzeile(z.datum)
    return (
        f"<li><div><b>{escape(z.titel)}</b>{_nebenzeile(z.nebenzeile)}</div>"
        f"{rechts}{_ki(z.bezug, 'zeile', z.titel, True)}</li>"
    )


def render_liste_html(input: ListeInput, *, inline_css: bool = False) -> str:
    """Ab Zeile acht klappt ein natives details den Rest auf."""

    def liste(zeilen: tuple[Listenzeile, ...]) -> str:
        return '<ul class="mn-desk mn-liste">' + "".join(map(_zeile, zeilen)) + "</ul>"

    html = liste(input.zeilen[:7])
    if len(input.zeilen) > 7:
        html += (
            '<details class="mn-desk mn-aufklapper mn-liste-rest">'
            "<summary><span>Alle zeigen</span><span>Weniger zeigen</span></summary>"
            f"{liste(input.zeilen[7:])}</details>"
        )
    return _ausgabe(html, inline_css)


def render_karte_html(input: KarteInput, *, inline_css: bool = False) -> str:
    """Karte aus typisierten Bausteinen, ohne freie HTML-Fragmente."""
    renderer = {
        KreisInput: render_kreis_html,
        ZiellinieInput: render_ziellinie_html,
        EtappenlinieInput: render_etappenlinie_html,
        WochenkaestchenInput: render_wochenkaestchen_html,
        ListeInput: render_liste_html,
        SchrittInput: render_schritt_html,
    }
    inhalt = "".join(renderer[type(teil)](teil) for teil in input.inhalt)
    return _ausgabe(
        '<section class="mn-desk mn-karte"><div class="mn-desk-kopf">'
        f"<div><h2>{escape(input.titel)}</h2>{_nebenzeile(input.nebenzeile)}</div>"
        f"{_ki(input.bezug, 'karte', input.titel)}</div>{inhalt}</section>",
        inline_css,
    )


def render_anzeige_html(input: AnzeigeInput, *, inline_css: bool = False) -> str:
    """Zahl mit Aussage. Geschwister in .mn-anzeigen bilden eine Reihe."""
    titel = f"<b>{escape(input.titel)}</b>" if input.titel else ""
    return _ausgabe(
        f'<div class="mn-desk mn-anzeige"><div class="mn-desk-kopf">{titel}'
        f"{_ki(input.bezug, 'anzeige', input.titel or input.satz, True)}</div>"
        f"<strong>{escape(input.zahl)}</strong>{_nebenzeile(input.satz)}</div>",
        inline_css,
    )
