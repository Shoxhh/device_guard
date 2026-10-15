# 03. Tahdidlar modeli

## 1. Himoyalanadigan aktivlar
- Kompyuterdagi ma'lumotlar
- Tizim butunligi
- DeviceGuard konfiguratsiyasi va loglari

## 2. Tahdidlar (STRIDE)

| ID | Tahdid | Turi | Qarshi chora |
|---|---|---|---|
| T-01 | Zararli USB flesh (malware) | Tampering | Whitelist, begona saqlash qurilmasini bloklash, ogohlantirish |
| T-02 | BadUSB: qurilma klaviatura bo'lib ko'rinadi | Spoofing | Begona HID qurilmalar uchun CRITICAL, tez bloklash |
| T-03 | VID/PID/serial soxtalashtirish | Spoofing | Serial + klass + xatti-harakat (tez kiritilgan klavishlar) tekshiruvi, imzolangan token |
| T-04 | Ma'lumot olib chiqish (ichki xodim) | Info disclosure | Saqlash qurilmalari uchun qat'iy siyosat, audit log |
| T-05 | DeviceGuard xizmatini to'xtatish | DoS | Xizmat huquqlari, avtomatik qayta ishga tushish, "heartbeat" xabari |
| T-06 | Logni o'chirish/o'zgartirish | Tampering / Repudiation | Fayl ruxsatlari, hash zanjiri, markaziy serverga nusxa |
| T-07 | Token/parol sizib chiqishi | Info disclosure | `config.yaml` .gitignore'da, minimal huquqli bot tokeni |
| T-08 | Yolg'on ogohlantirishlar (false positive) | - | Whitelist boshqaruvi, severity sozlamalari |

## 3. Cheklovlar (halol baho)
- Faqat VID/PID ga tayangan tizim soxta qurilma bilan aldanadi.
- Xizmat ishga tushishidan oldin ulangan qurilma aniqlanmasligi mumkin (boot paytida skanerlash zarur).
- Administrator huquqiga ega hujumchi xizmatni o'chira oladi; jismoniy xavfsizlik va markaziy monitoring qo'shimcha kerak.

## 4. Qoldiq xavf
Dastur xavfni kamaytiradi, bartaraf etmaydi. BIOS parol, guruh siyosati (USB saqlash bloklash) va xodimlarni o'qitish bilan birga qo'llang.
