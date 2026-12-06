@echo off
setlocal
cd /d "%~dp0"
where npm >nul 2>&1 || (echo Install Node.js first.& pause & exit /b 1)
pushd frontend
if not exist "node_modules\vite\bin\vite.js" (
    echo Installing optional Vite migration dependencies...
    call npm install --save-dev vite@6.4.2 @vitejs/plugin-react@4.7.0
    if errorlevel 1 (popd & echo Vite installation failed. Use Start System.bat instead.& pause & exit /b 1)
)
popd
set "SMARTSALES_USE_VITE=1"
call "%~dp0Start System.bat"
exit /b %errorlevel%
