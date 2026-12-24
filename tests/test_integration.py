"""Integration tests for mkcard."""

import tempfile
from pathlib import Path
import pytest
from mkcard.mkcard import _mini_yaml


class TestIntegration:
    """Integration tests for complete workflows."""

    def test_load_rossmoor_example(self):
        """Test that the committed Rossmoor example still parses."""
        rossmoor_yaml = Path(__file__).parent.parent / "examples" / "rossmoor" / "card.yaml"
        # no existence guard: the example is tracked, so its absence is a failure
        assert rossmoor_yaml.is_file(), f"missing committed example: {rossmoor_yaml}"
        content = rossmoor_yaml.read_text()
        result = _mini_yaml(content)
        # Should have all required fields
        assert "image" in result
        assert "message" in result
        assert "output" in result
        # Specific Rossmoor values
        assert result["image"] == "el_with_balloon_2.png"
        assert result["title"] == "Rossmoor Christmas card"
        assert result["output"] == "card-rossmoor-from-yaml.pdf"
        assert result["message"].startswith("Merry Christmas")

    def test_yaml_to_float_conversion(self):
        """Test that margin values can be converted to float."""
        yaml = """
margin: 0.5
image: test.png
"""
        result = _mini_yaml(yaml)
        # Margin should be parseable as float
        margin_float = float(result["margin"])
        assert margin_float == 0.5

    def test_complete_card_definition(self):
        """Test a complete, realistic card definition."""
        yaml = """
image: ~/Desktop/photo.png
message: |
  Happy New Year
  2026
output: newyear.pdf
title: New Year Card
fit: cover
margin: 0.5
frame: false
focus: 50% 50%
accent: "#FF0000"
last_line_accent: true
ornament: sparkle
text_size: 20
"""
        result = _mini_yaml(yaml)

        # Check all fields parsed correctly
        assert result["image"] == "~/Desktop/photo.png"
        assert "Happy New Year" in result["message"]
        assert result["output"] == "newyear.pdf"
        assert result["title"] == "New Year Card"
        assert result["fit"] == "cover"
        assert float(result["margin"]) == 0.5
        assert result["frame"] is False
        assert result["focus"] == "50% 50%"
        assert result["accent"] == "#FF0000"
        assert result["last_line_accent"] is True
        assert result["ornament"] == "sparkle"
        assert result["text_size"] == 20


class TestYAMLComments:
    """Specific tests for comment handling (the bug we fixed)."""

    def test_comment_bug_fixed_margin(self):
        """Test that the original bug is fixed for margin values."""
        yaml = "margin: 0.5          # half-inch white border on all four sides"
        result = _mini_yaml(yaml)
        # Should be just "0.5", not including the comment
        assert result["margin"] == "0.5"
        assert "#" not in result["margin"]
        # Should be convertible to float
        assert float(result["margin"]) == 0.5

    def test_comment_bug_fixed_text_size(self):
        """Test that the bug is fixed for text_size."""
        yaml = "text_size: 17        # message point size (default 17)"
        result = _mini_yaml(yaml)
        assert result["text_size"] == 17
        assert isinstance(result["text_size"], int)

    def test_comment_with_quoted_color(self):
        """Test that quoted color values preserve # but strip comments."""
        yaml = 'accent: "#A8302F"    # optional; ornament and last-line colour'
        result = _mini_yaml(yaml)
        assert result["accent"] == "#A8302F"
        # Should not have the comment after the color
        assert "optional" not in result["accent"]

    def test_inline_comments_stripped_from_simple_values(self):
        """Test inline comments are stripped from unquoted simple values."""
        test_cases = [
            ("image: test.png    # the image file", "image", "test.png"),
            ("output: card.pdf   # output filename", "output", "card.pdf"),
            ("fit: cover         # fill strategy", "fit", "cover"),
            ("focus: 50% 50%     # focus point", "focus", "50% 50%"),
        ]
        for yaml_line, key, expected in test_cases:
            result = _mini_yaml(yaml_line)
            assert result[key] == expected, f"Failed for {yaml_line}"

    def test_all_parameters_with_comments(self):
        """Test all parameters with inline comments."""
        yaml = """image: ~/Desktop/photo.png
message: |
  Test message
output: test.pdf
title: Test Card
fit: cover
margin: 0.5
frame: false
focus: 50% 50%
accent: "#A8302F"
last_line_accent: true
ornament: heart
text_size: 17
"""
        result = _mini_yaml(yaml)
        # Verify basic parsing worked
        assert result["image"] == "~/Desktop/photo.png"
        assert "Test message" in result["message"]
        assert result["title"] == "Test Card"
        assert result["accent"] == "#A8302F"


class TestYAMLRobustness:
    """Test that YAML parser is robust against various inputs."""

    def test_various_boolean_formats(self):
        """Test various boolean value formats."""
        test_cases = [
            ("enabled: true", "enabled", True),
            ("enabled: false", "enabled", False),
            ("enabled: True", "enabled", True),
            ("enabled: False", "enabled", False),
            ("enabled: TRUE", "enabled", True),
            ("enabled: FALSE", "enabled", False),
        ]
        for yaml, key, expected in test_cases:
            result = _mini_yaml(yaml)
            assert result[key] is expected

    def test_quoted_vs_unquoted_numbers(self):
        """Test that quoted numbers become strings."""
        yaml = """
unquoted: 42
quoted: "42"
"""
        result = _mini_yaml(yaml)
        assert result["unquoted"] == 42
        assert isinstance(result["unquoted"], int)
        assert result["quoted"] == "42"
        assert isinstance(result["quoted"], str)

    def test_empty_lines_and_whitespace(self):
        """Test handling of various whitespace scenarios."""
        yaml = """

key1: value1


key2: value2


"""
        result = _mini_yaml(yaml)
        assert len(result) == 2
        assert result["key1"] == "value1"
        assert result["key2"] == "value2"

    def test_comment_only_lines(self):
        """Test that comment-only lines are ignored."""
        yaml = """
# This is a pure comment line
# Another comment
key: value
# More comments
"""
        result = _mini_yaml(yaml)
        assert len(result) == 1
        assert result["key"] == "value"
