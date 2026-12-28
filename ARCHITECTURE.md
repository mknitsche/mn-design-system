# MN PKA Design-System — Architektur

> **Stand:** 2026-12-28 (v0.46.1). Beschreibt den Ist-Zustand; die Versions-Historie
> steht im [CHANGELOG](CHANGELOG.md), die Komponenten-Specs unter
> `mn_design_system/components/_patterns/`.
>
> Konsumenten-Rezepte (Konsumieren, neuen Token anlegen) stehen in der Anleitung
> im claudeAI-Repo: `docs/anleitungen/2026-04-29-ANL-012-token-konsumieren-richtig.md`.

---

## 1. Vier-Schichten-Modell

```
SCHICHT 4 — Anwendungen
  claudeAI-Briefings (PDF) · mkn-desk.com (Web) · Fotoseite und Alben · PickPix (Mac) · Paper (geplant)
  Konsumieren Komponenten oder den Loader, nicht die Token-Tabelle direkt.
        ↑ konsumiert
SCHICHT 3 — Komponenten
  _patterns/ (Markdown-Spec + Pydantic-Contract, frozen)
  pdf/ (ReportLab) · web/ (HTML + CSS + SVG/ECharts) · latex/ (vorgesehen)
        ↑ rendert auf Basis von
SCHICHT 2 — Typografie + Symbole
  Schriften unter mn_design_system/fonts/ (Geist, Source Serif 4, JetBrains Mono,
  STIX Two, Phosphor; dazu Noto Sans Symbols 2 fuer Symbole),
  Web-Schriftdateien (woff2) unter fonts/web/
        ↑ verweist auf Schluessel aus
SCHICHT 1 — Tokens (SSoT)
  tokens/*.json → Style Dictionary v4 → mn_design_system/tokens.py, mn_design_system/latex/mn-design.sty, dist/css, dist/json, Sources/MKNDesignTokens/MKNTokens.swift
```

Jede Schicht referenziert nur die direkt darunterliegende.

---

## 2. Pattern-First-Prinzip

Eine Komponente wird zuerst renderer-frei definiert (Markdown-Spec plus Pydantic-Contract),
dann pro Ausgabeziel implementiert.

```
mn_design_system/components/
├── _patterns/    Specs (*.md) und Contracts: contracts.py (Pdf-/Web-Komponenten),
│                 chat_contracts.py (Twin-Chat), _zahl.py / _verlauf.py (gemeinsame Helfer)
├── pdf/          ReportLab: kpi_card, sparkline, wetter_strip
├── web/          HTML/CSS/SVG: Komponenten-Familie, siehe § 5
└── latex/        vorgesehen, noch ohne Komponenten (siehe § 6)
```

Jede Komponente nimmt genau einen `*Input`-Typ. `frozen=True` verhindert Seiteneffekte,
`extra=forbid` laesst Tippfehler laut brechen. Gleiche Daten, gleicher Vertrag, je Renderer
eine Ausgabe. Nicht jede Komponente hat jeden Renderer: Zeitraum-Leiste, Verlauf-Chart und
alle Seiten-/Chat-Bausteine gibt es nur fuer Web.

---

## 3. Tokens

Quellen unter `tokens/` (Style Dictionary v4 baut daraus eine flache Lookup-Tabelle):

| Datei | Inhalt |
|---|---|
| `colors.json` | Farbpalette: Grau-/Indigo-Skala, Status- (mit Statusflaeche `*-surface`/`*-edge`/`*-on-surface`, dunkel `color.dark.status-*`, 0.25.0), Viz-, Kategorie- und Diagramm-Farben, Tier-Farben `color.tier.<tier>.*` |
| `typography.json` | `font.family.*` (inkl. Schnitte wie `sans-bold`), `font.size`, `font.leading`, `font.weight`, `font.tracking`, `font.hyphenation` |
| `spacing.json` | `space.*` (Abstands-Skala) |
| `radii.json` | `radius.*` |
| `strokes.json` | `stroke.*` (Linienstaerken) und `shadow.*` |
| `stack.json` | Schrift-Stack: Stack A (Geist + Source Serif 4 Italic) |
| `web.json` | Web-Schicht: `web.text`, `web.leading`, `web.font`, `web.stroke`, `web.color`, `web.layout`, `web.touch-target` |
| `desk.json` | `desk.*` für Kreis, Linien und Marken, Wochenkästchen, Bühne und Kartenraster |
| `bedien.json` | `bedien.*`: gemeinsame Maße für Knopf, Textweg, Aufklapper und Meta-Zeile; eine Webseite setzt den CSS-Namen in ihrer Gruppe neu (`components/_patterns/bedien.md`) |
| `foto.json` | `foto.seite.*` und `foto.alben.*` für Fotoseite und Alben |
| `app.json` | `app.*` für native SwiftUI-Apps |
| `unterseite.json` | `unterseite.*` für gemeinsame Unterseiten |
| `families/indigo.json` | Familien-Definition der Indigo-Skala |

Die Web-Basis zählt 640 px noch zu Mobil und 1024 px noch zu Tablet.
Das Kartenraster wechselt schon bei 640 px zu Tablet und bei 1024 px zu Desktop
(`media_max_width_below` setzt die Obergrenze jeweils 0,02 px tiefer).

Tier-Tokens vorhanden fuer: bibliothek, atelier, kabinett, start, observatorium, magazin, archiv.

---

## 4. Web-Tiers

`WebTier` (in `_patterns/contracts.py`) benennt die Bereiche von mkn-desk.com und mappt
auf `color.tier.<tier>.*`: **bibliothek, atelier, kabinett, start, observatorium, magazin, archiv**.
`archiv` bleibt als öffentlicher Name erhalten. Seine fünf Farben verweisen auf `magazin`.

---

## 5. Web-Komponenten (`components/web/`)

| Modul | Zweck |
|---|---|
| `foundation` | Globale responsive Schicht (Media-Queries an den Breakpoints `web.layout.bp-*`), die Style Dictionary nicht erzeugen kann |
| `masthead` | Editorialer Seitenkopf: Identitaet (Wortmarke, Datum) und Tier-Navigation; auf Wunsch Post-Symbol mit Zahl links in der rechten Gruppe (0.37.0, `MastheadPost`) |
| `sub_nav` | Auswahl-Navigation innerhalb eines Tiers (Reiter); kompakt bis zu sieben Reiter ohne Gruppen (0.44.0) |
| `buchstabenleiste` | Buchstabenleiste (0.44.0): A bis Z rechts neben einer langen Liste, Tippen, Ziehen, Tastatur; ohne Skript Links. Siehe [Buchstabenleiste](mn_design_system/components/_patterns/buchstabenleiste.md). |
| `auswahl_chip` | Auswahl-Chip (0.44.0): Filterschalter an/aus ueber dem Filterchip aus `bedien`, Ereignis `mn-auswahl`. Siehe [Auswahl-Chip](mn_design_system/components/_patterns/auswahl_chip.md). |
| `blatt`, `rueckmeldung`, `leerzeile` | Kurze Eingabe am Knopf, Zeile mit „Zurück“ und Hervorhebung, leerer Abschnitt als eine Zeile (0.45.0). Der Kern des Blatts öffnet und platziert auch „Sag’s Claude“. Siehe [Blatt](mn_design_system/components/_patterns/blatt.md). |
| `back_link` | Die eine Zurueck-Zeile unterhalb einer Reiterseite (nur interner Pfad) |
| `datei_zeile` | Listenzeile fuer Ordner und Dateien (Kennung/Vorschau, Name, Meta, Aktion; ein- und zweizeilig) |
| `pfad_zeile` | Pfadzeile: Vorfahren eines Ordners als Links |
| `raumplan` | Raumplan (0.24.0): Blatt mit allen Raeumen; kompakter Kopf (`masthead` kompakt) mit Raum-Schalter und Rueckfall-Link |
| `desk`, `desk_css`, `ki_knopf` | Tagesstand, Ziele und Etappen, Wochenkästchen, Bühne, Karten, Listen, Anzeigen und Schritte. Rückmeldungen über das Ereignis `mn-ki-senden`. Siehe [Desk](mn_design_system/components/_patterns/desk.md). |
| `anhang` | Büroklammer (0.42.0): lädt Dateien sofort nach der Auswahl hoch, mit Fortschritt je Datei; Annahme, Zweck und Grenzen nennt die Anwendung. Skript in `ki_knopf` enthalten. Siehe [Anhang](mn_design_system/components/_patterns/anhang.md). |
| `kachel` | Kachel (0.24.0, streng: Aussage, Zahl, ein interner Link, kein freies HTML) mit Raster `mn-kachel-raster` (zwei Spalten ab `bp-tablet`) |
| `profilmenue` | Profil-Menue (0.24.0): Darstellung Automatisch · Hell · Dunkel, Schriftgröße (0.30.0), auf Wunsch Zeilenbreite (0.31.0, `breite=True`) und Link „Profil ansehen“, auf Wunsch eigene Eintraege untereinander (0.36.0, `ProfilMenueEintrag`, Link oder POST-Formular), kompakt mit `render_profilmenue_css(kompakt=True)` (0.43.0); Profil-Knopf im Kopf (`MastheadInput.profil`, fuer eigene Koepfe `render_profil_knopf_html`) |
| `schema` | Schema-Skript (0.24.0): `render_schema_js()` setzt `data-schema` (und `data-schrift`; `render_schema_ansicht_js()` dazu `data-breite`, 0.31.1) vor dem ersten Zeichnen, Wahl nur im Browser |
| `satzspiegel` | Satzspiegel (0.31.0): `render_satzspiegel_css()` — CSS-Grid mit den Spuren `voll`, `breit`, `text`; Lesespalte `--web-satz-text` in em (ab Fensterbreite `web.satz.wachsen-ab` = 1366 px wachsend, 0.35.0), Werkbreite setzt die Seite (`--mn-satz-werk`); `.mn-satz` Anker Mitte, `.mn-satz--links` Anker links mit Randspalte, Lese- und Randspalte bleiben in der Werkbreite (0.35.1) |
| `schrift`, `breite`, `ansicht` | Ansicht-Modul (0.30.0/0.31.0): Regler Schriftgröße (`data-schrift`) und Zeilenbreite (`data-breite`, drei Stufen `web.satz.text-stufen.*`); `render_ansicht_css/_html/_js()` fuer Seiten mit eigenem Menue, Wahl im `localStorage` je Adresse |
| `ecken` | Eckenregel (0.24.0): `render_ecken_css()` — Rollen-Variablen und Regeln ueber den vorhandenen Radius-Tokens |
| `status_punkt` | Status-Punkt (0.24.0): Symbol und Wort, nie Farbe allein |
| `fortschritt` | Fortschritt (0.24.0): `role="progressbar"`, Fuellung als SVG |
| `stand_zeile` | Stand-Zeile (0.24.0, 14 px seit 0.25.0) mit TLP-Etikett und Skript fuer „· veraltet“ |
| `page_header` | Seitenkopf mit H1 und optionalem Lead |
| `footer` | Einzeilige Fusszeile mit Identitaets-Segmenten und Rechtslinks |
| `content_card` | Inhalts-Karte und Card-Grid, optional verlinkt und tier-getoent |
| `tier_chip` | Kleines tier-getoentes Etikett |
| `empty_state` | Ruhiger Leer-Zustand |
| `kpi_card` | Kennzahl-Karte (Wert, Veraenderung, Sparkline); `status` ok/warn/bad (0.25.0): hell Toenung + Rand, dunkel keine Flaeche, nur Wert in Statusfarbe — CSS `render_kpi_card_css(status=True)`; Konsument ohne Dunkelmodus setzt `data-schema="hell"` (sonst dunkle Statusschrift auf weisser Karte) |
| `sparkline` | Kleines Verlaufs-SVG |
| `wetter_strip` | Wetter-Tabelle mit Phosphor-Icons |
| `zeitraum_leiste` | Segment-Leiste aus Links (`?tage=30\|90\|365`), ohne Skript |
| `verlauf_chart` | Zeitreihen-Diagramm auf Apache ECharts: `verlauf_chart_option()` liefert die Option als reines JSON, das Rendern uebernimmt die vendorte Bibliothek. Seit 0.40.0 traegt eine kraeftige Linie das Bild (Messwerte als helle Punkte dahinter, juengster Wert beschriftet, Luecken unterbrechen die Linie); Form `spanne` fuer zwei zusammen gemessene Werte |
| `strecken_verlauf` | Diagramm ueber die Strecke (0.26.0): waagerechte Achse in km, Luecke statt Wert, Werteachse umkehrbar, Wertformat Minuten:Sekunden; Loader und CSS des Verlauf-Charts (`data-achse="strecke"`) |
| `streckenform` | Streckenform (0.26.0): Linie aus normierten Rasterpunkten als Server-SVG mit Start- und Zielmarke, ohne Karte und ohne Skript |
| `chat_composer`, `chat_stream`, `status_banner`, `stream_cursor` | Bausteine des Twin-Chats (`/kabinett/chat`); Contracts in `chat_contracts.py`, Nachrichten werden clientseitig eingehaengt |

ECharts 6.1.0 liegt im Paket (`mn_design_system/vendor/echarts/`, Pin und Hash in
`VENDOR.json`, Lizenztexte daneben); kein CDN, kein Netz beim Seitenbau. Alle
Web-Komponenten stylen ueber `var(--…)` mit Rueckfall auf den Token-Wert.

---

## 6. PDF und LaTeX

- **PDF** (`components/pdf/`): ReportLab-Implementierungen von kpi_card, sparkline und
  wetter_strip. Produktiv, Konsument ist claudeAI (Briefings, Reports).
- **LaTeX** (`mn_design_system/latex/`, seit 0.21.0): **die eine LaTeX-Schicht** — das Paket
  `mn-design.sty`, erzeugt aus den Tokens. Es liefert sechsstellige Hexfarben aus `color.*` als `mn-<pfad>` und die
  semantischen Dokumentfarben (`mnText`, `mnHOne`, `mnHTwo`, `mnAccent` …), Druckwerte
  ueber `\mnToken{<pfad>}` (`font.*`, `space.*`, `stroke.*`) und die Schriften **per Pfad aus dem
  Paket** (Geist, Source Serif 4 Italic, JetBrains Mono, STIX Two Math, Noto Sans Symbols 2) —
  nie ueber Fontconfig, denn `fonts/web/` enthaelt `.woff2`, die XeTeX nicht einbetten kann.
  Nutzung: `TEXINPUTS=<mn_design_system.latex.LATEX_DIR>//:` und `\def\mndsfontdir{<FONT_DIR>}`
  vor `\usepackage{mn-design}`. Konsument: claudeAI `md2pdf` (Pandoc + XeLaTeX). LaTeX-Komponenten
  (KPI-Karte, Sparkline) kommen, wenn ein Konsument sie braucht, in denselben Ordner.
  Bis 0.20.0 gab es `dist/latex/tokens.tex` und den Platzhalter `components/latex/` — beide
  waren unbenutzbar und sind entfernt.

---

## 7. Build-Pipeline

```
tokens/*.json
    │  npm run build  (Style Dictionary v4, build.js)
    ▼
mn_design_system/tokens.py   Python-Lookup, im Package
dist/css/tokens.css          Web
dist/json/tokens.json        flach, dotted keys
mn_design_system/latex/mn-design.sty   LaTeX-Paket (Farben, \mnToken, Schriften), im Package
Sources/MKNDesignTokens/MKNTokens.swift   Swift-Paket (app.*)
```

Alle fünf Ausgaben werden committet (Konsumenten brauchen die Ausgaben); Python-Wheels nicht, sie
entstehen im Release-Workflow. `npm run validate` prueft WCAG-AA-Kontraste und
Pflicht-Tokens. `package.json` und `pyproject.toml` tragen dieselbe Version
(`tests/test_versionen_synchron.py`).

---

## 8. Konsumenten

| Konsument | Status | Bindung |
|---|---|---|
| **claudeAI** | aktiv (PDF, Briefings) | Python-Wheel aus dem Release |
| **mkn-desk.com** | aktiv (Web-Komponenten, Tiers) | Python-Wheel aus dem Release |
| **Fotoseite und Alben** | aktiv | CSS aus `foto.*` |
| **Unterseiten hinter der Tür** | aktiv | gemeinsames CSS mit `unterseite.*` |
| **PickPix** (Mac) | aktiv | Swift-Paket `MKNDesignTokens` |
| **Paper / Newsletter** | geplant | offen |

---

## 9. Rechte und Änderungsweg

Das Repo ist oeffentlich lesbar, **source-available** unter PolyForm Strict 1.0.0
(nicht Open Source; Details im README, Abschnitt Rechte). Veraendern darf nur KT-1; seine
Terminal-Instanzen arbeiten ueber Branch → PR → Merge, `main` ist geschuetzt. Das
vollstaendige Modell steht im README, Abschnitt „Aenderungsweg".

---

## 10. Versionierung und Release

SemVer pre-1.0: `0.x.0` neue Komponente oder Token-Familie, `0.x.y` Bugfix, Doku, kleine
Token-Erweiterung; `1.0.0` erst mit zwei stabilen externen Konsumenten. Ein Release ist ein
Tag `vX.Y.Z` auf dem gemergten Commit; `release.yml` baut daraufhin das Wheel und haengt es
an das GitHub-Release.

---

## 11. Anti-Patterns

1. **Direkter Token-Import in Anwendungen** — Anwendungen konsumieren Komponenten oder
   den Loader. Ausnahme: Komponenten innerhalb dieses Packages.
2. **Renderer-Komponente ohne Pattern-Spec** — `pdf/foo.py` oder `web/foo.py` ohne
   `_patterns/foo.md` und Contract bricht das Pattern-First-Prinzip.
3. **Hartkodierte Werte in Tests** — Tokens ueber `mn_design_system.tokens.get` lesen.
4. **Logos im Repo** — proprietaer, gehoeren nicht in den oeffentlichen Teil (siehe NOTICE).
   Einzige Ausnahme: die zwei MKN-Logos in `mn_design_system/logos/` (Entscheid Matthias
   Nitsche 2026-11-12) — © Matthias Nitsche, nicht von `LICENSE` gedeckt, mit eigenem `NOTICE`.
5. **Build-Output ohne Quelle** — `npm run build` ist deterministisch; ein Commit, der nur
   `tokens.py` oder `dist/` aendert, ohne dass sich `tokens/` aendert, ist verdaechtig.

---

## Verwandte Dokumente

- **CHANGELOG.md** — Versions-Historie
- **README.md** — Schnellstart, Stack, Rechte, Aenderungsweg
- **CITATIONS.md** — Schrift- und Symbol-Lizenzen
- **claudeAI** — `system/referenz/background-notes/design-system.md` (Werdegang),
  `docs/anleitungen/2026-04-29-ANL-012-token-konsumieren-richtig.md` (Konsumieren)
