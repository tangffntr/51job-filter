@echo off
title JobFilter Web Server

cd /d "%~dp0"

echo ========================================
echo   JobFilter Web Server
echo ========================================
echo.

echo [1/3] Setting up virtual environment...
if not exist "venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv venv
    if errorlevel 1 (
        echo ERROR: Failed to create virtual environment
        pause
        exit /b 1
    )
)
echo [OK] Virtual environment ready

echo.
echo [2/3] Installing Python dependencies...
call venv\Scripts\activate.bat
pip install -r requirements.txt -q
echo [OK] Dependencies installed

echo.
echo [3/3] Building frontend...
cd web-ui
call npm install --silent 2>nul
call npm run build 2>nul
cd ..
echo [OK] Frontend built

echo.
echo ========================================
echo   Backend: http://localhost:8000
echo   Default: admin / admin123
echo ========================================
echo.
echo Server starting... Press Ctrl+C to stop.
echo.

venv\Scripts\python.exe -m src.app 2>error.log

if errorlevel 1 (
    echo.
    echo ERROR: Server failed to start
    echo Check error.log for details
    echo.
    type error.log
    echo.
    pause
)
