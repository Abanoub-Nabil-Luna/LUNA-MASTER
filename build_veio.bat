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
echo [1/5] بناء عارض VRM المحلي...
call tools\build_luna_vrm_viewer.bat
if errorlevel 1 goto failed

echo.
echo [2/5] بناء TalkingHead وMotionEngine...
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
echo [3/5] تجهيز PyInstaller...
"%VEIO_PYTHON%" -m PyInstaller --version >nul 2>nul
if errorlevel 1 (
  "%VEIO_PYTHON%" -m pip install --upgrade pyinstaller
  if errorlevel 1 goto failed
)
"%VEIO_PYTHON%" -m PyInstaller --clean --noconfirm VEIO.spec
if errorlevel 1 goto failed

echo.
echo [4/5] التحقق من ملفات الحزمة...
powershell -NoProfile -ExecutionPolicy Bypass -Command "$required = @('VEIO.exe','modules/avatar3d/dist/index.html','modules/avatar3d/vendor/motion-engine/src/facs.json','assets/luna_avatar/viewer.bundle.js','Start_VEIO.bat','README_FIRST_AR.txt','check_device_requirements.ps1','.env.example','VERSION','VERSION_INFO_AR.txt','measure_performance.ps1','THIRD_PARTY_LICENSES/duckdb-MIT.txt','skills/safe-project-audit/SKILL.md','skills/evidence-first-research/SKILL.md','skills/pdf/SKILL.md','skills/docx/SKILL.md','skills/pptx/SKILL.md','skills/xlsx/SKILL.md','skills/markitdown/SKILL.md'); foreach ($p in $required) { if (-not (Test-Path -LiteralPath (Join-Path 'dist/VEIO' $p) -PathType Leaf)) { Write-Error ('Missing packaged file: ' + $p); exit 1 } }; $sourceLicenses = @(Get-ChildItem -LiteralPath 'THIRD_PARTY_LICENSES' -File); if ($sourceLicenses.Count -eq 0) { Write-Error 'No third-party license notices were found in the source tree.'; exit 1 }; foreach ($license in $sourceLicenses) { $target = Join-Path 'dist/VEIO/THIRD_PARTY_LICENSES' $license.Name; if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { Write-Error ('Missing packaged license notice: ' + $license.Name); exit 1 } }; $source = (Get-Content 'VERSION' -Raw).Trim(); $packaged = (Get-Content 'dist/VEIO/VERSION' -Raw).Trim(); if ($source -ne $packaged) { Write-Error 'Packaged VERSION does not match the source VERSION.'; exit 1 }; Write-Host ('Packaged VEIO version: ' + $packaged)"
if errorlevel 1 goto failed

echo.
echo [5/6] اختبار إقلاع الحزمة المعزولة...
powershell -NoProfile -ExecutionPolicy Bypass -File "packaging\windows\veio_smoke_test.ps1" -PackageDirectory "%CD%\dist\VEIO" -TimeoutSeconds 90
if errorlevel 1 goto failed

echo.
echo [6/6] إنشاء ZIP والتحقق منه وحساب SHA256...
"%VEIO_PYTHON%" -c "import shutil; shutil.make_archive('VEIO-Windows-x64', 'zip', root_dir='dist', base_dir='VEIO')"
if errorlevel 1 goto failed
powershell -NoProfile -ExecutionPolicy Bypass -Command "$zip = Join-Path (Get-Location).Path 'VEIO-Windows-x64.zip'; $temp = Join-Path $env:TEMP ('veio-zip-check-' + [guid]::NewGuid().ToString('N')); try { Expand-Archive -LiteralPath $zip -DestinationPath $temp -Force; $required = @('VEIO/VEIO.exe','VEIO/modules/avatar3d/dist/index.html','VEIO/assets/luna_avatar/viewer.bundle.js','VEIO/Start_VEIO.bat','VEIO/README_FIRST_AR.txt','VEIO/check_device_requirements.ps1','VEIO/measure_performance.ps1','VEIO/VERSION','VEIO/VERSION_INFO_AR.txt'); foreach ($p in $required) { if (-not (Test-Path -LiteralPath (Join-Path $temp $p) -PathType Leaf)) { throw ('ZIP is missing ' + $p) } }; $sourceLicenses = @(Get-ChildItem -LiteralPath 'THIRD_PARTY_LICENSES' -File); foreach ($license in $sourceLicenses) { $target = Join-Path $temp ('VEIO/THIRD_PARTY_LICENSES/' + $license.Name); if (-not (Test-Path -LiteralPath $target -PathType Leaf)) { throw ('ZIP is missing license notice ' + $license.Name) } }; Write-Host 'ZIP extraction and required files verified.' } finally { if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force } }"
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
