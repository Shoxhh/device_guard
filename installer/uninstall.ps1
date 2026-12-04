# DeviceGuard'ni o'chirish. -RemoveData berilsa baza, loglar va config ham o'chiriladi.
# -KeepFiles: dastur fayllarini o'chirmaydi (Setup.exe o'chiruvchisi o'zi o'chiradi)
param([switch]$RemoveData, [switch]$KeepFiles)
$ErrorActionPreference = "Stop"

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Administrator sifatida ishga tushiring"
}
$Install = Join-Path $env:ProgramFiles "DeviceGuard"
$Data = Join-Path $env:ProgramData "DeviceGuard"

if (Get-ScheduledTask -TaskName DeviceGuard -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName DeviceGuard -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName DeviceGuard -Confirm:$false
}
Get-Process deviceguard -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1
if (-not $KeepFiles) { Remove-Item -Recurse -Force $Install -ErrorAction SilentlyContinue }

$machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
$newPath = ($machinePath -split ";" | Where-Object { $_ -and $_ -ne $Install }) -join ";"
[Environment]::SetEnvironmentVariable("Path", $newPath, "Machine")

if ($RemoveData) {
    Remove-Item -Recurse -Force $Data -ErrorAction SilentlyContinue
    Write-Host "DeviceGuard va barcha ma'lumotlar o'chirildi"
} else {
    Write-Host "DeviceGuard o'chirildi. Baza, loglar va config saqlandi: $Data"
}
