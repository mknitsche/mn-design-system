# Sub-Nav

> L3 der 3-Layer-Affordance: Auswahl-Navigation INNERHALB eines Tiers. Alle Tabs teilen den Tier-Kontext der Sub-Nav; genau ein Tab ist aktiv und traegt einen dauerhaften Chip-Look.

## Anatomie

```
┌──────────────────────────────────────────────────────────┐
│  [ Alle ]   Buecher    Notizen                             │
└──────────────────────────────────────────────────────────┘
   ^ aktiv (is-active,    ^ inaktiv (transparent,
     bg + text des Tiers)   Hover -> bg-soft)
```

`<nav>` mit Tier-Modifier-Klasse und `<a>`-Tabs. Sub-Nav-Hintergrund bleibt
weiss (Barrierefreiheit). Der aktive Tab sieht aus wie ein Tier-Chip.

## API-Contract

`SubNavInput` (Pydantic, siehe `contracts.py`):

| Feld | Typ | Constraint |
|---|---|---|
| `tier` | `WebTier` | Enum — Tier-Kontext der gesamten Sub-Nav |
| `tabs` | `list[SubNavTab]` | min_length=1 |
| `aria_label` | `str` | Default `"Bereichs-Navigation"`, min_length=1 — Landmark-Label des `<nav>` (WCAG 2.4.1) |

`SubNavTab` (Pydantic):

| Feld | Typ | Constraint |
|---|---|---|
| `label` | `str` | min_length=1, Tab-Text |
| `href` | `str` | min_length=1, Ziel-URL |
| `active` | `bool` | Default False — genau einer sollte True sein |

## Kompakte Form mit Gruppen (0.24.0, additiv)

`SubNavInput` bekommt `form: Literal["klassisch", "kompakt"] = "klassisch"` und `gruppen: list[SubNavGruppe] | None = None`
(`SubNavGruppe(label, tabs)`). Ohne die neuen Felder rendert die Sub-Nav byte-gleich zu 0.23.0 (Golden-Test); die Regeln gelten
**nur in der kompakten Form** (`render_sub_nav_css(kompakt=True)` haengt ihre Regeln an, ohne Argument bleibt das CSS gleich):

- `tabs` sind die Reiter **vor** den Gruppen (die Uebersicht); je Gruppe `len(tabs) + len(g.tabs) <= 5`; genau ein Reiter ist
  aktiv. Die klassische Form darf weiter beliebig viele Reiter tragen; `gruppen` ohne `form="kompakt"` wird abgewiesen.
- Aussehen: Text mit Unterstreichung (aktiv: Tier-Text, hover: Tier-Rand), Zielhoehe `web.touch-target`.
- Rechner: eine Zeile, vor jeder Gruppe ein `<span class="mn-sub-nav__gruppe">` mit dem Gruppennamen.
- Handy (bis `web.layout.bp-mobile`): im selben `<nav>` ein Schalter `<div class="mn-sub-nav__schalter" role="group">` mit je einem
  Link auf den **ersten Reiter** jeder Gruppe; genau ein Feld ist aktiv (`is-active`): die Gruppe des aktiven Reiters, auf der
  Uebersicht die erste. Darunter stehen nur die Uebersicht und die Reiter der aktiven Gruppe — jeder Reiter und jede Gruppenmarke
  traegt `data-gruppe-aktiv="true|false"`, reines CSS blendet `false` aus. Eine Zeile ohne Scrollen: die Reiter nutzen am Handy
  `web.text.caption` und `space.1` Innenabstand, damit fuenf Reiter bei 390 px in eine Zeile passen (im Browser bewiesen,
  mit Geist).
- **Ohne Gruppen bis zu sieben Reiter (0.44.0).** Ab sechs traegt das `<nav>` `mn-sub-nav--lang` und bleibt bis
  `web.layout.bp-tablet` eine Zeile. Sind die Namen zusammen hoechstens 56 Zeichen lang (`mn-sub-nav--eng`), stehen sie am Handy
  ab 390 px so eng, dass sie ganz hineinpassen; sonst stehen sie weiter auseinander und lassen sich schieben.
- Passt die Zeile am Handy nicht (jede Zahl von Reitern), laesst sie sich schieben, mit dem Rand-Hinweis und dem aktiven
  Reiter im Ausschnitt wie in der klassischen Form (unten); Safari und Firefox brauchen dafuer `render_sub_nav_js()`.

## Verwendete Tokens

- `color.tier.<tier>.bg` — Hintergrund des aktiven Tabs
- `color.tier.<tier>.bg-soft` — Hover-Hintergrund inaktiver Tabs (zarter als bg)
- `color.tier.<tier>.text` — Textfarbe des aktiven Tabs
- `color.light.surface` — Sub-Nav-Hintergrund (bleibt weiss)
- `color.light.border` — untere Trennlinie
- `color.light.text` — Textfarbe inaktiver Tabs
- `radius.subtle` — Eck-Radius der Tabs
- `web.font.sans` — Schrift

## Verhalten

- HTML-Struktur: `<nav class="mn-sub-nav mn-sub-nav--{tier}" aria-label="...">`
  mit `<a class="mn-sub-nav__tab[ is-active]" href="..."[ aria-current="page"]>`
  pro Tab (`aria-current="page"` nur am aktiven Tab).
- Inaktiver Tab: nur Text, transparenter Hintergrund.
- Hover auf inaktivem Tab: `background: var(--color-tier-{tier}-bg-soft)` —
  bg-soft-Token, kein `color-mix` im Konsumenten (Gemini-Gate Punkt 1).
- Aktiver Tab (`.is-active`): `background` + `color` aus der Tier-Familie,
  dauerhafter Chip-Look.
- `transition: background 120ms` (Spec §A5).
- `label` und `href` werden per `html.escape()` (href mit `quote=True`)
  XSS-sicher ausgegeben.
- `render_sub_nav_css()` gibt Hover- und Aktiv-Regeln fuer alle 6 Tiers aus.
- Schmale Viewports (strikt unter `web.layout.bp-tablet`, `max-width: 1023.98px`):
  die Tab-Zeile wird zu einer horizontal scrollbaren Leiste INNERHALB der
  Sub-Nav (`overflow-x: auto`, schmale unauffaellige Scrollbar), die Tabs
  behalten ihre Groesse und brechen nicht um (`flex: none`,
  `white-space: nowrap`) — die Seite selbst scrollt nicht seitlich.
- **Rand-Hinweis (0.14.2, reines CSS):** an einem Rand der Leiste liegt ein
  Schatten (`web.color.separator`, `space.4` breit) genau dann, wenn dahinter
  noch Reiter liegen — links erst nach dem Scrollen, rechts bis zum Ende. Zwei
  mitscrollende Deckflaechen in `color.light.surface` (`background-attachment:
  local`, `space.8` breit) verdecken ihn, wo nichts uebersteht; passen alle Tabs,
  erscheint kein Hinweis. Kein Skript noetig.
- **Aktiver Tab im Ausschnitt (0.14.2):** der aktive Tab ist
  `scroll-initial-target: nearest` mit `scroll-snap-align: center` — beim Laden
  rollt die Leiste (nur sie, nie die Seite) ihn mittig ins Bild, beide Nachbarn
  bleiben sichtbar. Die Property kennt nur Chromium (ab 133). Fuer Safari und
  Firefox liefert `render_sub_nav_js()` einen Rueckfall: ein kleines EXTERNES
  Skript (`script-src 'self'`, kein Inline; unter einer Nonce-CSP traegt das
  Tag das `nonce`-Attribut), das dieselbe Position ueber `scrollLeft` der Leiste
  setzt. Einbindung: README, Abschnitt "Sub-Nav: aktiven Reiter zentrieren
  (Skript einbinden)".
- Keine Animation (weder Transition noch weiches Scrollen) —
  `prefers-reduced-motion` ist damit von selbst eingehalten.

### Barrierefreiheit (Spec §A6)

- `<nav>` traegt `aria-label` (Default `"Bereichs-Navigation"`, per
  `SubNavInput.aria_label` ueberschreibbar) — mehrere `<nav>` auf einer Seite
  (L1 Top-Nav + L3 Sub-Nav) muessen fuer Screenreader unterscheidbar sein
  (WCAG 2.4.1). `aria_label` wird per `html.escape()` XSS-sicher ausgegeben.
- Der aktive Tab traegt zusaetzlich `aria-current="page"` — die
  "aktiv"-Information ist damit nicht rein visuell, sondern auch fuer
  assistive Technik sichtbar.

## Tier-Bezug

Tier-abhaengig: der `tier`-Wert der `SubNavInput` gilt fuer die GESAMTE Sub-Nav
(alle Tabs sind in-tier). Die Tier-Modifier-Klasse `mn-sub-nav--{tier}` am
`<nav>`-Element steuert Hover- und Aktiv-Farben. Die Sub-Nav wechselt nie den
Tier — sie navigiert innerhalb eines Bereichs (Spec §A5: L3 = Auswahl, nicht
Tier-Wechsel; das ist L1/Top-Nav).

## Varianten

- Pro Tier eine Farbvariante (bibliothek / atelier / kabinett / start / observatorium / magazin / archiv) — keine
  weiteren strukturellen Varianten, die Tab-Anzahl ist variabel (min. 1).

## Plattform-Implementierungen

- `mn_design_system/components/web/sub_nav.py` — HTML + CSS-Renderer
- PDF/LaTeX — nicht vorgesehen (Sub-Nav ist eine reine Web-Interaktion)

## Referenzen

- Spec: `claudeAI docs/superpowers/specs/2026-05-19-ux-aufwertung-v02-design.md` §A5 (Sub-Nav-Verhalten) + §A6 (tier-soft-Hover, Barrierefreiheit)
- Tier-Chip-Komponente (`tier_chip.md`) — der aktive Tab teilt das Chip-Muster
