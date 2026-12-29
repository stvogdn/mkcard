# Testing mkcard

```bash
uv sync
uv run pytest                      # the whole suite, well under a second
uv run pytest --cov=src/mkcard     # with coverage
```

The suite runs without a browser: no test invokes Chrome.

| File | What it pins |
| --- | --- |
| `test_layout.py` | sheet size, panel positions, the cover's 180° rotation, surviving CLI flags |
| `test_integration.py` | the committed example `card.toml`, the full schema, TOML comments, error messages |
| `test_credit.py` | the credit line: placement, upside-down orientation, range checks |
| `test_notes.py` | `inside_note` and `back_note` placement and escaping |
| `test_ornaments.py` | the five shapes: well-formed markup, accent inherited, unknown name lists the valid ones |
| `test_chrome_detection.py` | browser candidates, `$MKCARD_BROWSER`, the not-found message |
| `test_image_report.py` | dpi maths against the printed image box |
| `test_version.py` | version comes from package metadata; `--version` output |

A real render is checked by hand, not in CI:

```bash
uv run mkcard examples/holiday/card.toml --notes
```

That prints the page size and effective dpi and leaves `card-holiday.pdf` in
`examples/holiday/` (git-ignored).
