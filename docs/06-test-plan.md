# 06. Test rejasi

## 1. Muhit
- Windows 11 virtual mashina (USB passthrough bilan) va haqiqiy kompyuter
- Test qurilmalari: ishonchli flesh, noma'lum flesh, USB klaviatura, telefon

## 2. Test-keyslar

| ID | Talab | Stsenariy | Kutilgan natija | Natija |
|---|---|---|---|---|
| TC-01 | FR-01, FR-03 | Whitelistdagi flesh ulanadi | INFO log, ogohlantirish yo'q | |
| TC-02 | FR-04, FR-06 | Noma'lum flesh ulanadi | HIGH log + adminga xabar | |
| TC-03 | FR-04, FR-05 | Noma'lum klaviatura ulanadi | CRITICAL ogohlantirish | |
| TC-04 | FR-02 | Qurilma ulanadi | VID/PID/serial/vaqt logda to'liq | |
| TC-05 | FR-08 | Admin "Ruxsat" bosadi | Qurilma whitelistga qo'shiladi | |
| TC-06 | FR-11 | Internet yo'q holda begona qurilma | Xabar navbatda, internet qaytgach yuboriladi | |
| TC-07 | FR-10, NFR-02 | Xizmat jarayoni to'xtatiladi | Avtomatik qayta ishga tushadi | |
| TC-08 | FR-05 | `block` rejimida begona flesh | Qurilma o'chiriladi, log yoziladi | |
| TC-09 | NFR-01 | Qurilma ulanishidan log yozilguncha vaqt | < 2 soniya | |
| TC-10 | NFR-06 | `git status` da `config.yaml` | Repozitoriyga tushmaydi | |

## 3. Natijalar jadvali
Har bir test o'tkazilgach "Natija" ustuniga PASS/FAIL, sana va izoh yozing. Topilgan xatolar GitHub Issues'ga kiritiladi.
