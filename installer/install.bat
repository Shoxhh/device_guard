@echo off
rem DeviceGuard o'rnatuvchisi: ikki marta bosing (Administrator huquqi so'raladi)
net session >nul 2>&1
if errorlevel 1 (
    powershell -NoProfile -Command "Start-Process -Verb RunAs -FilePath '%~f0'"
    exit /b
)
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
pause
