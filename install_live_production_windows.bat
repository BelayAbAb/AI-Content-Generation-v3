@echo off
setlocal EnableExtensions EnableDelayedExpansion
cd /d "%~dp0"
title AI Film Studio - Live Production Installer

echo ============================================================
echo AI FILM STUDIO - BATTLE OF ADWA LIVE PRODUCTION INSTALLER
echo ============================================================
echo.
echo This installer prepares the project environment and the official
 echo Wan 2.2 and ACE-Step 1.5 integrations. It does not set approval flags
 echo or fabricate provider credentials.
echo.

where winget >nul 2>&1
if errorlevel 1 (
  echo ERROR: winget was not found. Install Microsoft App Installer first.
  pause
  exit /b 1
)

where git >nul 2>&1
if errorlevel 1 (
  echo Installing Git...
  winget install --id Git.Git -e --accept-package-agreements --accept-source-agreements
  if errorlevel 1 echo WARNING: Git installation reported an issue. Reopen this terminal after installation.
)

where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo Installing FFmpeg...
  winget install --id Gyan.FFmpeg -e --accept-package-agreements --accept-source-agreements
  if errorlevel 1 echo WARNING: FFmpeg installation reported an issue. Reopen this terminal after installation.
)

where py >nul 2>&1
if errorlevel 1 (
  echo Installing Python 3.10...
  winget install --id Python.Python.3.10 -e --accept-package-agreements --accept-source-agreements
  if errorlevel 1 (
    echo ERROR: Python installation failed. Install Python 3.10 and rerun.
    pause
    exit /b 1
  )
)

call :RefreshPath
py -3.10 --version >nul 2>&1
if errorlevel 1 (
  echo ERROR: Python 3.10 is not available to the Python launcher.
  echo Install Python 3.10, reopen this terminal, and rerun this installer.
  pause
  exit /b 1
)

where git >nul 2>&1
if errorlevel 1 (
  echo ERROR: Git is still unavailable. Reopen this terminal after installing Git.
  pause
  exit /b 1
)

where ffmpeg >nul 2>&1
if errorlevel 1 (
  echo ERROR: FFmpeg is still unavailable. Reopen this terminal after installing FFmpeg.
  pause
  exit /b 1
)

nvidia-smi >nul 2>&1
if errorlevel 1 (
  echo WARNING: NVIDIA driver/GPU was not detected.
  echo Install the NVIDIA driver for your RTX 4090 from:
  echo https://www.nvidia.com/Download/index.aspx
  echo Wan dependencies can be prepared, but GPU inference cannot be verified yet.
) else (
  echo NVIDIA GPU detected:
  nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
)

echo.
echo [1/3] Preparing Film Studio backend and environment...
py -3.10 tools\install_live_production.py --project-only
if errorlevel 1 (
  echo ERROR: Project environment setup failed.
  pause
  exit /b 1
)

echo.
echo [2/3] Install official Wan 2.2 and model weights?
echo This downloads model files (approximately 10+ GB) and installs a separate GPU environment.
choice /C YN /N /M "Install Wan 2.2 now? [Y/N]: "
if errorlevel 2 (
  echo Skipping Wan installation. You can rerun with INSTALL_WAN=1.
) else (
  py -3.10 tools\install_live_production.py --wan
  if errorlevel 1 echo WARNING: Wan installation was incomplete. See install_live_production.log.
)

echo.
echo [3/3] Install ACE-Step 1.5?
echo This clones ACE-Step and creates its own isolated environment.
choice /C YN /N /M "Install ACE-Step now? [Y/N]: "
if errorlevel 2 (
  echo Skipping ACE-Step installation. You can rerun with --ace.
) else (
  py -3.10 tools\install_live_production.py --ace
  if errorlevel 1 echo WARNING: ACE-Step installation was incomplete. See install_live_production.log.
)

echo.
echo ============================================================
echo INSTALLATION SUMMARY
echo ============================================================
py -3.10 tools\install_live_production.py --configure
if errorlevel 1 echo WARNING: Environment configuration needs attention.
if exist .env (
  echo .env exists. Add your Cloudflare and Gemini credentials.
)
echo.
echo NEXT STEPS:
echo 1. Edit .env and add CLOUDFLARE_ACCOUNT_ID, CLOUDFLARE_API_TOKEN, GEMINI_API_KEY.
echo 2. Review historical screenplay and complete human approval flags only after review.
echo 3. Start ACE-Step with start_live_providers_windows.bat.
echo 4. Test Cloudflare: py -3.10 pipeline\test_cloudflare.py --generate-test-image
echo 5. Validate: py -3.10 pipeline\run.py --validate-only
echo 6. Run production only after every provider and approval gate passes:
echo    py -3.10 pipeline\run.py --require-real-media --no-cache
echo 7. Run QA: py -3.10 pipeline\level2_qa.py
echo.
echo NOTE: Wan 2.2 and ACE-Step use separate environments. Do not run both GPU workloads simultaneously on a 24 GB GPU.
pause
exit /b 0

:RefreshPath
for /f "tokens=2,*" %%A in ('reg query "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Environment" /v Path 2^>nul') do set "SYS_PATH=%%B"
for /f "tokens=2,*" %%A in ('reg query "HKCU\Environment" /v Path 2^>nul') do set "USR_PATH=%%B"
if defined SYS_PATH set "PATH=%SYS_PATH%;%USR_PATH%"
exit /b 0
