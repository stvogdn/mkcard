"""Tests for Chrome/Chromium detection."""

from pathlib import Path
from unittest.mock import patch

import pytest
from mkcard.mkcard import find_chrome, CHROME_CANDIDATES


class TestFindChrome:
    """Test Chrome/Chromium detection."""

    def test_chrome_candidates_list_exists(self):
        """Test that CHROME_CANDIDATES list is defined."""
        assert CHROME_CANDIDATES
        assert isinstance(CHROME_CANDIDATES, list)
        assert len(CHROME_CANDIDATES) > 0

    def test_chrome_candidates_contain_strings(self):
        """Test that all candidates are strings."""
        for candidate in CHROME_CANDIDATES:
            assert isinstance(candidate, str)

    def test_chrome_candidates_include_common_paths(self):
        """Test that common Chrome paths are included."""
        candidates_str = " ".join(CHROME_CANDIDATES)
        # Should include at least one of these patterns
        assert any(x in candidates_str for x in [
            "Google Chrome",
            "Chromium",
            "Microsoft Edge",
        ])

    def test_chrome_candidates_include_glob_patterns(self):
        """Test that Playwright paths with glob patterns are included."""
        # Should include Playwright patterns
        assert any("playwright" in c.lower() or "*" in c for c in CHROME_CANDIDATES)

    @patch("mkcard.mkcard.Path.exists")
    @patch("mkcard.mkcard.glob")
    def test_find_chrome_from_path(self, mock_glob, mock_exists):
        """Test finding Chrome from PATH."""
        mock_glob.return_value = []
        mock_exists.return_value = False
        with patch("mkcard.mkcard.shutil.which", return_value="/usr/bin/chromium"):
            result = find_chrome()
            assert result == "/usr/bin/chromium"

    @patch("mkcard.mkcard.Path.exists", return_value=False)
    @patch("mkcard.mkcard.shutil.which", return_value="/usr/bin/chromium")
    @patch("mkcard.mkcard.glob", return_value=[])
    def test_find_chrome_from_path_candidate(self, mock_glob, mock_which, mock_exists):
        """Test finding Chrome from PATH when file paths don't exist."""
        result = find_chrome()
        assert result == "/usr/bin/chromium"

    @patch("mkcard.mkcard.Path.exists", return_value=False)
    @patch("mkcard.mkcard.glob", return_value=[])
    def test_find_chrome_iterates_candidates(self, mock_glob, mock_exists):
        """Test that find_chrome iterates through all candidates."""
        with patch("mkcard.mkcard.shutil.which", return_value=None):
            with pytest.raises(SystemExit) as exc_info:
                find_chrome()
            # Should have checked multiple candidates
            assert mock_glob.call_count > 0 or mock_exists.call_count > 0

    @patch("mkcard.mkcard.Path.exists", return_value=False)
    @patch("mkcard.mkcard.shutil.which", return_value=None)
    @patch("mkcard.mkcard.glob")
    def test_find_chrome_from_glob_pattern(self, mock_glob, mock_which, mock_exists):
        """Test finding Chrome using glob patterns (Playwright)."""
        fake_chrome_path = "/Users/test/Library/Caches/ms-playwright/chromium_1234/chrome-headless-shell"
        # First glob call returns empty, second returns the path
        mock_glob.side_effect = [[], [fake_chrome_path]]

        result = find_chrome()
        assert result == fake_chrome_path
        # Should have called glob for a pattern
        assert mock_glob.call_count >= 1

    def test_find_chrome_integration(self):
        """Integration test: actually try to find Chrome (if it exists)."""
        try:
            result = find_chrome()
            # If we got here, Chrome was found
            assert isinstance(result, str)
            assert len(result) > 0
            # Should be an executable or existing file
            assert "/" in result or "\\" in result
        except SystemExit:
            # Chrome not found is OK in test environment
            pass

    def test_glob_patterns_in_candidates(self):
        """Test that glob patterns are properly formatted."""
        glob_patterns = [c for c in CHROME_CANDIDATES if "*" in c]
        # Should have at least one glob pattern for Playwright
        assert len(glob_patterns) > 0
        # Patterns should contain expected paths
        for pattern in glob_patterns:
            assert "Library/Caches" in pattern or "AppData" in pattern or "cache" in pattern.lower()

    def test_posix_paths_in_candidates(self):
        """Test that candidates use forward slashes consistently."""
        for candidate in CHROME_CANDIDATES:
            # Either a path with slashes or a simple command name
            if "/" in candidate:
                # Should use forward slashes (POSIX)
                assert "\\" not in candidate or candidate.count("/") > candidate.count("\\")


class TestBraveSupport:
    """Brave is Chromium underneath and prints cards identically; it must be found."""

    def test_brave_app_path_is_a_candidate(self):
        assert "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser" in CHROME_CANDIDATES

    def test_brave_command_names_are_candidates(self):
        assert "brave-browser" in CHROME_CANDIDATES
        assert "brave" in CHROME_CANDIDATES

    @patch("mkcard.mkcard.Path.exists")
    def test_find_chrome_falls_back_to_brave(self, mock_exists):
        """Brave alone on the machine still renders — no Chrome required."""
        brave = "/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"
        mock_exists.return_value = True
        with patch("mkcard.mkcard.CHROME_CANDIDATES", [brave]):
            assert find_chrome() == brave

    @patch("mkcard.mkcard.Path.exists")
    def test_chrome_wins_when_both_are_installed(self, mock_exists):
        chrome = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
        mock_exists.return_value = True
        assert find_chrome() == chrome

    def test_error_message_names_the_browsers(self):
        with patch("mkcard.mkcard.CHROME_CANDIDATES", []):
            with pytest.raises(SystemExit) as info:
                find_chrome()
        assert "Brave" in str(info.value) and "Chromium" in str(info.value)
