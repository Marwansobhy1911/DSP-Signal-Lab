@echo off
setlocal
title DSP Signal Lab - Task 6 Standalone (Fourier DFT / IDFT)
cd /d "%~dp0"

echo ===================================================
echo     Starting Task 6 Standalone Application
echo ===================================================

if exist ".venv\Scripts\python.exe" (
    echo [INFO] Launching Task 6 standalone using local environment...
    .venv\Scripts\python.exe main_task6.py
) else (
    echo [INFO] Launching Task 6 standalone using system Python...
    python main_task6.py
)

if errorlevel 1 (
    echo.
    echo [ERROR] Application exited with an error code: %errorlevel%
    pause
)
