"""Desk im Browser, einschließlich externer Dateien unter strenger CSP."""

import pytest

from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

expect = pytest.importorskip("playwright.sync_api").expect


def _seite(browser, tmp_path, breite, schema, inhalt, finger=False, skript=""):
    (tmp_path / "desk.css").write_text(w.render_desk_css(), encoding="utf-8")
    (tmp_path / "ki.js").write_text(w.render_ki_knopf_js(), encoding="utf-8")
    datei = tmp_path / "index.html"
    datei.write_text(
        '<!doctype html><html lang="de"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width">'
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self'; connect-src 'none'\">"
        f'<link rel="stylesheet" href="desk.css"><script defer src="ki.js" {skript}></script>'
        f"</head><body>{inhalt}</body></html>",
        encoding="utf-8",
    )
    page = browser.new_page(
        viewport={"width": breite, "height": 800},
        color_scheme=schema,
        has_touch=finger or breite < 500,
        is_mobile=finger or breite < 500,
        reduced_motion="reduce",
    )
    page.add_init_script("""window.verstoesse = [];
        document.addEventListener('securitypolicyviolation', e => verstoesse.push(e.violatedDirective))""")
    page.goto(datei.as_uri())
    return page


@pytest.mark.parametrize("breite,schema", [(393, "dark"), (1440, "light")])
def test_ki_tastatur_antwort_und_bestaetigung(browser, tmp_path, breite, schema):
    knopf = w.render_ki_knopf_html(
        c.KiKnopfInput(bezug='a"b', art="seite", kontext="<Test>")
    )
    page = _seite(browser, tmp_path, breite, schema, knopf)
    try:
        auf = page.locator(".mn-ki__auf")
        if breite == 393:
            assert auf.evaluate("""e => {
                const b=e.getBoundingClientRect();
                return [-21,21].every(y=>e.contains(document.elementFromPoint(b.x+b.width/2,b.y+b.height/2+y)));
            }""")
        auf.focus()
        page.keyboard.press("Enter")
        dialog = page.get_by_role("dialog")
        text = dialog.get_by_role("textbox")
        box = dialog.bounding_box()
        if breite == 393:
            # Am Finger springt nichts ins Feld (sonst öffnet die Tastatur); das Blatt hängt oben.
            expect(dialog).to_be_focused()
            assert box["y"] == 0 and box["width"] == 393
        else:
            expect(text).to_be_focused()
            assert box["width"] <= 360 and box["y"] < 100
        page.keyboard.press("Tab")
        assert dialog.evaluate("d=>d.contains(document.activeElement)")
        dialog.get_by_text("Gut so", exact=True).click()
        expect(text).to_have_value("Gut so")
        page.keyboard.press("Escape")
        expect(auf).to_be_focused()
        auf.click()
        expect(text).to_have_value("Gut so")
        page.evaluate("""document.addEventListener('mn-ki-senden', e=>{
          e.preventDefault();
          window.empfang=e.detail;
        })""")
        text.press("Control+Enter")
        status = dialog.get_by_role("status")
        expect(status).to_have_text("wird gesendet")
        expect(dialog.get_by_text("Senden", exact=True)).to_be_disabled()
        assert page.evaluate("[empfang.art,empfang.bezug,empfang.text]") == [
            "seite",
            'a"b',
            "Gut so",
        ]
        page.evaluate("empfang.fertig(false)")
        expect(status).to_have_text("nicht angekommen")
        expect(text).to_have_value("Gut so")
        dialog.get_by_text("Senden", exact=True).click()
        page.evaluate("empfang.fertig(true)")
        expect(status).to_have_text("angekommen")
        expect(text).to_have_value("")
        assert page.evaluate("verstoesse") == []
    finally:
        page.close()


def test_ki_am_tablet_oben_ohne_tastatur(browser, tmp_path):
    """Knopf weit unten, Finger: Das Feld steht im oberen Teil und nur ein Tippen hinein holt die Tastatur."""
    html = w.render_ki_knopf_html(c.KiKnopfInput(bezug="z", art="zeile", klein=True))
    platz = "<br>" * 60
    page = _seite(browser, tmp_path, 1180, "light", platz + html + platz, finger=True)
    try:
        auf = page.locator(".mn-ki__auf")
        auf.scroll_into_view_if_needed()
        vorher = page.evaluate("scrollY")
        auf.click()
        dialog, text = page.get_by_role("dialog"), page.get_by_role("textbox")
        expect(dialog).to_be_focused()
        box = dialog.bounding_box()
        assert box["y"] >= 0 and box["y"] + box["height"] <= 800 * 0.4
        dialog.get_by_text("Gut so", exact=True).click()
        expect(text).to_have_value("Gut so")
        expect(text).not_to_be_focused()
        dialog.get_by_text("Anders, nämlich …", exact=True).click()
        expect(text).to_be_focused()
        assert (
            float(text.evaluate("e => parseFloat(getComputedStyle(e).fontSize)")) >= 16
        )
        assert page.evaluate("scrollY") == vorher and dialog.bounding_box() == box
    finally:
        page.close()


def test_ki_lokales_diktat_ohne_empfaenger(browser, tmp_path):
    html = w.render_ki_knopf_html(c.KiKnopfInput(bezug="z", art="zeile", klein=True))
    page = _seite(browser, tmp_path, 393, "light", html * 2)
    try:
        page.evaluate("""() => {window.SpeechRecognition = class {
          set processLocally(wert) { window.lokal=wert; }
          start() {
            this.onresult({results:[[{transcript:'Gut so'}]]});
            this.onend();
          }
        }}""")
        page.locator(".mn-ki__auf").last.click()
        page.get_by_text("Diktieren", exact=True).last.click()
        assert page.evaluate("lokal") is True
        page.get_by_role("button", name="Senden").click()
        expect(page.get_by_role("status")).to_have_text("nicht angekommen")
        expect(page.get_by_role("textbox")).to_have_value("Gut so")
        page.get_by_role("button", name="Schließen").click()
        page.locator(".mn-ki__auf").first.click()
        expect(page.get_by_role("textbox")).to_have_value("")
    finally:
        page.close()


_AUFNAHME = """() => {
  window.mikro = {an: 0, aus: 0};
  Object.defineProperty(navigator, 'mediaDevices', {value: {getUserMedia: async () => {
    if (window.gesperrt) throw new DOMException('', 'NotAllowedError');
    mikro.an++;
    return {getTracks: () => [{stop() { mikro.aus++; }}]};
  }}});
  window.MediaRecorder = class {
    mimeType = 'audio/mp4';
    state = 'inactive';
    start() { this.state = 'recording'; }
    stop() { this.state = 'inactive'; this.ondataavailable({data: new Blob(['ton'])}); this.onstop(); }
  };
}"""
_EMPFANG = """document.addEventListener('mn-ki-umschrift', e => {
  e.preventDefault();
  window.ton = e.detail;
})"""
_MIT_AUFNAHME = (
    'data-sprache="aufnahme" data-sprach-hinweis="Bleibt auf dem eigenen Server."'
)


def _aufnahmeseite(browser, tmp_path, skript=_MIT_AUFNAHME, breite=393):
    html = w.render_ki_knopf_html(c.KiKnopfInput(bezug="b1", art="karte"))
    page = _seite(browser, tmp_path, breite, "light", html, skript=skript)
    page.evaluate(_AUFNAHME)
    return page


def test_ki_aufnahme_nur_wenn_die_anwendung_sie_erlaubt(browser, tmp_path):
    """Ohne Angabe bleibt der Dialog, wie er war. Die Angabe wirkt auch, wenn sie erst nach dem Laden kommt."""
    page = _aufnahmeseite(browser, tmp_path, skript="")
    try:
        page.locator(".mn-ki__auf").click()
        knopf = page.locator("[data-aufnehmen]")
        expect(page.locator("textarea")).to_be_editable()
        expect(knopf).to_have_count(0)
        page.get_by_text("Schließen", exact=True).click()
        page.evaluate(
            "document.querySelector('script[src]').dataset.sprache = 'aufnahme'"
        )
        page.locator(".mn-ki__auf").click()
        expect(knopf).to_have_text("Aufnehmen")
        assert page.evaluate("mikro.an") == 0
    finally:
        page.close()


def test_ki_aufnahme_haengt_die_umschrift_an_den_getippten_text(browser, tmp_path):
    page = _aufnahmeseite(browser, tmp_path)
    try:
        page.evaluate(_EMPFANG)
        page.locator(".mn-ki__auf").click()
        dialog, text = page.get_by_role("dialog"), page.locator("textarea")
        knopf, senden = page.locator("[data-aufnehmen]"), page.locator("[data-senden]")
        knopf.click()
        expect(knopf).to_have_text("Beenden")
        expect(page.get_by_role("status")).to_contain_text("höchstens 10 Minuten")
        expect(page.get_by_role("status")).to_contain_text(
            "Bleibt auf dem eigenen Server."
        )
        # Ein Tipp neben das Blatt kostet keine Aufnahme.
        page.mouse.click(200, 780)
        expect(dialog).to_be_visible()
        text.fill("Vorher")
        expect(senden).to_be_disabled()
        knopf.click()
        expect(knopf).to_have_text("Abbrechen")
        assert page.evaluate(
            "[ton.bezug, ton.art, ton.aufnahme.size, ton.aufnahme.type, ton.signal.aborted, mikro.aus]"
        ) == ["b1", "karte", 3, "audio/mp4", False, 1]
        text.fill("Vorher getippt.")
        page.evaluate("ton.fertig(' Dann gesprochen. ', 'Der Schluss fehlt.')")
        expect(text).to_have_value("Vorher getippt. Dann gesprochen.")
        expect(page.get_by_role("status")).to_have_text("Der Schluss fehlt.")
        expect(knopf).to_have_text("Aufnehmen")
        expect(senden).to_be_enabled()
        page.evaluate("ton.fertig('doppelt')")
        expect(text).to_have_value("Vorher getippt. Dann gesprochen.")
        assert page.evaluate("verstoesse") == []
    finally:
        page.close()


@pytest.mark.parametrize("breite", [360, 393, 1280])
def test_ki_aufnahme_haelt_die_knoepfe_in_einer_reihe(browser, tmp_path, breite):
    """Die lange Statuszeile steht unter den Knöpfen: daneben blieb ihr die Breite eines Zeichens."""
    page = _aufnahmeseite(browser, tmp_path, breite=breite)
    try:
        page.locator(".mn-ki__auf").click()
        knopf, senden = page.locator("[data-aufnehmen]"), page.locator("[data-senden]")
        status = page.get_by_role("status")
        ruhe = knopf.bounding_box(), senden.bounding_box()
        assert ruhe[0]["y"] == ruhe[1]["y"]
        knopf.click()
        expect(status).to_contain_text("Bleibt auf dem eigenen Server.")
        assert senden.bounding_box() == ruhe[1]
        assert knopf.bounding_box()["y"] == ruhe[0]["y"]
        box = status.bounding_box()
        assert box["y"] >= ruhe[1]["y"] + ruhe[1]["height"]
        assert box["height"] < 70
    finally:
        page.close()


@pytest.mark.parametrize("fall", ["gesperrt", "ohne_empfaenger", "nichts", "abbruch"])
def test_ki_aufnahme_ausfall_laesst_das_schreiben_frei(browser, tmp_path, fall):
    page = _aufnahmeseite(browser, tmp_path)
    try:
        if fall == "gesperrt":
            page.evaluate("window.gesperrt = true")
        elif fall != "ohne_empfaenger":
            page.evaluate(_EMPFANG)
        page.locator(".mn-ki__auf").click()
        text, knopf = page.locator("textarea"), page.locator("[data-aufnehmen]")
        text.fill("Getippt")
        knopf.click()
        if fall != "gesperrt":
            expect(knopf).to_have_text("Beenden")
            knopf.click()
        if fall == "nichts":
            page.evaluate("ton.fertig('')")
        elif fall == "abbruch":
            knopf.click()
            assert page.evaluate("ton.signal.aborted")
            page.evaluate("ton.fertig('zu spät')")
        expect(knopf).to_have_text("Aufnehmen")
        satz = {
            "gesperrt": "Mikrofon",
            "ohne_empfaenger": "nicht erreichbar",
            "nichts": "Nichts verstanden",
            "abbruch": "abgebrochen",
        }[fall]
        expect(page.get_by_role("status")).to_contain_text(satz)
        expect(text).to_have_value("Getippt")
        expect(page.locator("[data-senden]")).to_be_enabled()
    finally:
        page.close()


def test_ki_aufnahme_schliessen_verwirft_und_die_grenze_beendet(browser, tmp_path):
    page = _aufnahmeseite(
        browser, tmp_path, skript=_MIT_AUFNAHME + ' data-aufnahme-sekunden="1"'
    )
    try:
        page.evaluate(_EMPFANG)
        auf, knopf = page.locator(".mn-ki__auf"), page.locator("[data-aufnehmen]")
        auf.click()
        knopf.click()
        expect(knopf).to_have_text("Beenden")
        page.get_by_text("Schließen", exact=True).click()
        # Das Ereignis `close` kommt erst nach dem Tipp; danach ist das Mikrofon frei und nichts unterwegs.
        page.evaluate("""async () => {
          for (let i = 0; i < 100 && !mikro.aus; i++) await new Promise(r => setTimeout(r, 5));
        }""")
        assert page.evaluate("[mikro.aus, typeof ton]") == [1, "undefined"]
        auf.click()
        knopf.click()
        # Ohne weiteren Tipp: nach der Grenze wird umgeschrieben, was da ist.
        expect(knopf).to_have_text("Abbrechen")
        assert page.evaluate("[mikro.aus, ton.aufnahme.size]") == [2, 3]
    finally:
        page.close()


def test_liste_ab_achter_zeile_per_tastatur(seite_laden):
    liste = c.ListeInput(
        zeilen=[c.Listenzeile(titel=f"Blatt {i}", bezug=str(i)) for i in range(1, 10)]
    )
    ctx, page = seite_laden(w.render_liste_html(liste), w.render_desk_css())
    try:
        expect(page.locator("li:visible")).to_have_count(7)
        page.locator("summary").press("Enter")
        expect(page.locator("li:visible")).to_have_count(9)
        page.locator("summary").press("Space")
        expect(page.locator("li:visible")).to_have_count(7)
    finally:
        ctx.close()


def test_versalien_nur_auf_wunsch(seite_laden):
    klassen = [
        "kachel__kicker",
        "datei-zeile__kennung",
        "datei-zeile__etikett",
        "datei-zeile__neu",
        "kpi-card__label",
        "masthead__edition",
        "profilmenue__titel",
    ]
    html = "".join(f'<span class="mn-{k}">Text</span>' for k in klassen)
    css = "\n".join(
        f()
        for f in [
            w.render_kachel_css,
            w.render_datei_zeile_css,
            w.render_kpi_card_css,
            w.render_masthead_css,
            w.render_profilmenue_css,
            w.render_desk_css,
        ]
    )
    ctx, page = seite_laden(html, css)
    try:
        for wert in ("uppercase", "none", "uppercase"):
            assert page.locator("span").evaluate_all(
                "spans=>spans.map(s=>getComputedStyle(s).textTransform)"
            ) == [wert] * len(klassen)
            page.evaluate("document.body.classList.toggle('mn-ohne-versalien')")
    finally:
        ctx.close()


@pytest.mark.parametrize(
    "breite,anzahl,spalten",
    [(393, 2, 2), (393, 3, 2), (393, 4, 2), (1440, 3, 3), (1440, 5, 4)],
)
def test_raster_und_buehne(seite_laden, breite, anzahl, spalten):
    anzeige = w.render_anzeige_html(
        c.AnzeigeInput(
            titel="Übersicht", zahl="6", satz="Seiten sind fertig.", bezug="x"
        )
    )
    buehne = w.render_buehne_html(c.BuehneInput(bild="bild.svg", titel="Bühne"))
    ctx, page = seite_laden(
        buehne + f'<div class="mn-anzeigen">{anzeige * anzahl}</div>',
        w.render_desk_css(),
        breite,
    )
    try:
        assert (
            page.locator(".mn-anzeigen").evaluate(
                "e=>getComputedStyle(e).gridTemplateColumns.split(' ').length"
            )
            == spalten
        )
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
        bild = page.locator("img").bounding_box()
        assert bild["height"] == 152 if breite == 393 else bild["width"] == 352
    finally:
        ctx.close()


@pytest.mark.parametrize("schema", ["hell", "dunkel"])
def test_kontraste_und_schema_vorrang(seite_laden, schema):
    def leuchtdichte(rgb):
        linear = [
            x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
            for x in (v / 255 for v in rgb)
        ]
        return sum(a * b for a, b in zip(linear, (0.2126, 0.7152, 0.0722)))

    ctx, page = seite_laden('<div class="mn-desk"></div>', w.render_desk_css())
    try:
        page.emulate_media(color_scheme="dark" if schema == "hell" else "light")
        page.evaluate("s=>document.documentElement.dataset.schema=s", schema)
        werte = page.locator(".mn-desk").evaluate("""e => Object.fromEntries(
            ['text','meta','jetzt','fertig','offen','grund','ton'].map(name=>{
                e.style.color='var(--d-'+name+')';
                return [name,getComputedStyle(e).color.match(/[0-9]+/g).map(Number)];
            }))""")
        assert (leuchtdichte(werte["grund"]) > 0.5) == (schema == "hell")
        for hintergrund in ("grund", "ton"):
            for name in ("text", "meta", "jetzt", "fertig", "offen"):
                a, b = sorted(leuchtdichte(werte[k]) for k in (name, hintergrund))
                assert (b + 0.05) / (a + 0.05) >= (
                    3 if name in ("fertig", "offen") else 4.5
                ), name
    finally:
        ctx.close()
