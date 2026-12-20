#!/usr/bin/env python3
"""Capture real CLI output and offline unit tests into crisp SVG->PNG terminal tiles."""

from __future__ import annotations

import html
import os
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "docs", "assets", "screenshots")
RSVG = "/opt/homebrew/bin/rsvg-convert"


def run_cmd(args: list[str]) -> str:
    env = os.environ.copy()
    env["PYTHONPATH"] = os.path.join(ROOT, "src")
    res = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, text=True, timeout=30)
    out = (res.stdout or "") + (res.stderr or "")
    return out.strip()


def make_terminal_svg(
    title: str,
    eyebrow: str,
    headline: str,
    subtitle: str,
    lines: list[tuple[str, str]],
    width: int = 1280,
    height: int = 720,
) -> str:
    line_elems = []
    y = 192
    for text, color in lines:
        esc = html.escape(text)
        line_elems.append(
            f'<text x="72" y="{y}" font-family="SFMono-Regular, Menlo, Monaco, Consolas, monospace" '
            f'font-size="13.5" fill="{color}" xml:space="preserve">{esc}</text>'
        )
        y += 20
        if y > height - 48:
            break

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#090d16"/>
      <stop offset="100%" stop-color="#131127"/>
    </linearGradient>
    <linearGradient id="top" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#38bdf8"/>
      <stop offset="100%" stop-color="#8b5cf6"/>
    </linearGradient>
  </defs>
  <rect width="{width}" height="{height}" fill="url(#bg)"/>
  <rect width="{width}" height="4" fill="url(#top)"/>
  <text x="48" y="48" font-family="SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12.5" fill="#a78bfa" font-weight="700">{html.escape(eyebrow.upper())}</text>
  <text x="48" y="84" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="30" fill="#f8fafc" font-weight="800">{html.escape(headline)}</text>
  <text x="48" y="110" font-family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Inter, sans-serif" font-size="15.5" fill="#94a3b8">{html.escape(subtitle)}</text>

  <rect x="48" y="132" width="{width - 96}" height="{height - 168}" rx="14" fill="#0b1120" stroke="#334155" stroke-width="1.3"/>
  <path d="M 62 132 H {width - 62} A 14 14 0 0 1 {width - 48} 146 V 168 H 48 V 146 A 14 14 0 0 1 62 132 Z" fill="#131c31"/>
  <line x1="48" y1="168" x2="{width - 48}" y2="168" stroke="#1e293b"/>
  <circle cx="72" cy="150" r="5.5" fill="#ef4444"/>
  <circle cx="90" cy="150" r="5.5" fill="#f59e0b"/>
  <circle cx="108" cy="150" r="5.5" fill="#22c55e"/>
  <text x="{width // 2}" y="154" text-anchor="middle" font-family="SFMono-Regular, Menlo, Monaco, Consolas, monospace" font-size="12" fill="#94a3b8">{html.escape(title)}</text>

  {''.join(line_elems)}
</svg>'''


def colorize(text: str, max_lines: int) -> list[tuple[str, str]]:
    out = []
    for raw in text.splitlines()[:max_lines]:
        line = raw[:112]
        if line.startswith("$ "):
            out.append((line, "#38bdf8"))
        elif " ... ok" in line or line == "OK":
            out.append((line, "#22c55e"))
        elif line.startswith(("usage:", "options:", "positional", "Ran ")):
            out.append((line, "#c4b5fd"))
        elif line.startswith("-"):
            out.append((line, "#64748b"))
        else:
            out.append((line, "#e2e8f0"))
    return out


def render(svg: str, out_png: str) -> None:
    svg_path = out_png.replace(".png", ".svg")
    with open(svg_path, "w", encoding="utf-8") as f:
        f.write(svg)
    subprocess.run([RSVG, "-w", "1280", "-h", "720", svg_path, "-o", out_png], check=True)
    os.remove(svg_path)


def main() -> int:
    os.makedirs(OUT_DIR, exist_ok=True)
    search_help = run_cmd([sys.executable, "-m", "torrent_search.cli", "search", "--help"])
    tile1_text = "$ torrent-search search --help\n" + search_help
    svg1 = make_terminal_svg(
        title="torrent-search search — real CLI output",
        eyebrow="Multi-Engine Search CLI",
        headline="Zero-Dependency Search & Raw SQLite WAL Archiving",
        subtitle="Real output captured from `python3 -m torrent_search.cli search --help`",
        lines=colorize(tile1_text, 25),
    )
    render(svg1, os.path.join(OUT_DIR, "01-cli-overview.png"))

    tests_out = run_cmd([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"])
    wd_help = run_cmd([sys.executable, "-m", "torrent_search.watchdog", "--help"])
    tile2_text = (
        "$ PYTHONPATH=src python3 -m unittest discover -s tests -v\n"
        + tests_out
        + "\n\n$ torrent-watchdog --help\n"
        + wd_help
    )
    svg2 = make_terminal_svg(
        title="unittest + torrent-watchdog — real output",
        eyebrow="Verified Offline Tests & Queue Automation",
        headline="100% Stdlib Verification & Transmission Watchdog",
        subtitle="Real output captured from the offline test suite and `torrent-watchdog --help`",
        lines=colorize(tile2_text, 25),
    )
    render(svg2, os.path.join(OUT_DIR, "02-tests-and-watchdog.png"))

    for fn in sorted(os.listdir(OUT_DIR)):
        fp = os.path.join(OUT_DIR, fn)
        print(f"WROTE {fn}: {os.path.getsize(fp) / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
