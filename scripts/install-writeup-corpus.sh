#!/usr/bin/env bash
# =============================================================================
# Vajra — fetch the plug-and-play writeup corpus (GitHub Release asset).
#
# The corpus (metadata.db ~213 MB SQLite+FTS + index.faiss ~95 MB) is too big for
# a git repo, so it is distributed as a Release asset:
#     vajra-writeup-corpus.tar.gz  (~157 MB, contains metadata.db, index.faiss,
#                                   bulk_ingest_results.json)
# Upload it once to your GitHub Release (tag v1.0.0 or latest) — see
# scripts/package-writeup-corpus.sh.
#
# Usage:
#   ./scripts/install-writeup-corpus.sh                     # auto URL from git remote
#   VAJRA_CORPUS_URL=<url> ./scripts/install-writeup-corpus.sh
#   ./scripts/install-writeup-corpus.sh /path/to/local.tar.gz
# =============================================================================
set -euo pipefail
DEST="${WRITEUP_DB_DIR:-$HOME/.local/share/vajra/writeups}"
TARBALL="${1:-}"

if [ -z "$TARBALL" ]; then
  URL="${VAJRA_CORPUS_URL:-}"
  if [ -z "$URL" ]; then
    REPO=""
    for d in "$PWD" "$HOME/Projects/vajra"; do
      if git -C "$d" remote get-url origin >/dev/null 2>&1; then
        REPO="$(git -C "$d" remote get-url origin)"
        break
      fi
    done
    SLUG="$(printf '%s' "$REPO" | sed -E 's#(git@github.com:|https://github.com/)##; s#\.git$##')"
    [ -n "$SLUG" ] || { echo "No git remote found. Set VAJRA_CORPUS_URL or pass a tarball path." >&2; exit 1; }
    URL="https://github.com/${SLUG}/releases/latest/download/vajra-writeup-corpus.tar.gz"
  fi
  echo "Downloading corpus from $URL ..."
  TARBALL="$(mktemp /tmp/vajra-corpus-XXXXXX.tar.gz)"
  trap 'rm -f "$TARBALL"' EXIT
  curl -fL --retry 3 -o "$TARBALL" "$URL"
fi

mkdir -p "$DEST"
echo "Extracting -> $DEST"
tar -xzf "$TARBALL" -C "$DEST"
if [ ! -f "$DEST/metadata.db" ]; then
  # tolerate archives that contain a top-level folder
  mv "$(find "$DEST" -maxdepth 2 -name metadata.db | head -1)" "$DEST/" 2>/dev/null || true
fi
[ -f "$DEST/metadata.db" ] || { echo "metadata.db not found after extract" >&2; exit 1; }
echo "Corpus ready:"
ls -lh "$DEST" | sed 's/^/  /'
echo
echo "Test it:  vajra doctor   (or ask for prior art in OpenCode: 'search writeups for …')"
