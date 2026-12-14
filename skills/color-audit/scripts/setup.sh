#!/usr/bin/env bash
# Creates the venv color-audit runs in (outside the skill folder, safe to delete) and checks Chrome.
# Usage: bash setup.sh   -> prints the python path to use
set -e
VENV="${COLOR_AUDIT_VENV:-$HOME/.cache/color-audit/venv}"
if [ ! -x "$VENV/bin/python" ]; then
  mkdir -p "$(dirname "$VENV")"
  python3 -m venv --system-site-packages "$VENV"
fi
if ! "$VENV/bin/python" -c "import playwright, numpy, PIL" 2>/dev/null; then
  "$VENV/bin/pip" install --quiet playwright numpy pillow
fi
if [ ! -x /usr/bin/google-chrome ] && [ ! -x /usr/bin/chromium ] && [ ! -x /usr/bin/chromium-browser ]; then
  "$VENV/bin/python" -m playwright install chromium   # audit_screen.py falls back to Playwright's bundled Chromium
fi
echo "$VENV/bin/python"
