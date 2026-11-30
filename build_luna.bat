@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Build LUNA Frost Desktop
echo ========================================
echo بناء LUNA Frost لسطح المكتب
echo ========================================
if not exist ".venv\Scripts\python.exe" (
  echo بيئة LUNA غير موجودة. شغّل install_all.bat أولاً.
  pause
  exit /b 1
)
call ".venv\Scripts\activate.bat"
python -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
  echo PyInstaller غير مثبت. سيتم تثبيته داخل بيئة LUNA...
  python -m pip install --upgrade pyinstaller
  if errorlevel 1 goto failed
)
python -m PyInstaller --clean --noconfirm LUNA.spec
if errorlevel 1 goto failed
if not exist "dist\LUNA\LUNA.exe" (
  echo لم يتم العثور على dist\LUNA\LUNA.exe بعد البناء.
  goto failed
)
echo.
echo اختبار إقلاع نسخة Windows المجمعة لمدة 30 ثانية...
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0packaging\windows\smoke_test.ps1" -PackageDirectory "%~dp0dist\LUNA" -TimeoutSeconds 30
if errorlevel 1 goto failed
powershell.exe -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path 'dist\LUNA\*' -DestinationPath 'LUNA-Windows-x64.zip' -Force"
if errorlevel 1 goto failed
echo.
echo اكتمل البناء واختبار الإقلاع.
echo الملف التنفيذي: dist\LUNA\LUNA.exe
echo الحزمة: LUNA-Windows-x64.zip
pause
exit /b 0
:failed
echo فشل البناء أو اختبار الإقلاع. راجع السجل أعلاه وملف LUNA-startup-smoke.txt.
pause
exit /b 1
