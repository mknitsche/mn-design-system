"""Post-Symbol im Masthead (0.37.0): ganz links in der rechten Gruppe, Zahl optional oder client-seitig."""

import pytest
from pydantic import ValidationError

from mn_design_system.components._patterns.contracts import (
    MastheadEmblem,
    MastheadInput,
    MastheadPost,
    MastheadTierItem,
    ProfilMenueInput,
    WebTier,
)
from mn_design_system.components.web.masthead import (
    render_masthead_css,
    render_masthead_html,
)


def _kopf(**kw):
    return MastheadInput(
        emblem=MastheadEmblem(src="/e.svg", alt="E", href="/"),
        wordmark="w",
        tier_items=[MastheadTierItem(label="Start", href="/", tier=WebTier.START)],
        **kw,
    )


def test_post_steht_vor_chip_und_profil():
    from mn_design_system.components._patterns.contracts import MastheadChip

    html = render_masthead_html(
        _kopf(
            post=MastheadPost(href="/post", zahl=3),
            context_chip=MastheadChip(tier=WebTier.START, label="Start · GREEN"),
            profil=ProfilMenueInput(profil_href="/profil/"),
        )
    )
    kontext = html.split('<div class="mn-masthead__context">', 1)[1]
    assert kontext.index("mn-masthead__post") < kontext.index("mn-masthead__chip")
    assert kontext.index("mn-masthead__chip") < kontext.index("mn-masthead__profil")
    assert '<a class="mn-masthead__post" href="/post">' in html
    assert '<span class="mn-masthead__post-zahl">3</span>' in html
    assert '<span class="mn-masthead__post-wort">Post</span>' in html


def test_zahl_leer_mit_hydration_slot():
    html = render_masthead_html(
        _kopf(post=MastheadPost(href="/post", zahl_id="kopf-post-zahl"))
    )
    assert '<span class="mn-masthead__post-zahl" id="kopf-post-zahl"></span>' in html


def test_ohne_post_kein_symbol():
    assert "mn-masthead__post" not in render_masthead_html(_kopf())


def test_href_nur_intern_zahl_nicht_negativ():
    with pytest.raises(ValidationError):
        MastheadPost(href="https://fremd.example/")
    with pytest.raises(ValidationError):
        MastheadPost(href="/post", zahl=-1)


def test_css_blendet_leere_zahl_aus_und_wort_am_handy():
    css = render_masthead_css(kompakt=True, post=True)
    assert "mn-masthead__post" not in render_masthead_css(kompakt=True)
    assert ".mn-masthead__post-zahl:empty" in css
    assert ".mn-masthead--kompakt .mn-masthead__post-wort" in css
