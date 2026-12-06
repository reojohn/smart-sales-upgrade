@echo off
setlocal
cd /d "%~dp0"
title SmartSales - Local Startup
echo ========================================
echo       SmartSales - Local Development
echo ========================================
where npm >nul 2>&1 || (echo Install Node.js 22 LTS and reopen this window.& goto :fail)
where py >nul 2>&1
if errorlevel 1 (
    set "PYTHON=python"
) else (
    set "PYTHON=py -3.12"
    py -3.12 -c "import sys" >nul 2>&1 || set "PYTHON=py -3"
)
if not exist ".venv\Scripts\python.exe" (
    %PYTHON% -m venv ".venv" || goto :fail
)
".venv\Scripts\python.exe" -c "import sys; assert (3,11) <= sys.version_info[:2] <= (3,13), 'Use Python 3.11-3.13 (3.12 recommended)'" || goto :fail
powershell -NoProfile -Command "$p=Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object {$_.LocalPort -in 3000,5000}; if($p){Write-Host 'Port 3000 or 5000 is already in use. Close the existing server first.'; exit 1}" || goto :fail
echo Checking Python dependencies...
".venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt" || goto :fail
echo Checking frontend dependencies...
pushd frontend
call npm install --no-audit --no-fund
if errorlevel 1 (popd & goto :fail)
popd
if "%SMARTSALES_START_DEMO%"=="1" (
    set "SMARTSALES_MODE=local-demo"
    set "SMARTSALES_DATA_DIR=%CD%\.demo-data"
    echo Preparing synthetic demo workspace on backend startup...
) else (
    set "SMARTSALES_START_DEMO=0"
    set "SMARTSALES_MODE=local"
    set "SMARTSALES_DATA_DIR=%CD%\.local-data"
    echo Preparing isolated original JSON data...
    ".venv\Scripts\python.exe" "backend\prepare_local.py" || goto :fail
)
set "SMARTSALES_HOST=127.0.0.1"
set "SMARTSALES_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000"
set "SMARTSALES_LOCAL_DEV=1"
set "PORT=5000"
start "SmartSales Backend - localhost:5000" cmd /k call "%~dp0run-backend-local.bat"
echo Checking backend health...
".venv\Scripts\python.exe" "scripts\wait-local.py" backend || goto :fail
set "PORT=3000"
set "BROWSER=none"
start "SmartSales Frontend - localhost:3000" cmd /k call "%~dp0run-frontend-local.bat"
echo Waiting for React compilation and API proxy...
".venv\Scripts\python.exe" "scripts\wait-local.py" frontend || goto :fail
echo Opening the updated React frontend...
start "" "http://127.0.0.1:3000/"
echo.
echo Workspace: %SMARTSALES_MODE%
echo Frontend: http://127.0.0.1:3000/
echo Backend:  http://127.0.0.1:5000/api/health
echo Close both server windows to stop SmartSales.
pause
exit /b 0
:fail
echo.
echo Startup failed. Review the error above; no live deployment was changed.
pause
exit /b 1
