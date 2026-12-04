# DeviceGuard

Windows uchun begona (noma'lum) qurilmalarni aniqlovchi, autentifikatsiya qiluvchi, hodisalarni log qiluvchi va xavf haqida adminni ogohlantiruvchi xavfsizlik tizimi.

> **Holat:** v0.1 — USB aniqlash, whitelist, log va CLI tayyor; ogohlantirishlar keyingi bosqichda

## Muammo

USB flesh, tashqi disk yoki soxta klaviatura (BadUSB) orqali zararli dastur kiritish va ma'lumot o'g'irlash eng keng tarqalgan jismoniy hujumlardan biridir. DeviceGuard har bir ulangan qurilmani tekshiradi va ishonchli ro'yxatda bo'lmaganini darhol adminga bildiradi.

## Imkoniyatlar

- Yangi ulangan qurilmani real vaqtda aniqlash (VID, PID, serial, qurilma klassi)
- Whitelist (ruxsat etilgan qurilmalar) bilan solishtirish
- Begona qurilmani "xavfli" deb belgilash va strukturali (JSON) log yozish
- **Veb-panel:** DeviceGuard o'rnatilgan barcha kompyuterlar, ulardagi qurilmalar va hodisalar bitta
  sahifada; begona qurilmaga ruxsat berish yoki rad etish shu yerdan ([09-web-panel.md](docs/09-web-panel.md))
- Adminga ogohlantirish: veb-panel, Telegram, email, Windows bildirishnomasi
- Admin tasdig'i: qurilmani ruxsat etish yoki rad etish (veb-panel yoki Telegram tugmalari)
- Qurilma faoliyati hisoboti: fleshkadagi fayl amallari va USB <-> kompyuter nusxalash (HTML/matn/JSON)
- Ixtiyoriy: begona qurilmani avtomatik bloklash
- Windows yonganda avtomatik ishga tushish (SYSTEM), to'xtatilsa qayta tiklanish
- Python'siz `.exe` paket va bir bosishda o'rnatuvchi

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

Tayyor paket (Python kerak emas): `DeviceGuard-<versiya>-win64.zip` ni oching va `install.bat` ni
ishga tushiring. Batafsil: [docs/04-installation.md](docs/04-installation.md)

Manba koddan:

```powershell
git clone https://github.com/Shoxhh/device_guard.git
cd device_guard
pip install -e .
copy config\config.example.yaml config\config.yaml
deviceguard whitelist learn   # ishonchli qurilmalarni qo'shish
deviceguard run               # monitor
```

Kali Linux'da Windows VM bilan sinash: [docs/07-lab.md](docs/07-lab.md)

## Hujjatlar

| Hujjat | Mazmuni |
|---|---|
| [01-srs.md](docs/01-srs.md) | Texnik topshiriq (talablar) |
| [02-architecture.md](docs/02-architecture.md) | Arxitektura va modullar |
| [03-threat-model.md](docs/03-threat-model.md) | Tahdidlar modeli |
| [04-installation.md](docs/04-installation.md) | O'rnatish va sozlash |
| [05-user-guide.md](docs/05-user-guide.md) | Foydalanish qo'llanmasi |
| [06-test-plan.md](docs/06-test-plan.md) | Test rejasi |
| [07-lab.md](docs/07-lab.md) | Kali'da Windows sinov muhiti |
| [08-manual-test.md](docs/08-manual-test.md) | Haqiqiy Windows'da qo'lda sinash yo'riqnomasi |
| [09-web-panel.md](docs/09-web-panel.md) | Markaziy veb-panel: server va kompyuterlarni ulash |
| [CHANGELOG.md](CHANGELOG.md) | O'zgarishlar tarixi |

## Papka tuzilmasi

```
device-guard/
├── README.md
├── CHANGELOG.md
├── LICENSE
├── config/        # konfiguratsiya namunasi
├── docs/          # barcha hujjatlar
├── installer/     # install.bat / install.ps1 / uninstall
├── packaging/     # PyInstaller build (build.ps1)
├── lab/           # Windows sinov VM'i (Kali, Docker+KVM)
├── src/deviceguard/  # manba kod
└── tests/         # testlar (pytest)
```

## Yo'l xaritasi

- [x] v0.1: USB aniqlash + log
- [ ] v0.2: Telegram/email ogohlantirish (Telegram va email tayyor, Toast qoldi)
- [x] v0.3: Admin tasdig'i va whitelist boshqaruvi
- [x] v0.3: Qurilmalar bo'yicha fayl faoliyati hisoboti
- [ ] v0.4: Avtomatik bloklash
- [ ] v1.0: Tarmoq qurilmalarini aniqlash, veb-panel

## Ogohlantirish

Dastur faqat o'zingizga tegishli yoki yozma ruxsat olingan tizimlarda ishlatilishi kerak. Foydalanuvchilarni qurilma hodisalari log qilinishi haqida xabardor qiling.

## Litsenziya

MIT, [LICENSE](LICENSE) faylga qarang.
