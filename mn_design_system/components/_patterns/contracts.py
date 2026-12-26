"""Pydantic-Contracts fuer Komponenten-Inputs (Welle B v0.2.0).

Maschinen-lesbare API-Definitionen. Renderer-Implementierungen (pdf/, web/, latex/)
muessen diese als Eingabe akzeptieren — Mismatch wird beim Konstruktor sichtbar.

Begruendung (Gemini-Befund 5 v1.1->v1.2): Markdown-Specs allein sind menschlich
lesbar, aber nicht maschinell ueberpruefbar. Pydantic erzwingt Typ-Konsistenz
zwischen Spec und Implementation.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator

from mn_design_system.components._patterns._verlauf import (
    berlin_wanduhr,
    datum_de,
    zeit_als_berlin,
)
from mn_design_system.components._patterns._zahl import (
    dauer_delta_de,
    delta_de,
    rundet_auf_null,
    zahl_de,
    zahl_de_kurz,
)

# ---------------------------------------------------------------------------
# Sparkline
# ---------------------------------------------------------------------------


class SparklineInput(BaseModel):
    """API-Contract fuer build_sparkline().

    values: Zeitreihe, chronologisch (alt -> neu). Mindestens 2 Werte.
    width / height: Zielgroesse in Points.
    color: optionaler Hex-String oder None (dann Default-H2-Farbe).
    """

    model_config = {"extra": "forbid", "frozen": True}

    values: list[float] = Field(min_length=2)
    width: float = Field(gt=0)
    height: float = Field(gt=0)
    color: str | None = None  # Hex-Format wie "#4338ca" oder None


# ---------------------------------------------------------------------------
# KPI-Card
# ---------------------------------------------------------------------------


class KpiTrendDirection(str, Enum):
    """Trend-Richtung fuer KPI-Delta."""

    UP = "up"
    DOWN = "down"
    NEUTRAL = "neutral"


class KpiWertung(str, Enum):
    """Bewertung einer Bewegung: war sie gut, schlecht oder ist sie nicht zu werten.

    Folgt aus der Bewegung (``KpiTrendDirection``) und der Polaritaet
    (``KpiCardInput.richtung``): beim Gewicht ist ein Rueckgang GUT, bei den Schritten
    ein Anstieg.
    """

    GUT = "gut"
    SCHLECHT = "schlecht"
    NEUTRAL = "neutral"


class KpiCardInput(BaseModel):
    """API-Contract fuer build_kpi_card().

    label: Kicker-Text (z.B. "DAX")
    value: Hauptwert formatiert (z.B. "22.450")
    change_pct: optional, prozentuale Veraenderung (positiv/negativ/null)
    sparkline_values: optional Zeitreihe fuer kleine Trend-Linie
    caption: optional Untertitel-Text (z.B. "30 Tage")

    Seit 0.18.0 (alle optional, ohne sie aendert sich nichts):
    richtung: Polaritaet — welche Bewegung ist GUT? "hoeher" (Default: Anstieg gut,
        gruen), "niedriger" (Rueckgang gut, z.B. Gewicht, Ruhepuls) oder "neutral"
        (keine Wertung, immer gedaempft).
    delta_wert: absolutes Delta statt Prozent (z.B. -1.2 fuer "−1,2 kg"); deutsch
        formatiert. Zugleich mit change_pct nicht erlaubt (Mehrdeutigkeit).
    delta_einheit: Einheit hinter dem Delta ("kg"); nur mit delta_wert.
    dezimalstellen: Nachkommastellen des Deltas (0..6, Default 1). Rundet das Delta
        damit auf null, steht "unveraendert" und die Bewegung gilt als neutral.

    Seit 0.22.0:
    delta_format: "zahl" (Default, wie bisher) oder "dauer" — delta_wert in Minuten, angezeigt
        als Stunden:Minuten ("−0:48 h"), gerundet auf ganze Minuten; braucht delta_wert.

    Seit 0.25.0 (nur Web; der PDF-Renderer ignoriert es):
    status: die vorhandene Bewertung der Kennzahl als Statusflaeche — "ok", "warn", "bad"
        oder "neutral" (Default: heutiges Aussehen, HTML byte-gleich). Hell getoente Flaeche
        plus Rand links, dunkel keine Flaeche, nur schmaler Rand und der Wert in der
        Statusfarbe. Das CSS dazu liefert ``render_kpi_card_css(status=True)``. Die Farbe steht
        nie allein: Label, Wert und Delta tragen die Aussage weiter in Wort und Zeichen.
    """

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    value: str = Field(min_length=1)
    change_pct: float | None = None
    sparkline_values: list[float] | None = None
    caption: str | None = None
    richtung: Literal["hoeher", "niedriger", "neutral"] = "hoeher"
    delta_wert: float | None = Field(default=None, allow_inf_nan=False)
    delta_einheit: str = ""
    dezimalstellen: int = Field(default=1, ge=0, le=6)
    delta_format: Literal["zahl", "dauer"] = "zahl"
    status: Literal["ok", "warn", "bad", "neutral"] = "neutral"

    @model_validator(mode="after")
    def _delta_eindeutig(self) -> KpiCardInput:
        if self.delta_wert is not None and self.change_pct is not None:
            raise ValueError(
                "change_pct und delta_wert zugleich sind mehrdeutig: die Karte zeigt "
                "genau EIN Delta (Prozent oder absolut)"
            )
        if self.delta_einheit and self.delta_wert is None:
            raise ValueError("delta_einheit braucht delta_wert")
        if self.delta_format == "dauer" and self.delta_wert is None:
            raise ValueError("delta_format='dauer' braucht delta_wert (Minuten)")
        return self

    def trend_direction(self) -> KpiTrendDirection:
        """Abgeleiteter Trend aus change_pct oder delta_wert.

        v0.4.1 (S239 B5): Schwellwert von 0.01 auf 0.5 hochgezogen — KT-1
        Briefing-Befund 30.04.: kleine Bewegungen (<0.5%) sollen nicht
        rot/gruen markiert werden, sondern neutral (grau, color.viz.muted).

        v0.18.0: bei gesetztem ``delta_wert`` entscheidet das Vorzeichen; ein Delta,
        das auf ``dezimalstellen`` gerundet null ist, gilt als neutral (keine
        Prozent-Schwelle: sie gehoert dem Prozentwert).
        """
        if self.delta_wert is not None:
            stellen = 0 if self.delta_format == "dauer" else self.dezimalstellen
            if rundet_auf_null(self.delta_wert, stellen):
                return KpiTrendDirection.NEUTRAL
            return (
                KpiTrendDirection.UP if self.delta_wert > 0 else KpiTrendDirection.DOWN
            )
        if self.change_pct is None or abs(self.change_pct) < 0.5:
            return KpiTrendDirection.NEUTRAL
        return KpiTrendDirection.UP if self.change_pct > 0 else KpiTrendDirection.DOWN

    def wertung(self) -> KpiWertung:
        """Bewegung und Polaritaet zusammen: war es gut, schlecht oder ungewertet."""
        richtung = self.trend_direction()
        if richtung == KpiTrendDirection.NEUTRAL or self.richtung == "neutral":
            return KpiWertung.NEUTRAL
        gut_bei = (
            KpiTrendDirection.UP
            if self.richtung == "hoeher"
            else KpiTrendDirection.DOWN
        )
        return KpiWertung.GUT if richtung == gut_bei else KpiWertung.SCHLECHT

    def delta_text(self) -> str | None:
        """Deutsch formatiertes absolutes Delta ("−1,2 kg"), ohne Delta ``None``."""
        if self.delta_wert is None:
            return None
        if self.delta_format == "dauer":
            return dauer_delta_de(self.delta_wert, self.delta_einheit)
        return delta_de(self.delta_wert, self.dezimalstellen, self.delta_einheit)


# ---------------------------------------------------------------------------
# Wetter-Strip
# ---------------------------------------------------------------------------


class WetterCategory(str, Enum):
    """Wetter-Kategorien (mappen auf Phosphor-Icons)."""

    SONNIG = "sonnig"
    HEITER = "heiter"
    BEWOELKT = "bewoelkt"
    REGEN = "regen"
    SCHNEE = "schnee"
    GEWITTER = "gewitter"
    NEBEL = "nebel"
    WIND = "wind"


class WetterDay(BaseModel):
    """Einzelner Tag im Wetter-Strip."""

    model_config = {"extra": "forbid", "frozen": True}

    header_label: str = Field(min_length=1, max_length=15)
    """Spalten-Header-Text. Beispiele: 'Heute', 'Mi', 'Mi 30.04.'."""

    category: WetterCategory
    temp_min_c: int
    temp_max_c: int
    precip_pct: int = Field(ge=0, le=100)


class WetterStripInput(BaseModel):
    """API-Contract fuer build_wetter_strip().

    days: 3-5 Tage, chronologisch ab heute.
    summary_text: optional, kurzer Erzaehl-Satz (z.B. von Wetterochs).
    location: Standort-Name fuer Header (z.B. "Nuernberg").
    """

    model_config = {"extra": "forbid", "frozen": True}

    days: list[WetterDay] = Field(min_length=3, max_length=5)
    summary_text: str | None = None
    location: str = Field(min_length=1)


# ---------------------------------------------------------------------------
# Web-Tier-Komponenten (UX-Welle v0.2)
# ---------------------------------------------------------------------------


class WebTier(str, Enum):
    """Die Web-Tier von mkn-desk.com. Mappt auf color.tier.<tier>.*."""

    BIBLIOTHEK = "bibliothek"
    ATELIER = "atelier"
    KABINETT = "kabinett"
    START = "start"
    OBSERVATORIUM = "observatorium"
    MAGAZIN = "magazin"
    ARCHIV = "archiv"


class TierChipInput(BaseModel):
    """API-Contract fuer render_tier_chip_html(). Primitiv-Baustein.

    tier: Farb-Familie (color.tier.<tier>.*).
    label: sichtbarer Text.
    bordered: True = L2-Status-Chip (Brand-Bar, mit Border, nicht klickbar).
              False = L3-Auswahl-Chip (Sub-Nav, Background-only).
    """

    model_config = {"extra": "forbid", "frozen": True}

    tier: WebTier
    label: str = Field(min_length=1)
    bordered: bool = True


class SubNavTab(BaseModel):
    """Ein Tab in der Sub-Nav."""

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    href: str = Field(min_length=1)
    active: bool = False


#: Obergrenze der kompakten Unterleiste: Reiter vor den Gruppen plus Reiter einer Gruppe.
SUBNAV_MAX_JE_GRUPPE = 5

#: Obergrenze der kompakten Unterleiste ohne Gruppen (0.44.0).
SUBNAV_MAX_OHNE_GRUPPEN = 7


class SubNavGruppe(BaseModel):
    """Eine Gruppe der kompakten Unterleiste (0.24.0): Name und ihre Reiter."""

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    tabs: list[SubNavTab] = Field(min_length=1)


class SubNavInput(BaseModel):
    """L3 — Auswahl-Navigation INNERHALB eines Tiers (Spec §A5/A6).

    tier: Tier-Kontext der gesamten Sub-Nav (alle Tabs in-tier).
    tabs: mind. 1 Tab. Genau einer sollte active=True sein.
    aria_label: Landmark-Label des <nav> (Barrierefreiheit, WCAG 2.4.1).
                Mehrere <nav> pro Seite (L1 Top-Nav + L3 Sub-Nav) muessen
                unterscheidbar sein — der Konsument kann ein praeziseres
                Label setzen (z.B. "Bibliothek-Bereiche").

    Seit 0.24.0 (beide optional, ohne sie aendert sich nichts):
    form: "klassisch" (Default, wie bisher) oder "kompakt" — Text mit Unterstreichung,
          Zielhoehe aus `web.touch-target`; nur dort gelten die Regeln unten.
    gruppen: nur mit form="kompakt". `tabs` sind dann die Reiter VOR den Gruppen
          (die Uebersicht); je Gruppe hoechstens fuenf Reiter einschliesslich dieser,
          genau ein Reiter ist aktiv (ueber `tabs` und alle Gruppen).
          Ohne Gruppen sind es bis zu sieben Reiter (0.44.0).
    """

    model_config = {"extra": "forbid", "frozen": True}

    tier: WebTier
    tabs: list[SubNavTab] = Field(min_length=1)
    aria_label: str = Field(default="Bereichs-Navigation", min_length=1)
    form: Literal["klassisch", "kompakt"] = "klassisch"
    gruppen: list[SubNavGruppe] | None = None

    @model_validator(mode="after")
    def _kompakte_form(self) -> SubNavInput:
        """Seit 0.24.0. Die klassische Form bleibt, wie sie war (auch zehn Reiter); die
        Regeln gelten NUR in der kompakten Form."""
        if self.form == "klassisch":
            if self.gruppen is not None:
                raise ValueError('gruppen gibt es nur mit form="kompakt"')
            return self
        gruppen = self.gruppen or []
        if not gruppen and len(self.tabs) > SUBNAV_MAX_OHNE_GRUPPEN:
            raise ValueError(
                f"hoechstens sieben Reiter ohne Gruppen, gefunden: {len(self.tabs)}"
            )
        for g in gruppen:
            anzahl = len(self.tabs) + len(g.tabs)
            if anzahl > SUBNAV_MAX_JE_GRUPPE:
                raise ValueError(
                    f"hoechstens fuenf Reiter je Gruppe einschliesslich der Reiter vor "
                    f"den Gruppen; Gruppe {g.label!r} hat {anzahl}"
                )
        aktiv = sum(t.active for t in self.tabs) + sum(
            t.active for g in gruppen for t in g.tabs
        )
        if aktiv != 1:
            raise ValueError(
                f"in der kompakten Form ist genau ein Reiter aktiv, gefunden: {aktiv}"
            )
        return self


class BuchstabenZiel(BaseModel):
    """Ein Zeichen der Buchstabenleiste (0.44.0).

    zeichen: was dasteht ("A", "#").
    ziel: die `id` des Abschnitts, zu dem es fuehrt, ohne "#".
    """

    model_config = {"extra": "forbid", "frozen": True}

    zeichen: str = Field(min_length=1, max_length=2)
    ziel: str = Field(pattern=r"^\w[\w.:-]*$")


class BuchstabenleisteInput(BaseModel):
    """Buchstabenleiste (0.44.0): zum Springen in einer langen Liste.

    eintraege: nur Zeichen, zu denen es einen Abschnitt gibt, jedes einmal. Leer ist erlaubt:
          dann ist die Leiste verborgen, und das Skript fuellt sie.
    aria_label: Name des <nav> fuer die Vorlesehilfe.
    """

    model_config = {"extra": "forbid", "frozen": True}

    eintraege: list[BuchstabenZiel] = Field(default_factory=list)
    aria_label: str = Field(default="Zum Buchstaben", min_length=1)

    @model_validator(mode="after")
    def _jedes_zeichen_einmal(self) -> BuchstabenleisteInput:
        zeichen = [e.zeichen for e in self.eintraege]
        if len(zeichen) != len(set(zeichen)):
            raise ValueError("jedes Zeichen steht nur einmal in der Leiste")
        return self


class AuswahlChipInput(BaseModel):
    """Auswahl-Chip (0.44.0): kleiner Filterschalter, an oder aus.

    label: sichtbarer Text. wert: Kennung fuer die Anwendung (`data-wert`).
    an: der Zustand beim Laden (`aria-pressed`).
    """

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    wert: str = Field(min_length=1)
    an: bool = False


class ZeitraumOption(BaseModel):
    """Eine Option der Zeitraum-Leiste (0.18.0).

    label: sichtbarer Text ("30 Tage").
    href: Adresse der Option ("?tage=30") — die Leiste besteht aus Links.
    active: True = die aktuell gewaehlte Option (aria-current="page").
    """

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    href: str = Field(min_length=1)
    active: bool = False


class ZeitraumLeisteInput(BaseModel):
    """Zeitraum-Leiste (0.18.0): Segment-Leiste aus Links, z.B. fuer ``?tage=30|90|365``.

    optionen: 2..6 Optionen (eine einzelne waere keine Auswahl). Hoechstens eine ist
              aktiv; keine aktive Option ist erlaubt (der Konsument kennt dann den
              Wert der Adresse nicht, z.B. ``?tage=7``).
    aria_label: Landmark-Label des <nav> (WCAG 2.4.1), Default "Zeitraum".
    """

    model_config = {"extra": "forbid", "frozen": True}

    optionen: list[ZeitraumOption] = Field(min_length=2, max_length=6)
    aria_label: str = Field(default="Zeitraum", min_length=1)

    @model_validator(mode="after")
    def _hoechstens_eine_aktiv(self) -> ZeitraumLeisteInput:
        if sum(o.active for o in self.optionen) > 1:
            raise ValueError("hoechstens eine Option darf aktiv sein")
        return self


class PageHeaderInput(BaseModel):
    """Seiten-Kopf: H1 + optionaler Lead-Absatz."""

    model_config = {"extra": "forbid", "frozen": True}

    title: str = Field(min_length=1)
    lead: str | None = None


class BackLinkInput(BaseModel):
    """Zurueck-Zeile: Link auf die Elternseite (href) mit deren Titel (label)."""

    model_config = {"extra": "forbid", "frozen": True}

    href: str = Field(min_length=1)
    label: str = Field(min_length=1)

    @field_validator("href")
    @classmethod
    def _nur_interner_pfad(cls, v: str) -> str:
        """Zurueck-Zeilen zeigen immer auf interne Seiten: nach dem Strippen genau ein fuehrendes
        `/`, kein `//` (protokoll-relativ), kein Backslash, keine Steuerzeichen. Schema-Ziele
        (`javascript:`, `data:`, `https:`) fallen damit von selbst heraus (XSS)."""
        v = v.strip()
        if not v.startswith("/") or v.startswith("//"):
            raise ValueError(
                "href muss ein interner Pfad sein (genau ein fuehrendes '/')"
            )
        if "\\" in v or any(ord(c) < 32 or ord(c) == 127 for c in v):
            raise ValueError("href darf weder Backslash noch Steuerzeichen enthalten")
        return v


def _sicheres_ziel(v: str) -> str:
    """Link-Ziel einer Datei-/Pfadzeile: interner absoluter Pfad ODER relativer Pfad.

    Abgewiesen werden Schema-Ziele (`javascript:`, `data:`, `https:` — ein Doppelpunkt vor dem
    ersten `/`), protokoll-relative Ziele (`//`), Backslash und Steuerzeichen (XSS, Open Redirect).
    """
    v = v.strip()
    if not v:
        raise ValueError("Ziel darf nicht leer sein")
    if v.startswith("//") or "\\" in v:
        raise ValueError(
            "Ziel darf weder protokoll-relativ sein noch Backslash enthalten"
        )
    if any(ord(c) < 32 or ord(c) == 127 for c in v):
        raise ValueError("Ziel darf keine Steuerzeichen enthalten")
    if ":" in v.split("/", 1)[0].split("?", 1)[0]:
        raise ValueError(
            "Ziel darf kein Schema tragen (nur interne oder relative Pfade)"
        )
    return v


class DateiZeileInput(BaseModel):
    """Eine Zeile der Datei-Liste (Ordner oder Datei), Klassenvertrag `mn-datei-*`."""

    model_config = {"extra": "forbid", "frozen": True}

    name: str = Field(min_length=1)
    href: str = Field(min_length=1)
    art: Literal["ordner", "datei"]
    kennung: str | None = None
    vorschau_src: str | None = None
    datum: str | None = None
    groesse: str | None = None
    inhalt: str | None = None
    satz: str | None = None
    etikett: str | None = None
    neu: bool = False
    aktion_label: str | None = None

    @field_validator("href", "vorschau_src")
    @classmethod
    def _ziel_sicher(cls, v: str | None) -> str | None:
        return None if v is None else _sicheres_ziel(v)


class PfadZeileInput(BaseModel):
    """Pfadzeile: Vorfahren eines Ordners als Links, von oben nach unten (Label, href)."""

    model_config = {"extra": "forbid", "frozen": True}

    vorfahren: tuple[tuple[str, str], ...] = ()

    @field_validator("vorfahren")
    @classmethod
    def _ziele_sicher(
        cls, v: tuple[tuple[str, str], ...]
    ) -> tuple[tuple[str, str], ...]:
        return tuple((label, _sicheres_ziel(href)) for label, href in v)


def _label_gueltig(label: str) -> str:
    """Ein Label ist Text, kein Ziel: leer oder wie ein Pfad/eine Adresse aussehend wird abgewiesen.
    Faengt vertauschte `(label, href)`-Paare, die `_sicheres_ziel` sonst durchliesse."""
    if not label.strip():
        raise ValueError("Label darf nicht leer sein")
    if label.lstrip().startswith(("/", "#", "?")) or "://" in label:
        raise ValueError(
            f"Label {label!r} sieht wie ein Ziel aus - Reihenfolge ist (label, href)"
        )
    return label


_ID_MUSTER = re.compile(r"^[A-Za-z][A-Za-z0-9_:.-]*$")


class StatusPunktInput(BaseModel):
    """Status-Punkt (0.24.0): Symbol UND Wort, nie Farbe allein."""

    model_config = {"extra": "forbid", "frozen": True}

    stufe: Literal["ok", "warn", "alarm", "unbekannt"]
    wort: str = Field(min_length=1)


def _interner_pfad(v: str) -> str:
    """Nur ein interner absoluter Pfad: genau ein fuehrendes `/`, kein `//`, kein Backslash, keine
    Steuer- oder Leerzeichen. Schema-Ziele, Anker und relative Pfade fallen heraus."""
    v = v.strip()
    if not v.startswith("/") or v.startswith("//"):
        raise ValueError("href muss ein interner Pfad sein (genau ein fuehrendes '/')")
    if "\\" in v or any(ord(c) <= 32 or ord(c) == 127 for c in v):
        raise ValueError(
            "href darf weder Backslash noch Leer- oder Steuerzeichen enthalten"
        )
    return v


class KachelInput(BaseModel):
    """Kachel (0.24.0, streng): Kicker, EINE Aussage, hoechstens eine Zahl, genau ein Link.

    Die ganze Kachel ist ueber den einen Link klickbar. Dazu koennen Stand und Status-Punkt
    kommen, sonst nichts: kein freies HTML, keine Liste, keine Tabelle. Jedes Feld wird escapt.

    titel_id: id der Ueberschrift; die Kachel verweist per `aria-labelledby` darauf.
    aussage: ein Satz (vom Konsumenten nach Regeln gebildet).
    link: `(label, href)`; `href` nur interner absoluter Pfad.
    zahl: die eine grosse Zahl; ohne Zahl zeigt die Kachel keine.
    stand: Text der Stand-Zeile der Kachel (z. B. "Aktualisiert 14.11. 06:05").
    """

    model_config = {"extra": "forbid", "frozen": True}

    kicker: str = Field(min_length=1)
    aussage: str = Field(min_length=1)
    link: tuple[str, str]
    titel_id: str
    zahl: str | None = None
    stand: str | None = None
    status: StatusPunktInput | None = None

    @field_validator("aussage")
    @classmethod
    def _aussage_nicht_leer(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("aussage darf nicht leer sein")
        return v

    @field_validator("titel_id")
    @classmethod
    def _id_gueltig(cls, v: str) -> str:
        if not _ID_MUSTER.match(v):
            raise ValueError(
                "titel_id muss eine gueltige HTML-id sein (Buchstabe, dann [A-Za-z0-9_:.-])"
            )
        return v

    @field_validator("link")
    @classmethod
    def _link_intern(cls, v: tuple[str, str]) -> tuple[str, str]:
        label, href = v
        return (_label_gueltig(label), _interner_pfad(href))


class FortschrittInput(BaseModel):
    """Fortschritt (0.24.0): Anteil 0..1 als `role="progressbar"` mit Label."""

    model_config = {"extra": "forbid", "frozen": True}

    anteil: float = Field(ge=0, le=1)
    label: str = Field(min_length=1)
    label_id: str
    """id des sichtbaren Label-Spans; der Fortschrittsbalken verweist per `aria-labelledby` darauf
    (eindeutig je Seite, gueltige HTML-id)."""

    @field_validator("label_id")
    @classmethod
    def _id_gueltig(cls, v: str) -> str:
        if not _ID_MUSTER.match(v):
            raise ValueError("label_id muss eine gueltige HTML-id sein")
        return v


class StandZeileInput(BaseModel):
    """Stand-Zeile (0.24.0): "Aktualisiert 14.11. 06:05 · AMBER", optional mit "· veraltet".

    text: der fertige Stand-Text (der Konsument formatiert das Datum).
    tlp: Etikett hinter dem Text (z. B. "AMBER").
    stand_iso + takt_minuten: nur zusammen. Das DS-Skript haengt "· veraltet" an, wenn der Stand
        (ISO-8601 MIT Zone) aelter ist als das Doppelte des Takts.
    """

    model_config = {"extra": "forbid", "frozen": True}

    text: str = Field(min_length=1)
    tlp: str | None = Field(default=None, min_length=1)
    stand_iso: str | None = None
    takt_minuten: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _stand_und_takt(self) -> StandZeileInput:
        if (self.stand_iso is None) != (self.takt_minuten is None):
            raise ValueError("stand_iso und takt_minuten gibt es nur zusammen")
        if self.stand_iso is not None:
            try:
                moment = datetime.fromisoformat(self.stand_iso)
            except ValueError as exc:
                raise ValueError(
                    f"stand_iso ist kein ISO-8601-Zeitpunkt: {exc}"
                ) from exc
            if moment.tzinfo is None:
                raise ValueError("stand_iso braucht eine Zeitzone (z. B. +01:00)")
        return self


class FooterLink(BaseModel):
    """Ein Link im rechten Cluster der Footer-Schlusszeile."""

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    href: str = Field(min_length=1)


class FooterSegment(BaseModel):
    """Ein Segment der linken Identitaets-Zeile.

    Segmente werden in der Renderung mit einem `|`-Strich getrennt. Ist
    `slot_id` gesetzt, wird das Segment zu einem client-seitig gefuellten
    Hydration-Slot (z.B. Profil-Info aus /api/me); sonst ist es statischer Text.
    """

    model_config = {"extra": "forbid", "frozen": True}

    text: str = Field(min_length=1)
    slot_id: str | None = None


class FooterInput(BaseModel):
    """Schlanke einzeilige Seiten-Fusszeile (Spec §cld1-S19 / cld1-S21).

    Links eine Identitaets-Zeile aus `|`-getrennten Segmenten, rechts die
    Rechtslinks (`·`-getrennt) plus optionale Version. Tier-neutral — auf
    jeder Seite identisch.
    """

    model_config = {"extra": "forbid", "frozen": True}

    segments: list[FooterSegment] = Field(min_length=1)
    links: list[FooterLink] = Field(min_length=1)
    version: str | None = None


class ContentCardInput(BaseModel):
    """Generische Inhalts-Karte (Titel + Text, optional verlinkt + tier-getoent).

    title: Karten-Titel; wird zum Link-Text, wenn href gesetzt ist.
    body: Karten-Text.
    href: optionales Ziel — gesetzt macht die Karte klickbar (Titel als <a>).
    tier: optionale Tier-Familie; setzt die Akzent-Border (color.tier.<tier>.border).
    """

    model_config = {"extra": "forbid", "frozen": True}

    title: str = Field(min_length=1)
    body: str = Field(min_length=1)
    href: str | None = None
    tier: WebTier | None = None


class CardGridInput(BaseModel):
    """Responsives Karten-Raster.

    cards: mind. 1 Content-Card.
    columns: Spaltenzahl 1-4 (Default 3) — landet als CSS-Variable
             --mn-card-grid-cols, kein Hex.
    """

    model_config = {"extra": "forbid", "frozen": True}

    cards: list[ContentCardInput] = Field(min_length=1)
    columns: int = Field(default=3, ge=1, le=4)


class EmptyStateInput(BaseModel):
    """Ruhiger Leer-Zustand — "hier erscheint bald etwas", kein Baustellen-Schild.

    message: sichtbarer Hinweistext.
    tier:    optionale Tier-Familie für eine zarte farbliche Verankerung.
    """

    model_config = {"extra": "forbid", "frozen": True}

    message: str = Field(min_length=1)
    tier: WebTier | None = None


# ---------------------------------------------------------------------------
# Masthead (Web-Foundation, Design §10) — loest TopNav + BrandBar ab
# ---------------------------------------------------------------------------


class MastheadEmblem(BaseModel):
    """Hirn-Emblem links im Masthead, verlinkt (Home-Ruecksprung).

    src: Bild-URL (z.B. "/assets/logo-mkn2ndbrain-kopf.png").
    alt: Alt-Text fuer Screenreader.
    href: Ziel des Emblem-Links (z.B. "/start/").
    """

    model_config = {"extra": "forbid", "frozen": True}

    src: str = Field(min_length=1)
    alt: str = Field(min_length=1)
    href: str = Field(min_length=1)


class MastheadTierItem(BaseModel):
    """Ein Tier-Pill in Reihe 2 des Masthead (= ein Tier-Ziel)."""

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    href: str = Field(min_length=1)
    tier: WebTier
    active: bool = False


class MastheadChip(BaseModel):
    """Kontext-Chip rechts in Reihe 2 (z.B. Page-Tier 'Atelier · AMBER')."""

    model_config = {"extra": "forbid", "frozen": True}

    tier: WebTier
    label: str = Field(min_length=1)


class MastheadPost(BaseModel):
    """Post-Symbol rechts in Reihe 2 (0.37.0): Brief-Symbol mit Zahl, ganz links in der rechten Gruppe.

    href: nur ein interner absoluter Pfad. zahl: serverseitig bekannte Zahl (leer: kein Zaehler sichtbar).
    zahl_id: optionaler Hydration-Slot — der Konsument setzt die Zahl client-seitig in das Element mit dieser id.
    """

    model_config = {"extra": "forbid", "frozen": True}

    href: str
    label: str = Field(default="Post", min_length=1)
    zahl: int | None = Field(default=None, ge=0)
    zahl_id: str | None = None

    @field_validator("href")
    @classmethod
    def _href_intern(cls, v: str) -> str:
        return _interner_pfad(v)


class ProfilMenueEintrag(BaseModel):
    """Eigener Eintrag am Ende des Profil-Menues (0.36.0), in der Link-Gestaltung des Menues.

    href: nur ein interner absoluter Pfad. methode `post` macht den Eintrag zu einem Formular mit Absende-Knopf
    (`action=href`) — fuer Wege, die etwas aendern (Abmelden), nie ein GET-Link.
    """

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1)
    href: str
    methode: Literal["get", "post"] = "get"

    @field_validator("href")
    @classmethod
    def _href_intern(cls, v: str) -> str:
        return _interner_pfad(v)


class ProfilMenueInput(BaseModel):
    """Profil-Menue (0.24.0): „Darstellung“ (Automatisch · Hell · Dunkel) und der Link „Profil ansehen“.

    profil_href: nur ein interner absoluter Pfad (kein Schema, kein `//`, kein Backslash). Seit 0.36.0 optional:
    `eintraege` setzt eigene Eintraege ans Ende (nach „Profil ansehen“, falls gesetzt); mindestens eines von
    beiden ist Pflicht, ein Menue ohne Ausgang gibt es nicht.
    """

    model_config = {"extra": "forbid", "frozen": True}

    profil_href: str | None = None
    titel: str = Field(default="Darstellung", min_length=1)
    eintraege: tuple[ProfilMenueEintrag, ...] = ()

    @field_validator("profil_href")
    @classmethod
    def _href_intern(cls, v: str | None) -> str | None:
        return None if v is None else _interner_pfad(v)

    @model_validator(mode="after")
    def _ein_ausgang(self) -> ProfilMenueInput:
        if self.profil_href is None and not self.eintraege:
            raise ValueError(
                "Profil-Menue braucht profil_href oder mindestens einen Eintrag"
            )
        return self


class MastheadInput(BaseModel):
    """Editorialer Masthead (Design §10) — dunkler Kopf, zwei Reihen.

    Reihe 1 (Identitaet): Emblem + Wortmarke + optionales Editions-Datum.
    Reihe 2 (Tier-Navigation): Tier-Pills links, optionaler Kontext-Chip
    rechts, optional ein client-seitig gefuellter Hydration-Chip.

    Das helle Lokal-Band (reine Sub-Navigation) ist NICHT Teil des Masthead —
    es ist die separat gerenderte sub_nav-Komponente darunter.
    """

    model_config = {"extra": "forbid", "frozen": True}

    emblem: MastheadEmblem
    wordmark: str = Field(min_length=1)
    edition_date: str | None = None
    tier_items: list[MastheadTierItem] = Field(min_length=1)
    aria_label: str = Field(default="Hauptnavigation", min_length=1)
    context_chip: MastheadChip | None = None
    post: MastheadPost | None = None
    """Seit 0.37.0. Gesetzt → ein Post-Symbol mit Zahl steht ganz links im Kontext-Slot (Rechner und
    Handy), vor Kontext-Chip, Lade-Chip und Profil-Knopf."""
    user_chip_id: str | None = None
    """Optionaler Hydration-Slot. Gesetzt → ein Lade-Chip mit dieser id wird
    nach dem Kontext-Chip gerendert; eine App fuellt ihn client-seitig."""
    user_chip_label: str = "…"
    """Server-gerenderter Pre-Hydration-Text des Lade-Chips."""

    profil: ProfilMenueInput | None = None
    """Seit 0.24.0. Gesetzt → ein Profil-Knopf steht im Kontext-Slot (Rechner und Handy) und
    oeffnet `#profilmenue` (`render_profilmenue_html`, vom Konsumenten am Seitenende platziert).
    In der kompakten Form sind die Chips am Handy dann verborgen."""

    form: Literal["klassisch", "kompakt"] = "klassisch"
    """Seit 0.24.0. "kompakt": am Handy EINE Zeile `[Marke] Blicke · [Raum ▾] … [Profil]`;
    Markenzeile (Wortmarke, Datum) und Raum-Pillen sind dort verborgen."""
    blicke: int = 0
    """Seit 0.24.0, nur kompakt: die ersten `blicke` Eintraege von `tier_items` sind die
    Blicke (Start, Heute); die uebrigen sind Raum-Pillen (am Handy verborgen)."""
    raum_schalter: str | None = None
    """Seit 0.24.0, nur kompakt: Text des Raum-Schalters am Handy (Name des aktiven Raums
    oder "Räume"). Er steht doppelt im HTML — Knopf fuer `#raumplan` (popover) und
    Rueckfall-Link auf `#raumplan`."""

    @model_validator(mode="after")
    def _kompakte_felder(self) -> MastheadInput:
        if self.form == "klassisch":
            if self.blicke != 0 or self.raum_schalter is not None:
                raise ValueError(
                    'blicke und raum_schalter gibt es nur mit form="kompakt"'
                )
        elif not 0 <= self.blicke <= len(self.tier_items):
            raise ValueError(
                "blicke muss zwischen 0 und der Zahl der tier_items liegen"
            )
        if self.raum_schalter is not None and not self.raum_schalter.strip():
            raise ValueError("raum_schalter darf nicht leer sein")
        return self


class RaumplanRaum(BaseModel):
    """Ein Raum im Raumplan (0.24.0): Name, Zweck, Reiter und optional Gruppen.

    `reiter` und die Reiter der `gruppen` sind `(label, href)`-Paare; `gruppen` ist eine Liste
    `(gruppenname, [(label, href), ...])`. Alle `href`: interner oder relativer Pfad, kein Schema.
    """

    model_config = {"extra": "forbid", "frozen": True}

    slug: str = Field(min_length=1)
    label: str = Field(min_length=1)
    href: str
    zweck: str
    reiter: list[tuple[str, str]]
    gruppen: list[tuple[str, list[tuple[str, str]]]] | None = None

    @model_validator(mode="after")
    def _ziele_sicher(self) -> RaumplanRaum:
        _sicheres_ziel(self.href)
        for label, href in self.reiter:
            _label_gueltig(label)
            _sicheres_ziel(href)
        for name, reiter in self.gruppen or []:
            _label_gueltig(name)
            for label, href in reiter:
                _label_gueltig(label)
                _sicheres_ziel(href)
        return self


class RaumplanInput(BaseModel):
    """Raumplan (0.24.0): die Handy-Form der Raumleiste — Raeume mit Zweck und Reitern."""

    model_config = {"extra": "forbid", "frozen": True}

    raeume: list[RaumplanRaum] = Field(min_length=1)
    titel: str = Field(default="Alle Räume", min_length=1)


# ---------------------------------------------------------------------------
# Verlauf-Chart (0.17.0) — Zeitreihen-Diagramm auf Apache ECharts
# ---------------------------------------------------------------------------


class VerlaufPunkt(BaseModel):
    """Ein Messpunkt: Zeitpunkt (Tag oder Zeitstempel) und Wert.

    t: `date` fuer Tageswerte, `datetime` fuer Zeitpunkt-Werte. Ein `datetime`
       ohne Zeitzone wird als Europe/Berlin gelesen.
    wert: endliche Zahl (NaN/Infinity sind in JSON nicht darstellbar).
    """

    model_config = {"extra": "forbid", "frozen": True}

    t: date | datetime
    wert: float = Field(allow_inf_nan=False)

    @field_validator("t")
    @classmethod
    def _t_berlin(cls, t: date | datetime) -> date | datetime:
        return zeit_als_berlin(t)


class VerlaufReihe(BaseModel):
    """Eine Linie im Diagramm.

    label: Name in Legende und Tooltip (1..40 Zeichen).
    punkte: Messpunkte; darf leer sein (die Achse steht auch ohne Daten).
    art: "messung" = durchgezogene Linie, "gleitend" = gestrichelte Glaettung.
    achse: "links" (Default) oder "rechts" (0.18.0) — liegt eine Reihe rechts, bekommt
       das Diagramm eine zweite Werteachse mit eigener Skala (z.B. 7-Tage-Summen neben
       Tageswerten). Beide Achsen tragen dieselbe Einheit (`VerlaufChartInput.einheit`).
    """

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1, max_length=40)
    punkte: list[VerlaufPunkt]
    art: Literal["messung", "gleitend"] = "messung"
    achse: Literal["links", "rechts"] = "links"


class VerlaufMarkierung(BaseModel):
    """Senkrechte Marke (Ereignis) im Diagramm: Zeitpunkt und kurze Beschriftung."""

    model_config = {"extra": "forbid", "frozen": True}

    t: date | datetime
    label: str = Field(min_length=1, max_length=30)

    @field_validator("t")
    @classmethod
    def _t_berlin(cls, t: date | datetime) -> date | datetime:
        return zeit_als_berlin(t)


class VerlaufChartInput(BaseModel):
    """API-Contract fuer render_verlauf_chart_html() / verlauf_chart_option().

    titel / einheit: Ueberschrift (1..80) und Einheit der Werteachse (0..16).
    reihen: 1..4 Linien; Punkte ausserhalb von `von`..`bis` werden nicht gezeichnet.
       Die erste Reihe liegt auf der linken Achse (sie traegt Zielband, Marken und
       die Beschreibung); weitere duerfen `achse="rechts"` haben (0.18.0).
    von / bis: sichtbares Zeitfenster (ganze Tage, `bis` einschliesslich); die
       Zeitachse steht auch ohne Punkte. Es gilt von < bis.
    zielband_min / zielband_max: optionales Band; beide oder keins, min <= max.
    markierungen: hoechstens 12 senkrechte Ereignis-Marken.
    dezimalstellen: Nachkommastellen in Achse und Tooltip (0..3).
    hoehe: Flaechenhoehe in px, nur feste Stufen (das CSS kennt je Stufe eine
       Klasse; ein `style=`-Attribut gibt es bewusst nie).
    beschreibung: aria-label der Flaeche; ohne Angabe liefert
       `beschreibung_text()` einen Text aus Titel, Einheit, Letztstand, Zeitraum.
    form: "linie" (Default) oder "spanne" (0.40.0) — zwei Messreihen, die zusammen
       gemessen werden (oberer und unterer Wert): je Zeitpunkt ein senkrechter Strich
       zwischen beiden Werten statt zweier Linien. Genau zwei Reihen, die erste ist
       der obere Wert.
    """

    model_config = {"extra": "forbid", "frozen": True}

    titel: str = Field(min_length=1, max_length=80)
    einheit: str = Field(max_length=16)
    reihen: list[VerlaufReihe] = Field(min_length=1, max_length=4)
    von: date
    bis: date
    zielband_min: float | None = Field(default=None, allow_inf_nan=False)
    zielband_max: float | None = Field(default=None, allow_inf_nan=False)
    markierungen: list[VerlaufMarkierung] = Field(default_factory=list, max_length=12)
    dezimalstellen: int = Field(default=1, ge=0, le=3)
    hoehe: Literal[180, 220, 260, 320, 400, 600] = 260
    beschreibung: str | None = None
    form: Literal["linie", "spanne"] = "linie"

    @model_validator(mode="after")
    def _fenster_und_zielband(self) -> VerlaufChartInput:
        if self.von >= self.bis:
            raise ValueError("von muss vor bis liegen")
        if self.form == "spanne" and (
            len(self.reihen) != 2
            or any(r.art != "messung" or r.achse != "links" for r in self.reihen)
        ):
            raise ValueError(
                'form "spanne" braucht genau zwei Messreihen auf der linken Achse '
                "(oberer Wert, unterer Wert)"
            )
        if self.reihen[0].achse != "links":
            raise ValueError(
                "die erste Reihe liegt auf der linken Achse (sie traegt Zielband, "
                "Marken und Beschreibung)"
            )
        if (self.zielband_min is None) != (self.zielband_max is None):
            raise ValueError("Zielband braucht Minimum und Maximum (beide oder keins)")
        if self.zielband_min is not None and self.zielband_min > self.zielband_max:
            raise ValueError("Zielband: Minimum darf das Maximum nicht uebersteigen")
        return self

    def beschreibung_text(self) -> str:
        """aria-label: die explizite `beschreibung`, sonst ein Satz aus den Daten.

        Der Default nennt Titel, Einheit, den juengsten Punkt der ERSTEN Reihe im
        Fenster (mit Datum) und den Zeitraum — ein Screenreader-Nutzer erfaehrt
        so den Stand, ohne das Diagramm zu sehen.
        """
        if self.beschreibung is not None:
            return self.beschreibung
        kopf = f"{self.titel} ({self.einheit})" if self.einheit else self.titel
        zeitraum = f"{datum_de(self.von)} bis {datum_de(self.bis)}"
        im_fenster = [
            p
            for p in self.reihen[0].punkte
            if self.von <= berlin_wanduhr(p.t).date() <= self.bis
        ]
        if not im_fenster:
            return f"{kopf}: keine Werte im Zeitraum {zeitraum}."
        letzter = max(im_fenster, key=lambda p: berlin_wanduhr(p.t))
        wert = zahl_de(letzter.wert, self.dezimalstellen)
        mit_einheit = f"{wert} {self.einheit}" if self.einheit else wert
        return (
            f"{kopf}: zuletzt {mit_einheit} am {datum_de(letzter.t)}, "
            f"Zeitraum {zeitraum}."
        )


# ---------------------------------------------------------------------------
# Strecken-Verlauf (0.26.0) — Diagramm mit Streckenachse (km) auf Apache ECharts
# ---------------------------------------------------------------------------

#: Hoechstens so viele Punkte je Reihe (eine Reihe im 50-m-Schritt reicht so bis 250 km).
STRECKEN_PUNKTE_MAX = 5000


class StreckenPunkt(BaseModel):
    """Ein Wert an einer Stelle der Strecke.

    x: Strecke ab Beginn in km (>= 0, endlich).
    wert: endliche Zahl oder ``None`` — ``None`` ist eine Luecke (z. B. eine Pause) und wird
       nie als Wert gezeichnet.
    """

    model_config = {"extra": "forbid", "frozen": True}

    x: float = Field(ge=0, allow_inf_nan=False)
    wert: float | None = Field(allow_inf_nan=False)


class StreckenReihe(BaseModel):
    """Eine Linie ueber die Strecke.

    label: Name in Legende und Tooltip (1..40 Zeichen).
    punkte: nach ``x`` aufsteigend (gleiche Stelle erlaubt); darf leer sein.
    art: "messung" = durchgezogen, "gleitend" = gestrichelte Glaettung.
    """

    model_config = {"extra": "forbid", "frozen": True}

    label: str = Field(min_length=1, max_length=40)
    punkte: list[StreckenPunkt] = Field(max_length=STRECKEN_PUNKTE_MAX)
    art: Literal["messung", "gleitend"] = "messung"

    @model_validator(mode="after")
    def _aufsteigend(self) -> StreckenReihe:
        if any(b.x < a.x for a, b in zip(self.punkte, self.punkte[1:])):
            raise ValueError("punkte muessen nach x aufsteigend sein")
        return self


class StreckenVerlaufInput(BaseModel):
    """API-Contract fuer render_strecken_verlauf_html() / strecken_verlauf_option().

    Wie ``VerlaufChartInput``, aber die waagerechte Achse ist eine Strecke in km (Zahl ab 0),
    keine Zeit — eine Pause erscheint so nicht als Strecke.

    titel / einheit: Ueberschrift (1..80) und Einheit der Werteachse (0..16).
    reihen: 1..2 Linien auf derselben Werteachse.
    invertiert: Werteachse umgekehrt (kleiner Wert oben) — fuer ein Tempo in min/km, bei
       dem weniger schneller ist.
    wertformat: "zahl" (deutsch, ``dezimalstellen``) oder "min_sek" (Wert in Sekunden,
       angezeigt als Minuten:Sekunden, z. B. 330 -> „5:30“).
    dezimalstellen: Nachkommastellen fuer "zahl" (0..3).
    bis_km: Ende der Streckenachse (> 0); ohne Angabe der groesste ``x`` (ohne Punkte 1 km).
       Kein Punkt darf dahinter liegen.
    hoehe: Flaechenhoehe in px, nur feste Stufen (CSS-Klasse je Stufe, nie ``style=``).
    beschreibung: aria-label der Flaeche; ohne Angabe ``beschreibung_text()``.
    """

    model_config = {"extra": "forbid", "frozen": True}

    titel: str = Field(min_length=1, max_length=80)
    einheit: str = Field(max_length=16)
    reihen: list[StreckenReihe] = Field(min_length=1, max_length=2)
    invertiert: bool = False
    wertformat: Literal["zahl", "min_sek"] = "zahl"
    dezimalstellen: int = Field(default=1, ge=0, le=3)
    bis_km: float | None = Field(default=None, gt=0, allow_inf_nan=False)
    hoehe: Literal[180, 220, 260, 320, 400, 600] = 260
    beschreibung: str | None = None

    @model_validator(mode="after")
    def _achsenende(self) -> StreckenVerlaufInput:
        if self.bis_km is not None and self.letzte_stelle() > self.bis_km:
            raise ValueError("bis_km liegt vor dem letzten Punkt")
        return self

    def letzte_stelle(self) -> float:
        """Groesster ``x`` ueber alle Reihen (0 ohne Punkte)."""
        return max((p.x for r in self.reihen for p in r.punkte), default=0.0)

    def achsenende(self) -> float:
        """Ende der Streckenachse: ``bis_km``, sonst der letzte Punkt, ohne Punkte 1 km."""
        if self.bis_km is not None:
            return self.bis_km
        return self.letzte_stelle() or 1.0

    def hat_werte(self) -> bool:
        """Ob mindestens ein Punkt einen Wert traegt (nur Luecken zaehlen nicht)."""
        return any(p.wert is not None for r in self.reihen for p in r.punkte)

    def beschreibung_text(self) -> str:
        """aria-label: die explizite ``beschreibung``, sonst Titel, Einheit und Laenge."""
        if self.beschreibung is not None:
            return self.beschreibung
        kopf = f"{self.titel} ({self.einheit})" if self.einheit else self.titel
        if not self.hat_werte():
            return f"{kopf}: keine Werte."
        return f"{kopf}, {zahl_de_kurz(self.achsenende(), 2)} km."


# ---------------------------------------------------------------------------
# Streckenform (0.26.0) — Linie einer Strecke als Server-SVG
# ---------------------------------------------------------------------------

#: Hoechstens so viele Punkte je Form.
STRECKENFORM_PUNKTE_MAX = 600


class StreckenformInput(BaseModel):
    """API-Contract fuer render_streckenform_svg().

    punkte: (x, y) auf dem Raster ``0..raster``, y nach oben (Norden oben), in der
       Reihenfolge der Strecke; 2..600 Punkte. Die Form ist vorab normiert — die Komponente
       kennt keine Lage und keinen Massstab und zeichnet keine Karte.
    raster: Kantenlaenge des Rasters (10..10000, Standard 1000) = ``viewBox``.
    beschreibung: aria-label (1..200 Zeichen).
    """

    model_config = {"extra": "forbid", "frozen": True}

    punkte: list[tuple[int, int]] = Field(
        min_length=2, max_length=STRECKENFORM_PUNKTE_MAX
    )
    raster: int = Field(default=1000, ge=10, le=10000)
    beschreibung: str = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def _im_raster(self) -> StreckenformInput:
        for nr, (x, y) in enumerate(self.punkte):
            if not (0 <= x <= self.raster and 0 <= y <= self.raster):
                raise ValueError(f"Punkt {nr} liegt ausserhalb des Rasters")
        return self


# Desk (0.39.0). Inhalte sind Text oder ein weiterer Vertrag, nie HTML.
class _DeskInput(BaseModel):
    model_config = {
        "extra": "forbid",
        "frozen": True,
        "str_strip_whitespace": True,
        "str_min_length": 1,
        "allow_inf_nan": False,
    }


class KiKnopfInput(_DeskInput):
    bezug: str
    art: str
    kontext: str | None = None
    klein: bool = False


class BlattInput(_DeskInput):
    """Blatt (0.45.0): kurze Eingabe am Knopf. kennung: DOM-id, auf der Seite einmalig, `data-blatt-auf` am Knopf
    nennt sie. fest: Wort des Hauptknopfs. breit: 26 statt 20 rem."""

    kennung: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")
    titel: str
    fest: str = "Festhalten"
    breit: bool = False


class BlattWahlInput(_DeskInput):
    """Auswahl im Blatt, höchstens einer an. name: Feldname in den Daten. label: Name für die Vorlesehilfe."""

    name: str
    label: str
    chips: tuple[AuswahlChipInput, ...] = Field(min_length=2)

    @model_validator(mode="after")
    def _eine_wahl(self) -> BlattWahlInput:
        if sum(chip.an for chip in self.chips) > 1:
            raise ValueError("Höchstens ein Chip einer Auswahl ist an.")
        if len({chip.wert for chip in self.chips}) < len(self.chips):
            raise ValueError("Jeder Chip einer Auswahl hat einen eigenen Wert.")
        return self


class RueckmeldungInput(_DeskInput):
    """Rückmeldezeile (0.45.0). platz: Die Höhe einer Zeile bleibt auch leer frei, beim Erscheinen rückt nichts."""

    platz: bool = False


class LeerzeileInput(_DeskInput):
    """Leerer Abschnitt als eine Zeile (0.45.0). wort: leise rechts, etwa „noch nichts“. form: was hier sonst steht.
    kennung: DOM-id für Sprungziele. ebene: Stufe der Überschrift."""

    titel: str
    wort: str
    form: Literal["karte", "aufklapper"] = "karte"
    kennung: str | None = Field(default=None, pattern=r"^[A-Za-z][A-Za-z0-9_-]*$")
    ebene: Literal[2, 3] = 2


class AnhangInput(_DeskInput):
    """adresse: interner Pfad der Annahme. zweck: Wort für die Annahme. mb: Grenze je Datei; ohne sie bleibt die
    Büroklammer verborgen, bis die Anwendung `data-mb` setzt. dateien: Grenze je Sendung."""

    adresse: str
    zweck: str
    mb: int | None = Field(default=None, gt=0)
    dateien: int = Field(default=8, gt=0)

    @field_validator("adresse")
    @classmethod
    def _adresse_intern(cls, v: str) -> str:
        return _interner_pfad(v)


class KreisInput(_DeskInput):
    n: int = Field(ge=0, strict=True)
    m: int = Field(gt=0, strict=True)
    teile: tuple[Literal["fertig", "dran", "offen"], ...] = ()
    groesse: Literal["gross", "mittel", "klein"] = "gross"
    label: str = "Heute geschafft"

    @model_validator(mode="after")
    def _teile_pruefen(self) -> KreisInput:
        if self.n > self.m:
            raise ValueError("n darf m nicht übersteigen")
        if self.teile and (
            len(self.teile) != self.m or self.teile.count("fertig") != self.n
        ):
            raise ValueError("Kreis und Teile müssen denselben Stand zeigen")
        return self


class ZiellinieInput(_DeskInput):
    start: float
    heute: float
    ziel: float
    etappen: tuple[float, ...] = ()
    einheit: str | None = None

    @model_validator(mode="after")
    def _reihenfolge(self) -> ZiellinieInput:
        werte = (self.start, *self.etappen, self.ziel)
        if not (min(werte) <= self.heute <= max(werte)) or not all(
            a < b if self.start < self.ziel else a > b for a, b in zip(werte, werte[1:])
        ):
            raise ValueError(
                "Etappen geordnet und heute zwischen Start und Ziel angeben"
            )
        return self


class Etappe(_DeskInput):
    titel: str
    stand: Literal["fertig", "jetzt", "offen"]
    nebenzeile: str | None = None


class EtappenlinieInput(_DeskInput):
    etappen: tuple[Etappe, ...] = Field(min_length=2)
    klein: bool = False


class WochenkaestchenInput(_DeskInput):
    wochen: tuple[bool, ...] = Field(min_length=1)
    label: str


class DeskKnopf(_DeskInput):
    label: str
    aktion: str
    form: Literal["normal", "haupt", "still"] = "normal"


class Listenzeile(_DeskInput):
    titel: str
    nebenzeile: str | None = None
    datum: str | None = None
    knopf: DeskKnopf | None = None
    bezug: str | None = None

    @model_validator(mode="after")
    def _rechts(self) -> Listenzeile:
        if self.datum and self.knopf:
            raise ValueError("Rechts steht entweder ein Datum oder ein Knopf")
        return self


class ListeInput(_DeskInput):
    zeilen: tuple[Listenzeile, ...]


class SchrittInput(_DeskInput):
    titel: str
    warum: str
    knoepfe: tuple[DeskKnopf, ...] = ()
    knoepfe_oben: bool = False
    klein: bool = False
    bezug: str | None = None


class BuehneInput(_DeskInput):
    bild: str
    alt: str = Field(default="", min_length=0)
    titel: str
    text: str | None = None
    kreis: KreisInput | None = None
    schritte: tuple[SchrittInput, ...] = ()
    bezug: str | None = None

    @field_validator("bild")
    @classmethod
    def _bildpfad(cls, v: str) -> str:
        return _sicheres_ziel(v)


class AnzeigeInput(_DeskInput):
    zahl: str
    satz: str
    titel: str | None = None
    bezug: str | None = None


class KarteInput(_DeskInput):
    titel: str
    nebenzeile: str | None = None
    inhalt: tuple[
        KreisInput
        | ZiellinieInput
        | EtappenlinieInput
        | WochenkaestchenInput
        | ListeInput
        | SchrittInput,
        ...,
    ] = ()
    bezug: str | None = None
