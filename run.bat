@echo off
title VoxShift Video
cd /d "%~dp0"
python main.py
if %ERRORLEVEL% NEQ 0 (
    echo.
    echo  ERROR — run install.bat first if you haven't already.
    pause
)
