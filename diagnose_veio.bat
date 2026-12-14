@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo لم يتم العثور على بيئة VEIO الافتراضية.
  echo شغّل install_all.bat أولاً، ثم أعد تشغيل diagnose_veio.bat.
  pause
  exit /b 1
)

".venv\Scripts\python.exe" tools\diagnostics\diagnose_veio.py
set "diagnose_exit=%errorlevel%"

echo.
if "%diagnose_exit%"=="0" (
  echo اكتمل الفحص: لا توجد مشاكل تمنع بدء VEIO.
) else (
  echo اكتمل الفحص مع وجود مشاكل أساسية أو أخطاء Syntax.
)
pause
exit /b %diagnose_exit%
