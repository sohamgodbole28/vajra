#!/usr/bin/env bash
# Vajra — quick verification (delegates to `vajra doctor`).
set -euo pipefail
VAJRA_HOME="${VAJRA_HOME:-$HOME/.vajra}"
if [ -x "$VAJRA_HOME/venv/bin/python" ]; then
  exec "$VAJRA_HOME/venv/bin/python" "$VAJRA_HOME/bin/doctor.py"
fi
exec python3 "$VAJRA_HOME/bin/doctor.py"
