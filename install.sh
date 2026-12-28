#!/usr/bin/env bash
# =============================================================================
# Vajra — one-command installer
#
#   ./install.sh                 # full install (config + venv + engine + tools)
#   ./install.sh --skip-tools    # skip external security-tool installation
#   ./install.sh --with-camofox  # also install the stealth browser (heavy)
#   ./install.sh --no-backup     # do not back up the existing opencode config
#
# Env overrides:
#   VAJRA_HOME     framework/install root          (default ~/.vajra)
#   OPENCODE_DIR   opencode config directory       (default ~/.config/opencode)
#   PYTHON_BIN     python used to create the venv  (default /usr/bin/python3)
# =============================================================================
set -uo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VAJRA_HOME="${VAJRA_HOME:-$HOME/.vajra}"
OPENCODE_DIR="${OPENCODE_DIR:-$HOME/.config/opencode}"
PYTHON_BIN="${PYTHON_BIN:-$(command -v /usr/bin/python3 || command -v python3 || true)}"
WITH_TOOLS=1
WITH_CAMOFOX=0
DO_BACKUP=1

for a in "$@"; do
  case "$a" in
    --skip-tools) WITH_TOOLS=0 ;;
    --with-camofox) WITH_CAMOFOX=1 ;;
    --no-backup) DO_BACKUP=0 ;;
    -h|--help) sed -n '2,20p' "$0"; exit 0 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done

log(){ printf '\n\033[1;36m== %s\033[0m\n' "$*"; }
ok(){  printf '  \033[1;32m✓\033[0m %s\n' "$*"; }
warn(){ printf '  \033[1;33m!\033[0m %s\n' "$*"; }
die(){ printf '\033[1;31m✗ %s\033[0m\n' "$*" >&2; exit 1; }

[ -n "$PYTHON_BIN" ] && [ -x "$PYTHON_BIN" ] || die "python3 not found"
command -v curl >/dev/null || warn "curl not found — engine health checks will be skipped"

echo "=================================================================="
echo " Vajra installer"
echo "   repo       : $REPO_DIR"
echo "   VAJRA_HOME : $VAJRA_HOME"
echo "   opencode   : $OPENCODE_DIR"
echo "   python     : $PYTHON_BIN"
echo "   tools      : $([ $WITH_TOOLS -eq 1 ] && echo yes || echo no)"
echo "   camofox    : $([ $WITH_CAMOFOX -eq 1 ] && echo yes || echo no)"
echo "=================================================================="

# ---------------------------------------------------------------------------
# 1. Back up existing opencode config
# ---------------------------------------------------------------------------
if [ "$DO_BACKUP" -eq 1 ] && [ -d "$OPENCODE_DIR" ] && [ -n "$(ls -A "$OPENCODE_DIR" 2>/dev/null)" ]; then
  BK="$OPENCODE_DIR.vajra-backup.$(date +%s).tar.gz"
  tar czf "$BK" -C "$(dirname "$OPENCODE_DIR")" "$(basename "$OPENCODE_DIR")" 2>/dev/null && ok "backup: $BK" || warn "backup failed (continuing)"
fi

# ---------------------------------------------------------------------------
# 2. Copy the repo into VAJRA_HOME and render portability placeholders
# ---------------------------------------------------------------------------
log "1/7  Install framework into $VAJRA_HOME"
mkdir -p "$VAJRA_HOME"
if [ "$REPO_DIR" != "$VAJRA_HOME" ]; then
  cp -a "$REPO_DIR"/. "$VAJRA_HOME"/
  rm -rf "$VAJRA_HOME/.git" "$VAJRA_HOME/venv"
fi
ok "copied repo -> $VAJRA_HOME"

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
ok "placeholders rendered"

# ---------------------------------------------------------------------------
# 3. Install opencode config (agents / commands / skills / packs)
# ---------------------------------------------------------------------------
log "2/7  Install opencode config -> $OPENCODE_DIR"
mkdir -p "$OPENCODE_DIR"
for item in agents commands bugskill-ai claude-bughunter; do
  if [ -d "$VAJRA_HOME/config/$item" ]; then
    rm -rf "$OPENCODE_DIR/$item"
    cp -a "$VAJRA_HOME/config/$item" "$OPENCODE_DIR/$item"
  fi
done
# skills: overlay so user-added skills (e.g. private ones) survive reinstalls
if [ -d "$VAJRA_HOME/config/skills" ]; then
  mkdir -p "$OPENCODE_DIR/skills"
  cp -a "$VAJRA_HOME/config/skills/." "$OPENCODE_DIR/skills/"
fi
cp "$VAJRA_HOME/config/opencode.json.template" "$OPENCODE_DIR/opencode.json"
ok "agents: $(ls "$OPENCODE_DIR/agents"/*.md 2>/dev/null | wc -l) | commands: $(ls "$OPENCODE_DIR/commands"/*.md 2>/dev/null | wc -l) | skills: $(ls -d "$OPENCODE_DIR"/skills/*/ 2>/dev/null | wc -l)"

# credentials: preserve existing pentest.env, otherwise create the template
if [ -f "$OPENCODE_DIR/vajra.env" ]; then
  ok "credentials: $OPENCODE_DIR/vajra.env (existing)"
elif [ -f "$OPENCODE_DIR/pentest.env" ]; then
  cp "$OPENCODE_DIR/pentest.env" "$OPENCODE_DIR/vajra.env"
  chmod 600 "$OPENCODE_DIR/vajra.env"
  ok "credentials: migrated pentest.env -> vajra.env"
else
  cp "$VAJRA_HOME/config/vajra.env.example" "$OPENCODE_DIR/vajra.env"
  chmod 600 "$OPENCODE_DIR/vajra.env"
  warn "credentials: created $OPENCODE_DIR/vajra.env — fill in your platform tokens"
fi

# ---------------------------------------------------------------------------
# 4. Python venv (unified MCP server + engine)
# ---------------------------------------------------------------------------
log "3/7  Python venv -> $VAJRA_HOME/venv"
if [ ! -x "$VAJRA_HOME/venv/bin/python" ]; then
  "$PYTHON_BIN" -m venv "$VAJRA_HOME/venv" || die "venv creation failed"
fi
"$VAJRA_HOME/venv/bin/pip" install --quiet --upgrade pip >/dev/null 2>&1 || true
"$VAJRA_HOME/venv/bin/pip" install --quiet -r "$VAJRA_HOME/mcp/requirements.txt" \
  && ok "venv deps installed (mcp, flask, requests, psutil, bs4, aiohttp)" \
  || warn "some venv deps failed — rerun: $VAJRA_HOME/venv/bin/pip install -r $VAJRA_HOME/mcp/requirements.txt"

# ---------------------------------------------------------------------------
# 5. Engine (HexStrike-compatible execution API on :8888)
# ---------------------------------------------------------------------------
log "4/7  Engine (HexStrike-compatible API, :8888)"
if curl -sf -m 3 http://127.0.0.1:8888/health >/dev/null 2>&1; then
  ok "engine already running on :8888"
else
  mkdir -p "$HOME/.config/systemd/user"
  cat > "$HOME/.config/systemd/user/vajra-engine.service" <<EOF
[Unit]
Description=Vajra engine (HexStrike-compatible API server)
After=network.target
[Service]
Type=simple
WorkingDirectory=$VAJRA_HOME/mcp/hexstrike
ExecStart=$VAJRA_HOME/venv/bin/python $VAJRA_HOME/mcp/hexstrike/hexstrike_server.py --port 8888
Restart=on-failure
[Install]
WantedBy=default.target
EOF
  started=0
  if command -v systemctl >/dev/null 2>&1; then
    systemctl --user daemon-reload 2>/dev/null || true
    if systemctl --user enable --now vajra-engine.service >/dev/null 2>&1; then started=1; ok "engine started (systemd --user: vajra-engine.service)"; fi
  fi
  if [ "$started" -eq 0 ]; then
    ( cd "$VAJRA_HOME/mcp/hexstrike" && nohup "$VAJRA_HOME/venv/bin/python" hexstrike_server.py --port 8888 >"$VAJRA_HOME/engine.log" 2>&1 & )
    sleep 3
    ok "engine started (nohup, log: $VAJRA_HOME/engine.log)"
  fi
fi

# ---------------------------------------------------------------------------
# 6. External security tools (optional, user-space) + camofox
# ---------------------------------------------------------------------------
if [ "$WITH_TOOLS" -eq 1 ]; then
  log "5/7  External security tools (pipx / go / GitHub releases)"
  bash "$VAJRA_HOME/scripts/install-tools.sh" || warn "tool installer reported errors — see output above"
else
  log "5/7  Skipping external tools (--skip-tools). Run: bash $VAJRA_HOME/scripts/install-tools.sh"
fi

if [ "$WITH_CAMOFOX" -eq 1 ]; then
  log "6/7  camofox-browser (stealth browser)"
  bash "$VAJRA_HOME/scripts/install-camofox.sh" || warn "camofox install failed"
else
  log "6/7  Skipping camofox (use --with-camofox or scripts/install-camofox.sh)"
fi

# ---------------------------------------------------------------------------
# 7. CLI shim + doctor
# ---------------------------------------------------------------------------
log "7/7  CLI + verification"
mkdir -p "$HOME/.local/bin"
ln -sfn "$VAJRA_HOME/bin/vajra" "$HOME/.local/bin/vajra"
ok "CLI: $HOME/.local/bin/vajra (ensure $HOME/.local/bin is on PATH)"

if [ -x "$VAJRA_HOME/venv/bin/python" ]; then
  "$VAJRA_HOME/bin/vajra" doctor || warn "doctor reported issues — inspect above"
fi

echo
echo "Vajra installed. Open a new opencode session (the MCP server is named 'vajra')."
echo "  vajra doctor | vajra graph | vajra plan | vajra gate | vajra route"
echo "  Writeup corpus (plug&play):  bash $VAJRA_HOME/scripts/install-writeup-corpus.sh"
echo "  Optional tools list:         $VAJRA_HOME/docs/OPTIONAL-TOOLS.md"
