@echo off
title VoxShift Video — Build .exe
cd /d "%~dp0"

echo.
echo  Building VoxShift Video standalone executable...
echo.

if exist build     rmdir /s /q build
if exist dist      rmdir /s /q dist

python -m PyInstaller ^
    --name "VoxShift Video" ^
    --onedir ^
    --windowed ^
    --clean ^
    --noconfirm ^
    --add-data "src;src" ^
    --add-data "assets;assets" ^
    --hidden-import pedalboard ^
    --hidden-import pedalboard.io ^
    --hidden-import imageio_ffmpeg ^
    --hidden-import sounddevice ^
    --hidden-import customtkinter ^
    --hidden-import numpy ^
    --hidden-import PIL ^
    --collect-all customtkinter ^
    --collect-all pedalboard ^
    --collect-all imageio_ffmpeg ^
    main.py

if %ERRORLEVEL% NEQ 0 (
    echo  Build FAILED. See errors above.
    pause & exit /b 1
)

echo.
echo  =====================================================
echo   Build successful!
echo   Executable: dist\VoxShift Video\VoxShift Video.exe
echo  =====================================================
echo.
set /p OPEN="Open output folder? (y/n): "
if /i "%OPEN%"=="y" explorer "dist\VoxShift Video"
pause
