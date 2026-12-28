#!/usr/bin/env bash
# Optional: semantic writeup search (FAISS + sentence-transformers) in the Vajra venv.
set -euo pipefail
VAJRA_HOME="${VAJRA_HOME:-$HOME/.vajra}"
"$VAJRA_HOME/venv/bin/pip" install faiss-cpu sentence-transformers torch --index-url https://download.pytorch.org/whl/cpu 2>/dev/null \
  || "$VAJRA_HOME/venv/bin/pip" install faiss-cpu sentence-transformers
echo "writeup-rag deps installed into $VAJRA_HOME/venv"
