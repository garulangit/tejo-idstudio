@echo off
cd /d "%~dp0"
powershell.exe -NoProfile -File "%~dp0windows\build.ps1" -Mode installer
set "rc=%errorlevel%"
if not "%rc%"=="0" pause
exit /b %rc%
