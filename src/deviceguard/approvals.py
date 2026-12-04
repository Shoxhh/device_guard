"""Telegram admin boti.

* Ogohlantirish tugmalari: ruxsat berish / rad etish / ruxsat + fayl kuzatuvi (FR-08).
* Buyruqlar: /devices (qurilmalar va har biri bo'yicha hisobot), /report [24h|7d], /help.
Faqat sozlangan admin chat'idan kelgan so'rovlar bajariladi.
"""
from __future__ import annotations

import json
import logging
import re
import threading
from datetime import timedelta

from . import report
from .alerts import Telegram
from .models import Decision, Device, Severity, Status
from .storage import now

log = logging.getLogger(__name__)

HELP = (
    "DeviceGuard admin boti\n\n"
    "/devices - qurilmalar ro'yxati, har biri bo'yicha hisobot\n"
    "/report 24h - davr bo'yicha umumiy hisobot (HTML fayl); 7d, 30d ham bo'ladi\n"
    "/help - yordam\n\n"
    "Begona qurilma ulanganda ogohlantirish shu yerga keladi."
)
COMMANDS = [
    {"command": "devices", "description": "Qurilmalar va hisobotlar"},
    {"command": "report", "description": "Umumiy hisobot: /report 24h"},
    {"command": "help", "description": "Yordam"},
]


def _period(text: str) -> timedelta | None:
    m = re.fullmatch(r"(\d+)([hd])", text.strip().lower())
    if not m:
        return None
    return timedelta(hours=int(m.group(1))) if m.group(2) == "h" else timedelta(days=int(m.group(1)))


def decide(store, token: str, kind: str, who: str, on_approve=None) -> tuple:
    """Admin qarorini qo'llash (Telegram tugmasi yoki veb-panel buyrug'i).

    kind: "a" ruxsat, "w" ruxsat + fayl kuzatuvi, "d" rad etish.
    Natija: (bajarildimi, xabar). Takror chaqirilsa ikkinchi marta hech narsa qilmaydi.
    """
    with store._lock:
        row = store.db.execute("SELECT * FROM approvals WHERE token=?", (token,)).fetchone()
    if kind not in ("a", "d", "w") or row is None:
        return False, "Noma'lum so'rov"
    if row["decision"]:
        return False, f"Allaqachon hal qilingan: {row['decision']}"

    dev = Device(row["vid"], row["pid"], row["serial"],
                 set(filter(None, (row["classes"] or "").split(","))), name=row["name"] or "")
    if kind in ("a", "w"):
        audit = kind == "w"
        store.whitelist_add(dev.vid, dev.pid, dev.serial, note=f"{who.split(':')[0]}: {dev.name}",
                            approved_by=who, audit=audit)
        decision = Decision(Status.ALLOWED, Severity.INFO, "APPROVED",
                            f"admin ruxsat berdi ({who}){', fayl kuzatuvi yoqildi' if audit else ''}")
        event, verdict = "ADMIN_APPROVED", "APPROVED_AUDIT" if audit else "APPROVED"
        result = ("✅ Ruxsat berildi, fayl faoliyati kuzatiladi" if audit
                  else "✅ Ruxsat berildi, whitelistga qo'shildi")
        if on_approve:
            try:
                if on_approve(dev.vid, dev.pid, dev.serial):
                    result += "\n🔓 Qurilma yoqildi"
                else:
                    result += "\n🔓 Qayta ulanganda yoqiladi"
            except Exception:
                log.exception("Qurilmani yoqishda xato")
    else:
        decision = Decision(Status.UNKNOWN, Severity.HIGH, "DENIED", f"admin rad etdi ({who})")
        event, verdict = "ADMIN_DENIED", "DENIED"
        result = "⛔ Rad etildi"

    with store._lock, store.db:
        store.db.execute(
            "UPDATE approvals SET decision=?, decided_by=?, decided_at=? WHERE token=?",
            (verdict, who, now(), token))
    entry = store.make_entry(dev, decision, event)
    entry["approval"] = token
    store.record(dev, decision, event, entry)
    log.info("%s: %s (%s)", event, dev.describe(), who)
    return True, result


class ApprovalBot:
    def __init__(self, telegram: Telegram, store, on_approve=None):
        self.tg = telegram
        self.store = store
        self.on_approve = on_approve       # block rejimi: (vid, pid, serial) -> qurilmani yoqish
        self.offset = 0

    def _is_admin(self, sender: str, chat_id: str) -> bool:
        # Sozlangan admin (yoki chat_id guruh bo'lsa, shu guruh a'zosi)
        return sender == self.tg.chat_id or (self.tg.chat_id.startswith("-") and chat_id == self.tg.chat_id)

    def handle_update(self, update: dict) -> str | None:
        """Bitta Telegram update'ni qayta ishlaydi; natija matni yoki None."""
        if update.get("message"):
            return self.handle_message(update["message"])
        cb = update.get("callback_query")
        if not cb:
            return None
        sender = str(cb.get("from", {}).get("id"))
        who = cb.get("from", {}).get("username") or sender
        msg = cb.get("message") or {}

        if not self._is_admin(sender, str(msg.get("chat", {}).get("id"))):
            self._answer(cb, "Ruxsat yo'q")
            log.warning("Begona Telegram foydalanuvchisi tugma bosdi: %s", who)
            return None

        kind, _, token = (cb.get("data") or "").partition(":")
        if kind == "r" and token.isdigit():
            return self.send_device_report(cb, int(token))
        if kind == "t" and token.isdigit():
            return self.toggle_audit(cb, int(token))
        if kind not in ("a", "d", "w"):
            self._answer(cb, "Noma'lum so'rov")
            return None
        ok, result = decide(self.store, token, kind, f"telegram:{who}", self.on_approve)
        if not ok:
            self._answer(cb, result)
            return None

        self._answer(cb, result)
        if msg:
            try:
                self.tg.call("editMessageText", {
                    "chat_id": msg["chat"]["id"], "message_id": msg["message_id"],
                    "text": f"{msg.get('text', '')}\n\n{result} ({who}, {now()})"})
            except Exception as exc:
                log.debug("xabarni tahrirlab bo'lmadi: %s", exc)
        return result

    # --- buyruqlar ---
    def handle_message(self, msg: dict) -> str | None:
        text = (msg.get("text") or "").strip()
        if not text.startswith("/"):
            return None
        sender = str(msg.get("from", {}).get("id"))
        if not self._is_admin(sender, str(msg.get("chat", {}).get("id"))):
            log.warning("Begona Telegram foydalanuvchisi buyruq yubordi: %s %s", sender, text[:50])
            return None
        cmd, _, arg = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        if cmd in ("/start", "/help"):
            self.tg.send(HELP)
            return "help"
        if cmd == "/devices":
            return self.send_devices()
        if cmd == "/report":
            return self.send_period_report(arg or "24h")
        self.tg.send("Noma'lum buyruq. /help")
        return None

    def send_devices(self) -> str:
        devs = self.store.devices()
        if not devs:
            self.tg.send("Hali qurilma qayd etilmagan")
            return "devices"
        lines, buttons = ["Qurilmalar (oxirgi ko'rilgani birinchi):"], []
        for d in devs[:30]:
            mark = "\U0001F441" if d["audit"] else ("\u2705" if d["wl_id"] else "\u26A0")
            lines.append(f"{mark} #{d['id']} {d['name'] or '?'} ({d['vid']}:{d['pid']}), hodisalar: {d['n_events']}")
            buttons.append([{"text": f"\U0001F4CB {d['name'] or d['vid'] + ':' + d['pid']}"[:60],
                             "callback_data": f"r:{d['id']}"}])
        lines.append("\n\u2705 ruxsat etilgan  \U0001F441 fayllari kuzatiladi  \u26A0 begona")
        self.tg.send("\n".join(lines), buttons=buttons)
        return "devices"

    def send_device_report(self, cb: dict, device_id: int) -> str | None:
        data = report.device_data(self.store, device_id)
        if data is None:
            self._answer(cb, "Qurilma topilmadi")
            return None
        self._answer(cb, "Hisobot tayyorlanmoqda...")
        dev = data["device"]
        buttons = None
        if dev["wl_id"]:
            label = "Fayl kuzatuvini o'chirish" if dev["audit"] else "\U0001F441 Fayl kuzatuvini yoqish"
            buttons = [[{"text": label, "callback_data": f"t:{device_id}"}]]
        self.tg.send(report.device_text(data), buttons=buttons)
        name = re.sub(r"[^A-Za-z0-9_-]+", "_", dev["name"] or "qurilma")[:40]
        self.tg.send_document(f"deviceguard_{name}_{dev['vid']}_{dev['pid']}.html",
                              report.device_html(data).encode(), caption="To'liq hisobot (brauzerda oching)")
        return "report"

    def toggle_audit(self, cb: dict, device_id: int) -> str | None:
        dev = self.store.device(device_id)
        if dev is None or not dev["wl_id"]:
            self._answer(cb, "Avval qurilmaga ruxsat bering")
            return None
        on = not dev["audit"]
        self.store.whitelist_set_audit(dev["wl_id"], on)
        result = f"{dev['name']}: fayl kuzatuvi {'yoqildi' if on else 'o`chirildi'}"
        self._answer(cb, result)
        self.tg.send(result + ("\n(keyingi ulanishdan boshlab)" if on else ""))
        log.info("Telegram: %s", result)
        return result

    def send_period_report(self, arg: str) -> str | None:
        period = _period(arg)
        if period is None:
            self.tg.send("Format: /report 24h yoki /report 7d")
            return None
        events = self.store.events(since=period, limit=10000)
        sessions = report.collect(self.store, since=period)
        unknown = {(e["vid"], e["pid"], e["serial"]) for e in events if e["severity"] != "INFO"}
        devices = {(e["vid"], e["pid"], e["serial"]) for e in events}
        files: dict = {}
        for s in sessions:
            for a, n in s["counts"].items():
                files[a] = files.get(a, 0) + n
        text = (f"\U0001F4CA Hisobot: oxirgi {arg}\n"
                f"Hodisalar: {len(events)}\nQurilmalar: {len(devices)}, shundan begona: {len(unknown)}\n"
                f"Fayl sessiyalari: {len(sessions)}\nFayl amallari: {report.summary_line(files) if files else 'yo`q'}")
        self.tg.send(text)
        self.tg.send_document(f"deviceguard_hisobot_{arg}.html", report.to_html(sessions).encode(),
                              caption=f"Fayl faoliyati, oxirgi {arg}")
        return "period"

    def _answer(self, cb: dict, text: str) -> None:
        try:
            self.tg.call("answerCallbackQuery", {"callback_query_id": cb["id"], "text": text})
        except Exception as exc:
            log.debug("answerCallbackQuery: %s", exc)

    def poll_once(self, timeout: int = 25) -> None:
        updates = self.tg.call("getUpdates", {
            "offset": self.offset, "timeout": timeout,
            "allowed_updates": '["callback_query", "message"]'}, timeout=timeout + 10)
        for u in updates:
            self.offset = u["update_id"] + 1
            try:
                self.handle_update(u)
            except Exception:
                log.exception("Telegram update'ni qayta ishlashda xato")

    def start(self, stop: threading.Event | None = None) -> threading.Event:
        stop = stop or threading.Event()
        try:
            self.tg.call("setMyCommands", {"commands": json.dumps(COMMANDS)})
        except Exception as exc:
            log.debug("setMyCommands: %s", exc)

        def loop():
            while not stop.is_set():
                try:
                    self.poll_once()
                except Exception as exc:
                    log.debug("getUpdates: %s", exc)
                    stop.wait(10)       # internet yo'q bo'lsa kutib qayta urinish

        threading.Thread(target=loop, daemon=True, name="telegram-approvals").start()
        return stop
