"""Rückmeldezeile (0.45.0): was gerade geschah, an seinem Ort, mit „Zurück“. Skript extern einbinden."""

from mn_design_system.components._patterns.contracts import RueckmeldungInput


def render_rueckmeldung_html(input: RueckmeldungInput | None = None) -> str:
    """Leere Zeile, vom Skript gefüllt. Sie steht von Anfang an da, damit die Vorlesehilfe die Änderung ansagt.

    Leer nimmt sie keinen Platz ein. Mit `platz` bleibt ihre Höhe frei, dann verschiebt sich beim Erscheinen nichts.
    """
    platz = " mn-rueckmeldung--platz" if input and input.platz else ""
    return f'<div class="mn-desk mn-rueckmeldung{platz}" tabindex="-1" data-leer><span role="status"></span></div>'


_JS = """
(() => {
  if (window.mnRueckmeldung) return;
  const uhren = new WeakMap();

  function hervorheben(ergebnis) {
    clearTimeout(uhren.get(ergebnis));
    document.querySelectorAll('.mn-hervor').forEach(altes => altes.classList.remove('mn-hervor'));
    ergebnis.classList.add('mn-hervor');
    uhren.set(ergebnis, setTimeout(() => ergebnis.classList.remove('mn-hervor'), 6000));
  }

  function setzen(zeile, text, knopf) {
    const hatte = zeile.contains(document.activeElement);
    // Es gilt immer nur die letzte Eingabe: Eine ältere Zeile mit ihrem „Zurück“ verschwindet.
    document.querySelectorAll('.mn-rueckmeldung').forEach(andere => {
      if (andere !== zeile) leeren(andere);
    });
    zeile.querySelectorAll('button').forEach(alt => { if (alt !== knopf) alt.remove(); });
    zeile.querySelector('[role=status]').textContent = text;
    if (knopf && knopf.parentNode !== zeile) zeile.append(knopf);
    zeile.toggleAttribute('data-leer', !text);
    if (hatte && !zeile.contains(document.activeElement)) zeile.focus({preventScroll: true});
  }
  function leeren(zeile) {
    zeile.querySelector('[role=status]').textContent = '';
    zeile.querySelectorAll('button').forEach(knopf => knopf.remove());
    zeile.setAttribute('data-leer', '');
  }

  function zeigen(zeile, text, {zurueck = null, ergebnis = null} = {}) {
    if (!zeile?.matches?.('.mn-rueckmeldung')) throw new Error('mnRueckmeldung.zeigen braucht eine .mn-rueckmeldung.');
    let knopf = null;
    if (zurueck) {
      knopf = document.createElement('button');
      knopf.type = 'button';
      knopf.className = 'mn-knopf mn-knopf--still';
      knopf.textContent = 'Zurück';
      knopf.title = 'Letzte Eingabe zurücknehmen';
      let laeuft = false;
      knopf.addEventListener('click', async () => {
        if (laeuft) return;
        laeuft = true;
        knopf.setAttribute('aria-disabled', 'true');
        let ok = false;
        try {
          ok = await zurueck() !== false;
        } catch (fehler) {
          // Der Satz sagt es dem Menschen, die Konsole sagt, warum.
          console.error(fehler);
        }
        laeuft = false;
        knopf.removeAttribute('aria-disabled');
        // Ein Fehlschlag steht immer da, ein Gelingen nur, solange nichts Neueres in der Zeile steht.
        if (!ok) setzen(zeile, 'Ließ sich nicht zurücknehmen. Bitte noch einmal versuchen.', knopf);
        else if (knopf.parentNode === zeile) setzen(zeile, 'Steht wieder wie vorher.', null);
      });
    }
    setzen(zeile, text, knopf);
    if (ergebnis) hervorheben(ergebnis);
  }
  window.mnRueckmeldung = {zeigen, hervorheben, leeren};
})();
"""


def render_rueckmeldung_js() -> str:
    """Skript als eigene Datei (`defer`): `mnRueckmeldung.zeigen(zeile, text, {zurueck, ergebnis})`.

    `zurueck` ist eine Funktion, auch eine mit Promise; `false` oder ein Fehler heißt „nicht zurückgenommen“.
    `ergebnis` ist das neue Element und wird sechs Sekunden hervorgehoben.
    """
    return _JS
