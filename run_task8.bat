@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main_task8.py
) else (
    python main_task8.py
)
if errorlevel 1 pause
