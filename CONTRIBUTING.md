# Contributing

Thank you for your interest in contributing to `torrent-search-agent`.

## Guidelines

1. **Zero external dependencies:** Core modules under `src/torrent_search/` must use only the Python 3.10+ standard library.
2. **No secrets or personal paths:** Do not commit credentials, tokens, local home paths, SQLite archives, `.torrent` files, or `.magnet.txt` outputs.
3. **No CAPTCHA or anti-bot bypassing:** Keep search adapters strictly on documented or public HTTP endpoints and fall back gracefully when an endpoint blocks or fails.
4. **Legal use only:** Examples, fixtures, and tests must reference only synthetic or open-source/public-domain items (e.g., Linux distribution ISOs).
5. **Tests:** Run the offline unit test suite before opening a PR:

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Pull Request Flow

1. Fork the repository and create a descriptive feature branch.
2. Make focused, minimal changes with unit tests for new behavior.
3. Ensure `tests/` pass and no ignored runtime files are staged.
4. Open a pull request explaining what changed and how it was verified.
