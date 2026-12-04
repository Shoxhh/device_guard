@echo off
rem DeviceGuard'ni o'chirish (ma'lumotlar saqlanadi). Hammasini o'chirish: uninstall.ps1 -RemoveData
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath '%~f0'"
    exit /b
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0uninstall.ps1"
pause
