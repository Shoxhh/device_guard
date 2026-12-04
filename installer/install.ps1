# DeviceGuard o'rnatuvchisi. install.bat orqali (Administrator) ishga tushiring yoki:
#   install.bat yonida kalit.txt bo'lsa (ichida agent kaliti), hech narsa so'ramaydi
#   powershell -ExecutionPolicy Bypass -File install.ps1 -ServerUrl http://192.168.1.10:8800 -AgentKey KALIT
#   powershell -ExecutionPolicy Bypass -File install.ps1 -BotToken 123:ABC -ChatId 123456789
#
# Nima qiladi:
#   1. app\ ni C:\Program Files\DeviceGuard ga nusxalaydi, PATH ga qo'shadi
#   2. C:\ProgramData\DeviceGuard (config, baza, loglar) ga faqat SYSTEM va Administratorlar kira oladi
#   3. config.yaml: -ConfigFile, yonidagi config.yaml, mavjud config yoki namunadan
#      (veb-panel manzili va agent kaliti, panel bo'lmasa Telegram tokeni so'raladi)
#   4. Hozir ulangan qurilmalarni whitelistga qo'shadi (-NoLearn bilan o'tkazib yuboriladi)
#   5. "DeviceGuard" vazifasini SYSTEM nomidan, Windows yonganda ishga tushadigan qilib ro'yxatdan
#      o'tkazadi; jarayon to'xtasa 1 daqiqa ichida qayta ishga tushadi
#   6. Holatni tekshiradi: veb-panelga ulanadi yoki Telegramga test xabar yuboradi
param(
    [string]$ServerUrl,
    [string]$AgentKey,
    [string]$BotToken,
    [string]$ChatId,
    [ValidateSet("log_only", "alert", "block")][string]$Mode = "block",
    [string]$ConfigFile,
    [switch]$NoLearn
)
$ErrorActionPreference = "Stop"
# Markaziy veb-panel (Lightsail). Boshqa server uchun: -ServerUrl https://...
$DefaultServerUrl = "https://16-178-64-113.sslip.io"

function Step($msg) { Write-Host "`n==> $msg" -ForegroundColor Cyan }

$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw "Administrator sifatida ishga tushiring (install.bat ustida o'ng tugma -> Run as administrator)"
}

$Here = $PSScriptRoot
$Src = Join-Path $Here "app"
$Install = Join-Path $env:ProgramFiles "DeviceGuard"
$Data = Join-Path $env:ProgramData "DeviceGuard"
$Exe = Join-Path $Install "deviceguard.exe"
$Cfg = Join-Path $Data "config.yaml"
$TaskName = "DeviceGuard"

if (-not (Test-Path (Join-Path $Src "deviceguard.exe"))) { throw "app\deviceguard.exe topilmadi: $Src" }

Step "Eski nusxani to'xtatish"
if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
}
Get-Process deviceguard -ErrorAction SilentlyContinue | Stop-Process -Force
Start-Sleep -Seconds 1

Step "Fayllarni nusxalash: $Install"
# eski jarayon fayllarni bir necha soniya band qilib turishi mumkin: bir necha marta urinamiz
for ($i = 1; $i -le 10; $i++) {
    robocopy $Src $Install /MIR /NFL /NDL /NJH /NJS /R:2 /W:1 | Out-Null
    if ($LASTEXITCODE -lt 8) { break }
    if ($i -eq 10) { throw "robocopy xatosi: $LASTEXITCODE" }
    Start-Sleep -Seconds 3
}
$machinePath = [Environment]::GetEnvironmentVariable("Path", "Machine")
if (($machinePath -split ";") -notcontains $Install) {
    [Environment]::SetEnvironmentVariable("Path", "$machinePath;$Install", "Machine")
}
$env:Path = "$env:Path;$Install"

Step "Ma'lumotlar papkasi va ruxsatlar: $Data"
New-Item -ItemType Directory -Force (Join-Path $Data "logs") | Out-Null
# Faqat SYSTEM (S-1-5-18) va Administrators (S-1-5-32-544); SID'lar Windows tiliga bog'liq emas (NFR-03).
# Ruxsat faqat papkaga beriladi; ichidagi fayllar /reset bilan papkadan meros oladi
# ((OI)(CI) fayllarga qo'llanmaydi - /T bilan berilsa fayl ruxsatsiz qolib, baza ochilmaydi).
icacls $Data /inheritance:r /grant:r "*S-1-5-18:(OI)(CI)F" "*S-1-5-32-544:(OI)(CI)F" /Q | Out-Null
if ($LASTEXITCODE) { throw "icacls xatosi" }
if (Get-ChildItem $Data -Force) {
    icacls "$Data\*" /reset /T /C /Q | Out-Null
    if ($LASTEXITCODE) { throw "icacls /reset xatosi" }
}

Step "Konfiguratsiya: $Cfg"
$utf8 = New-Object System.Text.UTF8Encoding($false)
$besideCfg = Join-Path $Here "config.yaml"
# Kalit: -AgentKey yoki o'rnatuvchi yonidagi kalit.txt (ochiq zip'ga kalit qo'yilmaydi)
$keyFile = Join-Path $Here "kalit.txt"
if (-not $AgentKey -and (Test-Path $keyFile)) {
    $AgentKey = ([IO.File]::ReadAllText($keyFile)).Trim()
    Write-Host "  agent kaliti kalit.txt dan olindi"
}
if ($ConfigFile) {
    Copy-Item $ConfigFile $Cfg -Force
    Write-Host "  $ConfigFile dan olindi"
} elseif (Test-Path $besideCfg) {
    Copy-Item $besideCfg $Cfg -Force
    Write-Host "  o'rnatuvchi yonidagi config.yaml dan olindi"
} elseif ((Test-Path $Cfg) -and -not $BotToken -and -not $ServerUrl -and -not $AgentKey) {
    Write-Host "  mavjud config saqlandi"
} else {
    if (-not $ServerUrl -and -not $BotToken) {
        $ServerUrl = $DefaultServerUrl
        Write-Host "  veb-panel: $ServerUrl"
    }
    if ($ServerUrl -and -not $AgentKey) { $AgentKey = Read-Host "Agent kaliti (serverdagi server.agent_key)" }
    if (-not $ServerUrl -and -not $BotToken) {
        $BotToken = Read-Host "Telegram bot tokeni (BotFather), bo'sh qoldirsangiz faqat log"
    }
    if ($BotToken -and -not $ChatId) {
        $ChatId = Read-Host "Telegram chat_id (bilmasangiz bo'sh qoldiring - botga /start yozib, keyin aniqlaymiz)"
    }
    $text = [IO.File]::ReadAllText((Join-Path $Here "config.example.yaml"))
    $text = $text.Replace("mode: alert ", "mode: $Mode ")
    if ($ServerUrl) {
        $text = $text.Replace("enabled: false             # veb-panel", "enabled: true              # veb-panel")
        $text = $text.Replace("http://SERVER_IP:8800", $ServerUrl.TrimEnd("/"))
        $text = $text.Replace("AGENT_KALITI_SHU_YERGA", $AgentKey)
    }
    if ($BotToken) { $text = $text.Replace("BOT_TOKEN_SHU_YERGA", $BotToken) }
    if ($ChatId) { $text = $text.Replace("ADMIN_CHAT_ID", $ChatId) }
    [IO.File]::WriteAllText($Cfg, $text, $utf8)
    if ($BotToken -and -not $ChatId) {
        Write-Host "  Telegramda botingizga /start yozing, keyin Enter bosing..." -ForegroundColor Yellow
        [void](Read-Host)
        & $Exe -c $Cfg alert chat-id
        $ChatId = Read-Host "Yuqoridagi chat_id ni kiriting"
        $text = $text.Replace("ADMIN_CHAT_ID", $ChatId)
        [IO.File]::WriteAllText($Cfg, $text, $utf8)
    }
}

# Kalit berilgan bo'lsa (kalit.txt yoki -AgentKey), qaysi config bo'lmasin veb-panelni yoqib,
# kalit, manzil va rejimni yozib qo'yamiz: eski yoki namunadagi qiymatlar qolib ketmasin.
if ($AgentKey -and -not $BotToken) {
    if (-not $ServerUrl) { $ServerUrl = $DefaultServerUrl }
    $t = [IO.File]::ReadAllText($Cfg)
    $t = [regex]::Replace($t, '(?m)^(\s*agent_key:\s*)"[^"]*"', '${1}"' + $AgentKey + '"')
    $t = [regex]::Replace($t, '(?m)^(\s*url:\s*)"[^"]*"', '${1}"' + $ServerUrl.TrimEnd("/") + '"')
    $t = [regex]::Replace($t, '(?m)^(\s*enabled:\s*)false(\s*# veb-panel)', '${1}true$2')
    $t = [regex]::Replace($t, '(?m)^(\s*mode:\s*)(log_only|alert|block)\b', '${1}' + $Mode)
    [IO.File]::WriteAllText($Cfg, $t, $utf8)
    Write-Host "  veb-panel: $ServerUrl, rejim: $Mode"
}

# Bundan keyin deviceguard.exe stderr'ga log yozadi; PowerShell 5.1 buni xato deb to'xtamasin
$ErrorActionPreference = "Continue"

if (-not $NoLearn) {
    Step "Hozir ulangan qurilmalarni whitelistga qo'shish (ishonchli deb)"
    # pywin32 chiqishda zararsiz "releasing IUnknown" xabarlarini chiqaradi: ularni yashiramiz
    & $Exe -c $Cfg whitelist learn 2>&1 | ForEach-Object { "$_" } | Where-Object { $_ -notmatch 'releasing IUnknown' }
}

Step "Avtomatik ishga tushish (SYSTEM nomidan, Windows yonganda)"
$action = New-ScheduledTaskAction -Execute $Exe -Argument "-c `"$Cfg`" run" -WorkingDirectory $Data
$triggers = @(
    (New-ScheduledTaskTrigger -AtStartup),
    # jarayon o'ldirilsa 1 daqiqada qayta ishga tushadi; nusxa ishlayotgan bo'lsa e'tiborsiz qoladi.
    # (RestartCount faqat vazifa ishga tusha olmaganda ishlaydi, dastur yiqilganda emas)
    (New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes 1))
)
$settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$taskPrincipal = New-ScheduledTaskPrincipal -UserId "SYSTEM" -LogonType ServiceAccount -RunLevel Highest
Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $triggers -Settings $settings `
    -Principal $taskPrincipal -Description "DeviceGuard: begona USB qurilmalarni aniqlash" -Force `
    -ErrorAction Stop | Out-Null
Start-ScheduledTask -TaskName $TaskName

Step "Tekshirish"
Start-Sleep -Seconds 5
$proc = Get-Process deviceguard -ErrorAction SilentlyContinue
if ($proc) { Write-Host "  Monitor ishlayapti (PID $($proc.Id -join ', '))" -ForegroundColor Green }
else { Write-Warning "Monitor ishga tushmadi: $Data\logs\deviceguard.log ni ko'ring" }
& $Exe -c $Cfg status
if (Select-String -Path $Cfg -Pattern "enabled: true\s+# veb-panel" -Quiet) {
    & $Exe -c $Cfg web test
    if ($LASTEXITCODE) { Write-Warning "Veb-panelga ulanib bo'lmadi (manzil, agent kaliti, firewall yoki server ishlayotganini tekshiring)" }
} else {
    & $Exe -c $Cfg alert test
    if ($LASTEXITCODE) { Write-Warning "Telegram test xabari yuborilmadi (token/chat_id yoki internetni tekshiring)" }
}

Write-Host "`nDeviceGuard o'rnatildi." -ForegroundColor Green
Write-Host "  Buyruqlar (Administrator terminalda): deviceguard status | scan | events --last 24h | report"
Write-Host "  O'chirish: uninstall.bat"
