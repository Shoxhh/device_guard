# 04. O'rnatish va sozlash

## 1. Tayyor paket bilan (tavsiya etiladi)

Talablar: Windows 10/11 yoki Server 2016+, Administrator huquqi. **Python kerak emas.**

1. `DeviceGuard-<versiya>-win64.zip` ni oching.
2. Ishonchli qurilmalarni ulang (ular whitelistga avtomatik qo'shiladi).
3. `install.bat` ustida ikki marta bosing va UAC so'roviga "Ha" deb javob bering.
4. Telegram bot tokeni va `chat_id` so'raladi. `chat_id` ni bilmasangiz bo'sh qoldiring:
   botga `/start` yozganingizdan keyin o'rnatuvchi uni o'zi topadi.
5. Oxirida Telegramga test xabar keladi.

**Ko'p kompyuterga o'rnatish:** tayyor `config.yaml` ni `install.bat` yoniga qo'ying.
Shunda hech narsa so'ralmaydi. Jimgina o'rnatish:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -ConfigFile \\server\share\config.yaml
powershell -ExecutionPolicy Bypass -File install.ps1 -BotToken 123:ABC -ChatId 123456789 -NoLearn
```

### O'rnatuvchi nima qiladi

| Qadam | Natija |
|---|---|
| Dastur | `C:\Program Files\DeviceGuard\deviceguard.exe`, tizim PATH'iga qo'shiladi |
| Ma'lumotlar | `C:\ProgramData\DeviceGuard\` (config.yaml, baza, loglar). Faqat SYSTEM va Administrators kira oladi (NFR-03) |
| Whitelist | Hozir ulangan qurilmalar qo'shiladi (`-NoLearn` bilan o'chiriladi) |
| Avtomatik ishga tushish | Task Scheduler'da "DeviceGuard" vazifasi: SYSTEM nomidan, Windows yonganda (FR-10) |
| Qayta tiklanish | Jarayon to'xtasa yoki o'ldirilsa 1 daqiqa ichida qayta ishga tushadi (NFR-02); ikkinchi nusxa ishga tushmaydi |
| Tekshirish | `status` va Telegram test xabari |

Xizmat SYSTEM nomidan ishlaydi. Shunga qaramay, hodisalarda **kompyuterga kirgan foydalanuvchi**
yoziladi, fayl auditi esa barcha foydalanuvchilarning Desktop, Documents va Downloads papkalarini kuzatadi.

### O'chirish

`uninstall.bat` ni ishga tushiring. Baza, loglar va config saqlanib qoladi. Hammasini o'chirish uchun:
`powershell -ExecutionPolicy Bypass -File uninstall.ps1 -RemoveData`

### Yangilash

Yangi zip'dagi `install.bat` ni ishga tushiring. Mavjud config va baza saqlanadi.

## 2. Paketni yig'ish (build)

Istalgan Windows'da, Python 3.9+ o'rnatilgan bo'lsa:

```powershell
powershell -ExecutionPolicy Bypass -File packaging\build.ps1
# natija: dist\DeviceGuard-<versiya>-win64.zip
```

GitHub'da: `v*` tegi push qilinganda yoki qo'lda ishga tushirilganda `.github/workflows/build-windows.yml`
paketni yig'adi va artifact sifatida beradi.

## 3. Manba koddan (ishlab chiqish uchun)

```powershell
git clone https://github.com/Shoxhh/device_guard.git
cd device_guard
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[dev]"
copy config\config.example.yaml config\config.yaml
deviceguard whitelist learn
deviceguard run
```

## 4. Muhim sozlamalar (config.yaml)

| Bo'lim | Kalit | Tavsif |
|---|---|---|
| policy | `mode` | `log_only`, `alert` yoki `block` |
| policy | `allowed_classes`, `critical_classes` | Klass qoidalari (masalan begona `Keyboard` -> CRITICAL) |
| audit | `enabled`, `unknown_devices`, `host_paths` | Fayl faoliyati hisoboti |
| web | `enabled`, `url`, `agent_key` | Kompyuterni markaziy veb-panelga ulash ([09-web-panel.md](09-web-panel.md)) |
| server | `agent_key`, `admin_password`, `port`, `tls_*` | Faqat admin kompyuterida: `deviceguard server` |
| alerts.telegram | `bot_token`, `chat_id` | Telegram ogohlantirish va bot buyruqlari (ixtiyoriy) |
| alerts.email | `smtp_*`, `username`, `password`, `to` | Email (Gmail: App Password) |

O'zgarishdan keyin xizmatni qayta ishga tushiring:
`schtasks /End /TN DeviceGuard` va `schtasks /Run /TN DeviceGuard`.

Kali Linux ichida sinov uchun Windows VM: [07-lab.md](07-lab.md)
