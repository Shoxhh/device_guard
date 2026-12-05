"""config.yaml ni o'qish (yo'q kalitlar uchun standart qiymatlar)."""
from __future__ import annotations

import copy
import os
import re
import sys
from pathlib import Path
from typing import Optional

import yaml

if sys.platform == "win32":
    DATA_DIR = Path(os.environ.get("PROGRAMDATA", r"C:\ProgramData")) / "DeviceGuard"
else:
    DATA_DIR = Path.home() / ".local" / "share" / "deviceguard"
# Linux xizmati (install.sh): /var/lib/deviceguard, config /etc/deviceguard/config.yaml
if os.environ.get("DEVICEGUARD_DATA_DIR"):
    DATA_DIR = Path(os.environ["DEVICEGUARD_DATA_DIR"])
SYSTEM_CONFIG = Path("/etc/deviceguard/config.yaml")

DEFAULTS = {
    "general": {
        "log_level": "INFO",
        "log_path": str(DATA_DIR / "logs"),
        "database": str(DATA_DIR / "deviceguard.db"),
    },
    "policy": {
        "mode": "alert",                       # log_only | alert | block
        "allowed_classes": [],
        "critical_classes": ["Keyboard", "HIDClass"],
    },
    "monitor": {
        "poll_seconds": 1,                     # WMI WITHIN oralig'i
        "settle_seconds": 1.0,                 # qurilma yozuvlari to'planishini kutish
    },
    "audit": {
        "enabled": True,
        "unknown_devices": True,               # begona USB disklar har doim kuzatiladi
        "host_paths": [],                      # bo'sh: Desktop, Documents, Downloads
        "stable_seconds": 1.5,
        "mount_wait_seconds": 30,              # disk harfi / mount paydo bo'lishini kutish
        "telegram_summary": True,              # uzilganda Telegramga sessiya hisoboti
    },
    "alerts": {},
    "web": {                                   # agent: markaziy veb-panelga ulanish
        "enabled": False,
        "url": "",
        "agent_key": "",
        "sync_seconds": 5,
        "ca_file": "",
    },
    "server": {                                # `deviceguard server` (admin kompyuterida)
        "host": "0.0.0.0",
        "port": 8800,
        "database": str(DATA_DIR / "server.db"),
        "agent_key": "",
        "admin_user": "admin",
        "admin_password": "",
        "tls_cert": "",
        "tls_key": "",
        "offline_after": 30,
        "registration": True,
        "telegram_bot_token": "",              # yoki DEVICEGUARD_BOT_TOKEN muhit o'zgaruvchisi
        "downloads": "",                       # Setup.exe turgan papka (bo'sh: bazaning yonidagi downloads/)
        "download_url": "https://github.com/Shoxhh/device_guard/releases/latest",  # papkada fayl bo'lmasa
    },
}

CANDIDATES = [
    Path("config") / "config.yaml",
    *([SYSTEM_CONFIG] if sys.platform != "win32" else []),
    DATA_DIR / "config.yaml",
]


def _merge(base: dict, extra: dict) -> dict:
    for k, v in (extra or {}).items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _merge(base[k], v)
        else:
            base[k] = v
    return base


def load(path: Optional[str] = None) -> dict:
    cfg = copy.deepcopy(DEFAULTS)
    candidates = [Path(path)] if path else CANDIDATES
    for p in candidates:
        if p.is_file():
            with open(p, encoding="utf-8") as f:
                _merge(cfg, yaml.safe_load(f) or {})
            cfg["_source"] = str(p)
            _fix_foreign_paths(cfg)
            return cfg
    if path:
        raise FileNotFoundError(path)
    cfg["_source"] = None
    return cfg


def _fix_foreign_paths(cfg: dict) -> None:
    """Windows'dan boshqa tizimda (sinov) "C:\\..." yo'llari standart yo'llarga almashtiriladi."""
    if sys.platform == "win32":
        return
    for section, key in (("general", "log_path"), ("general", "database"), ("server", "database")):
        if re.match(r"^[A-Za-z]:\\", str(cfg[section].get(key, ""))):
            cfg[section][key] = DEFAULTS[section][key]
