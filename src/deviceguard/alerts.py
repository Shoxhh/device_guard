"""Adminga ogohlantirish yuborish (Telegram, email) va yuborilmaganlar navbati (FR-06, FR-11)."""
from __future__ import annotations

import json
import logging
import os
import secrets
import smtplib
import sqlite3
import ssl
import uuid
import threading
import urllib.error
import urllib.parse
import urllib.request
from email.message import EmailMessage

log = logging.getLogger(__name__)

API = "https://api.telegram.org/bot{token}/{method}"


def tls_context() -> ssl.SSLContext:
    """Mozilla CA to'plami (certifi) + tizim sertifikatlari.

    Yangilanmagan Windows ildiz sertifikatlarini faqat Windows Update orqali, kerak bo'lganda
    yuklaydi; Python buni qilmaydi, shuning uchun faqat tizim ombori yetarli emas.
    Tizim ombori korporativ (SSL inspection) CA'lar uchun qo'shiladi.
    """
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    ctx.load_default_certs()
    return ctx
QUEUE_SCHEMA = """
CREATE TABLE IF NOT EXISTS alert_queue (
    id INTEGER PRIMARY KEY, channel TEXT NOT NULL, text TEXT NOT NULL,
    created_at TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, last_error TEXT,
    approval TEXT
);
CREATE TABLE IF NOT EXISTS approvals (
    token TEXT PRIMARY KEY, vid TEXT NOT NULL, pid TEXT NOT NULL, serial TEXT,
    name TEXT, classes TEXT, created_at TEXT NOT NULL,
    decision TEXT, decided_by TEXT, decided_at TEXT
);
"""


def new_approval(store, entry: dict) -> str:
    """Begona qurilma uchun admin tasdig'i so'rovi (token Telegram va veb-panelda bir xil)."""
    from .storage import now
    store.db.executescript(QUEUE_SCHEMA)
    token = secrets.token_hex(6)
    with store._lock, store.db:
        store.db.execute(
            "INSERT INTO approvals (token, vid, pid, serial, name, classes, created_at) VALUES (?,?,?,?,?,?,?)",
            (token, entry["vid"], entry["pid"], entry["serial"], entry["name"], entry["class"], now()))
    return token


def format_alert(entry: dict) -> str:
    return (
        "\U0001F6A8 BEGONA QURILMA ANIQLANDI\n"
        f"Kompyuter: {entry['host']}\n"
        f"Foydalanuvchi: {entry['user']}\n"
        f"Vaqt: {entry['timestamp']}\n"
        f"Qurilma: {entry['name'] or '?'} [{entry['class']}]\n"
        f"VID {entry['vid']}, PID {entry['pid']}, serial {entry['serial'] or '-'}\n"
        f"Xavf darajasi: {entry['severity']}\n"
        f"Sabab: {entry['reason']}\n"
        + ("\U0001F512 BLOKLANDI: admin ruxsat bermaguncha qurilma ishlamaydi\n"
           if str(entry.get("action", "")).startswith("BLOCKED") else "")
        + ("\u26A0 Bloklab bo'lmadi (huquq yetmadi), qurilma ishlayapti\n"
           if str(entry.get("action", "")).startswith("BLOCK_FAILED") else "")
        + f"Ruxsat berish: deviceguard whitelist add {entry['vid']} {entry['pid']} {entry['serial'] or ''}".rstrip()
    )


class Telegram:
    name = "telegram"

    def __init__(self, cfg: dict):
        self.token = cfg.get("bot_token") or ""
        self.chat_id = str(cfg.get("chat_id") or "")

    def call(self, method: str, params: dict | None = None, timeout: float = 10) -> dict:
        data = urllib.parse.urlencode(params or {}).encode()
        req = urllib.request.Request(API.format(token=self.token, method=method), data=data)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=tls_context()) as r:
                body = json.load(r)
        except urllib.error.HTTPError as exc:
            body = json.load(exc)
        if not body.get("ok"):
            raise RuntimeError(f"Telegram {method}: {body.get('description')}")
        return body["result"]

    def send(self, text: str, approval: str | None = None, buttons: list | None = None) -> None:
        params = {"chat_id": self.chat_id, "text": text[:4000]}
        if buttons:
            params["reply_markup"] = json.dumps({"inline_keyboard": buttons})
        if approval:   # FR-08: admin tasdig'i tugmalari (callback_data <= 64 bayt)
            params["reply_markup"] = json.dumps({"inline_keyboard": [
                [{"text": "\u2705 Ruxsat berish", "callback_data": f"a:{approval}"},
                 {"text": "\u26D4 Rad etish", "callback_data": f"d:{approval}"}],
                [{"text": "\U0001F441 Ruxsat + fayllarni kuzatish", "callback_data": f"w:{approval}"}],
            ]})
        self.call("sendMessage", params)

    def send_document(self, filename: str, content: bytes, caption: str = "",
                      chat_id: str | None = None) -> None:
        boundary = uuid.uuid4().hex
        fields = {"chat_id": chat_id or self.chat_id, "caption": caption[:1000]}
        body = b"".join(
            f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode()
            for k, v in fields.items())
        body += (f'--{boundary}\r\nContent-Disposition: form-data; name="document"; filename="{filename}"\r\n'
                 f"Content-Type: application/octet-stream\r\n\r\n").encode() + content
        body += f"\r\n--{boundary}--\r\n".encode()
        req = urllib.request.Request(API.format(token=self.token, method="sendDocument"), data=body,
                                     headers={"Content-Type": f"multipart/form-data; boundary={boundary}"})
        try:
            with urllib.request.urlopen(req, timeout=60, context=tls_context()) as r:
                res = json.load(r)
        except urllib.error.HTTPError as exc:
            res = json.load(exc)
        if not res.get("ok"):
            raise RuntimeError(f"Telegram sendDocument: {res.get('description')}")

    def chats(self) -> list:
        """Botga yozgan chatlar (chat_id ni topish uchun)."""
        seen = {}
        for u in self.call("getUpdates"):
            msg = u.get("message") or u.get("my_chat_member") or {}
            chat = msg.get("chat")
            if chat:
                seen[chat["id"]] = chat
        return list(seen.values())


class Email:
    name = "email"

    def __init__(self, cfg: dict):
        self.host = cfg.get("smtp_host", "smtp.gmail.com")
        self.port = int(cfg.get("smtp_port", 587))
        self.username = cfg.get("username", "")
        # parolni config.yaml o'rniga muhit o'zgaruvchisida saqlash ham mumkin
        self.password = os.environ.get("DEVICEGUARD_SMTP_PASSWORD") or cfg.get("password", "")
        to = cfg.get("to") or []
        self.to = [to] if isinstance(to, str) else list(to)

    def send(self, text: str, approval: str | None = None) -> None:
        msg = EmailMessage()
        msg["Subject"] = "[DeviceGuard] " + text.splitlines()[0].lstrip("\U0001F6A8 ")
        msg["From"] = self.username
        msg["To"] = ", ".join(self.to)
        msg.set_content(text)
        with smtplib.SMTP(self.host, self.port, timeout=15) as smtp:
            smtp.starttls(context=tls_context())
            smtp.login(self.username, self.password)
            smtp.send_message(msg)


def _email_configured(c: dict) -> bool:
    password = os.environ.get("DEVICEGUARD_SMTP_PASSWORD") or str(c.get("password", ""))
    return bool(c.get("enabled")) and bool(c.get("username")) and bool(c.get("to")) \
        and password not in ("", "PAROL") and "example.com" not in str(c.get("username"))


def _configured(ch_cfg: dict) -> bool:
    token, chat = str(ch_cfg.get("bot_token", "")), str(ch_cfg.get("chat_id", ""))
    return bool(ch_cfg.get("enabled")) and token and chat and "SHU_YERGA" not in token \
        and chat != "ADMIN_CHAT_ID"


class Alerter:
    def __init__(self, cfg: dict, store):
        self.store = store
        self.channels = []
        tg = (cfg.get("alerts") or {}).get("telegram") or {}
        if _configured(tg):
            self.channels.append(Telegram(tg))
        em = (cfg.get("alerts") or {}).get("email") or {}
        if _email_configured(em):
            self.channels.append(Email(em))
        self.use_queue = (cfg.get("alerts") or {}).get("retry_queue", True)
        store.db.executescript(QUEUE_SCHEMA)
        try:   # v0.2 bazasini yangilash
            store.db.execute("ALTER TABLE alert_queue ADD COLUMN approval TEXT")
        except sqlite3.OperationalError:
            pass

    def notify(self, entry: dict, approval: str | None = None) -> str:
        """Natija: ALERT_SENT | ALERT_QUEUED | ALERT_FAILED | NO_CHANNEL.

        approval: oldindan yaratilgan tasdiq tokeni (veb-panel bilan umumiy bo'lishi uchun).
        """
        if not self.channels:
            return "NO_CHANNEL"
        text = format_alert(entry)
        if approval is None and entry.get("status") == "UNKNOWN":
            approval = self._new_approval(entry)
        result = "ALERT_SENT"
        for ch in self.channels:
            try:
                ch.send(text, approval)
            except Exception as exc:
                log.warning("%s: yuborilmadi (%s)", ch.name, exc)
                if self.use_queue:
                    self._enqueue(ch.name, text, str(exc), approval)
                    result = "ALERT_QUEUED"
                else:
                    result = "ALERT_FAILED"
        return result

    def broadcast(self, text: str) -> None:
        """Oddiy xabar (masalan sessiya hisoboti); yuborilmasa navbatga."""
        for ch in self.channels:
            try:
                ch.send(text)
            except Exception as exc:
                log.warning("%s: yuborilmadi (%s)", ch.name, exc)
                if self.use_queue:
                    self._enqueue(ch.name, text, str(exc))

    def _new_approval(self, entry: dict) -> str:
        return new_approval(self.store, entry)

    def _enqueue(self, channel: str, text: str, error: str, approval: str | None = None) -> None:
        from .storage import now
        with self.store._lock, self.store.db:
            self.store.db.execute(
                "INSERT INTO alert_queue (channel, text, created_at, attempts, last_error, approval) "
                "VALUES (?,?,?,1,?,?)", (channel, text, now(), error, approval))

    def flush_queue(self) -> int:
        """Navbatdagi xabarlarni qayta yuborish; yuborilganlar sonini qaytaradi."""
        by_name = {ch.name: ch for ch in self.channels}
        with self.store._lock:
            rows = self.store.db.execute("SELECT * FROM alert_queue ORDER BY id").fetchall()
        sent = 0
        for row in rows:
            ch = by_name.get(row["channel"])
            if ch is None:
                continue
            try:
                ch.send(row["text"] + f"\n(kechikkan xabar, {row['created_at']})", row["approval"])
            except Exception as exc:
                with self.store._lock, self.store.db:
                    self.store.db.execute(
                        "UPDATE alert_queue SET attempts=attempts+1, last_error=? WHERE id=?",
                        (str(exc), row["id"]))
                break          # internet hali yo'q, keyingi safar
            with self.store._lock, self.store.db:
                self.store.db.execute("DELETE FROM alert_queue WHERE id=?", (row["id"],))
            sent += 1
        return sent

    def queue_size(self) -> int:
        with self.store._lock:
            return self.store.db.execute("SELECT COUNT(*) FROM alert_queue").fetchone()[0]

    def start_retry_loop(self, interval: float = 30, stop: threading.Event | None = None) -> threading.Event:
        stop = stop or threading.Event()

        def loop():
            while not stop.wait(interval):
                try:
                    n = self.flush_queue()
                    if n:
                        log.info("Navbatdan %d ta xabar yuborildi", n)
                except Exception:
                    log.exception("navbatni yuborishda xato")

        threading.Thread(target=loop, daemon=True, name="alert-retry").start()
        return stop
