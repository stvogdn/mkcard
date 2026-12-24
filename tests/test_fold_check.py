"""Tests for the in-process fold check.

The check used to shell out to `sys.executable foldsim.py`, which cannot work inside a
frozen one-file build: sys.executable is the mkcard binary and __file__ points into the
unpacked temp directory. These tests exercise the in-process path with a synthetic
sheet, so they need neither Chrome nor poppler.
"""

import pytest

from mkcard.mkcard import FoldCheckUnavailable, fold_check, foldsim_path

pytest.importorskip("PIL.Image")


@pytest.fixture
def sheet(tmp_path):
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (850, 1100), "white")
    ImageDraw.Draw(image).rectangle([50, 50, 350, 450], fill="black")  # marker: top-left
    path = tmp_path / "sheet.png"
    image.save(path)
    return path


def test_foldsim_is_installed_beside_the_module():
    found = foldsim_path()
    assert found is not None, "foldsim.py must ship with mkcard"
    assert found.name == "foldsim.py"


def test_fold_check_reports_all_three_faces(sheet):
    report = fold_check(sheet)
    assert report, "fold_check returned nothing — did foldsim fail to load?"
    lines = [line for line in report.splitlines() if line.strip()]
    assert lines[0].startswith("front")
    assert any(line.startswith("back") for line in lines)
    assert any(line.startswith("inside") for line in lines)


def test_fold_check_finds_the_marked_quadrant(sheet):
    """The marker sits in the top-left quadrant, so the cover must be reported as TL."""
    report = fold_check(sheet)
    assert "TL" in report


def test_missing_foldsim_fails_loudly(sheet, monkeypatch):
    """The old code returned an empty string here and nothing ever noticed."""
    monkeypatch.setattr("mkcard.mkcard.foldsim_path", lambda: None)
    with pytest.raises(FoldCheckUnavailable):
        fold_check(sheet)


def test_fold_check_is_silent_on_the_console(sheet, capsys):
    """foldsim's chatter must be captured, not printed alongside mkcard's own output."""
    report = fold_check(sheet)
    captured = capsys.readouterr()
    assert report
    assert captured.out == ""
