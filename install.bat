@echo off
REM ============================================================
REM  FINAI - one-time setup
REM  Creates a private Python environment (.venv) inside this
REM  folder and installs Flask, openpyxl and pytest into it.
REM  Nothing is installed system-wide.
REM ============================================================
cd /d "%~dp0"

set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY (
    where python >nul 2>nul && set "PY=python"
)
if not defined PY (
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" set "PY="%LOCALAPPDATA%\Programs\Python\Python312\python.exe""
)
if not defined PY (
    echo.
    echo  Python was not found. Install Python 3.10 or newer from https://www.python.org/downloads/
    echo  and tick "Add python.exe to PATH" during installation. Then run install.bat again.
    pause
    exit /b 1
)

echo Using: %PY%
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment in .venv ...
    %PY% -m venv .venv
    if errorlevel 1 ( echo Failed to create the virtual environment. & pause & exit /b 1 )
)

echo Installing packages ...
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check -q -r requirements.txt
if errorlevel 1 ( echo Package installation failed. Check your internet connection. & pause & exit /b 1 )

echo.
echo  Setup complete. Double-click run.bat to start FINAI.
pause
