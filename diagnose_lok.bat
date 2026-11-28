@echo off
chcp 65001 >nul
cd /d "%~dp0"
if exist ".venv\Scripts\activate.bat" call ".venv\Scripts\activate.bat"
python diagnose_lok.py
echo.
echo انتهى فحص LUNA.
pause
