# mkcard — TOML → foldable greeting card PDF

[![CI](https://github.com/stvogdn/mkcard/actions/workflows/ci.yml/badge.svg)](https://github.com/stvogdn/mkcard/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![CodeQL](https://github.com/stvogdn/mkcard/actions/workflows/codeql.yml/badge.svg)](https://github.com/stvogdn/mkcard/security/code-scanning)

One US Letter sheet, printed on one side, folded twice → a 4.25 × 5.5 card with a
photo on the front and a message inside.

## Install

```bash
uv tool install git+https://github.com/stvogdn/mkcard   # gives you `mkcard`
# or, from a checkout:
uv sync
uv run mkcard card.toml
```

Needs Python 3.14+, macOS (`sips` reports the page box), and any Chromium-based browser:
Google Chrome, Chromium, Brave, or Microsoft Edge. The browser is looked for in the usual
app locations and on `PATH`; `$MKCARD_BROWSER` points at one the list does not know about.
Pillow is installed as a dependency.

## Usage

```bash
mkcard card.toml                 # -> card.pdf beside card.toml
mkcard card.toml --notes         # + write HOW-TO-PRINT.txt beside the PDF
mkcard card.toml --out /tmp/x.pdf
mkcard --version
```

## card.toml

```toml
image = "~/Desktop/photo.png"    # required; ~ and paths relative to the toml work
message = """
Happy Holidays
and a bright new year
"""                              # required; one centred line per line
output = "card.pdf"              # optional; default <toml name>.pdf
title = "Holiday card"           # optional PDF title
fit = "cover"                    # cover (fills the box, crops) | contain (whole image)
margin = 0.5                     # optional white border inside the panel, inches
frame = false                    # optional hairline rule around an inset image
focus = "50% 50%"                # optional object-position, e.g. "50% 20%"
accent = "#A8302F"               # optional; ornament and last-line colour
last_line_accent = true          # last line in accent italic (default true)
ornament = "heart"               # heart | sparkle | star | tree | snowflake | none
text_size = 17                   # message point size
credit = "Created by mkcard."    # optional; 7.5pt line on the card's back
credit_top = 0.9                 # optional; inches from the sheet's top edge
inside_note = "With love, El"    # optional; 12pt note on the inside left
back_note = "Printed at home"    # optional; 12pt note on the back, centred above the credit
```

## Ornaments

One small shape in the accent colour sits above the rule on the inside message panel:
`heart`, `sparkle`, `star`, `tree`, `snowflake`, or `none`. Names are case-insensitive;
anything else exits with the list of valid ones.

## Credit and notes

The credit prints **upside down** at the top of the upper-right quadrant, because that
quadrant becomes the back of the finished card arriving rotated 180°. It sits 0.9 in
below the sheet's top edge by default: printers cannot print right up to the edge, and
measured on an HP OfficeJet 4500, a rule at 0.5 in never printed and 0.75 in was the
first that did — so the default clears that boundary by 0.15 in. Tune per printer with
`credit_top`.

`inside_note` is centred in the lower-left quadrant (the inside left page).
`back_note` sits in the upper-right quadrant, also upside down, centred vertically and
horizontally in the printable area above the credit line — on the finished back that is
the space above the credit, which on the sheet is the part of the quadrant between the
credit's top edge and the quadrant's bottom edge. With no credit it centres in the
printable quadrant. Both are optional, 12 pt, and keep their line breaks.

## Fold this layout expects

1. Printed side toward you; fold the TOP half back behind the bottom half.
2. Fold the LEFT edge across to the right, toward yourself.

Front: the image upright. Open once: the message on the inside right.

All four quadrants are faces of the card: front = top-left (pre-rotated 180°),
back = top-right, inside left = bottom-left, inside right = bottom-right. One printed
side carries every face, so no duplexing. That map is pinned by `tests/test_layout.py`.

## Files

```
src/mkcard/mkcard.py   the generator
examples/holiday/      worked example: card.toml, cover image, review image, HOW-TO-PRINT.txt
TESTING.md             how to run the tests
```

## Credits

- **Steve Ogden** — author. The idea, the fold, the paper, and the corrections that made
  the geometry right: the quadrant map and the printer's unprintable margin both came out
  of tests on real card stock, not from the code.
- **Hermes** (Nous Research) — the agent that did most of the typing, in pair-programming
  sessions with Steve.
- **GitHub Copilot** — inline completions during the early shaping of the tool.

mkcard is MIT licensed; see [`LICENSE`](LICENSE).
