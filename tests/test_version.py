"""--version reads the installed package metadata.

The number lives in pyproject.toml only. With the frozen binary retired there is no
second copy in the module that can drift out of step with it.
"""

import tomllib
from importlib.metadata import version
from pathlib import Path

import pytest

import mkcard
from mkcard.mkcard import __version__, main

PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"


def test_version_comes_from_package_metadata():
    with open(PYPROJECT, "rb") as fh:
        declared = tomllib.load(fh)["project"]["version"]
    assert __version__ == version("mkcard") == declared


def test_package_reexports_the_version():
    assert mkcard.__version__ == __version__


def test_version_flag_prints_to_stdout_and_exits_zero(capsys):
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0
    captured = capsys.readouterr()
    assert captured.out.strip() == f"mkcard {__version__}"
    assert captured.err == ""


def test_version_flag_needs_no_card_file():
    """argparse must handle --version before it complains about the missing file."""
    with pytest.raises(SystemExit) as exit_info:
        main(["--version"])
    assert exit_info.value.code == 0


def test_version_is_plain_semver():
    parts = __version__.split(".")
    assert len(parts) == 3
    assert all(part.isdigit() for part in parts), __version__
