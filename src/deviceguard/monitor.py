"""Qurilma ulanish hodisalarini tinglash: Windows'da WMI, Linux'da sysfs (monitor_linux).

Win32_PnPEntity __InstanceCreationEvent har bir PnP yozuvi uchun keladi; bitta fizik qurilma
bir nechta yozuv beradi, shuning uchun ular `settle_seconds` davomida to'planib, keyin
device_info.group_entities bilan bitta Device'ga birlashtiriladi.
"""
from __future__ import annotations

import logging
import queue
import sys
import threading
import time
from typing import Callable, Iterator

from .device_info import group_entities, is_usb_entity

log = logging.getLogger(__name__)

FIELDS = ("DeviceID", "PNPClass", "Name", "Manufacturer")


def _entity(obj) -> dict:
    return {f: getattr(obj, f, None) for f in FIELDS}


def _linux() -> bool:
    return sys.platform.startswith("linux")


def _require_windows():
    if sys.platform != "win32":
        raise RuntimeError("Monitor faqat Windows va Linux'da ishlaydi")
    import pythoncom  # noqa: F401  (pywin32)
    import wmi        # noqa: F401
    return pythoncom, wmi


def snapshot() -> list:
    """Hozir ulangan USB qurilmalar (boshlang'ich skanerlash)."""
    if _linux():
        from . import monitor_linux
        return monitor_linux.snapshot()
    pythoncom, wmi = _require_windows()
    # COM har bir chaqiruvda o'zimiz ishga tushiramiz: boshqa kod (masalan current_user) asosiy
    # oqimda CoUninitialize qilgan bo'lishi mumkin
    pythoncom.CoInitialize()
    try:
        rows = wmi.WMI().query("SELECT DeviceID, PNPClass, Name, Manufacturer FROM Win32_PnPEntity")
        return group_entities(_entity(r) for r in rows if is_usb_entity(r.DeviceID or ""))
    finally:
        pythoncom.CoUninitialize()


def _watch_thread(kind: str, out: queue.Queue, poll: int, stop: threading.Event) -> None:
    pythoncom, wmi = _require_windows()
    pythoncom.CoInitialize()
    try:
        watcher = wmi.WMI().watch_for(notification_type=kind, wmi_class="Win32_PnPEntity",
                                      delay_secs=poll)
        while not stop.is_set():
            try:
                obj = watcher(timeout_ms=500)
            except wmi.x_wmi_timed_out:
                continue
            ent = _entity(obj)
            if is_usb_entity(ent["DeviceID"] or ""):
                out.put((kind, ent))
    finally:
        pythoncom.CoUninitialize()


def watch(poll: int = 1, settle: float = 1.0,
          stop: threading.Event | None = None) -> Iterator[tuple]:
    """("DEVICE_CONNECTED" | "DEVICE_DISCONNECTED", Device) juftliklarini qaytaradi."""
    stop = stop or threading.Event()
    if _linux():
        from . import monitor_linux
        yield from monitor_linux.watch(poll, settle, stop)
        return
    q: queue.Queue = queue.Queue()
    for kind in ("Creation", "Deletion"):
        threading.Thread(target=_watch_thread, args=(kind, q, poll, stop), daemon=True,
                         name=f"wmi-{kind}").start()

    pending = {"Creation": [], "Deletion": []}
    last = 0.0
    while not stop.is_set():
        try:
            kind, ent = q.get(timeout=0.2)
            pending[kind].append(ent)
            last = time.monotonic()
            continue
        except queue.Empty:
            pass
        if last and time.monotonic() - last >= settle:
            for kind, event in (("Creation", "DEVICE_CONNECTED"), ("Deletion", "DEVICE_DISCONNECTED")):
                for dev in group_entities(pending[kind]):
                    yield event, dev
                pending[kind].clear()
            last = 0.0


def run(handler: Callable, poll: int = 1, settle: float = 1.0) -> None:
    for event, dev in watch(poll, settle):
        try:
            handler(event, dev)
        except Exception:
            log.exception("hodisani qayta ishlashda xato")
