@echo off
setlocal
cd /d "%~dp0"
set "PYTHONPATH=%~dp0src;%PYTHONPATH%"
py -3 -m luna_control_tower %*
exit /b %ERRORLEVEL%
