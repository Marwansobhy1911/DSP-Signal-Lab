@echo off
setlocal
title Install Library in Project Environment
cd /d "%~dp0"

echo ===================================================
echo     Install Library into Project Folder (.venv)
echo ===================================================

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Creating local environment first...
    python -m venv .venv
)

set "PKG_NAME=%~1"
if "%PKG_NAME%"=="" (
    set /p "PKG_NAME=Enter library name to install (e.g. scipy): "
)

if "%PKG_NAME%"=="" (
    echo No library specified. Exiting.
    pause
    exit /b 0
)

echo [INFO] Installing '%PKG_NAME%' into local project folder (.venv)...
.venv\Scripts\python.exe -m pip install %PKG_NAME%

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to install %PKG_NAME%.
    pause
    exit /b 1
)

echo [INFO] Updating requirements.txt...
.venv\Scripts\python.exe -c "import subprocess, pathlib; out = subprocess.check_output(['.venv/Scripts/python.exe', '-m', 'pip', 'freeze'], text=True); pathlib.Path('requirements.txt').write_text(out, encoding='utf-8')"

echo.
echo ===================================================
echo [SUCCESS] '%PKG_NAME%' installed inside project!
echo Path: %~dp0.venv\Lib\site-packages
echo requirements.txt has been updated automatically.
echo ===================================================
echo.
pause
