"""Blatt (0.45.0): eine kurze Eingabe am Knopf. Skript extern einbinden, Regeln in `render_blatt_css()`.

Der Kern des Skripts (`window.mnBlatt.binden`) öffnet, platziert und schließt; „Sag’s Claude“ benutzt ihn mit.
"""

from html import escape

from mn_design_system.components._patterns.contracts import BlattInput, BlattWahlInput
from mn_design_system.components.web.auswahl_chip import (
    render_auswahl_chip_html,
    render_auswahl_chip_js,
)


def render_blatt_html(input: BlattInput, inhalt: str) -> str:
    """Kopf (Titel, „Schließen“), Inhalt, Fuß (Status, Hauptknopf) als `<dialog>` mit Formular.

    `inhalt` ist fertiges HTML der Anwendung (Felder `mn-feld`, `render_blatt_wahl_html()`), Werte darin sind schon
    maskiert. Das Blatt steht nicht in einem anderen Formular. Jeder `<button type="button" data-blatt-auf="<kennung>"
    aria-haspopup="dialog">` öffnet es, auch mehrere.
    """
    breit = " mn-blatt--breit" if input.breit else ""
    titel = escape(input.titel)
    return (
        f'<dialog class="mn-desk mn-blatt{breit}" id="{input.kennung}" tabindex="-1" '
        f'aria-labelledby="{input.kennung}-titel"><form class="mn-blatt__form" method="dialog">'
        f'<div class="mn-desk-kopf"><b id="{input.kennung}-titel" data-titel>{titel}</b>'
        '<button type="button" class="mn-knopf mn-knopf--still" data-zu>Schließen</button></div>'
        f'<div class="mn-blatt__inhalt">{inhalt}</div>'
        '<div class="mn-desk-kopf mn-blatt__fuss"><span role="status"></span>'
        f'<button type="submit" class="mn-knopf mn-knopf--haupt">{escape(input.fest)}</button>'
        "</div></form></dialog>"
    )


def render_blatt_wahl_html(input: BlattWahlInput) -> str:
    """Auswahl-Chips im Blatt, höchstens einer an. Sein Wert steht unter `name` in `detail.daten`."""
    chips = "".join(render_auswahl_chip_html(chip) for chip in input.chips)
    return (
        f'<div class="mn-blatt__wahl" role="group" aria-label="{escape(input.label)}" '
        f'data-wahl="{escape(input.name)}">{chips}</div>'
    )


_KERN = """
(() => {
  if (window.mnBlatt) return;
  // Am Finger öffnet ein Fokus im Feld die Bildschirmtastatur. Sie kommt erst, wenn jemand ins Feld tippt.
  const finger = matchMedia('(pointer: coarse)');

  // Öffnen, Lage, Schließen eines Dialogs. links: linksbündig am Knopf, rollt am Finger vor.
  // Am Finger steht er beim Schreiben still: Beim Öffnen ist Platz für sechs Zeilen eingeplant, danach rollt der Text.
  function binden(feld, {links = false, haelt = () => false} = {}) {
    const text = feld.querySelector('textarea');
    let auf = null, ueber = false, breite = 0, grenze = 0;

    const amRand = () => getComputedStyle(feld).getPropertyValue('--blatt').trim() === '1';
    // So viel wächst das Textfeld noch, bis sechs Zeilen zu sehen sind, höchstens bis das Blatt den oberen Teil füllt.
    function luft(rand) {
      if (!finger.matches || !text) return 0;
      const stil = getComputedStyle(text);
      const zeile = parseFloat(stil.lineHeight) || parseFloat(stil.fontSize) * 1.5;
      const ziel = 6 * zeile + 2 * parseFloat(stil.paddingTop);
      const frei = innerHeight * .4 - 2 * rand - feld.offsetHeight;
      return Math.max(0, Math.min(ziel - text.offsetHeight, frei));
    }
    // Das Textfeld bekommt, was zwischen Oberkante und Tastatur neben dem übrigen Inhalt frei ist.
    function begrenzen() {
      if (!text || !feld.open || amRand()) return;
      const rand = parseFloat(getComputedStyle(feld).paddingLeft);
      const rest = feld.offsetHeight - text.offsetHeight;
      const platz = grenze - rand - parseFloat(feld.style.getPropertyValue('--y')) - rest;
      text.style.setProperty('--text-hoehe', Math.max(0, Math.floor(platz)) + 'px');
    }

    function lage(neu) {
      if (neu) text?.style.removeProperty('--text-hoehe');
      if (!feld.open || amRand()) return;
      const r = auf.getBoundingClientRect(), b = feld.offsetWidth, h = feld.offsetHeight;
      const rand = parseFloat(getComputedStyle(feld).paddingLeft);
      const abstand = links ? rand / 2 : rand;
      const amAnfang = links && r.left + b + rand <= innerWidth;
      const x = amAnfang ? r.left : Math.min(r.right - b, innerWidth - b - rand);
      const oben = r.top - h - abstand;
      const unten = r.bottom + abstand;
      // Am Finger bleibt das Feld im oberen Teil: Die Tastatur deckt es nicht zu und verschiebt darum nichts.
      const hoehe = finger.matches ? innerHeight * .4 : innerHeight;
      if (neu) ueber = !finger.matches && unten + h + rand > hoehe && oben >= rand;
      feld.style.setProperty('--x', Math.max(rand, x) + 'px');
      feld.style.setProperty('--y', Math.max(rand, Math.min(ueber ? oben : unten, hoehe - h - luft(rand) - rand)) + 'px');
      if (!finger.matches) return;
      grenze = hoehe;
      begrenzen();
    }
    const platzieren = () => lage(true);

    // Nur so weit, dass das Blatt unter dem Knopf Platz hat, und nie so weit, dass der Knopf oben verschwindet.
    function vorrollen() {
      if (amRand()) return;
      const r = auf.getBoundingClientRect(), rand = parseFloat(getComputedStyle(feld).paddingLeft);
      const kopf = Math.max(rand, parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 0);
      const zuTief = r.bottom + rand / 2 + feld.offsetHeight + luft(rand) + rand - innerHeight * .4;
      const weg = Math.min(zuTief, r.top - kopf);
      if (weg > 0) scrollBy({top: Math.ceil(weg), behavior: 'instant'});
    }
    function gerollt(event) {
      if (!feld.contains(event.target)) lage(true);
    }
    function gedreht() {
      if (innerWidth === breite) return;
      breite = innerWidth;
      lage(true);
    }

    // Am Mac wächst das Feld mit dem Text: Es rückt so weit nach oben, dass die Knöpfe darunter im Fenster bleiben.
    new ResizeObserver(() => {
      if (finger.matches) begrenzen();
      else lage(false);
    }).observe(feld);
    feld.querySelector('[data-zu]').addEventListener('click', () => feld.close());
    feld.addEventListener('click', event => {
      if (event.target !== feld || haelt()) return;
      const r = feld.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right ||
          event.clientY < r.top || event.clientY > r.bottom) feld.close();
    });
    feld.addEventListener('close', () => {
      removeEventListener('resize', platzieren);
      removeEventListener('resize', gedreht);
      removeEventListener('scroll', gerollt, true);
      auf.focus({preventScroll: true});
    });
    return {
      platzieren,
      oeffnen(knopf, ziel) {
        auf = knopf;
        feld.showModal();
        (finger.matches || !ziel ? feld : ziel).focus({preventScroll: true});
        if (links && finger.matches) vorrollen();
        lage(true);
        breite = innerWidth;
        if (finger.matches) {
          addEventListener('resize', gedreht);
          return;
        }
        addEventListener('resize', platzieren);
        addEventListener('scroll', gerollt, true);
      }
    };
  }

  function waehlen(gruppe, wert) {
    gruppe.querySelectorAll('.mn-auswahl').forEach(chip =>
      chip.setAttribute('aria-pressed', String(chip.dataset.wert === wert)));
  }
  function gewaehlt(gruppe) {
    return gruppe.querySelector('.mn-auswahl[aria-pressed="true"]')?.dataset.wert || '';
  }

  function einrichten(blatt) {
    const form = blatt.querySelector('.mn-blatt__form');
    const inhalt = blatt.querySelector('.mn-blatt__inhalt');
    const status = blatt.querySelector('.mn-blatt__fuss [role=status]');
    const fest = blatt.querySelector('.mn-blatt__fuss [type=submit]');
    const titel = blatt.querySelector('[data-titel]'), titelSonst = titel.textContent;
    const gruppen = () => blatt.querySelectorAll('[data-wahl]');
    const anfang = new Map([...gruppen()].map(gruppe => [gruppe.dataset.wahl, gewaehlt(gruppe)]));
    const rahmen = binden(blatt, {links: true});
    let zuletzt = null, laeuft = false;

    const wahlAnfang = () => gruppen().forEach(gruppe => waehlen(gruppe, anfang.get(gruppe.dataset.wahl)));
    const erstes = () => inhalt.querySelector('[autofocus]') ||
      inhalt.querySelector(':is(input:not([type=hidden]), textarea, select):not(:disabled)') ||
      inhalt.querySelector('.mn-auswahl') || fest;

    blatt.addEventListener('mn-auswahl', event => {
      const gruppe = event.target.closest('[data-wahl]');
      if (gruppe) waehlen(gruppe, event.detail.an ? event.detail.wert : null);
      status.textContent = '';
    });
    form.addEventListener('input', () => { status.textContent = ''; });
    form.addEventListener('keydown', event => {
      if (event.key !== 'Enter' || event.isComposing) return;
      // Im mehrzeiligen Feld macht Enter eine neue Zeile, mit Strg oder ⌘ hält es fest.
      const mehrzeilig = event.target.matches('textarea');
      if (event.target.matches('input') || mehrzeilig && (event.ctrlKey || event.metaKey)) {
        event.preventDefault();
        if (!event.repeat) form.requestSubmit(fest);
      }
    });
    form.addEventListener('submit', event => {
      event.preventDefault();
      if (laeuft) return;
      const auf = zuletzt, daten = new FormData(form);
      gruppen().forEach(gruppe => daten.set(gruppe.dataset.wahl, gewaehlt(gruppe)));
      const vorher = blatt.contains(document.activeElement) ? document.activeElement : null;
      let offen = laeuft = true;
      status.textContent = 'wird festgehalten';
      blatt.setAttribute('aria-busy', 'true');
      blatt.focus({preventScroll: true});
      inhalt.inert = true;
      function fertig(ok) {
        if (!offen) return;
        offen = laeuft = false;
        blatt.removeAttribute('aria-busy');
        inhalt.inert = false;
        if (ok === true) {
          form.reset();
          wahlAnfang();
          status.textContent = '';
          zuletzt = null;
          if (blatt.open) blatt.close();
          return;
        }
        status.textContent = typeof ok === 'string' && ok || 'Nicht festgehalten. Bitte noch einmal versuchen.';
        // Schon geschlossen: Es geht wieder auf, sonst ginge die Eingabe unbemerkt verloren.
        if (!blatt.open) rahmen.oeffnen(auf, vorher);
        else if (vorher && !finger.matches) vorher.focus({preventScroll: true});
      }
      const ereignis = new CustomEvent('mn-blatt-fest', {
        bubbles: true, cancelable: true, detail: {kennung: blatt.id, auf, daten, fertig}
      });
      if (blatt.dispatchEvent(ereignis)) fertig(false);
    });

    return auf => {
      if (!laeuft) {
        // Derselbe Knopf bringt den Entwurf zurück. Ein anderer beginnt mit seiner eigenen Vorwahl.
        const frisch = auf !== zuletzt;
        zuletzt = auf;
        status.textContent = '';
        titel.textContent = auf.dataset.blattTitel || titelSonst;
        if (frisch) {
          wahlAnfang();
          const vorwahl = auf.dataset.blattWahl;
          if (vorwahl) {
            const gruppe = [...gruppen()].find(g => [...g.children].some(chip => chip.dataset.wert === vorwahl));
            if (!gruppe) throw new Error(`Blatt „${blatt.id}“ hat keine Auswahl „${vorwahl}“.`);
            waehlen(gruppe, vorwahl);
          }
        }
        blatt.dispatchEvent(new CustomEvent('mn-blatt-auf', {
          bubbles: true, detail: {kennung: blatt.id, auf, frisch}
        }));
      }
      rahmen.oeffnen(auf, laeuft ? null : erstes());
    };
  }

  const oeffnen = new WeakMap();
  document.addEventListener('click', event => {
    const auf = event.target.closest('[data-blatt-auf]');
    if (!auf) return;
    const blatt = document.getElementById(auf.dataset.blattAuf);
    if (!blatt) throw new Error(`Kein Blatt „${auf.dataset.blattAuf}“ auf dieser Seite.`);
    if (blatt.open) return;
    if (!oeffnen.has(blatt)) oeffnen.set(blatt, einrichten(blatt));
    oeffnen.get(blatt)(auf);
  });
  window.mnBlatt = {binden};
})();
"""


def render_blatt_js() -> str:
    """Skript als eigene Datei (`defer`), enthält `render_auswahl_chip_js()`. Zweimal eingebunden wirkt es einmal.

    `mn-blatt-auf` meldet vor dem Öffnen `{kennung, auf, frisch}`: Hier belegt die Anwendung Felder vor.
    `mn-blatt-fest` meldet `{kennung, auf, daten, fertig}`, `daten` als FormData. Wer es annimmt, ruft
    `preventDefault()` und danach `fertig(true)` (schließt und leert) oder `fertig("Satz")` (bleibt offen, zeigt ihn).
    Ohne Empfänger bleibt die Eingabe stehen.
    """
    return render_auswahl_chip_js() + _KERN
