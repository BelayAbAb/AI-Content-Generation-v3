@echo off
setlocal EnableExtensions
cd /d "%~dp0"
if not exist .env (
  echo ERROR: .env is missing. Run install_live_production_windows.bat first.
  pause
  exit /b 1
)
if not exist "ACE-Step-1.5" (
  echo ERROR: ACE-Step-1.5 is not installed. Run the installer and choose ACE-Step.
  pause
  exit /b 1
)
for /f "tokens=1,* delims==" %%A in ('findstr /B "ACE_STEP_API_KEY=" .env') do set "ACE_KEY=%%B"
if not defined ACE_KEY (
  echo ERROR: ACE_STEP_API_KEY is empty in .env.
  pause
  exit /b 1
)
echo Starting ACE-Step 1.5 API server in a separate window...
start "ACE-Step 1.5 API" /D "%~dp0" "%ComSpec%" /k ""%~dp0tools\run_acestep_server_windows.bat""
echo Waiting for ACE-Step API...
for /L %%i in (1,1,60) do (
  curl -fsS http://127.0.0.1:8001/health >nul 2>&1
  if not errorlevel 1 goto :ready
  timeout /t 2 /nobreak >nul
)
echo WARNING: ACE-Step did not respond on /health within 120 seconds.
echo Check the ACE-Step server window and its model setup.
pause
exit /b 1
:ready
echo ACE-Step API is responding at http://127.0.0.1:8001
pause
