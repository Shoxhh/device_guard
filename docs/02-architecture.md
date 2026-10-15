# 02. Arxitektura

## 1. Umumiy sxema

```mermaid
flowchart TD
    subgraph Windows
      EV[Qurilma hodisalari: WMI / Event 6416]
    end
    EV --> MON[Monitor]
    MON --> INFO[Device Info]
    INFO --> POL[Policy: whitelist + qoidalar]
    POL -->|ruxsat| LOG[Logger]
    POL -->|begona| LOG
    POL -->|begona| ALR[Alert]
    POL -->|begona, block rejimi| ENF[Enforcement]
    ALR --> ADM[Admin: Telegram / Email / Toast]
    ADM -->|tasdiq/rad| POL
    LOG --> DB[(SQLite + JSON log)]
```

## 2. Modullar

| Modul | Vazifa | Kirish | Chiqish |
|---|---|---|---|
| Monitor | Qurilma ulanish/uzilish hodisalarini tinglaydi (WMI `Win32_DeviceChangeEvent`, `RegisterDeviceNotification`, Event ID 6416) | OS hodisalari | Xom hodisa |
| Device Info | VID, PID, serial, klass, ishlab chiqaruvchi ma'lumotlarini oladi | Xom hodisa | `Device` obyekti |
| Policy | Whitelist va qoidalar bo'yicha qaror qabul qiladi | `Device` | Qaror: ALLOW / UNKNOWN / CRITICAL |
| Authentication | Qurilmani tasdiqlash usullari (whitelist, admin tasdig'i, imzolangan token) | `Device` | Tasdiqlandi / yo'q |
| Logger | Strukturali log va bazaga yozish | Hodisa + qaror | JSON yozuv |
| Alert | Adminga xabar yuborish, qayta urinish navbati | Hodisa | Xabar holati |
| Enforcement | Qurilmani o'chirish (`pnputil`, guruh siyosati) | Qaror | Bloklash natijasi |
| Admin CLI/Panel | Whitelist boshqaruvi, hodisalarni ko'rish | Admin buyruqlari | Natija |

## 3. Autentifikatsiya usullari

| Usul | Afzallik | Kamchilik |
|---|---|---|
| Hardware ID whitelist (VID+PID+serial) | Oddiy, tez | Soxtalashtirish mumkin |
| Admin tasdig'i (interaktiv) | Inson nazorati | Admin band bo'lsa kechikadi |
| Imzolangan token (flesh ichida) | Kriptografik, kuchli | Har bir flesh tayyorlanishi kerak |
| Qurilma klassi cheklovi | Sodda, BadUSB'ga qarshi foydali | Qo'pol qoida |

**Tanlangan yondashuv (v1):** Hardware ID whitelist + qurilma klassi qoidalari + admin tasdig'i. Imzolangan token keyingi versiyada.

## 4. Texnologiyalar

| Tanlov | Asos |
|---|---|
| Til | Python (tez prototip, `wmi`, `pywin32` kutubxonalari) |
| Baza | SQLite (o'rnatish talab qilmaydi) |
| Xizmat | Windows Service (`pywin32` yoki NSSM) |
| Ogohlantirish | Telegram Bot API, SMTP, Windows Toast |

Muqobillar: C#/.NET (Windows bilan chuqur integratsiya), Rust (xavfsizlik va tezlik). Tanlovni loyiha boshida yakuniy tasdiqlang.

## 5. Ma'lumotlar bazasi sxemasi

```mermaid
erDiagram
    DEVICES ||--o{ EVENTS : generates
    DEVICES ||--o| WHITELIST : "may be in"
    ADMINS ||--o{ WHITELIST : approves
    DEVICES {
      int id PK
      string vid
      string pid
      string serial
      string device_class
      string vendor
      datetime first_seen
    }
    WHITELIST {
      int id PK
      int device_id FK
      int approved_by FK
      datetime approved_at
      string note
    }
    EVENTS {
      int id PK
      int device_id FK
      string host
      string username
      string event_type
      string severity
      string action
      datetime timestamp
    }
    ADMINS {
      int id PK
      string name
      string contact
    }
```

## 6. Log formati

```json
{
  "timestamp": "2026-10-15T14:32:10+05:00",
  "host": "PC-ADMIN-01",
  "user": "student1",
  "event": "DEVICE_CONNECTED",
  "vid": "0x0951",
  "pid": "0x1666",
  "serial": "ABC123",
  "class": "Mass Storage",
  "status": "UNKNOWN",
  "severity": "HIGH",
  "action": "ALERT_SENT"
}
```

Severity darajalari: `INFO` (ruxsat etilgan), `HIGH` (begona), `CRITICAL` (begona HID/klaviatura).
