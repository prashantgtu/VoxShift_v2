@echo off
title VoxShift Video — Installer
color 0A

echo.
echo  =====================================================
echo   VoxShift Video  ^|  Voice Changer for Creators
echo   Installer
echo  =====================================================
echo.

:: Check Python
echo  [1/4] Checking Python...
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo  ERROR: Python not found.
    echo  Download from: https://python.org/downloads/
    echo  IMPORTANT: Check "Add Python to PATH" during install!
    pause & exit /b 1
)
python --version
echo.

:: Upgrade pip
echo  [2/4] Upgrading pip...
python -m pip install --upgrade pip --quiet
echo  Done.
echo.

:: Install packages
echo  [3/4] Installing packages (1-3 minutes)...
python -m pip install ^
    "pedalboard>=0.9.0" ^
    "imageio-ffmpeg>=0.4.9" ^
    "numpy>=1.24.0" ^
    "customtkinter>=5.2.0" ^
    "Pillow>=10.0.0" ^
    "sounddevice>=0.4.6" ^
    --quiet

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo  ERROR: Some packages failed. Check internet and try again.
    pause & exit /b 1
)

:: Install PyInstaller for building .exe
python -m pip install pyinstaller --quiet
echo  All packages installed.
echo.

:: Verify
echo  [4/4] Verifying...
python -c "
pkgs = ['pedalboard','imageio_ffmpeg','numpy','customtkinter','PIL']
for p in pkgs:
    try:
        __import__(p); print(f'  [OK] {p}')
    except ImportError:
        print(f'  [MISSING] {p}')
"

echo.
echo  =====================================================
echo   Done! To start VoxShift Video:
echo     Double-click  run.bat
echo     or run:       python main.py
echo  =====================================================
echo.

:: Generate icon
echo  Generating app icon...
python -c "
import os, sys
sys.path.insert(0, '.')
try:
    from assets.make_icon import make_icon
    make_icon()
except Exception as e:
    print(f'  Icon skipped: {e}')
"

pause
