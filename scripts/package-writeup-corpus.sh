#!/usr/bin/env bash
# =============================================================================
# Vajra — maintainer helper: package the local writeup corpus into the
# Release asset `vajra-writeup-corpus.tar.gz` (for GitHub Releases, not git).
#
#   ./scripts/package-writeup-corpus.sh
#   gh release create v1.0.0 vajra-writeup-corpus.tar.gz --title v1.0.0
# =============================================================================
set -euo pipefail
SRC="${WRITEUP_DB_DIR:-$HOME/.local/share/vajra/writeups}"
OUT="${1:-$(cd "$(dirname "$0")/.." && pwd)/vajra-writeup-corpus.tar.gz}"
[ -f "$SRC/metadata.db" ] || { echo "no metadata.db under $SRC" >&2; exit 1; }
echo "Packaging $SRC -> $OUT"
tar -czf "$OUT" -C "$SRC" metadata.db index.faiss bulk_ingest_results.json 2>/dev/null \
  || tar -czf "$OUT" -C "$SRC" metadata.db bulk_ingest_results.json
ls -lh "$OUT"
echo "Upload with:  gh release create v1.0.0 '$OUT' --title 'v1.0.0' --notes 'Vajra + writeup corpus'"
