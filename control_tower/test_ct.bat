@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
py -3 -m pytest -q tests
if errorlevel 1 (
  echo.
  echo Tests failed or pytest is not installed.
  echo Optional developer setup: py -3 -m pip install -r requirements-dev.txt
)
exit /b %ERRORLEVEL%
