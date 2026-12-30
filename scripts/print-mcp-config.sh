#!/usr/bin/env bash
# Print the MCP server config for any MCP-capable coding agent.
#   scripts/print-mcp-config.sh            # generic JSON (mcpServers)
#   scripts/print-mcp-config.sh claude     # claude mcp add command
#   scripts/print-mcp-config.sh codex      # codex mcp add command
#   scripts/print-mcp-config.sh cursor     # .cursor/mcp.json
set -euo pipefail
VAJRA_HOME="${VAJRA_HOME:-$HOME/.vajra}"
PY="$VAJRA_HOME/venv/bin/python"
SRV="$VAJRA_HOME/mcp/vajra/server.py"
[ -x "$PY" ] || PY="$(command -v python3 || echo python3)"
case "${1:-json}" in
  claude) echo "claude mcp add --scope user vajra -- $PY $SRV" ;;
  codex)  echo "codex mcp add vajra -- $PY $SRV" ;;
  json|cursor|*)
    cat <<JSON
{
  "mcpServers": {
    "vajra": {
      "command": "$PY",
      "args": ["$SRV"],
      "env": { "VAJRA_ENV_FILE": "$HOME/.config/opencode/vajra.env" }
    }
  }
}
JSON
    ;;
esac
