"""Tests for the optional inverted credit line in the upper-right quadrant."""

from mkcard.mkcard import build_html

IMAGE = "file:///tmp/x.png"


def html_for(**cfg) -> str:
    base = {"image": "x.png", "message": "one\ntwo"}
    base.update(cfg)
    return build_html(base, IMAGE)


def test_credit_band_is_rendered():
    markup = html_for(credit="Created by mkcard.")
    assert 'class="panel credit-panel"' in markup
    assert '<div class="credit">Created by mkcard.</div>' in markup


def test_credit_sits_in_the_upper_right_quadrant():
    markup = html_for(credit="Created by mkcard.")
    assert ".credit-panel { left: 4.25in; top: 0; }" in markup


def test_credit_is_small_inverted_and_centred():
    markup = html_for(credit="Created by mkcard.")
    assert "font-size: 7.5pt" in markup
    assert "background: #24201C" in markup          # inverted: dark bar
    assert "color: #FFFFFF" in markup               # light text on it
    assert "justify-content: center" in markup      # centred across the band
    assert "text-transform: uppercase" in markup


def test_credit_band_spans_the_panel_width():
    markup = html_for(credit="Created by mkcard.")
    assert "left: 0; right: 0; height: 0.34in" in markup


def test_no_credit_key_means_no_band():
    markup = html_for()
    assert "credit-panel" not in markup
    assert "7.5pt" not in markup


def test_blank_credit_is_ignored():
    for value in ("", "   ", None):
        markup = html_for(credit=value)
        assert "credit-panel" not in markup, value


def test_credit_is_escaped():
    markup = html_for(credit='<b>&"quoted"</b>')
    assert "&lt;b&gt;&amp;" in markup
    assert "<b>" not in markup


def test_credit_is_trimmed():
    markup = html_for(credit="  Created by mkcard.  ")
    assert '<div class="credit">Created by mkcard.</div>' in markup


def test_credit_does_not_disturb_the_message_panel():
    markup = html_for(credit="Created by mkcard.")
    assert 'class="panel text-panel"' in markup
    assert '<p class="msg">one</p>' in markup
    assert '<p class="accent">two</p>' in markup      # last line stays accent italic
