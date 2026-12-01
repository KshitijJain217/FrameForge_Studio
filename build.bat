@echo off
setlocal
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
    set "FRAMEFORGE_PYTHON=.venv\Scripts\python.exe"
) else (
    set "FRAMEFORGE_PYTHON=python"
)
"%FRAMEFORGE_PYTHON%" -m PyInstaller --noconfirm FrameForge.spec
if errorlevel 1 exit /b 1
echo Built dist\FrameForge Studio\FrameForge Studio.exe
echo See README.md and THIRD_PARTY.md before distributing FFmpeg.
exit /b 0
