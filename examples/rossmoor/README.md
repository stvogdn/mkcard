# Rossmoor — worked example

The card that shipped first, kept as a reproducible example of every feature the
generator has: a cover image with `fit: cover` and a half-inch margin, a three-line
message, an accent colour, the heart ornament and the default text size.

```bash
mkcard card.yaml --notes             # from this directory, or: mkcard examples/rossmoor/card.yaml
```

| File | What it is |
| --- | --- |
| `card.yaml` | the card definition — inputs only |
| `el_with_balloon_2.png` | the cover photo, 4.4 MB, referenced relatively |
| `review-rossmoor.png` | what the printed sheet, the folded front and the opened inside look like |
| `HOW-TO-PRINT.txt` | the `--notes` output, committed so the wording is reviewable in history |

Generated and not committed (git-ignored, write in place): `card-rossmoor-from-yaml.pdf`
and the intermediate `card-rossmoor-from-yaml.html`.

Verified 2026-12-24 on the machine with Chrome installed: the current source regenerates
this card as a one-page letter PDF whose 100 dpi render is pixel-identical to the
December 23 print, and the regenerated `HOW-TO-PRINT.txt` is byte-identical to the
committed one. The quadrant mapping itself is pinned by `tests/test_layout.py`; use
`foldsim.py` from a checkout (README) if you ever change the fold.
