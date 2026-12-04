"""Telegram orqali admin raqamini tasdiqlash va unutilgan login/parolni tiklash.

Bot panel serverining o'zida ishlaydi (getUpdates long polling: webhook va qo'shimcha port kerak emas).

Telegram bot foydalanuvchiga faqat u botda /start bosgandan keyin yoza oladi, shuning uchun raqam
shunday bog'lanadi:
  1. Panel bir martalik havola beradi: https://t.me/<bot>?start=<token>
  2. Foydalanuvchi botda Start bosadi va "Raqamni yuborish" tugmasi bilan o'z raqamini yuboradi
     (Telegram faqat o'z hisobining raqamini shu tugma orqali yuborishga ruxsat beradi; tekshiramiz).
  3. Bot shu chatga 6 xonali kod yuboradi, foydalanuvchi uni panelga kiritadi.
Parolni tiklash: panelda raqam kiritiladi, ro'yxatdagi raqam bo'lsa, bog'langan chatga kod boradi.

Cheklovlar: kod 5 daqiqa amal qiladi, 5 ta noto'g'ri urinishdan keyin bekor bo'ladi, qayta yuborish
60 soniyadan keyin (ko'pi bilan 3 marta), bitta raqamga soatiga ko'pi bilan 5 ta tiklash kodi.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
import threading
import time
import urllib.error
import urllib.request

from .alerts import tls_context

log = logging.getLogger(__name__)

API = "https://api.telegram.org/bot{token}/{method}"
LINK_TTL = 15 * 60          # bot havolasi va butun jarayon
OTP_TTL = 5 * 60
OTP_ATTEMPTS = 5
RESEND_AFTER = 60
MAX_SENDS = 4               # birinchi + 3 ta qayta yuborish
PHONE_HOURLY = 5
PURPOSES = ("register", "link", "reset")


def normalize_phone(phone: str) -> str:
    digits = "".join(c for c in str(phone or "") if c.isdigit())
    return "+" + digits if 7 <= len(digits) <= 15 else ""


def mask_phone(phone: str) -> str:
    return phone[:4] + "*" * max(0, len(phone) - 7) + phone[-3:] if phone else ""


class Flow:
    """Bitta tasdiqlash jarayoni (havola tokeni bo'yicha)."""

    def __init__(self, purpose: str, admin_id: int | None = None):
        self.token = secrets.token_urlsafe(18)
        self.purpose = purpose
        self.admin_id = admin_id            # link: kim ulayapti; reset: kimning paroli
        self.created = time.time()
        self.chat_id: str | None = None
        self.phone = ""
        self.code_hash = ""
        self.code_expires = 0.0
        self.attempts = 0
        self.sends = 0
        self.last_sent = 0.0
        self.verified = False
        self.dead = False

    @property
    def expired(self) -> bool:
        return self.dead or time.time() - self.created > LINK_TTL

    def state(self) -> str:
        if self.expired:
            return "expired"
        if self.verified:
            return "verified"
        if self.code_hash:
            return "code_sent"
        return "waiting"


class TelegramAuth:
    def __init__(self, token: str, hub, api: str = API):
        self.token = token
        self.hub = hub
        self.api = api
        self.username = ""
        self.flows: dict[str, Flow] = {}
        self.phone_sends: dict[str, list[float]] = {}
        self.lock = threading.Lock()
        self.offset = 0
        self.async_send = True

    # --- Telegram API ---
    def call(self, method: str, **params) -> dict:
        req = urllib.request.Request(self.api.format(token=self.token, method=method),
                                     data=json.dumps(params).encode(),
                                     headers={"Content-Type": "application/json"})
        timeout = int(params.get("timeout", 0)) + 15
        with urllib.request.urlopen(req, timeout=timeout, context=tls_context()) as r:
            res = json.load(r)
        if not res.get("ok"):
            raise RuntimeError(res.get("description") or "Telegram xatosi")
        return res["result"]

    def send(self, chat_id, text: str, **extra) -> None:
        try:
            self.call("sendMessage", chat_id=chat_id, text=text, **extra)
        except Exception as exc:
            log.warning("Telegram xabari yuborilmadi: %s", exc)

    def start(self, stop: threading.Event | None = None) -> None:
        def loop():
            while not (stop and stop.is_set()):
                try:
                    if not self.username:
                        self.username = self.call("getMe")["username"]
                        log.info("Telegram bot ishga tushdi: @%s", self.username)
                    for upd in self.call("getUpdates", offset=self.offset, timeout=25,
                                         allowed_updates=["message"]):
                        self.offset = upd["update_id"] + 1
                        try:
                            self.handle(upd)
                        except Exception:
                            log.exception("Telegram xabarini qayta ishlashda xato")
                except Exception as exc:
                    log.warning("Telegram bot: %s", exc)
                    time.sleep(10)
        threading.Thread(target=loop, daemon=True, name="tg-bot").start()

    # --- bot xabarlari ---
    def handle(self, upd: dict) -> None:
        msg = upd.get("message") or {}
        chat = (msg.get("chat") or {}).get("id")
        if chat is None or (msg.get("chat") or {}).get("type") != "private":
            return
        text = str(msg.get("text") or "")
        if text.startswith("/start"):
            arg = text[6:].strip()
            with self.lock:
                flow = self.flows.get(arg)
                if flow is not None and not flow.expired and flow.purpose in ("register", "link") \
                        and flow.chat_id in (None, str(chat)):
                    flow.chat_id = str(chat)
                else:
                    flow = None
            if flow is None:
                self.send(chat, "Bu bot DeviceGuard paneli uchun. Panelda chiqqan havola orqali kiring "
                                "(havola 15 daqiqa amal qiladi).")
                return
            self.send(chat, "Telefon raqamingizni tasdiqlash uchun pastdagi tugmani bosing.",
                      reply_markup={"keyboard": [[{"text": "📱 Raqamni yuborish", "request_contact": True}]],
                                    "resize_keyboard": True, "one_time_keyboard": True})
            return
        contact = msg.get("contact")
        if contact:
            sender = (msg.get("from") or {}).get("id")
            if contact.get("user_id") != sender:
                self.send(chat, "Faqat o'zingizning raqamingizni \"Raqamni yuborish\" tugmasi bilan yuboring.")
                return
            phone = normalize_phone(contact.get("phone_number"))
            with self.lock:
                flow = next((f for f in self.flows.values() if f.chat_id == str(chat) and not f.expired
                             and f.purpose in ("register", "link") and not f.verified), None)
            if flow is None or not phone:
                self.send(chat, "Faol so'rov topilmadi. Paneldan qaytadan boshlang.",
                          reply_markup={"remove_keyboard": True})
                return
            owner = self.hub.admin_by_phone(phone)
            if owner is not None and owner != flow.admin_id:
                self.send(chat, "Bu raqam boshqa hisobga ulangan. Parolni unutgan bo'lsangiz, panelda "
                                "\"Parolni unutdim\" ni bosing.", reply_markup={"remove_keyboard": True})
                flow.dead = True
                return
            flow.phone = phone
            self._send_code(flow, first=True)
            return
        self.send(chat, "Panelda ko'rsatilgan havola orqali kiring.")

    # --- kodlar ---
    def _hash(self, flow: Flow, code: str) -> str:
        return hashlib.sha256((flow.token + ":" + code).encode()).hexdigest()

    def _send_code(self, flow: Flow, first: bool = False, login: str | None = None) -> None:
        code = f"{secrets.randbelow(10**6):06d}"
        with self.lock:
            flow.code_hash = self._hash(flow, code)
            flow.code_expires = time.time() + OTP_TTL
            flow.attempts = 0
            flow.sends += 1
            flow.last_sent = time.time()
        what = {"register": "ro'yxatdan o'tish", "link": "Telegramni ulash", "reset": "login/parolni tiklash"}
        text = f"DeviceGuard: {what[flow.purpose]} kodi: {code}\nKod 5 daqiqa amal qiladi. Uni hech kimga bermang."
        if login:
            text += f"\nLoginingiz: {login}"
        extra = {"reply_markup": {"remove_keyboard": True}} if first else {}
        # fonda yuboriladi: javob vaqtidan raqam ro'yxatda bor-yo'qligini bilib bo'lmasin
        if self.async_send:
            threading.Thread(target=self.send, args=(flow.chat_id, text), kwargs=extra, daemon=True).start()
        else:
            self.send(flow.chat_id, text, **extra)

    def new_flow(self, purpose: str, admin_id: int | None = None) -> Flow:
        if purpose not in PURPOSES:
            raise ValueError("noto'g'ri so'rov")
        flow = Flow(purpose, admin_id)
        with self.lock:
            for t in [t for t, f in self.flows.items() if f.expired]:
                del self.flows[t]
            if len(self.flows) > 5000:
                raise RuntimeError("Juda ko'p so'rov, birozdan keyin urinib ko'ring")
            self.flows[flow.token] = flow
        return flow

    def get(self, token: str, purpose: str | None = None) -> Flow:
        with self.lock:
            flow = self.flows.get(str(token or ""))
        if flow is None or flow.expired or (purpose and flow.purpose != purpose):
            raise LookupError("So'rov muddati tugagan. Qaytadan boshlang")
        return flow

    def start_reset(self, phone: str) -> Flow:
        """Raqam ro'yxatda bo'lsa bog'langan chatga kod yuboradi. Javob har doim bir xil (raqamni sinab bo'lmasin)."""
        phone = normalize_phone(phone)
        if not phone:
            raise ValueError("Telefon raqamini to'liq kiriting, masalan +998901234567")
        flow = self.new_flow("reset")
        now = time.time()
        with self.lock:
            sends = [t for t in self.phone_sends.get(phone, []) if t > now - 3600]
            self.phone_sends[phone] = sends
            allowed = len(sends) < PHONE_HOURLY
            if allowed:
                sends.append(now)
        found = self.hub.admin_by_phone(phone) if allowed else None
        if found is not None:
            chat, login = self.hub.admin_chat(found)
            if chat:
                flow.admin_id, flow.chat_id, flow.phone = found, chat, phone
                self._send_code(flow, login=login)
                return flow
        # topilmadi yoki limit: tashqaridan farqi bilinmasin
        flow.code_hash = "-"
        flow.code_expires = now + OTP_TTL
        return flow

    def resend(self, token: str) -> None:
        flow = self.get(token)
        if not flow.code_hash:
            raise ValueError("Avval botda raqamingizni yuboring")
        wait = int(flow.last_sent + RESEND_AFTER - time.time())
        if wait > 0:
            raise ValueError(f"Qayta yuborish uchun {wait} soniya kuting")
        if flow.sends >= MAX_SENDS:
            flow.dead = True
            raise ValueError("Juda ko'p urinish. Qaytadan boshlang")
        if flow.chat_id:
            self._send_code(flow, login=self.hub.admin_chat(flow.admin_id)[1]
                            if flow.purpose == "reset" else None)
        else:   # reset: noma'lum raqam
            flow.last_sent, flow.sends = time.time(), flow.sends + 1

    def verify(self, token: str, code: str) -> Flow:
        flow = self.get(token)
        if flow.verified:
            return flow
        code = "".join(c for c in str(code or "") if c.isdigit())
        with self.lock:
            if not flow.code_hash:
                raise ValueError("Avval botda raqamingizni yuboring")
            if time.time() > flow.code_expires:
                raise ValueError("Kod muddati tugagan. \"Qayta yuborish\" ni bosing")
            if flow.attempts >= OTP_ATTEMPTS:
                flow.dead = True
                raise PermissionError("Juda ko'p noto'g'ri urinish. Qaytadan boshlang")
            flow.attempts += 1
            ok = flow.chat_id is not None and len(code) == 6 and \
                hmac.compare_digest(flow.code_hash, self._hash(flow, code))
            if not ok:
                left = OTP_ATTEMPTS - flow.attempts
                if left <= 0:
                    flow.dead = True
                    raise PermissionError("Juda ko'p noto'g'ri urinish. Qaytadan boshlang")
                raise PermissionError(f"Kod noto'g'ri. Yana {left} ta urinish qoldi")
            flow.verified = True
        return flow

    def consume(self, token: str, purpose: str) -> Flow:
        flow = self.get(token, purpose)
        if not flow.verified:
            raise PermissionError("Telegram raqami tasdiqlanmagan")
        with self.lock:
            flow.dead = True
        return flow

    def status(self, token: str) -> dict:
        with self.lock:
            flow = self.flows.get(str(token or ""))
        if flow is None:
            return {"state": "expired"}
        return {"state": flow.state(), "phone": mask_phone(flow.phone),
                "resend_in": max(0, int(flow.last_sent + RESEND_AFTER - time.time())) if flow.last_sent else 0}

    def link(self, flow: Flow) -> str:
        return f"https://t.me/{self.username}?start={flow.token}" if self.username else ""
