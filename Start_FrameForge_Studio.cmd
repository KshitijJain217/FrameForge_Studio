@echo off
setlocal
set "FRAMEFORGE_DIST=%~dp0dist\FrameForge Studio"
if not exist "%FRAMEFORGE_DIST%\FrameForge Studio.exe" goto missing
if not exist "%FRAMEFORGE_DIST%\_internal\python3??.dll" goto missing
start "" /d "%FRAMEFORGE_DIST%" "%FRAMEFORGE_DIST%\FrameForge Studio.exe"
exit /b %errorlevel%

:missing
echo FrameForge Studio needs the complete dist\FrameForge Studio folder.
echo Run build.bat --with-local-ffmpeg from the project folder to create it.
pause
exit /b 1
