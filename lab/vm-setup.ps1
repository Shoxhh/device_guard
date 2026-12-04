# Sinov VM'ida avtomatik bajariladi (dockurr: C:\OEM\install.bat -> shu skript, Administrator):
#   Python o'rnatish -> deviceguard.exe build -> installer\install.ps1 -> tekshiruvlar.
# Natijalar (log, tayyor zip) Kali'dagi lab\vm-results\ ga (\\host.lan\Data) ko'chiriladi.
# Qayta sinash: powershell -ep bypass -f \\host.lan\Data\lab\vm-setup.ps1 -Source \\host.lan\Data
param([string]$Source = "C:\OEM\device-guard")
$ErrorActionPreference = "Continue"
$Oem = "C:\OEM"
$Work = "C:\deviceguard"
$PyVer = "3.12.8"
Remove-Item -Recurse -Force "$Oem\results" -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$Oem\results" | Out-Null
Start-Transcript -Path "$Oem\results\vm-setup.log" -Force | Out-Null

function Step($msg) { Write-Host "`n===== $(Get-Date -Format HH:mm:ss) $msg" }
function Check($name, $ok, $detail = "") {
    $res = if ($ok) { "PASS" } else { "FAIL" }
    "$res  $name  $detail" | Tee-Object -Append "$Oem\results\checks.txt"
}

function Publish {
    # natijalarni Kali'ga (\\host.lan\Data\lab\vm-results) - share hali tayyor bo'lmasa qayta uriniladi
    for ($i = 0; $i -lt 30; $i++) {
        if (Test-Path "\\host.lan\Data\lab") {
            New-Item -ItemType Directory -Force "\\host.lan\Data\lab\vm-results" | Out-Null
            Copy-Item "$Oem\results\*" "\\host.lan\Data\lab\vm-results\" -Force -Recurse
            return
        }
        Start-Sleep -Seconds 10
    }
}

try {
    Step "Internetni kutish"
    for ($i = 0; $i -lt 60; $i++) {
        try { Invoke-WebRequest "https://pypi.org" -UseBasicParsing -TimeoutSec 15 | Out-Null; break }
        catch { Start-Sleep -Seconds 10 }
    }
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12

    Step "Python $PyVer"
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + $env:Path
    $exe = "$env:TEMP\python-$PyVer-amd64.exe"
    for ($i = 0; $i -lt 5 -and -not (Test-Path $exe) -and -not (Get-Command python -ErrorAction SilentlyContinue); $i++) {
        try { Invoke-WebRequest "https://www.python.org/ftp/python/$PyVer/python-$PyVer-amd64.exe" -OutFile $exe -UseBasicParsing }
        catch { Remove-Item $exe -ErrorAction SilentlyContinue; Start-Sleep -Seconds 15 }
    }
    if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
        Start-Process $exe -Wait -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1 Include_test=0"
    }
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + $env:Path
    python --version
    Check "python" ($LASTEXITCODE -eq 0)

    Step "Build (packaging\build.ps1)"
    robocopy $Source $Work /MIR /XD .git .venv .venv-build vm-results build dist __pycache__ .pytest_cache src\deviceguard.egg-info /XF config.yaml /NFL /NDL /NJH /NJS | Out-Null
    Set-Location $Work
    powershell -NoProfile -ExecutionPolicy Bypass -File packaging\build.ps1
    Check "pytest + build" ($LASTEXITCODE -eq 0)
    if ($LASTEXITCODE) {   # testlar yiqilsa ham o'rnatishni sinash uchun testsiz build
        powershell -NoProfile -ExecutionPolicy Bypass -File packaging\build.ps1 -SkipTests
    }
    $zip = Get-ChildItem "$Work\dist\DeviceGuard-*-win64.zip" -ErrorAction SilentlyContinue | Select-Object -First 1
    Check "build zip" ($null -ne $zip) "$zip"
    if (-not $zip) { throw "build muvaffaqiyatsiz" }
    Copy-Item $zip.FullName "$Oem\results\"

    Step "O'rnatish (toza papkadan, foydalanuvchi kabi)"
    $pkg = "C:\Users\Public\DeviceGuard-pkg"
    Remove-Item -Recurse -Force $pkg -ErrorAction SilentlyContinue
    Expand-Archive $zip.FullName $pkg
    powershell -NoProfile -ExecutionPolicy Bypass -File "$pkg\install.ps1" -ConfigFile "$Oem\config.yaml"

    Step "Tekshiruvlar"
    $dg = "C:\Program Files\DeviceGuard\deviceguard.exe"
    Check "exe o'rnatildi" (Test-Path $dg)
    $task = Get-ScheduledTask -TaskName DeviceGuard -ErrorAction SilentlyContinue
    Check "vazifa ro'yxatda (FR-10)" ($null -ne $task) "$($task.State)"
    Start-Sleep -Seconds 10
    $p1 = Get-Process deviceguard -ErrorAction SilentlyContinue
    Check "monitor ishlayapti" ($null -ne $p1) "PID $($p1.Id)"
    & $dg status
    & $dg scan
    Check "scan (WMI)" ($LASTEXITCODE -eq 0)
    $acl = (Get-Acl "C:\ProgramData\DeviceGuard").Access | ForEach-Object { $_.IdentityReference.Value }
    Check "ProgramData faqat SYSTEM+Administrators (NFR-03)" (-not ($acl -match "Users|Everyone|Authenticated")) ($acl -join ", ")
    $second = Start-Process $dg -ArgumentList "run" -PassThru -WindowStyle Hidden
    $null = $second.Handle      # busiz PowerShell ExitCode'ni bermaydi
    if (-not $second.WaitForExit(15000)) { $second.Kill(); $code = "hali ishlayapti" } else { $code = $second.ExitCode }
    Check "ikkinchi nusxa ishga tushmaydi" ($code -eq 3) "exit=$code"

    Step "TC-07: jarayon o'ldirilsa qayta ishga tushadi"
    Get-Process deviceguard -ErrorAction SilentlyContinue | Stop-Process -Force
    $back = $false
    for ($i = 0; $i -lt 18 -and -not $back; $i++) {       # takroriy trigger har 1 daqiqada
        Start-Sleep -Seconds 10
        $back = $null -ne (Get-Process deviceguard -ErrorAction SilentlyContinue)
    }
    Check "TC-07 qayta ishga tushdi" $back "$(($i) * 10) s"

    Copy-Item "C:\ProgramData\DeviceGuard\logs\deviceguard.log" "$Oem\results\" -ErrorAction SilentlyContinue
} catch {
    Write-Host "XATO: $_"
    Check "vm-setup" $false "$_"
} finally {
    Get-ChildItem "$Oem\results\*.txt", "$Oem\results\*.log" | ForEach-Object {   # Kali'da o'qish uchun UTF-8
        $t = Get-Content $_.FullName -Raw; [IO.File]::WriteAllText($_.FullName, $t, (New-Object Text.UTF8Encoding($false)))
    }
    Get-Date | Out-File -Encoding ascii "$Oem\results\DONE"
    Stop-Transcript | Out-Null
    Publish
}
