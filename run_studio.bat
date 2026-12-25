@echo off
setlocal
cd /d "%~dp0"
where py >nul 2>nul
if %errorlevel%==0 (py -3.11 -m venv .venv) else (python -m venv .venv)
if not exist .venv\Scripts\python.exe (echo Install Python 3.11+ first.&pause&exit /b 1)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 goto error
pip install -r requirements.txt
if errorlevel 1 goto error
if not exist .env copy .env.example .env
echo Studio will start at http://127.0.0.1:5050
python run.py
goto end
:error
echo Setup failed. Check Python 3.11+ and internet.
pause
:end
