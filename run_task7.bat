@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" main_task7.py
) else (
    python main_task7.py
)
if errorlevel 1 pause
