@echo off
REM Start the FINAI web app and open it in the default browser.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    echo The app is not installed yet - running install.bat first...
    call install.bat
)
".venv\Scripts\python.exe" app.py
pause
