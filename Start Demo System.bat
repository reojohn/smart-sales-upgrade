@echo off
setlocal
cd /d "%~dp0"
set "SMARTSALES_START_DEMO=1"
call "%~dp0Start System.bat"
exit /b %errorlevel%
