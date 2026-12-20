# torrent-search-agent

Zero-dependency multi-engine BitTorrent search, raw SQLite WAL archiving, public tracker syncing, Transmission queue automation, and portable AI coding agent skills (Claude Code, Codex, Antigravity).

> **Legal / Acceptable Use Notice:** This tool is a general-purpose BitTorrent search and queue management utility intended for lawful use only — such as downloading Linux distribution ISOs, open-source datasets, Creative Commons media, and public-domain archives. Users are solely responsible for complying with applicable laws in their jurisdiction.

## Features

- **Zero external dependencies:** Pure Python 3.10+ standard library (`urllib`, `sqlite3`, `gzip`, `hashlib`, `json`, `argparse`).
- **Multi-engine search (`torrent-search`):**
  - [Knaben v2 API](https://api.knaben.org/) (aggregator)
  - [ApiBay JSON API](https://apibay.org/)
  - [Torrents-CSV API](https://torrents-csv.com/)
  - RuTor HTML parser (optional, configurable category)
- **Content-addressed raw archiving:** Every HTTP response is stored verbatim (gzipped, SHA-256 deduplicated) in a local SQLite WAL database (`blobs` + append-only `fetches`) before parsing.
- **Tracker sync (`torrent-trackers`):** Fetches `ngosang/trackerslist` (`all` or `best`), writes locally, and optionally updates Transmission defaults (macOS) or qBittorrent `Session\AdditionalTrackers`.
- **Transmission queue watchdog (`torrent-watchdog`):** Monitors Transmission RPC (including HTTP `409 X-Transmission-Session-Id` handshake), keeps queued items sorted by tracker seeder count, and rotates stalled active downloads.
- **Portable AI Agent & Skill definitions:** Ready-to-drop templates for Antigravity/Agent Skills, Claude Code, and OpenAI Codex under `agents/`.

## Installation

```bash
git clone https://github.com/nsozturk/torrent-search-agent.git
cd torrent-search-agent
pip install -e .
```

Or run directly without installing:

```bash
PYTHONPATH=src python3 -m torrent_search.cli --help
```

## Quickstart

### 1. Single search

```bash
torrent-search search "Ubuntu 24.04 LTS desktop" \
  --engines knaben,apibay,torrents-csv \
  --min-seeders 2 \
  --limit 10
```

Export results as JSON or save `.torrent` / `.magnet.txt` files plus a `manifest.json`:

```bash
torrent-search search "Debian 12 netinst" --out-dir ./out/debian --json
```

### 2. Batch catalog search

See [examples/sample_catalog.json](examples/sample_catalog.json):

```bash
torrent-search batch examples/sample_catalog.json \
  --db ./data/raw_isos.sqlite \
  --out-dir ./out/linux_isos \
  --top 3
```

### 3. Sync public trackers

```bash
# Save trackers locally only
torrent-trackers --list best --output ./data/trackers_best.txt

# Also update Transmission (macOS) and/or qBittorrent ini
torrent-trackers --list all --transmission --qbittorrent

# Generate a tracker-enriched magnet link for an infohash
torrent-trackers --magnet 0123456789abcdef0123456789abcdef01234567 --name "Ubuntu-24.04-ISO"
```

### 4. Transmission queue watchdog

```bash
# Run a single inspection pass
torrent-watchdog --once --rpc-url http://127.0.0.1:9091/transmission/rpc

# Run continuously (3-minute interval, rotate downloads <100 KB/s after 2 strikes)
torrent-watchdog --interval 180 --min-kbps 100 --strikes 2 --log ./logs/tx_watchdog.log
```

## AI Agent Integration

| Harness | Source File | Typical Target Path |
|---|---|---|
| Agent Skill (Antigravity / universal) | [`agents/skill/SKILL.md`](agents/skill/SKILL.md) | `~/.agents/skills/torrent-search/SKILL.md` |
| Claude Code | [`agents/claude-code/torrent-search.md`](agents/claude-code/torrent-search.md) | `~/.claude/agents/torrent-search.md` |
| OpenAI Codex | [`agents/codex/torrent-search.toml`](agents/codex/torrent-search.toml) | `~/.codex/agents/torrent-search.toml` |

## Testing

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## License

[MIT](LICENSE)
