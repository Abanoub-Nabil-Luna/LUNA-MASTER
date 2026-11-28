@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ========================================
echo LUNA - تثبيت جميع المكتبات المطلوبة
echo ========================================
where py >nul 2>nul
if errorlevel 1 (
  echo لم يتم العثور على Python Launcher. ثبّت Python ثم أعد المحاولة.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo إنشاء بيئة افتراضية للمشروع...
  py -m venv .venv
  if errorlevel 1 goto failed
)
call ".venv\Scripts\activate.bat"
python -m pip install --upgrade pip
if errorlevel 1 goto failed
python -m pip install -r requirements.txt
if errorlevel 1 goto failed
python -m pip install -r requirements-optional.txt
if errorlevel 1 goto failed
echo.
echo اكتمل تثبيت المكتبات. شغّل diagnose_lok.bat لفحص LUNA.
pause
exit /b 0
:failed
echo حدث خطأ أثناء التثبيت. راجع الرسالة أعلاه.
pause
exit /b 1
