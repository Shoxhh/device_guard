"""DeviceGuard markaziy veb-paneli: barcha kompyuterlar bitta joyda.

Ishga tushirish: `deviceguard server` (config.yaml dagi `server:` bo'limi).
Faqat standart kutubxona (http.server + sqlite3), qo'shimcha o'rnatish talab qilmaydi.

API:
  POST /api/agent/enroll    agent: {code, agent} -> shu kompyuterning alohida kaliti (ulanish kodi bilan)
  POST /api/agent/check     o'rnatuvchi: {code} -> kod to'g'rimi, qaysi guruh (kod sarflanmaydi)
  GET  /download/windows?code=..  Setup.exe (fayl nomiga ulanish kodi qo'shiladi, o'rnatuvchi uni o'zi o'qiydi)
  GET  /download/linux            deviceguard-<versiya>-linux.tar.gz (ichida install.sh)
  POST /api/agent/sync      agent (Bearer kompyuter kaliti yoki eski umumiy agent_key): holat + hodisalar
  GET  /api/public          login sahifasi uchun: ro'yxatdan o'tish yoqilganmi
  POST /api/register        {user, password}  yangi admin (o'z guruhlari va kompyuterlarini ko'radi)
  POST /api/login|logout    admin sessiyasi (cookie)
  GET  /api/overview        kompyuterlar, kutilayotgan tasdiqlar, so'nggi hodisalar
  GET  /api/computer?id=..  bitta kompyuter: qurilmalari va hodisalari
  POST /api/decide          {agent, token, kind: a|w|d}
  POST /api/forget          {agent}  kompyuterni ro'yxatdan o'chirish
  POST /api/account         {current, user, password}  o'z login/parolini almashtirish
  GET  /api/groups          guruhlar va faol ulanish kodlari
  POST /api/groups          {name} | /api/groups/delete {id} | /api/move {agent, group}
  POST /api/codes           {group, minutes} -> vaqtli ulanish kodi | /api/codes/revoke {code}
  GET  /api/admins          (bosh admin) adminlar ro'yxati
  POST /api/admins/update   (bosh admin) {id, disabled?, password?}

Bosh admin: config.yaml dagi (yoki panelda almashtirilgan) admin, hamma narsani ko'radi.
Boshqa adminlar: /api/register orqali, faqat o'z guruhlaridagi kompyuterlarni ko'radi.
"""
from __future__ import annotations

import base64
import csv
import io
import hashlib
import hmac
import json
import logging
import os
import secrets
import sqlite3
import ssl
import threading
import time
from typing import NamedTuple
from datetime import datetime, timedelta, timezone
from http import cookies
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from . import __version__
from .webui import PAGE

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS agents (
    id TEXT PRIMARY KEY, host TEXT, username TEXT, os TEXT, version TEXT, mode TEXT,
    whitelist INTEGER, ip TEXT, first_seen TEXT NOT NULL, last_seen TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY, uid TEXT UNIQUE, agent_id TEXT NOT NULL, ts TEXT NOT NULL,
    received TEXT NOT NULL, event TEXT, username TEXT, vid TEXT, pid TEXT, serial TEXT,
    name TEXT, class TEXT, status TEXT, severity TEXT, action TEXT, reason TEXT, approval TEXT
);
CREATE INDEX IF NOT EXISTS events_agent ON events(agent_id, id);
CREATE INDEX IF NOT EXISTS events_received ON events(received);
CREATE TABLE IF NOT EXISTS approvals (
    agent_id TEXT NOT NULL, token TEXT NOT NULL, created TEXT NOT NULL,
    vid TEXT, pid TEXT, serial TEXT, name TEXT, class TEXT, severity TEXT, username TEXT,
    action TEXT, state TEXT NOT NULL DEFAULT 'open',   -- open | sent | APPROVED | APPROVED_AUDIT | DENIED | CLOSED
    decided_by TEXT, decided_at TEXT, note TEXT,
    PRIMARY KEY (agent_id, token)
);
CREATE TABLE IF NOT EXISTS commands (
    id INTEGER PRIMARY KEY, agent_id TEXT NOT NULL, kind TEXT NOT NULL, token TEXT,
    created TEXT NOT NULL, created_by TEXT, done_at TEXT, result TEXT
);
CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS admins (
    id INTEGER PRIMARY KEY, username TEXT NOT NULL UNIQUE COLLATE NOCASE, password TEXT NOT NULL,
    created TEXT NOT NULL, disabled INTEGER NOT NULL DEFAULT 0, last_login TEXT
);
CREATE TABLE IF NOT EXISTS groups (
    id INTEGER PRIMARY KEY, owner INTEGER NOT NULL,          -- 0 = bosh admin, aks holda admins.id
    name TEXT NOT NULL, created TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS files (
    id INTEGER PRIMARY KEY, uid TEXT UNIQUE, agent_id TEXT NOT NULL, ts TEXT, received TEXT NOT NULL,
    session INTEGER, action TEXT, path TEXT, dest_path TEXT, size INTEGER, sha256 TEXT,
    vid TEXT, pid TEXT, serial TEXT, name TEXT, username TEXT
);
CREATE INDEX IF NOT EXISTS files_received ON files(received);
CREATE INDEX IF NOT EXISTS files_agent ON files(agent_id, id);
CREATE TABLE IF NOT EXISTS audit (
    id INTEGER PRIMARY KEY, ts TEXT NOT NULL, admin_id INTEGER,   -- admin_id: 0 bosh admin, NULL tizim/noma'lum
    admin TEXT, action TEXT NOT NULL, target TEXT, detail TEXT, ip TEXT
);
CREATE INDEX IF NOT EXISTS audit_ts ON audit(ts);
CREATE TABLE IF NOT EXISTS enroll_codes (
    code TEXT PRIMARY KEY, group_id INTEGER NOT NULL, created_by TEXT, created TEXT NOT NULL,
    expires TEXT NOT NULL, uses INTEGER NOT NULL DEFAULT 0
);
"""
AGENT_COLUMNS = {"group_id": "INTEGER", "key_hash": "TEXT", "enrolled_at": "TEXT"}
ADMIN_COLUMNS = {"phone": "TEXT", "tg_chat": "TEXT"}
CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"     # 0/O, 1/I/L kabi chalkash belgilarsiz
CODE_MINUTES = (15, 60, 240, 1440)
DEFAULT_GROUP = "Asosiy guruh"
REPORT_LIMIT = 5000
CSV_KINDS = ("events", "files", "computers", "audit")


class Who(NamedTuple):
    """Panelga kirgan admin: id=0 bosh admin, aks holda admins.id."""
    id: int
    user: str

    @property
    def owner(self) -> bool:
        return self.id == 0


OWNER_SCOPE = ("1=1", ())


def key_hash(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def normalize_code(code: str) -> str:
    return "".join(c for c in str(code).upper() if c.isalnum())


def pretty_code(code: str) -> str:
    return code[:4] + "-" + code[4:]
DOWNLOAD_URL = "https://github.com/Shoxhh/device_guard/releases/latest"
SETUP_GLOB = "DeviceGuard-Setup-*.exe"
LINUX_GLOB = "deviceguard-*-linux.tar.gz"
DECIDED = {"ADMIN_APPROVED": "APPROVED", "ADMIN_DENIED": "DENIED"}
MAX_BODY = 4 * 1024 * 1024
SESSION_HOURS = 12
PLACEHOLDERS = ("", "AGENT_KALITI_SHU_YERGA", "ADMIN_PAROLI_SHU_YERGA")
MIN_PASSWORD = 8


def utcnow() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


# --- parol xeshi (config.yaml da ochiq parol o'rniga) ---
def hash_password(password: str, iterations: int = 200_000) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return f"pbkdf2_sha256${iterations}${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def check_password(password: str, stored: str) -> bool:
    if stored.startswith("pbkdf2_sha256$"):
        try:
            _, it, salt, digest = stored.split("$")
            calc = hashlib.pbkdf2_hmac("sha256", password.encode(), base64.b64decode(salt), int(it))
            return hmac.compare_digest(calc, base64.b64decode(digest))
        except (ValueError, TypeError):
            return False
    return hmac.compare_digest(password.encode(), stored.encode())


class Hub:
    """Server bazasi va biznes-mantiq (HTTP'dan alohida, test qilish oson)."""

    def __init__(self, db_path: str, offline_after: float = 30):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        cols = {r["name"] for r in self.db.execute("PRAGMA table_info(agents)")}
        for col, typ in AGENT_COLUMNS.items():
            if col not in cols:
                self.db.execute(f"ALTER TABLE agents ADD COLUMN {col} {typ}")
        cols = {r["name"] for r in self.db.execute("PRAGMA table_info(admins)")}
        for col, typ in ADMIN_COLUMNS.items():
            if col not in cols:
                self.db.execute(f"ALTER TABLE admins ADD COLUMN {col} {typ}")
        self.db.execute("CREATE INDEX IF NOT EXISTS agents_key ON agents(key_hash)")
        self.db.execute("CREATE INDEX IF NOT EXISTS agents_group ON agents(group_id)")
        if not self.db.execute("SELECT 1 FROM groups WHERE owner=0").fetchone():
            self.db.execute("INSERT INTO groups (owner, name, created) VALUES (0,?,?)", (DEFAULT_GROUP, utcnow()))
        self.db.commit()
        self.lock = threading.Lock()
        self.offline_after = offline_after
        self.owner_user = "admin"           # WebServer to'ldiradi (Telegram orqali tiklashda login aytiladi)

    # --- agent ---
    def sync(self, body: dict, ip: str) -> dict:
        agent = body.get("agent") or {}
        aid = str(agent.get("id") or "")
        if not (8 <= len(aid) <= 64) or not aid.isalnum():
            raise ValueError("agent.id noto'g'ri")
        now = utcnow()
        with self.lock, self.db:
            self.db.execute(
                "INSERT INTO agents (id, host, username, os, version, mode, whitelist, ip, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET host=excluded.host, "
                "username=excluded.username, os=excluded.os, version=excluded.version, mode=excluded.mode, "
                "whitelist=excluded.whitelist, ip=excluded.ip, last_seen=excluded.last_seen",
                (aid, _s(agent.get("host")), _s(agent.get("user")), _s(agent.get("os")),
                 _s(agent.get("version")), _s(agent.get("mode")), _int(agent.get("whitelist")), ip, now, now))
            for e in (body.get("events") or [])[:1000]:
                if isinstance(e, dict):
                    self._event(aid, e, now)
            for f in (body.get("files") or [])[:1000]:
                if isinstance(f, dict):
                    self.db.execute(
                        "INSERT OR IGNORE INTO files (uid, agent_id, ts, received, session, action, path, dest_path, "
                        "size, sha256, vid, pid, serial, name, username) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (_s(f.get("uid")) or secrets.token_hex(16), aid, _s(f.get("timestamp")) or now, now,
                         _int(f.get("session")), _s(f.get("action")), _s(f.get("path")), _s(f.get("dest_path")),
                         _int(f.get("size")), _s(f.get("sha256")), _s(f.get("vid")), _s(f.get("pid")),
                         _s(f.get("serial")), _s(f.get("name")), _s(f.get("user"))))
            for ack in (body.get("acks") or [])[:1000]:
                if isinstance(ack, dict):
                    self._ack(aid, ack, now)
            rows = self.db.execute(
                "SELECT c.id, c.kind, c.token, c.created_by FROM commands c WHERE c.agent_id=? AND c.done_at IS NULL "
                "ORDER BY c.id", (aid,)).fetchall()
        return {"ok": True, "server_time": now,
                "commands": [{"id": r["id"], "kind": r["kind"], "token": r["token"], "by": r["created_by"]}
                             for r in rows]}

    def _event(self, aid: str, e: dict, now: str) -> None:
        uid = _s(e.get("uid")) or secrets.token_hex(16)
        cur = self.db.execute(
            "INSERT OR IGNORE INTO events (uid, agent_id, ts, received, event, username, vid, pid, serial, name, "
            "class, status, severity, action, reason, approval) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (uid, aid, _s(e.get("timestamp")) or now, now, _s(e.get("event")), _s(e.get("user")),
             _s(e.get("vid")), _s(e.get("pid")), _s(e.get("serial")), _s(e.get("name")), _s(e.get("class")),
             _s(e.get("status")), _s(e.get("severity")), _s(e.get("action")), _s(e.get("reason")),
             _s(e.get("approval"))))
        token = _s(e.get("approval"))
        if cur.rowcount == 0 or not token:
            return
        event = e.get("event")
        if event in DECIDED:
            state = DECIDED[event]
            if state == "APPROVED" and "fayl kuzatuvi" in str(e.get("reason", "")):
                state = "APPROVED_AUDIT"
            reason = str(e.get("reason") or "")
            who = reason[reason.find("(") + 1:reason.rfind(")")] if "(" in reason else ""
            self.db.execute(
                "UPDATE approvals SET state=?, decided_by=?, decided_at=? WHERE agent_id=? AND token=?",
                (state, who, _s(e.get("timestamp")) or now, aid, token))
        elif e.get("status") == "UNKNOWN":
            self.db.execute(
                "INSERT OR IGNORE INTO approvals (agent_id, token, created, vid, pid, serial, name, class, "
                "severity, username, action) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (aid, token, _s(e.get("timestamp")) or now, _s(e.get("vid")), _s(e.get("pid")),
                 _s(e.get("serial")), _s(e.get("name")), _s(e.get("class")), _s(e.get("severity")),
                 _s(e.get("user")), _s(e.get("action"))))

    def _ack(self, aid: str, ack: dict, now: str) -> None:
        row = self.db.execute("SELECT * FROM commands WHERE id=? AND agent_id=? AND done_at IS NULL",
                              (_int(ack.get("id")), aid)).fetchone()
        if row is None:
            return
        result = _s(ack.get("result"))
        self.db.execute("UPDATE commands SET done_at=?, result=? WHERE id=?", (now, result, row["id"]))
        # Kompyuter qaror qabul qilmagan bo'lsa (masalan Telegramda allaqachon hal qilingan)
        self.db.execute(
            "UPDATE approvals SET state='CLOSED', note=?, decided_at=? WHERE agent_id=? AND token=? "
            "AND state IN ('open','sent')", (result, now, aid, row["token"]))

    # --- admin ---
    def decide(self, aid: str, token: str, kind: str, admin: str) -> str:
        if kind not in ("a", "w", "d"):
            raise ValueError("kind: a | w | d")
        with self.lock, self.db:
            row = self.db.execute("SELECT state FROM approvals WHERE agent_id=? AND token=?",
                                  (aid, token)).fetchone()
            if row is None:
                raise LookupError("so'rov topilmadi")
            if row["state"] != "open":
                return row["state"]
            self.db.execute("INSERT INTO commands (agent_id, kind, token, created, created_by) VALUES (?,?,?,?,?)",
                            (aid, kind, token, utcnow(), admin))
            self.db.execute("UPDATE approvals SET state='sent', decided_by=? WHERE agent_id=? AND token=?",
                            (admin, aid, token))
        log.info("Admin %s: %s -> %s/%s", admin, kind, aid, token)
        return "sent"

    # --- panelda almashtirilgan admin login/paroli (config.yaml dagidan ustun) ---
    def get_admin(self) -> tuple[str, str] | None:
        with self.lock:
            rows = dict(self.db.execute(
                "SELECT key, value FROM settings WHERE key IN ('admin_user','admin_password')").fetchall())
        if rows.get("admin_user") and rows.get("admin_password"):
            return rows["admin_user"], rows["admin_password"]
        return None

    def set_admin(self, user: str, password_hash: str) -> None:
        with self.lock, self.db:
            self.db.executemany("INSERT INTO settings (key, value) VALUES (?,?) "
                                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                                [("admin_user", user), ("admin_password", password_hash),
                                 ("admin_changed_at", utcnow())])

    def reset_admin(self) -> bool:
        with self.lock, self.db:
            return self.db.execute("DELETE FROM settings WHERE key IN "
                                   "('admin_user','admin_password','admin_changed_at')").rowcount > 0

    def forget(self, aid: str) -> bool:
        with self.lock, self.db:
            n = self.db.execute("DELETE FROM agents WHERE id=?", (aid,)).rowcount
            for table in ("events", "approvals", "commands", "files"):
                self.db.execute(f"DELETE FROM {table} WHERE agent_id=?", (aid,))
        return n == 1

    # --- ko'rinish doirasi: bosh admin hammasini, boshqalar faqat o'z guruhlarini ko'radi ---
    @staticmethod
    def scope(who: Who | None) -> tuple[str, tuple]:
        if who is None or who.owner:
            return OWNER_SCOPE
        return "a.group_id IN (SELECT id FROM groups WHERE owner=?)", (who.id,)

    def visible(self, who: Who, aid: str) -> bool:
        where, params = self.scope(who)
        with self.lock:
            return self.db.execute(f"SELECT 1 FROM agents a WHERE a.id=? AND {where}",
                                   (aid, *params)).fetchone() is not None

    def _group(self, who: Who, gid) -> sqlite3.Row:
        try:
            gid = int(gid)
        except (TypeError, ValueError):
            raise ValueError("guruh noto'g'ri") from None
        row = self.db.execute("SELECT * FROM groups WHERE id=?", (gid,)).fetchone()
        if row is None or not (who.owner or row["owner"] == who.id):
            raise LookupError("guruh topilmadi")
        return row

    # --- guruhlar ---
    def groups(self, who: Who) -> list[dict]:
        now = utcnow()
        q = ("SELECT g.*, COALESCE(ad.username, '') AS owner_name, "
             "(SELECT COUNT(*) FROM agents a WHERE a.group_id=g.id) AS computers "
             "FROM groups g LEFT JOIN admins ad ON ad.id=g.owner ")
        with self.lock:
            rows = [dict(r) for r in (self.db.execute(q + "ORDER BY g.owner, g.id") if who.owner else
                                      self.db.execute(q + "WHERE g.owner=? ORDER BY g.id", (who.id,)))]
            codes = self.db.execute("SELECT * FROM enroll_codes WHERE expires>? ORDER BY created DESC",
                                    (now,)).fetchall()
        by_group: dict = {}
        for c in codes:
            by_group.setdefault(c["group_id"], []).append(
                {"code": pretty_code(c["code"]), "expires": c["expires"], "uses": c["uses"],
                 "created_by": c["created_by"]})
        for r in rows:
            r["codes"] = by_group.get(r["id"], [])
            r["mine"] = r["owner"] == who.id
        return rows

    def create_group(self, who: Who, name: str) -> int:
        name = " ".join(str(name or "").split())
        if not 1 <= len(name) <= 60:
            raise ValueError("Guruh nomi 1-60 belgi bo'lsin")
        with self.lock, self.db:
            return self.db.execute("INSERT INTO groups (owner, name, created) VALUES (?,?,?)",
                                   (who.id, name, utcnow())).lastrowid

    def rename_group(self, who: Who, gid, name: str) -> None:
        name = " ".join(str(name or "").split())
        if not 1 <= len(name) <= 60:
            raise ValueError("Guruh nomi 1-60 belgi bo'lsin")
        with self.lock, self.db:
            g = self._group(who, gid)
            self.db.execute("UPDATE groups SET name=? WHERE id=?", (name, g["id"]))

    def delete_group(self, who: Who, gid) -> None:
        with self.lock, self.db:
            g = self._group(who, gid)
            if self.db.execute("SELECT 1 FROM agents WHERE group_id=?", (g["id"],)).fetchone():
                raise ValueError("Guruhda kompyuterlar bor: avval ularni boshqa guruhga o'tkazing yoki o'chiring")
            self.db.execute("DELETE FROM enroll_codes WHERE group_id=?", (g["id"],))
            self.db.execute("DELETE FROM groups WHERE id=?", (g["id"],))

    def move_agent(self, who: Who, aid: str, gid) -> None:
        with self.lock, self.db:
            g = self._group(who, gid)
            where, params = self.scope(who)
            n = self.db.execute(f"UPDATE agents SET group_id=? WHERE id=? AND id IN "
                                f"(SELECT a.id FROM agents a WHERE {where})", (g["id"], aid, *params)).rowcount
        if n != 1:
            raise LookupError("kompyuter topilmadi")

    # --- ulanish kodlari va kompyuter kalitlari ---
    def new_code(self, who: Who, gid, minutes) -> dict:
        try:
            minutes = int(minutes or 60)
        except (TypeError, ValueError):
            minutes = 60
        if minutes not in CODE_MINUTES:
            raise ValueError("Kod muddati noto'g'ri")
        code = "".join(secrets.choice(CODE_ALPHABET) for _ in range(8))
        expires = (datetime.now(timezone.utc) + timedelta(minutes=minutes)).isoformat(timespec="seconds")
        with self.lock, self.db:
            g = self._group(who, gid)
            self.db.execute("DELETE FROM enroll_codes WHERE expires<=?", (utcnow(),))
            self.db.execute("INSERT INTO enroll_codes (code, group_id, created_by, created, expires) "
                            "VALUES (?,?,?,?,?)", (code, g["id"], who.user, utcnow(), expires))
        return {"code": pretty_code(code), "expires": expires, "group": g["name"], "minutes": minutes}

    def revoke_code(self, who: Who, code: str) -> bool:
        code = normalize_code(code)
        with self.lock, self.db:
            row = self.db.execute("SELECT group_id FROM enroll_codes WHERE code=?", (code,)).fetchone()
            if row is None:
                return False
            self._group(who, row["group_id"])
            return self.db.execute("DELETE FROM enroll_codes WHERE code=?", (code,)).rowcount == 1

    def check_code(self, code: str) -> dict:
        with self.lock:
            row = self.db.execute("SELECT g.name, c.expires FROM enroll_codes c JOIN groups g ON g.id=c.group_id "
                                  "WHERE c.code=? AND c.expires>?", (normalize_code(code), utcnow())).fetchone()
        if row is None:
            raise PermissionError("Ulanish kodi noto'g'ri yoki muddati tugagan")
        return {"ok": True, "group": row["name"], "expires": row["expires"]}

    def enroll(self, code: str, agent: dict, ip: str) -> dict:
        """Ulanish kodi to'g'ri bo'lsa kompyuterni guruhga biriktiradi va unga alohida kalit beradi."""
        aid = str(agent.get("id") or "")
        if not (8 <= len(aid) <= 64) or not aid.isalnum():
            raise ValueError("agent.id noto'g'ri")
        code = normalize_code(code)
        now = utcnow()
        key = "dgk_" + secrets.token_urlsafe(32)
        with self.lock, self.db:
            row = self.db.execute("SELECT c.group_id, c.created_by, g.name, g.owner FROM enroll_codes c JOIN groups g ON g.id=c.group_id "
                                  "WHERE c.code=? AND c.expires>?", (code, now)).fetchone()
            if row is None:
                raise PermissionError("Ulanish kodi noto'g'ri yoki muddati tugagan")
            self.db.execute(
                "INSERT INTO agents (id, host, username, os, version, ip, first_seen, last_seen, "
                "group_id, key_hash, enrolled_at) VALUES (?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(id) DO UPDATE SET host=excluded.host, username=excluded.username, os=excluded.os, "
                "version=excluded.version, ip=excluded.ip, last_seen=excluded.last_seen, "
                "group_id=excluded.group_id, key_hash=excluded.key_hash, enrolled_at=excluded.enrolled_at",
                (aid, _s(agent.get("host")), _s(agent.get("user")), _s(agent.get("os")), _s(agent.get("version")),
                 ip, now, now, row["group_id"], key_hash(key), now))
            self.db.execute("UPDATE enroll_codes SET uses=uses+1 WHERE code=?", (code,))
        self.audit(None, "enroll", _s(agent.get("host")) or aid,
                   f"{row['name']} (kod {pretty_code(code)}, {row['created_by'] or ''})", ip, admin_id=row["owner"])
        log.info("Kompyuter ulandi: %s (%s) -> guruh %r", agent.get("host"), ip, row["name"])
        return {"ok": True, "key": key, "agent_id": aid, "group": row["name"]}

    def agent_by_key(self, key: str) -> str | None:
        if not key.startswith("dgk_"):
            return None
        with self.lock:
            row = self.db.execute("SELECT id FROM agents WHERE key_hash=?", (key_hash(key),)).fetchone()
        return row["id"] if row else None

    # --- Telegram: raqam va chat (bosh admin uchun settings jadvalida) ---
    def admin_by_phone(self, phone: str) -> int | None:
        with self.lock:
            row = self.db.execute("SELECT value FROM settings WHERE key='owner_phone'").fetchone()
            if row and row["value"] == phone:
                return 0
            row = self.db.execute("SELECT id FROM admins WHERE phone=?", (phone,)).fetchone()
        return row["id"] if row else None

    def admin_chat(self, aid: int | None) -> tuple[str | None, str | None]:
        """(chat_id, login) yoki (None, None)."""
        with self.lock:
            if aid == 0:
                row = self.db.execute("SELECT value FROM settings WHERE key='owner_chat'").fetchone()
                return (row["value"] if row else None), self.owner_user
            row = self.db.execute("SELECT tg_chat, username, disabled FROM admins WHERE id=?", (aid,)).fetchone()
        if row is None or row["disabled"]:
            return None, None
        return row["tg_chat"], row["username"]

    def admin_phone(self, aid: int) -> str:
        with self.lock:
            if aid == 0:
                row = self.db.execute("SELECT value AS phone FROM settings WHERE key='owner_phone'").fetchone()
            else:
                row = self.db.execute("SELECT phone FROM admins WHERE id=?", (aid,)).fetchone()
        return (row["phone"] if row else None) or ""

    def set_telegram(self, aid: int, phone: str, chat: str) -> None:
        with self.lock, self.db:
            other = self.db.execute("SELECT id FROM admins WHERE phone=? AND id!=?", (phone, aid)).fetchone()
            owner = self.db.execute("SELECT value FROM settings WHERE key='owner_phone'").fetchone()
            if other or (aid != 0 and owner and owner["value"] == phone):
                raise ValueError("Bu raqam boshqa hisobga ulangan")
            if aid == 0:
                self.db.executemany("INSERT INTO settings (key, value) VALUES (?,?) "
                                    "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                                    [("owner_phone", phone), ("owner_chat", chat)])
            elif self.db.execute("UPDATE admins SET phone=?, tg_chat=? WHERE id=?", (phone, chat, aid)).rowcount != 1:
                raise LookupError("admin topilmadi")

    # --- qo'shimcha adminlar ---
    def find_admin(self, user: str) -> sqlite3.Row | None:
        with self.lock:
            return self.db.execute("SELECT * FROM admins WHERE username=?", (user,)).fetchone()

    def get_admin_row(self, aid: int) -> sqlite3.Row | None:
        with self.lock:
            return self.db.execute("SELECT * FROM admins WHERE id=?", (aid,)).fetchone()

    def create_admin(self, user: str, password_hash: str, phone: str | None = None, chat: str | None = None) -> int:
        with self.lock, self.db:
            if self.db.execute("SELECT 1 FROM admins WHERE username=?", (user,)).fetchone():
                raise ValueError("Bu login band. Boshqasini tanlang")
            if phone and self.db.execute("SELECT 1 FROM admins WHERE phone=? UNION SELECT 1 FROM settings "
                                         "WHERE key='owner_phone' AND value=?", (phone, phone)).fetchone():
                raise ValueError("Bu raqam boshqa hisobga ulangan")
            aid = self.db.execute("INSERT INTO admins (username, password, created, phone, tg_chat) "
                                  "VALUES (?,?,?,?,?)", (user, password_hash, utcnow(), phone, chat)).lastrowid
            self.db.execute("INSERT INTO groups (owner, name, created) VALUES (?,?,?)", (aid, DEFAULT_GROUP, utcnow()))
        return aid

    def update_admin(self, aid: int, *, user: str | None = None, password_hash: str | None = None,
                     disabled: bool | None = None, last_login: bool = False) -> None:
        sets, params = [], []
        if user is not None:
            sets.append("username=?"); params.append(user)
        if password_hash is not None:
            sets.append("password=?"); params.append(password_hash)
        if disabled is not None:
            sets.append("disabled=?"); params.append(1 if disabled else 0)
        if last_login:
            sets.append("last_login=?"); params.append(utcnow())
        if not sets:
            return
        with self.lock, self.db:
            if user is not None and self.db.execute("SELECT 1 FROM admins WHERE username=? AND id!=?",
                                                    (user, aid)).fetchone():
                raise ValueError("Bu login band. Boshqasini tanlang")
            if self.db.execute(f"UPDATE admins SET {', '.join(sets)} WHERE id=?", (*params, aid)).rowcount != 1:
                raise LookupError("admin topilmadi")

    def list_admins(self) -> list[dict]:
        with self.lock:
            return [dict(r) for r in self.db.execute(
                "SELECT ad.id, ad.username, ad.created, ad.disabled, ad.last_login, "
                "CASE WHEN ad.phone IS NULL THEN '' ELSE substr(ad.phone,1,4) || '***' || substr(ad.phone,-3) END "
                "AS phone, "
                "(SELECT COUNT(*) FROM groups g WHERE g.owner=ad.id) AS groups, "
                "(SELECT COUNT(*) FROM agents a JOIN groups g ON g.id=a.group_id WHERE g.owner=ad.id) AS computers "
                "FROM admins ad ORDER BY ad.id")]

    def _online(self, last_seen: str) -> bool:
        try:
            age = datetime.now(timezone.utc) - datetime.fromisoformat(last_seen)
        except ValueError:
            return False
        return age.total_seconds() <= self.offline_after

    def overview(self, who: Who | None = None, events_limit: int = 150) -> dict:
        day = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(timespec="seconds")
        where, sp = self.scope(who)
        with self.lock:
            agents = [dict(r) for r in self.db.execute(
                "SELECT a.id, a.host, a.username, a.os, a.version, a.mode, a.whitelist, a.ip, a.first_seen, "
                "a.last_seen, a.group_id, a.enrolled_at, g.name AS group_name, "
                "(SELECT COUNT(*) FROM events e WHERE e.agent_id=a.id AND e.received>=?) AS events_24h, "
                "(SELECT COUNT(*) FROM events e WHERE e.agent_id=a.id AND e.received>=? "
                "  AND e.severity IN ('HIGH','CRITICAL') AND e.event NOT IN ('DEVICE_DISCONNECTED')) AS unknown_24h, "
                "(SELECT COUNT(*) FROM approvals p WHERE p.agent_id=a.id AND p.state IN ('open','sent')) AS pending "
                f"FROM agents a LEFT JOIN groups g ON g.id=a.group_id WHERE {where} "
                "ORDER BY a.host COLLATE NOCASE", (day, day, *sp))]
            pending = [dict(r) for r in self.db.execute(
                "SELECT p.*, a.host FROM approvals p JOIN agents a ON a.id=p.agent_id "
                f"WHERE p.state IN ('open','sent') AND {where} ORDER BY p.created DESC", sp)]
            events = [dict(r) for r in self.db.execute(
                "SELECT e.*, a.host FROM events e JOIN agents a ON a.id=e.agent_id "
                f"WHERE {where} ORDER BY e.id DESC LIMIT ?", (*sp, events_limit))]
            hourly_rows = self.db.execute(
                "SELECT substr(e.received,1,13) AS h, COUNT(*) AS n, "
                "SUM(e.severity IN ('HIGH','CRITICAL') AND e.event!='DEVICE_DISCONNECTED') AS bad "
                f"FROM events e JOIN agents a ON a.id=e.agent_id WHERE e.received>=? AND {where} GROUP BY h",
                (day, *sp)).fetchall()
        by_hour = {r["h"]: (r["n"], r["bad"] or 0) for r in hourly_rows}
        top = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
        hourly = []
        for i in range(23, -1, -1):
            t = top - timedelta(hours=i)
            n, bad = by_hour.get(t.isoformat()[:13], (0, 0))
            hourly.append({"hour": t.isoformat(timespec="seconds"), "events": n, "unknown": bad})
        for a in agents:
            a["online"] = self._online(a["last_seen"])
        return {
            "version": __version__, "server_time": utcnow(), "offline_after": self.offline_after,
            "stats": {
                "computers": len(agents), "online": sum(a["online"] for a in agents),
                "pending": len(pending), "unknown_24h": sum(a["unknown_24h"] for a in agents),
                "events_24h": sum(a["events_24h"] for a in agents),
            },
            "agents": agents, "pending": pending, "events": events, "hourly": hourly,
        }

    def computer(self, aid: str, who: Who | None = None) -> dict | None:
        where, sp = self.scope(who)
        with self.lock:
            agent = self.db.execute(
                "SELECT a.id, a.host, a.username, a.os, a.version, a.mode, a.whitelist, a.ip, a.first_seen, "
                "a.last_seen, a.group_id, a.enrolled_at, g.name AS group_name "
                f"FROM agents a LEFT JOIN groups g ON g.id=a.group_id WHERE a.id=? AND {where}",
                (aid, *sp)).fetchone()
            if agent is None:
                return None
            devices = [dict(r) for r in self.db.execute(
                "SELECT vid, pid, serial, MAX(name) AS name, MAX(class) AS class, COUNT(*) AS n, "
                "MIN(ts) AS first_seen, MAX(ts) AS last_seen, "
                "(SELECT e2.event FROM events e2 WHERE e2.agent_id=e.agent_id AND e2.vid=e.vid AND e2.pid=e.pid "
                "  AND IFNULL(e2.serial,'')=IFNULL(e.serial,'') ORDER BY e2.id DESC LIMIT 1) AS last_event, "
                "(SELECT e2.status FROM events e2 WHERE e2.agent_id=e.agent_id AND e2.vid=e.vid AND e2.pid=e.pid "
                "  AND IFNULL(e2.serial,'')=IFNULL(e.serial,'') AND e2.event!='DEVICE_DISCONNECTED' "
                "  ORDER BY e2.id DESC LIMIT 1) AS status "
                "FROM events e WHERE agent_id=? GROUP BY vid, pid, IFNULL(serial,'') ORDER BY last_seen DESC",
                (aid,))]
            events = [dict(r) for r in self.db.execute(
                "SELECT * FROM events WHERE agent_id=? ORDER BY id DESC LIMIT 300", (aid,))]
        a = dict(agent)
        a["online"] = self._online(a["last_seen"])
        return {"agent": a, "devices": devices, "events": events}


    # --- adminlar amallari jurnali ---
    def audit(self, who: "Who | None", action: str, target: str = "", detail: str = "", ip: str = "",
              admin_id: int | None = None) -> None:
        if who is not None:
            admin_id = who.id
        with self.lock, self.db:
            self.db.execute("INSERT INTO audit (ts, admin_id, admin, action, target, detail, ip) VALUES (?,?,?,?,?,?,?)",
                            (utcnow(), admin_id, who.user if who else None, action, (target or "")[:200],
                             (detail or "")[:500], ip or None))

    def host(self, aid: str) -> str:
        with self.lock:
            row = self.db.execute("SELECT host FROM agents WHERE id=?", (aid,)).fetchone()
        return (row["host"] if row else None) or aid

    def group_name(self, gid) -> str:
        with self.lock:
            row = self.db.execute("SELECT name FROM groups WHERE id=?", (_int(gid),)).fetchone()
        return row["name"] if row else str(gid)

    # --- hisobot ---
    @staticmethod
    def _period(start: str | None, end: str | None) -> tuple[str, str]:
        def parse(v, default):
            if not v:
                return default
            try:
                d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
            except ValueError:
                raise ValueError("sana noto'g'ri") from None
            if d.tzinfo is None:
                d = d.replace(tzinfo=timezone.utc)
            return d.astimezone(timezone.utc)
        now = datetime.now(timezone.utc)
        e = parse(end, now + timedelta(minutes=1))
        b = parse(start, e - timedelta(days=7))
        if b > e:
            b, e = e, b
        return b.isoformat(timespec="seconds"), e.isoformat(timespec="seconds")

    def report(self, who: Who, start: str | None = None, end: str | None = None, group=None,
               agent: str | None = None, limit: int = REPORT_LIMIT) -> dict:
        b, e = self._period(start, end)
        where, sp = self.scope(who)
        cond, params = [where], list(sp)
        if group not in (None, ""):
            self._group(who, group)                      # boshqa adminning guruhi -> LookupError
            cond.append("a.group_id=?")
            params.append(int(group))
        if agent:
            cond.append("a.id=?")
            params.append(str(agent))
        w = " AND ".join(cond)
        bad = "e.severity IN ('HIGH','CRITICAL') AND e.event!='DEVICE_DISCONNECTED'"
        blocked = "e.action LIKE '%BLOCKED%' AND e.action NOT LIKE '%BLOCK_FAILED%'"
        with self.lock:
            computers = [dict(r) for r in self.db.execute(
                "SELECT a.id, a.host, a.username, a.os, a.mode, a.last_seen, g.name AS group_name, "
                "COUNT(e.id) AS events, "
                f"COALESCE(SUM(e.event='DEVICE_CONNECTED'),0) AS connected, COALESCE(SUM({bad}),0) AS unknown, "
                f"COALESCE(SUM({blocked}),0) AS blocked, "
                "COALESCE(SUM(e.event='ADMIN_APPROVED'),0) AS approved, COALESCE(SUM(e.event='ADMIN_DENIED'),0) AS denied "
                "FROM agents a LEFT JOIN groups g ON g.id=a.group_id "
                "LEFT JOIN events e ON e.agent_id=a.id AND e.received>=? AND e.received<? "
                f"WHERE {w} GROUP BY a.id ORDER BY a.host COLLATE NOCASE", (b, e, *params))]
            devices = [dict(r) for r in self.db.execute(
                "SELECT e.vid, e.pid, MAX(e.name) AS name, MAX(e.class) AS class, COUNT(*) AS n, "
                f"COUNT(DISTINCT e.agent_id) AS computers, SUM({blocked}) AS blocked, MAX(e.severity) AS severity "
                "FROM events e JOIN agents a ON a.id=e.agent_id "
                f"WHERE e.received>=? AND e.received<? AND e.event!='DEVICE_DISCONNECTED' AND {bad} AND {w} "
                "GROUP BY e.vid, e.pid ORDER BY n DESC LIMIT 20", (b, e, *params))]
            events = [dict(r) for r in self.db.execute(
                "SELECT e.id, e.ts, e.received, e.event, e.username, e.vid, e.pid, e.serial, e.name, e.class, "
                "e.status, e.severity, e.action, e.reason, a.host, g.name AS group_name "
                "FROM events e JOIN agents a ON a.id=e.agent_id LEFT JOIN groups g ON g.id=a.group_id "
                f"WHERE e.received>=? AND e.received<? AND {w} ORDER BY e.id DESC LIMIT ?",
                (b, e, *params, limit + 1))]
            files = [dict(r) for r in self.db.execute(
                "SELECT f.id, f.ts, f.action, f.path, f.dest_path, f.size, f.sha256, f.vid, f.pid, f.serial, f.name, "
                "f.username, a.host, g.name AS group_name "
                "FROM files f JOIN agents a ON a.id=f.agent_id LEFT JOIN groups g ON g.id=a.group_id "
                f"WHERE f.received>=? AND f.received<? AND {w} ORDER BY f.received DESC, f.id DESC LIMIT ?",
                (b, e, *params, limit + 1))]
            acond, aparams = ["ts>=?", "ts<?"], [b, e]
            if not who.owner:
                acond.append("admin_id=?")
                aparams.append(who.id)
            audit = [dict(r) for r in self.db.execute(
                f"SELECT id, ts, admin, action, target, detail, ip FROM audit WHERE {' AND '.join(acond)} "
                "ORDER BY id DESC LIMIT ?", (*aparams, limit + 1))]
        if group not in (None, "") or agent:            # filtr bo'lsa jurnaldan faqat shu kompyuterlar
            hosts = {c["host"] for c in computers}
            audit = [r for r in audit if r["target"] in hosts or r["action"] in ("login", "logout")]
        totals = {k: sum(c[k] for c in computers)
                  for k in ("events", "connected", "unknown", "blocked", "approved", "denied")}
        totals["computers"] = len(computers)
        totals["files"] = len(files[:limit])
        totals["to_usb"] = sum(1 for f in files if f["action"] in ("COPIED_TO_USB", "USB_CREATED"))
        totals["from_usb"] = sum(1 for f in files if f["action"] == "COPIED_TO_HOST")
        totals["active"] = sum(1 for c in computers if c["events"])
        return {"from": b, "to": e, "totals": totals, "computers": computers, "devices": devices,
                "events": events[:limit], "events_truncated": len(events) > limit,
                "files": files[:limit], "files_truncated": len(files) > limit,
                "audit": audit[:limit], "audit_truncated": len(audit) > limit}

def _s(v) -> str | None:
    if v is None:
        return None
    return str(v)[:500]


def _int(v) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


CSV_COLUMNS = {
    "events": [("ts", "Vaqt"), ("host", "Kompyuter"), ("group_name", "Guruh"), ("event", "Hodisa"),
               ("name", "Qurilma"), ("vid", "VID"), ("pid", "PID"), ("serial", "Serial"), ("class", "Klass"),
               ("severity", "Xavf"), ("action", "Natija"), ("username", "Foydalanuvchi"), ("reason", "Sabab")],
    "computers": [("host", "Kompyuter"), ("group_name", "Guruh"), ("username", "Foydalanuvchi"), ("os", "OT"),
                  ("mode", "Rejim"), ("events", "Hodisalar"), ("connected", "Ulanishlar"), ("unknown", "Begona"),
                  ("blocked", "Bloklangan"), ("approved", "Ruxsat berilgan"), ("denied", "Rad etilgan"),
                  ("last_seen", "Oxirgi aloqa")],
    "files": [("ts", "Vaqt"), ("host", "Kompyuter"), ("group_name", "Guruh"), ("username", "Foydalanuvchi"),
              ("name", "Qurilma"), ("vid", "VID"), ("pid", "PID"), ("serial", "Serial"), ("action", "Amal"),
              ("path", "Fayl"), ("dest_path", "Qayerga"), ("size", "Hajmi (bayt)"), ("sha256", "SHA-256")],
    "audit": [("ts", "Vaqt"), ("admin", "Admin"), ("action", "Amal"), ("target", "Obyekt"), ("detail", "Tafsilot"),
              ("ip", "IP")],
}


def _cell(v) -> str:
    """Excel formula in'ektsiyasiga qarshi: =, +, -, @ bilan boshlangan matn oldiga ' qo'yiladi."""
    if v is None:
        return ""
    t = str(v)
    if not isinstance(v, (int, float)) and t[:1] in ("=", "+", "-", "@", "\t", "\r"):
        t = "'" + t
    return t


CSV_LABELS = {
    "event": {"DEVICE_CONNECTED": "Ulandi", "DEVICE_DISCONNECTED": "Uzildi", "DEVICE_PRESENT": "Ulangan (ishga tushganda)",
              "ADMIN_APPROVED": "Admin ruxsat berdi", "ADMIN_DENIED": "Admin rad etdi"},
    "severity": {"INFO": "xavfsiz", "HIGH": "begona", "CRITICAL": "kritik"},
    "files.action": {"USB_CREATED": "Fleshkaga yozildi", "USB_MODIFIED": "Fleshkada o'zgartirildi",
                     "USB_DELETED": "Fleshkadan o'chirildi", "USB_RENAMED": "Nomi o'zgartirildi",
                     "COPIED_TO_HOST": "Fleshkadan kompyuterga nusxalandi",
                     "COPIED_TO_USB": "Kompyuterdan fleshkaga nusxalandi"},
    "audit.action": {"login": "Panelga kirdi", "logout": "Chiqdi", "login_failed": "Kirish rad etildi",
                     "register": "Ro'yxatdan o'tdi", "decide_a": "Qurilmaga ruxsat berdi",
                     "decide_w": "Ruxsat + fayl kuzatuvi", "decide_d": "Qurilmani rad etdi",
                     "forget": "Kompyuterni o'chirdi", "group_create": "Guruh yaratdi",
                     "group_rename": "Guruh nomini o'zgartirdi", "group_delete": "Guruhni o'chirdi",
                     "move": "Kompyuterni ko'chirdi", "code_new": "Ulanish kodi oldi", "code_revoke": "Kodni bekor qildi",
                     "enroll": "Kompyuter ulandi", "account": "Login/parolni o'zgartirdi",
                     "admin_update": "Adminni o'zgartirdi", "tg_link": "Telegramni uladi",
                     "tg_reset": "Telegram orqali tikladi", "report": "Hisobot yuklab oldi"},
}


def to_csv(kind: str, rows: list[dict]) -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\r\n")
    cols = CSV_COLUMNS[kind]
    w.writerow([title for _, title in cols])
    for r in rows:
        w.writerow([_cell((CSV_LABELS.get(f"{kind}.{k}") or CSV_LABELS.get(k) or {}).get(r.get(k), r.get(k)))
                    for k, _ in cols])
    return ("\ufeff" + buf.getvalue()).encode("utf-8")    # BOM: Excel o'zbekcha harflarni to'g'ri ochadi


class _Handler(BaseHTTPRequestHandler):
    server_version = "DeviceGuard"
    sys_version = ""
    app: "WebServer"

    def log_message(self, fmt, *args):
        log.debug("%s %s", self.client_address[0], fmt % args)

    # --- javoblar ---
    def _send(self, code: int, body: bytes, ctype: str, extra: dict | None = None) -> None:
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; "
                         "img-src 'self' data:; frame-ancestors 'none'")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(body)

    def _json(self, code: int, obj, extra: dict | None = None) -> None:
        self._send(code, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8", extra)

    def _body(self) -> dict:
        n = int(self.headers.get("Content-Length") or 0)
        if n > MAX_BODY:
            raise ValueError("so'rov juda katta")
        data = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(data, dict):
            raise ValueError("JSON obyekt kutilgan")
        return data

    def _ip(self) -> str:
        return self.client_address[0]

    def _admin(self) -> Who | None:
        c = cookies.SimpleCookie(self.headers.get("Cookie") or "")
        morsel = c.get("dg_session")
        return self.app.session_user(morsel.value) if morsel else None

    def _limited(self, key: str) -> bool:
        if self.app.login_allowed(key):
            return False
        self._json(429, {"error": "Juda ko'p urinish. 5 daqiqadan keyin qayta urinib ko'ring."})
        return True

    # --- marshrutlar ---
    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            return self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        if url.path == "/healthz":
            return self._json(200, {"ok": True})
        if url.path == "/api/public":
            return self._json(200, {"registration": self.app.registration, "version": __version__,
                                    "telegram": self.app.tg is not None,
                                    "download": "local" if self.app.setup_file() else "external",
                                    "download_linux": "local" if self.app.setup_file(LINUX_GLOB) else "external"})
        if url.path == "/download/windows":
            return self._download(url)
        if url.path == "/download/linux":
            return self._download_linux()
        if url.path == "/api/tg/status":
            if self.app.tg is None:
                return self._json(404, {"error": "Telegram bot sozlanmagan"})
            return self._json(200, self.app.tg.status((parse_qs(url.query).get("token") or [""])[0]))
        if not url.path.startswith("/api/"):
            return self._json(404, {"error": "topilmadi"})
        admin = self._admin()
        if admin is None:
            return self._json(401, {"error": "kirish kerak"})
        if url.path == "/api/overview":
            data = self.app.hub.overview(admin)
            data.update(admin=admin.user, role="owner" if admin.owner else "admin",
                        groups=self.app.hub.groups(admin))
            return self._json(200, data)
        if url.path == "/api/computer":
            aid = (parse_qs(url.query).get("id") or [""])[0]
            data = self.app.hub.computer(aid, admin)
            return self._json(200, data) if data else self._json(404, {"error": "kompyuter topilmadi"})
        if url.path == "/api/groups":
            return self._json(200, {"groups": self.app.hub.groups(admin)})
        if url.path in ("/api/report", "/api/report.csv"):
            return self._report(url, admin)
        if url.path == "/api/me":
            phone = self.app.hub.admin_phone(admin.id)
            from .tgauth import mask_phone
            return self._json(200, {"user": admin.user, "owner": admin.owner, "phone": mask_phone(phone),
                                    "telegram": self.app.tg is not None})
        if url.path == "/api/admins":
            if not admin.owner:
                return self._json(403, {"error": "faqat bosh admin uchun"})
            return self._json(200, {"admins": self.app.hub.list_admins(), "registration": self.app.registration})
        return self._json(404, {"error": "topilmadi"})

    do_HEAD = do_GET

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            if path == "/api/agent/sync":
                return self._agent_sync()
            if path == "/api/agent/enroll":
                return self._enroll()
            if path == "/api/agent/check":
                return self._enroll(check_only=True)
            if path == "/api/login":
                return self._login()
            # CSRF: brauzer boshqa saytdan bu sarlavhani qo'sha olmaydi (+ SameSite=Strict cookie)
            if self.headers.get("X-DeviceGuard") != "1":
                return self._json(403, {"error": "CSRF"})
            if path == "/api/register":
                return self._register()
            if path.startswith("/api/tg/") and path != "/api/tg/link":
                return self._tg_public(path)
            admin = self._admin()
            if admin is None:
                return self._json(401, {"error": "kirish kerak"})
            body = self._body()
            if path == "/api/logout":
                self.app.hub.audit(admin, "logout", "", "", self._ip())
                self.app.end_session(self.headers.get("Cookie") or "")
                return self._json(200, {"ok": True}, {"Set-Cookie": self.app.cookie("", 0)})
            hub = self.app.hub
            if path == "/api/decide":
                aid = str(body.get("agent"))
                if not hub.visible(admin, aid):
                    raise LookupError("kompyuter topilmadi")
                state = hub.decide(aid, str(body.get("token")), str(body.get("kind")), admin.user)
                if state == "sent":
                    dev = hub.db.execute("SELECT name, vid, pid FROM approvals WHERE agent_id=? AND token=?",
                                         (aid, str(body.get("token")))).fetchone()
                    hub.audit(admin, "decide_" + str(body.get("kind")), hub.host(aid),
                              f"{dev['name'] or ''} {dev['vid'] or '?'}:{dev['pid'] or '?'}".strip() if dev else "",
                              self._ip())
                return self._json(200, {"ok": True, "state": state})
            if path == "/api/account":
                return self._account(admin, body)
            if path == "/api/forget":
                aid = str(body.get("agent"))
                host = hub.host(aid)
                ok = hub.visible(admin, aid) and hub.forget(aid)
                if ok:
                    hub.audit(admin, "forget", host, aid, self._ip())
                log.info("Admin %s kompyuterni ro'yxatdan o'chirdi: %s", admin.user, aid)
                return self._json(200 if ok else 404, {"ok": ok})
            if path == "/api/groups":
                gid = hub.create_group(admin, body.get("name"))
                hub.audit(admin, "group_create", hub.group_name(gid), "", self._ip())
                return self._json(200, {"ok": True, "id": gid})
            if path == "/api/groups/rename":
                old = hub.group_name(body.get("id"))
                hub.rename_group(admin, body.get("id"), body.get("name"))
                hub.audit(admin, "group_rename", old, f"-> {hub.group_name(body.get('id'))}", self._ip())
                return self._json(200, {"ok": True})
            if path == "/api/groups/delete":
                old = hub.group_name(body.get("id"))
                hub.delete_group(admin, body.get("id"))
                hub.audit(admin, "group_delete", old, "", self._ip())
                return self._json(200, {"ok": True})
            if path == "/api/move":
                hub.move_agent(admin, str(body.get("agent")), body.get("group"))
                hub.audit(admin, "move", hub.host(str(body.get("agent"))), f"-> {hub.group_name(body.get('group'))}",
                          self._ip())
                return self._json(200, {"ok": True})
            if path == "/api/codes":
                res = hub.new_code(admin, body.get("group"), body.get("minutes"))
                hub.audit(admin, "code_new", res["group"], f"{res['code']}, {res['minutes']} daqiqa", self._ip())
                log.info("Admin %s ulanish kodi yaratdi: guruh %r, %s daqiqa", admin.user, res["group"], res["minutes"])
                return self._json(200, res)
            if path == "/api/codes/revoke":
                ok = hub.revoke_code(admin, str(body.get("code") or ""))
                if ok:
                    hub.audit(admin, "code_revoke", "", str(body.get("code") or "")[:12], self._ip())
                return self._json(200, {"ok": ok})
            if path == "/api/admins/update":
                return self._admins_update(admin, body)
            if path == "/api/tg/link":
                return self._tg_link(admin, body)
            return self._json(404, {"error": "topilmadi"})
        except LookupError as exc:
            return self._json(404, {"error": str(exc)})
        except PermissionError as exc:
            return self._json(403, {"error": str(exc)})
        except RuntimeError as exc:
            return self._json(503, {"error": str(exc)})
        except (ValueError, json.JSONDecodeError) as exc:
            return self._json(400, {"error": str(exc)})
        except Exception:
            log.exception("so'rovni qayta ishlashda xato: %s", path)
            return self._json(500, {"error": "server xatosi"})

    def _report(self, url, admin: Who):
        q = {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            rep = self.app.hub.report(admin, q.get("from"), q.get("to"), q.get("group"), q.get("agent"))
        except ValueError as exc:
            return self._json(400, {"error": str(exc)})
        except LookupError as exc:
            return self._json(404, {"error": str(exc)})
        if url.path == "/api/report":
            return self._json(200, rep)
        kind = q.get("kind") or "events"
        if kind not in CSV_KINDS:
            return self._json(400, {"error": "kind: " + " | ".join(CSV_KINDS)})
        self.app.hub.audit(admin, "report", kind, f"{rep['from'][:10]} - {rep['to'][:10]}", self._ip())
        name = f"deviceguard-{kind}-{rep['from'][:10]}_{rep['to'][:10]}.csv"
        return self._send(200, to_csv(kind, rep[kind]), "text/csv; charset=utf-8",
                          {"Content-Disposition": f'attachment; filename="{name}"'})

    def _agent_sync(self):
        auth = self.headers.get("Authorization") or ""
        key = auth[7:] if auth.startswith("Bearer ") else ""
        body = self._body()
        owner_id = self.app.hub.agent_by_key(key)
        if owner_id is not None:                         # kompyuterning o'z kaliti
            agent = body.get("agent") if isinstance(body.get("agent"), dict) else {}
            if str(agent.get("id") or "") != owner_id:
                return self._json(403, {"error": "kalit boshqa kompyuterga tegishli"})
        elif not (self.app.agent_key and hmac.compare_digest(key.encode(), self.app.agent_key.encode())):
            log.warning("Noto'g'ri agent kaliti: %s", self._ip())
            time.sleep(1)
            return self._json(401, {"error": "agent kaliti noto'g'ri yoki kompyuter paneldan o'chirilgan. "
                                             "Paneldan yangi ulanish kodi oling va qayta ulang"})
        return self._json(200, self.app.hub.sync(body, self._ip()))

    def _enroll(self, check_only: bool = False):
        ip = self._ip()
        if self._limited("enroll:" + ip):
            return
        body = self._body()
        agent = body.get("agent") if isinstance(body.get("agent"), dict) else {}
        try:
            if check_only:      # o'rnatuvchi kodni oldindan tekshiradi (kod sarflanmaydi)
                return self._json(200, self.app.hub.check_code(str(body.get("code") or "")))
            res = self.app.hub.enroll(str(body.get("code") or ""), agent, ip)
        except PermissionError as exc:
            self.app.login_failed("enroll:" + ip)
            log.warning("Noto'g'ri ulanish kodi: %s", ip)
            time.sleep(1)
            return self._json(403, {"error": str(exc)})
        return self._json(200, res)

    def _download(self, url):
        """Setup.exe ni beradi. Kod berilsa, u tekshiriladi va fayl nomiga qo'shiladi:
        DeviceGuard-Setup-0.4.0_K7P4-2XQM.exe -> o'rnatuvchi kod maydonini o'zi to'ldiradi.
        Faylda sir yo'q; kompyuterni faqat amaldagi kod ulaydi."""
        ip = self._ip()
        code = normalize_code((parse_qs(url.query).get("code") or [""])[0])[:16]
        if code:
            if self._limited("enroll:" + ip):
                return
            try:
                self.app.hub.check_code(code)
            except PermissionError:
                self.app.login_failed("enroll:" + ip)
                time.sleep(1)
                page = ("<!doctype html><meta charset=utf-8><title>DeviceGuard</title>"
                        "<p style='font:16px sans-serif;margin:40px'>Ulanish kodi noto'g'ri yoki muddati tugagan. "
                        "Admindan yangi havola so'rang.</p>")
                return self._send(403, page.encode(), "text/html; charset=utf-8")
        f = self.app.setup_file()
        if f is None:
            return self._send(302, b"", "text/plain", {"Location": self.app.download_url})
        name = f.stem + (f"_{pretty_code(code)}" if code else "") + ".exe"
        self._stream(f, name, "application/vnd.microsoft.portable-executable")
        log.info("Setup.exe yuklab olindi (%s)%s", ip, " kod bilan" if code else "")

    def _download_linux(self):
        """Linux arxivi: kod install.sh ga --code bilan beriladi, fayl nomi o'zgarmaydi."""
        f = self.app.setup_file(LINUX_GLOB)
        if f is None:
            return self._send(302, b"", "text/plain", {"Location": self.app.download_url})
        self._stream(f, f.name, "application/gzip")

    def _stream(self, f: Path, name: str, ctype: str) -> None:
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(f.stat().st_size))
        self.send_header("Content-Disposition", f'attachment; filename="{name}"')
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        if self.command == "HEAD":
            return
        with f.open("rb") as fh:
            while chunk := fh.read(256 * 1024):
                self.wfile.write(chunk)

    def _tg(self):
        if self.app.tg is None:
            raise LookupError("Telegram bot sozlanmagan")
        return self.app.tg

    def _tg_public(self, path: str):
        """Login sahifasidan (sessiyasiz): ro'yxatdan o'tish uchun havola, parolni tiklash, kodni tekshirish."""
        tg, ip, body = self._tg(), self._ip(), self._body()
        if path == "/api/tg/start":                 # {purpose: register | link}
            purpose = str(body.get("purpose") or "register")
            admin = self._admin()
            if purpose == "link":
                if admin is None:
                    return self._json(401, {"error": "kirish kerak"})
                flow = tg.new_flow("link", admin.id)
            elif purpose == "register":
                if not self.app.registration:
                    return self._json(403, {"error": "Ro'yxatdan o'tish o'chirilgan"})
                if self._limited("tgstart:" + ip):
                    return
                self.app.login_failed("tgstart:" + ip)
                flow = tg.new_flow("register")
            else:
                raise ValueError("noto'g'ri so'rov")
            if not tg.username:
                raise RuntimeError("Telegram bot hali ulanmagan")
            return self._json(200, {"token": flow.token, "url": tg.link(flow), "bot": tg.username})
        if path == "/api/tg/forgot":                # {phone}
            if self._limited("forgot:" + ip):
                return
            self.app.login_failed("forgot:" + ip)
            flow = tg.start_reset(str(body.get("phone") or ""))
            return self._json(200, {"token": flow.token, "message":
                                    "Raqam ro'yxatda bo'lsa, Telegram botga 6 xonali kod yuborildi"})
        if path == "/api/tg/resend":
            tg.resend(str(body.get("token") or ""))
            return self._json(200, {"ok": True})
        if path == "/api/tg/verify":                # {token, code}
            if self._limited("otp:" + ip):
                return
            try:
                tg.verify(str(body.get("token") or ""), str(body.get("code") or ""))
            except PermissionError:
                self.app.login_failed("otp:" + ip)
                time.sleep(1)
                raise
            return self._json(200, {"ok": True})
        if path == "/api/tg/reset":                 # {token, user, password}
            flow = tg.get(str(body.get("token") or ""), "reset")
            if not flow.verified:
                raise PermissionError("Avval Telegramdagi kodni kiriting")
            user = validate_admin_user(str(body.get("user") or "").strip())
            password = validate_password(str(body.get("password") or ""))
            if flow.admin_id is None:            # ro'yxatda yo'q raqam: kod hech qachon to'g'ri bo'lmaydi
                raise PermissionError("Telegram raqami tasdiqlanmagan")
            who = self.app.reset_by_telegram(flow.admin_id, user, password)   # login band bo'lsa: 400, kod saqlanadi
            tg.consume(flow.token, "reset")
            self.app.hub.audit(who, "tg_reset", who.user, "Telegram orqali", ip)
            log.info("Login/parol Telegram orqali tiklandi: %s (%s)", who.user, ip)
            token = self.app.new_session(who)
            return self._json(200, {"ok": True, "user": who.user},
                              {"Set-Cookie": self.app.cookie(token, SESSION_HOURS * 3600)})
        return self._json(404, {"error": "topilmadi"})

    def _tg_link(self, admin: Who, body: dict):
        flow = self._tg().consume(str(body.get("token") or ""), "link")
        if flow.admin_id != admin.id:
            raise PermissionError("So'rov boshqa hisobga tegishli")
        self.app.hub.set_telegram(admin.id, flow.phone, flow.chat_id)
        from .tgauth import mask_phone
        self.app.hub.audit(admin, "tg_link", admin.user, mask_phone(flow.phone), self._ip())
        log.info("Admin %s Telegramni uladi: %s", admin.user, mask_phone(flow.phone))
        return self._json(200, {"ok": True, "phone": mask_phone(flow.phone)})

    def _register(self):
        if not self.app.registration:
            return self._json(403, {"error": "Ro'yxatdan o'tish o'chirilgan. Bosh admindan so'rang"})
        ip = self._ip()
        if self._limited("register:" + ip):
            return
        body = self._body()
        user = validate_admin_user(str(body.get("user") or "").strip())
        password = validate_password(str(body.get("password") or ""))
        if user.lower() == self.app.admin_user.lower():
            raise ValueError("Bu login band. Boshqasini tanlang")
        phone = chat = None
        if self.app.tg is not None:                 # bot sozlangan bo'lsa raqam tasdig'i majburiy
            if not body.get("tg_token"):
                raise PermissionError("Avval Telegram raqamingizni tasdiqlang")
            flow = self.app.tg.get(str(body.get("tg_token") or ""), "register")
            if not flow.verified:
                raise PermissionError("Avval Telegram raqamingizni tasdiqlang")
            if self.app.hub.find_admin(user) is not None:
                raise ValueError("Bu login band. Boshqasini tanlang")
            flow = self.app.tg.consume(flow.token, "register")
            phone, chat = flow.phone, flow.chat_id
        self.app.login_failed("register:" + ip)          # spamga qarshi: 5 daqiqada ko'pi bilan 10 ta
        aid = self.app.hub.create_admin(user, hash_password(password), phone, chat)
        self.app.hub.update_admin(aid, last_login=True)
        self.app.hub.audit(Who(aid, user), "register", user, "", ip)
        log.info("Yangi admin ro'yxatdan o'tdi: %s (%s)", user, ip)
        token = self.app.new_session(Who(aid, user))
        return self._json(200, {"ok": True, "user": user},
                          {"Set-Cookie": self.app.cookie(token, SESSION_HOURS * 3600)})

    def _admins_update(self, admin: Who, body: dict):
        if not admin.owner:
            return self._json(403, {"error": "faqat bosh admin uchun"})
        try:
            aid = int(body.get("id"))
        except (TypeError, ValueError):
            raise ValueError("admin noto'g'ri") from None
        disabled = body.get("disabled")
        password = body.get("password")
        self.app.hub.update_admin(
            aid, disabled=None if disabled is None else bool(disabled),
            password_hash=hash_password(validate_password(str(password))) if password else None)
        if disabled or password:
            self.app.end_sessions_of(aid)
        changes = ([("bloklandi" if disabled else "blokdan chiqarildi")] if disabled is not None else []) + \
            (["parol tiklandi"] if password else [])
        row = self.app.hub.get_admin_row(aid)
        self.app.hub.audit(admin, "admin_update", row["username"] if row else str(aid), ", ".join(changes), self._ip())
        log.info("Bosh admin %s adminni o'zgartirdi: id=%s disabled=%s parol=%s",
                 admin.user, aid, disabled, bool(password))
        return self._json(200, {"ok": True})

    def _login(self):
        ip = self._ip()
        if not self.app.login_allowed(ip):
            return self._json(429, {"error": "Juda ko'p urinish. 5 daqiqadan keyin qayta urinib ko'ring."})
        body = self._body()
        user, password = str(body.get("user") or ""), str(body.get("password") or "")
        who = None
        if hmac.compare_digest(user.encode(), self.app.admin_user.encode()):
            if check_password(password, self.app.admin_password):
                who = Who(0, self.app.admin_user)
        else:
            row = self.app.hub.find_admin(user)
            if row is not None and check_password(password, row["password"]):
                if row["disabled"]:
                    time.sleep(1)
                    return self._json(403, {"error": "Hisobingiz bloklangan. Bosh adminga murojaat qiling"})
                who = Who(row["id"], row["username"])
                self.app.hub.update_admin(row["id"], last_login=True)
        if who is None:
            self.app.login_failed(ip)
            self.app.hub.audit(None, "login_failed", user[:40], "", ip, admin_id=0)
            log.warning("Panelga kirish rad etildi: %r (%s)", user[:40], ip)
            time.sleep(1)
            return self._json(401, {"error": "Login yoki parol noto'g'ri"})
        token = self.app.new_session(who)
        self.app.hub.audit(who, "login", "", "", ip)
        log.info("Admin panelga kirdi: %s (%s)", who.user, ip)
        return self._json(200, {"ok": True}, {"Set-Cookie": self.app.cookie(token, SESSION_HOURS * 3600)})


    def _account(self, admin: Who, body: dict):
        ip = self._ip()
        if not self.app.login_allowed(ip):
            return self._json(429, {"error": "Juda ko'p urinish. 5 daqiqadan keyin qayta urinib ko'ring."})
        current = str(body.get("current") or "")
        if not admin.owner:
            return self._account_other(admin, body, current, ip)
        if not check_password(current, self.app.admin_password):
            self.app.login_failed(ip)
            log.warning("Admin %s: login/parolni almashtirishda joriy parol noto'g'ri (%s)", admin, ip)
            time.sleep(1)
            return self._json(403, {"error": "Joriy parol noto'g'ri"})
        new_user = str(body.get("user") or "").strip() or self.app.admin_user
        new_password = str(body.get("password") or "")
        if self.app.hub.find_admin(new_user) is not None:
            raise ValueError("Bu login band. Boshqasini tanlang")
        self.app.change_admin(new_user, new_password or None)   # ValueError -> 400
        token = self.app.new_session(Who(0, new_user))          # boshqa barcha sessiyalar yopildi
        self.app.hub.audit(Who(0, new_user), "account", admin.user,
                           ("login " + new_user if new_user != admin.user else "") + (" parol" if new_password else ""), ip)
        log.info("Admin login/paroli almashtirildi: %s -> %s (%s)", admin.user, new_user, ip)
        return self._json(200, {"ok": True, "user": new_user},
                          {"Set-Cookie": self.app.cookie(token, SESSION_HOURS * 3600)})

    def _account_other(self, admin: Who, body: dict, current: str, ip: str):
        row = self.app.hub.get_admin_row(admin.id)
        if row is None or not check_password(current, row["password"]):
            self.app.login_failed(ip)
            time.sleep(1)
            return self._json(403, {"error": "Joriy parol noto'g'ri"})
        new_user = validate_admin_user(str(body.get("user") or "").strip() or row["username"])
        if new_user.lower() == self.app.admin_user.lower():
            raise ValueError("Bu login band. Boshqasini tanlang")
        new_password = str(body.get("password") or "")
        self.app.hub.update_admin(admin.id, user=new_user,
                                  password_hash=hash_password(validate_password(new_password)) if new_password else None)
        self.app.end_sessions_of(admin.id)
        token = self.app.new_session(Who(admin.id, new_user))
        self.app.hub.audit(Who(admin.id, new_user), "account", admin.user,
                           ("login " + new_user if new_user != admin.user else "") + (" parol" if new_password else ""), ip)
        log.info("Admin login/paroli almashtirildi: %s -> %s (%s)", admin.user, new_user, ip)
        return self._json(200, {"ok": True, "user": new_user},
                          {"Set-Cookie": self.app.cookie(token, SESSION_HOURS * 3600)})


def validate_admin_user(user: str) -> str:
    if not (1 <= len(user) <= 64) or any(c.isspace() or not c.isprintable() for c in user):
        raise ValueError("Login 1-64 belgi bo'lsin, bo'sh joysiz")
    return user


def validate_password(password: str) -> str:
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"Yangi parol kamida {MIN_PASSWORD} belgi bo'lsin")
    if len(password) > 256:
        raise ValueError("Parol juda uzun")
    return password


class WebServer:
    def __init__(self, cfg: dict):
        s = cfg["server"]
        self.agent_key = os.environ.get("DEVICEGUARD_AGENT_KEY") or str(s.get("agent_key") or "")
        self.admin_user = str(s.get("admin_user") or "admin")
        self.admin_password = os.environ.get("DEVICEGUARD_ADMIN_PASSWORD") or str(s.get("admin_password") or "")
        self.registration = bool(s.get("registration", True))
        if self.agent_key in PLACEHOLDERS:
            self.agent_key = ""          # eski umumiy kalit o'chirilgan: faqat ulanish kodi bilan
        elif len(self.agent_key) < 16:
            raise RuntimeError("server.agent_key juda qisqa (kamida 16 belgi) yoki uni bo'sh qoldiring: "
                               "kompyuterlar paneldagi ulanish kodi bilan ulanadi")
        if self.admin_password in PLACEHOLDERS:
            raise RuntimeError("server.admin_password sozlanmagan. "
                               "Xesh olish: deviceguard server --hash-password")
        self.host, self.port = s.get("host", "0.0.0.0"), int(s.get("port", 8800))
        self.cert, self.key = s.get("tls_cert"), s.get("tls_key")
        self.hub = Hub(s["database"], float(s.get("offline_after", 30)))
        stored = self.hub.get_admin()
        if stored:   # panelda almashtirilgan: config.yaml va muhit o'zgaruvchisidan ustun
            self.admin_user, self.admin_password = stored
            log.info("Admin login/paroli bazadan olindi (panelda almashtirilgan). "
                     "config.yaml dagisiga qaytish: deviceguard server --reset-admin")
        self._sessions: dict = {}
        self._fails: dict = {}
        self._lock = threading.Lock()
        self.hub.owner_user = self.admin_user
        self.downloads = Path(s.get("downloads") or Path(s["database"]).parent / "downloads")
        self.download_url = str(s.get("download_url") or DOWNLOAD_URL)
        bot = os.environ.get("DEVICEGUARD_BOT_TOKEN") or str(s.get("telegram_bot_token") or "")
        self.tg = None
        if bot and bot not in PLACEHOLDERS:
            from .tgauth import TelegramAuth
            self.tg = TelegramAuth(bot, self.hub, **({"api": s["telegram_api"]} if s.get("telegram_api") else {}))

    @property
    def tls(self) -> bool:
        return bool(self.cert and self.key)

    # --- sessiyalar ---
    def new_session(self, who: Who) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = (who, time.time() + SESSION_HOURS * 3600)
        return token

    def end_sessions_of(self, admin_id: int) -> None:
        with self._lock:
            for t in [t for t, (w, _) in self._sessions.items() if w.id == admin_id]:
                del self._sessions[t]

    def session_user(self, token: str) -> Who | None:
        with self._lock:
            item = self._sessions.get(token)
            if item and item[1] > time.time():
                return item[0]
            self._sessions.pop(token, None)
        return None

    def change_admin(self, user: str, password: str | None) -> None:
        """Yangi login va/yoki parolni bazaga yozadi va barcha sessiyalarni yopadi."""
        validate_admin_user(user)
        stored = hash_password(validate_password(password)) if password is not None else self.admin_password
        if not stored.startswith("pbkdf2_sha256$"):
            raise ValueError("Yangi parol kiriting (hozirgisi xeshlanmagan)")
        self.hub.set_admin(user, stored)
        with self._lock:
            self.admin_user, self.admin_password = user, stored
        self.hub.owner_user = user
        self.end_sessions_of(0)

    def reset_by_telegram(self, aid: int, user: str, password: str) -> Who:
        """Telegram kodi tasdiqlangandan keyin yangi login va parol."""
        if aid == 0:
            if self.hub.find_admin(user) is not None:
                raise ValueError("Bu login band. Boshqasini tanlang")
            self.change_admin(user, password)
            return Who(0, user)
        if user.lower() == self.admin_user.lower():
            raise ValueError("Bu login band. Boshqasini tanlang")
        self.hub.update_admin(aid, user=user, password_hash=hash_password(password))
        self.end_sessions_of(aid)
        return Who(aid, user)

    def end_session(self, cookie_header: str) -> None:
        m = cookies.SimpleCookie(cookie_header).get("dg_session")
        if m:
            with self._lock:
                self._sessions.pop(m.value, None)

    def cookie(self, token: str, max_age: int) -> str:
        return (f"dg_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}"
                + ("; Secure" if self.tls else ""))

    def setup_file(self, pattern: str = SETUP_GLOB) -> Path | None:
        """Papkadagi eng yangi o'rnatuvchi (yo'q yoki bo'sh bo'lsa None: download_url ga yo'naltiriladi)."""
        try:
            files = [f for f in self.downloads.glob(pattern) if f.is_file() and f.stat().st_size > 0]
        except OSError:
            return None
        return max(files, key=lambda f: f.stat().st_mtime) if files else None

    def login_allowed(self, ip: str) -> bool:
        with self._lock:
            fails = [t for t in self._fails.get(ip, []) if t > time.time() - 300]
            self._fails[ip] = fails
            return len(fails) < 10

    def login_failed(self, ip: str) -> None:
        with self._lock:
            self._fails.setdefault(ip, []).append(time.time())

    def serve(self, stop: threading.Event | None = None) -> None:
        handler = type("Handler", (_Handler,), {"app": self})
        httpd = ThreadingHTTPServer((self.host, self.port), handler)
        httpd.daemon_threads = True
        if self.tls:
            ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.minimum_version = ssl.TLSVersion.TLSv1_2
            ctx.load_cert_chain(self.cert, self.key)
            httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
        else:
            log.warning("TLS sozlanmagan: parol va agent kaliti tarmoqda ochiq ketadi. "
                        "Ishonchli LAN'dan tashqarida server.tls_cert/tls_key ni sozlang.")
        scheme = "https" if self.tls else "http"
        log.info("DeviceGuard veb-paneli: %s://%s:%d  (admin: %s)", scheme, self.host, self.port, self.admin_user)
        if stop is not None:
            threading.Thread(target=lambda: (stop.wait(), httpd.shutdown()), daemon=True).start()
        if self.tg is not None:
            self.tg.start(stop)
        try:
            httpd.serve_forever()
        finally:
            httpd.server_close()
