# Veb-panel sinovi: VM'dagi DeviceGuard'ni yangilab, Kali'dagi panel serveriga ulaydi (Administrator PowerShell):
#   powershell -ExecutionPolicy Bypass -File \\host.lan\Data\lab\web-test.ps1 [-ServerUrl http://172.17.0.1:8800]
# Agent kaliti: Kali'da `packaging/server.sh key > lab/vm-results/agent_key.txt` (git'ga tushmaydi).
# Natija: \\host.lan\Data\lab\vm-results\web-test.log va web-test.done
param(
    [string]$ServerUrl = "http://172.17.0.1:8800",
    [switch]$SkipBuild
)
$Out = "\\host.lan\Data\lab\vm-results"
$Log = "$Out\web-test.log"
Remove-Item "$Out\web-test.done" -ErrorAction SilentlyContinue
Start-Transcript -Path $Log -Force | Out-Null
$ErrorActionPreference = "Continue"
$Exe = "C:\Program Files\DeviceGuard\deviceguard.exe"
$Cfg = "C:\ProgramData\DeviceGuard\config.yaml"
try {
    $key = (Get-Content "$Out\agent_key.txt" -Raw).Trim()
    if (-not $key) { throw "agent_key.txt bo'sh" }

    if (-not $SkipBuild) {
        & powershell -NoProfile -ExecutionPolicy Bypass -File "\\host.lan\Data\lab\redeploy.ps1"
        if ($LASTEXITCODE) { throw "redeploy xatosi: $LASTEXITCODE" }
    }

    Write-Host "==> config.yaml: web -> $ServerUrl" -ForegroundColor Cyan
    $text = [IO.File]::ReadAllText($Cfg)
    $text = [regex]::Replace($text, '(?ms)^web:.*?(?=^\S|\z)', '')
    $text = $text.TrimEnd() + "`r`n`r`nweb:`r`n  enabled: true              # veb-panel agenti`r`n" +
            "  url: `"$ServerUrl`"`r`n  agent_key: `"$key`"`r`n  sync_seconds: 5`r`n"
    [IO.File]::WriteAllText($Cfg, $text, (New-Object System.Text.UTF8Encoding($false)))

    Write-Host "==> Ulanishni tekshirish" -ForegroundColor Cyan
    & $Exe -c $Cfg web test
    Write-Host "web test exit=$LASTEXITCODE"

    Write-Host "==> Monitorni qayta ishga tushirish" -ForegroundColor Cyan
    Stop-ScheduledTask -TaskName DeviceGuard -ErrorAction SilentlyContinue
    Get-Process deviceguard -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Seconds 2
    Start-ScheduledTask -TaskName DeviceGuard
    Start-Sleep -Seconds 15
    & $Exe -c $Cfg status
    Write-Host "==> Log (veb-panel)" -ForegroundColor Cyan
    Get-Content "C:\ProgramData\DeviceGuard\logs\deviceguard.log" -Tail 40 |
        Select-String -Pattern "Veb-panel|veb-panel|ishga tushdi|Boshlang'ich|ERROR|Traceback" | ForEach-Object { $_.Line }
} catch {
    Write-Host "XATO: $_" -ForegroundColor Red
} finally {
    Stop-Transcript | Out-Null
    Set-Content "$Out\web-test.done" (Get-Date -Format s)
}
