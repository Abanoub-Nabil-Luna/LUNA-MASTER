@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VEIO Frost Desktop
set "VEIO_PYTHON=%CD%\.venv\Scripts\python.exe"

if not exist "%VEIO_PYTHON%" (
  echo لم يتم تجهيز بيئة VEIO بعد.
  echo شغّل install_all.bat أولاً، ثم أعد تشغيل run_veio.bat.
  pause
  exit /b 1
)

"%VEIO_PYTHON%" main.py
set "veio_exit=%errorlevel%"
if not "%veio_exit%"=="0" (
  echo.
  echo تعذر تشغيل VEIO. انسخ رسالة الخطأ أو أرسل صورة لها.
  pause
)
exit /b %veio_exit%
