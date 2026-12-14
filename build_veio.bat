@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Build VEIO Frost Desktop
echo ========================================
echo بناء VEIO Frost لسطح المكتب
echo ========================================

set "VEIO_PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%VEIO_PYTHON%" (
  echo بيئة VEIO غير موجودة. شغّل install_all.bat أولاً.
  pause
  exit /b 1
)

"%VEIO_PYTHON%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
  echo PyInstaller غير مثبت. سيتم تثبيته داخل بيئة VEIO...
  "%VEIO_PYTHON%" -m pip install --upgrade pyinstaller
  if errorlevel 1 goto failed
)
"%VEIO_PYTHON%" -m PyInstaller --clean --noconfirm VEIO.spec
if errorlevel 1 goto failed
if not exist "dist\VEIO\VEIO.exe" (
  echo لم يتم العثور على dist\VEIO\VEIO.exe بعد البناء.
  goto failed
)
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path 'dist\VEIO\*' -DestinationPath 'VEIO-Windows-x64.zip' -Force"
if errorlevel 1 goto failed
echo.
echo اكتمل البناء. الملف التنفيذي المتوقع: dist\VEIO\VEIO.exe
pause
exit /b 0

:failed
echo فشل البناء. راجع رسالة الخطأ أعلاه.
pause
exit /b 1
