#!/usr/bin/env bash
# =============================================================================
# Vajra — update an existing install from its git clone.
#
#   bash scripts/update.sh            # FAST: in-place refresh of code + config
#   bash scripts/update.sh --full     # full re-run of install.sh --skip-tools
#   bash scripts/update.sh --check    # fast update + run `vajra doctor`
#
# "Fast" does NOT reinstall anything:
#   - git pull --ff-only in the clone
#   - copies changed repo files into $VAJRA_HOME (venv, engine, tools untouched)
#   - renders placeholders + refreshes the OpenCode config/skills/agents/commands
#   - leaves ~/.config/opencode/vajra.env, your extra skills and all workspace
#     state (scope.yaml, .claude/agent-memory-local/, findings.json, evidence/)
#     exactly as they are
# The graph rebuilds itself from artifacts on the next graph.py read.
# =============================================================================
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAJRA_HOME="${VAJRA_HOME:-$HOME/.vajra}"
OPENCODE_DIR="${OPENCODE_DIR:-$HOME/.config/opencode}"
PYTHON_BIN="${PYTHON_BIN:-$(command -v /usr/bin/python3 || command -v python3 || true)}"
MODE="fast"
for a in "$@"; do
  case "$a" in
    --full) MODE="full" ;;
    --check) MODE="fast-check" ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

log(){ printf '\033[1;36m== %s\033[0m\n' "$*"; }
ok(){  printf '  \033[1;32m✓\033[0m %s\n' "$*"; }
warn(){ printf '  \033[1;33m!\033[0m %s\n' "$*"; }

log "1/4 git pull ($REPO)"
if git -C "$REPO" rev-parse --git-dir >/dev/null 2>&1; then
  git -C "$REPO" pull --ff-only || warn "git pull failed (offline or local changes) — continuing with local files"
  ok "at $(git -C "$REPO" log -1 --format='%h %s' 2>/dev/null || echo '?')"
else
  warn "not a git checkout — using the files on disk"
fi

if [ "$MODE" = "full" ]; then
  log "Full refresh: install.sh --skip-tools"
  exec "$REPO/install.sh" --skip-tools
fi

log "2/4 sync changed code/config -> $VAJRA_HOME (venv, engine, tools untouched)"
[ -d "$VAJRA_HOME" ] || { echo "Vajra is not installed at $VAJRA_HOME — run ./install.sh first" >&2; exit 1; }
if command -v rsync >/dev/null 2>&1; then
  rsync -a --delete \
    --exclude '.git' --exclude 'venv' --exclude '__pycache__' --exclude '.pytest_cache' \
    --exclude 'vajra-writeup-corpus.tar.gz' --exclude '*.log' \
    "$REPO"/ "$VAJRA_HOME"/
else
  cp -a "$REPO"/. "$VAJRA_HOME"/
  rm -rf "$VAJRA_HOME/.git" "$VAJRA_HOME/venv"
fi
ok "files synced"

log "3/4 render placeholders + refresh OpenCode config"
"$PYTHON_BIN" - "$VAJRA_HOME" "$VAJRA_HOME" "$OPENCODE_DIR" "$HOME" <<'PY'
import sys
from pathlib import Path
root = Path(sys.argv[1]); vajra = sys.argv[2]; oc = sys.argv[3]; home = sys.argv[4]
exts = {".md", ".py", ".sh", ".txt", ".yaml", ".yml", ".toml", ".example", ".template", ".json"}
n = 0
for f in root.rglob("*"):
    if not f.is_file() or f.suffix.lower() not in exts:
        continue
    if f.name == "hackerone_public_reports.json" or f.stat().st_size > 2_000_000:
        continue
    if "venv" in f.parts or ".git" in f.parts:
        continue
    try:
        s = f.read_text()
    except Exception:
        continue
    t = s.replace("__VAJRA_HOME__", vajra).replace("__OPENCODE__", oc).replace("__HOME__", home)
    if t != s:
        f.write_text(t); n += 1
print(f"  rendered {n} files")
PY
# config update: agents/commands/packs are replaced; skills are overlaid so user-added skills survive
for item in agents commands bugskill-ai claude-bughunter; do
  if [ -d "$VAJRA_HOME/config/$item" ]; then
    rm -rf "$OPENCODE_DIR/$item"
    cp -a "$VAJRA_HOME/config/$item" "$OPENCODE_DIR/$item"
  fi
done
if [ -d "$VAJRA_HOME/config/skills" ]; then
  mkdir -p "$OPENCODE_DIR/skills"
  cp -a "$VAJRA_HOME/config/skills/." "$OPENCODE_DIR/skills/"
fi
cp "$VAJRA_HOME/config/opencode.json.template" "$OPENCODE_DIR/opencode.json"
[ -f "$OPENCODE_DIR/vajra.env" ] || { cp "$VAJRA_HOME/config/vajra.env.example" "$OPENCODE_DIR/vajra.env"; chmod 600 "$OPENCODE_DIR/vajra.env"; warn "created $OPENCODE_DIR/vajra.env (fill credentials)"; }
ok "OpenCode config refreshed (vajra.env preserved)"

log "4/4 done — version $(cat "$VAJRA_HOME/VERSION" 2>/dev/null || echo '?')"
echo "  - venv, engine, tools, corpus, credentials and workspace state were NOT touched"
echo "  - restart OpenCode to load updated prompts/config; run 'vajra doctor' to verify"
if [ "$MODE" = "fast-check" ]; then
  exec "$VAJRA_HOME/bin/vajra" doctor
fi
