"""Fetch public BitTorrent trackers from ngosang/trackerslist and apply to clients."""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

TRACKER_URLS = {
    "all": "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_all.txt",
    "best": "https://raw.githubusercontent.com/ngosang/trackerslist/master/trackers_best.txt",
}


def fetch_trackers(output_path: str, list_name: str = "all", timeout: int = 15) -> list[str]:
    """Download tracker list from ngosang/trackerslist and save it locally."""
    url = TRACKER_URLS[list_name]
    req = urllib.request.Request(url, headers={"User-Agent": "torrent-search-agent/0.1"})
    raw = urllib.request.urlopen(req, timeout=timeout).read().decode("utf-8", "replace")
    parent = os.path.dirname(os.path.abspath(output_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(raw)
    return [
        line.strip()
        for line in raw.splitlines()
        if line.strip().startswith(("udp://", "http://", "https://"))
    ]


def build_magnet(info_hash: str, name: str, trackers: list[str]) -> str:
    """Build a magnet URI containing all provided trackers."""
    clean = info_hash.strip().lower()
    tr_qs = "".join("&tr=" + urllib.parse.quote(tr, safe="") for tr in trackers if tr.strip())
    return f"magnet:?xt=urn:btih:{clean}&dn={urllib.parse.quote(name)}{tr_qs}"


def update_transmission_defaults(trackers: list[str]) -> bool:
    """Update macOS Transmission default-trackers preference (no-op on non-macOS)."""
    if sys.platform != "darwin":
        print("Skipping Transmission macOS defaults (non-macOS platform).")
        return False
    res = subprocess.run(
        ["defaults", "write", "org.m0k.transmission", "default-trackers", "-string", "\n\n".join(trackers)],
        check=False,
    )
    return res.returncode == 0


def update_qbittorrent_ini(qb_ini: str, trackers: list[str]) -> bool:
    """Update Session\\AdditionalTrackers and Session\\AddTrackersEnabled in qBittorrent.ini."""
    if not os.path.exists(qb_ini):
        print(f"qBittorrent config not found at {qb_ini}; skipping.")
        return False
    val = "\\n\\n".join(trackers)
    with open(qb_ini, "r", encoding="utf-8") as f:
        lines = f.read().splitlines(True)
    out = []
    found_add = False
    found_en = False
    for line in lines:
        if line.startswith("Session\\AdditionalTrackers="):
            out.append(f"Session\\AdditionalTrackers={val}\n")
            found_add = True
        elif line.startswith("Session\\AddTrackersEnabled="):
            out.append("Session\\AddTrackersEnabled=true\n")
            found_en = True
        else:
            out.append(line)
    if not found_en:
        out.append("Session\\AddTrackersEnabled=true\n")
    if not found_add:
        out.append(f"Session\\AdditionalTrackers={val}\n")
    with open(qb_ini, "w", encoding="utf-8") as f:
        f.writelines(out)
    return True


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="torrent-trackers",
        description="Sync public trackers from ngosang/trackerslist to local file and optional clients.",
    )
    parser.add_argument("--list", choices=("all", "best"), default="all", help="Tracker list variant.")
    parser.add_argument("--output", default="./data/trackers_all.txt", help="Local file to save trackers.")
    parser.add_argument("--transmission", action="store_true", help="Apply default-trackers to Transmission (macOS).")
    parser.add_argument("--qbittorrent", action="store_true", help="Update qBittorrent AdditionalTrackers.")
    parser.add_argument(
        "--qb-ini",
        default=os.path.expanduser("~/.config/qBittorrent/qBittorrent.ini"),
        help="Path to qBittorrent.ini.",
    )
    parser.add_argument("--magnet", default=None, help="Print a tracker-enriched magnet for this infohash or magnet URI.")
    parser.add_argument("--name", default="Torrent", help="Display name used with --magnet.")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    trackers = fetch_trackers(args.output, list_name=args.list, timeout=args.timeout)
    print(f"Fetched {len(trackers)} trackers ({args.list}) -> {args.output}")

    if args.transmission and update_transmission_defaults(trackers):
        print("Updated Transmission default-trackers.")
    if args.qbittorrent and update_qbittorrent_ini(args.qb_ini, trackers):
        print(f"Updated qBittorrent trackers in {args.qb_ini}.")

    if args.magnet:
        h = args.magnet
        if "btih:" in h:
            m = re.search(r"btih:([A-Fa-f0-9]{40})", h)
            h = m.group(1) if m else h
        print(build_magnet(h, args.name, trackers))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
