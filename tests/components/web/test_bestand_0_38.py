"""UTF-8-Prüfsummen aller bisherigen Web-Renderer, erhoben auf 78bbe49 (0.38.0); die vier Ausgaben des
Verlauf-Diagramms (HTML, CSS, Loader, Strecken-HTML) neu erhoben mit 0.40.0 (neues Bild),
Felder und Fusszeile mit 0.43.0 (Auswahlfeld, Tippflaechen)."""

import json
from hashlib import sha256
from pathlib import Path

from golden.faelle import _masthead, _sub_nav

from mn_design_system.components import web
from mn_design_system.components._patterns import chat_contracts as chat
from mn_design_system.components._patterns import contracts as c
from mn_design_system.components.web import (
    chat_composer,
    chat_stream,
    status_banner,
    stream_cursor,
)

GOLDEN = Path(__file__).parents[2] / "golden" / "0_38_0.json"


def _ausgaben():
    karte = c.ContentCardInput(title="Titel", body="Text")
    datei = c.DateiZeileInput(name="Blatt", href="/blatt", art="datei", kennung="pdf")
    tag = c.WetterDay(
        header_label="Mo", category="sonnig", temp_min_c=0, temp_max_c=1, precip_pct=0
    )
    chart = c.VerlaufChartInput(
        titel="Test",
        einheit="x",
        von="2025-01-01",
        bis="2025-01-02",
        reihen=[
            {
                "label": "A",
                "punkte": [
                    {"t": "2025-01-01", "wert": 1},
                    {"t": "2025-01-02", "wert": 2},
                ],
            }
        ],
    )
    strecke = c.StreckenVerlaufInput(
        titel="Test",
        einheit="x",
        reihen=[{"label": "A", "punkte": [{"x": 0, "wert": 1}, {"x": 1, "wert": 2}]}],
    )
    return {
        "back_link_html": web.render_back_link_html(
            c.BackLinkInput(href="/", label="Start")
        ),
        "card_grid_html": web.render_card_grid_html(c.CardGridInput(cards=[karte])),
        "content_card_html": web.render_content_card_html(karte),
        "datei_liste_html": web.render_datei_liste_html([datei], label="Liste"),
        "datei_zeile_html": web.render_datei_zeile_html(datei),
        "empty_state_html": web.render_empty_state_html(
            c.EmptyStateInput(message="Leer")
        ),
        "font_face": web.render_font_face("/fonts"),
        "footer_html": web.render_footer_html(
            c.FooterInput(
                segments=[{"text": "Ende"}], links=[{"label": "Start", "href": "/"}]
            )
        ),
        "fortschritt_html": web.render_fortschritt_html(
            c.FortschrittInput(anteil=0.5, label="Test", label_id="test")
        ),
        "kachel_html": web.render_kachel_html(
            c.KachelInput(
                kicker="Test", aussage="Text", link=("Start", "/"), titel_id="test"
            )
        ),
        "kpi_card_html": web.render_kpi_card_html(
            c.KpiCardInput(label="Test", value="1")
        ),
        "masthead_html": web.render_masthead_html(_masthead(True)),
        "page_header_html": web.render_page_header_html(
            c.PageHeaderInput(title="Titel")
        ),
        "pfad_zeile_html": web.render_pfad_zeile_html(c.PfadZeileInput()),
        "profilmenue_html": web.render_profilmenue_html(
            c.ProfilMenueInput(profil_href="/profil")
        ),
        "raumplan_html": web.render_raumplan_html(
            c.RaumplanInput(
                raeume=[
                    {
                        "slug": "start",
                        "label": "Start",
                        "href": "/",
                        "zweck": "Wahl",
                        "reiter": [],
                    }
                ]
            )
        ),
        "sparkline_svg": web.render_sparkline_svg(
            c.SparklineInput(values=[0, 1], width=60, height=20)
        ),
        "stand_zeile_html": web.render_stand_zeile_html(
            c.StandZeileInput(text="Heute")
        ),
        "status_punkt_html": web.render_status_punkt_html(
            c.StatusPunktInput(stufe="ok", wort="Gut")
        ),
        "strecken_verlauf_html": web.render_strecken_verlauf_html(
            strecke, kennung="weg"
        ),
        "streckenform_svg": web.render_streckenform_svg(
            c.StreckenformInput(punkte=[(0, 0), (1, 1)], beschreibung="Test")
        ),
        "sub_nav_html": web.render_sub_nav_html(_sub_nav()),
        "tier_chip_html": web.render_tier_chip_html(
            c.TierChipInput(tier="start", label="Start")
        ),
        "verlauf_chart_html": web.render_verlauf_chart_html(chart, kennung="test"),
        "wetter_strip_html": web.render_wetter_strip_html(
            c.WetterStripInput(days=[tag] * 3, location="Hier")
        ),
        "zeitraum_leiste_html": web.render_zeitraum_leiste_html(
            c.ZeitraumLeisteInput(
                optionen=[{"label": x, "href": "/" + x} for x in ("Tag", "Jahr")]
            )
        ),
        "chat_composer_html": chat_composer.render_chat_composer_html(
            chat.ChatComposerInput()
        ),
        "chat_composer_css": chat_composer.render_chat_composer_css(),
        "chat_stream_html": chat_stream.render_chat_stream_html(chat.ChatStreamInput()),
        "chat_stream_css": chat_stream.render_chat_stream_css(),
        "status_banner_html": status_banner.render_status_banner_html(
            chat.StatusBannerInput(message="Test")
        ),
        "status_banner_css": status_banner.render_status_banner_css(),
        "stream_cursor_html": stream_cursor.render_stream_cursor_html(
            chat.StreamCursorInput()
        ),
        "stream_cursor_css": stream_cursor.render_stream_cursor_css(),
    }


def _pruefsummen(namen):
    ausgaben = _ausgaben()
    for name in namen:
        if name not in ausgaben:
            ausgaben[name] = getattr(web, "render_" + name)()
    return {k: sha256(v.encode("utf-8")).hexdigest() for k, v in ausgaben.items()}


def test_web_bestand_bytegleich():
    erwartet = json.loads(GOLDEN.read_text(encoding="utf-8"))
    assert _pruefsummen(erwartet) == erwartet
