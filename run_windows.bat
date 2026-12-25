@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Python Launcher not found. Install Python 3.11+ from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
if not exist .venv (
  echo Creating isolated Python environment...
  py -3.11 -m venv .venv
  if errorlevel 1 py -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check your internet connection and Python installation.
  pause
  exit /b 1
)
if not exist .env copy .env.example .env >nul
if not exist workspace mkdir workspace
if not exist outputs mkdir outputs
echo.
echo Starting YT-Automator Studio at http://127.0.0.1:5000
echo Keep this window open while using the app.
python run.py
pause
