"""Tests for the optional credit line in the upper-right quadrant.

"Inverted" means printed upside down — a 180 degree rotation of the text — not
white-on-dark. These tests pin that, and pin the absence of any background band.
"""

from pathlib import Path

import pytest

from mkcard.mkcard import CREDIT_TOP_IN, Card, build_html

IMAGE = Path(__file__).resolve().parent.parent / "examples" / "holiday" / "christmas-tree.png"


def html_for(**cfg) -> str:
    base = {"image": str(IMAGE), "message": "one\ntwo"}
    base.update(cfg)
    card = Card.from_mapping(base)
    return build_html(card, card.image.as_uri())


def test_credit_is_rendered():
    markup = html_for(credit="Created by mkcard.")
    assert 'class="panel credit-panel"' in markup
    assert "<span>Created by mkcard.</span>" in markup


def test_credit_sits_in_the_upper_right_quadrant_at_the_top():
    markup = html_for(credit="Created by mkcard.")
    assert ".credit-panel { left: 4.25in; top: 0; }" in markup
    assert f"top: {CREDIT_TOP_IN}in" in markup
    # inkjets have an unprintable margin: keep the line clear of the edge
    assert CREDIT_TOP_IN >= 0.45


def test_credit_is_small_and_plain():
    markup = html_for(credit="Created by mkcard.")
    assert "font-size: 7.5pt" in markup
    assert "color: #24201C" in markup          # ordinary ink, same as the message


def test_credit_is_printed_upside_down():
    markup = html_for(credit="Created by mkcard.")
    # anchored to the credit rule: the cover panel also rotates 180
    assert ".credit span { display: inline-block; transform: rotate(180deg); }" in markup


def test_credit_has_no_reversed_colour_band():
    """The first attempt read 'inverted' as knocked out of a dark bar; it is not."""
    markup = html_for(credit="Created by mkcard.")
    assert "background: #24201C" not in markup
    assert "color: #FFFFFF" not in markup
    assert "#FFFFFF" not in markup


def test_credit_is_centred_without_tracking_or_case_change():
    markup = html_for(credit="Created by mkcard.")
    assert "text-align: center" in markup
    assert "text-transform" not in markup
    assert "letter-spacing: 0.16em" not in markup


def test_no_credit_key_means_no_credit():
    markup = html_for()
    assert "credit-panel" not in markup
    # the cover panel legitimately rotates 180 too, so look for the credit rules
    assert ".credit {" not in markup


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
    assert "<span>Created by mkcard.</span>" in markup


def test_credit_does_not_disturb_the_message_panel():
    markup = html_for(credit="Created by mkcard.")
    assert 'class="panel text-panel"' in markup
    assert '<p class="msg">one</p>' in markup
    assert '<p class="accent">two</p>' in markup


# ------------------------------------------------- where the line sits vertically

def test_credit_uses_the_default_offset():
    markup = html_for(credit="Created by mkcard.")
    assert f"top: {CREDIT_TOP_IN}in" in markup


def test_default_offset_clears_the_measured_printer_margin():
    """Measured on an HP OfficeJet 4500: nothing at 0.5in prints, 0.75in is the first line
    that does. The default has to sit below that boundary, not on it."""
    assert CREDIT_TOP_IN >= 0.85


def test_credit_top_overrides_the_offset():
    markup = html_for(credit="Created by mkcard.", credit_top="1.1")
    assert "top: 1.1in" in markup


def test_credit_top_accepts_a_number_as_well_as_a_string():
    from decimal import Decimal
    assert "top: 0.9in" in html_for(credit="x", credit_top=0.9)
    assert "top: 0.9in" in html_for(credit="x", credit_top=Decimal("0.9"))


def test_credit_top_must_be_a_number():
    with pytest.raises(SystemExit) as info:
        html_for(credit="x", credit_top="half an inch")
    assert "credit_top" in str(info.value)


def test_credit_top_must_stay_inside_the_panel():
    with pytest.raises(SystemExit):
        html_for(credit="x", credit_top="9")
    with pytest.raises(SystemExit):
        html_for(credit="x", credit_top="-1")
