# Global Agent Rule — torrent-search-agent

Copy and paste this snippet into `~/.claude/agents/torrent-search.md`, Codex instructions, or your global system prompt to equip any AI assistant with `torrent-search-agent`.

```markdown
## torrent-search-agent (Zero-Dependency BitTorrent CLI)

Use `torrent-search-agent` for lawful BitTorrent searches (Linux ISOs, open-source datasets, Creative Commons media), public tracker syncing, and Transmission queue automation.

- Search: `torrent-search search "<query>" --engines knaben,apibay,torrents-csv --min-seeders 1 --limit 15 --json`
- Batch catalog: `torrent-search batch <catalog.json> --db ./data/raw_search.sqlite --out-dir ./out/<name> --top 3`
- Sync trackers: `torrent-trackers --list best --output ./data/trackers_best.txt` (pass `--transmission` or `--qbittorrent` only on explicit request)
- Watchdog single pass: `torrent-watchdog --once --rpc-url http://127.0.0.1:9091/transmission/rpc`

Rules:
- Zero external dependencies (Python 3.10+ stdlib).
- Never log/commit secrets, cookies, or tokens.
- Never bypass CAPTCHAs or anti-bot gates; fall back to another public engine and report blocks.
- Keep `data/`, `logs/`, `out/`, `*.sqlite*`, `*.torrent`, and `*.magnet.txt` local and untracked.
- Docs: https://nsozturk.github.io/torrent-search-agent/
```
