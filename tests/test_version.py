"""--version has to work in the frozen binary, where pyproject metadata is absent.

So the number lives in mkcard.py as a module constant and a test pins it to
pyproject.toml — the bump that changes one without the other fails CI instead of
shipping a binary that lies about itself.
"""

import tomllib
from pathlib import Path

import pytest

import mkcard
from mkcard.mkcard import __version__, main

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"


def test_constant_matches_pyproject():
    with open(PYPROJECT, "rb") as fh:
        declared = tomllib.load(fh)["project"]["version"]
    assert __version__ == declared, (
        f"mkcard.py says {__version__}, pyproject.toml says {declared}; "
        "bump both"
    )


def test_package_reexports_the_version():
    assert mkcard.__version__ == __version__


def test_version_flag_prints_to_stdout_and_exits_zero(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == f"mkcard {__version__}"
    assert captured.err == ""


def test_version_flag_needs_no_yaml_argument():
    """argparse must handle --version before it complains about the missing file."""
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0


def test_version_is_plain_semver():
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts), __version__
