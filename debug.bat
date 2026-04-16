@echo off
title JobFilter Debug
echo JobFilter Web - Debug Mode
echo ==========================
echo.
echo Current directory: %CD%
echo.
echo Checking Python...
where python
python --version
echo.
echo Checking venv...
if exist "venv\Scripts\python.exe" (
    echo venv\Scripts\python.exe FOUND
    venv\Scripts\python.exe --version
) else (
    echo venv\Scripts\python.exe NOT FOUND
)
echo.
echo Checking Node...
where node
node --version
echo.
echo Checking requirements...
dir requirements.txt
echo.
echo Checking src directory...
dir src\app.py
echo.
echo Checking web-ui directory...
dir web-ui\package.json
echo.
echo ==========================
echo All checks complete.
echo Press any key to exit...
pause >nul
