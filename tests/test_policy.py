import copy

import pytest

from deviceguard.config import DEFAULTS
from deviceguard.models import Device, Severity, Status
from deviceguard.policy import Policy


class FakeWhitelist:
    def __init__(self, keys=()):
        self.keys = set(keys)

    def is_whitelisted(self, dev):
        return dev.key in self.keys


def policy(mode="alert", allowed=("Mouse",), wl=()):
    cfg = copy.deepcopy(DEFAULTS)
    cfg["policy"].update(mode=mode, allowed_classes=list(allowed))
    return Policy(cfg, FakeWhitelist(wl))


FLASH = Device("0951", "1666", "ABC123", {"USB", "DiskDrive"})
KEYBOARD = Device("046D", "C31C", None, {"HIDClass", "Keyboard"})
MOUSE = Device("30FA", "1440", None, {"HIDClass", "Mouse"})
RAW_HID = Device("1209", "0001", None, {"USB", "HIDClass"})


def test_whitelisted_is_info():   # TC-01
    d = policy(wl={FLASH.key}).evaluate(FLASH)
    assert (d.status, d.severity, d.action) == (Status.ALLOWED, Severity.INFO, "LOGGED")


def test_unknown_flash_is_high():   # TC-02
    d = policy().evaluate(FLASH)
    assert (d.status, d.severity, d.action) == (Status.UNKNOWN, Severity.HIGH, "ALERT_PENDING")


@pytest.mark.parametrize("dev", [KEYBOARD, RAW_HID])
def test_unknown_hid_is_critical(dev):   # TC-03
    assert policy().evaluate(dev).severity == Severity.CRITICAL


def test_allowed_class_mouse():
    assert policy().evaluate(MOUSE).status == Status.ALLOWED


def test_mouse_with_keyboard_is_critical():   # BadUSB: sichqoncha + klaviatura
    combo = Device("30FA", "1440", None, {"HIDClass", "Mouse", "Keyboard"})
    assert policy().evaluate(combo).severity == Severity.CRITICAL


@pytest.mark.parametrize("mode,action", [("log_only", "LOGGED"), ("block", "BLOCK_PENDING")])
def test_mode_actions(mode, action):
    assert policy(mode=mode).evaluate(FLASH).action == action


def test_bad_mode():
    with pytest.raises(ValueError):
        policy(mode="oops")
