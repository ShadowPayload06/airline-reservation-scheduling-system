@echo off
setlocal
title AIRLINE - Local Server
cd /d "%~dp0"

echo ========================================
echo   AIRLINE RESERVATION AND SCHEDULING
echo ========================================
echo.

if not exist ".venv\Scripts\python.exe" (
    echo ERROR: Python virtual environment missing.
    pause
    exit /b 1
)

echo Starting AIRLINE...
echo.

".venv\Scripts\python.exe" "%~dp0launcher.py"

echo.
echo Launcher has exited.
echo Press any key to close this window.
pause >nul