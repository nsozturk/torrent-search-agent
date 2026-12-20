#!/usr/bin/env python3
"""Generate static SEO niche landing pages, docs/sitemap.xml, and docs/llms-full.txt."""

from __future__ import annotations

import json
import os
import time

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCS = os.path.join(ROOT, "docs")
BASE_URL = "https://nsozturk.github.io/torrent-search-agent"
TODAY = time.strftime("%Y-%m-%d")

PAGES = [
    {
        "slug": "multi-engine-search.html",
        "title": "Multi-Engine BitTorrent Search CLI & SQLite WAL Archiving",
        "description": "Search Knaben v2, ApiBay, Torrents-CSV, and RuTor from one zero-dependency Python CLI with regex filtering and content-addressed SQLite WAL archiving.",
        "h1": "Multi-Engine BitTorrent Search CLI & Raw SQLite WAL Archiving",
        "lead": "Query four public BitTorrent indexes concurrently with zero API keys, deduplicate by uppercase infohash, and archive every raw response in SQLite WAL before parsing.",
        "body": """
<h2>Supported Public Endpoints</h2>
<table>
  <thead><tr><th>Engine</th><th>Flag</th><th>Endpoint</th><th>Notes</th></tr></thead>
  <tbody>
    <tr><td>Knaben v2 API</td><td><code>knaben</code></td><td><code>https://api.knaben.org/v2/search</code></td><td>JSON API, optional <code>--category</code></td></tr>
    <tr><td>ApiBay JSON API</td><td><code>apibay</code></td><td><code>https://apibay.org/q.php</code></td><td>Skips <code>id=="0"</code> / zero hashes</td></tr>
    <tr><td>Torrents-CSV API</td><td><code>torrents-csv</code></td><td><code>https://torrents-csv.com/service/search</code></td><td>JSON <code>infohash</code>, <code>size_bytes</code>, <code>seeders</code></td></tr>
    <tr><td>RuTor HTML</td><td><code>rutor</code></td><td><code>https://rutor.info/search/0/&lt;cat&gt;/100/0/&lt;q&gt;</code></td><td>Optional HTML parser (<code>cat=0</code> all)</td></tr>
  </tbody>
</table>
<h2>Precision Filtering &amp; Export</h2>
<pre><code>torrent-search search "Debian 12" \\
  --engines knaben,apibay,torrents-csv \\
  --must '\\bdebian\\b' --must '\\b12\\b' \\
  --reject '\\balpha\\b' \\
  --min-seeders 2 --min-mb 200 \\
  --out-dir ./out/debian</code></pre>
<p>Every exported <code>.torrent</code> file passes a bencode sanity check (<code>raw.startswith(b"d") and b"4:name" in raw</code>). After 5 consecutive misses on <code>itorrents.org</code>, a circuit breaker skips further lookups and emits tracker-enriched <code>.magnet.txt</code> files.</p>
""",
        "faq": [
            ("Can I disable SQLite archiving for quick one-off searches?", "Yes. Pass --no-db to torrent-search search or torrent-search batch to skip creating a SQLite file."),
            ("How are duplicate results across engines merged?", "Hits are keyed by uppercase 40-character infohash (or rutor:<id>), keeping the entry with the highest seeder count."),
        ],
    },
    {
        "slug": "transmission-watchdog.html",
        "title": "Transmission Queue Watchdog & Public Tracker Sync CLI",
        "description": "Sort Transmission queues by tracker seeder count, rotate stalled downloads automatically, and sync ngosang/trackerslist to Transmission and qBittorrent.",
        "h1": "Transmission Queue Watchdog & Public Tracker Sync",
        "lead": "Keep download slots focused on healthy swarms and eliminate stalled active torrents without running Docker or external Python packages.",
        "body": """
<h2>How the Watchdog Protects Active Slots</h2>
<ul>
  <li><strong>Automatic RPC 409 handshake:</strong> Captures <code>X-Transmission-Session-Id</code> on HTTP <code>409</code> and retries seamlessly.</li>
  <li><strong>Slow-download rotation:</strong> Active items below <code>--min-kbps</code> (default <code>100</code>) and under 85% progress for <code>--strikes</code> consecutive checks (default <code>2</code>) rotate to the bottom of the queue.</li>
  <li><strong>Seeder-priority sorting:</strong> Waiting items are ordered by <code>(percentDone &gt;= 0.5, max_seeders, percentDone)</code> descending.</li>
</ul>
<pre><code># Single check
torrent-watchdog --once --rpc-url http://127.0.0.1:9091/transmission/rpc

# Continuous 3-minute loop
torrent-watchdog --interval 180 --min-kbps 100 --strikes 2 --log ./logs/tx_watchdog.log

# Sync public trackers (ngosang/trackerslist)
torrent-trackers --list best --output ./data/trackers_best.txt --qbittorrent</code></pre>
""",
        "faq": [
            ("Does torrent-watchdog stop automatically when everything finishes?", "Yes. Once all torrents reach 100% completion, torrent-watchdog logs completion and exits with code 0."),
            ("Does torrent-trackers modify Transmission on Linux or Windows?", "The --transmission flag runs macOS defaults write only on Darwin hosts and safely skips on Linux and Windows."),
        ],
    },
    {
        "slug": "ai-agent-skills.html",
        "title": "AI Agent Skills for Claude Code, Codex & Antigravity",
        "description": "Equip Claude Code, OpenAI Codex, and Antigravity with zero-dependency BitTorrent search, tracker sync, and Transmission queue automation skills.",
        "h1": "AI Agent Skills for Claude Code, Codex & Antigravity",
        "lead": "Ship ready-to-use agent contracts and portable skills with strict privacy, zero-secret, and lawful-use guardrails built in.",
        "body": """
<h2>Included Agent Templates</h2>
<table>
  <thead><tr><th>Harness</th><th>Repository Path</th><th>Install Location</th></tr></thead>
  <tbody>
    <tr><td>Agent Skill (Antigravity / universal)</td><td><code>agents/skill/SKILL.md</code></td><td><code>~/.agents/skills/torrent-search/SKILL.md</code></td></tr>
    <tr><td>Claude Code</td><td><code>agents/claude-code/torrent-search.md</code></td><td><code>~/.claude/agents/torrent-search.md</code></td></tr>
    <tr><td>OpenAI Codex</td><td><code>agents/codex/torrent-search.toml</code></td><td><code>~/.codex/agents/torrent-search.toml</code></td></tr>
    <tr><td>Global rule snippet</td><td><code>GLOBAL_AGENT_RULE.md</code></td><td>Paste into system instructions</td></tr>
  </tbody>
</table>
<h2>Built-in Safety Guardrails</h2>
<ul>
  <li>No credential, cookie, or API token logging or committing.</li>
  <li>No CAPTCHA or anti-bot bypass — falls back to remaining public engines and reports blocks.</li>
  <li>All local runtime outputs (<code>data/</code>, <code>logs/</code>, <code>out/</code>, <code>*.sqlite*</code>, <code>*.torrent</code>) stay untracked via <code>.gitignore</code>.</li>
</ul>
""",
        "faq": [
            ("Where is the full coding-agent contract?", "AGENTS.md at the repository root documents every CLI flag, exit code, SQLite schema, and maintenance rule."),
            ("Is an llms.txt index provided for AI search engines?", "Yes. Both llms.txt and docs/llms.txt (plus combined docs/llms-full.txt) follow the llmstxt.org format."),
        ],
    },
]


def render_page(p: dict) -> str:
    url = f"{BASE_URL}/{p['slug']}"
    breadcrumb = {
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{BASE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": p["title"], "item": url},
        ],
    }
    faq_ld = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {
                "@type": "Question",
                "name": q,
                "acceptedAnswer": {"@type": "Answer", "text": a},
            }
            for q, a in p["faq"]
        ],
    }
    faq_html = "".join(f"<h3>{q}</h3><p>{a}</p>" for q, a in p["faq"])
    other_links = "".join(
        f'<a href="{o["slug"]}">{o["title"].split("—")[0].split("&")[0].strip()}</a>'
        for o in PAGES
        if o["slug"] != p["slug"]
    )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{p['title']}</title>
  <meta name="description" content="{p['description']}">
  <link rel="canonical" href="{url}">
  <link rel="icon" type="image/svg+xml" href="favicon.svg">
  <meta property="og:type" content="article">
  <meta property="og:title" content="{p['title']}">
  <meta property="og:description" content="{p['description']}">
  <meta property="og:url" content="{url}">
  <meta property="og:image" content="{BASE_URL}/assets/banner.png">
  <meta property="og:image:width" content="2560">
  <meta property="og:image:height" content="720">
  <meta name="twitter:card" content="summary_large_image">
  <script type="application/ld+json">
{json.dumps(breadcrumb, indent=2)}
  </script>
  <script type="application/ld+json">
{json.dumps(faq_ld, indent=2)}
  </script>
  <style>
    :root {{ --bg:#090d16; --card:#0f172a; --alt:#131c31; --border:#1e293b; --text:#e2e8f0; --muted:#94a3b8; --cyan:#38bdf8; --accent:#8b5cf6; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Inter,sans-serif; background:var(--bg); color:var(--text); line-height:1.65; }}
    a {{ color:var(--cyan); text-decoration:none; }} a:hover {{ text-decoration:underline; }}
    header {{ display:flex; justify-content:space-between; align-items:center; padding:12px 24px; background:rgba(9,13,22,.92); border-bottom:1px solid var(--border); position:sticky; top:0; }}
    header nav {{ display:flex; gap:14px; font-size:14px; flex-wrap:wrap; }}
    main {{ max-width:960px; margin:0 auto; padding:28px 24px 48px; }}
    .crumb {{ font-size:13px; color:var(--muted); margin-bottom:12px; }}
    h1 {{ font-size:30px; color:#f8fafc; margin:8px 0 12px; }}
    h2 {{ font-size:22px; color:#f8fafc; margin:28px 0 10px; border-bottom:1px solid var(--border); padding-bottom:6px; }}
    h3 {{ font-size:17px; color:#f1f5f9; margin:16px 0 6px; }}
    pre {{ background:#060911; border:1px solid var(--border); border-radius:10px; padding:14px; overflow-x:auto; }}
    code {{ font-family:SFMono-Regular,Menlo,Monaco,Consolas,monospace; color:#c4b5fd; }}
    pre code {{ color:#e2e8f0; }}
    table {{ width:100%; border-collapse:collapse; margin:12px 0; background:var(--card); border:1px solid var(--border); }}
    th, td {{ text-align:left; padding:10px 12px; border-bottom:1px solid var(--border); font-size:14px; }}
    th {{ background:var(--alt); color:#f8fafc; }}
    footer {{ margin-top:40px; padding-top:16px; border-top:1px solid var(--border); font-size:13px; color:var(--muted); }}
  </style>
</head>
<body>
  <header>
    <a href="./" style="color:#f8fafc;font-weight:800;">torrent-search-agent</a>
    <nav>
      <a href="./">Docs Home</a>
      {other_links}
      <a href="https://github.com/nsozturk/torrent-search-agent">GitHub</a>
    </nav>
  </header>
  <main>
    <div class="crumb"><a href="./">Home</a> / {p['title']}</div>
    <h1>{p['h1']}</h1>
    <p>{p['lead']}</p>
    {p['body']}
    <h2>FAQ</h2>
    {faq_html}
    <footer>MIT License · Copyright (c) 2026 nsozturk · <a href="./">Back to Documentation Home</a></footer>
  </main>
</body>
</html>
"""


def main() -> int:
    os.makedirs(DOCS, exist_ok=True)
    for p in PAGES:
        out_path = os.path.join(DOCS, p["slug"])
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(render_page(p))
        print(f"WROTE {out_path}")

    # sitemap.xml
    urls = [f"{BASE_URL}/"] + [f"{BASE_URL}/{p['slug']}" for p in PAGES]
    sm = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for u in urls:
        sm.append(f"  <url><loc>{u}</loc><lastmod>{TODAY}</lastmod></url>")
    sm.append("</urlset>")
    sm_path = os.path.join(DOCS, "sitemap.xml")
    with open(sm_path, "w", encoding="utf-8") as f:
        f.write("\n".join(sm) + "\n")
    print(f"WROTE {sm_path}")

    # docs/llms-full.txt
    chunks = []
    for rel in ("README.md", "AGENTS.md", "GLOBAL_AGENT_RULE.md", "CHANGELOG.md", "agents/skill/SKILL.md"):
        fp = os.path.join(ROOT, rel)
        if os.path.exists(fp):
            chunks.append(f"\n\n---\n<!-- source: {rel} -->\n\n" + open(fp, "r", encoding="utf-8").read().strip())
    full_path = os.path.join(DOCS, "llms-full.txt")
    with open(full_path, "w", encoding="utf-8") as f:
        f.write("# torrent-search-agent — Full Plain-Markdown Documentation\n" + "\n".join(chunks) + "\n")
    print(f"WROTE {full_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
