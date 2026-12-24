"""Kontextbezogene Rückmeldung ohne eigenen Versand. Skript extern einbinden."""

from html import escape

from mn_design_system.components._patterns.contracts import KiKnopfInput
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
    Aufnahme an die Anwendung, `detail.fertig(text, hinweis)` bringt den Text zurück.
    """
    return """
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
    // Aufnahme: '' (ruht), 'laeuft' oder 'umschrift'. Steht als data-aufnahme am Dialog, damit die Anwendung
    // ihn so lange nicht schließt.
    let aufnahme = '', umschrift = null;
    const aufnehmen = document.createElement('button');
    aufnehmen.type = 'button';
    aufnehmen.className = 'mn-knopf';
    aufnehmen.dataset.aufnehmen = '';

    function aktualisieren() {
      senden.disabled = text.readOnly || !!sprache || !!aufnahme || !text.value.trim();
      diktat.disabled = text.readOnly || !!aufnahme;
      aufnehmen.disabled = text.readOnly || (!!sprache && !aufnahme);
      aufnehmen.textContent = {laeuft: 'Aufnahme beenden', umschrift: 'Umschrift abbrechen'}[aufnahme] || 'Aufnehmen';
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
      auf.focus({preventScroll: true});
    });
    text.addEventListener('input', () => {
      status.textContent = '';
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
    // um. Das Feld bleibt dabei immer beschreibbar; der Text kommt ans Ende.
    async function aufnahmeStarten() {
      const sekunden = Number(eigen.aufnahmeSekunden) || 600;
      const teile = [];
      let rekorder = null, strom = null, wach = null, uhr = 0, zuEnde = false, verworfen = false;
      function stop() {
        zuEnde = true;
        if (rekorder && rekorder.state === 'recording') rekorder.stop();
      }
      function freigeben() {
        clearTimeout(uhr);
        if (strom) strom.getTracks().forEach(spur => spur.stop());
        if (wach) wach.then(sperre => sperre && sperre.release());
        sprache = null;
        aufnahme = '';
      }
      sprache = {stop, abort() { verworfen = true; stop(); }};
      aufnahme = 'laeuft';
      aktualisieren();
      try {
        strom = await navigator.mediaDevices.getUserMedia({audio: true});
        if (zuEnde) {
          freigeben();
          aktualisieren();
          return;
        }
        rekorder = new MediaRecorder(strom, {audioBitsPerSecond: 64000});
        rekorder.ondataavailable = event => { if (event.data.size) teile.push(event.data); };
        rekorder.onstop = () => {
          freigeben();
          if (verworfen) aktualisieren();
          else umschreiben(new Blob(teile, {type: rekorder.mimeType}));
        };
        rekorder.start();
      } catch {
        freigeben();
        aktualisieren();
        status.textContent = 'Das Mikrofon ist nicht verfügbar. Schreiben geht wie gewohnt.';
        return;
      }
      uhr = setTimeout(stop, sekunden * 1000);
      // Ein Bildschirm, der sich beim Sprechen abschaltet, beendet am Telefon die Aufnahme.
      if (navigator.wakeLock) wach = navigator.wakeLock.request('screen').catch(() => null);
      status.textContent = `Nimmt auf, höchstens ${Math.ceil(sekunden / 60)} Minuten. ${eigen.sprachHinweis || ''}`.trim();
    }

    function umschreiben(ton) {
      const abbruch = umschrift = new AbortController();
      aufnahme = 'umschrift';
      aktualisieren();
      status.textContent = 'Wird umgeschrieben …';
      function fertig(satz, hinweis) {
        if (umschrift !== abbruch) return;
        umschrift = null;
        aufnahme = '';
        const neu = typeof satz === 'string' ? satz.trim() : '';
        if (neu) {
          text.value += (text.value && !/\\s$/.test(text.value) ? ' ' : '') + neu;
          text.dispatchEvent(new Event('input'));
        }
        aktualisieren();
        status.textContent = hinweis || (neu ? '' : 'Nichts verstanden. Noch einmal aufnehmen oder schreiben.');
      }
      const {bezug, art} = auf.dataset;
      const ereignis = new CustomEvent('mn-ki-umschrift', {
        bubbles: true, cancelable: true, detail: {bezug, art, aufnahme: ton, signal: abbruch.signal, fertig}
      });
      if (auf.dispatchEvent(ereignis)) fertig('', 'Die Umschrift ist nicht erreichbar. Schreiben geht wie gewohnt.');
    }

    aufnehmen.addEventListener('click', () => {
      if (umschrift) {
        umschrift.abort();
        umschrift = null;
        aufnahme = '';
        aktualisieren();
        status.textContent = 'Umschrift abgebrochen.';
      } else if (sprache) {
        sprache.stop();
      } else {
        aufnahmeStarten();
      }
    });

    function aufnahmeAnbieten() {
      const medien = navigator.mediaDevices;
      if (eigen.sprache === 'aufnahme' && medien && medien.getUserMedia && window.MediaRecorder) diktat.after(aufnehmen);
      else if (!aufnahme) aufnehmen.remove();
    }

    senden.addEventListener('click', () => {
      if (senden.disabled) return;
      text.readOnly = true;
      status.textContent = 'wird gesendet';
      aktualisieren();
      let offen = true;
      function fertig(ok) {
        if (!offen) return;
        offen = false;
        status.textContent = ok === true ? 'angekommen' : 'nicht angekommen';
        if (ok === true) text.value = '';
        text.readOnly = false;
        aktualisieren();
        if (feld.open && !finger.matches) text.focus();
      }
      const {bezug, art} = auf.dataset;
      const ereignis = new CustomEvent('mn-ki-senden', {
        bubbles: true, cancelable: true, detail: {bezug, art, text: text.value, fertig}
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
""".strip()
