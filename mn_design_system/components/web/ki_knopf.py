"""Kontextbezogene Rückmeldung ohne eigenen Versand. Skript extern einbinden."""

from html import escape

from mn_design_system.components._patterns.contracts import KiKnopfInput
from mn_design_system.components.web.anhang import render_anhang_js
from mn_design_system.components.web.desk_css import render_ki_knopf_css


def render_ki_knopf_html(input: KiKnopfInput, *, inline_css: bool = False) -> str:
    """Ein Dialog je Auslöser. Auch ohne eindeutige DOM-IDs mehrfach einsetzbar."""
    kontext = escape(input.kontext or "")
    label = "Sag’s Claude" + (f" · {kontext}" if kontext else "")
    klein = " mn-ki--klein" if input.klein else ""
    antworten = "".join(
        f'<button type="button" class="mn-knopf" data-antwort>{text}</button>'
        for text in ("So machen", "Anders, nämlich …", "Da ist ein Fehler", "Gut so")
    )
    css = f"<style>{render_ki_knopf_css()}</style>" if inline_css else ""
    return (
        f'{css}<div class="mn-desk mn-ki{klein}">'
        f'<button type="button" class="mn-knopf mn-knopf--still mn-ki__auf" '
        f'aria-haspopup="dialog" aria-label="{label}" title="{label}" '
        f'data-bezug="{escape(input.bezug)}" data-art="{escape(input.art)}">'
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="1.7" stroke-linejoin="round" aria-hidden="true">'
        '<path d="M4 20v-4a8 8 0 0 1-1-4V9a6 6 0 0 1 6-6h6a6 6 0 0 1 6 6v3a6 6 0 0 1-6 6H9Z"/>'
        '<path d="M8 9h8m-8 4h5"/></svg><span>Sag’s Claude</span></button>'
        f'<dialog class="mn-ki__feld" tabindex="-1" aria-label="{label}">'
        '<div class="mn-desk-kopf"><b>Sag’s Claude</b>'
        f'<div class="mn-desk-meta">{kontext}</div>'
        '<button type="button" class="mn-knopf mn-knopf--still" data-zu>Schließen</button></div>'
        '<textarea class="mn-feld" rows="2" aria-label="Schreiben oder diktieren" '
        'placeholder="Schreiben oder diktieren"></textarea>'
        f'<div class="mn-desk-aktionen">{antworten}</div>'
        '<div class="mn-desk-kopf">'
        '<button type="button" class="mn-knopf" data-diktat hidden>Diktieren</button>'
        '<span role="status"></span>'
        '<button type="button" class="mn-knopf mn-knopf--haupt" data-senden disabled>Senden</button>'
        "</div></dialog></div>"
    )


def render_ki_knopf_js() -> str:
    """Die Anwendung bestätigt über detail.fertig(true|false). Ohne Empfänger bleibt der Text.

    Mit `data-sprache="aufnahme"` am Script-Tag kommt „Aufnehmen“ dazu: Das Ereignis `mn-ki-umschrift` gibt die
    Aufnahme an die Anwendung, `detail.fertig(text, hinweis, unvollstaendig)` bringt den Text zurück. Ohne ganzen Text
    bleibt die Aufnahme im Speicher der Seite, bis sie noch einmal umgeschrieben oder verworfen ist.

    Mit `data-anhang` (Adresse der Annahme), `data-anhang-zweck` und `data-anhang-mb` kommt die Büroklammer dazu;
    `mn-ki-senden` nennt dann in `detail.anhang` die Kennungen der Dateien. Das Skript enthält `render_anhang_js()`.
    """
    return (
        render_anhang_js()
        + """
(() => {
  const eigen = document.currentScript ? document.currentScript.dataset : {};
  function einrichten(auf, feld) {
    const text = feld.querySelector('textarea');
    const status = feld.querySelector('[role=status]');
    const senden = feld.querySelector('[data-senden]');
    const diktat = feld.querySelector('[data-diktat]');
    const antworten = feld.querySelectorAll('[data-antwort]');
    // Am Finger öffnet ein Fokus im Feld die Bildschirmtastatur. Sie kommt erst, wenn jemand ins Feld tippt.
    const finger = matchMedia('(pointer: coarse)');
    let sprache = null;
    // Büroklammer, sobald die Anwendung sie angibt.
    let anhang = null;
    const FRAGE = 'Sag dazu, was ich damit tun soll.';
    const FEHLT = '„Senden“ geht wieder, sobald die fehlende Datei hochgeladen oder entfernt ist.';
    const LAEDT = '„Senden“ geht, sobald die Dateien hochgeladen sind.';
    // Aufnahme: '' (ruht), 'laeuft', 'umschrift' oder 'behalten' (aufgenommen, der ganze Text fehlt noch). Steht als
    // data-aufnahme am Dialog, damit die Anwendung ihn so lange nicht schließt.
    let aufnahme = '', lauf = null, umschrift = null, gesprochen = null, wach = null, tippAb = 0;
    const aufnehmen = document.createElement('button');
    aufnehmen.type = 'button';
    aufnehmen.className = 'mn-knopf';
    aufnehmen.dataset.aufnehmen = '';
    const verwerfen = document.createElement('button');
    verwerfen.type = 'button';
    verwerfen.className = 'mn-knopf mn-knopf--still';
    verwerfen.dataset.verwerfen = '';
    verwerfen.textContent = 'Verwerfen';

    function aktualisieren() {
      senden.disabled = text.readOnly || !!sprache || !text.value.trim() || !!(anhang?.laedt || anhang?.fehler);
      diktat.disabled = text.readOnly || aufnahme === 'laeuft' || aufnahme === 'umschrift';
      aufnehmen.disabled = !aufnahme && (text.readOnly || !!sprache);
      aufnehmen.textContent = {
        laeuft: 'Beenden', umschrift: 'Abbrechen', behalten: 'Noch einmal umschreiben'
      }[aufnahme] || 'Aufnehmen';
      verwerfen.hidden = aufnahme !== 'behalten';
      if (aufnahme) feld.dataset.aufnahme = aufnahme;
      else delete feld.dataset.aufnahme;
      antworten.forEach(knopf => knopf.disabled = text.readOnly || !!sprache);
    }

    function position() {
      if (!feld.open || getComputedStyle(feld).getPropertyValue('--blatt').trim() === '1') return;
      const r = auf.getBoundingClientRect();
      const rand = parseFloat(getComputedStyle(feld).paddingLeft);
      const x = Math.min(r.right - feld.offsetWidth, innerWidth - feld.offsetWidth - rand);
      const oben = r.top - feld.offsetHeight - rand;
      const unten = r.bottom + rand;
      // Am Finger bleibt das Feld im oberen Teil: Die Tastatur deckt es nicht zu und verschiebt darum nichts.
      const hoehe = finger.matches ? innerHeight * .4 : innerHeight;
      const y = !finger.matches && unten + feld.offsetHeight + rand > hoehe && oben >= rand ? oben : unten;
      feld.style.setProperty('--x', Math.max(rand, x) + 'px');
      feld.style.setProperty('--y', Math.max(rand, Math.min(y, hoehe - feld.offsetHeight - rand)) + 'px');
    }

    feld.querySelector('[data-zu]').addEventListener('click', () => feld.close());
    feld.addEventListener('click', event => {
      if (event.target !== feld || aufnahme === 'laeuft') return;
      const r = feld.getBoundingClientRect();
      if (event.clientX < r.left || event.clientX > r.right ||
          event.clientY < r.top || event.clientY > r.bottom) feld.close();
    });
    feld.addEventListener('close', () => {
      removeEventListener('resize', position);
      removeEventListener('scroll', position, true);
      sprache?.abort();
      lauf?.stop();
      auf.focus({preventScroll: true});
    });
    text.addEventListener('input', () => {
      status.textContent = dateiSatz();
      aktualisieren();
    });
    antworten.forEach(knopf => knopf.addEventListener('click', () => {
      const satz = knopf.textContent.replace(/…$/, '');
      text.value += (text.value ? ' ' : '') + satz;
      if (!finger.matches || knopf.textContent.endsWith('…')) text.focus({preventScroll: true});
      text.setSelectionRange(text.value.length, text.value.length);
      text.dispatchEvent(new Event('input'));
    }));

    // Ausschließlich lokale Erkennung. Die Diktierfunktion der Tastatur bleibt nutzbar.
    const Erkennung = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (Erkennung && 'processLocally' in Erkennung.prototype) {
      diktat.hidden = false;
      diktat.addEventListener('click', () => {
        if (sprache) return sprache.stop();
        sprache = new Erkennung();
        sprache.lang = document.documentElement.lang || 'de-DE';
        sprache.processLocally = true;
        sprache.onresult = event => {
          text.value += (text.value ? ' ' : '') + event.results[0][0].transcript;
          text.dispatchEvent(new Event('input'));
        };
        sprache.onerror = () => {
          if (feld.open) status.textContent = 'Diktat nicht verfügbar. Bitte Tastatur verwenden.';
        };
        sprache.onend = () => {
          sprache = null;
          diktat.textContent = 'Diktieren';
          aktualisieren();
        };
        diktat.textContent = 'Diktat beenden';
        aktualisieren();
        try { sprache.start(); } catch { sprache.onerror(); sprache.onend(); }
      });
    }

    // Zusätzlich zur Tastatur und nur, wenn die Anwendung es am Script-Tag angibt: aufnehmen, die Anwendung schreibt
    // um. Tippen und Senden gehen dabei immer; der Text kommt ans Ende. Eine Aufnahme steht nur im Speicher der Seite
    // und bleibt dort, bis ihr Text da ist oder jemand sie verwirft.
    const warnen = event => event.preventDefault();

    function zustand(neu, satz) {
      aufnahme = neu;
      status.textContent = satz;
      // Ein Bildschirm, der sich abschaltet, beendet am Telefon die Aufnahme und trennt die Umschrift.
      const vorher = wach;
      wach = (neu === 'laeuft' || neu === 'umschrift') && navigator.wakeLock
        ? navigator.wakeLock.request('screen').catch(() => null) : null;
      if (vorher) vorher.then(sperre => sperre && sperre.release());
      if (neu) addEventListener('beforeunload', warnen);
      else removeEventListener('beforeunload', warnen);
      aktualisieren();
    }

    async function aufnahmeStarten() {
      const sekunden = Number(eigen.aufnahmeSekunden) || 600;
      const teile = [];
      let strom = null, rekorder = null, uhr = 0, zuEnde = false, luecke = false;
      const diese = lauf = {stop};
      function mikrofonAus() {
        if (strom) strom.getTracks().forEach(spur => spur.stop());
      }
      function stop() {
        if (zuEnde) return;
        zuEnde = true;
        clearTimeout(uhr);
        if (!rekorder) {
          // Die Frage nach dem Mikrofon ist noch offen. Kommt es später, geht es unten sofort wieder aus.
          lauf = null;
          zustand('', '');
          return;
        }
        if (rekorder.state !== 'inactive') rekorder.stop();
        mikrofonAus();
        // Meldet der Rekorder sein Ende nicht, zählt, was da ist.
        setTimeout(() => {
          luecke = true;
          abschliessen();
        }, 5000);
      }
      // Anruf, Sperrbildschirm, abgezogenes Mikrofon: was da ist, wird gerettet und als lückenhaft genannt.
      function unterbrochen() {
        if (zuEnde) return;
        luecke = true;
        stop();
      }
      function abschliessen() {
        if (lauf !== diese) return;
        lauf = null;
        const ton = new Blob(teile, {type: rekorder.mimeType});
        if (!ton.size) {
          zustand('', 'Es kam kein Ton an. Bitte noch einmal aufnehmen.');
          return;
        }
        gesprochen = {ton, luecke, teil: ''};
        umschreiben();
      }
      zustand('laeuft', 'Wartet auf das Mikrofon …');
      try {
        strom = await navigator.mediaDevices.getUserMedia({audio: true});
        if (lauf !== diese) {
          mikrofonAus();
          return;
        }
        rekorder = new MediaRecorder(strom, {audioBitsPerSecond: 64000});
        rekorder.ondataavailable = event => { if (event.data.size) teile.push(event.data); };
        rekorder.onerror = unterbrochen;
        rekorder.onstop = () => {
          unterbrochen();
          abschliessen();
        };
        strom.getTracks().forEach(spur => { spur.onmute = spur.onended = unterbrochen; });
        // In Stücken: fällt der Rekorder aus, ist das bisher Gesprochene schon da.
        rekorder.start(5000);
      } catch {
        mikrofonAus();
        if (lauf !== diese) return;
        lauf = null;
        zuEnde = true;
        zustand('', 'Das Mikrofon ist nicht verfügbar. Schreiben geht wie gewohnt.');
        return;
      }
      uhr = setTimeout(stop, sekunden * 1000);
      status.textContent = `Nimmt auf, höchstens ${Math.ceil(sekunden / 60)} Minuten. ${eigen.sprachHinweis || ''}`.trim();
    }

    function behalten(satz) {
      zustand('behalten', satz + ' Die Aufnahme ist noch da.');
    }

    function umschreiben() {
      const abbruch = umschrift = new AbortController();
      const diese = gesprochen;
      // Der zweite Tipp eines Doppeltipps auf „Beenden“ träfe sonst „Abbrechen“ an derselben Stelle.
      tippAb = performance.now() + 800;
      zustand('umschrift', 'Wird umgeschrieben …');
      function fertig(satz, hinweis, unvollstaendig) {
        if (umschrift !== abbruch) return;
        umschrift = null;
        const neu = typeof satz === 'string' ? satz.trim() : '';
        // Beim zweiten Versuch ersetzt der längere Text den Anfang, der vom ersten schon dasteht.
        if (neu && !(unvollstaendig && neu.length <= diese.teil.length)) {
          if (diese.teil && !text.readOnly && text.value.includes(diese.teil)) {
            text.value = text.value.replace(diese.teil, () => neu);
          } else {
            text.value += (text.value && !/\\s$/.test(text.value) ? ' ' : '') + neu;
          }
          diese.teil = neu;
          text.dispatchEvent(new Event('input'));
        }
        const luecke = neu && diese.luecke ? 'Die Aufnahme wurde unterbrochen, vielleicht fehlt etwas.' : '';
        const ende = [luecke, hinweis || (neu ? '' : 'Nichts verstanden.')].filter(Boolean).join(' ');
        if (!neu || unvollstaendig) {
          behalten(ende);
        } else {
          gesprochen = null;
          zustand('', ende);
        }
      }
      const {bezug, art} = auf.dataset;
      const ereignis = new CustomEvent('mn-ki-umschrift', {
        bubbles: true, cancelable: true, detail: {bezug, art, aufnahme: diese.ton, signal: abbruch.signal, fertig}
      });
      if (auf.dispatchEvent(ereignis)) fertig('', 'Die Umschrift ist nicht erreichbar.');
    }

    aufnehmen.addEventListener('click', () => {
      if (performance.now() < tippAb) return;
      if (umschrift) {
        const abbruch = umschrift;
        umschrift = null;
        abbruch.abort();
        behalten('Umschrift abgebrochen.');
      } else if (lauf) {
        lauf.stop();
      } else if (gesprochen) {
        umschreiben();
      } else {
        aufnahmeStarten();
      }
    });
    verwerfen.addEventListener('click', () => {
      gesprochen = null;
      zustand('', 'Aufnahme verworfen.');
      aufnehmen.focus({preventScroll: true});
    });

    function aufnahmeAnbieten() {
      const medien = navigator.mediaDevices;
      if (eigen.sprache === 'aufnahme' && medien && medien.getUserMedia && window.MediaRecorder) {
        diktat.after(aufnehmen, verwerfen);
      } else if (!aufnahme) {
        aufnehmen.remove();
        verwerfen.remove();
      }
    }

    // Was als Nächstes zu tun ist, damit „Senden“ geht; leer, wenn nichts im Weg steht.
    function dateiSatz() {
      if (!anhang?.anzahl) return '';
      if (anhang.fehler) return FEHLT;
      if (!text.value.trim()) return FRAGE;
      return anhang.laedt ? LAEDT : '';
    }

    function anhangAnbieten() {
      if (!anhang) {
        if (!eigen.anhang || !(Number(eigen.anhangMb) > 0)) return;
        anhang = mnAnhang.bauen();
        // Die erste Statuszeile im Dialog bleibt die des Knopfs: Die Anwendung schreibt hinein.
        status.before(anhang.knopf);
        status.parentElement.after(anhang.element);
        anhang.verbinden(feld);
        feld.addEventListener('mn-anhang', anhangGeaendert);
      }
      Object.assign(anhang.element.dataset, {
        adresse: eigen.anhang || '', zweck: eigen.anhangZweck || '',
        mb: eigen.anhangMb || '', dateien: eigen.anhangDateien || ''
      });
    }

    function anhangGeaendert() {
      if (feld.getBoundingClientRect().bottom > innerHeight) position();
      // Ein Satz zur Aufnahme oder zum Senden bleibt stehen; der eigene kommt und geht mit den Dateien.
      const satz = dateiSatz(), eigener = [FRAGE, FEHLT, LAEDT].includes(status.textContent);
      if (!text.readOnly && (eigener || !status.textContent || satz && !aufnahme)) status.textContent = satz;
      aktualisieren();
    }

    senden.addEventListener('click', () => {
      if (senden.disabled) return;
      text.readOnly = true;
      anhang?.sperren(true);
      status.textContent = 'wird gesendet';
      aktualisieren();
      let offen = true;
      const gesendet = text.value;
      function fertig(ok) {
        if (!offen) return;
        offen = false;
        status.textContent = ok === true ? 'angekommen' : 'nicht angekommen';
        // Kam beim Senden eine Umschrift dazu, bleibt sie stehen.
        if (ok === true) text.value = text.value.slice(gesendet.length).trimStart();
        text.readOnly = false;
        if (ok === true) anhang?.leeren();
        anhang?.sperren(false);
        aktualisieren();
        if (feld.open && !finger.matches) text.focus();
      }
      const {bezug, art} = auf.dataset;
      const ereignis = new CustomEvent('mn-ki-senden', {
        bubbles: true, cancelable: true,
        detail: {bezug, art, text: text.value, anhang: anhang ? anhang.ids : [], fertig}
      });
      if (auf.dispatchEvent(ereignis)) fertig(false);
    });
    text.addEventListener('keydown', event => {
      if (event.key === 'Enter' && (event.ctrlKey || event.metaKey) && !event.isComposing) {
        event.preventDefault();
        senden.click();
      }
    });
    return () => {
      aufnahmeAnbieten();
      anhangAnbieten();
      aktualisieren();
      feld.showModal();
      (finger.matches ? feld : text).focus({preventScroll: true});
      position();
      if (finger.matches) return;
      addEventListener('resize', position);
      addEventListener('scroll', position, true);
    };
  }

  const oeffnen = new WeakMap();
  document.addEventListener('click', event => {
    const auf = event.target.closest('.mn-ki__auf');
    if (!auf || auf.nextElementSibling.open) return;
    if (!oeffnen.has(auf)) oeffnen.set(auf, einrichten(auf, auf.nextElementSibling));
    oeffnen.get(auf)();
  });
})();
""".rstrip()
    )
