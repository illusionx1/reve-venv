@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe call setup.bat nopause
if not exist venv\Scripts\python.exe exit /b 1
venv\Scripts\python gui.py %1
if errorlevel 1 pause
