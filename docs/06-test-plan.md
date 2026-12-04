# 06. Test rejasi

## 1. Muhit
- Windows 11 virtual mashina (USB passthrough bilan) va haqiqiy kompyuter
- Test qurilmalari: ishonchli flesh, noma'lum flesh, USB klaviatura, telefon

## 2. Test-keyslar

| ID | Talab | Stsenariy | Kutilgan natija | Natija |
|---|---|---|---|---|
| TC-01 | FR-01, FR-03 | Whitelistdagi flesh ulanadi | INFO log, ogohlantirish yo'q | PASS (Kali/Linux backend, 2026-12-02): whitelistdagi sichqoncha qayta ulandi -> INFO, xabar yo'q |
| TC-02 | FR-04, FR-06 | Noma'lum flesh ulanadi | HIGH log + adminga xabar | PASS (Kali, 2026-12-02): Realtek 0BDA:C820 -> HIGH, Telegram ALERT_SENT |
| TC-03 | FR-04, FR-05 | Noma'lum klaviatura ulanadi | CRITICAL ogohlantirish | |
| TC-04 | FR-02 | Qurilma ulanadi | VID/PID/serial/vaqt logda to'liq | PASS (Kali, 2026-12-02): VID/PID/serial/klass/vaqt/foydalanuvchi logda; hash-zanjir OK |
| TC-05 | FR-08 | Admin "Ruxsat" bosadi | Qurilma whitelistga qo'shiladi | PASS (Kali, 2026-12-02): Telegram [Ruxsat berish] -> whitelistga qo'shildi, qayta ulanganda INFO |
| TC-06 | FR-11 | Internet yo'q holda begona qurilma | Xabar navbatda, internet qaytgach yuboriladi | PASS (unit test, internet o'chirilgan holat simulyatsiyasi) |
| TC-07 | FR-10, NFR-02 | Xizmat jarayoni to'xtatiladi | Avtomatik qayta ishga tushadi |  PASS (Windows 10 VM, 2026-12-03): o'ldirilgan jarayon 50 s da qayta ishga tushdi |
| TC-08 | FR-05 | `block` rejimida begona flesh | Qurilma o'chiriladi, log yoziladi; Telegram ruxsatidan keyin yoqiladi | (unit testlar PASS; VM'da sinov kutilmoqda) |
| TC-09 | NFR-01 | Qurilma ulanishidan log yozilguncha vaqt | < 2 soniya | PASS (Kali): ulanishdan log yozilguncha ~1 s (settle 1 s) |
| TC-10 | NFR-06 | `git status` da `config.yaml` | Repozitoriyga tushmaydi | PASS (2026-12-02): config.yaml .gitignore'da, git status'da ko'rinmaydi |

## 3. Natijalar jadvali
Linux sysfs backendidagi jonli sinovlar (TC-01..TC-06, TC-09) va Windows 10 LTSC VM'dagi avtomatik
sinov (`lab/vm-setup.ps1`, 2026-12-03): pytest 38 passed / 2 skipped, PyInstaller build, install.ps1,
vazifa (FR-10, haqiqiy qayta yuklashda ham), monitor, WMI scan, NFR-03 ruxsatlar, bitta nusxa, TC-07 - barchasi PASS.
Haqiqiy USB qurilmalar bilan Windows'dagi qo'lda sinov: [08-manual-test.md](08-manual-test.md).

Har bir test o'tkazilgach "Natija" ustuniga PASS/FAIL, sana va izoh yozing. Topilgan xatolar GitHub Issues'ga kiritiladi.
