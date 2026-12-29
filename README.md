# mkcard — YAML → foldable greeting card PDF

[![CI](https://github.com/stvogdn/mkcard/actions/workflows/ci.yml/badge.svg)](https://github.com/stvogdn/mkcard/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![CodeQL](https://github.com/stvogdn/mkcard/actions/workflows/codeql.yml/badge.svg)](https://github.com/stvogdn/mkcard/security/code-scanning)

One US Letter sheet, printed on one side, folded twice → a 4.25 × 5.5 card with an
image on the front and a message inside.

## Installation

**macOS standalone executable** — download `mkcard` (or the bundle with `install.sh`,
`INSTALL.md` and the wheel) from [Releases](https://github.com/stvogdn/mkcard/releases/latest):

```bash
mkdir -p mkcard && tar xzf mkcard-*-macos-dist.tar.gz -C mkcard

# Install to your user bin directory (no admin needed)
cp mkcard/mkcard ~/.local/bin/
export PATH="$HOME/.local/bin:$PATH"

# or, from the unpacked bundle: ./install.sh
```

The binary is unsigned, so if macOS quarantines it:
`xattr -d com.apple.quarantine ~/.local/bin/mkcard`.

**Development:**

For development, use `uv sync` to create a local virtual environment:

```bash
uv sync
source .venv/bin/activate
mkcard --help
```

## Usage

```bash
mkcard card.yaml                 # -> card.pdf beside the yaml
mkcard card.yaml --print         # + send to the printer
mkcard card.yaml --notes         # + write HOW-TO-PRINT.txt
mkcard card.yaml --out /tmp/x.pdf --printer HP_Officejet_4500_G510g_m
mkcard --version                 # print the version
mkcard --layout                  # print the sheet layout and fold, no card file needed
```

## card.yaml

```yaml
image: ~/Desktop/photo.png    # required; ~ and paths relative to the yaml both work
message: |                    # required; one centred line per line
  Happy Holidays
  and a bright new year
output: card.pdf              # optional; default <yaml name>.pdf
title: Holiday card           # optional PDF title and print job name
fit: cover                    # cover (fills the image box, crops) | contain (whole image)
margin: 0.5                   # optional white border inside the panel, inches
frame: false                  # optional hairline rule around an inset image
focus: 50% 50%                # optional object-position, e.g. "50% 20%" for cover
accent: "#A8302F"             # optional; ornament and last-line colour
last_line_accent: true        # last line in accent italic (default true)
ornament: heart               # see the ornaments below; default heart
text_size: 17                 # message point size
credit: Created by mkcard.    # optional; small inverted line across the top of the
                              # upper-right quadrant
inside_note: With love, El    # optional; 12pt note in the lower-left quadrant
back_note: |                  # optional; 12pt note in the upper-right quadrant,
  Printed on the OfficeJet    # upside down and below the credit
```

## Ornaments

One small shape in the accent colour sits above the rule on the inside message panel.
Eleven to choose from:

| | | | |
| --- | --- | --- | --- |
| `heart` | `sparkle` | `star` | `tree` |
| `snowflake` | `bell` | `gift` | `balloons` |
| `flower` | `egg` | `none` | |

`heart` for love, `sparkle` for a general celebration, `star`/`tree`/`snowflake`/`bell`
for winter, `gift`/`balloons` for birthdays, `flower`/`egg` for spring, and `none` to
leave the panel bare. Names are case-insensitive; anything else exits with a list of the
valid names.

Each shape is hand-drawn SVG on a 40 × 40 viewBox in `ORNAMENTS`, so a new one is a
path plus a test entry — no artwork pipeline.

## The credit line

`credit` prints one line of 7.5 pt text, centred at the top of the upper-right quadrant
and **upside down** — rotated 180°, so it reads correctly once that panel is turned over.
Plain ink on white, same colour as the message; no background band.

It sits 0.9 in below the top edge by default, not flush: printers cannot print right up to
the paper edge, and the real limit is a property of the machine, not the driver. Measured
on an HP OfficeJet 4500 with a printed ruler page: a rule at 0.5 in never appears, 0.75 in
is the first that does — so the default clears that boundary by 0.15 in rather than sitting
on it. Tune it per printer with `credit_top`, in inches:

```yaml
credit: Created by mkcard.
credit_top: 1.0        # optional; default 0.9in from the sheet's top edge
```

If the line still fails to appear, raise `credit_top` in 1/8 in steps until it does — the
number is a property of the printer, not of the card.

That quadrant is **the back of the finished card**, and it arrives there rotated 180° —
which is why the line is drawn upside down, so it reads upright on the back. A consequence
worth knowing: the top edge of the quadrant in sheet terms becomes the bottom edge of the
card's back, so the credit sits near the bottom of the back, not its top.

## Notes in the corners

Two optional 12 pt notes, for the things that are not the message: a dedication inside,
printer or paper notes on the back.

```yaml
inside_note: |                 # lower-left quadrant, upright, centred
  With love,
  to the woman I love
back_note: |                   # upper-right quadrant, upside down, below the credit
  Set in Palatino, folded by hand,
  given with very best wishes
```

- **`inside_note`** sits in the printable area of the **lower-left** quadrant — the card's
  inside left page — centred horizontally and vertically, keeping 0.25 in from the sheet's
  left edge and clearing the bottom edge.
- **`back_note`** sits in the **upper-right** quadrant, in the same upside-down orientation
  as the credit, **0.3 in below the credit's top edge** so the two never touch. With no
  `credit` there is nothing to sit below, so it starts at the printable top instead. Moving
  the credit with `credit_top` moves the note with it.
- Both are 12 pt in the message's serif, plain ink, centred, and every line break in the
  YAML is preserved. Long lines wrap inside the quadrant's printable width.
- Neither field is required, and leaving them out changes nothing.

Because the upper-right quadrant is the card's back arriving rotated 180°, the note that
sits *below* the credit on the sheet lands *above* it on the finished back — the same
geometry that puts the credit near the bottom of the back.

## Fold this layout expects

1. Printed side toward you; fold the TOP half back behind the bottom half.
2. Fold the LEFT edge across to the right, toward yourself.

Front: the image upright. Open once: the message on the inside right.

The cover quadrant is printed rotated 180° at the top left — the first fold turns it
upright. The message is printed normally at the bottom right. One printed side carries
every face, so no duplexing: the two top quadrants become the outside (front and back) and
the two bottom quadrants the inside (left and right).

Which quadrant lands where is fixed: front = top-left (pre-rotated), back = top-right,
inside left = bottom-left, inside right = bottom-right. All four quadrants are used; the
unprinted reverses are what never shows.
That mapping is pinned by `tests/test_layout.py`, so a change that moves a panel or drops
the rotation fails CI rather than surprising a print. Run `mkcard --layout` to see it
written out (no card file needed). `mkcard` deliberately does not re-derive it from a
rendered PDF — an earlier `--check` flag rasterized the sheet and ran the simulator on
every command to print the same four lines, which cost a rasterizer dependency and
produced two bugs of its own.

If the fold sequence itself ever has to change — say the credit line should end up on the
card's back — re-derive the mapping from a checkout:

```bash
uv run python src/mkcard/foldsim.py card.pdf --folds h:top:back,v:left:front
```

`foldsim.py` ships in the repo, not in the binary.

## Requirements

**A Chromium-based browser (required):**

The PDF is rendered by a Chromium headless print, so any Chromium browser will do — you
need one of:

- **Google Chrome** (https://www.google.com/chrome/)
- **Chromium** (open source: https://www.chromium.org/)
- **Brave** (https://brave.com/) — verified to render cards identically to Chrome:
  the same card through Brave and through Chrome is pixel-for-pixel the same at 150 dpi
- **Microsoft Edge** (https://www.microsoft.com/edge)
- **Playwright Chromium** (installed with the library):
  ```bash
  pip install playwright
  playwright install chromium
  ```

**macOS users** - easiest option via Homebrew:
```bash
brew install --cask brave-browser   # or: brew install chromium / google-chrome
```

mkcard looks for them in that order (Chrome, Chromium, Brave, Edge, then Playwright and
`PATH`), and exits with a message naming the alternatives if it finds none.

**Dependencies:**

- `Pillow` — declared in `pyproject.toml`, used for the image dpi report and bundled
  into the macOS executable by the PyInstaller build
- poppler (`pdfinfo`) is **optional**: without it the page box is read with macOS's
  `sips`, so the report still says `Page size: 612 x 792 pts (letter)`
  ```bash
  brew install poppler   # optional
  ```
- PyYAML optional — a built-in parser handles the schema when PyYAML is absent

**Python:**

- Python 3.14+ (bundled in the macOS executable)

## Image box

`margin` insets the image inside the 4.25 × 5.5 panel; with `margin: 0.5` the image
box is 3.25 × 4.5 in and the printed border measures 0.50 in on all four sides
(verified on the render: 75/74/74/75 px at 150 dpi). With `fit: cover` the image fills
that box and is cropped to it; with `fit: contain` the whole image fits inside it.
The dpi report is calculated against the box, so insetting raises the effective dpi.

## Files

```
src/mkcard/
  mkcard.py     the generator
  foldsim.py    fold simulator, run from a checkout (not part of the binary):
                uv run python src/mkcard/foldsim.py card.pdf --folds h:top:back,v:left:front
  __init__.py   package initialization
examples/holiday/    worked example: card.yaml, cover image, review image, HOW-TO-PRINT.txt
LICENSE              MIT
```

## Credits

- **Steve Ogden** — author. The idea, the fold, the paper, and the corrections that made
  the geometry right: the quadrant map and the printer's unprintable margin both came out
  of tests on real card stock, not from the code.
- **Hermes** (Nous Research) — the agent that did most of the typing: the generator, the
  fold simulator, the test suite, the packaging and release plumbing, and these docs, in
  pair-programming sessions with Steve.
- **GitHub Copilot** — inline completions during the early shaping of the tool.

mkcard is MIT licensed; see [`LICENSE`](LICENSE).
