@echo off
REM Smart Classroom Engagement Monitoring System - Windows Startup Script

echo ========================================
echo Smart Classroom Engagement Monitor
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

echo [1/3] Checking dependencies...
pip show flask >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    pip install -r requirements.txt
    if errorlevel 1 (
        echo ERROR: Failed to install dependencies
        pause
        exit /b 1
    )
)

echo [2/3] Initializing database...
python backend/database.py
if errorlevel 1 (
    echo WARNING: Database initialization had issues
    echo Continuing anyway...
)

echo [3/3] Starting server...
echo.
echo ========================================
echo Dashboard will open at:
echo http://localhost:5000
echo ========================================
echo.
echo Press Ctrl+C to stop the server
echo.

python backend/app.py
