# Testing mkcard

## Running Tests

Install test dependencies (included in `uv sync`):
```bash
uv sync
```

Run all tests:
```bash
pytest
```

Run tests with coverage report:
```bash
pytest --cov=src/mkcard --cov-report=html
```

Run specific test file:
```bash
pytest tests/test_yaml_parser.py -v
```

Run specific test:
```bash
pytest tests/test_yaml_parser.py::TestYAMLParsing::test_simple_values -v
```

## Test Coverage

Currently testing:
- **YAML Parsing** (`test_yaml_parser.py`): 30+ tests
  - Simple values, integers, booleans, quoted strings
  - Inline comment handling (the main bug fix)
  - Block scalars (pipe and folded)
  - Edge cases and error conditions

- **Chrome Detection** (`test_chrome_detection.py`): 11 tests
  - Chromium candidate list validation
  - PATH-based detection
  - Glob pattern matching (Playwright)
  - Error handling

- **Integration Tests** (`test_integration.py`): 11 tests
  - Real YAML file loading
  - Comment handling workflow
  - Complete card definitions

## Key Test Cases

### YAML Comment Bug (Fixed)

The main bug that was fixed: inline comments were being included in parsed values.

```python
# Before fix: margin = '0.5          # half-inch border...'
# After fix:  margin = '0.5'
```

Tested in:
- `test_yaml_parser.py::test_inline_comments_unquoted`
- `test_integration.py::TestYAMLComments::test_comment_bug_fixed_margin`

### Quoted String Handling

Quotes around values prevent comment stripping:

```yaml
accent: "#A8302F"    # color code
text: "value # hash" # has hash inside
```

Tested in:
- `test_yaml_parser.py::test_quoted_hash_preserved`
- `test_yaml_parser.py::test_quoted_string_with_hash_in_value`

### Chrome/Chromium Detection

The executable needs to find Chrome/Chromium to render PDFs. We test:
1. Standard application locations (macOS, Linux)
2. PATH-based lookup
3. Playwright chromium (new feature)

Tested in:
- `test_chrome_detection.py::TestFindChrome::test_chrome_candidates_*`
- Real integration test with actual Chrome detection

## Running Tests in CI

For CI/CD pipelines:

```bash
# Run tests and generate coverage report
pytest --cov=src/mkcard --cov-report=xml

# Run with minimal output
pytest -q

# Run and exit on first failure
pytest -x
```

## Test Structure

```
tests/
├── __init__.py                # Empty, marks directory as package
├── test_yaml_parser.py        # YAML parsing functionality
├── test_chrome_detection.py   # Chrome/Chromium detection
└── test_integration.py        # End-to-end integration tests
```

Each test file contains multiple test classes grouping related tests.

## Writing New Tests

When adding new features:

1. Add tests to the appropriate test file (or create a new one)
2. Use descriptive test names: `test_<feature>_<scenario>`
3. Use docstrings explaining what the test does
4. Group related tests in a `Test*` class
5. Run tests to ensure they pass: `pytest tests/`

Example:

```python
def test_new_feature_works(self):
    """Test that new feature handles input correctly."""
    result = new_function(test_input)
    assert result == expected_output
```

## Continuous Testing

Watch for changes and run tests automatically:

```bash
# Using pytest-watch (if installed)
ptw tests/

# Or manually re-run after edits
pytest --tb=short
```
