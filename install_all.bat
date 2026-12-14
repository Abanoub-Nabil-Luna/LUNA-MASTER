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
  echo لم يتم العثور على Python Launcher. ثبّت Python 3.11 أو 3.12 أو 3.13 ثم أعد المحاولة.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo اختيار نسخة Python مدعومة...
  py -3.12 --version >nul 2>nul
  if not errorlevel 1 (
    py -3.12 -m venv .venv
    if errorlevel 1 goto failed
    goto venv_ready
  )

  py -3.13 --version >nul 2>nul
  if not errorlevel 1 (
    py -3.13 -m venv .venv
    if errorlevel 1 goto failed
    goto venv_ready
  )

  py -3.11 --version >nul 2>nul
  if not errorlevel 1 (
    py -3.11 -m venv .venv
    if errorlevel 1 goto failed
    goto venv_ready
  )

  echo لم يتم العثور على Python 3.12 أو 3.13 أو 3.11.
  echo ثبّت إحدى هذه النسخ مع Python Launcher ثم أعد المحاولة.
  pause
  exit /b 1
)

:venv_ready
".venv\Scripts\python.exe" -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 1)" >nul 2>nul
if errorlevel 1 (
  echo بيئة .venv الموجودة ليست Python 3.11 أو 3.12 أو 3.13.
  echo أعد تسمية مجلد .venv أو احذفه يدويًا بعد التأكد أنك لا تحتاجه، ثم أعد تشغيل هذا الملف.
  pause
  exit /b 1
)

set "VEIO_PYTHON=%CD%\.venv\Scripts\python.exe"
echo نسخة Python المستخدمة:
"%VEIO_PYTHON%" --version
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
