#!/usr/bin/env bash
# Vajra — uninstall (removes ~/.vajra, the vajra MCP config, CLI shim).
set -uo pipefail
VAJRA_HOME="${VAJRA_HOME:-$HOME/.vajra}"
OPENCODE_DIR="${OPENCODE_DIR:-$HOME/.config/opencode}"
echo "This removes: $VAJRA_HOME, the vajra MCP entry in $OPENCODE_DIR/opencode.json, $HOME/.local/bin/vajra"
echo "Your opencode config backup (opencode.vajra-backup.*.tar.gz) and ~/.config/opencode/vajra.env are kept."
read -r -p "Continue? [y/N] " ans; [ "$ans" = "y" ] || [ "$ans" = "Y" ] || { echo "aborted"; exit 0; }
rm -f "$HOME/.local/bin/vajra"
rm -rf "$VAJRA_HOME"
if [ -f "$OPENCODE_DIR/opencode.json" ]; then
  python3 - "$OPENCODE_DIR/opencode.json" <<'PY'
import json, sys
p=sys.argv[1]; d=json.load(open(p))
d.get('mcp',{}).get('servers',{}).pop('vajra', None)
json.dump(d, open(p,'w'), indent=2)
print("removed vajra MCP entry from", p)
PY
fi
echo "done. Re-run install.sh to reinstall."
