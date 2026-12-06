@echo off
setlocal
cd /d "%~dp0frontend"
set "HOST=127.0.0.1"
set "PORT=3000"
set "BROWSER=none"
set "HTTPS=false"
set "DANGEROUSLY_DISABLE_HOST_CHECK=false"
if "%SMARTSALES_USE_VITE%"=="1" (
    call npm run dev:vite
) else (
    call node scripts\start-local.cjs
)
exit /b %errorlevel%
