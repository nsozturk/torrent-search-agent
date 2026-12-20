"""Offline unit tests for torrent-search-agent."""

from __future__ import annotations

import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest

from torrent_search import cli, engine, trackers


class TestEngineHelpers(unittest.TestCase):
    def test_make_magnet(self) -> None:
        h = "0123456789abcdef0123456789abcdef01234567"
        mag = engine.make_magnet(h, "Ubuntu ISO", ["udp://tracker.example.org:1337/announce"])
        self.assertTrue(mag.startswith(f"magnet:?xt=urn:btih:{h.upper()}&dn=Ubuntu%20ISO"))
        self.assertIn("&tr=udp%3A%2F%2Ftracker.example.org%3A1337%2Fannounce", mag)
        self.assertEqual(engine.make_magnet("", "Empty"), "")

    def test_fmt_size(self) -> None:
        self.assertEqual(engine.fmt_size(512), "512 B")
        self.assertEqual(engine.fmt_size(2048), "2.0 KB")
        self.assertEqual(engine.fmt_size(5 * 1024**2), "5.0 MB")
        self.assertEqual(engine.fmt_size(2 * 1024**3), "2.00 GB")

    def test_safe_name(self) -> None:
        self.assertEqual(engine.safe_name("../foo/bar:baz*?.iso"), "foo_bar_baz_.iso")
        self.assertEqual(engine.safe_name("..."), "item")
        self.assertLessEqual(len(engine.safe_name("a" * 200, max_len=32)), 32)

    def test_is_valid_torrent_bencode(self) -> None:
        self.assertTrue(engine.is_valid_torrent_bencode(b"d4:info4:name4:teste"))
        self.assertFalse(engine.is_valid_torrent_bencode(b"<html>not a torrent</html>"))
        self.assertFalse(engine.is_valid_torrent_bencode(b""))

    def test_init_db_and_save_raw_deduplicates_blobs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = os.path.join(tmp, "nested", "raw.sqlite")
            con = engine.init_db(db_path)
            try:
                mode = con.execute("PRAGMA journal_mode").fetchone()[0].lower()
                self.assertEqual(mode, "wal")
                payload = b'{"hits": []}'
                sha1 = engine.save_raw(con, "knaben", "https://example.org/a", 200, payload)
                sha2 = engine.save_raw(con, "apibay", "https://example.org/b", 200, payload)
                self.assertEqual(sha1, sha2)
                blob_count = con.execute("SELECT COUNT(*) FROM blobs").fetchone()[0]
                fetch_count = con.execute("SELECT COUNT(*) FROM fetches").fetchone()[0]
                self.assertEqual(blob_count, 1)
                self.assertEqual(fetch_count, 2)
            finally:
                con.close()
            self.assertTrue(os.path.exists(db_path))

    def test_deduplicate_hits_keeps_highest_seeders(self) -> None:
        ih = "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        hits = [
            {"hash": ih.lower(), "seeders": 5, "bytes": 100, "rutor_id": None, "title": "Low"},
            {"hash": ih, "seeders": 25, "bytes": 100, "rutor_id": "123", "title": "High"},
            {"hash": "BBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBBB", "seeders": 10, "bytes": 200, "rutor_id": None, "title": "Other"},
        ]
        deduped = engine.deduplicate_hits(hits)
        self.assertEqual(len(deduped), 2)
        self.assertEqual(deduped[0]["title"], "High")
        self.assertEqual(deduped[0]["seeders"], 25)
        self.assertEqual(deduped[0]["hash"], ih)

    def test_filter_hits(self) -> None:
        hits = [
            {"title": "Ubuntu 24.04 Desktop amd64", "seeders": 10, "bytes": 5 * 1024**3},
            {"title": "Ubuntu 24.04 Server arm64", "seeders": 50, "bytes": 3 * 1024**3},
            {"title": "Tiny file", "seeders": 100, "bytes": 1024},
        ]
        filtered = cli.filter_hits(hits, must=[r"\bubuntu\b", r"desktop"], reject=[r"arm64"], min_seeders=5, min_mb=100)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0]["title"], "Ubuntu 24.04 Desktop amd64")


class TestTrackersAndCLI(unittest.TestCase):
    def test_trackers_build_magnet(self) -> None:
        mag = trackers.build_magnet(
            "ABCDEF0123456789ABCDEF0123456789ABCDEF01",
            "Debian 12",
            ["udp://tracker.example.org:80/announce"],
        )
        self.assertTrue(mag.startswith("magnet:?xt=urn:btih:abcdef0123456789abcdef0123456789abcdef01&dn=Debian%2012"))
        self.assertIn("&tr=udp%3A%2F%2Ftracker.example.org%3A80%2Fannounce", mag)

    def test_cli_help_exits_zero(self) -> None:
        env = os.environ.copy()
        repo_src = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
        env["PYTHONPATH"] = repo_src
        for mod in ("torrent_search.cli", "torrent_search.trackers", "torrent_search.watchdog"):
            res = subprocess.run(
                [sys.executable, "-m", mod, "--help"],
                capture_output=True,
                text=True,
                env=env,
                timeout=15,
            )
            self.assertEqual(res.returncode, 0, msg=f"{mod} --help failed: {res.stderr}")


if __name__ == "__main__":
    unittest.main()
