"""Tests for the in-process fold check.

The check used to shell out to `sys.executable foldsim.py`, which cannot work inside a
frozen one-file build: sys.executable is the mkcard binary and __file__ points into the
unpacked temp directory. These tests exercise the in-process path with a synthetic
sheet, so they need neither Chrome nor poppler.
"""

import subprocess
from pathlib import Path

import pytest

from mkcard.mkcard import FoldCheckUnavailable, fold_check, foldsim_path, page_image, pdf_info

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


# ------------------------------------------------ rasterizers (poppler is optional)

def test_pdf_without_any_rasterizer_fails_loudly(tmp_path, monkeypatch):
    """Steve's MacBook has Chrome but no poppler: that must not be a traceback."""
    monkeypatch.setattr("mkcard.mkcard.shutil.which", lambda name: None)
    pdf = tmp_path / "card.pdf"
    pdf.write_bytes(b"%PDF-1.4\n")
    with pytest.raises(FoldCheckUnavailable) as info:
        fold_check(pdf)
    assert "poppler" in str(info.value)


def test_page_image_prefers_pdftoppm(tmp_path, monkeypatch):
    monkeypatch.setattr("mkcard.mkcard.shutil.which",
                        lambda name: "/opt/homebrew/bin/pdftoppm" if name == "pdftoppm" else None)
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        (tmp_path / "page-1.png").write_bytes(b"png")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr("mkcard.mkcard.subprocess.run", fake_run)
    out = page_image(tmp_path / "card.pdf", tmp_path)
    assert out.name == "page-1.png"
    assert seen["cmd"][0].endswith("pdftoppm")
    assert "-r" in seen["cmd"] and "150" in seen["cmd"]


def test_page_image_falls_back_to_sips(tmp_path, monkeypatch):
    monkeypatch.setattr("mkcard.mkcard.shutil.which",
                        lambda name: "/usr/bin/sips" if name == "sips" else None)
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        Path(cmd[cmd.index("--out") + 1]).write_bytes(b"png")
        return subprocess.CompletedProcess(cmd, 0, "", "")

    monkeypatch.setattr("mkcard.mkcard.subprocess.run", fake_run)
    out = page_image(tmp_path / "card.pdf", tmp_path)
    assert out.is_file()
    assert seen["cmd"][0].endswith("sips")
    assert seen["cmd"][seen["cmd"].index("--resampleWidth") + 1] == "1275"   # 8.5in at 150dpi


def test_page_image_reports_a_sips_failure(tmp_path, monkeypatch):
    monkeypatch.setattr("mkcard.mkcard.shutil.which",
                        lambda name: "/usr/bin/sips" if name == "sips" else None)
    monkeypatch.setattr("mkcard.mkcard.subprocess.run",
                        lambda cmd, **kw: subprocess.CompletedProcess(cmd, 1, "", "bad pdf"))
    with pytest.raises(FoldCheckUnavailable) as info:
        page_image(tmp_path / "card.pdf", tmp_path)
    assert "bad pdf" in str(info.value)


def test_pdf_info_falls_back_to_sips(monkeypatch):
    monkeypatch.setattr("mkcard.mkcard.shutil.which",
                        lambda name: "/usr/bin/sips" if name == "sips" else None)

    class Result:
        stdout = "pixelWidth: 612.000\npixelHeight: 792.000\n"

    monkeypatch.setattr("mkcard.mkcard.subprocess.run", lambda *a, **k: Result())
    assert pdf_info(Path("card.pdf")) == "Page size: 612 x 792 pts (letter)"


def test_pdf_info_is_empty_without_any_tool(monkeypatch):
    monkeypatch.setattr("mkcard.mkcard.shutil.which", lambda name: None)
    assert pdf_info(Path("card.pdf")) == ""
