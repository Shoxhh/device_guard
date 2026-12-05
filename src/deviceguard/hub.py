"""Veb-panel agenti: kompyuterni markaziy DeviceGuard serveriga ulaydi.

* Har `sync_seconds` da serverga "tirikman" xabari va yangi hodisalar yuboriladi.
* Javobda admin buyruqlari keladi (ruxsat / rad / ruxsat + fayl kuzatuvi) va shu yerda bajariladi.
* Internet yoki server yo'q bo'lsa hodisalar bazadagi `hub_outbox` navbatida kutadi.
Server faqat agent so'rovlariga javob beradi, kompyuterga o'zi ulanmaydi (NAT/firewall ortida ham ishlaydi).
"""
from __future__ import annotations

import json
import os
import logging
import platform
import threading
import urllib.error
import urllib.request
import uuid
from pathlib import Path

from . import __version__
from .alerts import tls_context
from .approvals import decide
from .storage import current_user

log = logging.getLogger(__name__)

OUTBOX_SCHEMA = """
CREATE TABLE IF NOT EXISTS hub_outbox (
    id INTEGER PRIMARY KEY, payload TEXT NOT NULL
);
"""
BATCH = 200
PLACEHOLDER_KEYS = ("", "AGENT_KALITI_SHU_YERGA")


def data_dir(cfg: dict) -> Path:
    return Path(cfg["general"]["database"]).parent


def key_path(cfg: dict) -> Path:
    return data_dir(cfg) / "agent.key"


def saved_key(cfg: dict) -> str:
    """Ulanish kodi bilan olingan, faqat shu kompyuterga tegishli kalit."""
    try:
        return key_path(cfg).read_text(encoding="ascii").strip()
    except OSError:
        return ""


def agent_key(cfg: dict) -> str:
    """Avval kompyuterning o'z kaliti, bo'lmasa config.yaml dagi eski umumiy kalit."""
    own = saved_key(cfg)
    if own:
        return own
    key = str((cfg.get("web") or {}).get("agent_key") or "")
    return "" if key in PLACEHOLDER_KEYS else key


def configured(cfg: dict) -> bool:
    w = cfg.get("web") or {}
    return bool(w.get("enabled")) and bool(w.get("url")) and bool(agent_key(cfg))


def _context(url: str, ca_file: str | None):
    if not url.startswith("https"):
        return None
    ctx = tls_context()
    if ca_file:
        ctx.load_verify_locations(ca_file)   # o'zi imzolagan sertifikat
    return ctx


def enroll(cfg: dict, code: str, url: str | None = None) -> dict:
    """Paneldagi ulanish kodi bilan kompyuterni serverga ulaydi va olingan kalitni saqlaydi."""
    w = cfg.get("web") or {}
    base = str(url or w.get("url") or "").rstrip("/")
    if not base:
        raise RuntimeError("Server manzili yo'q: --url https://... ni bering yoki config.yaml da web.url ni yozing")
    body = {"code": code, "agent": {
        "id": agent_id(data_dir(cfg)), "host": platform.node(), "user": current_user(),
        "os": f"{platform.system()} {platform.release()}".strip(), "version": __version__}}
    req = urllib.request.Request(base + "/api/agent/enroll", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20, context=_context(base, w.get("ca_file") or None)) as r:
            res = json.load(r)
    except urllib.error.HTTPError as exc:
        try:
            msg = json.load(exc).get("error")
        except Exception:
            msg = None
        raise RuntimeError(msg or f"server {exc.code}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Serverga ulanib bo'lmadi ({base}): {exc.reason}") from None
    path = key_path(cfg)
    path.parent.mkdir(parents=True, exist_ok=True)
    # faqat egasi (Linux'da root) o'qiy oladi; Windows'da papka ruxsatlari install.ps1 da
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(res["key"])
    if os.name == "posix":
        os.chmod(path, 0o600)
    return {"group": res.get("group"), "agent_id": res.get("agent_id"), "url": base}


def agent_id(data_dir: Path) -> str:
    """Kompyuterning doimiy identifikatori (qayta o'rnatilmaguncha o'zgarmaydi)."""
    path = data_dir / "agent_id"
    try:
        value = path.read_text(encoding="ascii").strip()
        if value:
            return value
    except OSError:
        pass
    value = uuid.uuid4().hex
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value, encoding="ascii")
    return value


class HubClient:
    def __init__(self, cfg: dict, store, on_approve=None):
        w = cfg["web"]
        self.url = str(w["url"]).rstrip("/") + "/api/agent/sync"
        self.key = agent_key(cfg)
        self.interval = float(w.get("sync_seconds", 5))
        self.ca_file = w.get("ca_file") or None
        self.store = store
        self.on_approve = on_approve
        self.mode = cfg["policy"].get("mode")
        self.id = agent_id(Path(cfg["general"]["database"]).parent)
        self.acks: list = []        # bajarilgan buyruqlar ID si (keyingi so'rovda serverga)
        self.online = False
        store.db.executescript(OUTBOX_SCHEMA)
        store.listeners.append(self.push)
        store.file_listeners.append(self.push_file)

    # --- navbat ---
    def push(self, entry: dict) -> None:
        body = {k: v for k, v in entry.items() if k not in ("hash", "prev_hash")}
        body["uid"] = uuid.uuid4().hex          # serverda takrorlanishni oldini olish
        with self.store._lock, self.store.db:
            self.store.db.execute("INSERT INTO hub_outbox (payload) VALUES (?)",
                                  (json.dumps(body, ensure_ascii=False),))

    def push_file(self, entry: dict) -> None:
        """Fleshkadagi fayl faoliyati (yozildi, nusxalandi, o'chirildi) ham panel hisobotiga boradi."""
        self.push({**entry, "_file": True})

    def pending(self) -> int:
        with self.store._lock:
            return self.store.db.execute("SELECT COUNT(*) FROM hub_outbox").fetchone()[0]

    # --- server bilan almashinuv ---
    def _context(self):
        return _context(self.url, self.ca_file)

    def _post(self, body: dict) -> dict:
        req = urllib.request.Request(
            self.url, data=json.dumps(body, ensure_ascii=False).encode(),
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {self.key}"})
        try:
            with urllib.request.urlopen(req, timeout=20, context=self._context()) as r:
                return json.load(r)
        except urllib.error.HTTPError as exc:
            detail = exc.read()[:200].decode(errors="replace")
            raise RuntimeError(f"server {exc.code}: {detail}") from None

    def sync_once(self) -> dict:
        with self.store._lock:
            rows = self.store.db.execute(
                "SELECT id, payload FROM hub_outbox ORDER BY id LIMIT ?", (BATCH,)).fetchall()
        with self.store._lock:
            wl = self.store.db.execute("SELECT COUNT(*) FROM whitelist").fetchone()[0]
        payloads = [json.loads(r["payload"]) for r in rows]
        body = {
            "agent": {
                "id": self.id, "host": self.store.host, "user": current_user(),
                "os": f"{platform.system()} {platform.release()}".strip(),
                "version": __version__, "mode": self.mode, "whitelist": wl,
            },
            "events": [p for p in payloads if not p.get("_file")],
            "files": [p for p in payloads if p.get("_file")],
            "acks": list(self.acks),
        }
        resp = self._post(body)
        self.acks = self.acks[len(body["acks"]):]
        if rows:
            with self.store._lock, self.store.db:
                self.store.db.execute("DELETE FROM hub_outbox WHERE id <= ?", (rows[-1]["id"],))
        for cmd in resp.get("commands") or []:
            self._apply(cmd)
        if not self.online:
            log.info("Veb-panelga ulandi: %s", self.url.rsplit("/api/", 1)[0])
        self.online = True
        return resp

    def _apply(self, cmd: dict) -> None:
        kind, token = cmd.get("kind"), str(cmd.get("token") or "")
        who = f"web:{cmd.get('by') or 'admin'}"
        ok, result = False, "Noma'lum buyruq"
        try:
            if kind in ("a", "w", "d"):
                ok, result = decide(self.store, token, kind, who, self.on_approve)
                log.info("Veb-panel buyrug'i %s %s: %s", kind, token, result.replace("\n", " "))
            else:
                log.warning("Noma'lum veb-panel buyrug'i: %s", kind)
        except Exception as exc:
            log.exception("Veb-panel buyrug'ini bajarishda xato")
            result = f"xato: {exc}"
        self.acks.append({"id": cmd["id"], "ok": ok, "result": result})

    def start(self, stop: threading.Event | None = None) -> threading.Event:
        stop = stop or threading.Event()

        def loop():
            while not stop.is_set():
                try:
                    self.sync_once()
                except Exception as exc:
                    if self.online:
                        log.warning("Veb-panel bilan aloqa uzildi: %s", exc)
                    else:
                        log.debug("veb-panel: %s", exc)
                    self.online = False
                stop.wait(self.interval)

        threading.Thread(target=loop, daemon=True, name="web-hub").start()
        return stop

