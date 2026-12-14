@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VEIO - Provider Diagnostics

set "VEIO_PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%VEIO_PYTHON%" (
  echo بيئة VEIO غير موجودة.
  echo شغّل install_all.bat أولاً، ثم أعد تشغيل CHECK_VEIO.bat.
  pause
  exit /b 1
)

"%VEIO_PYTHON%" tools\diagnostics\diagnose_veio_setup.py
set "check_exit=%errorlevel%"
echo.
pause
exit /b %check_exit%
