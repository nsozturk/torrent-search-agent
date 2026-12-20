---
name: torrent-search
description: 'Multi-engine BitTorrent search, raw SQLite WAL archiving, tracker sync, and Transmission queue watchdog skill powered by torrent-search-agent. Trigger on "torrent search", "find torrent", "magnet search", "tracker sync", "transmission watchdog", "stalled torrent".'
---

# torrent-search — Multi-Engine BitTorrent Search & Queue Skill

Portable skill for searching public BitTorrent indexes, archiving raw responses in SQLite WAL, syncing public trackers, and managing Transmission queues using `torrent-search-agent` (Python 3.10+ stdlib only, zero external dependencies).

> **Legal / Acceptable Use:** Only search for and download content you are legally entitled to access (Linux ISOs, open-source datasets, Creative Commons media, public-domain archives).

## 1. Prerequisites

Install the package locally:

```bash
pip install -e .
```

Console scripts provided:
- `torrent-search` — single & batch multi-engine search + optional `.torrent` / `.magnet.txt` export
- `torrent-trackers` — sync public trackers from `ngosang/trackerslist`
- `torrent-watchdog` — monitor Transmission RPC, sort queued items by seeders, and rotate stalled active downloads

## 2. Public Search Engines

| Engine | Flag Name | Endpoint | Notes |
|---|---|---|---|
| **Knaben v2 API** | `knaben` | `https://api.knaben.org/v2/search` | JSON API, optional `--category` filter |
| **ApiBay JSON API** | `apibay` | `https://apibay.org/q.php` | JSON API, skips `id=="0"` / zero hashes |
| **Torrents-CSV API** | `torrents-csv` | `https://torrents-csv.com/service/search` | JSON API (`infohash`, `size_bytes`, `seeders`) |
| **RuTor HTML** | `rutor` | `https://rutor.info/search/0/<cat>/100/0/<q>` | Optional HTML parser (`category=0` for all) |

## 3. Standard Workflows

### Single Search

```bash
torrent-search search "Ubuntu 24.04 LTS desktop" \
  --engines knaben,apibay,torrents-csv \
  --min-seeders 2 \
  --limit 10 \
  --db ./data/raw_search.sqlite
```

Filter precisely with repeatable `--must` / `--reject` regexes and `--min-mb`:

```bash
torrent-search search "Debian 12" \
  --must '\bdebian\b' \
  --must '\b12\b' \
  --reject '\balpha\b' \
  --min-mb 200 \
  --out-dir ./out/debian
```

### Batch Catalog Search

Run a JSON catalog matching `examples/sample_catalog.json`:

```bash
torrent-search batch examples/sample_catalog.json \
  --db ./data/raw_isos.sqlite \
  --out-dir ./out/linux_isos \
  --top 3
```

### Raw Data Archiving

Every HTTP response is stored verbatim in SQLite WAL mode before parsing:
- `blobs(sha256 PRIMARY KEY, body BLOB, size INTEGER)` — gzip-compressed content-addressed payloads
- `fetches(id, ts, source, url, status, sha256)` — append-only request log

### Tracker Sync

```bash
torrent-trackers --list best --output ./data/trackers_best.txt
torrent-trackers --list all --transmission --qbittorrent
torrent-trackers --magnet <40-char-infohash> --name "Label"
```

### Transmission Queue Watchdog

```bash
# Single check
torrent-watchdog --once --rpc-url http://127.0.0.1:9091/transmission/rpc

# Continuous loop (rotates active downloads <100 KB/s after 2 checks)
torrent-watchdog --interval 180 --min-kbps 100 --strikes 2 --log ./logs/tx_watchdog.log
```

## 4. Guardrails

- **No secrets or cookies:** Never print, log, or commit credentials, session cookies, or API tokens.
- **No CAPTCHA / anti-bot bypass:** If an endpoint challenges or blocks, skip it and fall back to the remaining public engines.
- **Keep local outputs local:** Never commit `data/`, `logs/`, `out/`, `*.sqlite*`, `*.torrent`, or `*.magnet.txt`.
- **Lawful use only:** Verify user intent and legal permissibility; examples and tests should use open-source or public-domain items.
