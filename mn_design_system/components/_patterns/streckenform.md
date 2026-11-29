# Streckenform

> Die Linie einer Strecke als Server-SVG aus vorab normierten Punkten — ohne Karte, ohne
> Kacheln, ohne Lage und Massstab. Start als Punkt, Ziel als Ring.

## Anatomie

```
 ┌───────────────┐
 │      ╭──╮     │   ● Start (gefuellt)
 │  ╭───╯  │     │   ○ Ziel (Ring) — bei einer Runde liegt der Ring um den Punkt
 │  │      ╰──○  │
 │  ●            │   Norden oben (y des Rasters nach oben, im SVG gespiegelt)
 └───────────────┘
```

## API-Contract

`StreckenformInput` (Pydantic, `contracts.py`; frozen, `extra=forbid`):

| Feld | Typ | Constraint |
|---|---|---|
| `punkte` | `list[tuple[int, int]]` | 2..600 Punkte, je Koordinate `0..raster`, Reihenfolge der Strecke |
| `raster` | `int` | 10..10000, Standard 1000 = `viewBox` |
| `beschreibung` | `str` | 1..200, aria-label |

Die Normierung (Lage und Massstab entfernt, Seitenverhaeltnis erhalten) leistet der
Konsument; die Komponente bekommt nie eine Koordinate.

## Funktionen (`components/web/streckenform.py`)

| Funktion | Liefert |
|---|---|
| `render_streckenform_svg(input)` | `<svg class="mn-streckenform" viewBox="0 0 R R" role="img" aria-label=…>` mit `polyline` und zwei Marken |
| `render_streckenform_css()` | Groesse (quadratisch, hoechstens 20rem), Linie und Marken; hell und dunkel |

## Verhalten

- **Spiegelung:** ein Punkt `(x, y)` steht im SVG bei `(x, R − y)`.
- **Strich:** `vector-effect: non-scaling-stroke` — die Linie bleibt bei jeder Groesse gleich
  stark; die Marken haben eine feste Groesse im Raster.
- **Rand:** `overflow: visible` und Innenabstand — eine Marke am Rand des Rasters steht ganz.
- **Ohne Skript, ohne `style=`, ohne Adresse** ausser dem SVG-Namensraum.
- **Dunkel:** wie KPI-Karte und Schema-Skript (0.24.0): `:root[data-schema="dunkel"]` und
  `prefers-color-scheme: dark` ohne `data-schema="hell"`.

## Verwendete Tokens

- Linie: `color.light.accent` / `color.dark.accent`
- Marken: `color.light.h1` / `color.dark.text`
- Abstand: `space.3`

## Plattform-Implementierungen

- `mn_design_system/components/web/streckenform.py` — Web (diese Spec)
- PDF: nicht vorgesehen
