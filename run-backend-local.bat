@echo off
setlocal
cd /d "%~dp0"
if "%SMARTSALES_MODE%"=="local-demo" (
    set "SMARTSALES_DATA_DIR=%CD%\.demo-data"
) else (
    set "SMARTSALES_MODE=local"
    if not exist ".local-data\sales_data.json" (echo Run Start System.bat first.& exit /b 1)
    set "SMARTSALES_DATA_DIR=%CD%\.local-data"
)
set "SMARTSALES_HOST=127.0.0.1"
set "SMARTSALES_CORS_ORIGINS=http://localhost:3000,http://127.0.0.1:3000"
set "SMARTSALES_LOCAL_DEV=1"
set "PORT=5000"
".venv\Scripts\python.exe" "backend\app.py"
