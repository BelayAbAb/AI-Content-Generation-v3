@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo ERROR: Project environment missing. Run install_live_production_windows.bat.
  pause
  exit /b 1
)
.venv\Scripts\python.exe pipeline\run.py --require-real-media --no-cache
if errorlevel 1 (
  echo.
  echo LIVE PRODUCTION FAILED. Review provider configuration, approvals and runs.jsonl.
  pause
  exit /b 1
)
echo.
echo Pipeline completed. Run the strict QA check next:
echo .venv\Scripts\python.exe pipeline\level2_qa.py
pause
