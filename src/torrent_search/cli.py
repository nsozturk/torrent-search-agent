"""Command-line interface for multi-engine BitTorrent search and catalog export."""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

from .engine import (
    deduplicate_hits,
    fetch_torrent_bytes,
    fmt_size,
    init_db,
    safe_name,
    search_apibay,
    search_knaben,
    search_rutor,
    search_torrents_csv,
)

SUPPORTED_ENGINES = ("knaben", "apibay", "torrents-csv", "rutor")


def run_engines(
    con,
    query: str,
    engines: list[str],
    category: str | None = None,
    size: int = 50,
    timeout: int = 15,
) -> list[dict]:
    hits: list[dict] = []
    for eng in engines:
        if eng == "knaben":
            hits.extend(search_knaben(con, query, category=category, size=size, timeout=timeout))
        elif eng == "apibay":
            hits.extend(search_apibay(con, query, category=category, timeout=timeout))
        elif eng == "torrents-csv":
            hits.extend(search_torrents_csv(con, query, size=size, timeout=timeout))
        elif eng == "rutor":
            rutor_cat = int(category) if (category and str(category).isdigit()) else 0
            hits.extend(search_rutor(con, query, category=rutor_cat, timeout=timeout))
    return hits


def filter_hits(
    hits: list[dict],
    must: list[str] | None = None,
    reject: list[str] | None = None,
    min_seeders: int = 0,
    min_mb: float = 0.0,
) -> list[dict]:
    min_bytes = int(min_mb * 1024 * 1024)
    out = []
    for item in hits:
        title = item.get("title") or ""
        if must and not all(re.search(p, title, re.I) for p in must):
            continue
        if reject and any(re.search(p, title, re.I) for p in reject):
            continue
        if int(item.get("seeders") or 0) < min_seeders:
            continue
        b = int(item.get("bytes") or 0)
        if min_bytes and b and b < min_bytes:
            continue
        out.append(item)
    return out


def export_results(
    out_dir: str,
    stem_prefix: str,
    items: list[dict],
    download_torrents: bool = True,
    breaker_state: dict | None = None,
) -> list[dict]:
    os.makedirs(out_dir, exist_ok=True)
    exported = []
    for idx, hit in enumerate(items, 1):
        tr_tag = safe_name(hit.get("tracker") or hit.get("engine") or "tracker", max_len=32)
        stem = f"{safe_name(stem_prefix, max_len=80)}__Alt{idx}_[{tr_tag}]"
        raw_torrent = fetch_torrent_bytes(hit, state=breaker_state) if download_torrents else b""
        if raw_torrent:
            fn = stem + ".torrent"
            with open(os.path.join(out_dir, fn), "wb") as f:
                f.write(raw_torrent)
            saved_type = "TORRENT"
        else:
            fn = stem + ".magnet.txt"
            with open(os.path.join(out_dir, fn), "w", encoding="utf-8") as f:
                f.write(
                    f"Title: {hit.get('title', '')}\n"
                    f"Engine: {hit.get('engine', '')}\n"
                    f"Tracker: {hit.get('tracker', '')}\n"
                    f"Size: {fmt_size(int(hit.get('bytes') or 0))}\n"
                    f"Seeders: {int(hit.get('seeders') or 0)}\n"
                    f"Hash: {hit.get('hash', '')}\n"
                    f"Details: {hit.get('details', '')}\n"
                    f"Magnet: {hit.get('magnet', '')}\n"
                )
            saved_type = "MAGNET"
        exported.append(
            {
                "alt": idx,
                "type": saved_type,
                "engine": hit.get("engine", ""),
                "tracker": hit.get("tracker", ""),
                "title": hit.get("title", ""),
                "size": fmt_size(int(hit.get("bytes") or 0)),
                "bytes": int(hit.get("bytes") or 0),
                "seeders": int(hit.get("seeders") or 0),
                "hash": hit.get("hash", ""),
                "magnet": hit.get("magnet", ""),
                "file": fn,
            }
        )
    return exported


def _parse_engines(raw: str) -> list[str]:
    selected = [e.strip().lower() for e in raw.split(",") if e.strip()]
    bad = [e for e in selected if e not in SUPPORTED_ENGINES]
    if bad:
        raise ValueError(f"Unsupported engine(s): {', '.join(bad)}. Choose from: {', '.join(SUPPORTED_ENGINES)}")
    return selected or list(SUPPORTED_ENGINES)


def cmd_search(args: argparse.Namespace) -> int:
    engines = _parse_engines(args.engines)
    con = None if args.no_db else init_db(args.db)
    try:
        hits = run_engines(con, args.query, engines, category=args.category, size=args.size, timeout=args.timeout)
    finally:
        if con is not None:
            con.close()

    results = deduplicate_hits(
        filter_hits(hits, must=args.must, reject=args.reject, min_seeders=args.min_seeders, min_mb=args.min_mb)
    )[: args.limit]

    if args.out_dir:
        exported = export_results(
            args.out_dir,
            args.query,
            results,
            download_torrents=not args.magnets_only,
        )
        with open(os.path.join(args.out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(exported, f, ensure_ascii=False, indent=2)

    if args.json:
        print(json.dumps(results, ensure_ascii=False, indent=2))
        return 0

    if not results:
        print("No matching results.")
        return 0

    for i, r in enumerate(results, 1):
        print(
            f"{i:2d}. [S:{int(r.get('seeders') or 0):4d}] [{fmt_size(int(r.get('bytes') or 0)):>9s}] "
            f"[{r.get('tracker', r.get('engine', ''))}] {r.get('title', '')}"
        )
        if r.get("magnet"):
            print(f"    {r['magnet']}")
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    engines = _parse_engines(args.engines)
    with open(args.catalog, "r", encoding="utf-8") as f:
        catalog = json.load(f)
    if not isinstance(catalog, list):
        raise ValueError("Catalog JSON must be a list of item objects.")

    con = None if args.no_db else init_db(args.db)
    breaker_state = {"itorrents_down": False, "itorrents_err_streak": 0}
    manifest = []
    try:
        for item in catalog:
            name = item["name"]
            queries = item.get("queries") or [name]
            must = item.get("must") or []
            reject = item.get("reject") or []
            raw_hits: list[dict] = []
            for q in queries:
                raw_hits.extend(
                    run_engines(con, q, engines, category=item.get("category") or args.category, timeout=args.timeout)
                )
            chosen = deduplicate_hits(
                filter_hits(raw_hits, must=must, reject=reject, min_seeders=args.min_seeders, min_mb=args.min_mb)
            )[: args.top]

            entry = {"id": item.get("id", ""), "name": name, "alternatives": []}
            if args.out_dir:
                prefix = f"{item.get('id', 'item')}_{name}"
                entry["alternatives"] = export_results(
                    args.out_dir,
                    prefix,
                    chosen,
                    download_torrents=not args.magnets_only,
                    breaker_state=breaker_state,
                )
            else:
                entry["alternatives"] = chosen
            manifest.append(entry)
            print(f"[{entry['id'] or '-'}] {name}: {len(chosen)} match(es)")
    finally:
        if con is not None:
            con.close()

    if args.out_dir:
        os.makedirs(args.out_dir, exist_ok=True)
        with open(os.path.join(args.out_dir, "manifest.json"), "w", encoding="utf-8") as f:
            json.dump(manifest, f, ensure_ascii=False, indent=2)
    elif args.json:
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="torrent-search",
        description="Zero-dependency multi-engine BitTorrent search & raw SQLite archiving CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_s = sub.add_parser("search", help="Run a single query across configured engines.")
    p_s.add_argument("query", help="Search query text.")
    p_s.add_argument("--engines", default="knaben,apibay,torrents-csv", help=f"Comma-separated list ({','.join(SUPPORTED_ENGINES)}).")
    p_s.add_argument("--category", default=None, help="Optional engine category code (omitted = all).")
    p_s.add_argument("--must", action="append", default=[], help="Regex that result title must match (repeatable).")
    p_s.add_argument("--reject", action="append", default=[], help="Regex that result title must NOT match (repeatable).")
    p_s.add_argument("--min-seeders", type=int, default=0, help="Minimum seeders filter.")
    p_s.add_argument("--min-mb", type=float, default=0.0, help="Minimum size filter in MB.")
    p_s.add_argument("--limit", type=int, default=15, help="Maximum results to return.")
    p_s.add_argument("--size", type=int, default=50, help="Per-engine page size.")
    p_s.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds.")
    p_s.add_argument("--db", default="./data/raw_search.sqlite", help="SQLite WAL raw archive path.")
    p_s.add_argument("--no-db", action="store_true", help="Disable SQLite raw response archiving.")
    p_s.add_argument("--out-dir", default=None, help="Optional folder to export .torrent/.magnet.txt + manifest.json.")
    p_s.add_argument("--magnets-only", action="store_true", help="Skip .torrent downloads when exporting.")
    p_s.add_argument("--json", action="store_true", help="Output JSON.")
    p_s.set_defaults(func=cmd_search)

    p_b = sub.add_parser("batch", help="Run a batch catalog JSON file (see examples/sample_catalog.json).")
    p_b.add_argument("catalog", help="Path to catalog JSON file.")
    p_b.add_argument("--engines", default="knaben,apibay,torrents-csv", help=f"Comma-separated list ({','.join(SUPPORTED_ENGINES)}).")
    p_b.add_argument("--category", default=None, help="Default optional engine category code.")
    p_b.add_argument("--top", type=int, default=3, help="Alternatives saved per catalog item.")
    p_b.add_argument("--min-seeders", type=int, default=0, help="Minimum seeders filter.")
    p_b.add_argument("--min-mb", type=float, default=0.0, help="Minimum size filter in MB.")
    p_b.add_argument("--timeout", type=int, default=15, help="HTTP timeout in seconds.")
    p_b.add_argument("--db", default="./data/raw_search.sqlite", help="SQLite WAL raw archive path.")
    p_b.add_argument("--no-db", action="store_true", help="Disable SQLite raw response archiving.")
    p_b.add_argument("--out-dir", default=None, help="Optional folder to export .torrent/.magnet.txt + manifest.json.")
    p_b.add_argument("--magnets-only", action="store_true", help="Skip .torrent downloads when exporting.")
    p_b.add_argument("--json", action="store_true", help="Output JSON when --out-dir is not set.")
    p_b.set_defaults(func=cmd_batch)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
