@echo off
setlocal
cd /d "%~dp0luna-vrm-viewer"
where node >nul 2>nul
if errorlevel 1 (
  echo Node.js 22 or later is required to build the local LUNA VRM viewer.
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo npm was not found. Repair the Node.js installation and try again.
  exit /b 1
)
echo Installing pinned local viewer dependencies...
call npm install --no-audit --no-fund
if errorlevel 1 exit /b %errorlevel%
echo Building the offline Three.js and three-vrm bundle...
call npm run build
if errorlevel 1 exit /b %errorlevel%
echo.
echo LUNA 3D viewer bundle is ready in assets\luna_avatar\viewer.bundle.js
endlocal
