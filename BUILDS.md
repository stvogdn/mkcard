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
