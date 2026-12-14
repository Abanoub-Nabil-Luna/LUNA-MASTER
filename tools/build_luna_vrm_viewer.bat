@echo off
setlocal
pushd "%~dp0luna-vrm-viewer"
if errorlevel 1 (
  echo تعذر الوصول إلى مجلد عارض LUNA VRM.
  endlocal & exit /b 1
)

where node >nul 2>nul
if errorlevel 1 goto failed
where npm >nul 2>nul
if errorlevel 1 goto failed

powershell -NoProfile -ExecutionPolicy Bypass -Command "$v = (& node --version 2>&1 | Out-String).Trim(); if ($LASTEXITCODE -ne 0 -or $v -notmatch '^v?(\d+)\.') { Write-Error 'Unable to read the Node.js version.'; exit 1 }; if ([int]$Matches[1] -lt 22) { Write-Error ('Node.js 22+ is required; found ' + $v); exit 2 }; Write-Host ('Using Node.js ' + $v)"
if errorlevel 1 goto failed

echo Node.js:
node --version
echo npm:
npm --version
if errorlevel 1 goto failed

echo Installing local viewer dependencies...
call npm install --no-audit --no-fund
if errorlevel 1 goto failed

echo Building the offline Three.js and three-vrm bundle...
call npm run build
if errorlevel 1 goto failed

if not exist "%~dp0..\assets\luna_avatar\viewer.bundle.js" goto failed
for %%F in ("%~dp0..\assets\luna_avatar\viewer.bundle.js") do (
  if %%~zF LEQ 0 goto failed
)

echo.
echo LUNA 3D viewer bundle is ready:
echo %~dp0..\assets\luna_avatar\viewer.bundle.js
popd
endlocal & exit /b 0

:failed
echo.
echo فشل بناء عارض LUNA VRM. تأكد من Node.js 22+ وnpm واتصال تثبيت الحزم.
popd
endlocal & exit /b 1
