"""Tests for browser detection.

One candidate list of app bundles and PATH names, plus $MKCARD_BROWSER to point at a
browser the list does not know about.
"""

from unittest.mock import patch

import pytest

from mkcard.mkcard import BROWSER_ENV, CHROME_CANDIDATES, find_chrome


def test_candidates_cover_chrome_chromium_brave_edge():
    joined = " ".join(CHROME_CANDIDATES)
    for name in ("Google Chrome", "Chromium", "Brave Browser", "Microsoft Edge"):
        assert name in joined


def test_candidates_are_app_paths_or_command_names():
    """No glob patterns: anything exotic is named through $MKCARD_BROWSER instead."""
    for cand in CHROME_CANDIDATES:
        assert "*" not in cand
        if "/" in cand:
            assert cand.startswith("/")


@patch("mkcard.mkcard.Path.exists", return_value=True)
def test_env_override_wins(mock_exists, monkeypatch):
    monkeypatch.setenv(BROWSER_ENV, "/opt/my-browser")
    assert find_chrome() == "/opt/my-browser"


def test_env_override_must_exist(monkeypatch):
    monkeypatch.setenv(BROWSER_ENV, "/no/such/browser")
    with patch("mkcard.mkcard.shutil.which", return_value=None):
        with pytest.raises(SystemExit) as info:
            find_chrome()
    assert BROWSER_ENV in str(info.value)


@patch("mkcard.mkcard.Path.exists", return_value=False)
@patch("mkcard.mkcard.shutil.which", return_value="/usr/bin/chromium")
def test_falls_back_to_path(mock_which, mock_exists, monkeypatch):
    monkeypatch.delenv(BROWSER_ENV, raising=False)
    assert find_chrome() == "/usr/bin/chromium"


@patch("mkcard.mkcard.Path.exists", return_value=True)
def test_first_installed_candidate_wins(mock_exists, monkeypatch):
    monkeypatch.delenv(BROWSER_ENV, raising=False)
    assert find_chrome() == CHROME_CANDIDATES[0]


@patch("mkcard.mkcard.Path.exists", return_value=True)
def test_brave_alone_still_renders(mock_exists, monkeypatch):
    """Brave is Chromium underneath and prints cards identically; it must be found."""
    monkeypatch.delenv(BROWSER_ENV, raising=False)
    brave = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
    with patch("mkcard.mkcard.CHROME_CANDIDATES", [brave]):
        assert find_chrome() == brave


def test_error_message_names_the_browsers_and_the_override(monkeypatch):
    monkeypatch.delenv(BROWSER_ENV, raising=False)
    with patch("mkcard.mkcard.CHROME_CANDIDATES", []):
        with pytest.raises(SystemExit) as info:
            find_chrome()
    message = str(info.value)
    assert "Brave" in message and "Chromium" in message and BROWSER_ENV in message
