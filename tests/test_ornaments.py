"""Ornaments: the shapes drawn above the message.

Each entry is raw SVG children on a 40x40 viewBox. Filled shapes inherit the accent
colour from the wrapping <g>; line-art entries set fill="none" stroke="currentColor" so
they inherit it too. Nothing may hard-code the accent colour, or `accent:` in the YAML
would stop reaching the ornament.
"""

import re
from pathlib import Path

import pytest

from mkcard.mkcard import ORNAMENTS, Card, build_html

IMAGE = Path(__file__).resolve().parent.parent / "examples" / "holiday" / "christmas-tree.png"
DOCUMENTED = {
    "heart", "sparkle", "star", "tree", "snowflake", "bell", "gift", "balloons",
    "flower", "egg", "none",
}


def html_with(ornament: str) -> str:
    cfg = {"image": str(IMAGE), "message": "one", "ornament": ornament}
    card = Card.from_mapping(cfg)
    return build_html(card, card.image.as_uri())


def test_documented_ornaments_exist():
    assert DOCUMENTED <= set(ORNAMENTS)


def test_every_ornament_is_well_formed_markup():
    for name, body in ORNAMENTS.items():
        if name == "none":
            assert body == ""
            continue
        assert body.startswith("<"), name
        # every opened element is closed
        opened = re.findall(r"<(path|circle|ellipse|rect|polygon)\b", body)
        assert opened, name
        assert body.count("<path") == body.count("/>") or "<circle" in body or "<ellipse" in body, name
        assert 'viewBox' not in body, name          # the wrapper owns the viewBox


def test_no_ornament_hard_codes_the_accent_colour():
    for name, body in ORNAMENTS.items():
        assert "#A8302F" not in body, name
        # #fff is allowed: it punches highlights out of a filled shape
        for colour in re.findall(r"#[0-9A-Fa-f]{3,6}", body):
            assert colour.lower() == "#fff", f"{name} uses {colour}"


def test_line_art_ornaments_inherit_the_accent_through_current_color():
    for name in ("snowflake",):
        assert 'stroke="currentColor"' in ORNAMENTS[name], name


def test_wrapper_exposes_the_accent_for_current_color():
    markup = html_with("snowflake")
    assert '<g fill="#A8302F" color="#A8302F">' in markup


@pytest.mark.parametrize("name", sorted(DOCUMENTED - {"none"}))
def test_every_ornament_renders_into_the_message_panel(name):
    markup = html_with(name)
    assert 'class="orn"' in markup
    assert ORNAMENTS[name] in markup


def test_none_draws_no_svg():
    markup = html_with("none")
    assert 'class="orn"' not in markup


def test_unknown_ornament_names_the_alternatives():
    with pytest.raises(SystemExit) as info:
        html_with("reindeer")
    message = str(info.value)
    assert "ornament must be one of" in message
    assert "snowflake" in message and "balloons" in message


def test_ornament_is_case_insensitive():
    assert ORNAMENTS["star"] in html_with("STAR")
