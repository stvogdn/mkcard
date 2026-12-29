"""Tests for the two optional notes: inside_note and back_note.

inside_note lands in the printable area of the lower-left quadrant. back_note lands in
the upper-right quadrant, rotated 180 degrees like the credit, and below it.
"""

from pathlib import Path

import pytest

from mkcard.mkcard import (
    CREDIT_TOP_IN,
    NOTE_GAP_IN,
    NOTE_PT,
    NOTE_SIDE_IN,
    PANEL_H,
    PANEL_W,
    Card,
    build_html,
)

IMAGE = Path(__file__).resolve().parent.parent / "examples" / "holiday" / "christmas-tree.png"


def html_for(**cfg) -> str:
    base = {"image": str(IMAGE), "message": "one\ntwo"}
    base.update(cfg)
    card = Card.from_mapping(base)
    return build_html(card, card.image.as_uri())


# ---------------------------------------------------------------- inside_note
def test_inside_note_is_rendered_in_the_lower_left_panel():
    markup = html_for(inside_note="With love, El")
    assert 'class="panel note-panel-l"' in markup
    assert '<div class="note inside-note">With love, El</div>' in markup
    # lower-left quadrant: left edge, second row of panels
    assert f".note-panel-l {{ left: 0; top: {PANEL_H}in; }}" in markup


def test_inside_note_is_twelve_point_and_centred():
    markup = html_for(inside_note="With love, El")
    assert f"font-size: {NOTE_PT}pt" in markup
    assert NOTE_PT == 12
    assert "text-align: center" in markup
    assert f"left: {NOTE_SIDE_IN}in" in markup and f"right: {NOTE_SIDE_IN}in" in markup


def test_inside_note_is_centred_vertically_in_its_panel():
    markup = html_for(inside_note="With love, El")
    assert ".inside-note { top: 50%; transform: translateY(-50%); }" in markup


def test_inside_note_keeps_its_line_breaks():
    markup = html_for(inside_note="line one\nline two")
    assert "line one<br>line two" in markup


# ------------------------------------------------------------------ back_note
def test_back_note_is_rendered_in_the_upper_right_panel():
    markup = html_for(back_note="Printed with mkcard")
    assert 'class="panel note-panel-r"' in markup
    assert f".note-panel-r {{ left: {PANEL_W}in; top: 0; }}" in markup


def test_back_note_is_rotated_180_degrees():
    markup = html_for(back_note="Printed with mkcard")
    assert ".back-note { transform: rotate(180deg); }" in markup


def test_back_note_sits_below_the_credit():
    markup = html_for(credit="Created by mkcard.", back_note="Printed with mkcard")
    expected = CREDIT_TOP_IN + NOTE_GAP_IN
    assert f"top: {expected:g}in;" in markup
    assert expected > CREDIT_TOP_IN


def test_back_note_respects_a_moved_credit():
    markup = html_for(credit="Created", credit_top=1.2, back_note="Printed")
    assert f"top: {(1.2 + NOTE_GAP_IN):g}in;" in markup


def test_back_note_alone_starts_at_the_printable_top():
    """No credit to sit below, so it starts where the credit would have."""
    markup = html_for(back_note="Printed with mkcard")
    assert f"top: {CREDIT_TOP_IN}in;" in markup


def test_back_note_never_starts_above_the_printable_top():
    markup = html_for(credit="Created", credit_top=0.1, back_note="Printed")
    assert f"top: {CREDIT_TOP_IN}in;" in markup


# --------------------------------------------------------------------- common
def test_notes_are_twelve_point_when_both_are_present():
    markup = html_for(inside_note="inside", back_note="back")
    assert f"font-size: {NOTE_PT}pt" in markup
    assert "inside-note" in markup and "back-note" in markup


def test_no_notes_no_markup_no_css():
    markup = html_for()
    assert "note-panel" not in markup
    assert "inside-note" not in markup
    assert "back-note" not in markup


def test_notes_are_escaped():
    markup = html_for(inside_note="<script>alert(1)</script>", back_note="a & b")
    assert "<script>" not in markup
    assert "&lt;script&gt;" in markup
    assert "a &amp; b" in markup


def test_blank_notes_render_nothing():
    markup = html_for(inside_note="   ", back_note="\n\n")
    assert "note-panel" not in markup


def test_notes_use_the_message_typeface():
    """Notes belong to the card, not to the machine: same serif as the message."""
    markup = html_for(inside_note="inside")
    assert '"Palatino"' in markup
