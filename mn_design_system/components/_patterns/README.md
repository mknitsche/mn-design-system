# Pattern-Specs (Schicht 3 — renderer-agnostisch)

Pro Komponente eine Markdown-Spec (menschen-lesbar) plus Pydantic-Modelle in
`contracts.py` (maschinen-lesbar).

## Warum Pattern-First?

PDF und Web können dasselbe Pattern verwenden. Welche Umsetzung zuerst
entsteht, richtet sich nach dem Bedarf der Anwendung.

**Loesung:** jede Komponente ist erst ein _Pattern_ (was ist sie, was sind ihre
Inputs, wie verhaelt sie sich). Pro Renderer-Sprache wird das Pattern dann
implementiert. Pydantic-Contracts erzwingen API-Konsistenz zwischen
Implementierungen.

## Beispiele

| Pattern | Spec | Pydantic-Input | Beispiel |
|---|---|---|---|
| Sparkline | `sparkline.md` | `SparklineInput` | `pdf/sparkline.py` |
| Wetter-Strip | `wetter_strip.md` | `WetterStripInput`, `WetterDay` | `pdf/wetter_strip.py` |
| KPI-Card | `kpi_card.md` | `KpiCardInput`, `KpiTrendDirection`, `KpiWertung` | `pdf/kpi_card.py` |
| Zeitraum-Leiste | `zeitraum_leiste.md` | `ZeitraumLeisteInput`, `ZeitraumOption` | — (nur Web: `web/zeitraum_leiste.py`) |
| Verlauf-Chart | `verlauf_chart.md` | `VerlaufChartInput`, `VerlaufReihe`, `VerlaufPunkt`, `VerlaufMarkierung` | — (nur Web: `web/verlauf_chart.py`) |
| Strecken-Verlauf (0.26.0) | `strecken_verlauf.md` | `StreckenVerlaufInput`, `StreckenReihe`, `StreckenPunkt` | — (nur Web: `web/strecken_verlauf.py`) |
| Desk (0.39.0) | `desk.md` | `KreisInput`, `ZiellinieInput`, `EtappenlinieInput`, `WochenkaestchenInput`, `BuehneInput`, `KarteInput`, `ListeInput`, `AnzeigeInput`, `SchrittInput`, `KiKnopfInput` | `web/desk.py`, `web/ki_knopf.py` |
| Anhang (0.42.0) | `anhang.md` | `AnhangInput` | — (nur Web: `web/anhang.py`) |
| Bedien-Bausteine (0.38.0) | `bedien.md` | — (nur CSS-Klassen) | — (nur Web: `web/bedien.py`) |
| Buchstabenleiste (0.44.0) | `buchstabenleiste.md` | `BuchstabenleisteInput`, `BuchstabenZiel` | — (nur Web: `web/buchstabenleiste.py`) |
| Auswahl-Chip (0.44.0) | `auswahl_chip.md` | `AuswahlChipInput` | — (nur Web: `web/auswahl_chip.py`) |
| Blatt, Rückmeldezeile, Leerzeile (0.45.0) | `blatt.md` | `BlattInput`, `BlattWahlInput`, `RueckmeldungInput`, `LeerzeileInput` | — (nur Web: `web/blatt.py`, `web/rueckmeldung.py`, `web/leerzeile.py`) |
| Streckenform (0.26.0) | `streckenform.md` | `StreckenformInput` | — (nur Web: `web/streckenform.py`) |

## Workflow fuer neue Patterns

1. Markdown-Spec schreiben (`<pattern>.md`): Anatomie, API, Tokens, Varianten, Verhalten
2. Pydantic-Modell ergaenzen (`contracts.py`)
3. Mindestens eine Renderer-Implementierung in `web/` oder `pdf/`
4. TDD-Tests gegen Pattern-Spec (`tests/components/<renderer>/test_<pattern>.py`)
5. Diese README und vorhandene Renderer-Dokumentation aktualisieren
6. SemVer-Bump + Tag

## Renderer-Implementierungen

- `pdf/` — ReportLab (Welle B v0.2.0)
- `web/` — HTML/CSS, SVG und ECharts
- `latex/` — LaTeX/TikZ (geplant, wenn Paper-Workflow startet)

Jede Renderer-Implementierung **muss** das zugehoerige Pydantic-Modell als Input
akzeptieren. So sind APIs cross-renderer konsistent.

## Bezug

Pattern-First-Architektur ist Antwort auf Gemini-Review (v1.0 -> v1.1, Befund 1):
"Vermischung Design-System ↔ Implementierungs-Bibliothek". Specs in `claudeAI/docs/superpowers/specs/2026-04-29-mn-design-system-v3-konsolidierung-design.md`.
