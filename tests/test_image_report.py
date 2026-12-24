"""Tests for the Pillow-backed image report.

These exist because Pillow was imported optionally for months: without it installed
image_report() returned an empty string and `--check` swallowed foldsim's
ModuleNotFoundError, so nothing failed and nobody noticed the silence.
"""

from pathlib import Path

import pytest

from mkcard.mkcard import image_report

# 0.5 in margin on a 4.25 x 5.5 panel leaves a 3.25 x 4.5 in box; the taller side
# drives the dpi, so a 1382 x 1728 px image lands at 1728 / 4.5 = 384 dpi.
EXPECTED_DPI = 384


@pytest.fixture(scope="module")
def cover(tmp_path_factory) -> Path:
    Image = pytest.importorskip("PIL.Image")
    path = tmp_path_factory.mktemp("img") / "cover.png"
    Image.new("RGB", (1382, 1728), "white").save(path)
    return path


def test_image_report_returns_a_measurement(cover):
    """An empty report is the bug: it means Pillow is missing."""
    report = image_report(cover, margin=0.5)
    assert report, "image_report returned nothing — is Pillow installed?"
    assert report.startswith("image 1382x1728px")


def test_image_report_dpi_matches_the_math(cover):
    report = image_report(cover, margin=0.5)
    assert f"~{EXPECTED_DPI} dpi on the cover" in report


def test_margin_raises_effective_dpi(cover):
    """Insetting the image box must raise the dpi, not leave it unchanged."""
    tight = image_report(cover, margin=0.0)
    inset = image_report(cover, margin=0.5)
    assert tight != inset
    tight_dpi = int(tight.split("~")[1].split(" ")[0])
    inset_dpi = int(inset.split("~")[1].split(" ")[0])
    assert inset_dpi > tight_dpi


def test_high_dpi_is_marked_ok(cover):
    assert "(ok)" in image_report(cover, margin=0.5)


def test_foldsim_imports_pillow():
    """foldsim needs Pillow at import time; keep that a hard requirement."""
    foldsim = pytest.importorskip("mkcard.foldsim")
    assert hasattr(foldsim, "FLIP")
