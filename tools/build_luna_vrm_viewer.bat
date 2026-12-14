@echo off
setlocal
cd /d "%~dp0luna-vrm-viewer"
if errorlevel 1 (
  echo تعذر الوصول إلى مجلد عارض LUNA VRM.
  endlocal & exit /b 1
)

where node >nul 2>nul
if errorlevel 1 (
  echo Node.js 22 or later is required to build the local LUNA VRM viewer.
  endlocal & exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo npm was not found. Repair the Node.js installation and try again.
  endlocal & exit /b 1
)

powershell -NoProfile -ExecutionPolicy Bypass -Command "$v = (& node --version 2>&1 | Out-String).Trim(); if ($LASTEXITCODE -ne 0 -or $v -notmatch '^v?(\d+)\.') { Write-Error 'Unable to read the Node.js version.'; exit 1 }; if ([int]$Matches[1] -lt 22) { Write-Error ('Node.js 22+ is required; found ' + $v); exit 2 }; Write-Host ('Using Node.js ' + $v)"
if errorlevel 1 (
  echo يلزم تثبيت Node.js 22 أو أحدث ثم إعادة المحاولة.
  endlocal & exit /b 1
)

echo Node.js:
node --version
echo npm:
npm --version
if errorlevel 1 (
  echo تعذر تشغيل npm.
  endlocal & exit /b 1
)

echo Installing pinned local viewer dependencies...
call npm install --no-audit --no-fund
if errorlevel 1 (
  echo فشل تثبيت اعتماديات عارض LUNA VRM.
  endlocal & exit /b 1
)

echo Building the offline Three.js and three-vrm bundle...
call npm run build
if errorlevel 1 (
  echo فشل بناء عارض LUNA VRM.
  endlocal & exit /b 1
)

if not exist "%~dp0..\..\assets\luna_avatar\viewer.bundle.js" (
  echo لم يتم إنشاء assets\luna_avatar\viewer.bundle.js.
  endlocal & exit /b 1
)
for %%F in ("%~dp0..\..\assets\luna_avatar\viewer.bundle.js") do (
  if %%~zF LEQ 0 (
    echo تم إنشاء ملف عارض فارغ؛ البناء غير صالح.
    endlocal & exit /b 1
  )
)

echo.
echo LUNA 3D viewer bundle is ready:
echo %~dp0..\..\assets\luna_avatar\viewer.bundle.js
endlocal & exit /b 0
