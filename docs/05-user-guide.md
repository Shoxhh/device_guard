# 05. Foydalanish qo'llanmasi

## 1. Admin buyruqlari (reja)

| Buyruq | Vazifa |
|---|---|
| `deviceguard status` | Xizmat holati |
| `deviceguard whitelist list` | Ruxsat etilgan qurilmalar |
| `deviceguard whitelist add <vid> <pid> <serial>` | Qurilmani ruxsat etish |
| `deviceguard whitelist remove <id>` | Ruxsatni bekor qilish |
| `deviceguard events --last 24h` | Oxirgi hodisalar |
| `deviceguard events --severity critical` | Faqat kritik hodisalar |

## 2. Ogohlantirish namunasi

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
```

## 3. Hodisaga munosabat tartibi
1. Ogohlantirishni oling va qurilma turini tekshiring.
2. Qurilma ma'lum bo'lsa: **Ruxsat berish** (whitelistga qo'shiladi).
3. Noma'lum bo'lsa: foydalanuvchi bilan bog'laning, qurilmani oling, kerak bo'lsa antivirus bilan alohida muhitda tekshiring.
4. Begona **klaviatura/HID** CRITICAL hisoblanadi: kompyuterni zudlik bilan tekshiring.
5. Hodisani hisobotga yozing.

## 4. Muammolarni bartaraf etish

| Muammo | Sabab | Yechim |
|---|---|---|
| Xabar kelmayapti | Token/chat_id noto'g'ri, internet yo'q | `config.yaml` ni tekshiring, loglarni ko'ring |
| Xizmat ishga tushmadi | Admin huquqi yo'q | Administrator sifatida ishga tushiring |
| Ko'p yolg'on ogohlantirish | Whitelist to'liq emas | `whitelist --learn` bilan to'ldiring |
| Qurilma aniqlanmadi | Xizmat boot'dan keyin ishga tushgan | Boshlang'ich skanerlashni yoqing |

## 5. Tez-tez beriladigan savollar

**Dastur faqat USB'ni aniqlaydimi?** Hozircha ha; tarmoq qurilmalari rejada.

**Foydalanuvchilar log haqida xabardormi?** Tashkilot siyosatida ogohlantirish bo'lishi kerak.
