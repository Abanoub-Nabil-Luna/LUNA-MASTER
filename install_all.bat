@echo off
chcp 65001 >nul
cd /d "%~dp0"
title VEIO - Lightweight Setup
echo ========================================
echo VEIO - تثبيت المتطلبات الأساسية
echo ========================================
echo سيتم تثبيت الحزم اللازمة لبدء VEIO فقط.
echo المحركات الإضافية والثقيلة لن تُثبت تلقائيًا.
echo.

where py >nul 2>nul
if errorlevel 1 (
  echo لم يتم العثور على Python Launcher. ثبّت Python ثم أعد المحاولة.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo إنشاء بيئة VEIO الافتراضية...
  py -m venv .venv
  if errorlevel 1 goto failed
)

set "VEIO_PYTHON=%CD%\.venv\Scripts\python.exe"
"%VEIO_PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto failed
"%VEIO_PYTHON%" tools\install_requirements.py
if errorlevel 1 goto failed

echo.
echo اكتمل تثبيت المتطلبات الأساسية.
echo فحص الجهاز: شغّل diagnose_veio.bat
echo تشغيل التطبيق: شغّل run_veio.bat
echo.
echo لعرض الإضافات الاختيارية:
echo   ".venv\Scripts\python.exe" tools\install_requirements.py --list-optional
echo لتثبيت إضافة محددة، مثال:
echo   ".venv\Scripts\python.exe" tools\install_requirements.py --optional-package faster-whisper
echo لتثبيت كل الإضافات (قد تكون ثقيلة):
echo   ".venv\Scripts\python.exe" tools\install_requirements.py --with-optional
pause
exit /b 0

:failed
echo حدث خطأ أثناء تثبيت المتطلبات الأساسية. راجع الرسالة أعلاه.
pause
exit /b 1
