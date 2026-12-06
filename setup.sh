#!/bin/bash
cd "$(dirname "$0")" || exit 1
echo "=== Reve's Puzzle: creating virtual environment ==="
PY=$(command -v python3 || command -v python) || { echo "Python 3.9+ not found. Install it from https://www.python.org/downloads/"; exit 1; }
"$PY" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)' || { echo "Python 3.9 or newer is required."; exit 1; }
[ -x venv/bin/python ] || "$PY" -m venv venv || { echo "venv failed (on Debian/Ubuntu: sudo apt install python3-venv)"; exit 1; }
venv/bin/python -m pip install --upgrade pip >/dev/null 2>&1
venv/bin/python -m pip install -r requirements.txt || venv/bin/python -m pip install pygame-ce || exit 1
echo; echo "Setup complete. Start the game with: bash run.sh"
