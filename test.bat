@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe call setup.bat nopause
if not exist venv\Scripts\python.exe exit /b 1
echo ===== test_engine.py =====
venv\Scripts\python test_engine.py
echo ===== test_gui.py =====
set SDL_VIDEODRIVER=dummy
venv\Scripts\python test_gui.py
set SDL_VIDEODRIVER=
echo ===== test_stress.py (about 30 s) =====
venv\Scripts\python test_stress.py
echo.
echo Optional real-window test: venv\Scripts\python test_realwindow.py
pause
