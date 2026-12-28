#!/usr/bin/env bash
# =============================================================================
# Vajra — install camofox-browser (stealth browser server on :9377)
#
# Installs the npm package into ~/tools/camofox-browser (override CAMOFOX_DIR),
# downloads the Camoufox engine (~/.cache/camoufox), and wires camofox_ctl.sh.
# Needs Node.js >= 22.  ~10 minutes on first run (engine download).
# =============================================================================
set -euo pipefail
CAMOFOX_DIR="${CAMOFOX_DIR:-$HOME/tools/camofox-browser}"

command -v node >/dev/null || { echo "node not found (need Node.js >=22)" >&2; exit 1; }
NODE_MAJOR="$(node -p 'process.versions.node.split(".")[0]')"
[ "$NODE_MAJOR" -ge 22 ] || { echo "Node.js >=22 required (have $(node --version))" >&2; exit 1; }

if [ -f "$CAMOFOX_DIR/dist/src/server.js" ] && [ -d "$HOME/.cache/camoufox" ]; then
  echo "camofox already installed at $CAMOFOX_DIR"
  exit 0
fi

mkdir -p "$CAMOFOX_DIR"
cd "$CAMOFOX_DIR"
if [ ! -f package.json ]; then
  echo "Fetching camofox-browser from npm..."
  npm pack camofox-browser --silent >/dev/null
  tar -xzf camofox-browser-*.tgz
  mv package/* . && rmdir package && rm -f camofox-browser-*.tgz
fi
echo "Installing node deps + Camoufox engine (this downloads ~hundreds of MB)..."
npm install --omit=dev

echo
echo "camofox installed. Control it with: $VAJRA_HOME/framework/tools/camofox_ctl.sh start|stop|status"
echo "Server: http://localhost:9377/health"
