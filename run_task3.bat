@echo off
setlocal
title DSP Signal Lab - Task 3 Standalone (Quantization)
cd /d "%~dp0"

echo ===================================================
echo     Starting Task 3 Standalone Application
echo ===================================================

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Local environment not found. Initializing .venv...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Failed to create virtual environment. Ensure Python is installed on this PC.
        pause
        exit /b 1
    )
    if exist "requirements.txt" (
        echo [INFO] Installing project libraries from requirements.txt...
        .venv\Scripts\python.exe -m pip install -r requirements.txt
    )
)

echo [INFO] Launching Task 3 standalone using local environment...
.venv\Scripts\python.exe main_task3.py

if errorlevel 1 (
    echo.
    echo [ERROR] Application exited with an error code: %errorlevel%
    pause
)
