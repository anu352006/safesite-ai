@echo off
setlocal enabledelayedexpansion

echo ===============================================================================
echo  SafeSite AI - Construction Site Human Detection & Safety Monitoring System
echo  Complete Platform Startup (FastAPI Backend + React / Vite Frontend)
echo ===============================================================================
echo.

:: Step 1: Pre-flight checks
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    echo Please install Python 3.10+ to run SafeSite AI.
    pause
    exit /b 1
)

npm --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Node.js / npm is not installed or not in PATH.
    echo Please install Node.js to run the SafeSite AI frontend.
    pause
    exit /b 1
)

:: Step 2: Check backend state on port 8000
netstat -ano | findstr :8000 | findstr LISTENING >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [INFO] Backend is already running on port 8000.
) else (
    echo [STARTUP] Starting SafeSite AI Backend (FastAPI)...
    start "SafeSite AI Backend (FastAPI)" cmd /k "%~dp0run_backend.bat"
    timeout /t 3 /nobreak >nul
)

:: Step 3: Check frontend state on port 5173
netstat -ano | findstr :5173 | findstr LISTENING >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [INFO] Frontend is already running on port 5173.
) else (
    echo [STARTUP] Starting SafeSite AI Frontend (React + Vite)...
    start "SafeSite AI Frontend (React + Vite)" cmd /k "%~dp0run_frontend.bat"
    timeout /t 3 /nobreak >nul
)

echo.
echo ===============================================================================
echo  SafeSite AI is running!
echo  - Frontend Dashboard:    http://localhost:5173
echo  - Backend API:           http://localhost:8000
echo  - Interactive API Docs:  http://localhost:8000/docs
echo ===============================================================================
echo.

timeout /t 2 /nobreak >nul
start http://localhost:5173

echo Press any key to close this startup helper. The server windows will remain open.
pause >nul
