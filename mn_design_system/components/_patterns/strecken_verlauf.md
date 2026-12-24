# Strecken-Verlauf

> Diagramm ueber eine Strecke (waagerechte Achse in km statt einer Zeit) — auf Apache
> ECharts, mit derselben Figur, demselben Loader und demselben CSS wie der Verlauf-Chart.
> Eine Pause erscheint nicht als Strecke; ein fehlender Wert ist eine Luecke.

## Anatomie

```
 min/km                                          ── Tempo
 4:30 ┤                                            (Werteachse umgekehrt:
 5:00 ┤   ╭──╮        ╭───╮                         schneller steht oben)
 5:30 ┤───╯  ╰──╮     │   ╰───
 6:00 ┤         ╰──   ┆← Luecke (kein Wert, z. B. Pause)
      └──┬────┬────┬────┬────┬── km
         1    2    3    4    5
 Tempo — über die Strecke in km
```

## API-Contract

`StreckenVerlaufInput` (Pydantic, `contracts.py`; frozen, `extra=forbid`):

| Feld | Typ | Constraint |
|---|---|---|
| `titel` | `str` | 1..80 |
| `einheit` | `str` | 0..16, Einheit der Werteachse |
| `reihen` | `list[StreckenReihe]` | 1..2, dieselbe Werteachse |
| `invertiert` | `bool` | Werteachse umgekehrt (Tempo in min/km: weniger ist schneller) |
| `wertformat` | `"zahl" \| "min_sek"` | `min_sek`: Wert in Sekunden, angezeigt als `5:30` |
| `dezimalstellen` | `int` | 0..3 (nur `zahl`) |
| `bis_km` | `float \| None` | Ende der Streckenachse (> 0); kein Punkt dahinter. Ohne Angabe der letzte Punkt, ohne Punkte 1 km |
| `hoehe` | `Literal[180, 220, 260, 320, 400, 600]` | CSS-Klasse je Stufe, nie `style=` |
| `beschreibung` | `str \| None` | aria-label; Default `beschreibung_text()` (Titel, Einheit, Laenge) |

`StreckenReihe`: `label` (1..40), `punkte` (hoechstens 5.000, nach `x` aufsteigend, darf leer
sein), `art` (`messung` | `gleitend` = gestrichelt). `StreckenPunkt`: `x` (km ab Beginn, >= 0,
endlich), `wert` (endlich oder `None` = Luecke).

## Funktionen (`components/web/strecken_verlauf.py`)

| Funktion | Liefert |
|---|---|
| `strecken_verlauf_option(input)` | ECharts-Option als reines JSON — keine Farbe, keine Funktion |
| `render_strecken_verlauf_html(input, kennung=…)` | `<figure data-achse="strecke" data-wertformat=…>` mit Flaeche, Datenblock `<kennung>-daten`, Textlegende |

Loader und CSS sind die des Verlauf-Charts: `render_verlauf_chart_js()` erkennt die Figur an
`data-achse="strecke"` und setzt dort die Beschriftung der Streckenachse (deutsche Zahl), den
Tooltip (erste Zeile „1,25 km“, eine Luecke ohne Zeile), das Wertformat und die Farbe der
Streckenachse aus dem Theme. `render_verlauf_chart_css()` traegt Layout und Hoehenstufen.

## Einbindung beim Konsumenten

Wie beim Verlauf-Chart (siehe `verlauf_chart.md`): Bibliothek und Loader als eigene Dateien,
`defer`, Bibliothek zuerst, unter Nonce-CSP mit Nonce; das CSS im Seiten-CSS. Eine
server-gerenderte Tabelle unter dem Diagramm bleibt ohne JavaScript die Darstellung.

## Verhalten

- **Luecke:** `wert=None` steht in der Option als `null`, `connectNulls` ist aus — die Linie
  bricht ab und beginnt dahinter neu. Eine Luecke ist nie eine Null.
- **Ohne Werte:** (keine Punkte oder nur Luecken) Achse plus Hinweis „keine Werte“, kein Zoom.
- **Umgekehrte Achse:** `invertiert=True` setzt `inverse` auf der Werteachse; die Einheit
  steht trotzdem oben.
- **Zoom (0.40.0):** kein Schieberegler; zwei Finger oder Strg und Mausrad, Doppeltipp
  setzt zurueck. Keine Legende im Bild.
- **Zahlen:** deutsch (`Intl`) durch den Loader; `min_sek` rundet auf ganze Sekunden.
- **Barrierefreiheit:** `role="img"` mit `aria-label`, Legende als Text, Achsentext mit
  AA-Kontrast, `prefers-reduced-motion` schaltet die Animation ab.

## Verwendete Tokens

Dieselben wie der Verlauf-Chart (Theme `echarts_theme`): Reihen `color.diagram.*.base`, Text
und Achsen `color.{light,dark}.text-muted`, Linie der Streckenachse `color.{light,dark}.border`.

## Plattform-Implementierungen

- `mn_design_system/components/web/strecken_verlauf.py` — Web (diese Spec)
- PDF: nicht vorgesehen
