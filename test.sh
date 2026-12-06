#!/bin/bash
cd "$(dirname "$0")" || exit 1
[ -x venv/bin/python ] || bash ./setup.sh || exit 1
echo "===== test_engine.py =====";  venv/bin/python test_engine.py || exit 1
echo "===== test_gui.py =====";     SDL_VIDEODRIVER=dummy venv/bin/python test_gui.py || exit 1
echo "===== test_stress.py (about 30 s) ====="; venv/bin/python test_stress.py || exit 1
echo; echo "ALL PASSED. Optional real-window test: venv/bin/python test_realwindow.py"
