@echo off
setlocal
cd /d "%~dp0"

rem LUNA setup: creates an isolated virtual environment and installs requirements.
rem Uses Python 3.13 or 3.12 when available (Python 3.14 is too new for some packages).

set "PY="
py -3.13 -V >nul 2>nul && set "PY=py -3.13"
if not defined PY ( py -3.12 -V >nul 2>nul && set "PY=py -3.12" )
if not defined PY ( py -3 -V >nul 2>nul && set "PY=py -3" )
if not defined PY (
  echo [LUNA] Python 3.12+ was not found. Install it from python.org first.
  pause
  exit /b 1
)

echo [LUNA] Using: %PY%
%PY% -m venv .venv
if errorlevel 1 (
  echo [LUNA] Failed to create the virtual environment.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements-desktop.txt
if errorlevel 1 (
  echo [LUNA] Dependency installation failed. Check the message above.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" -c "import requests, keyring; print('LUNA core dependencies OK')"
echo [LUNA] Setup finished. Start the app with تشغيل_LUNA.bat.
pause
