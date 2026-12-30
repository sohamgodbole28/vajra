#!/usr/bin/env bash
# Vajra — update an existing install from the git clone.
#   cd ~/Projects/vajra && bash scripts/update.sh
# Pulls the latest main and re-runs the (idempotent) installer. Preserves
# ~/.config/opencode/vajra.env, your skills and your workspace state.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
echo "== git pull in $REPO =="
git -C "$REPO" pull --ff-only
echo "== reinstall/refresh (tools skipped: run scripts/install-tools.sh if you want them) =="
exec "$REPO/install.sh" --skip-tools
