"""USB saqlash qurilmasining fayl tizimidagi joyini topish.

Windows: USBSTOR disk -> bo'lim -> disk harfi (E:\\), WMI assotsiatsiyalari orqali.
Linux:   /sys/bus/usb/devices/<qurilma>/.../block/sdX -> /proc/mounts.
"""
from __future__ import annotations

import sys
from pathlib import Path

from .models import Device


def find_mounts(dev: Device) -> list:
    if sys.platform == "win32":
        return _windows(dev)
    if sys.platform.startswith("linux"):
        return _linux(dev)
    return []


def _windows(dev: Device) -> list:
    import pythoncom
    import wmi

    pythoncom.CoInitialize()
    try:
        c = wmi.WMI()
        letters = []
        for disk in c.Win32_DiskDrive(InterfaceType="USB"):
            pnp = (disk.PNPDeviceID or "").upper()
            # USBSTOR instance ID oxirida serial bor: USBSTOR\DISK&VEN_..\ABC123&0
            if dev.serial and dev.serial not in pnp:
                continue
            if not dev.serial and not any(i.upper() == pnp for i in dev.instance_ids):
                continue
            for part in disk.associators("Win32_DiskDriveToDiskPartition"):
                for logical in part.associators("Win32_LogicalDiskToPartition"):
                    letters.append(logical.DeviceID + "\\")
        return letters
    finally:
        pythoncom.CoUninitialize()


def _unescape(path: str) -> str:
    # /proc/mounts bo'sh joyni \040 ko'rinishida yozadi
    return path.replace("\\040", " ").replace("\\011", "\t").replace("\\134", "\\")


def _linux(dev: Device, sysfs: Path = Path("/sys/bus/usb/devices"),
           proc_mounts: Path = Path("/proc/mounts")) -> list:
    names = [i.split(":", 1)[1] for i in dev.instance_ids if i.startswith("sysfs:")]
    blocks = set()
    for name in names:
        for block in (sysfs / name).glob("**/block/*"):
            blocks.add(block.name)                                 # sdb
            blocks.update(p.name for p in block.glob(f"{block.name}*"))   # sdb1, sdb2
    return linux_mounts_for(blocks, proc_mounts)


def linux_mounts_for(blocks: set, proc_mounts: Path = Path("/proc/mounts")) -> list:
    found = []
    try:
        lines = proc_mounts.read_text().splitlines()
    except OSError:
        return []
    for line in lines:
        parts = line.split()
        if len(parts) >= 2 and parts[0].startswith("/dev/") and parts[0][5:] in blocks:
            found.append(_unescape(parts[1]))
    return found
