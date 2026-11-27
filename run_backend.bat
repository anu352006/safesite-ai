@echo off
setlocal enabledelayedexpansion

echo =======================================================
echo  SafeSite AI - Construction Site Monitoring Backend
echo  Powered by YOLOv11 & ByteTrack
echo =======================================================

cd /d "%~dp0backend"

:: Verify Python is available
python --version >nul 2>&1
if %ERRORLEVEL% neq 0 (
    echo [ERROR] Python is not found in PATH!
    echo Please install Python 3.10+ and add it to your system PATH.
    pause
    exit /b 1
)

:: Check if port 8000 is already in use
netstat -ano | findstr :8000 | findstr LISTENING >nul 2>&1
if %ERRORLEVEL% equ 0 (
    echo [NOTICE] A process is already listening on port 8000.
    echo Backend appears to already be running at http://localhost:8000
    echo Press any key to start a new instance or close this window.
    pause
)

echo [OK] Launching FastAPI backend server on http://localhost:8000 ...
python run.py

if %ERRORLEVEL% neq 0 (
    echo.
    echo [ERROR] Backend crashed or exited with error code %ERRORLEVEL%.
    pause
)
