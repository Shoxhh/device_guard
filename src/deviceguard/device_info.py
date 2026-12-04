"""Windows PnP Instance ID'dan VID/PID/serial ajratish va yozuvlarni qurilmaga guruhlash.

Bitta fizik qurilma Windows'da bir nechta PnP yozuvi bo'lib ko'rinadi, masalan flesh:
    USB\\VID_0951&PID_1666\\ABC123                       (PNPClass: USB)
    USBSTOR\\DISK&VEN_KINGSTON&PROD_DT&REV_PMAP\\ABC123&0  (PNPClass: DiskDrive)
klaviatura:
    USB\\VID_046D&PID_C31C\\5&2A1B&0&1                   (HIDClass)
    HID\\VID_046D&PID_C31C&MI_00\\7&...                  (Keyboard)
"""
from __future__ import annotations

import re
from typing import Iterable, Optional

from .models import Device

_VID_PID = re.compile(r"VID_([0-9A-F]{4})&PID_([0-9A-F]{4})", re.I)
USB_PREFIXES = ("USB\\", "USBSTOR\\", "HID\\", "UASPSTOR\\")


def is_usb_entity(instance_id: str) -> bool:
    return instance_id.upper().startswith(USB_PREFIXES)


def parse_vid_pid(instance_id: str) -> Optional[tuple]:
    m = _VID_PID.search(instance_id)
    return (m.group(1).upper(), m.group(2).upper()) if m else None


def parse_serial(instance_id: str) -> Optional[str]:
    """Haqiqiy serial raqamni qaytaradi; Windows yasagan ID (tarkibida '&') bo'lsa None."""
    parts = instance_id.split("\\")
    if len(parts) < 3:
        return None
    prefix, tail = parts[0].upper(), parts[2]
    if prefix in ("USBSTOR", "UASPSTOR"):
        tail = re.sub(r"&\d+$", "", tail)      # "ABC123&0" -> "ABC123"
    elif prefix != "USB" or "&MI_" in parts[1].upper():
        return None
    if not tail or "&" in tail:
        return None
    return tail.upper()


def group_entities(entities: Iterable[dict]) -> list:
    """PnP yozuvlarini (DeviceID, PNPClass, Name, Manufacturer) fizik qurilmalarga guruhlaydi."""
    by_vp: dict = {}
    storage: list = []
    for e in entities:
        iid = e.get("DeviceID") or ""
        if not is_usb_entity(iid):
            continue
        vp = parse_vid_pid(iid)
        if vp is None:
            if iid.upper().startswith(("USBSTOR\\", "UASPSTOR\\")):
                storage.append(e)    # USBSTOR: VID/PID yo'q, serial bo'yicha bog'laymiz
            continue                 # USB\ROOT_HUB30 kabi kontroller yozuvlari qurilma emas
        dev = by_vp.setdefault(vp, Device(vid=vp[0], pid=vp[1]))
        _absorb(dev, e)

    devices = list(by_vp.values())
    for e in storage:
        serial = parse_serial(e["DeviceID"])
        owner = next((d for d in devices if serial and d.serial == serial), None)
        if owner is None:
            owner = Device(vid="0000", pid="0000", serial=serial)
            devices.append(owner)
        _absorb(owner, e)
    return devices


def _absorb(dev: Device, e: dict) -> None:
    iid = e["DeviceID"]
    dev.instance_ids.append(iid)
    if e.get("PNPClass"):
        dev.classes.add(e["PNPClass"])
    serial = parse_serial(iid)
    if serial and not dev.serial:
        dev.serial = serial
    if iid.upper().startswith("USB\\") or not dev.name:
        dev.name = e.get("Name") or dev.name
    manufacturer = e.get("Manufacturer") or ""
    if manufacturer and not manufacturer.startswith("("):   # "(Standard USB Host Controller)"
        dev.vendor = manufacturer
