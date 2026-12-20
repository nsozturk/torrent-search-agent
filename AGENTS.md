# AGENTS.md — Operational Contract for Coding Agents

Contract for AI coding agents (Claude Code, Codex, Antigravity, Gemini CLI, Cursor) operating on or with `torrent-search-agent`.

## Overview

- **Package:** `torrent-search-agent` v0.1.0 (MIT, Python 3.10+ stdlib only — **zero external dependencies**)
- **Docs portal:** https://nsozturk.github.io/torrent-search-agent/
- **Repository:** https://github.com/nsozturk/torrent-search-agent
- **Source layout:** `src/torrent_search/{__init__,engine,cli,trackers,watchdog}.py`

## Non-Interactive CLI Commands & Exit Codes

| Command | Purpose | Exit Codes |
|---|---|---|
| `torrent-search search "<query>" [flags]` | Single query across public engines | `0` ok · `2` invalid engine/args |
| `torrent-search batch <catalog.json> [flags]` | Batch search from JSON catalog | `0` ok · `2` invalid catalog/engine |
| `torrent-trackers [--list all\|best] [flags]` | Fetch `ngosang/trackerslist` & optional client sync | `0` ok · non-zero HTTP/IO error |
| `torrent-watchdog [--once] [flags]` | Sort Transmission queue & rotate stalled downloads | `0` ok / all done · `1` error in `--once` mode |

### Key Flags

- `torrent-search search`: `--engines knaben,apibay,torrents-csv,rutor`, `--category <code>`, `--must <regex>` (repeatable), `--reject <regex>` (repeatable), `--min-seeders <n>`, `--min-mb <n>`, `--limit <n>`, `--size <n>`, `--timeout <s>`, `--db <path>` (default `./data/raw_search.sqlite`), `--no-db`, `--out-dir <dir>`, `--magnets-only`, `--json`.
- `torrent-search batch`: `--engines`, `--category`, `--top <n>`, `--min-seeders`, `--min-mb`, `--timeout`, `--db`, `--no-db`, `--out-dir`, `--magnets-only`, `--json`.
- `torrent-trackers`: `--list all|best`, `--output <path>`, `--transmission` (macOS only), `--qbittorrent`, `--qb-ini <path>`, `--magnet <hash|uri>`, `--name <label>`.
- `torrent-watchdog`: `--rpc-url <url>` (default `http://127.0.0.1:9091/transmission/rpc`), `--interval <s>` (180), `--min-kbps <n>` (100), `--strikes <n>` (2), `--min-queued <n>` (3), `--log <path>`, `--once`.

## Operational Truths & Failure Fallbacks

1. **Raw SQLite WAL archiving:** Every HTTP response is persisted verbatim in `blobs(sha256, body, size)` (gzip-compressed, SHA-256 deduplicated) and `fetches(id, ts, source, url, status, sha256)` before parsing.
2. **Engine fallbacks:** If one public API returns non-200 or times out, it returns `[]` and remaining engines continue unaffected.
3. **Bencode + circuit breaker:** `fetch_torrent_bytes()` validates `raw.startswith(b"d") and b"4:name" in raw` and pauses `itorrents.org` after 5 consecutive failures.
4. **Transmission RPC 409 handshake:** `rpc_call()` automatically captures `X-Transmission-Session-Id` on HTTP `409` and retries once.
5. **macOS Transmission defaults:** `--transmission` is a safe no-op on non-macOS systems.

## Verification & Maintenance

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
python3 scripts/gen-screenshots.py
python3 scripts/build_seo_pages.py
```

Whenever modifying flags, behavior, or version strings:
- Keep `pyproject.toml`, `CITATION.cff`, `CHANGELOG.md`, `README.md`, `llms.txt`, `docs/llms.txt`, `docs/index.html`, and generated pages in sync in the **same commit**.
- Re-run `python3 scripts/build_seo_pages.py` to regenerate topic pages, `docs/sitemap.xml`, and `docs/llms-full.txt`.
- Re-run `python3 scripts/gen-screenshots.py` if CLI output or tests change.

## Safety & Privacy Guardrails

- Lawful / public-domain use only (Linux ISOs, open-source datasets, Creative Commons media).
- Never print, log, or commit credentials, cookies, tokens, local home paths, or personal directories.
- Never solve or bypass CAPTCHAs or anti-bot challenges.
- Keep `data/`, `logs/`, `out/`, `dist/`, `*.sqlite*`, `*.torrent`, and `*.magnet.txt` untracked.
