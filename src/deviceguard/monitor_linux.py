"""Linux backend: /sys/bus/usb orqali USB qurilmalarni aniqlash.

Asosiy maqsad Windows'siz to'liq zanjirni sinash (aniqlash -> siyosat -> log -> ogohlantirish).
USB interfeys klasslari Windows PNPClass nomlariga moslashtiriladi, shuning uchun
policy va whitelist ikkala OS'da bir xil ishlaydi.
"""
from __future__ import annotations

import threading
import time
from pathlib import Path
from typing import Iterator

from .models import Device

SYSFS = Path("/sys/bus/usb/devices")

# bInterfaceClass -> Windows PNPClass
IFACE_CLASS = {
    "01": "Media", "02": "Net", "06": "Image", "07": "Printer", "08": "DiskDrive",
    "0a": "Net", "0e": "Camera", "e0": "Bluetooth", "ef": "USB", "ff": "USB",
}


def _read(path: Path) -> str:
    try:
        return path.read_text(errors="replace").strip()
    except OSError:
        return ""


def _hid_class(sub: str, proto: str) -> str:
    if sub == "01" and proto == "01":
        return "Keyboard"
    if sub == "01" and proto == "02":
        return "Mouse"
    return "HIDClass"


def read_device(path: Path) -> Device | None:
    vid, pid = _read(path / "idVendor"), _read(path / "idProduct")
    if not vid or _read(path / "bDeviceClass") == "09":   # hub va root hub'lar
        return None
    classes = {"USB"}
    for iface in path.glob(f"{path.name}:*"):
        cls = _read(iface / "bInterfaceClass")
        if cls == "03":
            classes.add(_hid_class(_read(iface / "bInterfaceSubClass"), _read(iface / "bInterfaceProtocol")))
        elif cls in IFACE_CLASS:
            classes.add(IFACE_CLASS[cls])
    serial = _read(path / "serial") or None
    return Device(
        vid=vid.upper(), pid=pid.upper(), serial=serial.upper() if serial else None,
        classes=classes, name=_read(path / "product"), vendor=_read(path / "manufacturer"),
        instance_ids=[f"sysfs:{path.name}"],
    )


def _scan(root: Path) -> dict:
    found = {}
    for p in root.glob("*"):
        if ":" in p.name:
            continue                    # interfeyslar
        dev = read_device(p)
        if dev:
            found[p.name] = dev
    return found


def snapshot(root: Path = SYSFS) -> list:
    return list(_scan(root).values())


def watch(poll: float = 1, settle: float = 1.0, stop: threading.Event | None = None,
          root: Path = SYSFS) -> Iterator[tuple]:
    """sysfs'ni so'rab, ulangan/uzilgan qurilmalarni qaytaradi.

    Interfeyslar ulanishdan keyin paydo bo'ladi, shuning uchun yangi qurilma `settle`
    soniya o'tgach o'qiladi.
    """
    stop = stop or threading.Event()
    known = _scan(root)
    ignored = {p.name for p in root.glob("*") if ":" not in p.name} - set(known)   # hub'lar
    pending: dict = {}                  # sysfs nomi -> paydo bo'lgan vaqt
    while not stop.is_set():
        current = {p.name for p in root.glob("*") if ":" not in p.name}
        ignored &= current
        for name in set(pending) - current:
            del pending[name]
        for name in set(known) - current:
            yield "DEVICE_DISCONNECTED", known.pop(name)
        for name in current - set(known) - set(pending) - ignored:
            pending[name] = time.monotonic()
        for name, seen in list(pending.items()):
            if time.monotonic() - seen < settle:
                continue
            del pending[name]
            dev = read_device(root / name)
            if dev:
                known[name] = dev
                yield "DEVICE_CONNECTED", dev
            else:
                ignored.add(name)
        stop.wait(min(poll, 0.5))
