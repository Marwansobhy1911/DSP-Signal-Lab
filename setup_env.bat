@echo off
setlocal
title Setup Local DSP Environment
cd /d "%~dp0"

echo ===================================================
echo     Setting up Local Isolated Python Environment
echo ===================================================

echo [1/3] Checking / Creating virtual environment in .venv...
if not exist ".venv\Scripts\python.exe" (
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Could not create .venv. Please make sure Python is installed.
        pause
        exit /b 1
    )
)

echo [2/3] Upgrading pip inside local .venv...
.venv\Scripts\python.exe -m pip install --upgrade pip

echo [3/3] Installing dependencies from requirements.txt into local .venv...
if exist "requirements.txt" (
    .venv\Scripts\python.exe -m pip install -r requirements.txt
)

echo.
echo ===================================================
echo [SUCCESS] Local environment is fully ready!
echo Location: %~dp0.venv
echo All libraries are kept inside the project folder.
echo ===================================================
echo.
pause
