# MN PKA Design-System — "Radical Clarity"

> Eine einheitliche visuelle Grammatik für alle Outputs des Personal Knowledge Assistant.

## Was ist das

Ein **token-basiertes Design-System** für Multi-Plattform-Outputs:

- **Briefings, Reports, KI-News** (PDF via ReportLab)
- **Wissenschaftliche Paper** (LaTeX)
- **Web-App, Fotoseite und Alben** (HTML/CSS)
- **PickPix** (SwiftUI)
- **Newsletter, private Texte**

Die gemeinsamen Werte stehen in `tokens/`.

## Schnellstart

```bash
git clone https://github.com/mknitsche/mn-design-system.git
cd mn-design-system
npm install
npm run build
```

Generiert:

- `dist/css/tokens.css` — CSS Custom Properties (Web)
- `mn_design_system/tokens.py` — Python-Dict (ReportLab)
- `dist/json/tokens.json` — flach, dotted keys
- `mn_design_system/latex/mn-design.sty` — das LaTeX-Paket (Farben, `\mnToken`, Schriften per Pfad), im Wheel
- `Sources/MKNDesignTokens/MKNTokens.swift` — Swift-Werte für native Apps

## Architektur

Vier Schichten:

```
SCHICHT 4 — Anwendungen (Briefing, Web-App, Foto-Homepage, Paper, ...)
SCHICHT 3 — Komponenten (Brand-Header, KPI-Karte, Wetter-Strip, ...)
SCHICHT 2 — Typography + Symbole (Geist, Source Serif, JetBrains Mono, STIX, Phosphor)
SCHICHT 1 — Tokens (Color, Type, Spacing, Radii, Strokes — SSoT)
```

Details: **`ARCHITECTURE.md`** · Spec im claudeAI-Repo: `docs/superpowers/specs/_archiv/2026-04-29-mn-design-system-v3-konsolidierung-design.md`.

## Stack

**Default Stack A** — KT-1's Wahl 2026-04-29:
- Body: **Geist** (Vercel · OFL 1.1)
- Italic Editorial: **Source Serif 4 Italic** (Adobe · OFL 1.1)
- Italic UI: **Geist Medium Italic** (kein Sans/Serif-Bruch in Tabellen/Status; bis 0.14.2 Geist Medium aufrecht)
- Kursiv im Fliesstext (`<i>`): **Geist Italic** — Geist ist als Familie angemeldet, `<b>`/`<i>` greifen ohne Zutun
- Mono: **JetBrains Mono** (OFL 1.1)
- Math: **STIX Two Math** 2.13 (OFL 1.1)
- Symbole: **Phosphor Icons** (MIT)

### Schnitt- und Web-Tokens (seit 0.16.0)

Schnittnamen und Web-Rueckfallketten kommen aus dem Design-System, nicht aus Tabellen
der Konsumenten:

| Token | Wert | Verwendung |
|---|---|---|
| `font.family.sans-bold`, `sans-medium`, `sans-light` | Geist-Bold, Geist-Medium, Geist-Light | PDF: Schnitt direkt waehlen, z. B. `font_family("sans-bold")` |
| `font.family.mono-bold` | JetBrainsMono-Bold | PDF: Fettschnitt der Mono |
| `font.family.italic-editorial-bold` | SourceSerif4-BoldItalic | PDF: der Schnitt, den `<b>` in der Zitat-Kursive ergibt |
| `web.text.display`, `web.leading.display` | 40px, 1.1 | Web: Hero-Titel; mobil der Desktop-Wert von `web.text.h1` (33px) |
| `web.font.mono` | JetBrains Mono | Web-Mono; keine Web-Datei im Paket (lokal installiert oder Rueckfallkette) |
| `web.font.lesen` | Literata | Web: Leseschrift fuer lange Texte (Buecher), Ueberschriften eingeschlossen |
| `web.font.stack.sans`, `serif-editorial`, `lesen`, `mono` | Rueckfallketten | Web: `css_font_stack(art)` setzt die Familie in Anfuehrungszeichen davor |

```python
from mn_design_system.components.web import css_font_stack

css_font_stack("mono")  # '"JetBrains Mono", ui-monospace, "SF Mono", Menlo, monospace'
```

Setzt ein Paragraph `font_family("italic-editorial")` als Grundschrift, ergibt `<b>` den
fett-kursiven Schnitt (`SourceSerif4-BoldItalic`).

Die öffentlichen Tokens `stack.active`, `stack.available.A` und `stack.size_factor.A` ruhen.
Es gibt genau einen Stack (A). Der Alternativ-Stack D (Source Sans 3) und die ungenutzten Familien
Inter und Noto Sans entfielen in 0.19.1; die Dateien liegen in der Git-Historie (Tag `v0.19.0`).

## Token-Validierung (CI)

`npm run validate` prüft:

1. WCAG-AA-Kontraste für alle Body/Header-Farben (Light + Dark)
2. Color-Token Hex-Format
3. Required-Tokens vorhanden

Die GitHub Action `.github/workflows/validate-tokens.yml` läuft auf jeden Pull Request und jeden Push auf
`main`. Sie prüft außerdem, dass alle fünf erzeugten Ausgaben zu `tokens/` passen.

## Silbentrennung

`font.hyphenation.enabled` (Standard `true`) ist eine Vorgabe. Jeder Renderer
entscheidet selbst über die Trennung. Die Web-KPI-Karte setzt `hyphens: auto`
direkt. Für deutsche Trennung braucht der Browser die passende Sprachangabe
und ein Wörterbuch. LaTeX stellt den Wert über `\mnToken{font.hyphenation.enabled}`
bereit. Die Vorlage richtet die Sprache etwa mit `\usepackage[ngerman]{babel}` ein.
Auch bei ReportLab muss die Anwendung die Trennung selbst einrichten.

## Rechte

> **In short (English):** This repository is public so that it can be **read and
> used** — not so that it can be changed. It is not open source: the licence
> withholds the right to modify or redistribute. Bug reports are welcome; pull
> requests are not accepted. Bundled fonts keep their own (open) licences. The
> MKN logos in `mn_design_system/logos/` are © Matthias Nitsche, all rights
> reserved, and not covered by the licence.

Dieses Repository ist **oeffentlich lesbar, aber nicht offen zur Mitarbeit**.
Das ist eine bewusste Unterscheidung:

| | |
|---|---|
| **Lesen** | erlaubt — dafuer ist es oeffentlich |
| **Nutzen** | fuer nicht-kommerzielle Zwecke; PolyForm Strict deckt kommerzielle Nutzung durch Dritte NICHT (fragen kostet nichts) |
| **Weitergeben** | nicht erlaubt — auch nicht unveraendert. Ein **Verweis auf dieses Repository** ist der richtige Weg; es als Submodul, Vendor-Kopie oder Spiegel in ein eigenes veroeffentlichtes Projekt aufzunehmen, ist es nicht |
| **Veraendern** | nur durch den Rechteinhaber |
| **Beitraege** | Issues ja, Pull Requests nein (siehe `CONTRIBUTING.md`) |

Gestaltung ist hier kein Sammelergebnis. Farbe, Typografie, Rhythmus und Ton
sind Entscheidungen einer Person und bleiben es — deshalb ist dies
**source-available**, nicht Open Source. Jede OSI-Lizenz (MIT, Apache, GPL)
raeumt ausdruecklich das Recht zur Veraenderung ein; genau das ist hier nicht
gewollt.

- **Design-System (Tokens, Komponenten, Doku, Build-Skripte)**:
  PolyForm Strict 1.0.0 — siehe `LICENSE`
- **Schriften**: SIL OFL 1.1 (Geist, Source Serif 4, Literata, JetBrains Mono, Noto Sans Symbols 2,
  STIX Two Text und STIX Two Math; Ausnahme: Phosphor unter MIT) — **behalten ihre eigenen, offenen Lizenzen**; `LICENSE`
  schraenkt sie nicht ein. Der Lizenztext jeder Familie liegt neben den Schriftdateien
  (`mn_design_system/fonts/<familie>/OFL.txt`)
- **Symbole**: MIT (Phosphor Icons, `mn_design_system/fonts/phosphor/LICENSE`)
- **Diagramm-Bibliothek**: Apache ECharts 6.1.0 (Apache License 2.0; der Build enthaelt
  Teile von d3.js unter BSD 3-Clause) — **behaelt ihre eigenen, offenen Lizenzen**;
  `LICENSE` schraenkt sie nicht ein. Die Lizenztexte liegen neben der Datei
  (`mn_design_system/vendor/echarts/`: `LICENSE`, `NOTICE`, `licenses/LICENSE-d3`)
- **Logos**: proprietaer, keine Markenrechte eingeraeumt. Die zwei MKN-Logos
  (Kopf „MKN“, „MKN 2nd Brain“) liegen in `mn_design_system/logos/` —
  **© Matthias Nitsche, alle Rechte vorbehalten, ausdruecklich NICHT von
  `LICENSE` gedeckt** (Vermerk `mn_design_system/logos/NOTICE`); das
  mkn-fotografie-Logo ist nicht in diesem Repo, siehe `NOTICE`

Quellenangaben + Lizenz-Texte: `CITATIONS.md` · Marken und Fremdbestandteile:
`NOTICE` · Sicherheitsmeldungen: `SECURITY.md`.

Etwas Eigenes daraus machen? Das ist eine Frage, keine Sperre — fragen kostet
nichts.

## Python-Setup (claudeAI als Konsument)

Das Repo liefert ein installierbares Python-Package `mn_design_system`. Jeder Release
(Tag `vX.Y.Z`) haengt das Wheel an; Konsumenten legen es mit Version und Pruefsumme in
ihrer `requirements.txt` fest:

```text
# Im Konsumenten-Repo (z.B. claudeAI), requirements.txt
mn-design-system @ https://github.com/mknitsche/mn-design-system/releases/download/vX.Y.Z/mn_design_system-X.Y.Z-py3-none-any.whl#sha256=<pruefsumme>
```

Konsumieren:

```python
from mn_design_system.fonts import register_all_fonts
from mn_design_system.tokens import get

register_all_fonts()  # ReportLab-Fonts registrieren
text_color = get("color.light.text")  # "#1e1b4b"
```

Komplette Komponenten:

```python
from mn_design_system.components.pdf.kpi_card import build_kpi_card
from mn_design_system.components._patterns.contracts import KpiCardInput

flowables = build_kpi_card(
    KpiCardInput(
        label="DAX",
        value="18.234",
        change_pct=1.23,
        sparkline_values=[100, 101, 99, 102, 105],
        caption="Stand 09:00",
    )
)
```

## Desk im Web

Die [Desk-Bausteine](mn_design_system/components/_patterns/desk.md) zeigen Tagesstand,
Etappen und Wochen in Karten und Listen. `render_desk_css()` enthält die gemeinsamen
Bedienregeln. Für „Sag’s Claude“ liefert `render_ki_knopf_js()` das externe Skript.
Die Anwendung beantwortet das Ereignis `mn-ki-senden`. Die
[Büroklammer](mn_design_system/components/_patterns/anhang.md) lädt Dateien dazu hoch, im
Dialog und in eigenen Formularen.

Kurze Eingaben am Knopf, die Zeile mit „Zurück“ und die Leerzeile beschreibt
[Blatt](mn_design_system/components/_patterns/blatt.md).

Lange Listen bekommen eine
[Buchstabenleiste](mn_design_system/components/_patterns/buchstabenleiste.md) zum Springen und
[Auswahl-Chips](mn_design_system/components/_patterns/auswahl_chip.md) zum Filtern. Ihre Skripte
liegen wie die übrigen als eigene Dateien neben dem CSS.

## Sub-Nav: aktiven Reiter zentrieren (Skript einbinden)

Auf dem Handy ist die Sub-Nav eine scrollbare Leiste. Der Rand-Hinweis (Schatten
dort, wo noch Reiter liegen) ist reines CSS und braucht kein Skript. Dass der
**aktive Reiter beim Laden mittig im Bild steht**, erledigt in Chromium (ab 133)
ebenfalls das CSS (`scroll-initial-target`). **Safari und Firefox** kennen diese
Property nicht — dort rollt ein kleines Skript die Leiste. Ohne das Skript bleibt
die Leiste dort am Anfang stehen (der Hinweis zeigt weiterhin, dass es weitergeht).

```python
from pathlib import Path

from mn_design_system.components.web import render_sub_nav_css, render_sub_nav_js

# beim Seitenbau, neben dem CSS: das Skript als EIGENE Datei ablegen
Path("static/mn-sub-nav.js").write_text(render_sub_nav_js())
Path("static/mn-sub-nav.css").write_text(render_sub_nav_css())
```

```html
<!-- im <head>, einmal pro Seite, auf jeder Seite mit Sub-Nav -->
<script src="/static/mn-sub-nav.js" defer></script>
```

- **Datei, nicht Inline.** Das Skript ist fuer `Content-Security-Policy:
  script-src 'self'` gebaut — ein `'unsafe-inline'` ist nicht noetig und soll es
  nicht werden. Als `<script>…</script>`-Block in die Seite gelegt, wuerde eine
  strenge CSP es blockieren.
- **Nonce-CSP** (`script-src 'nonce-…'`, ohne `'self'`): das Tag traegt das nonce
  der jeweiligen Antwort — `<script src="/static/mn-sub-nav.js" nonce="…"
  defer></script>`. Ohne das Attribut blockiert der Browser die Datei.
- **Keine Abhaengigkeiten, keine Animation.** Es scrollt nur die Leiste
  (`.mn-sub-nav__inner`), nie die Seite, und setzt die Position sofort — also auch
  `prefers-reduced-motion`-neutral. Eine Leiste ohne Ueberlauf (Desktop, wenige
  Reiter) bleibt unberuehrt.
- **`defer` ist Empfehlung, keine Pflicht:** das Skript wartet im `<head>` selbst
  auf das fertige Dokument.
- Das Skript ist **optional**: wer es weglaesst, verliert nur das Zentrieren in
  Safari und Firefox, nichts sonst.

## Versionierungs-Politik

**SemVer pre-1.0** (Solo-Maintainer-Modus):

- `0.x.0` — neue Komponente, neue Token-Familie, ARCHITECTURE-Aenderung
- `0.x.y` — Bugfix, Doku, kleine Token-Erweiterung
- `1.0.0` — erst wenn zwei stabile externe Konsumenten leben (Foto-Homepage + Paper o.ae.)

Tags werden auf dem gemergten Commit gesetzt. Konsumenten heben ihre Festlegung
(Wheel-Version samt Pruefsumme, Swift-Paket-Version) per Commit an; ein Drift-Check
im Konsumenten-Repo vergleicht die Festlegung mit der installierten Fassung.

## Konsumenten-Liste

| Konsument | Status | Bindung |
|---|---|---|
| **claudeAI** | Aktiv (wesentlichster Konsument) | Wheel aus dem Release, in `requirements.txt` mit Pruefsumme festgelegt |
| **Fotoseite** (mkn-fotografie.de) und **Alben** (teilen.mkn-fotografie.de) | Aktiv ab 0.28.0 | ueber claudeAI: der `:root`-Block beider CSS-Dateien wird aus der Gruppe `foto` erzeugt (`tokens/foto.json`, `foto.seite.*`, `foto.alben.*`) |
| **Unterseiten hinter der Tuer** (Lernseite, Reflexion, Tuer und Seitenrahmen auf potentialentfaltung.mkn-desk.com) | Aktiv ab 0.29.0 | ueber claudeAI: der `:root`-Block der gemeinsamen `tokens.css` wird aus `color.*`, `web.*`, `space.*`, `radius.*`, `font.weight.*` und der Gruppe `unterseite` erzeugt (`tokens/unterseite.json`) |
| **KI-News** | Aktiv (innerhalb claudeAI) | Indirekt |
| **Paper / Newsletter** | Geplant | TBD |
| **mkn-mac-apps** (PickPix) | Aktiv ab 0.27.0 | Swift-Paket `MKNDesignTokens` per Swift Package Manager, festgelegt auf eine Version (Tag) |

## Aenderungsweg

Das Repo ist **public** — lesbar, aber source-available und nicht veraenderbar durch
Dritte (siehe Abschnitt Rechte). Gestaltung ist „meins im engen Sinne": **KT-1
entscheidet**. Rechtemodell: ADR-074 (Stufe II) im claudeAI-Repo.

- **`main` ist geschuetzt:** Pull Request Pflicht, kein direkter Commit, lineare
  Historie (Rebase), kein Force-Push.
- **Terminal-Instanzen** (macb-claude, cld1-claude — KT-1s Claude-Code-Sessions) aendern
  ueber **Branch → PR → Merge** und **releasen**: Tag `vX.Y.Z` auf dem gemergten Commit,
  der Release-Workflow (`release.yml`) baut das Wheel. Innen handeln sie in KT-1s Namen.
- **Weitere KI-Instanzen** (Claude-App/Cowork, Codex, Claude Design im Browser) liefern
  **Vorschlaege, Reviews oder Artefakte**. Ein Artefakt ist eine abgeleitete Kopie, nie die
  Quelle. Uebernommen wird es nur ueber eine Terminal-Instanz per Pull Request.
- **Extern:** Issues ja, Pull Requests nein (`CONTRIBUTING.md`).

## Distributions-Schichten

Heute aktiv: **Wheel je Release** (GitHub Release, siehe Python-Setup oben) und das
**Swift-Paket je Tag** (siehe App-Schicht).

Eine weitere Schicht ist **vorbereitet, YAGNI-deferred** bis zum ersten externen Konsumenten:

- **PyPI public** — oeffentliche Paket-Distribution falls Drittnutzer auftreten (die Lizenz bleibt source-available, siehe Abschnitt Rechte)

Aktivierung pro Schicht: GitHub Action `release.yml` (Tag-Trigger) liefert Wheel.

## App-Schicht (Swift, ab 0.27.0)

Native Apps (SwiftUI) lesen dieselben Werte wie Web und PDF. Die Werte stehen in `tokens/app.json`
(Gruppe `app`): neutrale Arbeitsflaechen fuer Foto-Apps (ein Bild braucht eine Flaeche ohne Farbstich),
Text, Akzent aus der Indigo-Familie, Status, eine geordnete Diagrammreihe aus der Palette `diagram`,
vier Schriftstufen, Radien und Abstaende. `npm run build` erzeugt daraus
`Sources/MKNDesignTokens/MKNTokens.swift` — nie von Hand aendern. `Package.swift` im Wurzelordner macht
das Repo zum Swift-Paket:

```swift
.package(url: "https://github.com/mknitsche/mn-design-system", exact: "0.46.1")
// Ziel: .product(name: "MKNDesignTokens", package: "mn-design-system")
```

PickPix bindet das Paket direkt ein und baut seine Bausteine in der App.
Ein Test (`swift test`) haelt die Lesbarkeit: Text auf jeder
App-Flaeche mindestens 4,5:1, Akzent, Status und Diagrammreihe auf der Tafel mindestens 3:1.

## Verwandte Dokumente (im claudeAI-Repo)

- ADR-008 Fundament-Entscheidung
- Spec v3 — `docs/superpowers/specs/_archiv/2026-04-29-mn-design-system-v3-konsolidierung-design.md`
- BACKGROUND-NOTES — `system/referenz/background-notes/design-system.md` (Werdegang)
- Konsum-Anleitung — `docs/anleitungen/2026-04-29-ANL-012-token-konsumieren-richtig.md`

## Status

Die Versionsgeschichte steht im [CHANGELOG](CHANGELOG.md).

---

Built with ❤️ in Nürnberg.
