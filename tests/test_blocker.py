from deviceguard.blocker import Blocker, parent_ids
from deviceguard.cli import _should_block
from deviceguard.models import Device

FLASH = Device("0781", "5597", "ABC", {"USB", "DiskDrive"}, name="SanDisk",
               instance_ids=["USB\\VID_0781&PID_5597\\ABC", "USBSTOR\\DISK&VEN_SANDISK&PROD_X\\ABC&0"])
KBD = Device("046D", "C31C", None, {"HIDClass", "Keyboard"},
             instance_ids=["USB\\VID_046D&PID_C31C\\5&2A&0&1", "HID\\VID_046D&PID_C31C&MI_00\\7&1"])


class FakePnp:
    def __init__(self, ok=True):
        self.calls, self.ok = [], ok

    def __call__(self, cmd):
        self.calls.append(cmd)
        return self.ok


def make(tmp_path, ok=True):
    pnp = FakePnp(ok)
    return Blocker(tmp_path / "blocked.json", runner=pnp, platform="win32"), pnp


def test_parent_ids_only_usb_parent():
    assert parent_ids(FLASH) == ["USB\\VID_0781&PID_5597\\ABC"]
    assert parent_ids(KBD) == ["USB\\VID_046D&PID_C31C\\5&2A&0&1"]


def test_block_then_approve_enables(tmp_path):
    b, pnp = make(tmp_path)
    assert b.block(FLASH)
    assert pnp.calls == [["pnputil", "/disable-device", "USB\\VID_0781&PID_5597\\ABC"]]
    assert b.is_blocked(FLASH)
    # monitor qayta ishga tushsa ham holat saqlanadi
    b2, pnp2 = make(tmp_path)
    assert b2.is_blocked(FLASH)
    assert b2.unblock("0781", "5597", "abc")
    assert pnp2.calls == [["pnputil", "/enable-device", "USB\\VID_0781&PID_5597\\ABC"]]
    assert not b2.is_blocked(FLASH)


def test_unblock_while_unplugged_retries_on_reconnect(tmp_path):
    b, pnp = make(tmp_path)
    b.block(FLASH)
    pnp.ok = False                     # qurilma ulanmagan: yoqib bo'lmaydi
    assert not b.unblock("0781", "5597", "ABC")
    assert b.is_blocked(FLASH)
    pnp.ok = True
    b.allow_if_blocked(FLASH)          # whitelistdagi qurilma qayta ulandi
    assert not b.is_blocked(FLASH)


def test_unblock_unknown_is_noop(tmp_path):
    b, pnp = make(tmp_path)
    assert b.unblock("1234", "5678", None)
    assert pnp.calls == []


def test_failed_block_is_reported(tmp_path):
    b, _ = make(tmp_path, ok=False)
    assert not b.block(FLASH)


def test_child_records_after_toggle_are_echo(tmp_path):
    b, _ = make(tmp_path)
    b.block(FLASH)
    disk_only = Device("0000", "0000", "ABC", {"DiskDrive"}, instance_ids=[FLASH.instance_ids[1]])
    assert b.is_echo(disk_only)
    assert not b.is_echo(FLASH)        # ota yozuvi bilan qayta ulanish - haqiqiy hodisa
    b.block(KBD)
    hid_child = Device("046D", "C31C", None, {"Keyboard"}, instance_ids=[KBD.instance_ids[1]])
    assert b.is_echo(hid_child)
    other = Device("0000", "0000", "ZZZ", {"DiskDrive"}, instance_ids=["USBSTOR\\DISK\\ZZZ&0"])
    assert not b.is_echo(other)


def test_linux_sysfs_authorized(tmp_path):
    sysfs = tmp_path / "sys"
    (sysfs / "2-1").mkdir(parents=True)
    (sysfs / "2-1" / "authorized").write_text("1")
    dev = Device("0781", "5597", "ABC", {"DiskDrive"}, instance_ids=["sysfs:2-1"])
    b = Blocker(tmp_path / "blocked.json", platform="linux", sysfs=sysfs)
    assert b.block(dev)
    assert (sysfs / "2-1" / "authorized").read_text() == "0"
    assert b.unblock("0781", "5597", "ABC")
    assert (sysfs / "2-1" / "authorized").read_text() == "1"


def test_should_block_startup_spares_keyboards():
    assert _should_block("DEVICE_CONNECTED", KBD)
    assert _should_block("DEVICE_PRESENT", FLASH)
    assert not _should_block("DEVICE_PRESENT", KBD)
