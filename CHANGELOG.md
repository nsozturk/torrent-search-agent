# Changelog

All notable changes to `torrent-search-agent` will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.1.0] — 2026-12-20

Initial public open-source release.

### Added
- Zero-dependency Python 3.10+ stdlib package (`torrent_search`) with three console scripts:
  - `torrent-search`: single and batch search across Knaben v2, ApiBay, Torrents-CSV, and RuTor with regex filtering (`--must`, `--reject`), size/seeder thresholds, deduplication, optional `.torrent`/`.magnet.txt` export, and bencode validation with an `itorrents.org` circuit breaker.
  - `torrent-trackers`: fetches `ngosang/trackerslist` (`all`/`best`), writes locally, optionally updates Transmission macOS defaults and qBittorrent `Session\AdditionalTrackers`, and generates tracker-enriched magnet URIs.
  - `torrent-watchdog`: polls Transmission JSON RPC (handles HTTP `409 X-Transmission-Session-Id`), sorts queued items by max tracker seeder count, and rotates stalled active downloads.
- Content-addressed raw HTTP archiving in SQLite WAL mode (`blobs` + `fetches`).
- Portable AI agent definitions for Agent Skills (`agents/skill/SKILL.md`), Claude Code (`agents/claude-code/torrent-search.md`), and OpenAI Codex (`agents/codex/torrent-search.toml`), plus `AGENTS.md` and `GLOBAL_AGENT_RULE.md`.
- Offline unit test suite (`tests/test_engine.py`, 9 tests).
- Standalone zero-build GitHub Pages portal (`docs/`), SEO topic pages (`scripts/build_seo_pages.py`), GEO discovery files (`llms.txt`, `docs/llms.txt`, `docs/llms-full.txt`, `robots.txt`, `sitemap.xml`, `CITATION.cff`), wide 1280×360 banner, CLI terminal captures, and reproducible release packaging script (`scripts/release-assets.sh`).
