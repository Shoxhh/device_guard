# 04. O'rnatish va sozlash

## 1. Talablar
- Windows 10/11 yoki Server 2016+
- Administrator huquqi
- Python 3.11+ (agar Python versiyasi tanlansa)
- Telegram bot tokeni (BotFather orqali) yoki SMTP ma'lumotlari

## 2. O'rnatish

```powershell
git clone https://github.com/Shoxhh/device_guard.git
cd device_guard
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## 3. Sozlash

```powershell
copy config\config.example.yaml config\config.yaml
notepad config\config.yaml
```

Muhim sozlamalar:

| Bo'lim | Kalit | Tavsif |
|---|---|---|
| policy | `mode` | `log_only`, `alert` yoki `block` |
| alerts.telegram | `bot_token`, `chat_id` | Telegram ogohlantirish |
| alerts.email | `smtp_*`, `to` | Email ogohlantirish |
| general | `log_path`, `database` | Loglar va baza joyi |

## 4. Boshlang'ich whitelist
Ishonchli qurilmalarni ulang va ularni ro'yxatga qo'shing (o'rganish rejimi):

```powershell
python -m deviceguard whitelist --learn
```

## 5. Windows Service sifatida ishga tushirish

```powershell
python -m deviceguard service install
python -m deviceguard service start
```

Tekshirish: `services.msc` da "DeviceGuard" xizmati *Running* holatida bo'lishi kerak.

## 6. Yangilash va o'chirish

```powershell
python -m deviceguard service stop
git pull
pip install -r requirements.txt
python -m deviceguard service start
```

```powershell
python -m deviceguard service stop
python -m deviceguard service remove
```

> Eslatma: yuqoridagi buyruqlar loyiha rejasiga mos namuna; kod yozilgach nomlar yangilanadi.
