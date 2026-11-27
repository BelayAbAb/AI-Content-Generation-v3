@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title AI Film Studio - Level 2 Professional

set "APP_DIR=%~dp0"
set "PY=%APP_DIR%.venv\Scripts\python.exe"
set "URL=http://127.0.0.1:8000"

if not exist "%APP_DIR%app\main.py" (
  echo ERROR: app\main.py not found. Extract the ZIP and run this BAT from the AI_Film_Studio_Professional folder.
  pause
  exit /b 1
)
if not exist "%APP_DIR%requirements.txt" (
  echo ERROR: requirements.txt not found.
  pause
  exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
  echo ERROR: Node.js is required to build the frontend. Install Node.js 20 LTS or later, then rerun this file.
  echo https://nodejs.org/
  pause
  exit /b 1
)

echo [1/5] Building production frontend...
cd /d "%APP_DIR%web"
call npm run build
if errorlevel 1 goto error
cd /d "%APP_DIR%"

if not exist "%PY%" (
  echo [2/5] Creating Python virtual environment...
  py -3.11 -m venv "%APP_DIR%.venv"
  if errorlevel 1 python -m venv "%APP_DIR%.venv"
  if errorlevel 1 goto error
)

echo [3/5] Installing backend dependencies...
"%PY%" -m pip install --upgrade pip
if errorlevel 1 goto error
"%PY%" -m pip install -r "%APP_DIR%requirements.txt"
if errorlevel 1 goto error

echo [4/5] Checking PostgreSQL and preparing database...
"%PY%" -m app.setup_database
if errorlevel 1 goto error
"%PY%" -m alembic upgrade head
if errorlevel 1 goto error
"%PY%" -m app.init_db
if errorlevel 1 goto error

echo [5/5] Starting AI Film Studio server...
start "AI Film Studio Server" /D "%APP_DIR%" "%ComSpec%" /k ""%PY%" -m uvicorn app.main:app --host 127.0.0.1 --port 8000"
echo Waiting for web application...
for /L %%i in (1,1,45) do (
  powershell -NoProfile -Command "try { $r=Invoke-WebRequest -UseBasicParsing '%URL%/api/v1/health' -TimeoutSec 2; if($r.StatusCode -eq 200){exit 0}else{exit 1} } catch { exit 1 }" >nul 2>nul
  if not errorlevel 1 goto open
  timeout /t 2 /nobreak >nul
)
echo Server did not respond. Check the AI Film Studio Server window for errors.
pause
exit /b 1

:open
start "" "%URL%"
echo.
echo AI Film Studio is running and has been opened in your default browser.
echo URL: %URL%
echo Keep the AI Film Studio Server window open while using the application.
echo.
pause
exit /b 0

:error
echo.
echo Startup failed. Review the error above.
echo Ensure PostgreSQL is installed, running, and configured in .env.
pause
exit /b 1
