# Kali'dagi o'zgargan kodni VM'dagi o'rnatilgan DeviceGuard'ga qayta o'rnatish (Administrator PowerShell):
#   powershell -ExecutionPolicy Bypass -File \\host.lan\Data\lab\redeploy.ps1 [-Mode block] [-SkipTests]
# Kod -> C:\deviceguard -> build (pytest + PyInstaller) -> install.ps1 (mavjud config va whitelist saqlanadi).
param(
    [ValidateSet("", "log_only", "alert", "block")][string]$Mode = "",
    [switch]$SkipTests
)
$ErrorActionPreference = "Stop"
$Src = "\\host.lan\Data"
$Work = "C:\deviceguard"
$Cfg = "C:\ProgramData\DeviceGuard\config.yaml"

Write-Host "==> Kod: $Src -> $Work" -ForegroundColor Cyan
robocopy $Src $Work /MIR /NFL /NDL /NJH /NJS /XD .git .venv .venv-build build dist __pycache__ .pytest_cache vm-results /XF config.yaml | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy xatosi: $LASTEXITCODE" }

Write-Host "==> Build" -ForegroundColor Cyan
$env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + $env:Path
$buildArgs = @("-NoProfile", "-ExecutionPolicy", "Bypass", "-File", "$Work\packaging\build.ps1")
if ($SkipTests) { $buildArgs += "-SkipTests" }
& powershell @buildArgs
if ($LASTEXITCODE) { throw "build xatosi" }

$zip = Get-ChildItem "$Work\dist\DeviceGuard-*-win64.zip" | Select-Object -First 1
$pkg = "C:\Users\Public\DeviceGuard-pkg"
Remove-Item -Recurse -Force $pkg -ErrorAction SilentlyContinue
Expand-Archive $zip.FullName $pkg

Write-Host "==> O'rnatish (config va whitelist saqlanadi)" -ForegroundColor Cyan
& powershell -NoProfile -ExecutionPolicy Bypass -File "$pkg\install.ps1" -NoLearn

if ($Mode) {
    Write-Host "==> Rejim: $Mode" -ForegroundColor Cyan
    $text = [IO.File]::ReadAllText($Cfg) -replace '(?m)^(\s*mode:\s*)\w+', "`${1}$Mode"
    [IO.File]::WriteAllText($Cfg, $text, (New-Object System.Text.UTF8Encoding($false)))
    Stop-ScheduledTask -TaskName DeviceGuard -ErrorAction SilentlyContinue
    Get-Process deviceguard -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Start-ScheduledTask -TaskName DeviceGuard
}
Start-Sleep -Seconds 5
& "C:\Program Files\DeviceGuard\deviceguard.exe" status
