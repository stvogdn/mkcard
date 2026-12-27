"""Structural tests for the quadrant layout.

`--check` used to rasterize the PDF and run foldsim on every command, and it printed the
same four lines every time: the mapping is a property of the CSS and the two fold
constants, not of the run. These assertions catch what it was guarding against — a moved
panel, a lost rotation, a resized sheet — in milliseconds, with no renderer, no external
tool and no Chrome.
"""

import pytest

from mkcard.mkcard import FOLD_F1, FOLD_F2, PANEL_H, PANEL_W, build_html, main

IMAGE = "file:///tmp/x.png"


@pytest.fixture
def markup() -> str:
    return build_html({"image": "x.png", "message": "one\ntwo"}, IMAGE)


def test_sheet_is_letter(markup):
    assert "size: 8.5in 11in" in markup


def test_panels_are_quarter_sheets():
    assert (PANEL_W, PANEL_H) == (4.25, 5.5)


def test_cover_panel_occupies_the_top_left_and_is_pre_rotated(markup):
    """The first fold flips that quadrant, so the cover is drawn upside down on the sheet."""
    assert ".cover-panel { left: 0; top: 0; transform: rotate(180deg); }" in markup


def test_message_panel_occupies_the_bottom_right(markup):
    assert f".text-panel {{ left: {PANEL_W}in; top: {PANEL_H}in; }}" in markup


def test_upper_right_quadrant_is_blank_except_for_the_credit():
    plain = build_html({"image": "x.png", "message": "one"}, IMAGE)
    assert "credit-panel" not in plain


def test_fold_constants_match_the_documented_sequence():
    """foldsim.py is run by hand with this sequence; keep the two in step."""
    assert FOLD_F1 == ("h", "top", "back")
    assert FOLD_F2 == ("v", "left", "front")


def test_check_flag_is_gone(capsys):
    """--check was retired in 0.1.7: the layout is a constant, not a runtime question."""
    with pytest.raises(SystemExit) as info:
        main(["--check", "card.yaml"])
    assert info.value.code == 2
    assert "--check" not in capsys.readouterr().out
