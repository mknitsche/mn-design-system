"""Strecken-Verlauf im echten Browser (0.26.0): Wirkung statt Schreibweise.

Vendorte ECharts-Datei, Theme und derselbe Loader wie beim Verlauf-Chart in Chromium unter
strenger CSP (``script-src 'self'; style-src 'self'``). Geprueft wird, was kein Textvergleich
zeigt: die Streckenachse beschriftet in km, das Tempo als Minuten:Sekunden auf umgekehrter
Achse, eine Luecke bleibt ungezeichnet — und ein Zeitreihen-Diagramm auf derselben Seite
verhaelt sich wie zuvor.

Nur mit Playwright + Chromium; sonst sichtbar uebersprungen (UNGEPRUEFT), nie still gruen.
Alle Zahlen erfunden.
"""

from __future__ import annotations

import http.server
import shutil
import threading
from datetime import date, timedelta
from pathlib import Path

import pytest

import mn_design_system
from mn_design_system.components._patterns.contracts import (
    StreckenPunkt,
    StreckenReihe,
    StreckenVerlaufInput,
    VerlaufChartInput,
    VerlaufPunkt,
    VerlaufReihe,
)
from mn_design_system.components.web import (
    ECHARTS_DATEI,
    render_font_face,
    render_foundation_css,
    render_strecken_verlauf_html,
    render_verlauf_chart_css,
    render_verlauf_chart_html,
    render_verlauf_chart_js,
    vendor_js_dir,
    web_font_dir,
)
from mn_design_system.tokens import get

_REPO = Path(mn_design_system.__file__).parents[1]

_CSP = (
    "default-src 'none'; script-src 'self'; style-src 'self'; font-src 'self'; "
    "img-src 'self' data:; connect-src 'self'"
)

#: Luecke von 2,0 bis 3,0 km (Pause), sonst konstantes Tempo.
_LUECKE = (2.0, 3.0)


def _tempo() -> StreckenVerlaufInput:
    punkte = []
    for i in range(101):
        x = round(i * 0.05, 2)
        wert = None if _LUECKE[0] < x < _LUECKE[1] else 330.0
        punkte.append(StreckenPunkt(x=x, wert=wert))
    return StreckenVerlaufInput(
        titel="Tempo über die Strecke",
        einheit="min/km",
        reihen=[StreckenReihe(label="Tempo", punkte=punkte)],
        invertiert=True,
        wertformat="min_sek",
        dezimalstellen=0,
    )


def _hoehe() -> StreckenVerlaufInput:
    return StreckenVerlaufInput(
        titel="Höhe über die Strecke",
        einheit="m",
        reihen=[
            StreckenReihe(
                label="Höhe",
                punkte=[
                    StreckenPunkt(x=i * 0.1, wert=(i % 20) * 1.5) for i in range(51)
                ],
            )
        ],
        dezimalstellen=1,
    )


def _zeit() -> VerlaufChartInput:
    start = date(2026, 7, 1)
    return VerlaufChartInput(
        titel="Gewicht",
        einheit="kg",
        reihen=[
            VerlaufReihe(
                label="Waage",
                punkte=[
                    VerlaufPunkt(t=start + timedelta(days=i), wert=80.0 + i % 3)
                    for i in range(30)
                ],
            )
        ],
        von=start,
        bis=start + timedelta(days=29),
    )


def _leer() -> StreckenVerlaufInput:
    return StreckenVerlaufInput(
        titel="Höhe über die Strecke",
        einheit="m",
        reihen=[StreckenReihe(label="Höhe", punkte=[])],
    )


def _seite() -> str:
    figuren = (
        render_strecken_verlauf_html(_tempo(), kennung="tempo")
        + render_strecken_verlauf_html(_hoehe(), kennung="hoehe")
        + render_strecken_verlauf_html(_leer(), kennung="leer")
        + render_verlauf_chart_html(_zeit(), kennung="zeit")
    )
    return (
        '<!doctype html><html lang="de"><head><meta charset="utf-8">'
        '<link rel="stylesheet" href="/tokens.css">'
        '<link rel="stylesheet" href="/komponenten.css">'
        '<script src="/echarts.js" defer></script>'
        '<script src="/mn-verlauf-chart.js" defer></script>'
        f'</head><body><div class="k">{figuren}</div></body></html>'
    )


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip(
        "playwright.sync_api",
        reason="Playwright nicht installiert — Wirkung UNGEPRUEFT",
    )
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except sync_api.Error as exc:
            pytest.skip(f"Chromium nicht startbar — Wirkung UNGEPRUEFT ({exc!s:.80})")
        yield b
        b.close()


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    site = tmp_path_factory.mktemp("strecken-seite")
    shutil.copytree(web_font_dir(), site / "fonts")
    shutil.copy(vendor_js_dir() / ECHARTS_DATEI, site / "echarts.js")
    shutil.copy(_REPO / "dist" / "css" / "tokens.css", site / "tokens.css")
    (site / "mn-verlauf-chart.js").write_text(
        render_verlauf_chart_js(), encoding="utf-8"
    )
    (site / "komponenten.css").write_text(
        render_font_face("/fonts/")
        + "\n"
        + render_foundation_css()
        + "\n"
        + render_verlauf_chart_css()
        + "\n.k{max-width:760px;margin:0 auto}",
        encoding="utf-8",
    )
    (site / "seite.html").write_text(_seite(), encoding="utf-8")

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(site), **kwargs)

        def end_headers(self):
            self.send_header("Content-Security-Policy", _CSP)
            super().end_headers()

        def log_message(self, *args):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()
    srv.server_close()


@pytest.fixture(scope="module")
def seite(browser, server):
    ctx = browser.new_context(
        viewport={"width": 800, "height": 1600},
        device_scale_factor=1,
        reduced_motion="reduce",
    )
    page = ctx.new_page()
    meldungen: list[str] = []
    page.on("console", lambda m: meldungen.append(f"{m.type}: {m.text}"))
    page.on("pageerror", lambda e: meldungen.append(f"pageerror: {e}"))
    page.add_init_script(
        "window.__csp = [];"
        "document.addEventListener('securitypolicyviolation',"
        " e => window.__csp.push(e.violatedDirective + ' ' + e.blockedURI));"
    )
    page.goto(f"{server}/seite.html")
    page.evaluate("document.fonts.ready")
    page.wait_for_timeout(300)
    page.meldungen = meldungen
    yield page
    ctx.close()


def _chart(page, kennung: str, rumpf: str, arg=None):
    return page.evaluate(
        f"""([kennung, arg]) => {{
          const flaeche = document.querySelector(
            `[data-verlauf-chart="${{kennung}}"] .verlauf-chart__flaeche`);
          const chart = window.echarts.getInstanceByDom(flaeche);
          return ({rumpf})(chart, flaeche, arg);
        }}""",
        [kennung, arg],
    )


def _pixel(page, kennung: str, x0: int, x1: int, y0: int, y1: int) -> int:
    """Pixel in der Farbe der ersten Reihe (Theme, ``color.diagram.indigo.base``) im Rechteck."""
    h = get("color.diagram.indigo.base")
    farbe = [int(h[1:3], 16), int(h[3:5], 16), int(h[5:7], 16)]
    return page.evaluate(
        """([k, x0, x1, y0, y1, f]) => {
          const c = document.querySelector(`[data-verlauf-chart="${k}"] canvas`);
          const d = c.getContext('2d').getImageData(0, 0, c.width, c.height).data;
          let n = 0;
          for (let y = y0; y < y1; y++)
            for (let x = x0; x < x1; x++) {
              const i = (y * c.width + x) * 4;
              if (d[i + 3] > 200 && Math.abs(d[i] - f[0]) < 40 && Math.abs(d[i + 1] - f[1]) < 40
                  && Math.abs(d[i + 2] - f[2]) < 40) n++;
            }
          return n;
        }""",
        [kennung, x0, x1, y0, y1, farbe],
    )


def test_keine_meldung_kein_csp_verstoss_alle_gezeichnet(seite):
    assert seite.meldungen == []
    assert seite.evaluate("window.__csp") == []
    assert seite.evaluate("document.querySelectorAll('canvas').length") == 4


def test_streckenachse_in_km_beschriftet(seite):
    text = _chart(
        seite,
        "tempo",
        "(c) => [c.getOption().xAxis[0].axisLabel.formatter(2.5),"
        " c.getOption().xAxis[0].type]",
    )
    assert text == ["2,5", "value"]


def test_tempo_als_minuten_sekunden_auf_umgekehrter_achse(seite):
    werte = _chart(
        seite,
        "tempo",
        """(c) => { const y = c.getOption().yAxis[0];
                    return [y.inverse, y.axisLabel.formatter(330), y.axisLabel.formatter(305.4),
                            y.axisLabel.formatter(599.6)]; }""",
    )
    assert werte == [True, "5:30", "5:05", "10:00"]


def test_tooltip_nennt_km_und_laesst_die_luecke_aus(seite):
    text = _chart(
        seite,
        "tempo",
        """(c) => [c.getOption().tooltip[0].formatter([
              {axisValue: 1.25, marker: '*', seriesName: 'Tempo', value: [1.25, 330]}]),
            c.getOption().tooltip[0].formatter([
              {axisValue: 2.5, marker: '*', seriesName: 'Tempo', value: [2.5, null]}])]""",
    )
    assert text == ["1,25 km\n* Tempo: 5:30 min/km", "2,5 km"]


def test_hoehe_als_zahl(seite):
    text = _chart(
        seite, "hoehe", "(c) => c.getOption().yAxis[0].axisLabel.formatter(12.5)"
    )
    assert text == "12,5"


def test_luecke_bleibt_ungezeichnet(seite):
    von, bis = _chart(
        seite,
        "tempo",
        """(c, f, arg) => [c.convertToPixel({xAxisIndex: 0}, arg[0]),
                           c.convertToPixel({xAxisIndex: 0}, arg[1])]""",
        list(_LUECKE),
    )
    linie = _chart(seite, "tempo", "(c) => c.convertToPixel({yAxisIndex: 0}, 330)")
    y0, y1 = int(linie) - 6, int(linie) + 6
    breite = int(bis - von)
    rand = breite // 5
    in_der_luecke = _pixel(seite, "tempo", int(von) + rand, int(bis) - rand, y0, y1)
    davor = _pixel(seite, "tempo", int(von) - breite + rand, int(von) - rand, y0, y1)
    assert davor > 20
    assert in_der_luecke == 0


def test_leeres_diagramm_steht_mit_hinweis(seite):
    hat_text = _chart(
        seite, "leer", "(c) => c.getOption().graphic[0].elements.length > 0"
    )
    assert hat_text is True


def test_zeitreihe_daneben_unveraendert(seite):
    kopf = _chart(
        seite,
        "zeit",
        """(c) => c.getOption().tooltip[0].formatter([
              {axisValue: new Date(2026, 6, 10).getTime(), marker: '*',
               seriesName: 'Waage', value: ['2026-07-10', 80]}])""",
    )
    assert kopf == "10.07.2026\n* Waage: 80,0 kg"
