# Anhang

Eine kleine Büroklammer neben dem Textfeld. Dateien gehen sofort nach der
Auswahl hinaus, jede in einer eigenen Zeile mit Name, Größe, Balken und
„Entfernen“. Was scheitert, bleibt mit seinem Satz stehen.

Der Baustein kennt keine Adresse. Annahme, Zweck und Grenzen nennt die
Anwendung.

## Einbinden

`render_anhang_css()` steckt in `render_ki_knopf_css()` und `render_desk_css()`,
`render_anhang_js()` in `render_ki_knopf_js()`. Nur eine Seite ohne KI-Knopf
bindet beides selbst ein, das Skript als externe Datei. Doppelt eingebunden
zählt das erste. CSP: `script-src 'self'` und `connect-src 'self'` genügen. Das
Skript braucht einen sicheren Kontext (HTTPS oder `localhost`).

**In einem Formular:**

```python
render_anhang_html(AnhangInput(adresse="/annahme", zweck="notiz", mb=100, dateien=8))
```

| Angabe | Attribut | Bedeutung |
|---|---|---|
| `adresse` | `data-adresse` | interner Pfad der Annahme, ohne `?` und ohne `/` am Ende |
| `zweck` | `data-zweck` | Wort für die Annahme |
| `mb` | `data-mb` | Grenze je Datei (1 MB = 1024 × 1024 Byte). Ohne sie bleibt die Büroklammer verborgen; die Anwendung kann sie später setzen |
| `dateien` | `data-dateien` | Grenze je Sendung, Vorgabe 8 |

**In „Sag’s Claude“** stehen dieselben Angaben am Script-Tag und gelten für alle
Knöpfe der Seite: `data-anhang` (Adresse), `data-anhang-zweck`, `data-anhang-mb`,
`data-anhang-dateien`. Sie werden bei jedem Öffnen gelesen. Ohne `data-anhang`
oder `data-anhang-mb` bleibt der Dialog, wie er war.

## Vertrag der Annahme

| Anfrage | Inhalt |
|---|---|
| `POST <adresse>?zweck=…&id=<uuid>` | Datei als roher Körper. Kopfzeile `X-Datei-Name`: der Name, mit `encodeURIComponent` kodiert; er steht nie in der Adresse, weil Anfragezeilen in Protokollen landen |
| `DELETE <adresse>/<id>` | nach „Entfernen“. 404 gilt als erledigt |

Die Kennung erzeugt der Browser je Datei. Sie bleibt bei „Noch einmal“ gleich,
eine Wiederholung darf also keine zweite Datei anlegen. Erfolg ist 2xx mit JSON
`id`, `name`, `mime`, `bytes`. Eine Absage trägt JSON mit einem Satz im Feld
`satz`. Fehlt er, hat der Baustein für jeden Fall einen eigenen. Eine Seite statt
JSON oder eine Weiterleitung heißt „Deine Anmeldung ist abgelaufen“; ob eine tote
Leitung eine Weiterleitung war, klärt ein `GET <adresse>` ohne Angaben. Nach 409,
413 und 422 gibt es kein „Noch einmal“: Dieselbe Datei scheiterte wieder. Höchstens zwei Dateien laden zugleich, über
alle Formulare der Seite; der Rest wartet.

„Entfernen“ bricht ein laufendes Hochladen ab. Ist schon alles übertragen oder
ist der Ausgang offen, folgt ein `DELETE`.

## Schnittstelle im Browser

`mnAnhang.fuer(element)` nimmt den Baustein oder ein Element darum, etwa das
Formular. `mnAnhang.bauen()` erzeugt einen neuen Baustein, dessen
`data`-Angaben die Anwendung setzt.

| Name | Bedeutung |
|---|---|
| `ids` | Kennungen der hochgeladenen Dateien, in der Reihenfolge der Liste |
| `dateien` | dieselben Dateien als Liste von `id`, `name`, `mime`, `bytes`, etwa für einen Entwurf |
| `anzahl` | alle Zeilen, auch wartende und gescheiterte |
| `laedt` | etwas wartet, lädt oder wird geprüft |
| `fehler` | mindestens eine Datei ist nicht angekommen |
| `leeren()` | nach dem Senden: Liste leeren, hochgeladene Dateien bleiben auf dem Server |
| `sperren(ja)` | beim Senden: kein Hinzufügen, kein Entfernen, keine Nachfrage beim Verlassen |
| `verbinden(fläche)` | Dateien auf die Fläche ziehen oder dort einfügen |
| `annehmen(dateien)` | Dateien aus eigener Quelle hochladen |
| `uebernehmen(dateien)` | schon hochgeladene Dateien wieder in die Liste setzen, in der Form von `dateien` |
| `knopf`, `element` | der Knopf darf an eine andere Stelle, etwa neben das Diktat |

**Entwurf.** Die Anwendung legt `dateien` bei jedem `mn-anhang` ab und gibt die
Liste nach dem Neuladen an `uebernehmen`. Die Zeilen stehen als „fertig“ da,
zählen in `ids` und `anzahl` und lassen sich entfernen; hochgeladen wird nichts.
Das geht auch vor `data-mb`, aber nicht, solange gesperrt ist. Schon vorhandene
Kennungen fallen weg. Einträge ohne UUID, Namen oder Größe und alles über
`data-dateien` bleiben draußen, mit einem Satz dazu. `mn-anhang` kommt höchstens
einmal. Ob die Annahme eine Datei noch hat, zeigt sich erst beim Senden. Was beim
Neuladen noch lud, ist nicht im Entwurf.

`mnAnhang.zeigen(dateien, adresse)` macht aus einer Liste von `id`, `name`,
`mime`, `bytes` eine Dateiliste nur zum Öffnen: `<ul>` mit Verweisen auf
`<adresse>/<id>`, in einem neuen Tab. Ob eine Datei angezeigt oder
heruntergeladen wird, entscheidet die Annahme. Das Element setzt die Anwendung ein.

Bei jeder Änderung löst der Baustein `mn-anhang` aus (steigt auf, `detail`:
`ids`, `anzahl`, `laedt`, `fehler`). Einzelne Prozente melden sich nicht.

```js
const anhang = mnAnhang.fuer(formular)
anhang.verbinden(formular)
formular.addEventListener("mn-anhang", event => {
  senden.disabled = event.detail.laedt || event.detail.fehler
})
```

## Verhalten

- In „Sag’s Claude“ bleibt „Senden“ gesperrt, solange eine Datei lädt oder
  gescheitert ist. Ein Satz sagt, worauf es wartet. Geschlossen lädt der Dialog
  weiter. Text und Dateien leert nur `fertig(true)`.
- `mn-ki-senden` trägt die Kennungen in `detail.anhang`, ohne Büroklammer eine
  leere Liste.
- Vor dem Verlassen der Seite fragt der Browser nach, solange Dateien dastehen.
- Beim Einfügen gewinnt der Text: Legt eine Textverarbeitung ein Bild ihres
  Textes dazu, bleibt es weg. Ordner werden mit einem Satz abgewiesen.
- Lange Namen sind in der Mitte gekürzt, der ganze steht im `title`.
- Am Finger liegen 44 Pixel hohe Trefferflächen über den kleinen Knöpfen.

## Tokens

`bedien.hoehe`, `space.1`, `space.2`, `space.3`, `radius.subtle`,
`web.stroke.line`, `web.stroke.focus`, `web.touch-target`,
`color.status.error-on-surface`, `color.dark.status-error` und die Farben des Desk.
