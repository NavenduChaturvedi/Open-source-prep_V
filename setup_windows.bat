@echo off
setlocal
title LUMORA Setup
if not "%~1"=="" goto console
powershell.exe -NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File "%~dp0setup_windows.ps1" -Gui
exit /b %ERRORLEVEL%

:console
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_windows.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"
echo.
if not "%EXIT_CODE%"=="0" (
    echo Setup failed with exit code %EXIT_CODE%.
    echo Review the message above and try again.
) else (
    echo Setup complete. You can now open LUMORA from the desktop shortcut.
)
echo.
pause
exit /b %EXIT_CODE%
