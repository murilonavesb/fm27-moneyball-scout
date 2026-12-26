#!/usr/bin/env bash
# Double-click to open Moneyball Scout. The first run sets everything up inside this folder.
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ] || ! .venv/bin/python -c "import fmsave, PIL" >/dev/null 2>&1; then
  PYTHON_BIN=""
  for bin in python3.14 python3.13 python3.12 python3; do
    if command -v "$bin" >/dev/null 2>&1 && "$bin" -c 'import sys; raise SystemExit(sys.version_info < (3, 12))'; then
      PYTHON_BIN="$(command -v "$bin")"
      break
    fi
  done
  if [ -z "$PYTHON_BIN" ]; then
    echo "Moneyball Scout needs Python 3.12 or later. Install it from https://www.python.org/downloads/ or run: brew install python"
    exit 1
  fi
  echo "First run: setting up (about a minute)..."
  "$PYTHON_BIN" -m venv .venv
  .venv/bin/python -m pip install --quiet --upgrade pip
  .venv/bin/python -m pip install --quiet -e .
fi

if [ "${1:-}" = "--setup" ]; then
  echo "Setup complete. Run ./start.command to open the app."
  exit 0
fi
exec ./scouting/Launch_Scout.command
