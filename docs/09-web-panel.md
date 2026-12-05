# 09. Veb-panel: barcha kompyuterlar bitta joyda

Veb-panel admin kompyuterida ishlaydi. Unda DeviceGuard o'rnatilgan hamma kompyuterlar ko'rinadi:
kim onlayn, kimga begona qurilma ulangan, qaysi qurilma admin tasdig'ini kutyapti. Ruxsat berish,
ruxsat berib fayllarni kuzatish yoki rad etish shu yerdan bajariladi.
Telegram bot endi shart emas, lekin xohlasangiz u ham parallel ishlayveradi.

```mermaid
flowchart LR
    A1[Kompyuter 1: deviceguard run] -- har 5 soniyada: holat + hodisalar --> S[(deviceguard server)]
    A2[Kompyuter 2] --> S
    A3[Kompyuter N] --> S
    S -- javobda: ruxsat / rad buyruqlari --> A1
    B[Admin brauzeri] -- login + parol --> S
```

Serverga faqat kompyuterlar ulanadi, server ularga o'zi ulanmaydi. Shuning uchun kompyuterlarda
port ochish shart emas, ular NAT yoki firewall ortida bo'lsa ham ishlaydi. Server o'chiq bo'lsa yoki
internet bo'lmasa, hodisalar kompyuterdagi bazada navbatda kutadi va aloqa tiklanganda yuboriladi.

## 1. Serverni sozlash (admin kompyuteri)

### Docker bilan (tavsiya etiladi, doimiy ishlaydi)

Docker bor istalgan kompyuterda (Kali/Linux, Windows Docker Desktop):

```bash
packaging/server.sh init     # ~/deviceguard-server/config.yaml: agent kaliti va admin paroli yaratadi
packaging/server.sh start    # image yig'adi va konteynerni ishga tushiradi (kod yangilanganda ham shu)
packaging/server.sh key      # agent kalitini ko'rsatish (kompyuterlarga kerak)
packaging/server.sh passwd   # admin parolini almashtirish
packaging/server.sh status | logs | stop
```

Konteyner `--restart unless-stopped` bilan ishlaydi, ya'ni server yiqilsa yoki kompyuter qayta yonsa
o'zi ko'tariladi (Docker xizmati yoqilgan bo'lishi kerak: `systemctl is-enabled docker`).
Baza va config `~/deviceguard-server/` da saqlanadi. Konteyner sizning foydalanuvchingiz nomidan,
faqat o'qish rejimidagi fayl tizimi va imtiyozlarsiz ishlaydi. Faqat shu kompyuterdan ochish uchun:
`BIND=127.0.0.1 packaging/server.sh start`.

### Qo'lda

Server faqat Python standart kutubxonasidan foydalanadi. Windows'da `deviceguard.exe`, Linux'da
`pip install -e .` bilan o'rnatilgan `deviceguard` buyrug'i yetarli.

```bash
deviceguard server --new-key          # agent kaliti yaratadi
deviceguard server --hash-password    # admin paroli xeshini beradi
```

Natijalarni `config.yaml` ga yozing:

```yaml
server:
  host: "0.0.0.0"
  port: 8800
  agent_key: "<--new-key natijasi>"
  admin_user: admin
  admin_password: "pbkdf2_sha256$..."   # --hash-password natijasi
  tls_cert: ""                          # https uchun, 4-bo'limga qarang
  tls_key: ""
```

Ishga tushirish va brauzerda ochish:

```bash
deviceguard -c config.yaml server     # http://<server-IP>:8800
```

Firewall'da 8800-portni kompyuterlar uchun oching. Windows'da:
`netsh advfirewall firewall add rule name=DeviceGuard dir=in action=allow protocol=TCP localport=8800`.

Kalit va parolni config o'rniga muhit o'zgaruvchilarida ham berish mumkin:
`DEVICEGUARD_AGENT_KEY`, `DEVICEGUARD_ADMIN_PASSWORD`.

## 2. Kompyuterlarni ulash

Har bir kompyuterning `C:\ProgramData\DeviceGuard\config.yaml` faylida:

```yaml
web:
  enabled: true
  url: "http://192.168.1.10:8800"     # server manzili
  agent_key: "<serverdagi agent_key>"
```

Yangi o'rnatishda o'rnatuvchi bu ikki qiymatni o'zi so'raydi. Ularni parametr bilan ham berish mumkin:

```powershell
powershell -ExecutionPolicy Bypass -File install.ps1 -ServerUrl http://192.168.1.10:8800 -AgentKey <kalit>
```

Tekshirish: `deviceguard web test`. Bir necha soniyada kompyuter panelda paydo bo'ladi.
Mavjud o'rnatishda config'ni o'zgartirgandan keyin monitorni qayta ishga tushiring
(`Stop-ScheduledTask DeviceGuard; Start-ScheduledTask DeviceGuard`).

## 3. Panelda nimalar bor

| Bo'lim | Mazmuni |
|---|---|
| Yuqori ko'rsatkichlar | Onlayn / jami kompyuterlar, tasdiq kutayotgan so'rovlar, 24 soatdagi begona va barcha hodisalar |
| Tasdiq kutayotgan qurilmalar | Har biri uchun "Ruxsat berish", "Ruxsat + fayllarni kuzatish" va "Rad etish" tugmalari |
| Kompyuterlar | Holat (30 soniya aloqa bo'lmasa oflayn), foydalanuvchi, IP, rejim, versiya, oxirgi aloqa. Qatorni bossangiz kompyuter tafsilotlari ochiladi |
| Kompyuter tafsilotlari | Shu kompyuterga ulangan barcha qurilmalar (ruxsat etilgan yoki begona, hozir ulangan yoki uzilgan) va uning hodisalari |
| So'nggi hodisalar | Hammasi yoki faqat begonalar, kompyuter bo'yicha filtr |
| Sozlamalar | Admin login va parolini almashtirish (joriy parol so'raladi) |

Sahifa har 5 soniyada o'zi yangilanadi. Tugma bosilganda buyruq kompyuterga uning keyingi
aloqasida (`web.sync_seconds`, standart 5 soniya) yetadi. Natija kompyuterdan qaytgach,
so'rov ro'yxatdan yo'qoladi. Block rejimida "Ruxsat berish" qurilmani darhol yoqadi.

## 4. Xavfsizlik

- **HTTPS.** Ishonchli ichki tarmoqdan tashqarida `tls_cert` va `tls_key` ni sozlang, aks holda
  parol va agent kaliti tarmoqda ochiq ketadi. O'zi imzolagan sertifikat yaratish:
  `openssl req -x509 -newkey rsa:2048 -nodes -days 825 -keyout key.pem -out cert.pem -subj "/CN=deviceguard" -addext "subjectAltName=IP:192.168.1.10"`.
  Kompyuterlarda `web.url: https://...` va `web.ca_file: C:\ProgramData\DeviceGuard\cert.pem` yoziladi.
- **Agent kaliti.** Kalit hamma kompyuterlar uchun bitta. Kaliti bor odam soxta kompyuter va
  hodisa qo'sha oladi, lekin admin buyrug'ini bera olmaydi. Kalitni almashtirish uchun server va
  kompyuterlar config'ini yangilang.
- **Admin.** Sessiya 12 soat davom etadi va server qayta ishga tushsa tugaydi.
  5 daqiqada 10 ta xato urinishdan keyin shu IP'dan kirish vaqtincha bloklanadi.
  Cookie `HttpOnly`/`SameSite=Strict`, admin so'rovlari CSRF sarlavhasini talab qiladi.
- **Login va parolni almashtirish.** Panelning yuqorisidagi "Sozlamalar" tugmasi. Joriy parol
  kiritiladi, yangi parol kamida 8 belgi. Yangi login/parol `server.db` bazasiga (xeshlangan holda)
  yoziladi va `config.yaml` hamda `DEVICEGUARD_ADMIN_PASSWORD` dagisidan ustun turadi; saqlangach
  boshqa barcha brauzerlardagi kirishlar yopiladi. Noto'g'ri joriy parol ham kirish urinishlari
  limitiga qo'shiladi. Parol unutilsa, serverda `deviceguard server --reset-admin` (Docker'da
  `packaging/server.sh passwd` buni o'zi qiladi) panelda o'rnatilganini o'chiradi va `config.yaml`
  dagi login/parol yana ishlaydi.
- **Ro'yxatdan o'chirish.** Kompyuter va uning hodisalari faqat panel bazasidan o'chadi. Agent
  hali o'rnatilgan bo'lsa, keyingi aloqada kompyuter qayta paydo bo'ladi.

## 5. Ma'lumotlar

Server bazasi `server.database` da saqlanadi (standart: `C:\ProgramData\DeviceGuard\server.db`,
Linux'da `~/.local/share/deviceguard/server.db`). Har bir kompyuterning o'z bazasi va hash-zanjirli
logi avvalgidek o'zida qoladi. Panel ularning nusxasini ko'rsatadi.

## Ulanish kodi bilan ulash (umumiy kalitsiz)

1. Panelda **Guruhlar va ulanish** sahifasida guruh tanlab **Ulanish kodi olish** tugmasini bosing
   (masalan `K7P4-2XQM`, muddati 15 daqiqa / 1 soat / 4 soat / 1 kun, muddat ichida istalgancha kompyuterga ishlaydi).
2. Kompyuterda: `deviceguard enroll K7P4-2XQM --url https://SERVER` (o'rnatuvchi buni o'zi bajaradi).
3. Server shu kompyuterga alohida kalit beradi, u `agent.key` faylida (baza papkasida) saqlanadi.
   config.yaml ga kalit yozish shart emas. Kompyuter paneldan o'chirilsa, uning kaliti darhol bekor bo'ladi.

Adminlar: config.yaml dagi admin **bosh admin** (hamma narsani ko'radi, "Adminlar" sahifasida boshqa
adminlarni bloklaydi va parolini tiklaydi). Login sahifasidagi "Ro'yxatdan o'tish" orqali qo'shilgan admin
faqat o'z guruhlari va kompyuterlarini ko'radi. Ro'yxatdan o'tishni yopish: `server.registration: false`.

Eski `server.agent_key` (umumiy kalit) o'tish davrida ishlashda davom etadi; bunday kompyuterlar panelda
"biriktirilmagan" bo'lib, faqat bosh adminga ko'rinadi. Hammasi kod bilan qayta ulangach, `agent_key` ni bo'sh qoldiring.

## Telegram orqali tasdiqlash va parolni tiklash

`server.telegram_bot_token` (yoki `DEVICEGUARD_BOT_TOKEN`) berilsa, panel serveri o'zi Telegram botni
ishga tushiradi (getUpdates, webhook va qo'shimcha port kerak emas):

- **Ro'yxatdan o'tish**: panel bot havolasini beradi -> botda Start -> "Raqamni yuborish" (faqat o'z
  hisobining raqami qabul qilinadi) -> botga kelgan 6 xonali kod panelga kiritiladi -> login va parol.
- **Login yoki parolni unutdim**: raqam kiritiladi -> raqamga bog'langan chatga kod va login yuboriladi ->
  kod -> yangi login va parol. Ro'yxatda yo'q raqamga ham javob bir xil (raqamni sinab bo'lmaydi).
- **Profil -> Telegram**: bosh admin va eski hisoblar raqamini shu yerda ulaydi.
- Cheklovlar: kod 5 daqiqa, 5 ta xato urinishda bekor, qayta yuborish 60 soniyadan keyin (ko'pi bilan 3),
  bitta raqamga soatiga 5 ta tiklash kodi, IP bo'yicha 5 daqiqada 10 ta so'rov.

## Agentni paneldan yuklab olish

"Guruhlar va ulanish" sahifasida **Ulanish kodi olish** bosilganda kod yozilgan havola nusxalanadi:
`https://<panel>/download/windows?code=XXXX-XXXX`. Havoladan yuklangan fayl `DeviceGuard-Setup-<versiya>_XXXX-XXXX.exe`
deb nomlanadi va o'rnatuvchi kodni fayl nomidan o'zi oladi (jim rejimda ham).

Server faylni `server.downloads` papkasidan beradi (bo'sh bo'lsa: baza yonidagi `downloads/`, Docker'da `/data/downloads`).
Papkaga GitHub Releases'dagi `DeviceGuard-Setup-<versiya>.exe` ni qo'ying; bir nechta bo'lsa eng yangisi beriladi.
Papkada fayl bo'lmasa havola `server.download_url` (standart: GitHub Releases) ga yo'naltiriladi.
Noto'g'ri yoki muddati tugagan kod bilan so'rov 403 qaytaradi va ulanish kodi kabi urinishlar soni cheklanadi.

### Linux

Kod yonidagi **Linux buyrug'i** tugmasi tayyor buyruqni nusxalaydi:

```
curl -fsSL https://<panel>/download/linux -o deviceguard.tar.gz && tar xzf deviceguard.tar.gz && sudo ./deviceguard/install.sh --code XXXX-XXXX --server https://<panel>
```

Server `deviceguard-<versiya>-linux.tar.gz` ni o'sha `downloads` papkasidan beradi (GitHub Releases'da ham bor).
`install.sh`: `/opt/deviceguard` (venv), `/etc/deviceguard/config.yaml` va `/var/lib/deviceguard` (faqat root, kalit 0600),
`deviceguard.service` (systemd). Boshlang'ich rejim `alert`: bloklash sinovdan keyin `--mode block` bilan yoqiladi.
O'chirish: arxivdagi `sudo ./deviceguard/uninstall.sh` (`--purge` config va kalitni ham o'chiradi).


## Hisobotlar

"Hisobotlar" sahifasida davr, guruh va kompyuterni tanlab quyidagilarni ko'rasiz va yuklab olasiz:

| Bo'lim | Nima bor | Yuklab olish |
|---|---|---|
| Kompyuterlar bo'yicha | hodisalar, ulanishlar, begona, bloklangan, ruxsat/rad soni | `kind=computers` |
| Begona qurilmalar | eng ko'p uchragan 20 ta begona qurilma | — |
| Fayl faoliyati | fleshkaga yozilgan, undan nusxalangan, o'chirilgan fayllar (hajmi, SHA-256) | `kind=files` |
| Hodisalar | barcha USB hodisalari | `kind=events` |
| Adminlar amallari | kim, qachon, qaysi IP dan nima qildi | `kind=audit` |

CSV fayllar Excel'da to'g'ridan-to'g'ri ochiladi (`;` ajratgich, UTF-8). "Chop etish / PDF" tugmasi sahifani
menyusiz chop etadi; brauzerda "PDF sifatida saqlash" ni tanlang.

Fayl faoliyati faqat "Ruxsat + fayllarni kuzatish" berilgan qurilmalar uchun yoziladi. Ekranda har bo'limdan
300 tagacha qator ko'rinadi, CSV da 5000 tagacha.
