@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.11+ from https://www.python.org/downloads/windows/
  pause
  exit /b 1
)
if not exist .venv (
  py -3.11 -m venv .venv
  if errorlevel 1 py -m venv .venv
)
call .venv\\Scripts\\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 goto error
python -m pip install -r requirements.txt
if errorlevel 1 goto error
if not exist .env copy .env.example .env >nul
if not exist workspace mkdir workspace
if not exist exports mkdir exports
echo Starting YT-Automator Studio at http://127.0.0.1:5050
echo Keep this window open while using the app.
python run.py
pause
exit /b 0
:error
echo Setup failed. Check Python 3.11+ and internet connection.
pause
exit /b 1
