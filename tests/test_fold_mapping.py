"""Pin which quadrant lands on which face of the folded card.

This is the fact the README, `--layout` and the credit line all describe, and it was
once documented wrongly: the back of the card is the upper-right quadrant, not blank
paper. foldsim reported it as blank for months because it composed the back view in the
stack's front-to-back order, leaving the front-most layer's blank reverse on top. These
tests drive the same simulator the dev script uses and assert the mapping end to end.
"""

from pathlib import Path

import pytest

Image = pytest.importorskip("PIL.Image")
ImageDraw = pytest.importorskip("PIL.ImageDraw")

from mkcard import foldsim  # noqa: E402  (after the PIL guard)

SEQ = [("h", "top", "back"), ("v", "left", "front")]
SIZE = 400
MARKS = {"TL": (0, 0), "TR": (1, 0), "BL": (0, 1), "BR": (1, 1)}


def marked_sheet():
    """A sheet with one black block labelled per quadrant, so identity is unambiguous."""
    image = Image.new("RGB", (SIZE, SIZE), "white")
    draw = ImageDraw.Draw(image)
    for name, (cx, cy) in MARKS.items():
        x0, y0 = cx * SIZE // 2, cy * SIZE // 2
        draw.rectangle([x0 + 20, y0 + 20, x0 + SIZE // 2 - 20, y0 + SIZE // 2 - 20], fill="black")
        draw.text((x0 + 30, y0 + 30), name, fill="white")
    return image


@pytest.fixture(scope="module")
def folded():
    outside = marked_sheet().convert("RGBA")
    inside = Image.new("RGBA", (SIZE, SIZE), (255, 255, 255, 255))
    front, back, opened = foldsim.run(outside, inside, SEQ)
    tiles = foldsim.tiles_of(marked_sheet())
    w2 = opened.width // 2
    return {
        "front": foldsim.identify(front, tiles),
        "back": foldsim.identify(back, tiles),
        "inside_left": foldsim.identify(opened.crop((0, 0, w2, opened.height)), tiles),
        "inside_right": foldsim.identify(opened.crop((w2, 0, opened.width, opened.height)), tiles),
    }


def test_front_is_the_top_left_quadrant_rotated(folded):
    assert folded["front"] == "TL rot180"


def test_back_is_the_top_right_quadrant_rotated(folded):
    """Not blank paper: the top half of the sheet is the outside of the card."""
    assert folded["back"] == "TR rot180"


def test_inside_is_the_bottom_row(folded):
    assert folded["inside_left"] == "BL as-printed"
    assert folded["inside_right"] == "BR as-printed"


def test_every_quadrant_is_used(folded):
    """Four quadrants, four faces — nothing is wasted on a single-sided sheet."""
    landed = " ".join(folded.values())
    for quadrant in MARKS:
        assert quadrant in landed, quadrant
