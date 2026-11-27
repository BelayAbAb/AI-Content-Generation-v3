@echo off
cd /d "%~dp0"
echo ===========================================
echo AI Film Studio - PostgreSQL deployment
echo PostgreSQL host port: 5433
echo ===========================================
where docker >nul 2>nul
if errorlevel 1 (
  echo ERROR: Docker Desktop is not installed or not in PATH.
  echo Install and start Docker Desktop, then run this file again.
  echo Alternatively install PostgreSQL and create database/user as shown in docs/POSTGRESQL_SETUP.md.
  pause
  exit /b 1
)
docker info >nul 2>nul
if errorlevel 1 (
  echo ERROR: Docker Desktop engine is not running. Start Docker Desktop first.
  pause
  exit /b 1
)
if not exist .env copy .env.example .env
docker compose up --build
pause
