"""Anhang: kleine Büroklammer, die Dateien sofort nach der Auswahl hochlädt. Skript extern einbinden.

Adresse, Zweck und Grenzen nennt die Anwendung. Vertrag der Annahme und Schnittstelle: `_patterns/anhang.md`.
"""

import json
from html import escape

from mn_design_system.components._patterns.contracts import AnhangInput
from mn_design_system.components.web.desk_css import render_anhang_css


def _huelle(angaben: str = "") -> str:
    """Die Büroklammer bleibt verborgen, bis das Skript da ist und die Anwendung eine Grenze nennt."""
    return (
        f'<div class="mn-desk mn-anhang"{angaben}>'
        '<button type="button" class="mn-knopf mn-anhang__knopf" aria-label="Dateien anhängen" '
        'title="Dateien anhängen" hidden>'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
        '<path transform="rotate(35 12 12)" d="M7 8v8.5a5 5 0 0 0 10 0V6.5a3.5 3.5 0 0 0-7 0V16a1.5 1.5 0 0 0 3 0V8"/>'
        "</svg></button>"
        '<input type="file" multiple hidden aria-label="Dateien auswählen">'
        '<ul class="mn-anhang__liste" aria-label="Angehängte Dateien"></ul>'
        '<span class="mn-anhang__stand" role="status"></span></div>'
    )


def render_anhang_html(input: AnhangInput, *, inline_css: bool = False) -> str:
    """Büroklammer mit Dateiliste für ein Formular. Im KI-Knopf entsteht sie über die Angaben am Script-Tag."""
    mb = "" if input.mb is None else f' data-mb="{input.mb}"'
    css = f"<style>{render_anhang_css()}</style>" if inline_css else ""
    return css + _huelle(
        f' data-adresse="{escape(input.adresse)}" data-zweck="{escape(input.zweck)}"'
        f'{mb} data-dateien="{input.dateien}"'
    )


def render_anhang_js() -> str:
    """`window.mnAnhang`. Steckt schon in `render_ki_knopf_js()`; doppelt eingebunden zählt das erste."""
    return _JS.replace("VORLAGE", json.dumps(_huelle(), ensure_ascii=False)).strip()


_JS = r"""
(() => {
  if (window.mnAnhang) return;
  const ZUGLEICH = 2;
  const FRIST = 20 * 60 * 1000;
  const UUID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;
  const eingerichtet = new WeakMap();
  // Eine Reihe für die ganze Seite: Die Annahme zählt je Person, nicht je Formular.
  const reihe = [];
  let laufend = 0;
  const besetzt = new Set();

  function warnen(event) {
    event.preventDefault();
  }

  function groesse(bytes) {
    const [wert, einheit] = bytes < 1024 * 1024 ? [Math.ceil(bytes / 1024), 'KB'] : [bytes / 1024 / 1024, 'MB'];
    return wert.toLocaleString('de-DE', {maximumFractionDigits: 1}) + '\u00a0' + einheit;
  }

  function lesen(anfrage) {
    try {
      const antwort = JSON.parse(anfrage.responseText);
      return antwort && typeof antwort === 'object' ? antwort : {};
    } catch {
      return {};
    }
  }

  const ANMELDEN = 'Deine Anmeldung ist abgelaufen. Lade die Seite neu und melde dich an.';

  function eigenerSatz(status, mb) {
    return {
      0: 'Die Verbindung brach ab. Die Datei ist noch hier, versuch es noch einmal.',
      200: ANMELDEN,
      401: ANMELDEN,
      403: 'Hier darfst du keine Dateien anhängen.',
      409: 'Diese Datei hat sich seit dem ersten Versuch geändert. Entferne sie und wähl sie neu aus.',
      413: `Die Datei ist zu groß, höchstens ${mb} MB gehen.`,
      422: 'Die Virenprüfung hat die Datei abgewiesen. Sie ist nicht gespeichert.',
      429: 'Es laden noch andere Dateien hoch. Versuch es gleich noch einmal.',
      503: 'Die Annahme prüft gerade keine Dateien. Versuch es später noch einmal.',
      507: 'Der Speicher ist voll. Die Datei ist nicht gespeichert.'
    }[status] || 'Das Hochladen hat nicht geklappt. Versuch es noch einmal.';
  }

  // Eine Weiterleitung zu einer fremden Anmeldeseite sieht beim Hochladen aus wie eine tote Leitung. Nur hier ist sie
  // zu erkennen.
  function abgemeldet(adresse) {
    return fetch(adresse, {
      credentials: 'same-origin', redirect: 'manual', cache: 'no-store', signal: AbortSignal.timeout(10000)
    }).then(antwort => antwort.type === 'opaqueredirect' || antwort.status === 401, () => false);
  }

  function pumpen() {
    while (laufend < ZUGLEICH && reihe.length) {
      laufend++;
      reihe.shift()(() => {
        laufend--;
        pumpen();
      });
    }
  }

  function el(tag, klasse, text) {
    const e = document.createElement(tag);
    e.className = klasse;
    if (text) e.textContent = text;
    return e;
  }

  // Gekürzt wird in der Mitte: Anfang und Endung bleiben lesbar.
  function mitNamen(titel, name) {
    const zeichen = Array.from(name), schnitt = zeichen.length > 20 ? zeichen.length - 10 : zeichen.length;
    titel.title = name;
    titel.append(el('span', '', zeichen.slice(0, schnitt).join('')));
    if (schnitt < zeichen.length) titel.append(el('span', '', zeichen.slice(schnitt).join('')));
    return titel;
  }

  // Schon gespeicherte Dateien, nur zum Öffnen.
  function zeigen(dateien, adresse) {
    const liste = el('ul', 'mn-desk mn-anhang__liste');
    liste.setAttribute('aria-label', 'Angehängte Dateien');
    liste.append(...dateien.map(datei => {
      const zeile = el('li', 'mn-anhang__datei');
      const weg = mitNamen(el('a', 'mn-anhang__name'), datei.name);
      weg.href = adresse + '/' + encodeURIComponent(datei.id);
      weg.type = datei.mime;
      weg.target = '_blank';
      weg.rel = 'noopener';
      zeile.append(weg, el('span', 'mn-desk-meta', groesse(datei.bytes)));
      return zeile;
    }));
    return liste;
  }

  function einrichten(wurzel) {
    const knopf = wurzel.querySelector('.mn-anhang__knopf');
    const wahl = wurzel.querySelector('input[type=file]');
    const liste = wurzel.querySelector('.mn-anhang__liste');
    const stand = wurzel.querySelector('.mn-anhang__stand');
    const angaben = wurzel.dataset;
    let zeilen = [], gesperrt = false, hinweis = '', gemeldet = '';

    const an = () => !!angaben.adresse && Number(angaben.mb) > 0;
    const hoechstens = () => Number(angaben.dateien) || 8;
    const mit = (...zustaende) => zeilen.filter(z => zustaende.includes(z.zustand));
    const lage = () => ({
      ids: mit('fertig').map(z => z.id),
      anzahl: zeilen.length,
      laedt: mit('wartet', 'laedt', 'prueft').length > 0,
      fehler: mit('fehler').length > 0
    });

    function zaehlt(anzahl, eine, viele) {
      return anzahl === 1 ? 'Eine Datei ' + eine : anzahl + ' Dateien ' + viele;
    }

    // Nur Zustandswechsel, nie einzelne Prozente: Die Zeile wird vorgelesen.
    function melden() {
      const jetzt = lage(), offen = mit('wartet', 'laedt', 'prueft').length, fehlt = mit('fehler').length;
      const satz = [
        hinweis,
        offen ? zaehlt(offen, 'lädt hoch …', 'laden hoch …') : '',
        fehlt ? zaehlt(fehlt, 'ist nicht angekommen.', 'sind nicht angekommen.') : '',
        !offen && !fehlt && jetzt.ids.length ? zaehlt(jetzt.ids.length, 'hängt an.', 'hängen an.') : ''
      ].filter(Boolean).join(' ');
      if (stand.textContent !== satz) stand.textContent = satz;
      if (zeilen.length && !gesperrt) besetzt.add(wurzel);
      else besetzt.delete(wurzel);
      if (besetzt.size) addEventListener('beforeunload', warnen);
      else removeEventListener('beforeunload', warnen);
      const text = JSON.stringify(jetzt);
      if (text === gemeldet) return;
      gemeldet = text;
      wurzel.dispatchEvent(new CustomEvent('mn-anhang', {bubbles: true, detail: jetzt}));
    }

    function schalten() {
      knopf.hidden = !an();
      knopf.disabled = gesperrt;
      zeilen.forEach(z => { z.weg.disabled = z.nochmal.disabled = gesperrt; });
    }

    function zeichnen(z) {
      const wort = {wartet: 'wartet', laedt: z.prozent + '\u00a0%', prueft: 'wird geprüft', fertig: 'fertig'}[z.zustand];
      z.zeile.dataset.zustand = z.zustand;
      z.meta.textContent = [groesse(z.bytes), wort].filter(Boolean).join(' · ');
      z.balken.hidden = z.zustand !== 'laedt' && z.zustand !== 'prueft';
      z.balken.value = z.prozent;
      z.satz.textContent = z.zustand === 'fehler' ? z.grund : '';
      z.nochmal.hidden = z.zustand !== 'fehler' || z.endgueltig;
    }

    function setzen(z, zustand, mehr) {
      Object.assign(z, {zustand}, mehr);
      zeichnen(z);
      melden();
    }

    // `still`: Ob die Datei überhaupt ankam, ist offen; dann wäre der Satz geraten.
    function loeschen(id, name, still) {
      fetch(angaben.adresse + '/' + encodeURIComponent(id), {
        method: 'DELETE', credentials: 'same-origin', redirect: 'error', keepalive: true
      }).then(antwort => {
        if (!antwort.ok && antwort.status !== 404) throw new Error();
      }).catch(() => {
        if (still) return;
        hinweis = `„${name}“ hängt nicht mehr an, liegt aber noch auf dem Server.`;
        melden();
      });
    }

    function hochladen(z, frei) {
      const anfrage = z.anfrage = new XMLHttpRequest();
      async function ende(status) {
        z.anfrage = null;
        frei();
        if (!status && zeilen.includes(z) && await abgemeldet(angaben.adresse)) status = 401;
        const antwort = lesen(anfrage);
        const da = status >= 200 && status < 300 && typeof antwort.id === 'string' && antwort.id;
        z.ungewiss = !da && (status < 400 || status >= 500);
        if (!zeilen.includes(z)) {
          // Während der Prüfung entfernt: Erst nach der Antwort gibt es dort etwas zu löschen.
          if (z.uebertragen && (da || z.ungewiss)) loeschen(z.id, z.name, !da);
        } else if (da) {
          setzen(z, 'fertig', {
            bytes: antwort.bytes > 0 ? antwort.bytes : z.bytes,
            mime: typeof antwort.mime === 'string' ? antwort.mime : z.datei.type
          });
        } else {
          setzen(z, 'fehler', {
            grund: typeof antwort.satz === 'string' && antwort.satz || eigenerSatz(status, angaben.mb),
            endgueltig: [409, 413, 422].includes(status)
          });
        }
      }
      anfrage.open('POST', angaben.adresse + '?' + new URLSearchParams({zweck: angaben.zweck || '', id: z.id}));
      // Nicht in die Adresse: Anfragezeilen landen in Protokollen.
      anfrage.setRequestHeader('X-Datei-Name', encodeURIComponent(z.name));
      anfrage.timeout = FRIST;
      anfrage.upload.onprogress = event => {
        if (!event.lengthComputable || z.zustand !== 'laedt') return;
        z.prozent = Math.floor(event.loaded / event.total * 100);
        zeichnen(z);
      };
      anfrage.upload.onload = () => {
        z.uebertragen = true;
        if (zeilen.includes(z)) setzen(z, 'prueft', {prozent: 100});
      };
      anfrage.onload = () => ende(anfrage.status);
      anfrage.onerror = anfrage.ontimeout = anfrage.onabort = () => ende(0);
      setzen(z, 'laedt', {prozent: 0, uebertragen: false});
      anfrage.send(z.datei);
    }

    function einreihen(z) {
      z.auftrag = frei => hochladen(z, frei);
      reihe.push(z.auftrag);
      setzen(z, 'wartet', {prozent: 0, grund: ''});
      pumpen();
    }

    function herausnehmen(z) {
      zeilen = zeilen.filter(x => x !== z);
      z.zeile.remove();
      const stelle = reihe.indexOf(z.auftrag);
      if (stelle >= 0) reihe.splice(stelle, 1);
      // Ist alles übertragen, käme ein Abbruch zu spät: hochladen() räumt die Datei nach der Antwort weg.
      if (z.anfrage && z.zustand !== 'prueft') z.anfrage.abort();
    }

    // Ohne `id` eine neue Datei.
    function neueZeile(datei, id = crypto.randomUUID()) {
      // Der Mac zerlegt Umlaute in Dateinamen; so kommen sie als ein Zeichen an.
      const lesbar = datei.name.normalize('NFC');
      const name = lesbar.toWellFormed ? lesbar.toWellFormed() : lesbar;
      // Die Kennung entsteht hier und bleibt bei „Noch einmal“: Eine Wiederholung legt keine zweite Datei an.
      const z = {id, datei, name, bytes: datei.size, prozent: 0};
      z.zeile = el('li', 'mn-anhang__datei');
      const titel = mitNamen(el('span', 'mn-anhang__name'), name);
      z.meta = el('span', 'mn-desk-meta');
      z.balken = el('progress', 'mn-anhang__balken');
      z.balken.max = 100;
      z.balken.setAttribute('aria-label', 'Hochladen: ' + name);
      z.satz = el('span', 'mn-anhang__satz');
      const knoepfe = el('span', 'mn-anhang__knoepfe');
      z.nochmal = el('button', 'mn-knopf mn-knopf--still', 'Noch einmal');
      z.weg = el('button', 'mn-knopf mn-knopf--still', 'Entfernen');
      [z.nochmal, z.weg].forEach(b => {
        b.type = 'button';
        b.setAttribute('aria-label', b.textContent + ': ' + name);
        knoepfe.append(b);
      });
      z.nochmal.addEventListener('click', () => {
        hinweis = '';
        einreihen(z);
        z.weg.focus({preventScroll: true});
      });
      z.weg.addEventListener('click', () => {
        hinweis = '';
        herausnehmen(z);
        if (z.zustand === 'fertig') loeschen(z.id, z.name);
        else if (z.zustand === 'fehler' && z.ungewiss) loeschen(z.id, z.name, true);
        melden();
        knopf.focus({preventScroll: true});
      });
      z.zeile.append(titel, z.meta, knoepfe, z.balken, z.satz);
      zeilen.push(z);
      liste.append(z.zeile);
      return z;
    }

    function platz(anzahl) {
      return Math.max(0, Math.min(anzahl, hoechstens() - zeilen.length));
    }

    function zuvielSatz(zuviel) {
      return zuviel ? `Höchstens ${hoechstens()} Dateien auf einmal. ` +
        (zuviel === 1 ? 'Eine ist nicht dabei.' : zuviel + ' sind nicht dabei.') : '';
    }

    // Aus einem Entwurf: Die Dateien liegen schon auf dem Server. Geht auch, bevor die Grenze je Datei bekannt ist.
    function uebernehmen(dateien) {
      if (gesperrt) return;
      const gut = dateien.filter(d => d && UUID.test(d.id) && typeof d.name === 'string' && d.name && d.bytes >= 0);
      const kennungen = new Set(zeilen.map(z => z.id));
      const neu = gut.filter(d => {
        const id = d.id.toLowerCase(), fremd = !kennungen.has(id);
        kennungen.add(id);
        return fremd;
      });
      const passt = neu.slice(0, platz(neu.length)), schlecht = dateien.length - gut.length;
      hinweis = [
        schlecht ? zaehlt(schlecht, 'ließ sich nicht übernehmen.', 'ließen sich nicht übernehmen.') : '',
        zuvielSatz(neu.length - passt.length)
      ].filter(Boolean).join(' ');
      passt.forEach(d => {
        const z = neueZeile({name: d.name, size: d.bytes}, d.id.toLowerCase());
        Object.assign(z, {zustand: 'fertig', mime: d.mime || ''});
        zeichnen(z);
      });
      melden();
    }

    function annehmen(dateien, ordner) {
      if (gesperrt || !an()) return;
      dateien = Array.from(dateien);
      const passt = dateien.slice(0, platz(dateien.length));
      hinweis = [
        ordner ? 'Ordner gehen nicht, nur einzelne Dateien.' : '',
        zuvielSatz(dateien.length - passt.length)
      ].filter(Boolean).join(' ');
      passt.forEach(datei => {
        const z = neueZeile(datei);
        if (datei.size > Number(angaben.mb) * 1024 * 1024) {
          setzen(z, 'fehler', {grund: eigenerSatz(413, angaben.mb), endgueltig: true});
        } else if (!datei.size) {
          setzen(z, 'fehler', {grund: 'Die Datei ist leer.', endgueltig: true});
        } else {
          einreihen(z);
        }
      });
      melden();
    }

    function verbinden(flaeche) {
      let uhr = 0;
      const traegt = event => an() && event.dataTransfer && Array.from(event.dataTransfer.types).includes('Files');
      flaeche.addEventListener('dragover', event => {
        if (!traegt(event)) return;
        event.preventDefault();
        flaeche.dataset.ablegen = '';
        clearTimeout(uhr);
        uhr = setTimeout(() => delete flaeche.dataset.ablegen, 500);
      });
      flaeche.addEventListener('drop', event => {
        if (!traegt(event)) return;
        event.preventDefault();
        clearTimeout(uhr);
        delete flaeche.dataset.ablegen;
        const stuecke = Array.from(event.dataTransfer.items).filter(s => s.kind === 'file');
        const dateien = stuecke.filter(s => !(s.webkitGetAsEntry && s.webkitGetAsEntry()?.isDirectory));
        annehmen(dateien.map(s => s.getAsFile()).filter(Boolean), dateien.length < stuecke.length);
      });
      flaeche.addEventListener('paste', event => {
        const daten = event.clipboardData;
        if (!an() || !daten || !daten.files.length) return;
        // Textverarbeitungen legen zum kopierten Text ein Bild davon dazu: Dann ist der Text gemeint.
        if (daten.getData('text/plain') && daten.getData('text/html')) return;
        event.preventDefault();
        annehmen(daten.files);
      });
    }

    knopf.addEventListener('click', () => wahl.click());
    wahl.addEventListener('change', () => {
      annehmen(wahl.files);
      wahl.value = '';
    });
    new MutationObserver(schalten).observe(wurzel, {attributeFilter: ['data-adresse', 'data-mb']});
    schalten();

    return {
      element: wurzel,
      knopf,
      get ids() { return lage().ids; },
      get dateien() { return mit('fertig').map(({id, name, mime, bytes}) => ({id, name, mime, bytes})); },
      get anzahl() { return zeilen.length; },
      get laedt() { return lage().laedt; },
      get fehler() { return lage().fehler; },
      annehmen: dateien => annehmen(dateien),
      uebernehmen,
      verbinden,
      sperren(ja) {
        gesperrt = !!ja;
        schalten();
        melden();
      },
      leeren() {
        hinweis = '';
        zeilen.slice().forEach(herausnehmen);
        melden();
      }
    };
  }

  function fuer(element) {
    const wurzel = element && (element.matches('.mn-anhang') ? element : element.querySelector('.mn-anhang'));
    if (!wurzel) return null;
    if (!eingerichtet.has(wurzel)) eingerichtet.set(wurzel, einrichten(wurzel));
    return eingerichtet.get(wurzel);
  }

  function bauen() {
    const huelle = document.createElement('template');
    huelle.innerHTML = VORLAGE;
    return fuer(document.importNode(huelle.content, true).firstElementChild);
  }

  window.mnAnhang = {fuer, bauen, zeigen};
  const alle = () => document.querySelectorAll('.mn-anhang').forEach(fuer);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', alle);
  alle();
})();
"""
