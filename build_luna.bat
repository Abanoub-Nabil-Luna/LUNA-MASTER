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
echo.
echo اكتمل البناء. الملف التنفيذي المتوقع: dist\LUNA\LUNA.exe
pause
exit /b 0
:failed
echo فشل البناء. راجع رسالة الخطأ أعلاه.
pause
exit /b 1
