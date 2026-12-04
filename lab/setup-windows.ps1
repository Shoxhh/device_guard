# DeviceGuard'ni sinov VM'iga o'rnatish/yangilash (Administrator PowerShell'da ishga tushiring):
#   powershell -ExecutionPolicy Bypass -File \\host.lan\Data\lab\setup-windows.ps1
# Qayta ishga tushirilsa, kodni yangilaydi (Kali'dagi o'zgarishlar -> VM).
$ErrorActionPreference = "Stop"
$Src = "\\host.lan\Data"
$Dst = "C:\deviceguard"
$PyVer = "3.12.8"

if (-not (Get-Command python -ErrorAction SilentlyContinue) -or
    -not ((python --version 2>&1) -match "^Python 3")) {
    Write-Host "Python $PyVer o'rnatilmoqda..."
    $exe = "$env:TEMP\python-$PyVer-amd64.exe"
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    Invoke-WebRequest "https://www.python.org/ftp/python/$PyVer/python-$PyVer-amd64.exe" -OutFile $exe
    Start-Process $exe -Wait -ArgumentList "/quiet InstallAllUsers=1 PrependPath=1 Include_test=0"
    $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + $env:Path
}

Write-Host "Kod nusxalanmoqda: $Src -> $Dst"
robocopy $Src $Dst /MIR /XD .git .venv __pycache__ .pytest_cache *.egg-info /XF config.yaml /NFL /NDL /NJH /NJS | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy xatosi: $LASTEXITCODE" }

# config.yaml VM'da tahrirlangan bo'lsa saqlanadi; yo'q bo'lsa Kali'dagisi (token bilan) yoki namuna olinadi
if (-not (Test-Path "$Dst\config\config.yaml")) {
    $cfg = if (Test-Path "$Src\config\config.yaml") { "$Src\config\config.yaml" } else { "$Dst\config\config.example.yaml" }
    Copy-Item $cfg "$Dst\config\config.yaml"
}

python -m pip install --quiet --upgrade pip
python -m pip install --quiet -e "$Dst[dev]"
Write-Host "Tayyor. Sinash:  cd $Dst; deviceguard status; deviceguard scan; deviceguard run"
