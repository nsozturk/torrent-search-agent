<p align="center">
  <img src="assets/banner.png" alt="torrent-search-agent — Zero-Dependency Multi-Engine BitTorrent CLI &amp; AI Agent Skill" width="100%">
</p>

<p align="center">
  <a href="https://github.com/nsozturk/torrent-search-agent/releases"><img src="https://img.shields.io/badge/release-v0.1.0-8b5cf6?style=flat-square" alt="Release v0.1.0"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-38bdf8?style=flat-square&amp;logo=python&amp;logoColor=white" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-22c55e?style=flat-square" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/dependencies-zero%20(stdlib%20only)-06b6d4?style=flat-square" alt="Zero Dependencies">
  <a href="AGENTS.md"><img src="https://img.shields.io/badge/AI%20Agent-Native%20Ready-a78bfa?style=flat-square" alt="AI Agent Native Ready"></a>
  <img src="https://img.shields.io/badge/platform-macOS%20%7C%20Linux%20%7C%20Windows-64748b?style=flat-square" alt="macOS Linux Windows">
</p>

<p align="center">
  <code>bittorrent-cli</code> <code>torrent-search</code> <code>magnet-search</code> <code>transmission-watchdog</code> <code>tracker-sync</code> <code>sqlite-wal</code> <code>ai-agent-skill</code> <code>claude-code</code> <code>codex</code> <code>python-stdlib</code>
</p>

# torrent-search-agent — Multi-Engine BitTorrent Search CLI & AI Agent Skill

torrent-search-agent is a free, open-source, zero-dependency BitTorrent search CLI, tracker sync tool, Transmission queue watchdog, and AI agent skill for macOS, Linux, Windows.

**[Documentation → https://nsozturk.github.io/torrent-search-agent/](https://nsozturk.github.io/torrent-search-agent/)** · [Multi-Engine Search](https://nsozturk.github.io/torrent-search-agent/multi-engine-search.html) · [Transmission Watchdog](https://nsozturk.github.io/torrent-search-agent/transmission-watchdog.html) · [AI Agent Skills](https://nsozturk.github.io/torrent-search-agent/ai-agent-skills.html) · [Releases](https://github.com/nsozturk/torrent-search-agent/releases)

> **Legal / Acceptable Use Notice:** Intended solely for lawful use such as Linux distribution ISOs, open-source datasets, Creative Commons media, and public-domain archives.

## Screenshots

<p align="center">
  <img src="docs/assets/screenshots/01-cli-overview.png" alt="Real CLI help output for torrent-search search command" width="100%">
</p>

<table>
  <tr>
    <td width="50%">
      <img src="docs/assets/screenshots/01-cli-overview.png" alt="torrent-search search flags and SQLite WAL archiving" width="100%">
    </td>
    <td width="50%">
      <img src="docs/assets/screenshots/02-tests-and-watchdog.png" alt="Offline unit tests passing and torrent-watchdog CLI flags" width="100%">
    </td>
  </tr>
</table>

*Regenerate captures with `python3 scripts/gen-screenshots.py`.*

## Why Use It

- **Zero external dependencies:** Pure Python 3.10+ standard library — no `pip` dependency tree, no Docker daemon required.
- **4 public engines out of the box:** Queries Knaben v2 API, ApiBay JSON API, Torrents-CSV API, and RuTor HTML parser.
- **Raw SQLite WAL archiving:** Stores every HTTP response verbatim (gzip + SHA-256 deduplicated) before parsing.
- **Smart tracker sync:** Updates Transmission (macOS) and qBittorrent from `ngosang/trackerslist` and enriches magnet URIs.
- **Transmission queue watchdog:** Handles HTTP `409` session handshakes, sorts queued items by seeders, and rotates stalled downloads.
- **Native AI agent support:** Includes drop-in definitions for Agent Skills, Claude Code, and OpenAI Codex ([`AGENTS.md`](AGENTS.md)).

## Quick Start

```bash
# Install directly from GitHub (Python 3.10+, zero external deps)
pip install git+https://github.com/nsozturk/torrent-search-agent.git

# 1. Search public indexes (example: Linux ISO)
torrent-search search "Ubuntu 24.04 LTS desktop" --engines knaben,apibay,torrents-csv --min-seeders 2 --limit 10

# 2. Run a batch catalog
torrent-search batch examples/sample_catalog.json --db ./data/raw_isos.sqlite --out-dir ./out/isos --top 3

# 3. Sync public trackers locally
torrent-trackers --list best --output ./data/trackers_best.txt

# 4. Run one Transmission queue watchdog pass
torrent-watchdog --once --rpc-url http://127.0.0.1:9091/transmission/rpc
```

Full CLI flags, configuration reference, and troubleshooting live on the [Documentation Portal →](https://nsozturk.github.io/torrent-search-agent/).

## What's New / Releases

- **Latest (`v0.1.0` — 2026-12-20):** Initial public release featuring `torrent-search`, `torrent-trackers`, `torrent-watchdog`, SQLite WAL raw archiving, 9 offline unit tests, portable AI agent definitions, standalone GitHub Pages portal, and reproducible release packaging (`scripts/release-assets.sh`).
- **Since initial release:** `v0.1.0` is the initial baseline release. See [CHANGELOG.md](CHANGELOG.md) and [GitHub Releases](https://github.com/nsozturk/torrent-search-agent/releases) for full notes and SHA-256 checksums.

## Alternatives / Compared With

| Tool | Runtime | Setup | Best For |
|---|---|---|---|
| **torrent-search-agent** | Python 3.10+ stdlib | Single `pip install` (no daemon) | Lightweight CLI, raw SQLite archiving, AI agent workflows, Transmission watchdog |
| **Prowlarr / Jackett** | .NET service | Always-running daemon / Docker | Full *arr ecosystem (Sonarr/Radarr) and dozens of private indexers |
| **qBittorrent search plugins** | Embedded Python | Inside qBittorrent GUI | Interactive desktop GUI search without CLI automation |

## FAQ

### How do I run torrent-search-agent without installing any packages?
Clone the repo and run `PYTHONPATH=src python3 -m torrent_search.cli --help`. It uses only the Python 3.10+ standard library.

### Does torrent-search-agent require Docker, API keys, or a background server?
No. It queries public HTTP endpoints directly with zero API keys, zero Docker containers, and zero background daemons.

### How does the Transmission watchdog handle stalled downloads?
It polls Transmission JSON RPC (automatically handling HTTP `409 X-Transmission-Session-Id`), rotates active downloads slower than `--min-kbps` (default `100 KB/s`) after `--strikes` checks (default `2`) to the bottom of the queue, and keeps queued items sorted by max tracker seeder count.

### Is it an alternative to Jackett or Prowlarr?
Yes, for lightweight CLI and AI-agent workflows that only need public indexes, SQLite raw archiving, and Transmission automation without hosting a .NET daemon. For private indexers and Sonarr/Radarr integration, Prowlarr or Jackett is a better fit.

### How do I equip Claude Code, Codex, or Antigravity with it?
Copy [`agents/skill/SKILL.md`](agents/skill/SKILL.md), [`agents/claude-code/torrent-search.md`](agents/claude-code/torrent-search.md), or [`agents/codex/torrent-search.toml`](agents/codex/torrent-search.toml) into your assistant's agent/skill folder, or paste [`GLOBAL_AGENT_RULE.md`](GLOBAL_AGENT_RULE.md) into global instructions.

## License

[MIT](LICENSE) · Cite using [`CITATION.cff`](CITATION.cff) · Security policy: [`SECURITY.md`](SECURITY.md)
