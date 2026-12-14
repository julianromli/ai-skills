#!/usr/bin/env bash
# Creates the Python venv the scorer runs in (outside the skill folder, safe to delete) and checks agent-browser.
# Works on macOS and Linux: needs python3 and, for the capture step, agent-browser (npm i -g agent-browser && agent-browser install).
# Usage: bash setup.sh   -> prints the python path to use
set -e
VENV="${COLOR_AUDIT_VENV:-$HOME/.cache/color-audit/venv}"
if [ ! -x "$VENV/bin/python" ]; then
  mkdir -p "$(dirname "$VENV")"
  python3 -m venv "$VENV" >&2
fi
if ! "$VENV/bin/python" -c "import numpy, PIL" 2>/dev/null; then
  "$VENV/bin/python" -m pip install --quiet numpy pillow >&2
fi
if ! command -v agent-browser >/dev/null 2>&1; then
  echo "color-audit: agent-browser not found. Install it once: npm i -g agent-browser && agent-browser install   (Linux: agent-browser install --with-deps)" >&2
fi
echo "$VENV/bin/python"
