# Blatt, Rückmeldezeile, Leerzeile

> Ein Muster für kurze Eingaben, seit 0.45.0: Knopf drücken, ein Blatt geht daran auf, „Festhalten“, das Ergebnis steht
> an seinem Ort und lässt sich zurücknehmen. Wo noch nichts steht, steht eine Zeile.

## Anatomie

```
( Notiz )  ( Telefoniert )                 Verlauf        Festgehalten. Zurück
┌───────────────────────────┐              ▒ Telefonat · Anruf wegen Garten ▒
│ Notiz          Schließen  │                Treffen   · Spaziergang am See
│ [ Was war?              ] │
│ (Treffen) (Telefonat)     │              Stationen            noch nichts
│ Status        [Festhalten]│
└───────────────────────────┘
```

## API-Contract

| Input | Felder |
|---|---|
| `BlattInput` | `kennung` (DOM-id, einmalig), `titel`, `fest="Festhalten"`, `breit=False` (26 statt 20 rem) |
| `BlattWahlInput` | `name`, `label`, `chips` (mindestens zwei `AuswahlChipInput`, höchstens einer an) |
| `RueckmeldungInput` | `platz=False` |
| `LeerzeileInput` | `titel`, `wort`, `form="karte"` oder `"aufklapper"`, `kennung=None`, `ebene=2` oder `3` |

## Blatt

```python
inhalt = (
    '<textarea class="mn-feld" name="text" rows="2" autocomplete="off" aria-label="Notiz"></textarea>'
    + render_blatt_wahl_html(
        BlattWahlInput(name="art", label="Wie", chips=(treffen, telefonat))
    )
    + '<label class="mn-blatt__reihe">Tag <input class="mn-feld" type="date" name="tag"></label>'
)
html = render_blatt_html(BlattInput(kennung="notiz", titel="Notiz"), inhalt)
```

```html
<button type="button" class="mn-knopf" data-blatt-auf="notiz" aria-haspopup="dialog">Notiz</button>
<button type="button" class="mn-knopf" data-blatt-auf="notiz" aria-haspopup="dialog"
        data-blatt-titel="Telefoniert" data-blatt-wahl="telefonat">Telefoniert</button>
```

`inhalt` ist HTML der Anwendung; sie maskiert die Werte darin. Das Blatt enthält ein Formular und steht deshalb nicht in
einem anderen. Mehrere Knöpfe dürfen dasselbe Blatt öffnen, `data-blatt-wahl` nennt den Wert eines Chips.

| Ereignis am Dialog (steigt auf) | `detail` |
|---|---|
| `mn-blatt-auf`, vor dem Öffnen | `kennung`, `auf` (der Knopf), `frisch` (anderer Knopf als zuletzt oder gerade festgehalten) |
| `mn-blatt-fest` | `kennung`, `auf`, `daten` (`FormData` samt Auswahl, leer als `""`), `fertig` |

```js
document.addEventListener('mn-blatt-auf', e => {
  const tag = e.target.querySelector('[name=tag]');
  if (tag && !tag.value) tag.value = heute;
});
document.addEventListener('mn-blatt-fest', async e => {
  e.preventDefault();
  const {daten, fertig} = e.detail;
  try {
    const zeile = await speichern(daten);
    fertig(true);
    mnRueckmeldung.zeigen(ort, 'Festgehalten.', {ergebnis: zeile, zurueck: () => zuruecknehmen(zeile)});
  } catch {
    fertig('Keine Verbindung. Bitte noch einmal versuchen.');
  }
});
```

`fertig(true)` schließt und leert, `fertig("Satz")` lässt offen und zeigt den Satz. Die Anwendung ruft es immer, auch bei
einem Fehler; bis dahin ist die Eingabe gesperrt. Ohne Empfänger bleibt die Eingabe stehen.

**Verhalten**

- Lage: linksbündig am Knopf; reicht der Platz rechts nicht, rechtsbündig. Darunter, sonst darüber, immer ganz im Fenster.
- Am Finger endet das Blatt bei 40 % der Höhe, darunter liegt die Tastatur. Die Seite rollt dafür so weit vor wie nötig.
  Reicht die Höhe nicht, im Querformat etwa, liegt das Blatt auf seinem Knopf. Längerer Inhalt rollt, Kopf und Fuß stehen.
  In sehr niedrigen Fenstern bleibt es mindestens 12 rem hoch.
- Beim Schreiben am Finger steht die Oberkante still. Schon beim Öffnen ist Platz für sechs Zeilen eingeplant, soweit
  die Höhe reicht; danach rollt der Text im Feld (`--text-hoehe` setzt das Skript). „Sag’s Claude“ macht es genauso.
- Bis `web.layout.bp-mobile` hängt es oben über die ganze Breite.
- Mit Maus und Tastatur steht der Fokus im ersten Feld (`autofocus` geht vor). Am Finger öffnet erst ein Tipp ins Feld
  die Tastatur.
- Enter hält fest. Im mehrzeiligen Feld macht Enter eine neue Zeile, dort hält Strg oder ⌘ mit Enter fest.
- Esc, „Schließen“ und ein Druck daneben schließen. Der Fokus geht zurück auf den Knopf, der Entwurf bleibt.
- Schlägt das Festhalten fehl, nachdem das Blatt geschlossen wurde, geht es mit dem Satz wieder auf.
- Ein unbekannter Name in `data-blatt-auf` oder `data-blatt-wahl` wirft einen Fehler.

„Sag’s Claude“ benutzt denselben Kern, bleibt aber rechtsbündig und rollt nicht vor. Am Mac rücken beide mit dem
wachsenden Text nach oben, damit die Knöpfe im Fenster bleiben. Ein eigener Dialog in seinem Aufbau
(`.mn-ki__feld`) liegt mit dem Attribut `data-links` wie ein Blatt.

## Rückmeldezeile

`render_rueckmeldung_html()` steht von Anfang an auf der Seite, leer und ohne Platz zu brauchen, am besten in der
Titelzeile des Abschnitts (`mn-desk-kopf`): Dort verschiebt sich beim Erscheinen nichts. An anderer Stelle hält
`platz=True` die Höhe frei.

`mnRueckmeldung.zeigen(zeile, text, {zurueck, ergebnis})` füllt sie. `zurueck` ist eine Funktion, auch mit Promise;
`false` oder ein Fehler heißt „nicht zurückgenommen“, dann bleibt der Knopf. `ergebnis` wird sechs Sekunden
hervorgehoben (`mn-hervor`), auch einzeln über `mnRueckmeldung.hervorheben(element)`. Auf der Seite gibt es immer nur ein
„Zurück“ und eine Hervorhebung, die der letzten Eingabe. `mnRueckmeldung.leeren(zeile)` räumt sie weg.

## Leerzeile

`render_leerzeile_html()` steht an der Stelle der Karte oder des Aufklappers, solange nichts darin ist: Titel links, ein
leises Wort rechts.

## Einbinden

`render_desk_css()` enthält alle Regeln, `render_blatt_css()` nur die des Blatts. Skripte kommen als eigene Datei
(`defer`): `render_blatt_js()` (in `render_ki_knopf_js()` enthalten, mit dem Skript des Auswahl-Chips) und
`render_rueckmeldung_js()`. Nichts inline.

## Verwendete Tokens

`web.layout.bp-mobile`, `web.satz.umbruch`, `web.text.caption`, `web.text.body`, `web.touch-target`, `color.light.accent`; Farben und
Maße sonst aus [Desk](desk.md), [Bedien-Bausteinen](bedien.md) und [Auswahl-Chip](auswahl_chip.md).

## Plattform-Implementierungen

- `web/blatt.py`, `web/rueckmeldung.py`, `web/leerzeile.py`; PDF und LaTeX nicht vorgesehen.
