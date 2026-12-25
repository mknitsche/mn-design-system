# Desk

Ein Kreis beantwortet „Was habe ich heute oder diese Woche geschafft?“.
Eine Linie zeigt den Weg zu einem Ziel. Jede Zahl braucht eine Aussage.
Ein Kästchen steht für eine Woche, von links nach rechts in zeitlicher Folge.
Grün bedeutet fertig, Indigo markiert den aktuellen Schritt, offene Marken stehen aus.

Die Anwendung liefert den Stand, fertige Sätze, Reihenfolge und Einheiten.
Die Renderer berechnen nur die Geometrie. Verträge in `contracts.py` sind
unveränderlich und nehmen ausschließlich Daten an. Es gibt keinen HTML-Einschub.

## Einbinden

Die Funktionen kommen aus `mn_design_system.components.web`, die Modelle aus
`mn_design_system.components._patterns.contracts`. Jeder HTML-Renderer hat die
Signatur `render_<name>_html(input: …, *, inline_css: bool = False) -> str`.

Nach `tokens.css` einmal `render_desk_css() -> str` einbinden. Es enthält
`render_bedien_css()` und die Regeln für den KI-Knopf. Für den Knopf allein
genügt `render_ki_knopf_css() -> str`. Beide liefern das CSS ohne HTML-Tags.
Das Schema folgt `data-schema="hell"` oder `data-schema="dunkel"` auf
`<html>`, sonst der Systemeinstellung. Die Darstellung braucht keine Bewegung.

```python
from pathlib import Path
from mn_design_system.components._patterns.contracts import (
    KarteInput,
    ListeInput,
    Listenzeile,
)
from mn_design_system.components.web import (
    render_desk_css,
    render_karte_html,
    render_ki_knopf_js,
)

Path("desk.css").write_text(render_desk_css(), encoding="utf-8")
Path("ki.js").write_text(render_ki_knopf_js(), encoding="utf-8")
zeile = Listenzeile(
    titel="Umschlag", nebenzeile="Farbprobe", datum="Heute", bezug="blatt"
)
liste = ListeInput(zeilen=(zeile,))
karte = render_karte_html(
    KarteInput(titel="Entwürfe", bezug="entwuerfe", inhalt=(liste,))
)
```

```html
<link rel="stylesheet" href="desk.css">
<script src="ki.js" defer></script>
```

Bei strenger CSP bleibt `inline_css=False`. Bei einer Nonce-Vorgabe trägt das
externe Skript die Nonce der Seite. Das Skript benötigt keine Inline-Handler.

## Welche Form passt?

| Renderer | Vertrag und Verwendung |
|---|---|
| `render_kreis_html` | `KreisInput(n, m, teile=(), groesse="gross", label="Heute geschafft")`. Ohne Teile ein durchgehender Bogen. Sonst je Teil `fertig`, `dran` oder `offen` in Leserichtung ab zwölf Uhr. Anzahl und fertige Teile müssen zu m und n passen. Für diese Woche das Label anpassen. Größen `gross`, `mittel`, `klein`. |
| `render_ziellinie_html` | `ZiellinieInput(start, heute, ziel, etappen=(), einheit=None)`. Zahlen auf einer gemeinsamen Skala. Etappen streng aufsteigend oder absteigend zwischen Start und Ziel. Heute darf auf einer Marke liegen. Durchgezogen bis heute, danach gestrichelt. Die Legende nennt alle Werte. |
| `render_etappenlinie_html` | `EtappenlinieInput(etappen, klein=False)` für mindestens zwei benannte Schritte ohne Zahlenabstand. Jedes Element ist eine `Etappe(titel, stand, nebenzeile=None)` mit `fertig`, `jetzt` oder `offen`. Auch die kleine Form behält ihre Beschriftung. |
| `render_wochenkaestchen_html` | `WochenkaestchenInput(wochen, label)` für eine Folge von Wahrheitswerten. Gefüllt bedeutet Eintrag vorhanden, leer bedeutet kein Eintrag. Das Label benennt die Tätigkeit. |
| `render_buehne_html` | `BuehneInput(bild, titel, alt="", text=None, kreis=None, schritte=(), bezug=None)` für den Tagesauftakt. Bild als relativer oder interner Pfad. Leerer Alternativtext nur bei dekorativen Bildern. |
| `render_karte_html` | `KarteInput(titel, nebenzeile=None, inhalt=(), bezug=None)`. Inhalt als Folge von Kreisen, Ziel- oder Etappenlinien, Wochenkästchen, Listen und Schritten. Mehrere Karten in `.mn-kartenraster` ordnen sich nach dem verfügbaren Platz. |
| `render_liste_html` | `ListeInput(zeilen)` aus `Listenzeile(titel, nebenzeile=None, datum=None, knopf=None, bezug=None)`. Rechts Datum oder Knopf. Ab acht Zeilen bleiben sieben sichtbar. „Alle zeigen“ und „Weniger zeigen“ funktionieren ohne Skript. |
| `render_anzeige_html` | `AnzeigeInput(zahl, satz, titel=None, bezug=None)`. Zahl als fertig formatierter Text. Der Satz erklärt, was sie bedeutet. In `.mn-anzeigen` stehen bis zu vier Anzeigen nebeneinander, am Telefon zwei. |
| `render_schritt_html` | `SchrittInput(titel, warum, knoepfe=(), knoepfe_oben=False, klein=False, bezug=None)`. Für die aktuelle Aufgabe die große Form mit „Warum jetzt?“, für weitere Aufgaben die kleine. Mit `knoepfe_oben=True` folgen die Aktionen direkt auf den Titel. |
| `render_ki_knopf_html` | `KiKnopfInput(bezug, art, kontext=None, klein=False)`. Für eine Seite etwa `art="seite"`. Die kleine Variante zeigt das Symbol und behält den zugänglichen Namen. |

Die Modellargumente werden mit Schlüsselwort übergeben. Ein
`DeskKnopf(label, aktion, form="normal")` trägt `data-aktion`. Die Anwendung
belegt ihn. Formen sind `normal`, `haupt` und `still`. Höchstens eine
Hauptaktion je Seite. Am Telefon liegen mindestens 44 Pixel hohe
Trefferflächen über den kleinen Knöpfen. Beim freien Platzieren genug
Abstand für die Trefferfläche lassen.

## Rückmeldung

Mit `bezug` erzeugen Karte, Zeile, Bühne, Anzeige und Schritt den Knopf
automatisch. Die Werte für `data-art` sind `karte`, `zeile`, `buehne`,
`anzeige` und `schritt`. Der Bezug identifiziert den jeweiligen Gegenstand
in der Anwendung. Der sichtbare Kontext hilft, ihn wiederzuerkennen.

`render_ki_knopf_js() -> str` öffnet einen nativen Dialog beim Knopf, bis
`web.layout.bp-mobile` ein Blatt am oberen Rand. Mit Maus und Tastatur beginnt
der Fokus im Textfeld. Am Finger bleibt das Feld in den oberen 40 % des
Bildschirms, und die Bildschirmtastatur kommt erst beim Tippen ins Feld, damit
sich nichts verschiebt. Tab bewegt sich im Dialog, Escape schließt und gibt den Fokus
zurück. Auch beim Schließen bleibt der Entwurf erhalten. Kurzantworten ergänzen
den Text. Die Gerätetastatur kann diktieren. Bei Unterstützung für lokale
Spracherkennung erscheint zusätzlich „Diktieren“. Das Skript fordert nur
lokale Erkennung an. Ohne verfügbares Sprachpaket bleibt die Tastatureingabe.

**Aufnahme auf Wunsch der Anwendung.** Mit `data-sprache="aufnahme"` am
Script-Tag kommt „Aufnehmen“ dazu; ohne die Angabe ändert sich nichts. Die
Angabe wird bei jedem Öffnen gelesen, die Anwendung kann sie also auch nach dem
Laden setzen. `data-aufnahme-sekunden` nennt die längste Aufnahme (Vorgabe 600),
`data-sprach-hinweis` sagt beim Aufnehmen, wohin die Sprache geht. Das Feld
bleibt durchgehend beschreibbar, und getippter Text lässt sich jederzeit
senden. Ein Tipp neben den Dialog schließt ihn beim Aufnehmen nicht;
„Schließen“ und Escape beenden die Aufnahme wie „Beenden“. Solange eine
Aufnahme läuft, umgeschrieben wird oder noch ohne ganzen Text daliegt, trägt der
Dialog `data-aufnahme` (`laeuft`, `umschrift`, `behalten`).

**Eine Aufnahme geht nicht verloren.** Sie steht nur im Speicher der Seite und
bleibt dort, bis ihr Text da ist oder jemand „Verwerfen“ wählt. Nach einem
Ausfall oder „Abbrechen“ steht dort „Noch einmal umschreiben“; vor dem Verlassen
der Seite fragt der Browser nach. Endet die Aufnahme ohne Zutun (Anruf,
Sperrbildschirm, Rekorderfehler), wird umgeschrieben, was da ist, mit einem
Hinweis auf die mögliche Lücke. Bis zum Ende der Umschrift bleibt der Bildschirm
an.

Der Baustein selbst schreibt nichts um und verschickt nichts. Er löst am
Auslöser `mn-ki-umschrift` aus (`detail`: `bezug`, `art`, `aufnahme` als Blob,
`signal`, `fertig(text, hinweis, unvollstaendig)`). Der Text kommt ans Ende des
Feldes, der Hinweis in die Statuszeile. Ohne Text oder mit
`unvollstaendig = true` bleibt die Aufnahme liegen; der Text des nächsten
Versuchs ersetzt dann den halben. `signal` bricht ab, wenn jemand nicht warten
will.

```js
document.addEventListener("mn-ki-umschrift", async event => {
  event.preventDefault()
  const { aufnahme, signal, fertig } = event.detail
  try {
    fertig(await umschreiben(aufnahme, signal))
  } catch {
    fertig("", "Die Umschrift ist ausgefallen.")
  }
})
```

**Dateien auf Wunsch der Anwendung.** Mit `data-anhang`, `data-anhang-zweck` und
`data-anhang-mb` am Script-Tag kommt eine Büroklammer dazu. „Senden“ geht erst,
wenn alle Dateien hochgeladen sind; `detail.anhang` nennt ihre Kennungen. Näheres in
[Anhang](anhang.md).

„Senden“ oder Strg-/Cmd-Eingabe löst am Auslöser das aufsteigende und
abbrechbare Ereignis `mn-ki-senden` aus. Die Anwendung übernimmt es synchron
mit `preventDefault()` und ruft nach Abschluss genau einmal `fertig` auf.
Beispiel für das externe Skript der Anwendung mit eigener Funktion `übergeben`.

```js
document.addEventListener("mn-ki-senden", async event => {
  event.preventDefault()
  const { bezug, art, text, anhang, fertig } = event.detail
  try {
    fertig(await übergeben({ bezug, art, text, anhang }))
  } catch {
    fertig(false)
  }
})
```

Bis zur Bestätigung steht „wird gesendet“ im Statusfeld und ein zweiter
Versuch ist gesperrt. Nur `fertig(true)` leert Text und Dateien und meldet
„angekommen“. Bei `fertig(false)` oder ohne Empfänger bleibt der Text mit
„nicht angekommen“ für den nächsten Versuch stehen. Die Anwendung behandelt
auch Zeitüberschreitungen. Der Baustein selbst versendet nichts.

## Schrift und Maße

Mit `mn-ohne-versalien` am umgebenden Element, etwa an `<main>`, bleiben
Kachel-Kicker, Kennung, Etikett und „Neu“ der Dateizeile, KPI-Beschriftung,
Masthead-Ausgabe und Profilmenütitel in der gelieferten Schreibweise.
Ohne die Klasse bleibt die Großschreibung erhalten.

Die Gruppe `desk.*` enthält nur Kreisgrößen und Strich, Linie und Marken,
Wochenkante und Abstand, Bildspalte und mobile Bildhöhe sowie die Mindestbreite
des Kartenrasters. Die übrigen Werte kommen aus `web.*`, `bedien.*`,
`space.*`, `color.*` und `radius.*`.
