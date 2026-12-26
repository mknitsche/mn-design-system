# Bedien-Bausteine

> Der gemeinsame Kern fuer alles, was man anklickt (KT-1 2026-12-23). Seit 0.38.0, additiv.

## Drei Schichten

1. **Kern**: Farben, Schriften, Abstaende, Ecken (`color.*`, `web.*`, `space.*`, `radius.*`) und die Bedien-Masse (`bedien.*`). Gilt fuer jede Seite.
2. **Webseite**: je Seite eine kleine Gruppe eigener Werte — `foto.*` (mkn-fotografie.de, Alben), `unterseite.*` (potentialentfaltung.mkn-desk.com). mkn-desk.com nutzt den gemeinsamen Bedienkern und seit 0.39.0 die Maße aus `desk.*` für die [Desk-Bausteine](desk.md).
3. **Baustein**: die Klassen unten. Kein Seitenbauer schreibt eigenes Knopf-CSS.

Eine Webseite weicht ab, indem ihre Gruppe denselben CSS-Namen neu setzt: `unterseite.bedien-hoehe` (36 px, ruhige Lernseite) ueberschreibt `--bedien-hoehe` (28 px).

## API-Contract

- `render_bedien_css() -> str`, parameterlos; die Klassen setzt der Konsument selbst.
- `mn-knopf`: 28 px, 14/500, runde Ecke, Rand in 45 % der Schriftfarbe. Auf `<button>` und `<a>`.
- `mn-knopf mn-knopf--haupt`: gefuellt, hoechstens einer je Seite.
- `mn-knopf mn-knopf--still`: ruhiges Wort neben einem Knopf (Abbrechen, weitere Wege).
- `mn-weg`: Verweis ohne Rahmen, so hoch wie seine Zeile.
- `<details class="mn-aufklapper">`: Titelzeile 32 px, Winkel am Ende, dreht sich beim Oeffnen.
- `mn-meta`: graue Zeile direkt unter dem Titel, Angaben mit „ · “, hoechstens drei.
- `mn-chip`: Filterchip 28 px; gewaehlt mit `aria-pressed="true"` oder `aria-current` getoent. Als fertiger Schalter mit Skript: [Auswahl-Chip](auswahl_chip.md).
- `mn-etikett`: Angabe ohne Klick, 20 px, 12/500, Flaeche ohne Rahmen.
- `mn-feld`: `<input>`, `<select>`, `<textarea>`; 36 px, am Finger 44 px mit 16 px Schrift (darunter zoomt das iPhone).
  Seit 0.43.0:
  - Der Rand ist im Dunkeln heller als die Kartenlinie (`color.dark.text-subtle`); welches Schema gilt, sagt `color-scheme`. Der Platzhalter steht im gedaempften Ton.
  - `<select>` zeichnet Flaeche und Pfeil selbst, sonst malt Safari es grau. Eigene Regeln setzen dort `background-color`, nie `background`: das loescht den Pfeil. Mit `multiple` oder `size` bleibt es das Feld des Browsers.
  - In `<textarea>` steht eine Zeile in der Mitte. `--feld-luft` ist der Innenabstand oben und unten, auch fuer eigene Mindesthoehen.
  - `type="date"` und `type="time"` zeigen den Fokusrahmen auch in Safari.

## Finger

Gezeichnet wird klein (Knopf 32 px), getroffen wird gross: `::after` legt `web.touch-target` (44 px) unsichtbar darueber. Stehen zwei Wege untereinander, braucht ihr Abstand Platz fuer beide Flaechen, sonst gewinnt der untere. Der Aufklapper ist am Finger 44 px hoch, weil die ganze Zeile das Ziel ist.

## Verwendete Tokens

`bedien.*`, `web.text.ui`, `web.leading.ui`, `web.stroke.*`, `web.touch-target`, `space.1`, `space.2`, `color.light.accent`, `color.light.h2`, `color.light.text-muted`, `color.light.surface`, `color.dark.text-subtle`, `color.status.text-muted-on-surface`.
