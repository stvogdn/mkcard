"""Integration tests for mkcard: a real card.toml through the real loader."""

import shutil
from pathlib import Path

import pytest

from mkcard.mkcard import Card, build_html, load_config, notes_text

EXAMPLES = Path(__file__).resolve().parent.parent / "examples" / "holiday"
IMAGE = EXAMPLES / "christmas-tree.png"


def test_committed_example_parses():
    """Test that the committed example card still parses."""
    path = EXAMPLES / "card.toml"
    # no existence guard: the example is tracked, so its absence is a failure
    assert path.is_file(), f"missing committed example: {path}"
    card = Card.from_mapping(load_config(path), EXAMPLES)
    assert card.image == IMAGE.resolve()
    assert card.title == "Holiday card"
    assert card.output == "card-holiday.pdf"
    assert card.message.startswith("Happy Holidays")
    assert card.ornament == "tree"
    assert card.margin == 0.5
    assert card.accent == "#A8302F"
    assert card.credit == "Created by mkcard."


def test_complete_card_definition(tmp_path):
    """Every documented key round-trips from TOML to Card."""
    shutil.copyfile(IMAGE, tmp_path / "photo.png")
    path = tmp_path / "card.toml"
    path.write_text(
        'image = "photo.png"\n'
        'message = """\nHappy New Year\n2026\n"""\n'
        'output = "newyear.pdf"\n'
        'title = "New Year Card"\n'
        'fit = "cover"\n'
        "margin = 0.5\n"
        "frame = false\n"
        'focus = "40% 50%"\n'
        'accent = "#FF0000"\n'
        "last_line_accent = true\n"
        'ornament = "sparkle"\n'
        "text_size = 20\n"
        'credit = "Created by mkcard."\n'
        "credit_top = 1.1\n"
        'inside_note = "With love, El"\n'
        'back_note = "Printed on the OfficeJet"\n',
        encoding="utf-8",
    )
    card = Card.from_mapping(load_config(path), tmp_path)

    assert card.image == (tmp_path / "photo.png").resolve()
    assert card.message.splitlines() == ["Happy New Year", "2026"]
    assert card.output == "newyear.pdf"
    assert card.title == "New Year Card"
    assert card.fit == "cover"
    assert card.margin == 0.5
    assert card.frame is False
    assert card.focus == "40% 50%"
    assert card.accent == "#FF0000"
    assert card.last_line_accent is True
    assert card.ornament == "sparkle"
    assert card.text_size == 20
    assert card.credit == "Created by mkcard."
    assert card.credit_top == 1.1
    assert card.inside_note == "With love, El"
    assert card.back_note == "Printed on the OfficeJet"


def test_toml_comments_are_not_part_of_the_value(tmp_path):
    shutil.copyfile(IMAGE, tmp_path / "photo.png")
    path = tmp_path / "card.toml"
    path.write_text(
        'image = "photo.png"   # relative to this file\n'
        'message = "hello"\n'
        "margin = 0.5          # half-inch white border\n"
        'accent = "#A8302F"    # colour code\n',
        encoding="utf-8",
    )
    card = Card.from_mapping(load_config(path), tmp_path)
    assert card.margin == 0.5
    assert card.accent == "#A8302F"


def test_missing_message_names_the_file():
    with pytest.raises(SystemExit) as info:
        Card.from_mapping({"image": str(IMAGE)}, source="card.toml")
    assert "card.toml: missing required key 'message'" in str(info.value)


def test_missing_image_file_is_reported(tmp_path):
    with pytest.raises(SystemExit) as info:
        Card.from_mapping({"image": "nope.png", "message": "hi"}, tmp_path)
    assert "image not found" in str(info.value)


def test_empty_message_is_rejected():
    with pytest.raises(SystemExit) as info:
        Card.from_mapping({"image": str(IMAGE), "message": "   \n"}, source="card.toml")
    assert "message is empty" in str(info.value)


def test_bad_toml_is_a_plain_message_not_a_traceback(tmp_path):
    path = tmp_path / "card.toml"
    path.write_text('image = "x.png"\nmessage = "unterminated\n', encoding="utf-8")
    with pytest.raises(SystemExit) as info:
        load_config(path)
    assert "card.toml" in str(info.value)


def test_example_renders_markup_with_the_message_and_credit():
    card = Card.from_mapping(load_config(EXAMPLES / "card.toml"), EXAMPLES)
    markup = build_html(card, card.image.as_uri())
    assert '<p class="msg">Happy Holidays</p>' in markup
    assert '<p class="accent">and a bright new year</p>' in markup
    assert "<span>Created by mkcard.</span>" in markup


def test_notes_text_names_the_pdf_and_the_fold():
    text = notes_text("card-holiday.pdf")
    assert text.startswith("card-holiday.pdf — print on one side")
    assert "Fold the TOP half back behind the bottom half." in text
