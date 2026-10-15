# DeviceGuard

Windows uchun begona (noma'lum) qurilmalarni aniqlovchi, autentifikatsiya qiluvchi, hodisalarni log qiluvchi va xavf haqida adminni ogohlantiruvchi xavfsizlik tizimi.

> **Holat:** ishlab chiqish bosqichida (hujjatlar tayyor, kod yozilmoqda)

## Muammo

USB flesh, tashqi disk yoki soxta klaviatura (BadUSB) orqali zararli dastur kiritish va ma'lumot o'g'irlash eng keng tarqalgan jismoniy hujumlardan biridir. DeviceGuard har bir ulangan qurilmani tekshiradi va ishonchli ro'yxatda bo'lmaganini darhol adminga bildiradi.

## Imkoniyatlar

- Yangi ulangan qurilmani real vaqtda aniqlash (VID, PID, serial, qurilma klassi)
- Whitelist (ruxsat etilgan qurilmalar) bilan solishtirish
- Begona qurilmani "xavfli" deb belgilash va strukturali (JSON) log yozish
- Adminga ogohlantirish: Telegram, email, Windows bildirishnomasi
- Admin tasdig'i: qurilmani ruxsat etish yoki rad etish
- Ixtiyoriy: begona qurilmani avtomatik bloklash
- Windows Service sifatida ishlash

## Ishlash sxemasi

```mermaid
flowchart LR
    A[Qurilma ulandi] --> B[Monitor moduli]
    B --> C[Qurilma ma'lumotlarini yig'ish]
    C --> D{Whitelistda bormi?}
    D -- Ha --> E[Log: INFO]
    D -- Yo'q --> F[Log: WARNING/CRITICAL]
    F --> G[Alert moduli]
    G --> H[Admin]
    F --> I[Bloklash - ixtiyoriy]
```

## Tezkor boshlash

```powershell
git clone https://github.com/Shoxhh/device_guard.git
cd device_guard
copy config\config.example.yaml config\config.yaml
# config.yaml ni tahrirlang (Telegram token, email va h.k.)
```

To'liq o'rnatish: [docs/04-installation.md](docs/04-installation.md)

## Hujjatlar

| Hujjat | Mazmuni |
|---|---|
| [01-srs.md](docs/01-srs.md) | Texnik topshiriq (talablar) |
| [02-architecture.md](docs/02-architecture.md) | Arxitektura va modullar |
| [03-threat-model.md](docs/03-threat-model.md) | Tahdidlar modeli |
| [04-installation.md](docs/04-installation.md) | O'rnatish va sozlash |
| [05-user-guide.md](docs/05-user-guide.md) | Foydalanish qo'llanmasi |
| [06-test-plan.md](docs/06-test-plan.md) | Test rejasi |
| [CHANGELOG.md](CHANGELOG.md) | O'zgarishlar tarixi |

## Papka tuzilmasi

```
device-guard/
├── README.md
├── CHANGELOG.md
├── LICENSE
├── config/        # konfiguratsiya namunasi
├── docs/          # barcha hujjatlar
├── src/           # manba kod
└── tests/         # testlar
```

## Yo'l xaritasi

- [ ] v0.1: USB aniqlash + log
- [ ] v0.2: Telegram/email ogohlantirish
- [ ] v0.3: Admin tasdig'i va whitelist boshqaruvi
- [ ] v0.4: Avtomatik bloklash
- [ ] v1.0: Tarmoq qurilmalarini aniqlash, veb-panel

## Ogohlantirish

Dastur faqat o'zingizga tegishli yoki yozma ruxsat olingan tizimlarda ishlatilishi kerak. Foydalanuvchilarni qurilma hodisalari log qilinishi haqida xabardor qiling.

## Litsenziya

MIT, [LICENSE](LICENSE) faylga qarang.
