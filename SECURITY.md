# Security Policy

## Reporting a Vulnerability

If you discover a security issue in `torrent-search-agent`, please open a **private security advisory** via GitHub Security Advisories instead of posting sensitive details in a public issue.

## Security & Privacy Rules

- **Credentials & sessions:** This project does not store, log, or transmit user credentials or session cookies. Never pass secrets directly on the command line where they may appear in shell history.
- **No anti-bot bypass:** This project does not implement CAPTCHA solving or access-control circumvention.
- **Local data isolation:** Raw HTTP archives (`*.sqlite`), logs (`logs/`), and exported `.torrent` / `.magnet.txt` files are excluded via `.gitignore` and must remain local.
- **Bencode validation:** Downloaded `.torrent` payloads are checked for basic bencode dictionary structure before writing to disk, and output filenames are sanitized to prevent path traversal.
