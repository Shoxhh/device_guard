"""SQLite baza (qurilmalar, whitelist, hodisalar) va hash-zanjirli JSON log."""
from __future__ import annotations

import getpass
import hashlib
import json
import logging
import socket
import sqlite3
import sys
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from .models import Decision, Device

SCHEMA = """
CREATE TABLE IF NOT EXISTS devices (
    id INTEGER PRIMARY KEY,
    vid TEXT NOT NULL, pid TEXT NOT NULL, serial TEXT NOT NULL DEFAULT '',
    device_class TEXT, name TEXT, vendor TEXT,
    first_seen TEXT NOT NULL, last_seen TEXT NOT NULL,
    UNIQUE (vid, pid, serial)
);
CREATE TABLE IF NOT EXISTS whitelist (
    id INTEGER PRIMARY KEY,
    vid TEXT NOT NULL, pid TEXT NOT NULL, serial TEXT NOT NULL DEFAULT '',
    approved_by TEXT, approved_at TEXT NOT NULL, note TEXT,
    UNIQUE (vid, pid, serial)
);
CREATE TABLE IF NOT EXISTS events (
    id INTEGER PRIMARY KEY,
    device_id INTEGER REFERENCES devices(id),
    host TEXT, username TEXT, event_type TEXT, status TEXT,
    severity TEXT, action TEXT, reason TEXT, timestamp TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS events_ts ON events(timestamp);
CREATE TABLE IF NOT EXISTS sessions (
    id INTEGER PRIMARY KEY,
    vid TEXT NOT NULL, pid TEXT NOT NULL, serial TEXT NOT NULL DEFAULT '',
    name TEXT, mounts TEXT, host TEXT, username TEXT,
    started_at TEXT NOT NULL, ended_at TEXT
);
CREATE TABLE IF NOT EXISTS file_events (
    id INTEGER PRIMARY KEY,
    session_id INTEGER NOT NULL REFERENCES sessions(id),
    timestamp TEXT NOT NULL,
    action TEXT NOT NULL,      -- USB_CREATED | USB_MODIFIED | USB_DELETED | USB_RENAMED | COPIED_TO_HOST | COPIED_TO_USB
    path TEXT NOT NULL, dest_path TEXT, size INTEGER, sha256 TEXT
);
CREATE INDEX IF NOT EXISTS file_events_session ON file_events(session_id);
"""

GENESIS = "0" * 64


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


_SERVICE_ACCOUNTS = {"system", "local service", "network service"}
_user_cache = {"t": None, "v": ""}


def current_user() -> str:
    """Kompyuterda ishlayotgan foydalanuvchi.

    Xizmat SYSTEM nomidan ishlaganda getpass "SYSTEM" (yoki "PC$") qaytaradi, shuning uchun
    Windows'da konsolga kirgan foydalanuvchi WMI'dan olinadi (10 soniya keshlanadi).
    """
    try:
        user = getpass.getuser()
    except Exception:
        user = "?"
    if sys.platform != "win32" or (user.lower() not in _SERVICE_ACCOUNTS and not user.endswith("$")):
        return user
    if _user_cache["t"] is not None and time.monotonic() - _user_cache["t"] < 10:
        return _user_cache["v"]
    active = _windows_console_user() or user
    _user_cache.update(t=time.monotonic(), v=active)
    return active


def _windows_console_user() -> str:
    try:
        import pythoncom
        import wmi
        pythoncom.CoInitialize()
        try:
            name = wmi.WMI().Win32_ComputerSystem()[0].UserName   # "DOMAIN\\user" yoki None
        finally:
            pythoncom.CoUninitialize()
        return (name or "").split("\\")[-1] or "(kirilmagan)"
    except Exception:
        return ""


class Store:
    def __init__(self, db_path: str, log_dir: str):
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        self.log_file = Path(log_dir) / "events.jsonl"
        self.db = sqlite3.connect(db_path, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)
        try:   # eski bazaga "audit" ustunini qo'shish
            self.db.execute("ALTER TABLE whitelist ADD COLUMN audit INTEGER NOT NULL DEFAULT 0")
        except sqlite3.OperationalError:
            pass
        self._lock = threading.Lock()
        self.host = socket.gethostname()
        self.listeners: list = []     # record() dan keyin chaqiriladi (masalan veb-panelga yuborish)
        self.file_listeners: list = []  # file_event() dan keyin (fayl faoliyati veb-panelga)

    # --- whitelist ---
    def is_whitelisted(self, dev: Device) -> bool:
        # serial bo'yicha aniq moslik; whitelistda serial '' bo'lsa, shu VID/PID ning istalgani
        row = self.db.execute(
            "SELECT 1 FROM whitelist WHERE vid=? AND pid=? AND (serial=? OR serial='')",
            (dev.vid, dev.pid, dev.serial or ""),
        ).fetchone()
        return row is not None

    def whitelist_add(self, vid: str, pid: str, serial: Optional[str], note: str = "",
                      approved_by: Optional[str] = None, audit: bool = False) -> bool:
        with self._lock, self.db:
            cur = self.db.execute(
                "INSERT OR IGNORE INTO whitelist (vid, pid, serial, approved_by, approved_at, note, audit) "
                "VALUES (?,?,?,?,?,?,?)",
                (vid.upper(), pid.upper(), (serial or "").upper(), approved_by or current_user(), now(),
                 note, int(audit)),
            )
            if audit and cur.rowcount == 0:
                self.db.execute("UPDATE whitelist SET audit=1 WHERE vid=? AND pid=? AND serial=?",
                                (vid.upper(), pid.upper(), (serial or "").upper()))
        return cur.rowcount == 1

    def whitelist_remove(self, entry_id: int) -> bool:
        with self._lock, self.db:
            return self.db.execute("DELETE FROM whitelist WHERE id=?", (entry_id,)).rowcount == 1

    def whitelist_set_audit(self, entry_id: int, on: bool) -> bool:
        with self._lock, self.db:
            return self.db.execute("UPDATE whitelist SET audit=? WHERE id=?",
                                   (int(on), entry_id)).rowcount == 1

    def is_audited(self, dev: Device) -> bool:
        """Admin shu qurilma uchun fayl kuzatuvini yoqqanmi."""
        row = self.db.execute(
            "SELECT 1 FROM whitelist WHERE vid=? AND pid=? AND (serial=? OR serial='') AND audit=1",
            (dev.vid, dev.pid, dev.serial or ""),
        ).fetchone()
        return row is not None

    def whitelist_list(self) -> list:
        return self.db.execute("SELECT * FROM whitelist ORDER BY id").fetchall()

    # --- hodisalar ---
    def make_entry(self, dev: Device, decision: Decision, event_type: str = "DEVICE_CONNECTED") -> dict:
        return {
            "timestamp": now(), "host": self.host, "user": current_user(), "event": event_type,
            "vid": dev.vid, "pid": dev.pid, "serial": dev.serial, "class": ",".join(sorted(dev.classes)),
            "name": dev.name, "status": decision.status.value, "severity": decision.severity.value,
            "action": decision.action, "reason": decision.reason,
        }

    def record(self, dev: Device, decision: Decision, event_type: str = "DEVICE_CONNECTED",
               entry: Optional[dict] = None) -> dict:
        """Hodisani bazaga va JSON logga yozadi. `entry` berilsa (masalan action yangilangan), o'sha yoziladi."""
        entry = dict(entry or self.make_entry(dev, decision, event_type))
        ts = entry["timestamp"]
        with self._lock, self.db:
            self.db.execute(
                "INSERT INTO devices (vid, pid, serial, device_class, name, vendor, first_seen, last_seen) "
                "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT(vid, pid, serial) DO UPDATE SET "
                "last_seen=excluded.last_seen, device_class=excluded.device_class, name=excluded.name",
                (dev.vid, dev.pid, dev.serial or "", entry["class"], dev.name, dev.vendor, ts, ts),
            )
            device_id = self.db.execute(
                "SELECT id FROM devices WHERE vid=? AND pid=? AND serial=?",
                (dev.vid, dev.pid, dev.serial or ""),
            ).fetchone()[0]
            self.db.execute(
                "INSERT INTO events (device_id, host, username, event_type, status, severity, action, reason, timestamp) "
                "VALUES (?,?,?,?,?,?,?,?,?)",
                (device_id, entry["host"], entry["user"], entry["event"], entry["status"],
                 entry["severity"], entry["action"], entry["reason"], ts),
            )
            self._append_log(entry)
        for fn in self.listeners:
            try:
                fn(entry)
            except Exception:
                logging.getLogger(__name__).exception("hodisa tinglovchisida xato")
        return entry

    def events(self, since: Optional[timedelta] = None, severity: Optional[str] = None,
               limit: int = 200, device_id: Optional[int] = None) -> list:
        sql = ("SELECT e.*, d.vid, d.pid, d.serial, d.device_class, d.name FROM events e "
               "JOIN devices d ON d.id = e.device_id WHERE 1=1")
        args: list = []
        if severity:
            sql += " AND e.severity = ?"
            args.append(severity.upper())
        if device_id is not None:
            sql += " AND e.device_id = ?"
            args.append(device_id)
        with self._lock:
            rows = self.db.execute(sql + " ORDER BY e.id DESC", args).fetchall()
        if since is not None:
            # vaqt mintaqasi har xil bo'lishi mumkin, shuning uchun Python tomonda filtrlaymiz
            cutoff = datetime.now(timezone.utc) - since
            rows = [r for r in rows if datetime.fromisoformat(r["timestamp"]) >= cutoff]
        return rows[:limit]

    # --- qurilmalar ro'yxati (hisobot uchun) ---
    _DEVICE_SQL = (
        "SELECT d.*, w.id AS wl_id, w.audit AS audit, w.approved_by AS approved_by, "
        "(SELECT COUNT(*) FROM events e WHERE e.device_id = d.id) AS n_events "
        "FROM devices d LEFT JOIN whitelist w ON w.vid = d.vid AND w.pid = d.pid "
        "AND (w.serial = d.serial OR w.serial = '')")

    def devices(self) -> list:
        with self._lock:
            rows = self.db.execute(self._DEVICE_SQL + " ORDER BY d.last_seen DESC").fetchall()
        seen, out = set(), []
        for r in rows:                      # serialsiz whitelist yozuvi ikki marta qo'shilmasin
            if r["id"] not in seen:
                seen.add(r["id"])
                out.append(r)
        return out

    def device(self, device_id: int):
        with self._lock:
            return self.db.execute(self._DEVICE_SQL + " WHERE d.id = ?", (device_id,)).fetchone()

    # --- qurilma sessiyalari va fayl hodisalari (hisobot uchun) ---
    def session_start(self, dev: Device, mounts: list) -> int:
        with self._lock, self.db:
            cur = self.db.execute(
                "INSERT INTO sessions (vid, pid, serial, name, mounts, host, username, started_at) "
                "VALUES (?,?,?,?,?,?,?,?)",
                (dev.vid, dev.pid, dev.serial or "", dev.name, ", ".join(mounts), self.host,
                 current_user(), now()))
        return cur.lastrowid

    def session_end(self, session_id: int) -> None:
        with self._lock, self.db:
            self.db.execute("UPDATE sessions SET ended_at=? WHERE id=?", (now(), session_id))

    def file_event(self, session_id: int, action: str, path: str, dest_path: Optional[str] = None,
                   size: Optional[int] = None, sha256: Optional[str] = None) -> None:
        with self._lock, self.db:
            self.db.execute(
                "INSERT INTO file_events (session_id, timestamp, action, path, dest_path, size, sha256) "
                "VALUES (?,?,?,?,?,?,?)", (session_id, now(), action, path, dest_path, size, sha256))
            ses = self.db.execute("SELECT * FROM sessions WHERE id=?", (session_id,)).fetchone()
        if not self.file_listeners:
            return
        entry = {"timestamp": now(), "session": session_id, "action": action, "path": path, "dest_path": dest_path,
                 "size": size, "sha256": sha256}
        if ses is not None:
            entry.update(vid=ses["vid"], pid=ses["pid"], serial=ses["serial"], name=ses["name"],
                         user=ses["username"], started_at=ses["started_at"])
        for fn in self.file_listeners:
            try:
                fn(entry)
            except Exception:
                logging.getLogger(__name__).exception("fayl hodisasi tinglovchisida xato")

    def sessions(self, since: Optional[timedelta] = None, device: Optional[str] = None) -> list:
        """device: "VID:PID" yoki "VID:PID:SERIAL"."""
        sql, args = "SELECT * FROM sessions WHERE 1=1", []
        if device:
            parts = device.upper().split(":")
            sql += " AND vid=? AND pid=?"
            args += parts[:2]
            if len(parts) > 2:
                sql += " AND serial=?"
                args.append(parts[2])
        with self._lock:
            rows = self.db.execute(sql + " ORDER BY id", args).fetchall()
        if since is not None:
            cutoff = datetime.now(timezone.utc) - since
            rows = [r for r in rows if datetime.fromisoformat(r["started_at"]) >= cutoff]
        return rows

    def file_events(self, session_id: int) -> list:
        with self._lock:
            return self.db.execute("SELECT * FROM file_events WHERE session_id=? ORDER BY id",
                                   (session_id,)).fetchall()

    # --- hash-zanjirli log (NFR-04) ---
    def _append_log(self, entry: dict) -> None:
        entry["prev_hash"] = self._last_hash()
        entry["hash"] = _hash(entry)
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")

    def _last_hash(self) -> str:
        if not self.log_file.exists() or self.log_file.stat().st_size == 0:
            return GENESIS
        with open(self.log_file, "rb") as f:
            f.seek(0, 2)
            pos = f.tell()
            chunk = b""
            while pos > 0 and chunk.count(b"\n") < 2:
                step = min(4096, pos)
                pos -= step
                f.seek(pos)
                chunk = f.read(step) + chunk
        last = chunk.strip().splitlines()[-1]
        return json.loads(last)["hash"]

    def verify_log(self) -> tuple:
        """(True, n) yoki (False, buzilgan qator raqami)."""
        if not self.log_file.exists():
            return True, 0
        prev = GENESIS
        n = 0
        with open(self.log_file, encoding="utf-8") as f:
            for n, line in enumerate(f, 1):
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    return False, n
                if entry.get("prev_hash") != prev or entry.get("hash") != _hash(entry):
                    return False, n
                prev = entry["hash"]
        return True, n


def _hash(entry: dict) -> str:
    body = {k: v for k, v in entry.items() if k != "hash"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
