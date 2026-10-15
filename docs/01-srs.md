# 01. Texnik topshiriq (SRS)

| | |
|---|---|
| Loyiha | DeviceGuard |
| Versiya | 0.1 (qoralama) |
| Muallif | Shoxijahon Qarshiyev |

## 1. Kirish

### 1.1 Maqsad
Windows kompyuterlarga ulanadigan begona qurilmalarni aniqlash, ularni autentifikatsiya qilish, hodisalarni log qilish va xavf haqida adminni ogohlantirish.

### 1.2 Muammo bayoni
USB qurilmalar orqali zararli dastur kiritish, ma'lumot o'g'irlash va BadUSB hujumlari jismoniy xavfsizlikning zaif nuqtasidir.

### 1.3 Qamrov
- OS: Windows 10/11, Windows Server 2016+
- Qurilmalar: USB saqlash qurilmalari, HID (klaviatura/sichqoncha), USB tarmoq adapterlari, telefonlar
- Keyingi bosqich: LAN/Wi-Fi qurilmalar

### 1.4 Atamalar
| Atama | Ma'nosi |
|---|---|
| VID/PID | Vendor ID / Product ID, USB qurilma identifikatori |
| Hardware ID | Windows qurilma identifikatori |
| Whitelist | Ruxsat etilgan qurilmalar ro'yxati |
| Rogue device | Begona, ruxsatsiz qurilma |
| BadUSB | O'zini boshqa qurilma (masalan klaviatura) qilib ko'rsatuvchi zararli USB |
| Audit log | O'zgartirib bo'lmaydigan hodisalar jurnali |

## 2. Funksional talablar

| ID | Talab | Ustuvorlik |
|---|---|---|
| FR-01 | Yangi ulangan qurilma real vaqtda aniqlansin | Yuqori |
| FR-02 | VID, PID, serial, klass, vaqt, foydalanuvchi, kompyuter nomi yig'ilsin | Yuqori |
| FR-03 | Qurilma whitelist bilan solishtirilsin | Yuqori |
| FR-04 | Whitelistda yo'q qurilma "begona" deb belgilansin | Yuqori |
| FR-05 | Begona qurilma uchun sozlanadigan harakat: log / ogohlantirish / bloklash | Yuqori |
| FR-06 | Adminga xabar yuborilsin (Telegram, email, Windows Toast) | Yuqori |
| FR-07 | Barcha hodisalar logga yozilsin (JSON) | Yuqori |
| FR-08 | Admin qurilmani tasdiqlashi yoki rad etishi mumkin bo'lsin | O'rta |
| FR-09 | Whitelist boshqaruvi: qo'shish, o'chirish, ko'rish | O'rta |
| FR-10 | Xizmat Windows boshlanganda avtomatik ishga tushsin | Yuqori |
| FR-11 | Internet yo'q bo'lsa ogohlantirishlar navbatga qo'yilsin | O'rta |
| FR-12 | Hodisalar bo'yicha qidiruv va hisobot (CLI/panel) | Past |

## 3. Nofunksional talablar

| ID | Talab |
|---|---|
| NFR-01 | Aniqlash kechikishi 2 soniyadan oshmasin |
| NFR-02 | Xizmat qulasa avtomatik qayta ishga tushsin |
| NFR-03 | Konfiguratsiya va loglarga faqat Administrator kirsin |
| NFR-04 | Log fayllar o'zgartirishdan himoyalansin (ruxsatlar, hash zanjiri) |
| NFR-05 | Bo'sh holatda CPU < 2%, RAM < 100 MB |
| NFR-06 | Maxfiy ma'lumotlar (token, parol) ochiq matnda repozitoriyga tushmasin |

## 4. Cheklovlar va farazlar
- Dastur Administrator huquqi bilan ishlaydi.
- Qurilma ma'lumotlari OS tomonidan to'g'ri taqdim etiladi.
- VID/PID soxtalashtirilishi mumkin (qarang: [tahdidlar modeli](03-threat-model.md)).

## 5. Qabul qilish mezonlari
- Barcha "Yuqori" ustuvorlikdagi talablar test rejasidagi keyslardan o'tadi.
- Begona qurilma ulanganda admin 10 soniya ichida xabar oladi.
