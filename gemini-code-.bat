@echo off
setlocal EnableDelayedExpansion

set "PROJECT_DIR=F:\Desktop\Ten Acadamy\Final\AI_Film_Studio_Professional-Final"
set "REMOTE_URL=https://github.com/BelayAbAb/AI-Content-Generation-v3.git"
set "ENV_FILE=.env.example"
set "PUSH_SCRIPT_NAME=%~nx0"
set "COMMIT_MSG=Add AI_Film_Studio_Professional-Final smaller project files"
set "BRANCH=main"

:: Maximum allowed file size in bytes (default: 50 MB = 52428800 bytes)
:: Change to 104857600 for 100 MB, or 10485760 for 10 MB
set "MAX_BYTES=52428800"

:: Optional semicolon-separated list of extra files/patterns to exclude
:: Example: set "EXTRA_EXCLUDE=*.pth;*.safetensors;*.ckpt;*.bin;*.mp4"
set "EXTRA_EXCLUDE=*.pth;*.safetensors;*.ckpt;*.bin;*.onnx;*.pt"

echo ==================================================
echo   Push Smaller Files Only to GitHub
echo   Source: %PROJECT_DIR%
echo   Max File Size: %MAX_BYTES% bytes (~50 MB)
echo ==================================================
echo.

where git >nul 2>nul
if %errorlevel% neq 0 (
    if exist "%ProgramFiles%\Git\cmd\git.exe" (
        set "PATH=%ProgramFiles%\Git\cmd;%PATH%"
    ) else if exist "%ProgramFiles(x86)%\Git\cmd\git.exe" (
        set "PATH=%ProgramFiles(x86)%\Git\cmd;%PATH%"
    ) else if exist "%LocalAppData%\Programs\Git\cmd\git.exe" (
        set "PATH=%LocalAppData%\Programs\Git\cmd;%PATH%"
    )
)

where git >nul 2>nul
if %errorlevel% neq 0 (
    echo [ERROR] Git was not found. Please install Git for Windows and try again.
    pause
    exit /b 1
)

cd /d "%PROJECT_DIR%"
if %errorlevel% neq 0 (
    echo [ERROR] Could not find project directory: "%PROJECT_DIR%"
    pause
    exit /b 1
)

:: Ensure this .bat script is saved inside PROJECT_DIR so it gets pushed too
if not exist "%PROJECT_DIR%\%PUSH_SCRIPT_NAME%" (
    if exist "%~f0" (
        echo [INFO] Copying %PUSH_SCRIPT_NAME% into project folder...
        copy /y "%~f0" "%PROJECT_DIR%\%PUSH_SCRIPT_NAME%" >nul
    )
)

:: Remove stale index.lock if no git.exe process is running
if exist ".git\index.lock" (
    tasklist /FI "IMAGENAME eq git.exe" 2>nul | find /I "git.exe" >nul
    if %errorlevel% neq 0 (
        echo [INFO] Removing stale .git\index.lock ...
        del /f /q ".git\index.lock"
    ) else (
        echo [ERROR] Another git.exe process is running. Close it and rerun.
        pause
        exit /b 1
    )
)

git config user.name >nul 2>nul
if %errorlevel% neq 0 git config --global user.name "BelayAbAb"

git config user.email >nul 2>nul
if %errorlevel% neq 0 git config --global user.email "BelayAbAb@users.noreply.github.com"

if not exist ".git" (
    git init -b %BRANCH%
) else (
    git branch -M %BRANCH%
)

git remote get-url origin >nul 2>nul
if %errorlevel% equ 0 (
    git remote set-url origin "%REMOTE_URL%"
) else (
    git remote add origin "%REMOTE_URL%"
)

:: Fetch remote main and reset soft to origin/main so old blocked commits are squashed cleanly
echo [INFO] Fetching remote %BRANCH% ...
git fetch origin %BRANCH%
if %errorlevel% equ 0 (
    git rev-parse --verify "origin/%BRANCH%" >nul 2>nul
    if %errorlevel% equ 0 (
        git rev-parse --verify HEAD >nul 2>nul
        if %errorlevel% equ 0 (
            git merge origin/%BRANCH% --allow-unrelated-histories --no-edit >nul 2>nul
            git reset --soft "origin/%BRANCH%"
        ) else (
            git checkout -B %BRANCH% "origin/%BRANCH%"
        )
    )
)

:: Sanitize lines 8 and 48 of .env.example (and any real .env file) to avoid GH013 secret blocks
if exist "%ENV_FILE%" (
    set "ENV_PS=%TEMP%\sanitize_env_%RANDOM%.ps1"
    > "!ENV_PS!" (
        echo $p = Join-Path (Get-Location) '%ENV_FILE%'
        echo $lines = Get-Content -Path $p
        echo if ($lines.Count -ge 8^) {
        echo     if ($lines[7] -match '^\s*([^=\s#]+)\s*='^) { $lines[7] = ($matches[1] + '=your_cloudflare_api_key_here'^) }
        echo     else { $lines[7] = 'your_cloudflare_api_key_here' }
        echo }
        echo if ($lines.Count -ge 48^) {
        echo     if ($lines[47] -match '^\s*([^=\s#]+)\s*='^) { $lines[47] = ($matches[1] + '=your_gcp_api_key_here'^) }
        echo     else { $lines[47] = 'your_gcp_api_key_here' }
        echo }
        echo Set-Content -Path $p -Value $lines
    )
    echo [INFO] Sanitizing lines 8 and 48 in %ENV_FILE% ...
    powershell -NoProfile -ExecutionPolicy Bypass -File "!ENV_PS!"
    if exist "!ENV_PS!" del /f /q "!ENV_PS!" >nul 2>nul
)

:: Exclude large weight/checkpoint extensions and any custom patterns in EXTRA_EXCLUDE
if not exist ".gitignore" type nul > ".gitignore"
for %%P in (.env .env.local .env.*.local) do (
    findstr /x /c:"%%P" ".gitignore" >nul 2>nul
    if !errorlevel! neq 0 echo %%P>>".gitignore"
    git rm --cached -f "%%P" >nul 2>nul
)

if defined EXTRA_EXCLUDE (
    echo [INFO] Applying model/binary exclusions ...
    for %%E in ("%EXTRA_EXCLUDE:;=" "%") do (
        set "EX_ITEM=%%~E"
        set "EX_ITEM=!EX_ITEM:\=/!"
        if not "!EX_ITEM!"=="" (
            findstr /x /c:"!EX_ITEM!" ".gitignore" >nul 2>nul
            if !errorlevel! neq 0 echo !EX_ITEM!>>".gitignore"
            git ls-files "!EX_ITEM!" >nul 2>nul
            if !errorlevel! equ 0 git rm --cached -r -f "!EX_ITEM!" >nul 2>nul
        )
    )
)

:: Exclude every file exceeding MAX_BYTES (50 MB) via a temporary .ps1 script
set "LARGE_PS=%TEMP%\skip_large_%RANDOM%.ps1"
> "%LARGE_PS%" (
    echo Get-ChildItem -Recurse -File -Force ^|
    echo     Where-Object { $_.FullName -notmatch '\\\.git\\' -and $_.Length -gt %MAX_BYTES% } ^|
    echo     ForEach-Object { Resolve-Path -Relative $_.FullName }
)

echo [INFO] Scanning for files larger than %MAX_BYTES% bytes ...
for /f "delims=" %%F in ('powershell -NoProfile -ExecutionPolicy Bypass -File "%LARGE_PS%"') do (
    set "REL_PATH=%%F"
    set "REL_PATH=!REL_PATH:.\=!"
    set "REL_PATH=!REL_PATH:\=/!"
    echo [WARN] Skipping large file: !REL_PATH!
    findstr /x /c:"!REL_PATH!" ".gitignore" >nul 2>nul
    if !errorlevel! neq 0 echo !REL_PATH!>>".gitignore"
    git ls-files --error-unmatch "!REL_PATH!" >nul 2>nul
    if !errorlevel! equ 0 git rm --cached -f "!REL_PATH!" >nul 2>nul
)
if exist "%LARGE_PS%" del /f /q "%LARGE_PS%" >nul 2>nul

:: Stage all remaining small files and commit cleanly
git add .
if %errorlevel% neq 0 (
    echo [ERROR] git add failed.
    pause
    exit /b 1
)

git diff --cached --quiet
if %errorlevel% neq 0 (
    git commit -m "%COMMIT_MSG%"
) else (
    echo [INFO] No new small-file changes to commit.
)

echo.
echo [INFO] Pushing small files to %REMOTE_URL% on branch %BRANCH% ...
git push -u origin %BRANCH%

echo.
echo ==================================================
echo   Process finished!
echo ==================================================
pause