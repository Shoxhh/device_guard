from deviceguard.device_info import group_entities, parse_serial, parse_vid_pid

FLASH = [
    {"DeviceID": r"USB\VID_0951&PID_1666\ABC123", "PNPClass": "USB", "Name": "USB Mass Storage Device",
     "Manufacturer": "Compatible USB storage device"},
    {"DeviceID": r"USBSTOR\DISK&VEN_KINGSTON&PROD_DT&REV_PMAP\ABC123&0", "PNPClass": "DiskDrive",
     "Name": "Kingston DataTraveler USB Device", "Manufacturer": "(Standard disk drives)"},
]
KEYBOARD = [
    {"DeviceID": r"USB\VID_046D&PID_C31C\5&2A1B3C&0&1", "PNPClass": "HIDClass", "Name": "USB Input Device"},
    {"DeviceID": r"HID\VID_046D&PID_C31C&MI_00\7&1F2E&0&0000", "PNPClass": "Keyboard", "Name": "HID Keyboard Device"},
]


def test_parse_vid_pid():
    assert parse_vid_pid(r"USB\VID_0951&PID_1666\ABC123") == ("0951", "1666")
    assert parse_vid_pid(r"hid\vid_046d&pid_c31c&mi_00\7&1") == ("046D", "C31C")
    assert parse_vid_pid(r"USBSTOR\DISK&VEN_X\ABC&0") is None


def test_parse_serial():
    assert parse_serial(r"USB\VID_0951&PID_1666\abc123") == "ABC123"
    assert parse_serial(r"USB\VID_046D&PID_C31C\5&2A1B3C&0&1") is None        # Windows yasagan ID
    assert parse_serial(r"USBSTOR\DISK&VEN_K&PROD_D&REV_1\ABC123&0") == "ABC123"
    assert parse_serial(r"HID\VID_046D&PID_C31C&MI_00\7&1F2E&0&0000") is None


def test_group_flash_merges_usbstor_by_serial():
    (dev,) = group_entities(FLASH)
    assert (dev.vid, dev.pid, dev.serial) == ("0951", "1666", "ABC123")
    assert dev.classes == {"USB", "DiskDrive"}
    assert dev.vendor == "Compatible USB storage device"


def test_group_two_devices_and_ignores_non_usb():
    other = [{"DeviceID": r"PCI\VEN_8086&DEV_1234\3&1", "PNPClass": "System"},
             {"DeviceID": r"USB\ROOT_HUB30\4&2B1C&0&0", "PNPClass": "USB", "Name": "USB Root Hub (USB 3.0)"}]
    devs = group_entities(FLASH + KEYBOARD + other)
    assert sorted(d.vid for d in devs) == ["046D", "0951"]
    kb = next(d for d in devs if d.vid == "046D")
    assert kb.serial is None and kb.classes == {"HIDClass", "Keyboard"}
