@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VEIO Frost Desktop
if not exist ".venv\Scripts\python.exe" (
  echo لم يتم تجهيز بيئة VEIO بعد.
  echo شغّل install_all.bat أولاً، ثم أعد تشغيل run_veio.bat.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python main.py
if errorlevel 1 (
  echo.
  echo تعذر تشغيل VEIO. انسخ رسالة الخطأ أو أرسل صورة لها.
  pause
)
