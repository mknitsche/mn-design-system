"""Desk im Browser, einschließlich externer Dateien unter strenger CSP."""

import pytest

from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

expect = pytest.importorskip("playwright.sync_api").expect


def _seite(browser, tmp_path, breite, schema, inhalt, finger=False):
    (tmp_path / "desk.css").write_text(w.render_desk_css(), encoding="utf-8")
    (tmp_path / "ki.js").write_text(w.render_ki_knopf_js(), encoding="utf-8")
    datei = tmp_path / "index.html"
    datei.write_text(
        '<!doctype html><html lang="de"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width">'
        "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self'; connect-src 'none'\">"
        '<link rel="stylesheet" href="desk.css"><script defer src="ki.js"></script>'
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
