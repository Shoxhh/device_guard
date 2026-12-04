# DeviceGuard Windows paketini yig'ish (istalgan Windows 10/11 + Python 3.9+ da):
#   powershell -ExecutionPolicy Bypass -File packaging\build.ps1
# Natija: dist\DeviceGuard-<versiya>-win64.zip  (Python o'rnatilmagan kompyuterda ham ishlaydi)
param([switch]$SkipTests)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$Version = (Select-String -Path src\deviceguard\__init__.py -Pattern '__version__ = "(.+)"').Matches[0].Groups[1].Value
$Venv = Join-Path $Root ".venv-build"
if (-not (Test-Path $Venv)) { python -m venv $Venv }
$Py = Join-Path $Venv "Scripts\python.exe"

& $Py -m pip install --quiet --upgrade pip
& $Py -m pip install --quiet ".[dev]" pyinstaller
if ($LASTEXITCODE) { throw "pip install xatosi" }

if (-not $SkipTests) {
    & $Py -m pytest -q
    if ($LASTEXITCODE) { throw "Testlar o'tmadi" }
}

Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
& $Py -m PyInstaller --noconfirm --clean --onedir --console --name deviceguard `
    --collect-submodules watchdog --collect-submodules win32com --collect-data certifi `
    --hidden-import wmi --hidden-import pythoncom --hidden-import pywintypes `
    packaging\entry.py
if ($LASTEXITCODE) { throw "PyInstaller xatosi" }

& dist\deviceguard\deviceguard.exe --version
if ($LASTEXITCODE) { throw "deviceguard.exe ishga tushmadi" }

$Pkg = "dist\DeviceGuard-$Version-win64"
New-Item -ItemType Directory -Force $Pkg | Out-Null
Copy-Item -Recurse dist\deviceguard "$Pkg\app"
Copy-Item installer\* $Pkg
Copy-Item config\config.example.yaml $Pkg
Copy-Item README.md, LICENSE, CHANGELOG.md $Pkg
Compress-Archive -Path "$Pkg\*" -DestinationPath "$Pkg.zip" -Force
Write-Host "Tayyor: $Pkg.zip"

# Next-Next o'rnatuvchi (Inno Setup): dist\DeviceGuard-Setup-<versiya>.exe
$Iscc = @(
    (Get-Command iscc.exe -ErrorAction SilentlyContinue).Source,
    "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe", "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
    "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
    "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe"
) | Where-Object { $_ -and (Test-Path $_) } | Select-Object -First 1
if (-not $Iscc) {
    Write-Warning "Inno Setup topilmadi: Setup.exe yig'ilmadi (o'rnatish: choco install innosetup -y)"
} else {
    & $Iscc /Q "/DAppVersion=$Version" "/DBuildDir=$Root\dist\deviceguard" "/DOutputDir=$Root\dist" installer\DeviceGuard.iss
    if ($LASTEXITCODE) { throw "Inno Setup xatosi" }
    Write-Host "Tayyor: dist\DeviceGuard-Setup-$Version.exe"
}
