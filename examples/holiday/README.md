# Holiday card — worked example

A complete card file kept as a reproducible example: an illustrated cover with `fit = "cover"`
and a half-inch margin, a two-line message with the last line in accent italic, the tree
ornament, and the optional upside-down credit line.

```bash
mkcard card.toml --notes      # from this directory, or: mkcard examples/holiday/card.toml
```

| File | What it is |
| --- | --- |
| `card.toml` | the card definition — inputs only |
| `christmas-tree.png` | the cover illustration, referenced relatively |
| `review-holiday.png` | the printed sheet, the folded front and the opened inside |
| `HOW-TO-PRINT.txt` | the `--notes` output, committed so the wording is reviewable in history |

Generated and not committed (git-ignored): `card-holiday.pdf`. The intermediate HTML is
written to a temp directory and removed, so nothing else lands beside the PDF.

The quadrant mapping this example relies on — cover at the top-left, message at the
bottom-right — is pinned by `tests/test_layout.py`, and this card's `card.toml` is parsed by
`tests/test_integration.py`, so the example fails CI if it ever stops being valid input.
