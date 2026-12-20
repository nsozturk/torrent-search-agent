#!/usr/bin/env bash
set -euo pipefail

VERSION="0.1.0"
NAME="torrent-search-agent"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${ROOT}/dist/release-v${VERSION}"

rm -rf "${OUT}"
mkdir -p "${OUT}"

cd "${ROOT}"

# 1. Versioned source tarball
tar -czf "${OUT}/${NAME}-${VERSION}.tar.gz" \
  --exclude='.git' \
  --exclude='dist' \
  --exclude='data' \
  --exclude='logs' \
  --exclude='out' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='.DS_Store' \
  .

# 2. Companion AI agents & skills bundle
zip -rq "${OUT}/${NAME}-agents-${VERSION}.zip" \
  agents AGENTS.md GLOBAL_AGENT_RULE.md examples/sample_catalog.json LICENSE README.md

# 3. SHA-256 checksums
(
  cd "${OUT}"
  shasum -a 256 "${NAME}-${VERSION}.tar.gz" "${NAME}-agents-${VERSION}.zip" > SHA256SUMS.txt
)

echo "Built release assets in ${OUT}:"
ls -lh "${OUT}"
cat "${OUT}/SHA256SUMS.txt"
