"""Blatt, Rückmeldezeile und Leerzeile (0.45.0) im Browser, unter strenger CSP."""

import pytest
from pydantic import ValidationError

from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

expect = pytest.importorskip("playwright.sync_api").expect

CHIPS = tuple(
    c.AuswahlChipInput(label=wort, wert=wort.lower())
    for wort in ("Treffen", "Telefonat", "Brief")
)
INHALT = (
    '<textarea class="mn-feld" name="text" rows="2" autocomplete="off" aria-label="Notiz"></textarea>'
    '<label class="mn-blatt__reihe">Tag <input class="mn-feld" type="date" name="tag"></label>'
    + w.render_blatt_wahl_html(
        c.BlattWahlInput(name="art", label="Wie Ihr Kontakt hattet", chips=CHIPS)
    )
)
WORT = '<input class="mn-feld" name="wort" autocomplete="off" aria-label="Schlagwort">'
STIL = """body{margin:0} main{position:relative;height:2400px}
button[data-blatt-auf]{position:absolute;height:28px;width:90px}
.links{left:40px;top:80px} .rechts{right:12px;top:80px} .unten{left:40px;top:700px}
.unten-rechts{right:12px;top:730px} .mitte{left:45%;top:330px} .ende{left:40px;bottom:4px}
.zeile{position:absolute;top:150px;left:40px}"""


def _knopf(ort, blatt="notiz", mehr=""):
    return (
        f'<button type="button" class="mn-knopf {ort}" data-blatt-auf="{blatt}" aria-haspopup="dialog" {mehr}>'
        f"{ort}</button>"
    )


KOERPER = (
    '<main class="mn-desk">'
    + "".join(
        _knopf(ort)
        for ort in ("links", "rechts", "unten", "unten-rechts", "mitte", "ende")
    )
    + f'<div class="zeile">{w.render_rueckmeldung_html()}<p id="danach">Eintrag</p></div></main>'
    + w.render_blatt_html(c.BlattInput(kennung="notiz", titel="Notiz"), INHALT)
    + w.render_blatt_html(
        c.BlattInput(kennung="wort", titel="Schlagwort", breit=True), WORT
    )
)


@pytest.fixture
def seite(browser, tmp_path):
    offen = []

    def bauen(breite=1440, hoehe=800, finger=False, koerper=KOERPER, schema="light"):
        (tmp_path / "desk.css").write_text(w.render_desk_css() + STIL, "utf-8")
        # Beides zusammen, wie bei Verwendern: Der Kern steht dann zweimal da und wirkt einmal.
        (tmp_path / "blatt.js").write_text(
            w.render_blatt_js() + w.render_ki_knopf_js() + w.render_rueckmeldung_js(),
            "utf-8",
        )
        datei = tmp_path / "index.html"
        datei.write_text(
            '<!doctype html><html lang="de"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width">'
            "<meta http-equiv=\"Content-Security-Policy\" content=\"default-src 'self'; connect-src 'none'\">"
            '<link rel="stylesheet" href="desk.css"><script defer src="blatt.js"></script>'
            f"</head><body>{koerper}</body></html>",
            "utf-8",
        )
        page = browser.new_page(
            viewport={"width": breite, "height": hoehe},
            has_touch=finger,
            is_mobile=finger,
            color_scheme=schema,
            reduced_motion="reduce",
        )
        page.add_init_script("""window.verstoesse = []; window.fest = [];
            document.addEventListener('securitypolicyviolation', e => verstoesse.push(e.violatedDirective))""")
        page.fehler = []
        page.on("pageerror", lambda f: page.fehler.append(str(f)))
        page.goto(datei.as_uri())
        offen.append(page)
        return page

    yield bauen
    for page in offen:
        assert page.evaluate("verstoesse") == []
        page.close()


def _annehmen(page, antwort="true"):
    """Empfänger der Anwendung; `antwort` ist JavaScript für `fertig(…)`, `null` antwortet erst später."""
    page.evaluate(f"""() => document.addEventListener('mn-blatt-fest', e => {{
        e.preventDefault();
        fest.push({{kennung: e.detail.kennung, auf: e.detail.auf.className, daten: Object.fromEntries(e.detail.daten)}});
        window.fertig = e.detail.fertig;
        const antwort = {antwort};
        if (antwort !== null) e.detail.fertig(antwort);
    }})""")


def _lage(page, ort):
    k, b = (
        page.locator(s).bounding_box()
        for s in (f"[data-blatt-auf].{ort}", "dialog[open]")
    )
    return k, b


@pytest.mark.parametrize("breite", [820, 1440])
@pytest.mark.parametrize("ort", ["links", "mitte", "rechts", "unten", "unten-rechts"])
def test_lage_mit_der_maus(seite, breite, ort):
    page = seite(breite)
    page.locator(f".{ort}").click()
    k, b = _lage(page, ort)
    if ort in ("links", "mitte", "unten"):
        assert b["x"] == pytest.approx(k["x"], abs=1)
    else:
        assert b["x"] + b["width"] == pytest.approx(breite - 16, abs=1)
    assert (b["x"] >= 0 and b["y"] >= 0 and b["x"] + b["width"] <= breite) and b[
        "y"
    ] + b["height"] <= 800
    # Der Knopf bleibt frei: Das Blatt steht darunter oder, wo kein Platz ist, darüber.
    assert (
        b["y"] >= k["y"] + k["height"]
        if "unten" not in ort
        else b["y"] + b["height"] <= k["y"]
    )


@pytest.mark.parametrize("breite,hoehe", [(820, 1180), (1180, 820)])
@pytest.mark.parametrize("ort", ["links", "rechts", "unten", "unten-rechts", "ende"])
def test_lage_am_finger_bleibt_ueber_der_tastatur(seite, breite, hoehe, ort):
    page = seite(breite, hoehe, finger=True)
    page.locator(f".{ort}").scroll_into_view_if_needed()
    page.locator(f".{ort}").tap()
    k, b = _lage(page, ort)
    assert b["y"] >= 0 and b["x"] >= 0 and b["x"] + b["width"] <= breite
    assert b["y"] + b["height"] <= hoehe * 0.4
    if ort != "ende" and hoehe == 1180:
        # Vorgerollt: Der Knopf steht sichtbar über dem Blatt. Im Querformat ist dafür zu wenig Höhe, am Seitenende
        # rollt nichts mehr; dort liegt das Blatt auf seinem Knopf.
        assert k["y"] >= 0 and k["y"] + k["height"] <= b["y"]
    # Nichts springt ins Feld, die Tastatur bleibt zu.
    expect(page.get_by_role("dialog")).to_be_focused()


def test_ohne_not_rollt_nichts(seite):
    page = seite(1024, 1366, finger=True)
    page.locator(".links").tap()
    assert page.evaluate("scrollY") == 0


def test_telefon_von_oben_ueber_die_ganze_breite(seite):
    page = seite(393, 852, finger=True)
    page.locator(".unten").tap()
    box = page.get_by_role("dialog").bounding_box()
    assert (box["x"], box["y"], box["width"]) == (0, 0, 393)
    assert box["height"] <= 852 * 0.4
    for knopf in ("Schließen", "Festhalten"):
        expect(page.get_by_role("button", name=knopf)).to_be_in_viewport(ratio=1)


@pytest.mark.parametrize("breite,hoehe", [(820, 1180), (393, 852)])
def test_langer_text_laesst_kopf_und_fuss_stehen(seite, breite, hoehe):
    page = seite(breite, hoehe, finger=True)
    page.locator(".links").tap()
    page.get_by_label("Notiz").last.fill("Zeile\n" * 40)
    box = page.get_by_role("dialog").bounding_box()
    assert box["y"] + box["height"] <= hoehe * 0.4
    for knopf in ("Schließen", "Festhalten"):
        expect(page.get_by_role("button", name=knopf)).to_be_in_viewport(ratio=1)


def _tippen(page, zeilen=12):
    """Oberkante und Unterkante des offenen Dialogs nach jeder getippten Zeile."""
    feld = page.locator("dialog[open] textarea")
    feld.tap()
    lagen = []
    for _ in range(zeilen):
        feld.press_sequentially("Wort")
        feld.press("Enter")
        # Zwei Bilder: Der ResizeObserver meldet sich erst nach dem Umbruch.
        page.evaluate(
            "() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)))"
        )
        b = page.get_by_role("dialog").bounding_box()
        lagen.append((b["y"], b["y"] + b["height"]))
    return lagen


@pytest.mark.parametrize("breite,hoehe", [(820, 1180), (1180, 820)])
@pytest.mark.parametrize("ort", ["links", "unten", "ende"])
def test_blatt_steht_am_finger_beim_tippen_still(seite, breite, hoehe, ort):
    page = seite(breite, hoehe, finger=True)
    page.locator(f".{ort}").scroll_into_view_if_needed()
    page.locator(f".{ort}").tap()
    anfang = page.get_by_role("dialog").bounding_box()
    lagen = _tippen(page)
    assert {oben for oben, _ in lagen} == {anfang["y"]}
    assert max(unten for _, unten in lagen) <= hoehe * 0.4
    # Es wächst zuerst, im Querformat bis der obere Teil voll ist, dann rollt der Text im Feld.
    ende = anfang["y"] + anfang["height"] + 40
    assert lagen[-1][1] > min(ende, hoehe * 0.4 - 18)
    assert page.evaluate(
        "() => { const t = document.querySelector('dialog[open] textarea'); return t.scrollHeight > t.clientHeight; }"
    )


@pytest.mark.parametrize("br", [0, 12, 40])
@pytest.mark.parametrize("breite,hoehe", [(820, 1180), (1180, 820)])
def test_sags_claude_bleibt_beim_tippen_ueber_der_tastatur(seite, breite, hoehe, br):
    ki = w.render_ki_knopf_html(c.KiKnopfInput(bezug="p", art="seite"))
    page = seite(
        breite,
        hoehe,
        finger=True,
        koerper=f'<main><div class="zeile">{"<br>" * br}{ki}</div></main>',
    )
    auf = page.locator(".mn-ki__auf")
    auf.scroll_into_view_if_needed()
    auf.tap()
    oben = page.get_by_role("dialog").bounding_box()["y"]
    lagen = _tippen(page)
    assert {o for o, _ in lagen} == {oben}
    assert max(unten for _, unten in lagen) <= hoehe * 0.4
    expect(page.locator("dialog[open] [data-senden]")).to_be_in_viewport(ratio=1)


def test_waechst_nicht_aus_dem_fenster(seite):
    page = seite(1440)
    page.locator(".mitte").click()
    page.get_by_role("textbox", name="Notiz").fill("Zeile\n" * 30)
    page.wait_for_function(
        "() => document.querySelector('dialog[open]').getBoundingClientRect().bottom <= innerHeight"
    )
    assert page.get_by_role("dialog").bounding_box()["y"] >= 0


def test_drehen_gibt_dem_text_den_neuen_platz(seite):
    page = seite(1180, 820, finger=True)
    page.locator(".links").tap()
    vorher = _tippen(page)[-1]
    page.set_viewport_size({"width": 820, "height": 1180})
    page.wait_for_function(
        "vorher => document.querySelector('dialog[open]').getBoundingClientRect().bottom > vorher",
        arg=vorher[1] + 40,
    )
    b = page.get_by_role("dialog").bounding_box()
    assert b["y"] + b["height"] <= 1180 * 0.4


def test_drehen_platziert_neu(seite):
    page = seite(1180, 820, finger=True)
    page.locator(".rechts").tap()
    page.set_viewport_size({"width": 820, "height": 1180})
    page.wait_for_function(
        "() => document.querySelector('dialog[open]').getBoundingClientRect().right <= innerWidth"
    )


def test_tastatur_enter_haelt_fest_und_fokus_kommt_zurueck(seite):
    page = seite()
    _annehmen(page)
    auf = page.locator(".links")
    auf.evaluate("e => e.dataset.blattAuf = 'wort'")
    auf.focus()
    page.keyboard.press("Enter")
    feld = page.get_by_role("textbox", name="Schlagwort")
    expect(feld).to_be_focused()
    page.keyboard.type("Garten")
    page.keyboard.press("Enter")
    expect(page.get_by_role("dialog")).to_have_count(0)
    expect(auf).to_be_focused()
    assert page.evaluate("fest") == [
        {
            "kennung": "wort",
            "auf": "mn-knopf links",
            "daten": {"wort": "Garten"},
        }
    ]
    page.keyboard.press("Enter")
    expect(feld).to_have_value("")


def test_esc_und_daneben_schliessen_der_entwurf_bleibt(seite):
    page = seite()
    _annehmen(page)
    auf, feld = page.locator(".links"), page.get_by_role("textbox", name="Notiz")
    auf.click()
    feld.fill("Entwurf")
    for schliessen in (
        lambda: page.keyboard.press("Escape"),
        lambda: page.mouse.click(1200, 700),
        lambda: page.get_by_role("button", name="Schließen").click(),
    ):
        schliessen()
        expect(page.get_by_role("dialog")).to_have_count(0)
        expect(auf).to_be_focused()
        auf.click()
        expect(feld).to_have_value("Entwurf")
    assert page.evaluate("fest") == []


def test_mehrzeilig_enter_neue_zeile_strg_enter_haelt_fest(seite):
    page = seite()
    _annehmen(page)
    page.locator(".links").click()
    page.keyboard.type("a")
    page.keyboard.press("Enter")
    page.keyboard.type("b")
    assert page.evaluate("fest") == []
    page.keyboard.press("Control+Enter")
    assert page.evaluate("fest[0].daten.text.replace(/\\r/g, '')") == "a\nb"
    # Auch im Datum hält Enter fest.
    page.locator(".links").click()
    page.locator("input[type=date]").fill("2026-05-04")
    page.locator("input[type=date]").press("Enter")
    assert page.evaluate("fest[1].daten.tag") == "2026-05-04"


def test_wahl_hoechstens_einer_mit_der_tastatur(seite):
    page = seite()
    _annehmen(page)
    page.locator(".links").click()
    chip = {k: page.get_by_role("button", name=k) for k in ("Treffen", "Brief")}
    chip["Treffen"].press("Space")
    chip["Brief"].press("Enter")
    expect(chip["Treffen"]).to_have_attribute("aria-pressed", "false")
    expect(chip["Brief"]).to_have_attribute("aria-pressed", "true")
    assert page.evaluate("fest") == []
    page.get_by_role("button", name="Festhalten").click()
    page.locator(".links").click()
    # Nach dem Festhalten ist die Auswahl wieder wie am Anfang; ein zweiter Druck nimmt sie weg.
    expect(chip["Brief"]).to_have_attribute("aria-pressed", "false")
    chip["Brief"].click()
    chip["Brief"].click()
    page.get_by_role("button", name="Festhalten").click()
    assert page.evaluate("fest.map(f => f.daten.art)") == ["brief", ""]


def test_zweiter_knopf_mit_titel_und_vorwahl(seite):
    page = seite(
        koerper=KOERPER
        + _knopf(
            "mitte zwei",
            mehr='data-blatt-titel="Telefoniert" data-blatt-wahl="telefonat"',
        )
    )
    page.evaluate("""document.addEventListener('mn-blatt-auf', e => {
        const tag = e.target.querySelector('[type=date]');
        if (!tag.value) tag.value = '2026-03-02';
    })""")
    telefonat = page.get_by_role("button", name="Telefonat")
    page.locator(".zwei").click()
    expect(page.get_by_role("dialog", name="Telefoniert")).to_be_visible()
    expect(telefonat).to_have_attribute("aria-pressed", "true")
    expect(page.locator("input[type=date]")).to_have_value("2026-03-02")
    page.keyboard.press("Escape")
    page.locator(".links").click()
    expect(page.get_by_role("dialog", name="Notiz")).to_be_visible()
    expect(telefonat).to_have_attribute("aria-pressed", "false")


def test_ohne_empfaenger_und_mit_satz_bleibt_die_eingabe(seite):
    page = seite()
    page.locator(".links").click()
    feld, status = page.get_by_role("textbox", name="Notiz"), page.get_by_role("status")
    feld.fill("Probe")
    fest = page.get_by_role("button", name="Festhalten")
    fest.click()
    expect(status.last).to_have_text("Nicht festgehalten. Bitte noch einmal versuchen.")
    _annehmen(page, "'Wähl einen früheren Tag.'")
    fest.click()
    expect(status.last).to_have_text("Wähl einen früheren Tag.")
    expect(feld).to_have_value("Probe")
    feld.press("End")
    page.keyboard.type("!")
    expect(status.last).to_have_text("")


def test_warten_sperrt_und_ein_fehlschlag_oeffnet_wieder(seite):
    page = seite()
    _annehmen(page, "null")
    page.locator(".links").click()
    page.keyboard.type("Probe")
    fest = page.get_by_role("button", name="Festhalten")
    fest.click()
    fest.click()
    assert page.evaluate("fest.length") == 1
    page.keyboard.press("Escape")
    expect(page.get_by_role("dialog")).to_have_count(0)
    page.evaluate("fertig('Keine Verbindung.')")
    expect(page.get_by_role("dialog")).to_be_visible()
    expect(page.get_by_role("status").last).to_have_text("Keine Verbindung.")
    expect(page.get_by_role("textbox", name="Notiz")).to_have_value("Probe")
    fest.click()
    page.keyboard.press("Escape")
    page.evaluate("fertig(true)")
    expect(page.get_by_role("dialog")).to_have_count(0)
    page.locator(".links").click()
    expect(page.get_by_role("textbox", name="Notiz")).to_have_value("")


def test_falscher_verweis_ist_laut(seite):
    page = seite(
        koerper=KOERPER
        + _knopf("mitte weg", "gibtsnicht")
        + _knopf("rechts falsch", mehr='data-blatt-wahl="fax"')
    )
    page.locator(".weg").evaluate("e => e.click()")
    page.locator(".falsch").evaluate("e => e.click()")
    assert len(page.fehler) == 2
    assert "gibtsnicht" in page.fehler[0] and "fax" in page.fehler[1]


@pytest.mark.parametrize("links", [False, True])
@pytest.mark.parametrize("finger", [False, True])
def test_dialog_im_aufbau_von_sags_claude_liegt_mit_data_links_wie_ein_blatt(
    seite, finger, links
):
    ki = w.render_ki_knopf_html(c.KiKnopfInput(bezug="p", art="seite"))
    if links:
        ki = ki.replace('class="mn-ki__feld"', 'class="mn-ki__feld" data-links')
    page = seite(
        *((820, 1180) if finger else (1440, 800)),
        finger=finger,
        koerper='<main><div class="zeile">' + "<br>" * 30 + f"{ki}</div></main>",
    )
    auf = page.locator(".mn-ki__auf")
    vorher = auf.bounding_box()
    auf.click()
    k, b = auf.bounding_box(), page.get_by_role("dialog").bounding_box()
    assert b["x"] == pytest.approx(k["x"] if links else 16, abs=1)
    if finger:
        assert b["y"] + b["height"] <= 1180 * 0.4
    if finger and links:
        assert k["y"] < vorher["y"] and 0 <= k["y"] and k["y"] + k["height"] <= b["y"]
    else:
        assert k["y"] == vorher["y"]


@pytest.mark.parametrize("zeilen", [12, 60])
@pytest.mark.parametrize("oben", [60, 520, 740])
def test_sags_claude_bleibt_mit_langem_text_im_fenster(seite, oben, zeilen):
    """Am Mac wuchs das Feld mit dem Text unten aus dem Fenster, „Senden“ war nicht mehr zu erreichen. Zwölf Zeilen passen noch
    ins Textfeld, bei sechzig rollt es."""
    ki = w.render_ki_knopf_html(c.KiKnopfInput(bezug="p", art="seite"))
    page = seite(koerper=f"<main>{ki}</main>")
    page.evaluate(
        "o => { document.querySelector('.mn-ki').style.cssText = `position:absolute;right:12px;top:${o}px`; }",
        oben,
    )
    page.locator(".mn-ki__auf").click()
    feld, text = page.get_by_role("dialog"), page.get_by_role("textbox")
    text.fill("Zeile\n" * zeilen)
    page.wait_for_timeout(50)
    b = feld.bounding_box()
    assert 0 <= b["y"] and b["y"] + b["height"] <= 800
    expect(page.get_by_role("button", name="Senden")).to_be_in_viewport(ratio=1)
    # Rollt der Text im Feld, bleibt das Feld stehen.
    text.evaluate("e => { e.scrollTop = 0; }")
    page.wait_for_timeout(50)
    assert feld.bounding_box() == b


def test_rueckmeldung_zurueck_und_hervorhebung(seite):
    page = seite()
    page.clock.install()
    page.evaluate("""() => {
        window.ging = 0;
        window.antwort = false;
        mnRueckmeldung.zeigen(document.querySelector('.mn-rueckmeldung'), 'Festgehalten: <b>Brief</b>.', {
            ergebnis: document.querySelector('#danach'),
            zurueck: async () => { ging++; if (antwort === 'fehler') throw new Error('weg'); return antwort; }
        });
    }""")
    zeile, status = (
        page.locator(".mn-rueckmeldung"),
        page.locator(".zeile [role=status]"),
    )
    zurueck = zeile.get_by_role("button", name="Zurück")
    expect(status).to_have_text("Festgehalten: <b>Brief</b>.")
    expect(page.locator("#danach")).to_have_class("mn-hervor")
    page.clock.run_for(6100)
    expect(page.locator("#danach")).not_to_have_class("mn-hervor")
    for antwort in ("false", "'fehler'"):
        page.evaluate(f"antwort = {antwort}")
        zurueck.click()
        expect(status).to_have_text(
            "Ließ sich nicht zurücknehmen. Bitte noch einmal versuchen."
        )
    page.evaluate("antwort = undefined")
    zurueck.press("Enter")
    expect(status).to_have_text("Steht wieder wie vorher.")
    expect(zurueck).to_have_count(0)
    expect(zeile).to_be_focused()
    assert page.evaluate("ging") == 3


def test_nur_die_letzte_eingabe_laesst_sich_zuruecknehmen(seite):
    page = seite(koerper=KOERPER + w.render_rueckmeldung_html())
    page.evaluate("""() => document.querySelectorAll('.mn-rueckmeldung').forEach((z, i) =>
        mnRueckmeldung.zeigen(z, 'Nummer ' + i, {zurueck: () => {}, ergebnis: z}))""")
    expect(page.locator(".mn-hervor")).to_have_count(1)
    expect(page.get_by_role("button", name="Zurück")).to_have_count(1)
    expect(page.locator(".mn-rueckmeldung").first).to_have_text("")
    expect(page.locator(".mn-rueckmeldung").last).to_contain_text("Nummer 1")


@pytest.mark.parametrize("platz", [False, True])
def test_leere_rueckmeldung_ohne_luecke_oder_mit_platz(seite, platz):
    page = seite(
        koerper=f'<div class="mn-desk">{w.render_rueckmeldung_html(c.RueckmeldungInput(platz=platz))}<p id="p">x</p></div>'
    )
    oben = "document.querySelector('#p').getBoundingClientRect().top"
    vorher = page.evaluate(oben)
    assert vorher == (28 if platz else 0)
    page.evaluate(
        "mnRueckmeldung.zeigen(document.querySelector('.mn-rueckmeldung'), 'Da.', {zurueck: () => {}})"
    )
    assert page.evaluate(oben) == 28


def test_leerzeile_eine_zeile(seite):
    formen = "".join(
        w.render_leerzeile_html(
            c.LeerzeileInput(titel="Stationen", wort="noch nichts", form=form, ebene=3)
        )
        for form in ("karte", "aufklapper")
    )
    page = seite(393, finger=True, koerper=formen)
    for zeile in page.locator(".mn-leerzeile").all():
        h, wort = (
            zeile.locator("h3").bounding_box(),
            zeile.locator("span").bounding_box(),
        )
        box = zeile.bounding_box()
        assert h["x"] < 40 and wort["x"] + wort["width"] > 350
        assert box["height"] <= 52
        assert abs((h["y"] + h["height"] / 2) - (wort["y"] + wort["height"] / 2)) < 1


def test_html_maskiert_und_vertraege_streng():
    html = w.render_blatt_html(
        c.BlattInput(kennung="a", titel="<i>", fest='"&'), ""
    ) + w.render_leerzeile_html(c.LeerzeileInput(titel="<i>", wort="<b>", kennung="s"))
    assert "<i>" not in html and "<b>" not in html.replace("<b id", "")
    assert "&quot;&amp;" in html and ' id="s"' in html
    with pytest.raises(ValidationError):
        c.BlattInput(kennung="a b", titel="x")
    an = c.AuswahlChipInput(label="A", wert="a", an=True)
    for chips in (
        (an, c.AuswahlChipInput(label="B", wert="b", an=True)),
        (an, c.AuswahlChipInput(label="B", wert="a")),
    ):
        with pytest.raises(ValidationError):
            c.BlattWahlInput(name="n", label="l", chips=chips)
