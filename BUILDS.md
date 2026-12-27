# Building mkcard

## Development Setup

For development, use `uv sync` to create a local virtual environment with the package installed in editable mode:

```bash
uv sync
source .venv/bin/activate
mkcard --help
```

## Building Distributions

To build both wheel and source distributions:

```bash
uv build
```

This creates two files in the `dist/` directory:
- **mkcard-0.1.0-py3-none-any.whl** — Binary wheel distribution (pre-built, fastest to install)
- **mkcard-0.1.0.tar.gz** — Source distribution (can be built on the target system)

### Building Individual Distributions

Build only a wheel:
```bash
uv build --wheel
```

Build only a source distribution:
```bash
uv build --sdist
```

## Installing from Distribution

To install the wheel in another environment:

```bash
pip install mkcard-0.1.0-py3-none-any.whl
mkcard --help
```

## Distribution Contents

Both distributions include:
- **mkcard** package with:
  - `mkcard.py` — the main card generator
  - `foldsim.py` — fold simulator utility
  - `__init__.py` — package initialization
- **Console script entry point**: `mkcard` command available in PATH
- **Metadata**: version, dependencies, author information

## Building the macOS executable

The shipped `mkcard` binary is a PyInstaller one-file build of
`src/mkcard/mkcard.py`, driven by the tracked `mkcard.spec`:

```bash
uv sync                                            # installs the build group
uv run pyinstaller --clean --noconfirm mkcard.spec  # -> dist/mkcard
dist/mkcard --help                                 # smoke test
```

The spec targets the architecture of the machine that runs it, so an
arm64 build must be made on Apple silicon. Chrome or Chromium is still
required at runtime; it is not bundled.

`mkcard.spec` also bundles `foldsim.py` as data and lists `PIL.ImageChops` and
`PIL.ImageStat` as hidden imports. Both are needed for `--check` in the frozen
build: `mkcard` loads foldsim.py with importlib from the unpacked bundle, so
PyInstaller cannot see foldsim's own imports and will otherwise ship a binary
that dies with `cannot import name 'ImageStat'`.

## Cutting a release

The tests run on every push through GitHub Actions (`.github/workflows/ci.yml`),
so tag only a commit whose CI run is green:

```bash
git push origin main && gh run list --limit 1      # confirm success
git tag -a v0.1.0 -m "mkcard 0.1.0" && git push origin v0.1.0
```

Release assets:

- `mkcard` — the PyInstaller executable from `dist/`
- `mkcard-0.1.0-py3-none-any.whl`, `mkcard-0.1.0.tar.gz` — from `uv build`
- `mkcard-0.1.0-macos-dist.tar.gz` — the `dist/` bundle with `install.sh`,
  `INSTALL.md` and `README.md`

Bump the version in two places before tagging — `pyproject.toml` and `__version__` in
`src/mkcard/mkcard.py` (the frozen binary carries the module constant, because
PyInstaller has no package metadata to read). `tests/test_version.py` fails when the two
disagree, so CI catches a half-done bump. The version string in the wheel, the sdist,
the release tag and `mkcard --version` must all agree.

