# 08. Haqiqiy Windows'da qo'lda sinash yo'riqnomasi

Bu yo'riqnoma DeviceGuard'ni haqiqiy Windows kompyuterga o'rnatib, barcha asosiy imkoniyatlarni
bosqichma-bosqich sinash uchun. Har bir sinovdan keyin natijani [06-test-plan.md](06-test-plan.md)
jadvaliga yozing.

## 0. Kerakli narsalar

| Narsa | Izoh |
|---|---|
| Windows 10/11 kompyuter | Administrator huquqi bilan. Python kerak emas |
| 2 ta fleshka | Bittasi "ishonchli" (whitelistga qo'shiladi), ikkinchisi "begona" |
| USB klaviatura (ixtiyoriy) | BadUSB / CRITICAL sinovi uchun |
| Telegram | @Deviceshox_bot bilan chat ochiq bo'lsin |
| Paket | `DeviceGuard-0.3.0-win64-ready.zip` (sozlangan, token ichida) yoki `DeviceGuard-0.3.0-win64.zip` (toza) |

> `-ready.zip` ichidagi `config.yaml` da bot tokeningiz bor. Uni boshqalarga bermang.

## 1. Paketni Windows'ga ko'chirish

Istalgan usul: fleshka, Telegram "Saved Messages", Google Drive.
Zip'ni masalan `Desktop\DeviceGuard` papkasiga **oching** (Extract All). Zip ichidan to'g'ridan-to'g'ri
ishga tushirmang.

Ochilgan papkada quyidagilar bo'ladi:

```
app\deviceguard.exe   install.bat   uninstall.bat   install.ps1   uninstall.ps1
config.yaml (faqat -ready)   config.example.yaml   O-RNATISH.txt   README.md
```

## 2. O'rnatish

1. **Ishonchli fleshkani** ulang (sichqoncha va klaviatura allaqachon ulangan). Hozir ulangan
   qurilmalar ishonchli deb whitelistga qo'shiladi.
2. `install.bat` ustida ikki marta bosing -> UAC oynasida **Ha (Yes)**.
3. Windows SmartScreen "Windows protected your PC" desa: **More info -> Run anyway**.
4. Oynada qadamlar ko'rinadi: `==> Fayllarni nusxalash`, `==> Ma'lumotlar papkasi`, ...
   - `-ready.zip` bo'lsa token so'ralmaydi.
   - Toza zip bo'lsa: bot tokeni so'raladi, `chat_id` ni bo'sh qoldirib, botga `/start` yozing va Enter.
5. Oxirida: `Monitor ishlayapti (PID ...)`, `status` jadvali va **Telegramga "DeviceGuard test xabari"**.

**Kutilgan natija:** yashil "DeviceGuard o'rnatildi." yozuvi va Telegram xabari.

## 3. O'rnatilganini tekshirish

**Start** -> `cmd` -> o'ng tugma -> **Run as administrator**:

```
deviceguard status
deviceguard scan
deviceguard whitelist list
```

- `status`: Rejim `alert`, Whitelist N ta yozuv, Log butunligi `OK`, Ogohlantirish `telegram`.
- `scan`: hozir ulangan qurilmalar, hammasi `INFO`.
- **Task Scheduler** (`taskschd.msc`) -> "DeviceGuard" vazifasi: *Running*.
- **Task Manager** -> Details -> `deviceguard.exe` (foydalanuvchi: SYSTEM).

## 4. Sinov stsenariylari

### TC-01. Ishonchli qurilma (ogohlantirish bo'lmasligi kerak)
Ishonchli fleshkani chiqarib, qayta ulang.
**Kutilgan:** Telegram xabari **kelmaydi**. `deviceguard events --last 1h` da `INFO DEVICE_CONNECTED`.

### TC-02. Begona fleshka
Ikkinchi (begona) fleshkani ulang.
**Kutilgan (2-5 soniyada):** Telegramda:

```
🚨 BEGONA QURILMA ANIQLANDI
Kompyuter: ...   Foydalanuvchi: <siz>
Qurilma: ... [DiskDrive, USB]
VID ...., PID ...., serial ...
Xavf darajasi: HIGH
[✅ Ruxsat berish] [⛔ Rad etish]
[👁 Ruxsat + fayllarni kuzatish]
```

Hozircha tugmani **bosmang**: avval fayl auditini sinang (TC-11).

### TC-11. Fayl faoliyati hisoboti (begona fleshka ulanganida)
Begona fleshkalar avtomatik kuzatiladi. Fleshka Explorer'da ochilgan holda:

1. `Documents` dagi biror faylni (masalan `maxfiy.docx`) **fleshkaga nusxalang**.
2. Fleshkadagi biror faylni **Desktop'ga nusxalang**.
3. Fleshkada yangi `test.txt` yarating, keyin nomini `test2.txt` ga o'zgartiring.
4. Fleshkadagi bitta faylni **o'chiring**.
5. Fleshkani chiqaring.

**Kutilgan:** Telegramda "📋 Qurilma sessiyasi tugadi" va ro'yxat:
- `Kompyuter -> USB'ga nusxalandi: ...maxfiy.docx` (xavfli, ma'lumot chiqib ketishi)
- `USB -> kompyuterga nusxalandi: ...`
- `USB'dan o'chirildi: ...`

Administrator cmd'da: `deviceguard report --last 1h --format html -o %USERPROFILE%\Desktop\hisobot.html`
va faylni brauzerda oching: xavfli qatorlar qizil.

> Nusxa faqat Desktop, Documents, Downloads papkalari (barcha foydalanuvchilar) bilan aniqlanadi.

### TC-05. Admin tasdig'i (Telegram tugmasi)
Begona fleshkani qayta ulang -> kelgan xabarda **✅ Ruxsat berish** ni bosing.
**Kutilgan:** xabar "✅ Ruxsat berildi" ga o'zgaradi. Fleshkani chiqarib-ulang: endi xabar kelmaydi.
`deviceguard whitelist list` da `telegram:<username>` bilan ko'rinadi.

Ikkinchi variant: **⛔ Rad etish** -> "Rad etildi", qurilma begona bo'lib qoladi.

### TC-03. Begona klaviatura (BadUSB)
Boshqa USB klaviaturani ulang.
**Kutilgan:** `Xavf darajasi: CRITICAL`.

### Telegram bot buyruqlari
Botga yozing:
- `/devices` -> qurilmalar ro'yxati, har birida **📋** tugmasi -> qurilma hisoboti + HTML fayl.
- Hisobot ostidagi **👁 Fayl kuzatuvini yoqish** -> keyingi ulanishdan fayllari kuzatiladi.
- `/report 24h` -> umumiy hisobot + HTML.
- Boshqa odamning Telegram'idan `/devices` -> javob **bo'lmasligi** kerak.

### TC-06. Internet yo'q paytda
1. Wi-Fi / kabelni uzing.
2. Begona qurilma ulang (Telegram xabari bormaydi).
3. `deviceguard status` -> `navbatda 1 ta`.
4. Internetni ulang. **Kutilgan:** 30 soniya ichida "(kechikkan xabar, ...)" belgili xabar keladi.

### TC-07. Jarayon o'ldirilsa qayta tiklanadi
Task Manager -> Details -> `deviceguard.exe` -> **End task**.
**Kutilgan:** 1 daqiqa ichida yana paydo bo'ladi (yangi PID).

### TC-10 (FR-10). Kompyuter qayta yonganda avtomatik ishga tushish
Kompyuterni qayta yuklang, hech qanday dastur ochmang.
**Kutilgan:** `deviceguard.exe` Task Manager'da bor; begona qurilma ulansa xabar keladi.
Logda yuklanish vaqtidagi foydalanuvchi `(kirilmagan)`, kirgandan keyin esa sizning ismingiz.

### Bitta nusxa
Administrator cmd'da `deviceguard run`.
**Kutilgan:** `DeviceGuard monitori allaqachon ishlayapti` va darhol chiqadi.

### NFR-03. Ruxsatlar
Oddiy (Administrator bo'lmagan) foydalanuvchi bilan kiring va `C:\ProgramData\DeviceGuard` ni oching.
**Kutilgan:** "Access denied". Loglar va bazani oddiy foydalanuvchi ko'ra olmaydi.

### NFR-04. Log butunligi
Administrator: `notepad C:\ProgramData\DeviceGuard\logs\events.jsonl` -> biror qatorda `"HIGH"` ni
`"INFO"` ga o'zgartirib saqlang -> `deviceguard verify-log`.
**Kutilgan:** `BUZILGAN: N-qator`. (Sinovdan keyin o'zgarishni qaytaring.)

## 5. Foydali buyruqlar (Administrator cmd)

| Buyruq | Vazifa |
|---|---|
| `deviceguard status` | Umumiy holat |
| `deviceguard scan` | Hozir ulangan qurilmalar va qaror |
| `deviceguard events --last 24h` | Hodisalar |
| `deviceguard events --severity critical` | Faqat CRITICAL |
| `deviceguard whitelist list` | Ruxsat etilganlar (`audit: kuzatiladi` ustuni bilan) |
| `deviceguard whitelist add 0951 1666 SERIAL` | Qo'lda ruxsat berish |
| `deviceguard whitelist remove <id>` | Ruxsatni olish |
| `deviceguard whitelist audit <id> on` | Qurilma fayllarini kuzatish |
| `deviceguard report --last 7d --format html -o r.html` | Fayl faoliyati hisoboti |
| `deviceguard verify-log` | Log hash-zanjiri |
| `deviceguard alert test` | Telegram test xabari |

Sozlamani o'zgartirish: `notepad C:\ProgramData\DeviceGuard\config.yaml`, keyin xizmatni qayta
ishga tushiring: `schtasks /End /TN DeviceGuard` va `schtasks /Run /TN DeviceGuard`.

## 6. Fayllar joyi

| Joy | Ichida |
|---|---|
| `C:\Program Files\DeviceGuard\` | Dastur |
| `C:\ProgramData\DeviceGuard\config.yaml` | Sozlamalar (token) |
| `C:\ProgramData\DeviceGuard\deviceguard.db` | Baza (qurilmalar, whitelist, hodisalar, fayl auditi) |
| `C:\ProgramData\DeviceGuard\logs\deviceguard.log` | Dastur logi (xatolar shu yerda) |
| `C:\ProgramData\DeviceGuard\logs\events.jsonl` | Hash-zanjirli hodisalar logi |

## 7. Muammolar

| Belgi | Sabab va yechim |
|---|---|
| SmartScreen bloklaydi | Imzosiz .exe: **More info -> Run anyway** |
| Defender `deviceguard.exe` ni o'chirdi | PyInstaller dasturlarida yolg'on signal bo'ladi: Windows Security -> Protection history -> Allow, yoki `C:\Program Files\DeviceGuard` ni istisnoga qo'shing |
| Telegram xabari kelmaydi | `deviceguard alert test` xatosini o'qing; internet/firewall; `deviceguard status` dagi navbat |
| Monitor ishlamayapti | `logs\deviceguard.log` oxirini o'qing ("Monitor kutilmagan xato" qatori) |
| Fayl nusxasi aniqlanmadi | Fayl Desktop/Documents/Downloads'dan bo'lishi kerak; telefon (MTP) qo'llab-quvvatlanmaydi |

## 8. O'chirish

`uninstall.bat` -> dastur va vazifa o'chadi, baza va loglar qoladi.
Hammasini o'chirish: Administrator PowerShell'da `.\uninstall.ps1 -RemoveData`.

## 9. Ma'lum cheklovlar (v0.3.0)

- `block` rejimi (qurilmani avtomatik o'chirish) hali yo'q: TC-08 rejada (v0.4).
- Windows Toast bildirishnomasi yo'q; ogohlantirish Telegram (va sozlansa email) orqali.
- Fayl auditi qaysi **dastur** faylni ochganini ko'rsatmaydi.
- VID/PID/serial soxtalashtirilishi mumkin ([03-threat-model.md](03-threat-model.md)): masalan arzon
  adapterlar bir xil `123456` seriyasini beradi.
