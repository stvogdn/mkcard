#!/usr/bin/env python3
"""mkcard.py — build a printable quarter-fold greeting card from a YAML file.

One US Letter sheet, folded twice, becomes a 4.25 x 5.5 card:

    printed sheet              folded card
    +-----------+-----------+      front        inside
    |  COVER    |           |     (upright     (message on the
    | (rotated) |           |      photo)       right panel)
    +-----------+-----------+
    |           | MESSAGE   |
    +-----------+-----------+

Why the cover is printed rotated: the first fold lays the sheet's halves back to
back, so the quadrant that ends up facing out is seen through a 180 degree flip,
while the inside panel reads exactly as printed. The cover quadrant is therefore
drawn upside down on the sheet and the message is drawn normally.

Fold to match this layout:
    1. printed side toward you, fold the TOP half back behind the bottom half
    2. fold the LEFT edge across to the right, toward yourself

Usage:
    ./mkcard.py card.yaml                 # -> card.pdf next to the yaml
    ./mkcard.py card.yaml --check         # also verify the fold with foldsim.py
    ./mkcard.py card.yaml --print         # send it to the printer
    ./mkcard.py card.yaml --notes         # write a HOW-TO-PRINT.txt beside the pdf

YAML:
    image: ~/Desktop/photo.png        # required; ~ and paths relative to the yaml work
    message: |                        # required; each line is a centred line
      Merry Christmas
      from the mean streets
      of Rossmoor
    output: rossmoor.pdf              # optional, default: <yaml name>.pdf
    title: Rossmoor card              # optional PDF title / job name
    fit: cover                        # cover (fill the box, crop) | contain (whole image)
    margin: 0.5                       # optional white border inside the panel, inches
    frame: false                      # optional hairline rule around an inset image
    focus: 50% 50%                    # optional object-position, e.g. "50% 20%"
    accent: "#A8302F"                 # optional, colours the ornament + last line
    last_line_accent: true            # last message line in accent italic (default true)
    ornament: heart                   # heart | sparkle | none  (default heart)
    text_size: 17                     # message point size (default 17)
    credit: Created by mkcard.        # optional; small line, centred at the top of the
                                      # upper-right quadrant, printed upside down
"""
from __future__ import annotations

import argparse
import contextlib
import html
import importlib.util
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
from glob import glob
from pathlib import Path

__version__ = "0.1.6"

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Users/*/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-arm64/chrome-headless-shell",
    "/Users/*/Library/Caches/ms-playwright/chromium_headless_shell-*/chrome-headless-shell-mac-x64/chrome-headless-shell",
    "google-chrome",
    "chromium",
]

PAGE = "8.5in 11in"
PANEL_W, PANEL_H = 4.25, 5.5
FOLD_F1, FOLD_F2 = ("h", "top", "back"), ("v", "left", "front")  # what this layout needs

ORNAMENTS = {
    # 40x40 boxes, filled with the accent colour
    "heart": '<path d="M20 36C20 36 2 23.5 2 12.4 2 6 5.9 1.6 12.1 1.6c3.6 0 6.4 1.9 7.9 4.4 1.5-2.5 4.3-4.4 7.9-4.4C34.1 1.6 38 6 38 12.4 38 23.5 20 36 20 36Z"/>',
    "sparkle": '<path d="M20 1C21.6 13.2 26.8 18.4 39 20 26.8 21.6 21.6 26.8 20 39 18.4 26.8 13.2 21.6 1 20 13.2 18.4 18.4 13.2 20 1Z"/>',
    "none": "",
}


# ----------------------------------------------------------------- yaml loading
def load_yaml(path: Path) -> dict:
    """PyYAML when present; otherwise a small parser for the documented subset."""
    try:
        import yaml  # noqa: F401
        with open(path, "r", encoding="utf-8") as fh:
            data = yaml.safe_load(fh) or {}
        if not isinstance(data, dict):
            raise SystemExit(f"{path}: expected a mapping at the top level")
        return data
    except ImportError:
        return _mini_yaml(path.read_text(encoding="utf-8"))


def _mini_yaml(text: str) -> dict:
    """key: value, quoted strings, and | / > block scalars. Good enough for card files."""
    out: dict = {}
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        raw = lines[i]
        if not raw.strip() or raw.lstrip().startswith("#"):
            i += 1
            continue
        m = re.match(r"^([A-Za-z_][\w-]*)\s*:\s*(.*)$", raw)
        if not m:
            raise SystemExit(f"cannot parse yaml line {i + 1}: {raw!r}")
        key, value = m.group(1), m.group(2).strip()
        if value in ("|", ">", "|-", ">-"):
            i += 1
            block = []
            while i < len(lines) and (lines[i].startswith((" ", "\t")) or not lines[i].strip()):
                block.append(lines[i].strip())
                i += 1
            joiner = "\n" if value.startswith("|") else " "
            out[key] = joiner.join(b for b in block).strip()
            continue
        
        # Strip inline comments, but not from quoted strings
        # Check if value starts and ends with the same quote character
        for quote_char in ("'", '"'):
            if value.startswith(quote_char):
                # Find the closing quote
                close_idx = value.find(quote_char, 1)
                if close_idx != -1:
                    # Keep only the quoted part (we'll unquote it below)
                    value = value[:close_idx + 1]
                break
        else:
            # No quotes found, so strip comments from unquoted values
            if '#' in value:
                value = value.split('#')[0].strip()
        
        # Now unquote if needed
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        elif value.lower() in ("true", "false"):
            value = value.lower() == "true"
        elif re.fullmatch(r"-?\d+", value):
            value = int(value)
        out[key] = value
        i += 1
    return out


# --------------------------------------------------------------------- html
def build_html(cfg: dict, image_uri: str) -> str:
    lines = [ln.strip() for ln in str(cfg["message"]).splitlines() if ln.strip()]
    if not lines:
        raise SystemExit("message is empty")
    accent = cfg.get("accent", "#A8302F")
    last_accent = bool(cfg.get("last_line_accent", True)) and len(lines) > 1
    body_lines, tail = (lines[:-1], lines[-1]) if last_accent else (lines, None)
    text_size = cfg.get("text_size", 17)
    fit = str(cfg.get("fit", "cover")).lower()
    focus = cfg.get("focus", "50% 50%")
    orn_name = str(cfg.get("ornament", "heart")).lower()
    if orn_name not in ORNAMENTS:
        raise SystemExit("ornament must be heart, sparkle or none")
    ornament = ORNAMENTS[orn_name]

    msg_html = "<br>".join(html.escape(ln) for ln in body_lines)
    tail_html = (f'<p class="accent">{html.escape(tail)}</p>' if tail else "")
    ornament_html = (f'<svg class="orn" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">'
                     f'<g fill="{accent}">{ornament}</g></svg>') if ornament else ""

    raw_margin = cfg.get("margin", 0)
    margin = float(raw_margin) if raw_margin not in (None, "") else 0.0
    if margin < 0 or margin * 2 >= min(PANEL_W, PANEL_H):
        raise SystemExit("margin must be >= 0 and smaller than half the panel")

    # the sheet's upper-right quadrant is blank in this fold, so it carries a small
    # credit line at its top, printed upside down (rotated 180)
    credit = str(cfg.get("credit", "") or "").strip()
    if credit:
        credit_html = ('<div class="panel credit-panel">'
                       f'<div class="credit"><span>{html.escape(credit)}</span></div></div>')
        credit_css = f"""
  .credit-panel {{ left: {PANEL_W}in; top: 0; }}
  .credit {{ position: absolute; top: 0.22in; left: 0; right: 0; text-align: center;
            font-family: "Helvetica Neue", Helvetica, Arial, sans-serif;
            font-size: 7.5pt; color: #24201C; }}
  .credit span {{ display: inline-block; transform: rotate(180deg); }}
"""
    else:
        credit_html = ""
        credit_css = ""

    box_css = """
  .box { position: absolute; overflow: hidden; display: flex; align-items: center;
         justify-content: center; background: #fff; }
  .cover { width: 100%; height: 100%; object-fit: cover; object-position: XFOCUSX; display: block; }
  .contain { max-width: 100%; max-height: 100%; object-fit: contain; display: block; }
""".replace("XFOCUSX", str(focus))

    if margin > 0:
        border = "border: 0.9pt solid #C2CDBC;" if cfg.get("frame") else ""
        inner = "contain" if fit == "contain" else "cover"
        cover = (f'<div class="box" style="inset: {margin}in; {border}">'
                 f'<img class="{inner}" src="{image_uri}" alt=""></div>')
        cover_css = box_css
    elif fit == "contain":
        cover = f'<div class="box" style="inset: 0.3in; border: 0.9pt solid #C2CDBC;"><img class="contain" src="{image_uri}" alt=""></div>'
        cover_css = box_css
    else:
        cover = (f'<div class="box" style="inset: 0;"><img class="cover" src="{image_uri}" alt=""></div>')
        cover_css = box_css

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{html.escape(str(cfg.get('title', 'Greeting card')))}</title>
<style>
  @page {{ size: {PAGE}; margin: 0; }}
  html, body {{ margin: 0; padding: 0; background: #fff; }}
  * {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; box-sizing: border-box; }}
  .sheet {{ position: relative; width: 8.5in; height: 11in; background: #fff; overflow: hidden; }}
  .panel {{ position: absolute; width: {PANEL_W}in; height: {PANEL_H}in; overflow: hidden; }}
  .cover-panel {{ left: 0; top: 0; transform: rotate(180deg); }}
  .text-panel {{ left: {PANEL_W}in; top: {PANEL_H}in; }}
  .center {{ display: flex; flex-direction: column; align-items: center; justify-content: center;
             height: 100%; padding: 0.7in 0.6in; text-align: center; }}
  .orn {{ width: 0.34in; height: 0.32in; margin-bottom: 0.24in; }}
  .rule {{ width: 0.62in; height: 0; border-top: 0.7pt solid #D6C3B0; margin: 0 0 0.3in; }}
  p {{ margin: 0; }}
  .msg {{ font-family: "Palatino", "Palatino Linotype", "Georgia", serif; font-size: {text_size}pt;
          line-height: 1.72; color: #24201C; letter-spacing: 0.004em; }}
  .accent {{ font-family: "Palatino", "Palatino Linotype", "Georgia", serif; font-style: italic;
             font-size: {text_size + 1}pt; color: {accent}; margin-top: 0.1in; }}
{cover_css}{credit_css}</style>
</head>
<body>
<div class="sheet">
  <!-- FRONT COVER: top-left quadrant, pre-rotated 180 so it lands upright -->
  <div class="panel cover-panel">
    {cover}
  </div>
  <!-- INSIDE: bottom-right quadrant, upright -->
  <div class="panel text-panel">
    <div class="center">
      {ornament_html}
      <div class="rule"></div>
      <p class="msg">{msg_html}</p>
      {tail_html}
    </div>
  </div>
  <!-- UPPER-RIGHT: blank in this fold; carries the optional inverted credit line -->
  {credit_html}
</div>
</body>
</html>
"""


# ---------------------------------------------------------------- rendering
def find_chrome() -> str:
    for cand in CHROME_CANDIDATES:
        if os.path.sep in cand:
            # Check for glob patterns (e.g., Playwright paths with version numbers)
            if '*' in cand:
                matches = glob(cand)
                if matches:
                    return matches[0]
            elif Path(cand).exists():
                return cand
        else:
            found = shutil.which(cand)
            if found:
                return found
    raise SystemExit("Chrome/Chromium not found — needed to render the PDF")


def render(html_path: Path, pdf_path: Path) -> None:
    cmd = [find_chrome(), "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--no-margins", "--virtual-time-budget=8000",
           f"--print-to-pdf={pdf_path}", html_path.as_uri()]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def pdf_info(pdf_path: Path) -> str:
    if shutil.which("pdfinfo"):
        out = subprocess.run(["pdfinfo", str(pdf_path)], capture_output=True, text=True).stdout
        keep = [ln for ln in out.splitlines() if ln.startswith(("Pages:", "Page size:"))]
        return " | ".join(keep)
    # no poppler: sips reports the page box in points, which is enough to confirm the
    # sheet came out as letter rather than "(pdfinfo unavailable)" on every run
    if shutil.which("sips"):
        out = subprocess.run(["sips", "-g", "pixelWidth", "-g", "pixelHeight", str(pdf_path)],
                             capture_output=True, text=True).stdout
        dims = dict(re.findall(r"(pixelWidth|pixelHeight):\s*([\d.]+)", out))
        if set(dims) == {"pixelWidth", "pixelHeight"}:
            w, h = round(float(dims["pixelWidth"])), round(float(dims["pixelHeight"]))
            label = " (letter)" if (w, h) == (612, 792) else ""
            return f"Page size: {w} x {h} pts{label}"
    return ""


def image_report(path: Path, margin: float = 0.0) -> str:
    try:
        from PIL import Image
    except ImportError:
        return ""
    with Image.open(path) as im:
        w, h = im.size
    box_w, box_h = PANEL_W - 2 * margin, PANEL_H - 2 * margin
    inches_per_pixel = max(box_w / w, box_h / h)
    dpi = round(1 / inches_per_pixel)
    note = "ok" if dpi >= 200 else "LOW — may look soft in print"
    return f"image {w}x{h}px -> ~{dpi} dpi on the cover ({note})"


class FoldCheckUnavailable(RuntimeError):
    """The fold simulator cannot run here; the message says why."""


def foldsim_path() -> Path | None:
    """Locate foldsim.py beside the running code, in a frozen bundle, or beside the binary.

    Three layouts have to work: a source checkout (module directory), a PyInstaller
    one-file build (files unpacked under sys._MEIPASS), and a binary someone dropped next
    to an unpacked copy.
    """
    candidates = [Path(__file__).with_name("foldsim.py")]
    meipass = getattr(sys, "_MEIPASS", "")
    if meipass:
        candidates.append(Path(meipass) / "foldsim.py")
    candidates.append(Path(sys.executable).with_name("foldsim.py"))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def page_image(pdf_path: Path, workdir: Path, dpi: int = 150) -> Path:
    """Rasterize page 1 of a PDF to PNG for the fold simulator.

    pdftoppm from poppler when it is installed, otherwise sips, which ships with
    macOS — the point is that --check works on a Mac that has Chrome but no
    poppler, and both produce the same page image (1275x1650 at 150 dpi for
    letter). Raises FoldCheckUnavailable with an install hint when neither exists.
    """
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-f", "1", "-l", "1",
                        str(pdf_path), str(workdir / "page")],
                       check=True, capture_output=True)
        produced = sorted(workdir.glob("page*.png"))
        if not produced:
            raise FoldCheckUnavailable("pdftoppm produced no page image")
        return produced[0]
    if shutil.which("sips"):
        target = workdir / "page-1.png"
        width = round(2 * PANEL_W * dpi)
        res = subprocess.run(["sips", "-s", "format", "png",
                              "--resampleWidth", str(width), str(pdf_path),
                              "--out", str(target)], capture_output=True, text=True)
        if res.returncode != 0 or not target.is_file():
            detail = (res.stderr or res.stdout).strip().splitlines()
            raise FoldCheckUnavailable(
                f"sips could not rasterize the PDF: {detail[-1] if detail else 'no output'}")
        return target
    raise FoldCheckUnavailable(
        "no PDF rasterizer on this machine: install poppler (brew install poppler) "
        "for pdftoppm")


def fold_check(pdf_path: Path) -> str:
    """Run the fold simulation in-process and return its report.

    In-process on purpose: the previous version shelled out to
    `sys.executable foldsim.py ...`, which cannot work in a frozen build — there
    sys.executable is mkcard itself, and __file__ points into the extraction directory,
    so the check silently reported "foldsim.py not found" no matter what was installed.

    Raises FoldCheckUnavailable rather than returning an empty string: a missing module
    used to be swallowed, which is how --check stayed broken without anyone noticing.
    """
    sim = foldsim_path()
    if sim is None:
        raise FoldCheckUnavailable("foldsim.py is not part of this build or checkout")
    spec = importlib.util.spec_from_file_location("_mkcard_foldsim", sim)
    if spec is None or spec.loader is None:      # pragma: no cover - defensive
        raise FoldCheckUnavailable(f"cannot load {sim}")
    module = importlib.util.module_from_spec(spec)
    try:
        spec.loader.exec_module(module)
    except ImportError as exc:
        raise FoldCheckUnavailable(f"foldsim could not load: {exc}") from exc

    folds = ",".join(":".join(f) for f in (FOLD_F1, FOLD_F2))
    page = pdf_path
    with tempfile.TemporaryDirectory(prefix="mkcard-page-") as workdir:
        if pdf_path.suffix.lower() == ".pdf":
            page = page_image(pdf_path, Path(workdir))
        buffer = io.StringIO()
        try:
            with contextlib.redirect_stdout(buffer):
                module.main([str(page), "--folds", folds])
        except (OSError, subprocess.CalledProcessError) as exc:
            # a missing rasterizer or a dead external tool must not escape as a
            # traceback in a shipped binary
            raise FoldCheckUnavailable(f"fold simulation failed: {exc}") from exc
    return buffer.getvalue().strip()


class FoldCheckUnavailable(RuntimeError):
    """The fold simulator cannot run here; the message says why."""


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build a foldable 4.25x5.5 card PDF from YAML.")
    ap.add_argument("yaml", type=Path, help="card description, e.g. card.yaml")
    ap.add_argument("--version", action="version", version=f"mkcard {__version__}",
                    help="print the version and exit")
    ap.add_argument("--out", type=Path, help="override the PDF path")
    ap.add_argument("--check", action="store_true", help="verify the fold with foldsim.py")
    ap.add_argument("--print", dest="do_print", action="store_true", help="send it to the printer")
    ap.add_argument("--printer", default=os.environ.get("CARD_PRINTER", ""),
                    help="lp destination (default: system default printer)")
    ap.add_argument("--notes", action="store_true", help="write HOW-TO-PRINT.txt beside the PDF")
    args = ap.parse_args(argv)

    yaml_path = args.yaml.expanduser().resolve()
    if not yaml_path.exists():
        raise SystemExit(f"no such yaml: {yaml_path}")
    cfg = load_yaml(yaml_path)
    for key in ("image", "message"):
        if key not in cfg:
            raise SystemExit(f"{yaml_path.name}: missing required key '{key}'")

    image_path = Path(os.path.expanduser(str(cfg["image"])))
    if not image_path.is_absolute():
        image_path = (yaml_path.parent / image_path).resolve()
    if not image_path.exists():
        raise SystemExit(f"image not found: {image_path}")

    name = cfg.get("output") or f"{yaml_path.stem}.pdf"
    out = (args.out or (yaml_path.parent / str(name))).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    html_path = out.with_suffix(".html")
    html_path.write_text(build_html(cfg, image_path.as_uri()), encoding="utf-8")

    render(html_path, out)
    info = pdf_info(out)
    print(f"wrote {out}")
    print(f"  {info or '(pdfinfo unavailable)'}")
    margin = float(cfg.get("margin", 0) or 0)
    iv = image_report(image_path, margin)
    if iv:
        print(f"  {iv}")
    print(f"  layout: cover = top-left quadrant (pre-rotated), message = bottom-right")

    if args.check:
        try:
            report = fold_check(out)
        except FoldCheckUnavailable as exc:
            print(f"  fold check skipped: {exc}")
        else:
            print("  fold check:\n" + "\n".join("    " + ln for ln in report.splitlines()))

    if args.notes:
        notes = out.with_name("HOW-TO-PRINT.txt")
        notes.write_text(NOTES.format(name=out.name), encoding="utf-8")
        print(f"wrote {notes}")

    if args.do_print:
        cmd = ["lp"]
        if args.printer:
            cmd += ["-d", args.printer]
        cmd += ["-o", "media=Letter", "-o", "OutputMode=best",
                "-o", "Resolution=600x600dpi", "-o", "MediaType=plain-paper",
                "-t", str(cfg.get("title", out.stem)), str(out)]
        res = subprocess.run(cmd, capture_output=True, text=True)
        print(res.stdout.strip() or res.stderr.strip())
        return 0 if res.returncode == 0 else 1
    return 0


NOTES = """{name} — print on one side of 8.5 x 11, fold twice to 4.25 x 5.5

PRINT
  US Letter, 100% / actual size, no fit-to-page, single-sided,
  plain paper (or card stock), best quality.

FOLD
  1. Printed side toward you. Fold the TOP half back behind the bottom half.
  2. Fold the LEFT edge across to the right, toward yourself.
  Front: the cover image, upright. Open once: the message on the inside right.

WHY IT LOOKS ODD ON THE SHEET
  The cover quadrant is printed rotated 180 at the top left: the first fold turns it
  upright on the front. The message sits at the bottom right and reads as printed
  inside. One printed side carries both faces.
"""

if __name__ == "__main__":
    sys.exit(main())
