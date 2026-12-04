"""Qaror qabul qilish: whitelist + qurilma klassi qoidalari."""
from __future__ import annotations

from .models import Decision, Device, Severity, Status

UNKNOWN_ACTION = {"log_only": "LOGGED", "alert": "ALERT_PENDING", "block": "BLOCK_PENDING"}
GENERIC_CLASSES = {"usb", "hidclass"}


class Policy:
    def __init__(self, cfg: dict, whitelist):
        p = cfg["policy"]
        self.mode = p.get("mode", "alert")
        if self.mode not in UNKNOWN_ACTION:
            raise ValueError(f"policy.mode noto'g'ri: {self.mode}")
        self.allowed = {c.lower() for c in p.get("allowed_classes") or []}
        self.critical = {c.lower() for c in p.get("critical_classes") or []}
        self.whitelist = whitelist   # .is_whitelisted(device) -> bool

    def evaluate(self, dev: Device) -> Decision:
        # "USB"/"HIDClass" umumiy konteyner klasslar: aniqroq klass (Mouse, Keyboard, DiskDrive)
        # bo'lsa, qaror o'shalar bo'yicha qabul qilinadi
        classes = {c.lower() for c in dev.classes}
        classes = (classes - GENERIC_CLASSES) or classes
        if self.whitelist.is_whitelisted(dev):
            return Decision(Status.ALLOWED, Severity.INFO, "LOGGED", "whitelistda bor")

        # Begona HID (BadUSB) har doim CRITICAL, allowed_classes'dan ustun turadi
        hit = classes & self.critical
        if hit:
            return Decision(Status.UNKNOWN, Severity.CRITICAL, UNKNOWN_ACTION[self.mode],
                            f"begona, kritik klass: {', '.join(sorted(hit))}")
        if classes and classes <= self.allowed:
            return Decision(Status.ALLOWED, Severity.INFO, "LOGGED", "klass ruxsat etilgan")
        return Decision(Status.UNKNOWN, Severity.HIGH, UNKNOWN_ACTION[self.mode], "whitelistda yo'q")
