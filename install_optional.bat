@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VEIO - Optional Features

set "VEIO_PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%VEIO_PYTHON%" (
  echo بيئة VEIO غير موجودة.
  echo شغّل install_all.bat أولاً.
  pause
  exit /b 1
)

if "%~1"=="" (
  echo لن يتم تثبيت كل الإضافات تلقائيًا؛ بعضها ثقيل ويحتاج مساحة وذاكرة كبيرة.
  echo.
  "%VEIO_PYTHON%" tools\install_requirements.py --list-optional
  echo.
  echo لتثبيت إضافة محددة:
  echo   install_optional.bat --optional-package pyside6-webengine
  echo لتثبيت كل الإضافات صراحةً:
  echo   install_optional.bat --with-optional
  pause
  exit /b 0
)

"%VEIO_PYTHON%" tools\install_requirements.py %*
set "install_exit=%errorlevel%"
if not "%install_exit%"=="0" (
  echo.
  echo تعذر تثبيت الإضافات المطلوبة. راجع الرسالة أعلاه.
  pause
)
exit /b %install_exit%
