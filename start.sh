#!/bin/bash
# Smart Classroom Engagement Monitoring System - Linux/Mac Startup Script

echo "========================================"
echo "Smart Classroom Engagement Monitor"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "ERROR: Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "[1/3] Checking dependencies..."
if ! python3 -c "import flask" &> /dev/null; then
    echo "Installing dependencies..."
    pip3 install -r requirements.txt
    if [ $? -ne 0 ]; then
        echo "ERROR: Failed to install dependencies"
        exit 1
    fi
fi

echo "[2/3] Initializing database..."
python3 backend/database.py
if [ $? -ne 0 ]; then
    echo "WARNING: Database initialization had issues"
    echo "Continuing anyway..."
fi

echo "[3/3] Starting server..."
echo ""
echo "========================================"
echo "Dashboard will open at:"
echo "http://localhost:5000"
echo "========================================"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 backend/app.py
