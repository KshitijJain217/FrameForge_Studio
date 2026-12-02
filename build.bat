@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    set "FRAMEFORGE_PYTHON=.venv\Scripts\python.exe"
) else (
    set "FRAMEFORGE_PYTHON=python"
)
set "FRAMEFORGE_BUILD_LOCAL_FFMPEG="
if /I "%~1"=="--with-local-ffmpeg" set "FRAMEFORGE_BUILD_LOCAL_FFMPEG=1"
if not "%~1"=="" if not defined FRAMEFORGE_BUILD_LOCAL_FFMPEG (
    echo Usage: build.bat [--with-local-ffmpeg]
    exit /b 2
)
"%FRAMEFORGE_PYTHON%" -m PyInstaller FrameForge.spec
if errorlevel 1 exit /b 1
if not exist "dist\FrameForge Studio\_internal\python3??.dll" (
    echo The packaged Python runtime is missing.
    exit /b 1
)
rem The intermediate executable cannot run without the packaged runtime.
if exist "build\FrameForge\FrameForge Studio.exe" del /q "build\FrameForge\FrameForge Studio.exe"
echo Built dist\FrameForge Studio\FrameForge Studio.exe
echo Run Start_FrameForge_Studio.cmd to open it.
echo See README.md and THIRD_PARTY.md before distributing FFmpeg.
exit /b 0
