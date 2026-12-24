"""Tests for YAML parsing functionality."""

import pytest
from pathlib import Path
from mkcard.mkcard import _mini_yaml


class TestYAMLParsing:
    """Test the _mini_yaml parser."""

    def test_simple_values(self):
        """Test parsing simple string values."""
        yaml = "key: value"
        result = _mini_yaml(yaml)
        assert result == {"key": "value"}

    def test_integer_values(self):
        """Test parsing integer values."""
        yaml = "count: 42"
        result = _mini_yaml(yaml)
        assert result["count"] == 42
        assert isinstance(result["count"], int)

    def test_negative_integers(self):
        """Test parsing negative integers."""
        yaml = "offset: -10"
        result = _mini_yaml(yaml)
        assert result["offset"] == -10

    def test_boolean_true(self):
        """Test parsing boolean true values."""
        for val in ["true", "True"]:
            yaml = f"enabled: {val}"
            result = _mini_yaml(yaml)
            assert result["enabled"] is True

    def test_boolean_false(self):
        """Test parsing boolean false values."""
        for val in ["false", "False"]:
            yaml = f"enabled: {val}"
            result = _mini_yaml(yaml)
            assert result["enabled"] is False

    def test_quoted_strings(self):
        """Test parsing quoted string values."""
        yaml = 'title: "My Title"'
        result = _mini_yaml(yaml)
        assert result["title"] == "My Title"

    def test_single_quoted_strings(self):
        """Test parsing single-quoted string values."""
        yaml = "title: 'My Title'"
        result = _mini_yaml(yaml)
        assert result["title"] == "My Title"

    def test_inline_comments_unquoted(self):
        """Test that inline comments are stripped from unquoted values."""
        yaml = "margin: 0.5          # half-inch border"
        result = _mini_yaml(yaml)
        assert result["margin"] == "0.5"

    def test_inline_comments_with_multiple_spaces(self):
        """Test stripping comments with extra whitespace."""
        yaml = "text_size: 17        # message point size (default 17)"
        result = _mini_yaml(yaml)
        assert result["text_size"] == 17

    def test_quoted_hash_preserved(self):
        """Test that hash characters in quoted strings are preserved."""
        yaml = 'accent: "#A8302F"    # optional color'
        result = _mini_yaml(yaml)
        assert result["accent"] == "#A8302F"

    def test_quoted_string_with_hash_in_value(self):
        """Test quoted string containing hash and comment after."""
        yaml = 'text: "value # hash"  # a comment'
        result = _mini_yaml(yaml)
        assert result["text"] == "value # hash"

    def test_empty_string(self):
        """Test parsing empty quoted string."""
        yaml = 'value: ""'
        result = _mini_yaml(yaml)
        assert result["value"] == ""

    def test_multiple_keys(self):
        """Test parsing multiple key-value pairs."""
        yaml = """
key1: value1
key2: 42
key3: true
"""
        result = _mini_yaml(yaml)
        assert result["key1"] == "value1"
        assert result["key2"] == 42
        assert result["key3"] is True

    def test_ignore_comments_lines(self):
        """Test that lines starting with # are ignored."""
        yaml = """
# This is a comment
key1: value1
# Another comment
key2: value2
"""
        result = _mini_yaml(yaml)
        assert len(result) == 2
        assert result["key1"] == "value1"
        assert result["key2"] == "value2"

    def test_ignore_blank_lines(self):
        """Test that blank lines are ignored."""
        yaml = """
key1: value1

key2: value2

"""
        result = _mini_yaml(yaml)
        assert len(result) == 2
        assert result["key1"] == "value1"
        assert result["key2"] == "value2"

    def test_block_scalar_pipe(self):
        """Test parsing block scalars with pipe."""
        yaml = """
message: |
  Line 1
  Line 2
  Line 3
"""
        result = _mini_yaml(yaml)
        assert result["message"] == "Line 1\nLine 2\nLine 3"

    def test_block_scalar_greater_than(self):
        """Test parsing block scalars with greater-than (folded)."""
        yaml = """
message: >
  This is a
  multi-line
  message
"""
        result = _mini_yaml(yaml)
        assert result["message"] == "This is a multi-line message"

    def test_hyphen_in_key(self):
        """Test that hyphens in keys are supported."""
        yaml = "last-line-accent: true"
        result = _mini_yaml(yaml)
        assert result["last-line-accent"] is True

    def test_underscore_in_key(self):
        """Test that underscores in keys are supported."""
        yaml = "text_size: 17"
        result = _mini_yaml(yaml)
        assert result["text_size"] == 17

    def test_error_on_invalid_line(self):
        """Test that invalid YAML lines raise SystemExit."""
        yaml = "this is invalid yaml"
        with pytest.raises(SystemExit):
            _mini_yaml(yaml)

    def test_error_on_missing_colon(self):
        """Test that lines without colons raise SystemExit."""
        yaml = """
key1: value1
invalid line
"""
        with pytest.raises(SystemExit):
            _mini_yaml(yaml)

    def test_real_card_yaml(self):
        """Test parsing a realistic card.yaml."""
        yaml = """
image: ~/Desktop/photo.png
message: |
  Merry Christmas
  from the mean streets
  of Rossmoor
output: rossmoor.pdf
title: Rossmoor card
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
        assert result["image"] == "~/Desktop/photo.png"
        assert "Merry Christmas" in result["message"]
        assert result["output"] == "rossmoor.pdf"
        assert result["margin"] == "0.5"
        assert result["frame"] is False
        assert result["accent"] == "#A8302F"
        assert result["text_size"] == 17


class TestYAMLEdgeCases:
    """Test edge cases and corner cases."""

    def test_value_with_colon_in_quotes(self):
        """Test that colons inside quoted values are preserved."""
        yaml = 'url: "http://example.com:8080"'
        result = _mini_yaml(yaml)
        assert result["url"] == "http://example.com:8080"

    def test_comment_with_multiple_hashes(self):
        """Test comments containing multiple hash characters."""
        yaml = "value: test    # comment with # and ## more #"
        result = _mini_yaml(yaml)
        assert result["value"] == "test"

    def test_whitespace_around_values(self):
        """Test that whitespace around values is handled."""
        yaml = "key:   value  "
        result = _mini_yaml(yaml)
        assert "key" in result
        # Value should have trailing spaces stripped
        assert result["key"] == "value"

    def test_zero_value(self):
        """Test that zero is parsed correctly."""
        yaml = "count: 0"
        result = _mini_yaml(yaml)
        assert result["count"] == 0

    def test_float_like_string_unquoted(self):
        """Test that unquoted floats are stored as strings (parser limitation)."""
        yaml = "value: 3.14"
        result = _mini_yaml(yaml)
        # The parser only recognizes integers, not floats
        assert result["value"] == "3.14"

    def test_percent_sign_in_value(self):
        """Test that percent signs don't break parsing."""
        yaml = "rate: 50%"
        result = _mini_yaml(yaml)
        assert result["rate"] == "50%"

    def test_ampersand_in_value(self):
        """Test that ampersands don't break parsing."""
        yaml = "company: Fish & Chips Inc"
        result = _mini_yaml(yaml)
        assert result["company"] == "Fish & Chips Inc"
