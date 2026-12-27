"""Web-Renderer (HTML + CSS-Custom-Property-Tokens) — Welle E.0 (S238).

Konsumiert dieselben Pydantic-Contracts wie der pdf/-Renderer
(`mn_design_system.components._patterns.contracts`).

Output: HTML-Strings, die mit `dist/css/tokens.css` als CSS-Variablen-Quelle
zusammenarbeiten. Konsumenten muessen `tokens.css` in ihren Build-Output
einbinden:

    <link rel="stylesheet" href="path/to/tokens.css">

Komponenten-spezifisches CSS (Layout, nicht Token-Werte) wird inline pro
Komponente geliefert (`render_kpi_card_css()`-Funktion). So kann ein
Konsument entweder:
  (a) das CSS einmal in seinen Build-Output schreiben (`render_*_css()` aufrufen,
      Output cachen), oder
  (b) inline pro HTML-Snippet einbinden (`render_kpi_card_html(input, inline_css=True)`).

Status: Erst-Implementierung (Welle E.0). Foto-Homepage ist erster Konsument
ab PRJ-9.
"""

from mn_design_system.components.web.anhang import (
    render_anhang_html,
    render_anhang_js,
)
from mn_design_system.components.web.ansicht import (
    render_ansicht_css,
    render_ansicht_html,
    render_ansicht_js,
)
from mn_design_system.components.web.auswahl_chip import (
    render_auswahl_chip_css,
    render_auswahl_chip_html,
    render_auswahl_chip_js,
)
from mn_design_system.components.web.back_link import (
    render_back_link_css,
    render_back_link_html,
)
from mn_design_system.components.web.bedien import render_bedien_css
from mn_design_system.components.web.blatt import (
    render_blatt_html,
    render_blatt_js,
    render_blatt_wahl_html,
)
from mn_design_system.components.web.breite import (
    BREITE_STUFEN,
    render_breite_css,
)
from mn_design_system.components.web.buchstabenleiste import (
    render_buchstabenleiste_css,
    render_buchstabenleiste_html,
    render_buchstabenleiste_js,
)
from mn_design_system.components.web.content_card import (
    render_card_grid_css,
    render_card_grid_html,
    render_content_card_css,
    render_content_card_html,
)
from mn_design_system.components.web.datei_zeile import (
    render_datei_liste_html,
    render_datei_zeile_css,
    render_datei_zeile_html,
)
from mn_design_system.components.web.desk import (
    render_anzeige_html,
    render_buehne_html,
    render_etappenlinie_html,
    render_karte_html,
    render_kreis_html,
    render_liste_html,
    render_schritt_html,
    render_wochenkaestchen_html,
    render_ziellinie_html,
)
from mn_design_system.components.web.desk_css import (
    render_anhang_css,
    render_blatt_css,
    render_desk_css,
    render_ki_knopf_css,
)
from mn_design_system.components.web.ecken import render_ecken_css
from mn_design_system.components.web.empty_state import (
    render_empty_state_css,
    render_empty_state_html,
)
from mn_design_system.components.web.footer import (
    render_footer_css,
    render_footer_html,
)
from mn_design_system.components.web.fortschritt import (
    render_fortschritt_css,
    render_fortschritt_html,
)
from mn_design_system.components.web.foundation import (
    ECHARTS_DATEI,
    ECHARTS_VERSION,
    LOGO_KOPF_DATEI,
    LOGO_VOLL_DATEI,
    LESE_SCHRIFTEN,
    WEB_SCHRIFTEN,
    css_font_stack,
    logos_dir,
    render_font_face,
    render_foundation_css,
    render_initiale_css,
    vendor_js_dir,
    web_font_dir,
)
from mn_design_system.components.web.kachel import (
    render_kachel_css,
    render_kachel_html,
)
from mn_design_system.components.web.ki_knopf import (
    render_ki_knopf_html,
    render_ki_knopf_js,
)
from mn_design_system.components.web.kpi_card import (
    render_kpi_card_css,
    render_kpi_card_html,
)
from mn_design_system.components.web.leerzeile import render_leerzeile_html
from mn_design_system.components.web.masthead import (
    render_masthead_css,
    render_masthead_html,
    render_profil_knopf_html,
)
from mn_design_system.components.web.page_header import (
    render_page_header_css,
    render_page_header_html,
)
from mn_design_system.components.web.pfad_zeile import (
    render_pfad_zeile_css,
    render_pfad_zeile_html,
)
from mn_design_system.components.web.profilmenue import (
    render_profilmenue_css,
    render_profilmenue_html,
)
from mn_design_system.components.web.raumplan import (
    render_raumplan_css,
    render_raumplan_html,
)
from mn_design_system.components.web.rueckmeldung import (
    render_rueckmeldung_html,
    render_rueckmeldung_js,
)
from mn_design_system.components.web.satzspiegel import render_satzspiegel_css
from mn_design_system.components.web.schema import (
    render_schema_ansicht_js,
    render_schema_js,
)
from mn_design_system.components.web.schrift import (
    SCHRIFT_STUFEN,
    render_schrift_css,
)
from mn_design_system.components.web.sparkline import render_sparkline_svg
from mn_design_system.components.web.stand_zeile import (
    render_stand_zeile_css,
    render_stand_zeile_html,
    render_stand_zeile_js,
)
from mn_design_system.components.web.status_punkt import (
    render_status_punkt_css,
    render_status_punkt_html,
)
from mn_design_system.components.web.strecken_verlauf import (
    render_strecken_verlauf_html,
    strecken_verlauf_option,
)
from mn_design_system.components.web.streckenform import (
    render_streckenform_css,
    render_streckenform_svg,
)
from mn_design_system.components.web.sub_nav import (
    render_sub_nav_css,
    render_sub_nav_html,
    render_sub_nav_js,
)
from mn_design_system.components.web.tier_chip import (
    render_tier_chip_css,
    render_tier_chip_html,
)
from mn_design_system.components.web.verlauf_chart import (
    echarts_theme,
    render_verlauf_chart_css,
    render_verlauf_chart_html,
    render_verlauf_chart_js,
    verlauf_chart_option,
)
from mn_design_system.components.web.wetter_strip import (
    render_wetter_strip_css,
    render_wetter_strip_html,
)
from mn_design_system.components.web.zeitraum_leiste import (
    render_zeitraum_leiste_css,
    render_zeitraum_leiste_html,
)

__all__ = [
    "BREITE_STUFEN",
    "ECHARTS_DATEI",
    "ECHARTS_VERSION",
    "LOGO_KOPF_DATEI",
    "LOGO_VOLL_DATEI",
    "SCHRIFT_STUFEN",
    "LESE_SCHRIFTEN",
    "WEB_SCHRIFTEN",
    "css_font_stack",
    "echarts_theme",
    "logos_dir",
    "render_ansicht_css",
    "render_ansicht_html",
    "render_ansicht_js",
    "render_auswahl_chip_css",
    "render_auswahl_chip_html",
    "render_auswahl_chip_js",
    "render_back_link_css",
    "render_back_link_html",
    "render_bedien_css",
    "render_blatt_css",
    "render_blatt_html",
    "render_blatt_js",
    "render_blatt_wahl_html",
    "render_breite_css",
    "render_buchstabenleiste_css",
    "render_buchstabenleiste_html",
    "render_buchstabenleiste_js",
    "render_card_grid_css",
    "render_card_grid_html",
    "render_content_card_css",
    "render_content_card_html",
    "render_datei_liste_html",
    "render_datei_zeile_css",
    "render_datei_zeile_html",
    "render_anzeige_html",
    "render_buehne_html",
    "render_etappenlinie_html",
    "render_karte_html",
    "render_kreis_html",
    "render_liste_html",
    "render_schritt_html",
    "render_wochenkaestchen_html",
    "render_ziellinie_html",
    "render_desk_css",
    "render_anhang_css",
    "render_anhang_html",
    "render_anhang_js",
    "render_ki_knopf_css",
    "render_ki_knopf_html",
    "render_ki_knopf_js",
    "render_ecken_css",
    "render_empty_state_css",
    "render_empty_state_html",
    "render_font_face",
    "render_footer_css",
    "render_footer_html",
    "render_fortschritt_css",
    "render_fortschritt_html",
    "render_foundation_css",
    "render_initiale_css",
    "render_kachel_css",
    "render_kachel_html",
    "render_kpi_card_css",
    "render_kpi_card_html",
    "render_leerzeile_html",
    "render_masthead_css",
    "render_masthead_html",
    "render_page_header_css",
    "render_page_header_html",
    "render_pfad_zeile_css",
    "render_pfad_zeile_html",
    "render_profil_knopf_html",
    "render_profilmenue_css",
    "render_profilmenue_html",
    "render_raumplan_css",
    "render_raumplan_html",
    "render_rueckmeldung_html",
    "render_rueckmeldung_js",
    "render_satzspiegel_css",
    "render_schema_ansicht_js",
    "render_schema_js",
    "render_schrift_css",
    "render_sparkline_svg",
    "render_stand_zeile_css",
    "render_stand_zeile_html",
    "render_stand_zeile_js",
    "render_status_punkt_css",
    "render_status_punkt_html",
    "render_strecken_verlauf_html",
    "render_streckenform_css",
    "render_streckenform_svg",
    "render_sub_nav_css",
    "render_sub_nav_html",
    "render_sub_nav_js",
    "render_tier_chip_css",
    "render_tier_chip_html",
    "render_verlauf_chart_css",
    "render_verlauf_chart_html",
    "render_verlauf_chart_js",
    "render_wetter_strip_css",
    "render_wetter_strip_html",
    "render_zeitraum_leiste_css",
    "render_zeitraum_leiste_html",
    "strecken_verlauf_option",
    "vendor_js_dir",
    "verlauf_chart_option",
    "web_font_dir",
]
