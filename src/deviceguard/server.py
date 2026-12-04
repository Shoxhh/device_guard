"""DeviceGuard markaziy veb-paneli: barcha kompyuterlar bitta joyda.

Ishga tushirish: `deviceguard server` (config.yaml dagi `server:` bo'limi).
Faqat standart kutubxona (http.server + sqlite3), qo'shimcha o'rnatish talab qilmaydi.

API:
  POST /api/agent/sync      agent (Bearer agent_key): holat + hodisalar -> admin buyruqlari
  POST /api/login|logout    admin sessiyasi (cookie)
  GET  /api/overview        kompyuterlar, kutilayotgan tasdiqlar, so'nggi hodisalar
  GET  /api/computer?id=..  bitta kompyuter: qurilmalari va hodisalari
  POST /api/decide          {agent, token, kind: a|w|d}
  POST /api/forget          {agent}  kompyuterni ro'yxatdan o'chirish
  POST /api/account         {current, user, password}  admin login/parolini almashtirish
"""
from __future__ import annotations

import base64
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
"""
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
        self.lock = threading.Lock()
        self.offline_after = offline_after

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
            for table in ("events", "approvals", "commands"):
                self.db.execute(f"DELETE FROM {table} WHERE agent_id=?", (aid,))
        return n == 1

    def _online(self, last_seen: str) -> bool:
        try:
            age = datetime.now(timezone.utc) - datetime.fromisoformat(last_seen)
        except ValueError:
            return False
        return age.total_seconds() <= self.offline_after

    def overview(self, events_limit: int = 150) -> dict:
        day = (datetime.now(timezone.utc) - timedelta(hours=24)).isoformat(timespec="seconds")
        with self.lock:
            agents = [dict(r) for r in self.db.execute(
                "SELECT a.*, "
                "(SELECT COUNT(*) FROM events e WHERE e.agent_id=a.id AND e.received>=?) AS events_24h, "
                "(SELECT COUNT(*) FROM events e WHERE e.agent_id=a.id AND e.received>=? "
                "  AND e.severity IN ('HIGH','CRITICAL') AND e.event NOT IN ('DEVICE_DISCONNECTED')) AS unknown_24h, "
                "(SELECT COUNT(*) FROM approvals p WHERE p.agent_id=a.id AND p.state IN ('open','sent')) AS pending "
                "FROM agents a ORDER BY a.host COLLATE NOCASE", (day, day))]
            pending = [dict(r) for r in self.db.execute(
                "SELECT p.*, a.host FROM approvals p JOIN agents a ON a.id=p.agent_id "
                "WHERE p.state IN ('open','sent') ORDER BY p.created DESC")]
            events = [dict(r) for r in self.db.execute(
                "SELECT e.*, a.host FROM events e JOIN agents a ON a.id=e.agent_id "
                "ORDER BY e.id DESC LIMIT ?", (events_limit,))]
            hourly_rows = self.db.execute(
                "SELECT substr(received,1,13) AS h, COUNT(*) AS n, "
                "SUM(severity IN ('HIGH','CRITICAL') AND event!='DEVICE_DISCONNECTED') AS bad "
                "FROM events WHERE received>=? GROUP BY h", (day,)).fetchall()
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

    def computer(self, aid: str) -> dict | None:
        with self.lock:
            agent = self.db.execute("SELECT * FROM agents WHERE id=?", (aid,)).fetchone()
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


def _s(v) -> str | None:
    if v is None:
        return None
    return str(v)[:500]


def _int(v) -> int | None:
    try:
        return int(v)
    except (TypeError, ValueError):
        return None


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

    def _admin(self) -> str | None:
        c = cookies.SimpleCookie(self.headers.get("Cookie") or "")
        morsel = c.get("dg_session")
        return self.app.session_user(morsel.value) if morsel else None

    # --- marshrutlar ---
    def do_GET(self):
        url = urlparse(self.path)
        if url.path in ("/", "/index.html"):
            return self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        if url.path == "/healthz":
            return self._json(200, {"ok": True})
        if not url.path.startswith("/api/"):
            return self._json(404, {"error": "topilmadi"})
        admin = self._admin()
        if admin is None:
            return self._json(401, {"error": "kirish kerak"})
        if url.path == "/api/overview":
            data = self.app.hub.overview()
            data["admin"] = admin
            return self._json(200, data)
        if url.path == "/api/computer":
            aid = (parse_qs(url.query).get("id") or [""])[0]
            data = self.app.hub.computer(aid)
            return self._json(200, data) if data else self._json(404, {"error": "kompyuter topilmadi"})
        return self._json(404, {"error": "topilmadi"})

    do_HEAD = do_GET

    def do_POST(self):
        path = urlparse(self.path).path
        try:
            if path == "/api/agent/sync":
                return self._agent_sync()
            if path == "/api/login":
                return self._login()
            # CSRF: brauzer boshqa saytdan bu sarlavhani qo'sha olmaydi (+ SameSite=Strict cookie)
            if self.headers.get("X-DeviceGuard") != "1":
                return self._json(403, {"error": "CSRF"})
            admin = self._admin()
            if admin is None:
                return self._json(401, {"error": "kirish kerak"})
            body = self._body()
            if path == "/api/logout":
                self.app.end_session(self.headers.get("Cookie") or "")
                return self._json(200, {"ok": True}, {"Set-Cookie": self.app.cookie("", 0)})
            if path == "/api/decide":
                state = self.app.hub.decide(str(body.get("agent")), str(body.get("token")),
                                            str(body.get("kind")), admin)
                return self._json(200, {"ok": True, "state": state})
            if path == "/api/account":
                return self._account(admin, body)
            if path == "/api/forget":
                ok = self.app.hub.forget(str(body.get("agent")))
                log.info("Admin %s kompyuterni ro'yxatdan o'chirdi: %s", admin, body.get("agent"))
                return self._json(200 if ok else 404, {"ok": ok})
            return self._json(404, {"error": "topilmadi"})
        except LookupError as exc:
            return self._json(404, {"error": str(exc)})
        except (ValueError, json.JSONDecodeError) as exc:
            return self._json(400, {"error": str(exc)})
        except Exception:
            log.exception("so'rovni qayta ishlashda xato: %s", path)
            return self._json(500, {"error": "server xatosi"})

    def _agent_sync(self):
        auth = self.headers.get("Authorization") or ""
        key = auth[7:] if auth.startswith("Bearer ") else ""
        if not hmac.compare_digest(key.encode(), self.app.agent_key.encode()):
            log.warning("Noto'g'ri agent kaliti: %s", self._ip())
            time.sleep(1)
            return self._json(401, {"error": "agent kaliti noto'g'ri"})
        return self._json(200, self.app.hub.sync(self._body(), self._ip()))

    def _login(self):
        ip = self._ip()
        if not self.app.login_allowed(ip):
            return self._json(429, {"error": "Juda ko'p urinish. 5 daqiqadan keyin qayta urinib ko'ring."})
        body = self._body()
        user, password = str(body.get("user") or ""), str(body.get("password") or "")
        ok_user = hmac.compare_digest(user.encode(), self.app.admin_user.encode())
        ok_pass = check_password(password, self.app.admin_password)
        if not (ok_user and ok_pass):
            self.app.login_failed(ip)
            log.warning("Panelga kirish rad etildi: %r (%s)", user[:40], ip)
            time.sleep(1)
            return self._json(401, {"error": "Login yoki parol noto'g'ri"})
        token = self.app.new_session(user)
        log.info("Admin panelga kirdi: %s (%s)", user, ip)
        return self._json(200, {"ok": True}, {"Set-Cookie": self.app.cookie(token, SESSION_HOURS * 3600)})


    def _account(self, admin: str, body: dict):
        ip = self._ip()
        if not self.app.login_allowed(ip):
            return self._json(429, {"error": "Juda ko'p urinish. 5 daqiqadan keyin qayta urinib ko'ring."})
        current = str(body.get("current") or "")
        if not check_password(current, self.app.admin_password):
            self.app.login_failed(ip)
            log.warning("Admin %s: login/parolni almashtirishda joriy parol noto'g'ri (%s)", admin, ip)
            time.sleep(1)
            return self._json(403, {"error": "Joriy parol noto'g'ri"})
        new_user = str(body.get("user") or "").strip() or self.app.admin_user
        new_password = str(body.get("password") or "")
        self.app.change_admin(new_user, new_password or None)   # ValueError -> 400
        token = self.app.new_session(new_user)                  # boshqa barcha sessiyalar yopildi
        log.info("Admin login/paroli almashtirildi: %s -> %s (%s)", admin, new_user, ip)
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
        if self.agent_key in PLACEHOLDERS or len(self.agent_key) < 16:
            raise RuntimeError("server.agent_key sozlanmagan (kamida 16 belgi). "
                               "Yaratish: deviceguard server --new-key")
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

    @property
    def tls(self) -> bool:
        return bool(self.cert and self.key)

    # --- sessiyalar ---
    def new_session(self, user: str) -> str:
        token = secrets.token_urlsafe(32)
        with self._lock:
            self._sessions[token] = (user, time.time() + SESSION_HOURS * 3600)
        return token

    def session_user(self, token: str) -> str | None:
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
            self._sessions.clear()

    def end_session(self, cookie_header: str) -> None:
        m = cookies.SimpleCookie(cookie_header).get("dg_session")
        if m:
            with self._lock:
                self._sessions.pop(m.value, None)

    def cookie(self, token: str, max_age: int) -> str:
        return (f"dg_session={token}; Path=/; HttpOnly; SameSite=Strict; Max-Age={max_age}"
                + ("; Secure" if self.tls else ""))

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
        try:
            httpd.serve_forever()
        finally:
            httpd.server_close()
