@echo off
setlocal
title DSP Signal Lab - Test Suite Runner
cd /d "%~dp0"

echo ===================================================
echo     DSP Automated Verification Test Suite
echo ===================================================

if not exist ".venv\Scripts\python.exe" (
    echo [INFO] Local environment not found. Initializing .venv...
    python -m venv .venv
    if exist "requirements.txt" (
        .venv\Scripts\python.exe -m pip install -r requirements.txt
    )
)

echo [INFO] Running test suite using local environment...
.venv\Scripts\python.exe -m unittest comprehensive_test test_task1 test_task2 test_task3 test_task5 test_task6 test_task7 test_task8 test_gui_display
set "suite_status=%errorlevel%"
echo.
pause
exit /b %suite_status%
