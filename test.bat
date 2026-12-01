@echo off
REM Run the automated tests (accounting, forecasting, smoothing, budgets, every page).
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Please run install.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" -m pytest -v
pause
