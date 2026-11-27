@echo off
setlocal enabledelayedexpansion

echo =======================================================
echo  SafeSite AI - React + Vite Monitoring Dashboard
echo =======================================================

cd /d "%~dp0frontend"

:: Verify Node / NPM is available
npm --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Node.js / npm is not found in PATH!
    echo Please install Node.js 18+ and add npm to your system PATH.
    pause
    exit /b 1
)

:: Check if node_modules exists
if not exist "node_modules\" (
    echo [NOTICE] node_modules not found. Running npm install...
    call npm install
)

:: Check if port 5173 is already in use
netstat -ano | findstr :5173 | findstr LISTENING >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [NOTICE] A process is already listening on port 5173.
    echo Frontend appears to already be running at http://localhost:5173
    pause
)

echo [OK] Launching Vite development server on http://localhost:5173 ...
npm run dev

if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Frontend exited with error code %ERRORLEVEL%.
    pause
)
