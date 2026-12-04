"""Block rejimi (FR-05): begona qurilmani admin ruxsat bermaguncha o'chirib qo'yish.

Windows: qurilmaning USB ota yozuvi `pnputil /disable-device` bilan o'chiriladi: fleshka disk
harfini yo'qotadi, klaviatura bosilmaydi. Admin Telegram'da ruxsat bersa `pnputil
/enable-device` bilan yoqiladi. Windows o'chirilgan holatni instance ID bo'yicha eslab qoladi,
shuning uchun rad etilgan qurilma qayta ulanganda ham o'chiq turadi.
Linux: /sys/bus/usb/devices/<qurilma>/authorized = 0 / 1 (root kerak).

Bloklangan qurilmalar ro'yxati (blocked.json) monitor qayta ishga tushsa ham saqlanadi: ruxsat
qurilma uzilgan paytda berilsa, qayta ulanganda yoqiladi.

Cheklov: qurilma aniqlangunicha (poll + settle, ~1-2 s) Windows uni ulab ulguradi.
"""
from __future__ import annotations

import json
import logging
import subprocess
import sys
import threading
import time
from pathlib import Path

from .models import Device

log = logging.getLogger(__name__)

SYSFS = Path("/sys/bus/usb/devices")
TOGGLE_QUIET_SECONDS = 15     # o'zimiz yoqqan/o'chirgan qurilmaning ichki yozuvlari hodisasini e'tiborsiz qoldirish


def _key(vid: str, pid: str, serial) -> str:
    return f"{vid.upper()}:{pid.upper()}:{(serial or '-').upper()}"


def parent_ids(dev: Device) -> list:
    """O'chirish kerak bo'lgan yozuvlar: USB ota qurilma (uni o'chirsa ichki disk/HID ham o'chadi)."""
    ids = [i for i in dev.instance_ids
           if i.upper().startswith("USB\\VID_") and "&MI_" not in i.upper()]
    return ids or [i for i in dev.instance_ids if i.startswith("sysfs:")] or list(dev.instance_ids)


class Blocker:
    def __init__(self, state_path, runner=None, platform: str | None = None, sysfs: Path = SYSFS):
        self.path = Path(state_path)
        self.platform = platform or sys.platform
        self.run = runner or self._run
        self.sysfs = sysfs
        self._lock = threading.Lock()
        self._quiet: dict = {}            # serial -> monotonic vaqt
        try:
            self.blocked = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            self.blocked = {}             # key -> [instance ids]

    # --- holat ---
    def _save(self) -> None:
        self.path.write_text(json.dumps(self.blocked, indent=1), encoding="utf-8")

    def is_blocked(self, dev: Device) -> bool:
        return dev.key.upper() in self.blocked

    def is_echo(self, dev: Device) -> bool:
        """O'zimiz yoqqan/o'chirgan qurilmaning ota yozuvsiz ichki yozuvlari (USBSTOR disk,
        HID\\...&MI_xx): ular yangi qurilma emas, qayta bloklanmasligi kerak."""
        if any((i.upper().startswith("USB\\VID_") and "&MI_" not in i.upper()) or i.startswith("sysfs:")
               for i in dev.instance_ids):
            return False          # ota yozuvi bor: haqiqiy (qayta) ulanish
        tag = dev.serial if dev.vid == "0000" else f"{dev.vid}:{dev.pid}"
        t = self._quiet.get(str(tag or "").upper())
        return t is not None and time.monotonic() - t < TOGGLE_QUIET_SECONDS

    # --- amallar ---
    def block(self, dev: Device) -> bool:
        ids = parent_ids(dev)
        ok = bool(ids) and all(self._set(i, False) for i in ids)
        with self._lock:
            self.blocked[dev.key.upper()] = ids
            self._save()
        self._mark(dev.serial, dev.vid, dev.pid)
        if ok:
            log.warning("BLOKLANDI: %s", dev.describe())
        else:
            log.error("Qurilmani bloklab bo'lmadi (admin/SYSTEM huquqi kerak): %s", dev.describe())
        return ok

    def unblock(self, vid: str, pid: str, serial) -> bool:
        """Admin ruxsat berdi: bloklangan qurilmani yoqish. Qurilma hozir ulanmagan bo'lsa,
        ro'yxatda qoladi va keyingi ulanishda (allow_if_blocked) yoqiladi."""
        key = _key(vid, pid, serial)
        with self._lock:
            ids = self.blocked.get(key)
        if ids is None:
            return True
        ok = all(self._set(i, True) for i in ids)
        if ok:
            with self._lock:
                self.blocked.pop(key, None)
                self._save()
            self._mark(serial, vid, pid)
            log.info("BLOK OLIB TASHLANDI: %s", key)
        else:
            log.warning("Qurilma hozir ulanmagan yoki yoqib bo'lmadi, keyingi ulanishda yoqiladi: %s", key)
        return ok

    def allow_if_blocked(self, dev: Device) -> None:
        """Ruxsat etilgan qurilma ulandi, lekin avval biz uni o'chirgan edik: yoqamiz."""
        if self.is_blocked(dev):
            self.unblock(dev.vid, dev.pid, dev.serial)

    # --- OS ---
    def _mark(self, serial, vid: str, pid: str) -> None:
        t = time.monotonic()
        self._quiet[f"{vid}:{pid}".upper()] = t
        if serial:
            self._quiet[str(serial).upper()] = t

    def _set(self, instance_id: str, enabled: bool) -> bool:
        if instance_id.startswith("sysfs:"):
            try:
                (self.sysfs / instance_id[6:] / "authorized").write_text("1" if enabled else "0")
                return True
            except OSError as exc:
                log.debug("sysfs authorized: %s", exc)
                return False
        if self.platform != "win32":
            return False
        verb = "/enable-device" if enabled else "/disable-device"
        return self.run(["pnputil", verb, instance_id])

    @staticmethod
    def _run(cmd: list) -> bool:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=30,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except (OSError, subprocess.TimeoutExpired) as exc:
            log.debug("%s: %s", cmd, exc)
            return False
        # 3010 = muvaffaqiyatli, lekin qayta yuklash kerak
        if r.returncode not in (0, 3010):
            log.debug("%s -> %s: %s", cmd, r.returncode, (r.stdout + r.stderr).strip()[:300])
        return r.returncode in (0, 3010)
