#!/bin/bash
cd "$(dirname "$0")" || exit 1
[ -x venv/bin/python ] || bash ./setup.sh || exit 1
exec venv/bin/python gui.py "$@"
