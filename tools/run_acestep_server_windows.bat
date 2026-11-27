@echo off
setlocal EnableExtensions
set "PROJECT_ROOT=%~dp0.."
set "ACE_HOME=%PROJECT_ROOT%\ACE-Step-1.5"
set "UV_EXE=%PROJECT_ROOT%\.venv\Scripts\uv.exe"
cd /d "%ACE_HOME%"
if errorlevel 1 (
  echo ERROR: ACE-Step repository folder not found: %ACE_HOME%
  exit /b 1
)
set "ACESTEP_API_HOST=127.0.0.1"
set "ACESTEP_API_PORT=8001"
if exist "%UV_EXE%" (
  "%UV_EXE%" run python -m acestep.api_server --api-key %ACE_KEY%
) else (
  uv run python -m acestep.api_server --api-key %ACE_KEY%
)
