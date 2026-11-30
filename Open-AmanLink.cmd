@echo off
setlocal
powershell.exe -NoLogo -NoProfile -ExecutionPolicy Bypass -File "%~dp0open-amanlink.ps1" %*
if errorlevel 1 (
    echo.
    echo Failed to start AmanLink. Check the message above.
    pause
    exit /b 1
)
