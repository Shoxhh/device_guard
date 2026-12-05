"""Qurilma darajasidagi fayl faoliyati auditi.

Kuzatiladigan USB disk ulanganda:
  * diskdagi o'zgarishlar yoziladi: USB_CREATED / USB_MODIFIED / USB_DELETED / USB_RENAMED;
  * kompyuterdagi kuzatiladigan papkalar (Desktop, Documents, Downloads, ...) ham kuzatiladi va
    fayl bir tomondan ikkinchisiga ko'chsa (nomi + hajmi + SHA-256 mos), yo'nalish aniqlanadi:
    COPIED_TO_HOST (USB -> kompyuter) yoki COPIED_TO_USB (kompyuter -> USB).

Fayl yozilib bo'lishini kutish uchun har bir hodisa hajmi `stable_seconds` davomida
o'zgarmay turgandan keyin yakunlanadi.
"""
from __future__ import annotations

import hashlib
import logging
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional

from watchdog.events import FileSystemEventHandler
from watchdog.observers import Observer

from .models import Device

log = logging.getLogger(__name__)

HASH_LIMIT = 512 * 1024 * 1024      # bundan katta fayllar faqat nom+hajm bo'yicha solishtiriladi
INDEX_LIMIT = 50_000                # bitta papkada indekslanadigan fayllar soni chegarasi


def sha256(path: str) -> Optional[str]:
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


USER_FOLDERS = ("Desktop", "Documents", "Downloads", "OneDrive/Desktop", "OneDrive/Documents")
SKIP_PROFILES = {"public", "default", "default user", "all users", "defaultapppool"}


def default_host_paths() -> list:
    """Windows'da (xizmat SYSTEM nomidan ishlaydi) - barcha foydalanuvchilar profillari,
    boshqa tizimlarda - joriy foydalanuvchi."""
    if sys.platform == "win32":
        users = Path(os.environ.get("SystemDrive", "C:") + "\\") / "Users"
        homes = [h for h in users.iterdir() if h.is_dir() and h.name.lower() not in SKIP_PROFILES] \
            if users.is_dir() else []
    elif hasattr(os, "geteuid") and os.geteuid() == 0:     # Linux xizmati root nomidan: barcha /home/* lar
        homes = sorted(h for h in Path("/home").iterdir() if h.is_dir()) if Path("/home").is_dir() else []
    else:
        homes = [Path.home()]
    return [str(h / f) for h in homes for f in USER_FOLDERS if (h / f).is_dir()]


def is_trash(path: Optional[str]) -> bool:
    """Linux (.Trash-1000, .Trashes) va Windows ($RECYCLE.BIN) savat papkalari."""
    if not path:
        return False
    parts = [x.lower() for x in str(path).replace("\\", "/").split("/")]
    return any(x.startswith(".trash") or x == "$recycle.bin" for x in parts)


class FileIndex:
    """Fayl nomi -> {yo'l: hajm}. Nusxani tez topish uchun."""

    def __init__(self):
        self._by_name: dict = {}
        self._lock = threading.Lock()

    def build(self, roots: list) -> None:
        n = 0
        for root in roots:
            for dirpath, _dirs, files in os.walk(root):
                for f in files:
                    p = os.path.join(dirpath, f)
                    try:
                        self.add(p, os.path.getsize(p))
                    except OSError:
                        continue
                    n += 1
                    if n >= INDEX_LIMIT:
                        log.warning("Indeks chegarasiga yetildi (%d fayl): %s", n, root)
                        return

    def add(self, path: str, size: int) -> None:
        with self._lock:
            self._by_name.setdefault(os.path.basename(path).lower(), {})[path] = size

    def remove(self, path: str) -> None:
        with self._lock:
            self._by_name.get(os.path.basename(path).lower(), {}).pop(path, None)

    def candidates(self, path: str, size: int) -> list:
        with self._lock:
            entries = self._by_name.get(os.path.basename(path).lower(), {})
            return [p for p, s in entries.items() if s == size and p != path]


def find_copy(path: str, size: int, index: FileIndex) -> tuple:
    """(manba yo'li, sha256) yoki (None, sha256)."""
    cands = index.candidates(path, size)
    if not cands:
        return None, None
    if size > HASH_LIMIT:
        return cands[0], None            # juda katta: nom+hajm mosligi yetarli deb olinadi
    digest = sha256(path)
    for c in cands:
        if digest and sha256(c) == digest:
            return c, digest
    return None, digest


class _Handler(FileSystemEventHandler):
    def __init__(self, on_event: Callable):
        self.on_event = on_event

    def on_any_event(self, event):
        if event.is_directory or event.event_type in ("opened", "closed_no_write"):
            return
        self.on_event(event.event_type, event.src_path, getattr(event, "dest_path", "") or None)


@dataclass
class Session:
    device: Device
    session_id: int
    mounts: list
    index: FileIndex = field(default_factory=FileIndex)
    watches: list = field(default_factory=list)
    counts: dict = field(default_factory=dict)

    def owns(self, path: str) -> bool:
        return any(os.path.normcase(path).startswith(os.path.normcase(m)) for m in self.mounts)


class Auditor:
    """Barcha kuzatilayotgan qurilma sessiyalari va kompyuter papkalarini boshqaradi."""

    def __init__(self, store, host_paths: Optional[list] = None, stable_seconds: float = 1.5,
                 on_session_end: Optional[Callable] = None):
        self.store = store
        self.host_paths = [p for p in (host_paths or default_host_paths()) if os.path.isdir(p)]
        self.stable = stable_seconds
        self.on_session_end = on_session_end
        self.sessions: dict = {}             # device.key -> Session
        self.host_index = FileIndex()
        self._pending: dict = {}             # path -> [kind, size, last_change, side]
        self._lock = threading.RLock()
        self._observer = Observer()
        self._host_watches: list = []
        self._stop = threading.Event()
        self._worker = threading.Thread(target=self._finalize_loop, daemon=True, name="audit")

    # --- hayot sikli ---
    def start(self) -> None:
        self._observer.start()
        self._worker.start()

    def stop(self) -> None:
        for key in list(self.sessions):
            self._end(key)
        self._stop.set()
        self._observer.stop()

    def begin(self, dev: Device, mounts: list) -> Session:
        mounts = [m if m.endswith(os.sep) else m + os.sep for m in mounts]
        sid = self.store.session_start(dev, mounts)
        sess = Session(dev, sid, mounts)
        for m in mounts:
            sess.index.build([m])
            sess.watches.append(self._observer.schedule(_Handler(self._usb_event), m, recursive=True))
        with self._lock:
            self.sessions[dev.key] = sess
            if not self._host_watches and self.host_paths:
                self.host_index.build(self.host_paths)
                for p in self.host_paths:
                    self._host_watches.append(
                        self._observer.schedule(_Handler(self._host_event), p, recursive=True))
        log.info("Audit boshlandi: %s -> %s", dev.describe(), ", ".join(mounts))
        return sess

    def end(self, dev: Device) -> Optional[dict]:
        return self._end(dev.key)

    def _end(self, key: str) -> Optional[dict]:
        with self._lock:
            sess = self.sessions.pop(key, None)
        if sess is None:
            return None
        self._flush(force=True)
        for w in sess.watches:
            try:
                self._observer.unschedule(w)
            except (KeyError, ValueError):
                pass
        with self._lock:
            if not self.sessions:
                for w in self._host_watches:
                    try:
                        self._observer.unschedule(w)
                    except (KeyError, ValueError):
                        pass
                self._host_watches.clear()
        self.store.session_end(sess.session_id)
        summary = {"session_id": sess.session_id, "device": sess.device, "counts": dict(sess.counts)}
        if self.on_session_end:
            self.on_session_end(summary)
        return summary

    # --- hodisalar ---
    def _session_for(self, path: str) -> Optional[Session]:
        with self._lock:
            return next((s for s in self.sessions.values() if s.owns(path)), None)

    def _record(self, sess: Session, action: str, path: str, dest: Optional[str] = None,
                size: Optional[int] = None, digest: Optional[str] = None) -> None:
        self.store.file_event(sess.session_id, action, path, dest, size, digest)
        sess.counts[action] = sess.counts.get(action, 0) + 1
        log.info("%s %s%s", action, path, f" -> {dest}" if dest else "")

    def _usb_event(self, kind: str, path: str, dest: Optional[str]) -> None:
        sess = self._session_for(path)
        if sess is None:
            return
        if is_trash(path):                              # savat ichidagi xizmat fayllari (.trashinfo) hisobotga kirmaydi
            return
        if kind == "deleted":
            with self._lock:
                self._pending.pop(path, None)
            sess.index.remove(path)
            self._record(sess, "USB_DELETED", path)
        elif kind == "moved" and is_trash(dest):        # fayl menejerida "o'chirish" = savatga ko'chirish
            with self._lock:
                self._pending.pop(path, None)
            sess.index.remove(path)
            self._record(sess, "USB_DELETED", path, dest)
        elif kind == "moved":
            sess.index.remove(path)
            self._record(sess, "USB_RENAMED", path, dest)
            self._touch(dest, "created", "usb")
        else:   # created / modified / closed
            self._touch(path, kind, "usb")

    def _host_event(self, kind: str, path: str, dest: Optional[str]) -> None:
        if kind == "deleted":
            self.host_index.remove(path)
            return
        if kind == "moved":
            self.host_index.remove(path)
            path = dest
        self._touch(path, "created" if kind == "moved" else kind, "host")

    def _touch(self, path: str, kind: str, side: str) -> None:
        try:
            size = os.path.getsize(path)
        except OSError:
            return
        with self._lock:
            cur = self._pending.get(path)
            if cur is None:
                self._pending[path] = [kind, size, time.monotonic(), side]
            else:
                if cur[1] != size or kind != "closed":
                    cur[2] = time.monotonic()
                cur[1] = size
                if cur[0] != "created" and kind == "created":
                    cur[0] = "created"

    # --- yakunlash (fayl yozib bo'lingach) ---
    def _finalize_loop(self) -> None:
        while not self._stop.wait(0.5):
            try:
                self._flush()
            except Exception:
                log.exception("audit xatosi")

    def _flush(self, force: bool = False) -> None:
        now = time.monotonic()
        with self._lock:
            ready = [(p, v) for p, v in self._pending.items() if force or now - v[2] >= self.stable]
            for p, _ in ready:
                del self._pending[p]
        for path, (kind, _size, _t, side) in ready:
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if side == "usb":
                self._finalize_usb(path, kind, size)
            else:
                self._finalize_host(path, size)

    def _finalize_usb(self, path: str, kind: str, size: int) -> None:
        sess = self._session_for(path)
        if sess is None:
            return
        is_new = kind == "created"
        sess.index.add(path, size)
        if is_new:
            src, digest = find_copy(path, size, self.host_index)
            if src:
                self._record(sess, "COPIED_TO_USB", src, path, size, digest)
                return
            self._record(sess, "USB_CREATED", path, None, size, digest or _small_hash(path, size))
        else:
            self._record(sess, "USB_MODIFIED", path, None, size)

    def _finalize_host(self, path: str, size: int) -> None:
        self.host_index.add(path, size)
        with self._lock:
            sessions = list(self.sessions.values())
        for sess in sessions:
            src, digest = find_copy(path, size, sess.index)
            if src:
                self._record(sess, "COPIED_TO_HOST", src, path, size, digest)
                return


def _small_hash(path: str, size: int) -> Optional[str]:
    return sha256(path) if size <= HASH_LIMIT else None
