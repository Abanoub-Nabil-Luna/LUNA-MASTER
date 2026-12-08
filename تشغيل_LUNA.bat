@echo off
setlocal
cd /d "%~dp0"

if exist ".venv\Scripts\pythonw.exe" (
  start "" ".venv\Scripts\pythonw.exe" luna_app.py
  exit /b 0
)

where pythonw >nul 2>nul
if errorlevel 1 (
  echo [LUNA] pythonw was not found on PATH.
  echo [LUNA] Install Python 3.12 or 3.13 from python.org, or run setup_luna.bat first.
  pause
  exit /b 1
)

start "" pythonw luna_app.py
