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
    ornament: heart                   # heart | sparkle | star | tree | snowflake | bell |
                                      # bauble | gift | balloons | flower | leaf | pumpkin |
                                      # egg | shamrock | moon | chalice | none
    text_size: 17                     # message point size (default 17)
    credit: Created by mkcard.        # optional; small line, centred at the top of the
                                      # upper-right quadrant, printed upside down
"""
from __future__ import annotations

import argparse
import html
import os
import re
import shutil
import subprocess
import sys
from glob import glob
from pathlib import Path

__version__ = "0.1.10"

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
# The fold this layout is drawn for. foldsim.py takes exactly this sequence when you want
# to re-derive which quadrant lands where (see README); `--layout` spells it out from the
# same constants, and the test suite pins the geometry that goes with it.
FOLD_F1, FOLD_F2 = ("h", "top", "back"), ("v", "left", "front")

FOLD_WORDS = {
    ("h", "top", "back"): "printed side toward you; fold the TOP half back behind the bottom half",
    ("v", "left", "front"): "fold the LEFT edge across to the right, toward yourself",
}


def layout_text() -> str:
    """Spell out what the printed sheet becomes.

    Written from the same constants the HTML is built from (PANEL_W/PANEL_H, the fold
    sequence), so it cannot drift from the artwork. This is the answer `--check` used to
    dig out of a rendered PDF on every run.
    """
    fold1 = FOLD_WORDS.get(FOLD_F1, ":".join(FOLD_F1))
    fold2 = FOLD_WORDS.get(FOLD_F2, ":".join(FOLD_F2))
    return f"""Layout of the sheet mkcard prints

  {2 * PANEL_W:g} x {2 * PANEL_H:g} in, printed on one side, folded twice to {PANEL_W:g} x {PANEL_H:g} in

    +---------------+---------------+
    |  FRONT COVER  |  credit line  |   top half
    |               |  (optional)   |
    +---------------+---------------+
    |  inside left  |  MESSAGE      |   bottom half
    |               |               |
    +---------------+---------------+

  front      top-left quadrant, drawn rotated 180 so the first fold turns it upright
  back       the unprinted reverse of the paper — ink on the upper-right never shows
  inside-L   bottom-left quadrant
  inside-R   bottom-right quadrant, where the message lands
  top-right  blank unless `credit` is set; that line is printed upside down

Fold  1. {fold1}
      2. {fold2}
"""


ORNAMENTS = {
    # 40x40 viewBox. Filled shapes take the accent colour from the wrapping <g>;
    # line-art entries set fill="none" stroke="currentColor" so they inherit it too.
    # Names are ordered loosely by occasion: love, celebration, winter, spring, autumn.
    "heart": '<path d="M20 36C20 36 2 23.5 2 12.4 2 6 5.9 1.6 12.1 1.6c3.6 0 6.4 1.9 7.9 4.4 1.5-2.5 4.3-4.4 7.9-4.4C34.1 1.6 38 6 38 12.4 38 23.5 20 36 20 36Z"/>',
    "sparkle": '<path d="M20 1C21.6 13.2 26.8 18.4 39 20 26.8 21.6 21.6 26.8 20 39 18.4 26.8 13.2 21.6 1 20 13.2 18.4 18.4 13.2 20 1Z"/>',
    "star": '<path d="M20 2L24.4 13.9 37.1 14.4 27.1 22.3 30.6 34.6 20 27.5 9.4 34.6 12.9 22.3 2.9 14.4 15.6 13.9Z"/>',
    "tree": '<path d="M20 3L27.5 13.5H23.8L29.5 21.5H25.4L31.5 30H22.6V36.5H17.4V30H8.5L14.6 21.5H10.5L16.2 13.5H12.5Z"/>',
    "snowflake": '<path d="M20.0 3.5L20.0 36.5M20.0 7.5L16.2 4.3M20.0 7.5L23.8 4.3M20.0 32.5L23.8 35.7M20.0 32.5L16.2 35.7M34.3 11.8L5.7 28.2M30.8 13.8L31.7 8.8M30.8 13.8L35.5 15.5M9.2 26.2L8.3 31.2M9.2 26.2L4.5 24.5M34.3 28.2L5.7 11.8M30.8 26.2L35.5 24.5M30.8 26.2L31.7 31.2M9.2 13.8L4.5 15.5M9.2 13.8L8.3 8.8" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round"/>',
    "bell": '<path d="M20 5.5C13.5 5.5 11.5 11 11.5 17C11.5 22 10 26 7.5 28.5H32.5C30 26 28.5 22 28.5 17C28.5 11 26.5 5.5 20 5.5Z"/><circle cx="20" cy="31.6" r="2.6"/>',
    "bauble": '<path d="M18.4 5.2a1.6 1.6 0 013.2 0v3.3h-3.2z"/><path d="M17.3 8.5h5.4v3.6h-5.4z"/><circle cx="20" cy="22.6" r="11.4"/>',
    "gift": '<path d="M8 17.5h24v17H8z"/><path d="M17.6 17.5h4.8v17h-4.8z" fill="#fff"/><path d="M8 23.4h24v4.2H8z" fill="#fff"/><path transform="rotate(-24 20 12)" d="M20 12c-3.6 0-6.6-1.4-6.6-3.6S16.4 5.4 20 12Z"/><path transform="rotate(24 20 12)" d="M20 12c3.6 0 6.6-1.4 6.6-3.6S23.6 5.4 20 12Z"/>',
    "balloons": '<circle cx="14" cy="12.5" r="6.2"/><circle cx="26.4" cy="15.6" r="5.3"/><circle cx="20.6" cy="7.8" r="4.5"/><path d="M14 18.7c0 4-3 7-3 12M26.4 20.9c0 3.6 2.4 6 2.4 10.5M20.6 12.3c0 4 1.6 7 1.6 11" fill="none" stroke="currentColor" stroke-width="1.3"/>',
    "flower": '<path transform="rotate(0 20 20)" d="M20 20.6c-4.1 0-7.1-4.3-7.1-9.1C12.9 6.8 16 3 20 3s7.1 3.8 7.1 8.5c0 4.8-3 9.1-7.1 9.1Z"/><path transform="rotate(72 20 20)" d="M20 20.6c-4.1 0-7.1-4.3-7.1-9.1C12.9 6.8 16 3 20 3s7.1 3.8 7.1 8.5c0 4.8-3 9.1-7.1 9.1Z"/><path transform="rotate(144 20 20)" d="M20 20.6c-4.1 0-7.1-4.3-7.1-9.1C12.9 6.8 16 3 20 3s7.1 3.8 7.1 8.5c0 4.8-3 9.1-7.1 9.1Z"/><path transform="rotate(216 20 20)" d="M20 20.6c-4.1 0-7.1-4.3-7.1-9.1C12.9 6.8 16 3 20 3s7.1 3.8 7.1 8.5c0 4.8-3 9.1-7.1 9.1Z"/><path transform="rotate(288 20 20)" d="M20 20.6c-4.1 0-7.1-4.3-7.1-9.1C12.9 6.8 16 3 20 3s7.1 3.8 7.1 8.5c0 4.8-3 9.1-7.1 9.1Z"/><circle cx="20" cy="20" r="2.1" fill="#fff"/>',
    "leaf": '<path d="M20 3.5c6.6 5.6 10.4 12.7 7.6 20.5-2.2 6.2-6 9.6-7.6 9.6s-5.4-3.4-7.6-9.6C9.6 16.2 13.4 9.1 20 3.5Z"/><path d="M20 6.8v26.4" fill="none" stroke="#fff" stroke-width="1.4"/>',
    "pumpkin": '<path d="M18.9 13.4h2.6l.7-6.4h-3.8z"/><ellipse cx="14.2" cy="23.6" rx="7" ry="9.6"/><ellipse cx="25.8" cy="23.6" rx="7" ry="9.6"/><ellipse cx="20" cy="23.6" rx="6.6" ry="10"/>',
    "egg": '<ellipse cx="20" cy="21" rx="8.6" ry="11.2"/><path d="M12.6 22.4l2.4-3 2.5 3 2.5-3 2.5 3 2.5-3 2.4 3" fill="none" stroke="#fff" stroke-width="1.6"/>',
    "shamrock": '<path d="M20 19v17" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round"/><path d="M20 17.6c-5 0-7-3.6-7-7 0-3.2 3-4.8 5.2-3.6 1.2.7 1.8 2 1.8 3.4 0-1.4.6-2.7 1.8-3.4C24 5.7 27 7.3 27 10.6c0 3.4-2 7-7 7Z"/><path transform="rotate(120 20 19.5)" d="M20 17.6c-5 0-7-3.6-7-7 0-3.2 3-4.8 5.2-3.6 1.2.7 1.8 2 1.8 3.4 0-1.4.6-2.7 1.8-3.4C24 5.7 27 7.3 27 10.6c0 3.4-2 7-7 7Z"/><path transform="rotate(240 20 19.5)" d="M20 17.6c-5 0-7-3.6-7-7 0-3.2 3-4.8 5.2-3.6 1.2.7 1.8 2 1.8 3.4 0-1.4.6-2.7 1.8-3.4C24 5.7 27 7.3 27 10.6c0 3.4-2 7-7 7Z"/>',
    "moon": '<path fill-rule="evenodd" d="M20 4.5a15.5 15.5 0 100 31 15.5 15.5 0 100-31ZM26.5 3.5a11.5 11.5 0 100 23 11.5 11.5 0 100-23Z"/>',
    "chalice": '<path d="M21.2 3c3.1 4 4.6 7 4.6 10.1 0 3.4-2.1 6.1-4.6 6.1s-4.6-2.7-4.6-6.1c0-3.1 1.5-6.1 4.6-10.1Z"/>''<path d="M11.6 11.2c1.9 2 2.8 3.8 2.8 5.7 0 2.2-1.3 3.7-2.9 3.7s-2.9-1.5-2.9-3.7c0-1.9 1-3.7 3-5.7Z"/>''<path d="M10.4 19.6h19.2c0 4.7-3.3 8.4-8 9.1v2.5h3.7v2.6H15.1v-2.6h3.7v-2.5c-4.7-.7-8-4.4-8-9.1Z"/>''<path d="M10.6 35.2a9.4 1.9 0 0018.8 0 9.4 1.9 0 00-18.8 0Z"/>',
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
        raise SystemExit("ornament must be one of: " + ", ".join(ORNAMENTS))
    ornament = ORNAMENTS[orn_name]

    msg_html = "<br>".join(html.escape(ln) for ln in body_lines)
    tail_html = (f'<p class="accent">{html.escape(tail)}</p>' if tail else "")
    ornament_html = (f'<svg class="orn" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">'
                     f'<g fill="{accent}" color="{accent}">{ornament}</g></svg>') if ornament else ""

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


class LayoutAction(argparse.Action):
    """Print the layout verbatim and exit.

    Not argparse's own `version` action: that one pushes the text through the help
    formatter, which re-wraps paragraphs and mangles the little sheet diagram.
    """

    def __init__(self, option_strings, dest, help=None):   # noqa: A002 - argparse API
        super().__init__(option_strings, dest, nargs=0, help=help)

    def __call__(self, parser, namespace, values, option_string=None):
        sys.stdout.write(layout_text())
        parser.exit(0)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build a foldable 4.25x5.5 card PDF from YAML.")
    ap.add_argument("yaml", type=Path, help="card description, e.g. card.yaml")
    ap.add_argument("--version", action="version", version=f"mkcard {__version__}",
                    help="print the version and exit")
    ap.add_argument("--layout", action=LayoutAction,
                    help="print the sheet layout and exit")
    ap.add_argument("--out", type=Path, help="override the PDF path")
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
