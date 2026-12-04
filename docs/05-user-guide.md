# 05. Foydalanish qo'llanmasi

## 1. Admin buyruqlari

| Buyruq | Vazifa |
|---|---|
| `deviceguard run` | Monitorni ishga tushirish |
| `deviceguard scan` | Hozir ulangan qurilmalar va qaror |
| `deviceguard status` | Holat, whitelist soni, log butunligi |
| `deviceguard whitelist list` | Ruxsat etilgan qurilmalar |
| `deviceguard whitelist add <vid> <pid> [serial]` | Qurilmani ruxsat etish (serialsiz: shu VID/PID ning barchasi) |
| `deviceguard whitelist learn` | Hozir ulangan qurilmalarni qo'shish |
| `deviceguard whitelist audit <id> on\|off` | Qurilmaning fayl faoliyatini kuzatishni yoqish/o'chirish |
| `deviceguard report [--last 7d] [--device VID:PID] [--format html -o r.html]` | Qurilmalar bo'yicha fayl faoliyati hisoboti |
| `deviceguard whitelist remove <id>` | Ruxsatni bekor qilish |
| `deviceguard events --last 24h` | Oxirgi hodisalar |
| `deviceguard events --severity critical` | Faqat kritik hodisalar |
| `deviceguard verify-log` | JSON log hash-zanjirini tekshirish |
| `deviceguard alert chat-id` | Botga yozgan Telegram chatlarining ID si (avval botga /start yuboring) |
| `deviceguard alert test` | Test xabar yuborish |
| `deviceguard alert flush` | Navbatdagi (yuborilmagan) xabarlarni hozir yuborish |

## 2. Qurilma faoliyati hisoboti (fayl auditi)

Kuzatiladigan USB disk ulanganda DeviceGuard undagi fayl amallarini yozadi:

| Amal | Ma'nosi |
|---|---|
| USB'da yaratildi / o'zgartirildi / o'chirildi / nomi o'zgardi | Diskning o'zidagi o'zgarishlar |
| USB -> kompyuterga nusxalandi | Fleshkadagi fayl Desktop/Documents/Downloads'da paydo bo'ldi (nom + hajm + SHA-256 mos) |
| **Kompyuter -> USB'ga nusxalandi** | Kompyuterdagi fayl fleshkaga yozildi: ma'lumot chiqib ketishi xavfi, hisobotda qizil |

Qaysi qurilmalar kuzatiladi:
- **Begona USB disklar** - har doim (`audit.unknown_devices: true`).
- **Ruxsat etilganlar** - admin tanlaganlari: Telegram'dagi "Ruxsat + fayllarni kuzatish" tugmasi yoki `deviceguard whitelist audit <id> on`.

Qurilma uzilganda Telegramga qisqa sessiya hisoboti keladi. To'liq hisobot:

```powershell
deviceguard report --last 7d                         # matn
deviceguard report --device 0951:1666 --format html -o hisobot.html
```

Cheklovlar: faqat fayl tizimi bor qurilmalar (fleshka, tashqi disk). Telefon (MTP) disk harfi olmaydi.
Qaysi dastur faylni ochgani ko'rsatilmaydi (rejada: Windows "Audit Removable Storage", Event 4663).
Nusxa aniqlanishi uchun fayl kuzatiladigan papkalarga (`audit.host_paths`) tushishi kerak.

### Telegram orqali hisobot

| Buyruq | Vazifa |
|---|---|
| `/devices` | Barcha qurilmalar; har birining yonida **📋 Hisobot** tugmasi |
| 📋 tugmasi | Qurilma hisoboti: holat, kim tasdiqlagan, ulanish tarixi, fayl amallari + HTML fayl; fayl kuzatuvini yoqish/o'chirish tugmasi |
| `/report 24h`, `/report 7d` | Davr bo'yicha umumiy hisobot + HTML fayl |
| `/help` | Yordam |

Buyruqlar faqat `alerts.telegram.chat_id` dagi admin'dan qabul qilinadi; boshqalarniki e'tiborsiz qoldiriladi va logga yoziladi.

### Block rejimi (`policy.mode: block`)

- Begona qurilma ulanishi bilan o'chiriladi: fleshka disk harfini yo'qotadi, klaviatura ishlamaydi.
- Telegram'dagi **Ruxsat berish** qurilmani yoqadi va whitelistga qo'shadi; **Rad etish** dan keyin
  qurilma o'chiq qoladi (qayta ulansa ham).
- Konsoldan ruxsat: `deviceguard whitelist add <vid> <pid> <serial>` qurilmani ham yoqadi.
- Monitor ishga tushganda allaqachon ulangan begona disklar bloklanadi, klaviatura/sichqonchalar esa
  adminni qulflab qo'ymaslik uchun faqat ogohlantiriladi.
- Cheklov: qurilma aniqlanguncha (~1-2 soniya) Windows uni ulab ulguradi.

## 3. Ogohlantirish namunasi

```
BEGONA QURILMA ANIQLANDI
Kompyuter: PC-ADMIN-01
Foydalanuvchi: student1
Vaqt: 2026-10-15 14:32:10
Qurilma: Mass Storage (VID 0951, PID 1666)
Serial: ABC123
Xavf darajasi: HIGH
Harakat: ogohlantirish yuborildi
[Ruxsat berish]  [Rad etish]
[Ruxsat + fayllarni kuzatish]
```

## 4. Hodisaga munosabat tartibi
1. Ogohlantirishni oling va qurilma turini tekshiring.
2. Qurilma ma'lum bo'lsa: **Ruxsat berish** (whitelistga qo'shiladi).
3. Noma'lum bo'lsa: foydalanuvchi bilan bog'laning, qurilmani oling, kerak bo'lsa antivirus bilan alohida muhitda tekshiring.
4. Begona **klaviatura/HID** CRITICAL hisoblanadi: kompyuterni zudlik bilan tekshiring.
5. Hodisani hisobotga yozing.

## 5. Muammolarni bartaraf etish

| Muammo | Sabab | Yechim |
|---|---|---|
| Xabar kelmayapti | Token/chat_id noto'g'ri, internet yo'q | `config.yaml` ni tekshiring, loglarni ko'ring |
| Xizmat ishga tushmadi | Admin huquqi yo'q | Administrator sifatida ishga tushiring |
| Ko'p yolg'on ogohlantirish | Whitelist to'liq emas | `whitelist learn` bilan to'ldiring |
| Qurilma aniqlanmadi | Xizmat boot'dan keyin ishga tushgan | Boshlang'ich skanerlashni yoqing |

## 6. Tez-tez beriladigan savollar

**Dastur faqat USB'ni aniqlaydimi?** Hozircha ha; tarmoq qurilmalari rejada.

**Foydalanuvchilar log haqida xabardormi?** Tashkilot siyosatida ogohlantirish bo'lishi kerak.
