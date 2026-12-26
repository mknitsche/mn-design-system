# Auswahl-Chip

> Kleiner Filterschalter, an oder aus. Seit 0.44.0; gezeichnet wie der Filterchip `mn-chip` aus [bedien](bedien.md).

## Anatomie

```
( Offen )  [ Wichtig ]  ( Mit Datum )
  aus        an: getoente Flaeche in Akzentfarbe, ohne Rand
```

## API-Contract

`AuswahlChipInput` (siehe `contracts.py`):

| Feld | Typ | Constraint |
|---|---|---|
| `label` | `str` | min_length=1, sichtbarer Text; zu lang wird er gekuerzt, nie umbrochen |
| `wert` | `str` | min_length=1, Kennung fuer die Anwendung (`data-wert`) |
| `an` | `bool` | Default False, Zustand beim Laden |

## Verwendung

```python
css = render_bedien_css() + render_auswahl_chip_css()  # in dieser Reihenfolge
chip = render_auswahl_chip_html(AuswahlChipInput(label="Wichtig", wert="wichtig"))
html = f'<div role="group" aria-label="Filter">{chip}…</div>'
```

```js
document.addEventListener('mn-auswahl', (e) => filtere(e.detail.wert, e.detail.an));
```

Das Skript kommt als eigene Datei dazu (`render_auswahl_chip_js()`, `<script src="…" defer>`).

## Verhalten

- `<button type="button" class="mn-chip mn-auswahl" data-wert="…" aria-pressed="true|false">`. Der Zustand steht nur in
  `aria-pressed`; die Anwendung darf ihn selbst setzen.
- Klick, Eingabe- und Leertaste schalten um, dann meldet der Chip `mn-auswahl` mit `detail = {wert, an}` (steigt auf).
- Soll immer genau einer an sein, setzt die Anwendung in ihrer Antwort auf das Ereignis die uebrigen auf `false` und den
  gewaehlten auf `true`.
- 28 px hoch, am Finger 32 px; getroffen wird er dort auf 44 px.
- Hell und dunkel folgen `color-scheme`; bei erzwungenen Farben (Kontrastmodus) bleibt „an“ gefuellt.
- Nichts inline (`script-src 'self'`, `style-src 'self'`).

## Verwendete Tokens

`color.light.accent`, `color.light.text`, `color.light.text-muted`, `web.color.separator`, `color.dark.accent`, `color.dark.text`,
`color.dark.text-muted`, `color.dark.text-subtle`; Masse aus [bedien](bedien.md).

## Plattform-Implementierungen

- `mn_design_system/components/web/auswahl_chip.py`; PDF und LaTeX nicht vorgesehen (Bedienelement).
