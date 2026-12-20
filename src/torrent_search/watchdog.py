"""Transmission queue watchdog: sorts queued items by seeders and rotates stalled downloads."""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request


def _log(log_path: str | None, msg: str) -> None:
    line = f"[{time.strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    if log_path:
        parent = os.path.dirname(os.path.abspath(log_path))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(line + "\n")


def rpc_call(rpc_url: str, payload: dict, session_id: str = "", timeout: int = 20) -> dict:
    """Invoke Transmission JSON RPC, automatically handling HTTP 409 session-id handshakes."""
    req = urllib.request.Request(
        rpc_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json", "X-Transmission-Session-Id": session_id},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as exc:
        if exc.code == 409:
            return rpc_call(
                rpc_url,
                payload,
                exc.headers.get("X-Transmission-Session-Id", ""),
                timeout=timeout,
            )
        raise


def max_seeders(torrent: dict) -> int:
    """Return the maximum seeder count reported across all trackers for a torrent."""
    return max([ts.get("seederCount", -1) for ts in torrent.get("trackerStats", [])] + [0])


def run_pass(
    rpc_url: str,
    strikes: dict[int, int],
    min_rate_bytes: int,
    stall_strikes: int,
    min_queued: int,
    log_path: str | None,
) -> bool:
    """Run one inspection pass. Returns True if all torrents are complete."""
    res = rpc_call(
        rpc_url,
        {
            "method": "torrent-get",
            "arguments": {
                "fields": [
                    "id",
                    "name",
                    "status",
                    "percentDone",
                    "rateDownload",
                    "peersSendingToUs",
                    "queuePosition",
                    "trackerStats",
                ]
            },
        },
    )
    torrents = res["arguments"]["torrents"]
    incomplete = [t for t in torrents if t["percentDone"] < 1.0]
    if not incomplete:
        _log(log_path, "All torrents 100% complete.")
        return True

    active = [t for t in incomplete if t["status"] == 4]
    queue_pool = [t for t in incomplete if t["status"] in (3, 4)]

    rotated = []
    for t in active:
        tid = int(t["id"])
        rate = int(t["rateDownload"])
        pct = float(t["percentDone"])
        if pct >= 0.85 or rate >= min_rate_bytes:
            strikes[tid] = 0
            continue
        strikes[tid] = strikes.get(tid, 0) + 1
        if strikes[tid] >= stall_strikes and len(queue_pool) > min_queued:
            _log(
                log_path,
                f"ROTATE slow torrent id={tid} ({pct * 100:.1f}%, {rate / 1024:.1f} KB/s "
                f"< {min_rate_bytes // 1024} KB/s) -> bottom",
            )
            rpc_call(rpc_url, {"method": "queue-move-bottom", "arguments": {"ids": [tid]}})
            rpc_call(rpc_url, {"method": "torrent-stop", "arguments": {"ids": [tid]}})
            rpc_call(rpc_url, {"method": "torrent-start", "arguments": {"ids": [tid]}})
            strikes[tid] = 0
            rotated.append(tid)

    waiting = [t for t in incomplete if t["status"] == 3 and int(t["id"]) not in rotated]
    if waiting:
        base_pos = min(int(t["queuePosition"]) for t in waiting)
        waiting.sort(
            key=lambda t: (t["percentDone"] >= 0.5, max_seeders(t), t["percentDone"]),
            reverse=True,
        )
        for offset, t in enumerate(waiting):
            rpc_call(
                rpc_url,
                {
                    "method": "torrent-set",
                    "arguments": {"ids": [int(t["id"])], "queuePosition": base_pos + offset},
                },
            )

    tot_kbps = sum(int(t["rateDownload"]) for t in active) / 1024
    _log(
        log_path,
        f"HEARTBEAT | active={len(active)} | queued={len(waiting)} | "
        f"total_dl={tot_kbps:.1f} KB/s | done={len(torrents) - len(incomplete)}",
    )
    return False


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="torrent-watchdog",
        description="Sort queued Transmission downloads by seeders and rotate stalled active items.",
    )
    parser.add_argument("--rpc-url", default="http://127.0.0.1:9091/transmission/rpc", help="Transmission RPC endpoint.")
    parser.add_argument("--interval", type=int, default=180, help="Seconds between checks.")
    parser.add_argument("--min-kbps", type=int, default=100, help="Minimum active speed threshold in KB/s.")
    parser.add_argument("--strikes", type=int, default=2, help="Consecutive slow checks before rotating.")
    parser.add_argument("--min-queued", type=int, default=3, help="Only rotate when queue pool exceeds this count.")
    parser.add_argument("--log", default="./logs/tx_watchdog.log", help="Log file path.")
    parser.add_argument("--once", action="store_true", help="Run a single inspection pass and exit.")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    strikes: dict[int, int] = {}
    min_rate_bytes = args.min_kbps * 1024
    _log(
        args.log,
        f"START tx_queue_watchdog | interval={args.interval}s | min_rate={args.min_kbps} KB/s | strikes={args.strikes}",
    )
    while True:
        try:
            all_done = run_pass(
                args.rpc_url,
                strikes,
                min_rate_bytes,
                args.strikes,
                args.min_queued,
                args.log,
            )
            if args.once or all_done:
                return 0
        except Exception as exc:
            _log(args.log, f"WARN: {exc}")
            if args.once:
                return 1
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
