# Buchstabenleiste

> Schmale Spalte rechts neben einer langen Liste: ein Zeichen je vorhandenem Abschnitt, zum Springen. Seit 0.44.0.

## Anatomie

```
│ A                          A │
│   Ahorn                    B │  <- bleibt beim Rollen stehen
│   Apfel                    L │
│ B                          Z │
│   Birke                      │
```

## API-Contract

`BuchstabenleisteInput` (siehe `contracts.py`):

| Feld | Typ | Constraint |
|---|---|---|
| `eintraege` | `list[BuchstabenZiel]` | nur vorhandene Abschnitte, jedes Zeichen einmal; leer = Leiste verborgen |
| `aria_label` | `str` | Default `"Zum Buchstaben"` |

`BuchstabenZiel`: `zeichen` (1 bis 2 Zeichen, `"A"`, `"#"`), `ziel` (die `id` des Abschnitts, ohne `#`).

## Verwendung

```python
leiste = render_buchstabenleiste_html(
    BuchstabenleisteInput(eintraege=[BuchstabenZiel(zeichen="A", ziel="bei-a")])
)
html = (
    f'<div class="mn-mit-buchstaben">{leiste}<div>…<h3 id="bei-a">A</h3>…</div></div>'
)
```

`mn-mit-buchstaben` hat genau zwei Kinder: die Leiste und die Liste. Die Leiste steht im Markup vorn, damit die
Tastatur sie vor der Liste erreicht; gezeichnet wird sie rechts. Das Skript kommt als eigene Datei dazu
(`render_buchstabenleiste_js()`, `<script src="…" defer>`).

Aendert sich die Liste im Browser, etwa durch einen Filter:

```js
mnBuchstaben.setze(document.querySelector('.mn-buchstaben'), [{ zeichen: 'B', ziel: 'bei-b' }]);
```

Eine leere Liste verbirgt die Leiste.

## Verhalten

- Tippen springt sofort, Ziehen von Zeichen zu Zeichen; das Zeichen unter dem Finger ist dabei gefuellt
  (`aria-current="true"`). Die Seite rollt nicht unter dem Finger mit und bewegt sich ohne Animation.
- Nach dem Sprung liegt der Fokus auf dem Abschnitt: Tabulatortaste und Vorlesehilfe machen dort weiter. Ist das Ziel nicht
  fokussierbar (eine Ueberschrift), bekommt es `tabindex="-1"`.
- Spruenge stehen nicht im Verlauf des Browsers. „Zurueck“ fuehrt auf die vorige Seite.
- Ohne Skript sind es gewoehnliche Links auf die Abschnitte.
- Liegt ein fester Kopf ueber der Seite, gibt die Anwendung den Abschnitten `scroll-margin-top`.
- Zeichenhoehe 18 px, am Finger 24 px; in einem niedrigen Fenster ruecken die Zeichen zusammen, damit das Alphabet ganz
  zu sehen ist. Beim Drucken fehlt die Leiste.
- Hell und dunkel folgen `color-scheme`. Nichts inline (`script-src 'self'`, `style-src 'self'`).

## Verwendete Tokens

`bedien.buchstabe-hoehe`, `bedien.buchstabe-hoehe-touch`, `bedien.hoehe` (Breite), `web.text.caption`, `web.stroke.focus`,
`web.color.focus-ring`, `space.1`, `space.2`, `color.light.accent`, `color.light.surface`, `color.dark.accent`, `color.dark.surface`.

## Plattform-Implementierungen

- `mn_design_system/components/web/buchstabenleiste.py`; PDF und LaTeX nicht vorgesehen (Bedienelement).
