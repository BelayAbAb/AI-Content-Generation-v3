@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>nul || (echo Python 3.11+ is required.& pause & exit /b 1)
where ffmpeg >nul 2>nul || (echo FFmpeg is not on PATH. Install FFmpeg and reopen this window.& pause & exit /b 1)
if not exist .venv (python -m venv .venv)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if not exist .env copy .env.example .env
python pipeline\run.py
if errorlevel 1 (echo Pipeline failed. Review runs.jsonl and FAILURES.md.) else (echo Pipeline completed. Review outputs before release.)
pause
