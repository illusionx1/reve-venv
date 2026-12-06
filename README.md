# Reve's Puzzle - Virtual Environment Setup (no Docker)

A virtual environment ("venv") is a private folder with its own Python packages, so Pygame is
installed for this game only and nothing else on your PC is touched.

## Quick start (Windows)

1. Install **Python 3.9 or newer** from https://www.python.org/downloads/
   (on the first installer screen tick **"Add python.exe to PATH"**).
2. Unzip this folder.
3. Double-click **`run.bat`**.

The first run creates the `venv` folder and installs Pygame (about 1 minute, needs internet).
After that, `run.bat` starts the game immediately.

Start with a different number of disks (3 to 8) from a terminal: `run.bat 6`

## Quick start (macOS / Linux)

    bash run.sh            (or: bash run.sh 6   for 6 disks)

If it says `venv failed` on Ubuntu/Debian: `sudo apt install python3-venv`.

## Doing it by hand (same thing, step by step)

Windows (Command Prompt or PowerShell, inside this folder):

    py -3 -m venv venv
    venv\Scripts\activate
    pip install -r requirements.txt
    python gui.py
    deactivate

PowerShell may block `activate`; run `Set-ExecutionPolicy -Scope Process RemoteSigned` first, or
skip activating and call `venv\Scripts\python gui.py` directly.

macOS / Linux:

    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
    python gui.py
    deactivate

## Tests

`test.bat` (or `bash test.sh`) runs the engine, GUI (headless) and stress tests (about 30 seconds).
For the real-window test: `venv\Scripts\python test_realwindow.py` (a window opens briefly).

## Files

| File | Purpose |
|---|---|
| `setup.bat` / `setup.sh` | Creates `venv` and installs Pygame |
| `run.bat` / `run.sh` | Runs the game (creates the venv first if needed) |
| `test.bat` / `test.sh` | Runs the tests inside the venv |
| `gui.py`, `engine.py`, `alg1_decrease_conquer.py`, `alg2_bfs.py` | The game |
| `test_*.py` | Tests |
| `requirements.txt` | `pygame>=2.5` |

## Controls

Drag a top disk (or click a peg, then the target). `U` undo, `R` reset, `Up`/`Down` disks 3-8,
`H` hint, `1` / `2` watch Alg 1 / Alg 2, `Space` pause, `Right` step, `C` compare screen, `Esc` quit.

## Troubleshooting

| Problem | Fix |
|---|---|
| "Python was not found" | Reinstall Python and tick "Add python.exe to PATH" (or use the `py` launcher) |
| Microsoft Store opens when you type `python` | Install Python from python.org; turn off the Store "python.exe" alias in Settings > Apps > App execution aliases |
| pygame fails to install (very new Python) | `setup.bat` automatically tries `pygame-ce`; or install Python 3.12 |
| Want a clean start | Delete the `venv` folder and run `run.bat` again |
| Moving the folder to another PC | Do not copy `venv`; delete it and run `run.bat` on the new PC (a venv only works on the machine that created it) |
