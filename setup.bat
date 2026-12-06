@echo off
cd /d "%~dp0"
echo === Reve's Puzzle: creating virtual environment ===

set PY=
where py >nul 2>&1 && set PY=py -3
if not defined PY where python >nul 2>&1 && set PY=python
if not defined PY goto nopython

%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 9) else 1)" >nul 2>&1
if errorlevel 1 goto nopython

if exist venv\Scripts\python.exe goto haveenv
echo Creating venv...
%PY% -m venv venv
if errorlevel 1 goto failed
:haveenv

echo Installing Pygame into the venv...
venv\Scripts\python -m pip install --upgrade pip >nul 2>&1
venv\Scripts\python -m pip install -r requirements.txt
if errorlevel 1 (
  echo pygame did not install, trying pygame-ce ^(a drop-in replacement^)...
  venv\Scripts\python -m pip install pygame-ce
  if errorlevel 1 goto failed
)
echo.
echo Setup complete. Start the game with run.bat
if not "%1"=="nopause" pause
exit /b 0

:nopython
echo Python 3.9 or newer was not found.
echo Install it from https://www.python.org/downloads/ and tick "Add python.exe to PATH", then run this again.
pause
exit /b 1

:failed
echo.
echo Setup failed. Scroll up for the error message.
pause
exit /b 1
