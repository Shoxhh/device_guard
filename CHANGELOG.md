# O'zgarishlar tarixi

Format: [Keep a Changelog](https://keepachangelog.com/), versiyalash: [SemVer](https://semver.org/).

## [Unreleased]

## [0.4.1] - 2026-12-05

### Qo'shildi
- **Panelda "Hisobotlar" bo'limi**: davr (bugun / 7 / 30 / 90 kun yoki sana), guruh va kompyuter bo'yicha filtr;
  kompyuterlar bo'yicha jamlanma, eng ko'p uchragan begona qurilmalar, hodisalar, fleshkadagi fayl faoliyati va
  adminlar amallari. Har bir jadval Excel uchun CSV (`/api/report.csv?kind=events|files|computers|audit`, `;` ajratgich,
  UTF-8 BOM, formula in'ektsiyasidan himoyalangan) va "Chop etish / PDF"
- **Adminlar amallari jurnali** (`audit` jadvali): kirish, muvaffaqiyatsiz kirish, ruxsat/rad, kod olish/bekor qilish,
  guruh va kompyuter o'zgarishlari, parol almashtirish, kompyuter ulanishi, hisobot yuklab olish. Oddiy admin faqat
  o'z amallarini, bosh admin hammasini ko'radi
- **Fayl faoliyati serverga**: agent fleshkadagi fayl hodisalarini (yozildi, nusxalandi, o'chirildi; hajmi, SHA-256)
  ham panelga yuboradi (`files` jadvali). Eski server bu maydonni e'tiborsiz qoldiradi. Savatga o'chirish
  (.Trash, $RECYCLE.BIN) endi "o'chirildi" deb yoziladi; Linux xizmati (root) barcha /home/* papkalarini kuzatadi
- **Linux agenti o'rnatuvchisi** (Ubuntu 22.04/24.04, Debian 12, Kali, Mint): `deviceguard-<versiya>-linux.tar.gz`,
  `sudo ./deviceguard/install.sh --code XXXX-XXXX`. systemd xizmati, `/etc/deviceguard` va `/var/lib/deviceguard`
  faqat root uchun (kalit 0600), boshlang'ich rejim `alert`. Kerak bo'lsa python3 va python3-venv ni o'zi o'rnatadi
  (avval `apt-get update`; dnf/yum/zypper/pacman ham). Panelda kod yonida "Linux buyrug'i" tugmasi, `/download/linux`
- **Paneldan yuklab olish havolasi**: "Ulanish kodi olish" kod yozilgan havolani nusxalaydi
  (`/download/windows?code=...`). Yuklangan fayl nomida kod bor (`DeviceGuard-Setup-0.4.0_XXXX-XXXX.exe`),
  o'rnatuvchi uni o'zi to'ldiradi. Fayl `server.downloads` papkasidan beriladi, bo'lmasa `server.download_url` ga yo'naltiriladi
- **Bitta Next-Next o'rnatuvchi** `DeviceGuard-Setup-<versiya>.exe` (Inno Setup): ichida sir yo'q,
  ochiq GitHub Releases'ga qo'yiladi. O'rnatishda paneldagi **ulanish kodi** so'raladi va oldindan
  tekshiriladi; jim o'rnatish: `/VERYSILENT /CODE=XXXX-XXXX`. "Ilovalar" ro'yxatidan o'chiriladi
- **Ulanish kodi va har kompyuterga alohida kalit**: umumiy `agent_key` ni qo'lda ko'chirish shart emas.
  `deviceguard enroll KOD`, kalit `agent.key` da; kompyuter paneldan o'chirilsa kaliti bekor bo'ladi
- **Admin ro'yxatdan o'tishi va guruhlar**: yangi adminlar faqat o'z guruhlarini ko'radi; bosh admin
  "Adminlar" sahifasida bloklaydi va parolini tiklaydi
- Panelning yangi dizayni: chap menyu, qorong'i rejim, 24 soatlik grafik, qidiruv va filtrlar
- Markaziy veb-panel (`deviceguard server`): DeviceGuard o'rnatilgan barcha kompyuterlar, ularning
  holati (onlayn/oflayn), qurilmalari va hodisalari bitta sahifada. Begona qurilmaga ruxsat berish,
  ruxsat + fayl kuzatuvi va rad etish paneldan bajariladi. Kompyuterlar serverga `web:` sozlamasi
  orqali ulanadi, aloqa bo'lmasa hodisalar navbatda kutadi. `deviceguard web test`,
  `server --new-key`, `server --hash-password`. O'rnatuvchida `-ServerUrl` va `-AgentKey`.
  Hujjat: `docs/09-web-panel.md`
- Panel serveri Docker'da: `packaging/server.sh init|start|key|passwd` (doimiy, `--restart unless-stopped`)
- `lab/web-test.ps1`: VM'dagi DeviceGuard'ni yangilab, Kali'dagi panelga ulash sinovi
- `block` rejimi (FR-05, TC-08): begona qurilma admin ruxsat bermaguncha o'chiriladi
  (Windows: `pnputil /disable-device`, Linux: sysfs `authorized`); Telegram'da "Ruxsat berish"
  qurilmani yoqadi, rad etilgani o'chiq qoladi. Bloklanganlar `blocked.json` da saqlanadi
- `lab/redeploy.ps1`: Kali'dagi kodni VM'dagi o'rnatilgan DeviceGuard'ga qayta o'rnatish

### Tuzatildi
- `lab/vm.sh`: VM ishlayotganda ulangan USB qurilmalar passthrough bo'lmasdi
  (`/dev/bus/usb` bind mount + cgroup qoidasi, qurilma yo'li bo'yicha ulash, Kali'da avtomatik unmount)

## [0.3.0] - 2026-12-02

### Qo'shildi
- Telegram ogohlantirish, internet yo'q bo'lsa navbat va har 30 soniyada qayta urinish (FR-06, FR-11)
- Email ogohlantirish (SMTP + STARTTLS, Gmail App Password)
- CLI: alert chat-id / test / flush
- Telegram tugmalari: Ruxsat berish / Rad etish / Ruxsat + fayllarni kuzatish (FR-08)
- Fayl auditi: USB'dagi yaratish/o'zgartirish/o'chirish/nomlash, USB <-> kompyuter nusxalashni SHA-256 bilan aniqlash
- Hisobot: `deviceguard report` (matn, HTML, JSON), uzilganda Telegramga sessiya xulosasi
- Telegram bot buyruqlari: /devices (qurilma bo'yicha hisobot + HTML), /report 24h|7d, fayl kuzatuvini botdan yoqish
- Windows paketi: PyInstaller `.exe` (build.ps1, GitHub Actions), `install.bat`/`install.ps1`/`uninstall`
- Avtomatik ishga tushish: Task Scheduler (SYSTEM, boot), qayta tiklanish, bitta nusxa himoyasi, log fayl (rotatsiya)
- SYSTEM nomidan ishlaganda konsol foydalanuvchisini aniqlash; barcha profillar papkalarini auditlash
- Linux backend (sysfs) - Windows'siz to'liq sinash uchun
- Loyiha hujjatlari (SRS, arxitektura, tahdidlar modeli, o'rnatish, qo'llanma, test rejasi)
- Konfiguratsiya namunasi

## [0.1.0] - 2026-12-02
### Qo'shildi
- WMI orqali USB qurilma ulanish/uzilishini real vaqtda aniqlash, boshlang'ich skanerlash
- PnP yozuvlarini fizik qurilmaga guruhlash (VID, PID, serial, klasslar)
- Siyosat: whitelist + klass qoidalari (INFO / HIGH / CRITICAL), rejimlar log_only/alert/block
- SQLite baza (devices, whitelist, events) va hash-zanjirli JSON log
- CLI: run, scan, status, whitelist list/add/remove/learn, events, verify-log
- Kali Linux uchun Windows sinov VM'i (lab/)
