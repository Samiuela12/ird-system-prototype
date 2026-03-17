@echo off
title IRD Database System — Tonga RSE Unit
color 1F
echo.
echo  ================================================
echo   IRD DATABASE SYSTEM — TONGA RSE UNIT
echo  ================================================
echo.
echo  Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo  ERROR: Python not found. Please install Python from python.org
    pause
    exit
)

echo  Installing required packages...
pip install flask --quiet

echo.
echo  Starting IRD Database Server...
echo.
echo  ================================================
echo   Open your browser and go to:
echo   http://127.0.0.1:5000
echo  ================================================
echo.
echo  Keep this window open while using the system.
echo  Press CTRL+C to stop the server.
echo.

python app.py

pause
