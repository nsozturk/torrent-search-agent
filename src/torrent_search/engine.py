"""Reusable multi-engine search, raw SQLite WAL archiving, and magnet/torrent helpers."""

from __future__ import annotations

import gzip
import hashlib
import json
import os
import re
import sqlite3
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Iterable

DEFAULT_USER_AGENT = "torrent-search-agent/0.1 (+https://github.com/nsozturk/torrent-search-agent)"

DEFAULT_TRACKERS = [
    "udp://tracker.opentrackr.org:1337/announce",
    "udp://open.stealth.si:80/announce",
    "udp://tracker.torrent.eu.org:451/announce",
    "udp://open.demonii.com:1337/announce",
]


def init_db(db_path: str) -> sqlite3.Connection:
    """Open (and initialize if needed) a SQLite WAL database for raw HTTP archiving."""
    parent = os.path.dirname(os.path.abspath(db_path))
    if parent:
        os.makedirs(parent, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute("PRAGMA journal_mode=WAL")
    con.execute(
        "CREATE TABLE IF NOT EXISTS blobs ("
        "sha256 TEXT PRIMARY KEY, body BLOB NOT NULL, size INTEGER NOT NULL)"
    )
    con.execute(
        "CREATE TABLE IF NOT EXISTS fetches ("
        "id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, source TEXT NOT NULL, "
        "url TEXT NOT NULL, status INTEGER NOT NULL, sha256 TEXT NOT NULL)"
    )
    con.commit()
    return con


def save_raw(con: sqlite3.Connection, source: str, url: str, status: int, data: bytes) -> str:
    """Store an HTTP response verbatim in content-addressed gzipped blobs + fetches log."""
    sha = hashlib.sha256(data).hexdigest()
    gz = gzip.compress(data)
    con.execute(
        "INSERT OR IGNORE INTO blobs (sha256, body, size) VALUES (?, ?, ?)",
        (sha, gz, len(data)),
    )
    con.execute(
        "INSERT INTO fetches (ts, source, url, status, sha256) VALUES (?, ?, ?, ?, ?)",
        (time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), source, url, status, sha),
    )
    con.commit()
    return sha


def http_get(url: str, timeout: int = 15, user_agent: str = DEFAULT_USER_AGENT) -> tuple[int, bytes]:
    """Perform a simple GET request returning (status_code, body_bytes)."""
    req = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read() or b""
    except Exception:
        return 0, b""


def make_magnet(
    info_hash: str,
    name: str,
    trackers: Iterable[str] | None = None,
) -> str:
    """Build a tracker-enriched magnet URI from a 40-char hex infohash."""
    clean = (info_hash or "").strip().upper()
    if not clean:
        return ""
    tr_list = list(trackers) if trackers is not None else DEFAULT_TRACKERS
    tr_qs = "".join("&tr=" + urllib.parse.quote(tr, safe="") for tr in tr_list if tr.strip())
    return f"magnet:?xt=urn:btih:{clean}&dn={urllib.parse.quote(name or clean)}{tr_qs}"


def fmt_size(num_bytes: int) -> str:
    """Format a byte count as a human-readable string."""
    if num_bytes >= 1024**3:
        return f"{num_bytes / 1024**3:.2f} GB"
    if num_bytes >= 1024**2:
        return f"{num_bytes / 1024**2:.1f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes} B"


def safe_name(value: str, max_len: int = 120) -> str:
    """Sanitize a string for safe local filenames (no path separators or traversal)."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', "_", value).strip(" ._")
    if not cleaned or cleaned in (".", ".."):
        cleaned = "item"
    return cleaned[:max_len]


def is_valid_torrent_bencode(raw: bytes) -> bool:
    """Lightweight sanity check that bytes look like a bencoded .torrent dictionary."""
    return bool(raw) and raw.startswith(b"d") and b"4:name" in raw


def search_knaben(
    con: sqlite3.Connection | None,
    query: str,
    category: str | None = None,
    size: int = 50,
    timeout: int = 15,
) -> list[dict]:
    """Query the public Knaben v2 JSON API."""
    params = f"q={urllib.parse.quote(query)}&size={int(size)}&o=seeders&d=desc"
    if category:
        params += f"&c={urllib.parse.quote(str(category))}"
    url = f"https://api.knaben.org/v2/search?{params}"
    status, raw = http_get(url, timeout=timeout)
    if con is not None:
        save_raw(con, "knaben", url, status, raw)
    if status != 200:
        return []
    try:
        data = json.loads(raw)
    except Exception:
        return []
    results = []
    for h in data.get("hits", []):
        ih = (h.get("hash") or "").upper()
        mag = h.get("magnetUrl") or ""
        if not ih and mag:
            m = re.search(r"btih:([A-Fa-f0-9]{40})", mag)
            if m:
                ih = m.group(1).upper()
        if not ih and not mag:
            continue
        title = h.get("title") or ""
        results.append(
            {
                "engine": "knaben",
                "title": title,
                "tracker": h.get("tracker") or "Knaben",
                "bytes": int(h.get("bytes") or 0),
                "seeders": int(h.get("seeders") or 0),
                "hash": ih,
                "magnet": mag or make_magnet(ih, title or query),
                "details": h.get("details") or "",
                "link": h.get("link") or "",
                "rutor_id": None,
            }
        )
    return results


def search_apibay(
    con: sqlite3.Connection | None,
    query: str,
    category: str | None = None,
    timeout: int = 15,
) -> list[dict]:
    """Query the public ApiBay JSON API."""
    url = f"https://apibay.org/q.php?q={urllib.parse.quote(query)}"
    if category:
        url += f"&cat={urllib.parse.quote(str(category))}"
    status, raw = http_get(url, timeout=timeout)
    if con is not None:
        save_raw(con, "apibay", url, status, raw)
    if status != 200:
        return []
    try:
        rows = json.loads(raw)
    except Exception:
        return []
    if not isinstance(rows, list):
        return []
    results = []
    for r in rows:
        item_id = str(r.get("id") or "")
        ih = (r.get("info_hash") or "").upper()
        if item_id == "0" or not ih or ih == "0" * 40:
            continue
        title = r.get("name") or ""
        results.append(
            {
                "engine": "apibay",
                "title": title,
                "tracker": "ApiBay",
                "bytes": int(r.get("size") or 0),
                "seeders": int(r.get("seeders") or 0),
                "hash": ih,
                "magnet": make_magnet(ih, title),
                "details": f"https://apibay.org/t.php?id={item_id}" if item_id else "",
                "link": "",
                "rutor_id": None,
            }
        )
    return results


def search_torrents_csv(
    con: sqlite3.Connection | None,
    query: str,
    size: int = 50,
    timeout: int = 15,
) -> list[dict]:
    """Query the public Torrents-CSV JSON API."""
    url = f"https://torrents-csv.com/service/search?q={urllib.parse.quote(query)}&size={int(size)}"
    status, raw = http_get(url, timeout=timeout)
    if con is not None:
        save_raw(con, "torrents-csv", url, status, raw)
    if status != 200:
        return []
    try:
        data = json.loads(raw)
    except Exception:
        return []
    results = []
    for r in data.get("torrents", []):
        ih = (r.get("infohash") or "").upper()
        if not ih:
            continue
        title = r.get("name") or ""
        results.append(
            {
                "engine": "torrents-csv",
                "title": title,
                "tracker": "Torrents-CSV",
                "bytes": int(r.get("size_bytes") or 0),
                "seeders": int(r.get("seeders") or 0),
                "hash": ih,
                "magnet": make_magnet(ih, title),
                "details": "",
                "link": "",
                "rutor_id": None,
            }
        )
    return results


def search_rutor(
    con: sqlite3.Connection | None,
    query: str,
    category: int = 0,
    timeout: int = 15,
) -> list[dict]:
    """Scrape public RuTor search results (category 0 = all)."""
    url = f"https://rutor.info/search/0/{int(category)}/100/0/{urllib.parse.quote(query)}"
    status, raw = http_get(url, timeout=timeout)
    if con is not None:
        save_raw(con, "rutor", url, status, raw)
    if status != 200:
        return []
    html = raw.decode("utf-8", "replace")
    results = []
    for row in re.findall(r'<tr class="(?:gai|tum)">(.*?)</tr>', html, re.S):
        m_id = re.search(r"/torrent/(\d+)/", row)
        m_mag = re.search(r'href="(magnet:\?xt=urn:btih:[^"]+)"', row)
        m_title = re.search(r'<a href="/torrent/\d+/[^"]*">(.*?)</a>', row, re.S)
        m_seed = re.search(r'<span class="green">.*?(\d+)</span>', row, re.S)
        m_size = re.findall(r'<td align="right">([^<]+)</td>', row)
        if not m_id or not m_title:
            continue
        rid = m_id.group(1)
        title = re.sub(r"<[^>]+>", "", m_title.group(1)).strip()
        mag = m_mag.group(1).replace("&amp;", "&") if m_mag else ""
        ih = ""
        if mag:
            mh = re.search(r"btih:([A-Fa-f0-9]{40})", mag)
            if mh:
                ih = mh.group(1).upper()
        size_bytes = 0
        if m_size:
            ms = re.search(r"([\d.]+)\s*(GB|MB|KB)", m_size[-1].replace("\xa0", " "), re.I)
            if ms:
                val = float(ms.group(1))
                unit = ms.group(2).upper()
                mult = 1024**3 if unit == "GB" else (1024**2 if unit == "MB" else 1024)
                size_bytes = int(val * mult)
        seeds = int(m_seed.group(1)) if m_seed else 0
        results.append(
            {
                "engine": "rutor",
                "title": title,
                "tracker": "RuTor",
                "bytes": size_bytes,
                "seeders": seeds,
                "hash": ih,
                "magnet": mag or (make_magnet(ih, title) if ih else ""),
                "details": f"https://rutor.info/torrent/{rid}",
                "link": f"https://d.rutor.info/download/{rid}",
                "rutor_id": rid,
            }
        )
    return results


def deduplicate_hits(hits: Iterable[dict]) -> list[dict]:
    """Deduplicate search hits by uppercase infohash (or rutor:<id>), keeping highest seeders."""
    pool: dict[str, dict] = {}
    for item in hits:
        ih = (item.get("hash") or "").upper()
        rid = item.get("rutor_id")
        key = ih if ih else (f"rutor:{rid}" if rid else "")
        if not key:
            continue
        prev = pool.get(key)
        if (
            prev is None
            or int(item.get("seeders") or 0) > int(prev.get("seeders") or 0)
            or (rid and not prev.get("rutor_id"))
        ):
            normalized = dict(item)
            normalized["hash"] = ih
            pool[key] = normalized
    return sorted(
        pool.values(),
        key=lambda c: (-int(c.get("seeders") or 0), -int(c.get("bytes") or 0)),
    )


def fetch_torrent_bytes(hit: dict, state: dict | None = None, timeout: int = 12) -> bytes:
    """Attempt to download and bencode-verify a .torrent file with an itorrents circuit breaker."""
    if state is None:
        state = {"itorrents_down": False, "itorrents_err_streak": 0}
    rid = hit.get("rutor_id")
    if rid:
        st, raw = http_get(f"https://d.rutor.info/download/{rid}", timeout=timeout)
        if st == 200 and is_valid_torrent_bencode(raw):
            return raw
    ih = (hit.get("hash") or "").upper()
    if ih and not state.get("itorrents_down"):
        st, raw = http_get(f"https://itorrents.org/torrent/{ih}.torrent", timeout=timeout)
        if st == 200 and is_valid_torrent_bencode(raw):
            state["itorrents_err_streak"] = 0
            return raw
        streak = int(state.get("itorrents_err_streak", 0)) + 1
        state["itorrents_err_streak"] = streak
        if streak >= 5:
            state["itorrents_down"] = True
    return b""
