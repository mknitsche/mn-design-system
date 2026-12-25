"""Anhang im Browser gegen eine echte Annahme auf 127.0.0.1, unter strenger CSP.

Schutzgut: Daten verloren (Text und Dateien bleiben bei jedem Fehler stehen, nichts geht ohne seine Datei hinaus) und
falsche Information (jede Absage hat ihren Satz).
"""

import json
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

import pytest

import mn_design_system
from mn_design_system.components import web as w
from mn_design_system.components._patterns import contracts as c

expect = pytest.importorskip("playwright.sync_api").expect

_TOKENS = Path(mn_design_system.__file__).parents[1] / "dist" / "css" / "tokens.css"
_AN = (
    'data-anhang="/annahme" data-anhang-zweck="auftrag" '
    'data-anhang-mb="1" data-anhang-dateien="4"'
)


class Annahme:
    """Wie der Vertrag in `anhang.md`. `plan` je Dateiname: Status oder (Status, Körper); None trennt die Leitung. `halten` hält alle Antworten an."""

    def __init__(self):
        self.seiten, self.plan = {}, {}
        self.posts, self.geloescht = [], []
        self.zugleich = self.hoechstens = 0
        self.loesch_status = 204
        self.umleiten = False
        self.frei = threading.Event()
        self.frei.set()
        self.schloss = threading.Lock()
        annahme = self

        class Griff(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def antwort(self, status, koerper=b"", typ="application/json"):
                self.send_response(status)
                if status == 302:
                    self.send_header("Location", "http://anmeldung.example/")
                self.send_header("Content-Type", typ)
                self.send_header("Content-Length", str(len(koerper)))
                self.end_headers()
                self.wfile.write(koerper)

            def do_GET(self):
                if annahme.umleiten and self.path == "/annahme":
                    self.antwort(302)
                    return
                koerper, typ = annahme.seiten.get(self.path, (b"", "text/plain"))
                self.antwort(200 if koerper else 404, koerper, typ)

            def do_DELETE(self):
                annahme.geloescht.append(self.path)
                self.antwort(annahme.loesch_status)

            def do_POST(self):
                ziel = urlsplit(self.path)
                frage = {k: v[0] for k, v in parse_qs(ziel.query).items()}
                name = unquote(self.headers["X-Datei-Name"])
                inhalt = self.rfile.read(int(self.headers["Content-Length"]))
                with annahme.schloss:
                    annahme.posts.append((ziel.path, frage, name, inhalt))
                    annahme.zugleich += 1
                    annahme.hoechstens = max(annahme.hoechstens, annahme.zugleich)
                annahme.frei.wait(20)
                if annahme.umleiten:
                    self.antwort(302)
                    return
                with annahme.schloss:
                    annahme.zugleich -= 1
                schritt = annahme.plan.get(name, 200)
                if schritt is None:
                    self.close_connection = True
                    self.connection.close()
                    return
                if isinstance(schritt, tuple):
                    self.antwort(*schritt)
                elif schritt == 200:
                    daten = {
                        "id": frage["id"],
                        "name": name,
                        "mime": "text/plain",
                        "bytes": len(inhalt),
                    }
                    self.antwort(200, json.dumps(daten).encode())
                else:
                    self.antwort(schritt, b"<html>")

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Griff)
        self.server.daemon_threads = True
        self.adresse = f"http://127.0.0.1:{self.server.server_port}/"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def ende(self):
        self.frei.set()
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def annahme():
    a = Annahme()
    yield a
    a.ende()


@pytest.fixture
def seite(browser, annahme):
    offen = []

    def laden(koerper, breite=1280, skript="", schema="light"):
        html = (
            '<!doctype html><html lang="de"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width">'
            '<meta http-equiv="Content-Security-Policy" content="default-src \'self\'">'
            '<link rel="stylesheet" href="/tokens.css"><link rel="stylesheet" href="/desk.css">'
            f'<script defer src="/ki.js" {skript}></script></head><body>{koerper}</body></html>'
        )
        annahme.seiten = {
            "/": (html.encode(), "text/html; charset=utf-8"),
            "/ki.js": (w.render_ki_knopf_js().encode(), "text/javascript"),
            "/desk.css": (w.render_desk_css().encode(), "text/css"),
            "/tokens.css": (_TOKENS.read_bytes(), "text/css"),
        }
        page = browser.new_page(
            viewport={"width": breite, "height": 800},
            color_scheme=schema,
            has_touch=breite < 1000,
            is_mobile=breite < 1000,
            reduced_motion="reduce",
        )
        offen.append(page)
        page.add_init_script("""window.verstoesse = [];
            document.addEventListener('securitypolicyviolation', e => verstoesse.push(e.violatedDirective))""")
        page.goto(annahme.adresse)
        return page

    yield laden
    for page in offen:
        assert page.evaluate("verstoesse") == []
        page.close()


def _datei(name, inhalt=b"inhalt"):
    return {"name": name, "mimeType": "text/plain", "buffer": inhalt}


def _formular(**mehr):
    felder = {"adresse": "/annahme", "zweck": "journal", "mb": 1, "dateien": 4, **mehr}
    return (
        '<form class="mn-desk"><textarea></textarea>'
        + w.render_anhang_html(c.AnhangInput(**felder))
        + "</form>"
    )


_STAND = """() => {
  const a = mnAnhang.fuer(document.querySelector('form'));
  return [a.ids, a.anzahl, a.laedt, a.fehler];
}"""


def _warte(page, ausdruck):
    # Nicht wait_for_function: Es braucht eval, und das verbietet die strenge CSP.
    ende = time.monotonic() + 10
    while not page.evaluate(ausdruck):
        assert time.monotonic() < ende, ausdruck
        page.wait_for_timeout(20)


def test_hochladen_sofort_mit_rohem_koerper_und_entfernen(seite, annahme):
    page = seite(_formular())
    page.evaluate(
        "window.stand = []; document.addEventListener('mn-anhang', e => stand.push(e.detail))"
    )
    name = "Größe & Maß #1 100%.txt"
    with page.expect_file_chooser() as wahl:
        page.get_by_role("button", name="Dateien anhängen").click()
    assert wahl.value.is_multiple()
    wahl.value.set_files([_datei(name, b"\x00roh\xff"), _datei("zwei.txt")])
    expect(page.get_by_role("status")).to_have_text("2 Dateien hängen an.")
    ids, anzahl, laedt, fehler = page.evaluate(_STAND)
    nach_name = {name: (weg, frage, k) for weg, frage, name, k in annahme.posts}
    # In der Adresse steht nie der Name, nur Zweck und Kennung.
    assert nach_name[name] == (
        "/annahme",
        {"zweck": "journal", "id": ids[0]},
        b"\x00roh\xff",
    )
    assert all(str(uuid.UUID(kennung)) == kennung for kennung in ids)
    assert len(ids) == 2 and (anzahl, laedt, fehler) == (2, False, False)
    assert page.evaluate("stand[0].laedt") is True
    assert page.evaluate("stand.at(-1)") == {
        "ids": ids,
        "anzahl": 2,
        "laedt": False,
        "fehler": False,
    }
    page.get_by_role("button", name=f"Entfernen: {name}").click()
    expect(page.get_by_role("status")).to_have_text("Eine Datei hängt an.")
    expect(page.get_by_role("button", name="Dateien anhängen")).to_be_focused()
    page.wait_for_timeout(100)
    assert annahme.geloescht == [f"/annahme/{ids[0]}"]
    assert page.evaluate(_STAND) == [[ids[1]], 1, False, False]
    # Gesendet: Die Liste wird leer, auf dem Server bleibt alles.
    page.evaluate("mnAnhang.fuer(document.querySelector('form')).leeren()")
    expect(page.locator(".mn-anhang li")).to_have_count(0)
    page.wait_for_timeout(100)
    assert len(annahme.geloescht) == 1


def test_hoechstens_zwei_zugleich_ueber_alle_formulare(seite, annahme):
    annahme.frei.clear()
    page = seite(_formular(dateien=10) * 2)
    felder = page.locator("input[type=file]")
    felder.nth(0).set_input_files([_datei(f"a{i}.txt") for i in range(4)])
    felder.nth(1).set_input_files([_datei(f"b{i}.txt") for i in range(2)])
    _warte(page, "document.querySelectorAll('[data-zustand=prueft]').length === 2")
    page.wait_for_timeout(200)
    assert len(annahme.posts) == 2
    # Was noch wartet, geht beim Entfernen nie hinaus.
    page.get_by_role("button", name="Entfernen: a3.txt").click()
    annahme.frei.set()
    _warte(page, "document.querySelectorAll('[data-zustand=fertig]').length === 5")
    assert annahme.hoechstens == 2
    assert "a3.txt" not in [name for _, _, name, _ in annahme.posts]
    assert annahme.geloescht == []


def test_entfernen_waehrend_der_pruefung_raeumt_die_datei_weg(seite, annahme):
    annahme.frei.clear()
    page = seite(_formular())
    page.locator("input[type=file]").set_input_files(_datei("a.txt"))
    _warte(page, "document.querySelector('[data-zustand=prueft]')")
    page.get_by_role("button", name="Entfernen: a.txt").click()
    expect(page.locator(".mn-anhang li")).to_have_count(0)
    assert page.evaluate(_STAND) == [[], 0, False, False]
    with page.expect_request(lambda r: r.method == "DELETE"):
        annahme.frei.set()
    page.wait_for_timeout(100)
    assert annahme.geloescht == ["/annahme/" + annahme.posts[0][1]["id"]]


def test_entfernen_nach_netzabbruch_raeumt_auf_was_vielleicht_ankam(seite, annahme):
    annahme.plan["a.txt"] = None
    page = seite(_formular())
    page.locator("input[type=file]").set_input_files(_datei("a.txt"))
    with page.expect_request(lambda r: r.method == "DELETE"):
        page.get_by_role("button", name="Entfernen: a.txt").click()
    page.wait_for_timeout(100)
    assert annahme.geloescht == ["/annahme/" + annahme.posts[0][1]["id"]]


@pytest.mark.parametrize(
    ("schritt", "satz", "nochmal"),
    [
        (
            (413, json.dumps({"satz": "Zu groß, sagt der Server."}).encode()),
            "Zu groß, sagt der Server.",
            False,
        ),
        ((411, b"Length Required"), "nicht geklappt", True),
        ((400, json.dumps({"satz": "Zweck fehlt."}).encode()), "Zweck fehlt.", True),
        (403, "darfst du keine Dateien", True),
        (409, "wähl sie neu aus", False),
        (413, "zu groß", False),
        (422, "Virenprüfung hat die Datei abgewiesen", False),
        (429, "noch andere Dateien", True),
        (503, "prüft gerade keine Dateien", True),
        (507, "Speicher ist voll", True),
        (401, "Anmeldung", True),
        (500, "nicht geklappt", True),
        ((200, b"<html>Anmelden</html>"), "Anmeldung", True),
        ((200, b'{"name": "ohne id"}'), "Anmeldung", True),
        (None, "Verbindung", True),
    ],
)
def test_jede_absage_hat_ihren_satz(seite, annahme, schritt, satz, nochmal):
    annahme.plan["a.txt"] = schritt
    page = seite(_formular())
    page.locator("input[type=file]").set_input_files(_datei("a.txt"))
    zeile = page.locator(".mn-anhang li")
    expect(zeile).to_have_attribute("data-zustand", "fehler")
    expect(zeile).to_contain_text(satz)
    assert "<html" not in zeile.inner_text()
    expect(page.get_by_role("status")).to_have_text("Eine Datei ist nicht angekommen.")
    assert page.evaluate(_STAND) == [[], 1, False, True]
    knopf = page.get_by_role("button", name="Noch einmal: a.txt")
    expect(knopf).to_have_count(1 if nochmal else 0)
    if nochmal:
        annahme.plan.clear()
        knopf.click()
        expect(zeile).to_have_attribute("data-zustand", "fertig")
        assert satz not in zeile.inner_text()
        kennungen = {frage["id"] for _, frage, _, _ in annahme.posts}
        # Dieselbe Kennung bei jedem Versuch: Die Annahme legt keine zweite Datei an.
        assert page.evaluate(_STAND) == [list(kennungen), 1, False, False]


def test_grenzen_vor_dem_hochladen(seite, annahme):
    page = seite(_formular(dateien=2))
    feld = page.locator("input[type=file]")
    feld.set_input_files([_datei("gross.txt", b"x" * (1024 * 1024 + 1))])
    expect(page.locator(".mn-anhang li")).to_contain_text("höchstens 1 MB")
    feld.set_input_files([_datei("leer.txt", b"")])
    expect(page.locator(".mn-anhang li").last).to_contain_text("leer")
    feld.set_input_files([_datei("a.txt"), _datei("b.txt")])
    expect(page.get_by_role("status")).to_contain_text(
        "Höchstens 2 Dateien auf einmal. 2 sind nicht dabei."
    )
    expect(page.locator(".mn-anhang li")).to_have_count(2)
    assert annahme.posts == []


def test_entfernen_ohne_antwort_sagt_was_bleibt(seite, annahme):
    annahme.loesch_status = 503
    page = seite(_formular())
    page.locator("input[type=file]").set_input_files(_datei("a.txt"))
    expect(page.get_by_role("status")).to_have_text("Eine Datei hängt an.")
    page.get_by_role("button", name="Entfernen: a.txt").click()
    expect(page.get_by_role("status")).to_contain_text("liegt aber noch auf dem Server")
    assert page.evaluate(_STAND)[1] == 0


def test_erst_mit_grenze_sichtbar_auch_nachtraeglich(seite):
    page = seite(_formular(mb=None))
    knopf = page.locator(".mn-anhang__knopf")
    expect(knopf).to_be_hidden()
    page.evaluate("document.querySelector('.mn-anhang').dataset.mb = '1'")
    expect(knopf).to_be_visible()


_ZUG = """([typ, dateien, text, html]) => {
  const d = new DataTransfer();
  dateien.forEach(name => d.items.add(new File(['bild'], name)));
  if (text) d.setData('text/plain', text);
  if (html) d.setData('text/html', html);
  const daten = typ === 'paste' ? {clipboardData: d} : {dataTransfer: d};
  const Art = typ === 'paste' ? ClipboardEvent : DragEvent;
  return !document.querySelector('textarea').dispatchEvent(
    new Art(typ, {bubbles: true, cancelable: true, ...daten}));
}"""


def test_einfuegen_und_ziehen(seite, annahme):
    page = seite(_formular())
    # Ohne `verbinden` rührt der Baustein das Textfeld nicht an.
    assert page.evaluate(_ZUG, ["paste", ["x.png"], "", ""]) is False
    page.evaluate(
        "mnAnhang.fuer(document.querySelector('form')).verbinden(document.querySelector('form'))"
    )
    # Text bleibt Text, auch wenn eine Textverarbeitung ein Bild davon mitgibt.
    assert page.evaluate(_ZUG, ["paste", [], "nur Text", ""]) is False
    assert page.evaluate(_ZUG, ["paste", ["x.png"], "Text", "<b>Text</b>"]) is False
    assert page.evaluate(_ZUG, ["paste", ["bild.png"], "", ""]) is True
    assert page.evaluate(_ZUG, ["dragover", ["zug.pdf"], "", ""]) is True
    expect(page.locator("form")).to_have_attribute("data-ablegen", "")
    assert page.evaluate(_ZUG, ["drop", ["zug.pdf"], "", ""]) is True
    expect(page.locator("form")).not_to_have_attribute("data-ablegen", "")
    expect(page.get_by_role("status")).to_have_text("2 Dateien hängen an.")
    assert sorted(name for _, _, name, _ in annahme.posts) == ["bild.png", "zug.pdf"]


# --- im Dialog „Sag's Claude“ ---------------------------------------------------------------------------------------

_KI = w.render_ki_knopf_html(c.KiKnopfInput(bezug="b1", art="karte"))
_EMPFANG = """window.empfang = [];
document.addEventListener('mn-ki-senden', e => {
  e.preventDefault();
  empfang.push(e.detail);
})"""


def _dialog(seite, **mehr):
    page = seite(_KI, skript=mehr.pop("skript", _AN), **mehr)
    page.evaluate(_EMPFANG)
    page.locator(".mn-ki__auf").click()
    return page


def test_ki_ohne_angabe_wie_bisher(seite):
    page = _dialog(seite, skript="")
    expect(page.locator(".mn-anhang, .mn-anhang__knopf")).to_have_count(0)
    page.locator("textarea").fill("Satz")
    page.locator("[data-senden]").click()
    assert page.evaluate("empfang[0].anhang") == []
    page.evaluate("empfang[0].fertig(true)")


def test_ki_angabe_wirkt_auch_nach_dem_laden(seite):
    page = _dialog(seite, skript="")
    page.keyboard.press("Escape")
    page.evaluate("""Object.assign(document.querySelector('script').dataset,
        {anhang: '/annahme', anhangZweck: 'auftrag', anhangMb: '1'})""")
    page.locator(".mn-ki__auf").click()
    expect(page.locator(".mn-anhang__knopf")).to_be_visible()
    # Die Anwendung schreibt in die erste Statuszeile des Dialogs: Das bleibt die des Knopfs.
    assert page.evaluate(
        "!document.querySelector('dialog [role=status]').closest('.mn-anhang')"
    )


def test_ki_senden_erst_wenn_die_dateien_da_sind(seite, annahme):
    annahme.frei.clear()
    page = _dialog(seite)
    text, senden = page.locator("textarea"), page.locator("[data-senden]")
    status = page.locator(".mn-desk-kopf [role=status]")
    page.locator("input[type=file]").set_input_files([_datei("a.txt"), _datei("b.txt")])
    expect(senden).to_be_disabled()
    expect(status).to_have_text("Sag dazu, was ich damit tun soll.")
    text.fill("Leg das ab")
    expect(status).to_have_text("„Senden“ geht, sobald die Dateien hochgeladen sind.")
    text.press_sequentially(".")
    text.press("Control+Enter")
    expect(senden).to_be_disabled()
    # Schließen ändert nichts: Die Dateien laden weiter, Text und Liste stehen beim nächsten Öffnen da.
    page.keyboard.press("Escape")
    annahme.frei.set()
    _warte(page, "document.querySelectorAll('[data-zustand=fertig]').length === 2")
    page.locator(".mn-ki__auf").click()
    expect(status).to_have_text("")
    assert page.evaluate("empfang.length") == 0
    senden.click()
    expect(status).to_have_text("wird gesendet")
    assert page.evaluate("empfang[0].text") == "Leg das ab."
    assert sorted(page.evaluate("empfang[0].anhang")) == sorted(
        frage["id"] for _, frage, _, _ in annahme.posts
    )
    # Was unterwegs ist, ändert sich nicht mehr.
    expect(page.get_by_role("button", name="Entfernen: a.txt")).to_be_disabled()
    expect(page.locator(".mn-anhang__knopf")).to_be_disabled()
    page.evaluate("empfang[0].fertig(false)")
    expect(text).to_have_value("Leg das ab.")
    expect(page.locator(".mn-anhang li")).to_have_count(2)
    senden.click()
    assert page.evaluate("empfang[1].anhang") == page.evaluate("empfang[0].anhang")
    page.evaluate("empfang[1].fertig(true)")
    expect(text).to_have_value("")
    expect(page.locator(".mn-anhang li")).to_have_count(0)
    expect(status).to_have_text("angekommen")
    assert annahme.geloescht == []


def test_ki_sendet_nie_ohne_die_fehlende_datei(seite, annahme):
    annahme.frei.clear()
    annahme.plan["b.txt"] = 503
    page = _dialog(seite)
    text, senden = page.locator("textarea"), page.locator("[data-senden]")
    status = page.locator(".mn-desk-kopf [role=status]")
    page.locator("input[type=file]").set_input_files([_datei("a.txt"), _datei("b.txt")])
    text.fill("Satz")
    annahme.frei.set()
    expect(status).to_contain_text("„Senden“ geht wieder, sobald")
    # Gesperrt mit Satz, auch beim Weiterschreiben und mit der Tastatur.
    expect(senden).to_be_disabled()
    text.press_sequentially(".")
    expect(status).to_contain_text("sobald die fehlende Datei")
    text.press("Control+Enter")
    expect(senden).to_be_disabled()
    assert page.evaluate("empfang.length") == 0
    expect(text).to_have_value("Satz.")
    page.get_by_role("button", name="Entfernen: b.txt").click()
    expect(status).to_have_text("")
    senden.click()
    assert page.evaluate("empfang.length") == 1
    assert len(page.evaluate("empfang[0].anhang")) == 1


_U1 = "11111111-1111-4111-8111-111111111111"
_U2 = "22222222-2222-4222-8222-222222222222"
_UEBERNEHMEN = """liste => {
  window.gemeldet = [];
  document.addEventListener('mn-anhang', e => gemeldet.push(e.detail));
  mnAnhang.fuer(document.querySelector('form')).uebernehmen(liste);
}"""
_DATEIEN = "mnAnhang.fuer(document.querySelector('form')).dateien"


def _alt(kennung, name="alt.pdf"):
    return {"id": kennung, "name": name, "mime": "application/pdf", "bytes": 2048}


def test_entwurf_ueberlebt_das_neuladen(seite, annahme):
    page = seite(_formular())
    page.locator("input[type=file]").set_input_files(
        [_datei("a.txt"), _datei("leer.txt", b"")]
    )
    expect(page.locator("[data-zustand=fertig]")).to_have_count(1)
    entwurf = page.evaluate(_DATEIEN)
    kennung = annahme.posts[0][1]["id"]
    # Nur, was wirklich auf dem Server liegt.
    assert entwurf == [
        {"id": kennung, "name": "a.txt", "mime": "text/plain", "bytes": 6}
    ]
    page.goto(annahme.adresse)
    page.evaluate(_UEBERNEHMEN, [*entwurf, _alt(_U1)])
    stand = {"ids": [kennung, _U1], "anzahl": 2, "laedt": False, "fehler": False}
    assert page.evaluate("gemeldet") == [stand]
    assert page.evaluate(_DATEIEN) == [*entwurf, _alt(_U1)]
    expect(page.locator("[data-zustand=fertig]")).to_have_count(2)
    expect(page.locator(".mn-anhang li").last).to_contain_text("2\u00a0KB · fertig")
    expect(page.get_by_role("status")).to_have_text("2 Dateien hängen an.")
    assert len(annahme.posts) == 1
    # Schon abgeräumt (404) heißt entfernt, ohne Hinweis auf einen Rest.
    annahme.loesch_status = 404
    page.get_by_role("button", name="Entfernen: alt.pdf").click()
    page.wait_for_timeout(150)
    expect(page.get_by_role("status")).to_have_text("Eine Datei hängt an.")
    assert annahme.geloescht == [f"/annahme/{_U1}"]
    # Neue Dateien kommen dazu wie sonst.
    page.locator("input[type=file]").set_input_files(_datei("neu.txt"))
    expect(page.get_by_role("status")).to_have_text("2 Dateien hängen an.")


def test_uebernehmen_prueft_kennung_doppelte_und_grenze(seite, annahme):
    # Auch bevor die Anwendung die Grenze je Datei nennt: Der Entwurf ist früher da.
    page = seite(_formular(dateien=2, mb=None))
    page.evaluate(
        _UEBERNEHMEN,
        [_alt(_U1), _alt(_U1.upper()), _alt("../fremd"), {"id": _U2}, None],
    )
    assert page.evaluate("gemeldet.map(d => d.ids)") == [[_U1]]
    expect(page.get_by_role("status")).to_have_text(
        "3 Dateien ließen sich nicht übernehmen. Eine Datei hängt an."
    )
    page.evaluate(
        _UEBERNEHMEN, [_alt(_U1), _alt(_U2), _alt(_U2.replace("2222-4", "2223-4"))]
    )
    assert page.evaluate(_STAND) == [[_U1, _U2], 2, False, False]
    expect(page.get_by_role("status")).to_contain_text(
        "Höchstens 2 Dateien auf einmal. Eine ist nicht dabei."
    )
    page.evaluate(_UEBERNEHMEN, [])
    assert page.evaluate("gemeldet") == []
    assert annahme.posts == annahme.geloescht == []


@pytest.mark.parametrize("schema", ["light", "dark"])
def test_textfeld_folgt_dem_schema(seite, schema):
    page = seite('<div class="mn-desk"><input class="mn-feld"></div>', schema=schema)
    grund, schrift = page.locator(".mn-feld").evaluate(
        "e => [getComputedStyle(e).backgroundColor, getComputedStyle(e).color]"
    )
    assert (grund, schrift) == {
        "light": ("rgb(255, 255, 255)", "rgb(30, 27, 75)"),
        "dark": ("rgb(20, 20, 26)", "rgb(245, 245, 247)"),
    }[schema]


def test_vorhandene_dateien_nur_zum_oeffnen(seite):
    page = seite('<main class="mn-desk"></main>', breite=393)
    page.evaluate("""document.querySelector('main').append(mnAnhang.zeigen([
      {id: 'a/b', name: '<b>' + 'lang'.repeat(40) + '.pdf', mime: 'application/pdf', bytes: 3 * 1024 * 1024},
      {id: 'c', name: 'Foto.heic', mime: 'image/heic', bytes: 2000}], '/annahme'))""")
    wege = page.get_by_role("link")
    expect(wege).to_have_count(2)
    assert wege.first.get_attribute("href") == "/annahme/a%2Fb"
    assert wege.first.get_attribute("title").startswith("<b>lang")
    assert wege.last.get_attribute("rel") == "noopener"
    expect(page.get_by_role("listitem").first).to_contain_text("3\u00a0MB")
    expect(page.get_by_role("button")).to_have_count(0)
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    # Die ganze Zeile öffnet, am Finger mindestens 44 Pixel hoch.
    assert wege.last.evaluate("""e => {
      const b = e.closest('li').getBoundingClientRect();
      return b.height >= 44 && e.contains(document.elementFromPoint(b.right - 4, b.bottom - 4));
    }""")


def test_weiterleitung_zu_fremder_anmeldung(seite, annahme):
    """Beim Hochladen sieht sie aus wie eine tote Leitung; der Satz nennt trotzdem die Anmeldung."""
    annahme.umleiten = True
    page = seite(_formular())
    page.locator("input[type=file]").set_input_files(_datei("a.txt"))
    expect(page.locator(".mn-anhang li")).to_contain_text(
        "Deine Anmeldung ist abgelaufen. Lade die Seite neu und melde dich an."
    )
    # Der Versuch selbst verstößt gegen connect-src; das ist hier der Fall und kein Fehler der Seite.
    page.evaluate("verstoesse.length = 0")


def test_verlassen_fragt_nach_solange_dateien_da_sind(seite):
    page = _dialog(seite)
    frage = """() => !dispatchEvent(new Event('beforeunload', {cancelable: true}))"""
    assert page.evaluate(frage) is False
    page.locator("input[type=file]").set_input_files(_datei("a.txt"))
    expect(page.locator(".mn-anhang li")).to_have_count(1)
    assert page.evaluate(frage) is True
    page.get_by_role("button", name="Entfernen: a.txt").click()
    assert page.evaluate(frage) is False


@pytest.mark.parametrize("breite", [320, 393, 820, 1280])
def test_ki_lange_namen_bleiben_im_rahmen_und_alles_ist_erreichbar(
    seite, annahme, breite
):
    annahme.plan["b" * 150 + ".pdf"] = 503
    page = _dialog(seite, breite=breite)
    namen = [
        "Ein sehr langer Name mit Leerzeichen " * 4 + "Ende.pdf",
        "b" * 150 + ".pdf",
    ]
    page.locator("input[type=file]").set_input_files(
        [_datei(n) for n in namen] + [_datei("c.txt"), _datei("d.txt")]
    )
    _warte(page, "document.querySelectorAll('[data-zustand=fertig]').length === 3")
    mass = page.evaluate("""() => {
      const d = document.querySelector('dialog'), r = d.getBoundingClientRect();
      return {quer: d.scrollWidth <= d.clientWidth, unten: r.bottom <= innerHeight,
              rechts: r.right <= innerWidth, seite: document.documentElement.scrollWidth <= innerWidth,
              enden: [...d.querySelectorAll('.mn-anhang__name')].map(n => {
                const e = n.lastElementChild.getBoundingClientRect(), z = n.closest('li').getBoundingClientRect();
                return e.width > 0 && e.right <= z.right;
              })};
    }""")
    assert mass == {
        "quer": True,
        "unten": True,
        "rechts": True,
        "seite": True,
        "enden": [True] * 4,
    }
    assert page.locator(".mn-anhang__name").first.get_attribute("title") == namen[0]
    if breite < 1000:
        # Gezeichnet klein, getroffen auf 44 Pixel; benachbarte Flächen nehmen sich nichts weg.
        for knopf in page.locator(
            ".mn-anhang__knopf, .mn-anhang li button:visible"
        ).all():
            assert knopf.evaluate("""e => {
              e.scrollIntoView({block: 'center'});
              const b = e.getBoundingClientRect(), x = b.x + b.width / 2, y = b.y + b.height / 2;
              return b.height <= 32 && b.width >= 44 &&
                [-21, 21].every(d => e.contains(document.elementFromPoint(x, y + d)));
            }""")
