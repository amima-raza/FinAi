@echo off
REM Optional: re-read the public datasets in Data\public and refresh finai\data\market_stats.json
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo Please run install.bat first.
    pause
    exit /b 1
)
".venv\Scripts\python.exe" scripts\prepare_datasets.py
pause
