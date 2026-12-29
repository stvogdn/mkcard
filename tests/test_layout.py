"""Structural tests for the quadrant layout.

The mapping is a property of the CSS and the fold steps, not of any one run. These
assertions catch what the retired --check flag and foldsim.py used to re-derive from a
rendered PDF — a moved panel, a lost rotation, a resized sheet — in milliseconds, with no
renderer, no external tool and no Chrome.
"""

from pathlib import Path

import pytest

from mkcard.mkcard import FOLD_STEPS, PANEL_H, PANEL_W, Card, build_html, main

IMAGE = Path(__file__).resolve().parent.parent / "examples" / "holiday" / "christmas-tree.png"


def make_card(**kw) -> Card:
    cfg = {"image": str(IMAGE), "message": "one\ntwo"}
    cfg.update(kw)
    return Card.from_mapping(cfg)


@pytest.fixture
def markup() -> str:
    card = make_card()
    return build_html(card, card.image.as_uri())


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
    card = make_card(message="one")
    assert "credit-panel" not in build_html(card, card.image.as_uri())


def test_fold_steps_are_the_ones_the_notes_print():
    assert "TOP half back behind the bottom half" in FOLD_STEPS[0]
    assert "LEFT edge across to the right" in FOLD_STEPS[1]


def test_check_flag_is_gone(capsys):
    """--check was retired: the layout is a constant, not a runtime question."""
    with pytest.raises(SystemExit) as info:
        main(["--check", "card.toml"])
    assert info.value.code == 2
    assert "--check" not in capsys.readouterr().out


def test_layout_flag_is_gone(capsys):
    """--layout printed a constant the README already spells out and these tests pin."""
    with pytest.raises(SystemExit) as info:
        main(["--layout"])
    assert info.value.code == 2
    assert "--layout" not in capsys.readouterr().out


def test_help_lists_the_surviving_flags(capsys):
    with pytest.raises(SystemExit):
        main(["--help"])
    out = capsys.readouterr().out
    for flag in ("--out", "--notes", "--version"):
        assert flag in out
