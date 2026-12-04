"""Asosiy ma'lumot turlari."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional


class Status(str, Enum):
    ALLOWED = "ALLOWED"
    UNKNOWN = "UNKNOWN"


class Severity(str, Enum):
    INFO = "INFO"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


@dataclass
class Device:
    """Bitta fizik qurilma (bir nechta PnP yozuvlaridan yig'iladi)."""

    vid: str                      # "0951" (katta harf, 4 belgi)
    pid: str
    serial: Optional[str] = None  # Windows o'zi yasagan ID bo'lsa None
    classes: set = field(default_factory=set)   # PNPClass: DiskDrive, Keyboard, HIDClass, ...
    name: str = ""
    vendor: str = ""
    instance_ids: list = field(default_factory=list)

    @property
    def key(self) -> str:
        return f"{self.vid}:{self.pid}:{self.serial or '-'}"

    def describe(self) -> str:
        cls = ", ".join(sorted(self.classes)) or "?"
        return f"{self.name or 'Noma`lum qurilma'} [{cls}] VID {self.vid} PID {self.pid} serial {self.serial or '-'}"


@dataclass
class Decision:
    status: Status
    severity: Severity
    action: str      # LOGGED | ALERT_PENDING | BLOCK_PENDING
    reason: str
