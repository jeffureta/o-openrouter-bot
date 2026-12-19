# Contributing to `o-openrouter-bot`

Thank you for helping improve `o-openrouter-bot`!

## Development Setup

1. Fork the repository and create a feature branch.
2. Install dependencies:
   ```bash
   python3 -m venv .venv && .venv/bin/pip install --no-build-isolation --no-deps -e .
   ```
3. Run the test suite before opening a pull request:
   ```bash
   python3 -m unittest discover -s tests -v
   ```

## Guidelines

- **Preserve the `$0` Cost Policy:** All changes must respect `ZeroCostGuard` (only `openrouter/free` and verified `$0` `*:free` models).
- **No Secrets:** Never commit API keys, `.env*` files, or local SQLite databases.
- **Keep Tests Offline:** Add mocked unit tests under `tests/` for CLI or routing changes.
