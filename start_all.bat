@echo off
echo =======================================================
echo  Starting SafeSite AI System (Backend + Frontend)
echo =======================================================

start "SafeSite AI Backend (FastAPI)" cmd /k "%~dp0run_backend.bat"
timeout /t 3 /nobreak >nul
start "SafeSite AI Frontend (React + Vite)" cmd /k "%~dp0run_frontend.bat"

timeout /t 2 /nobreak >nul
start http://localhost:5173
echo.
echo Both servers are launching:
echo  - Frontend Dashboard: http://localhost:5173
echo  - Backend API & Docs: http://localhost:8000/docs
echo.
pause
