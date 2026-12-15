@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"
title Build VEIO Frost Desktop
echo ========================================
echo بناء VEIO Frost لسطح المكتب
echo ========================================

set "VEIO_PYTHON=%CD%\.venv\Scripts\python.exe"
if not exist "%VEIO_PYTHON%" (
  echo بيئة VEIO غير موجودة. شغّل install_all.bat أولاً.
  pause
  endlocal & exit /b 1
)
"%VEIO_PYTHON%" -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 14) else 1)" >nul 2>nul
if errorlevel 1 (
  echo يتطلب بناء VEIO استخدام Python 3.11 أو 3.12 أو 3.13 داخل .venv.
  pause
  endlocal & exit /b 1
)
"%VEIO_PYTHON%" -c "import importlib.util; raise SystemExit(0 if all(importlib.util.find_spec(m) for m in ('PySide6.QtWebEngineCore','PySide6.QtWebEngineWidgets')) else 1)" >nul 2>nul
if errorlevel 1 (
  echo تحذير: PySide6-WebEngine غير مثبت؛ ستعمل الحزمة بأفاتار Qt الخفيف بدل عارض 3D.
  echo لتفعيل عارض 3D قبل البناء:
  echo   ".venv\Scripts\python.exe" tools\install_requirements.py --optional-package pyside6-webengine
)

echo.
echo [1/6] بناء عارض VRM المحلي...
call tools\build_luna_vrm_viewer.bat
if errorlevel 1 goto failed

echo.
echo [2/6] بناء TalkingHead وMotionEngine...
pushd modules\avatar3d
if errorlevel 1 goto failed
call npm ci --no-audit --no-fund
if errorlevel 1 goto avatar_failed
call npm run build
if errorlevel 1 goto avatar_failed
popd
if not exist "modules\avatar3d\dist\index.html" goto failed
if not exist "assets\luna_avatar\viewer.bundle.js" goto failed

echo.
echo [3/6] تجهيز PyInstaller...
"%VEIO_PYTHON%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
  "%VEIO_PYTHON%" -m pip install --upgrade pyinstaller
  if errorlevel 1 goto failed
)
"%VEIO_PYTHON%" -m PyInstaller --clean --noconfirm VEIO.spec
if errorlevel 1 goto failed

echo.
echo [4/6] التحقق من ملفات الحزمة...
powershell -NoProfile -ExecutionPolicy Bypass -File "packaging\windows\verify_veio_package.ps1" -PackageDirectory "%CD%\dist\VEIO"
if errorlevel 1 goto failed

echo.
echo [5/6] اختبار إقلاع الحزمة المعزولة...
powershell -NoProfile -ExecutionPolicy Bypass -File "packaging\windows\veio_smoke_test.ps1" -PackageDirectory "%CD%\dist\VEIO" -TimeoutSeconds 90
if errorlevel 1 goto failed

echo.
echo [6/6] إنشاء ZIP والتحقق منه وحساب SHA256...
"%VEIO_PYTHON%" -c "import shutil; shutil.make_archive('VEIO-Windows-x64', 'zip', root_dir='dist', base_dir='VEIO')"
if errorlevel 1 goto failed
powershell -NoProfile -ExecutionPolicy Bypass -Command "$zip = Join-Path (Get-Location).Path 'VEIO-Windows-x64.zip'; $temp = Join-Path $env:TEMP ('veio-zip-check-' + [guid]::NewGuid().ToString('N')); try { Expand-Archive -LiteralPath $zip -DestinationPath $temp -Force; & (Join-Path (Get-Location).Path 'packaging/windows/verify_veio_package.ps1') -PackageDirectory (Join-Path $temp 'VEIO'); Write-Host 'ZIP extraction and full package verification passed.' } finally { if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force } }"
if errorlevel 1 goto failed
powershell -NoProfile -ExecutionPolicy Bypass -Command "$zip = Join-Path (Get-Location).Path 'VEIO-Windows-x64.zip'; $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash; [System.IO.File]::WriteAllText((Join-Path (Get-Location).Path 'VEIO-Windows-x64.zip.sha256'), ($hash + '  VEIO-Windows-x64.zip'), [System.Text.Encoding]::ASCII); Write-Host ('SHA256: ' + $hash)"
if errorlevel 1 goto failed

echo.
echo اكتمل البناء والتحقق.
echo المجلد: dist\VEIO
echo الحزمة: VEIO-Windows-x64.zip
echo البصمة: VEIO-Windows-x64.zip.sha256
pause
endlocal & exit /b 0

:avatar_failed
popd

:failed
echo.
echo فشل البناء أو التحقق. راجع رسالة الخطأ أعلاه.
pause
endlocal & exit /b 1
