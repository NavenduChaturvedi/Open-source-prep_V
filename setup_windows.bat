@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_windows.ps1" %*
set "EXIT_CODE=%ERRORLEVEL%"
echo.
if not "%EXIT_CODE%"=="0" (
    echo Setup failed with exit code %EXIT_CODE%.
    echo Review the message above and try again.
) else (
    echo Setup complete. You can now open GSoC Academy from the desktop shortcut.
)
echo.
pause
exit /b %EXIT_CODE%
