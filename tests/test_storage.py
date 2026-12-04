import json
from datetime import timedelta

from deviceguard.models import Decision, Device, Severity, Status
from deviceguard.storage import Store

UNKNOWN = Decision(Status.UNKNOWN, Severity.HIGH, "ALERT_PENDING", "whitelistda yo'q")
FLASH = Device("0951", "1666", "ABC123", {"DiskDrive"}, name="Kingston")


def make(tmp_path):
    return Store(str(tmp_path / "dg.db"), str(tmp_path / "logs"))


def test_whitelist_crud_and_wildcard_serial(tmp_path):
    s = make(tmp_path)
    assert not s.is_whitelisted(FLASH)
    assert s.whitelist_add("0951", "1666", "abc123")
    assert not s.whitelist_add("0951", "1666", "ABC123")          # takror
    assert s.is_whitelisted(FLASH)
    assert not s.is_whitelisted(Device("0951", "1666", "OTHER"))
    s.whitelist_add("046d", "c31c", None)                          # serialsiz -> istalgani
    assert s.is_whitelisted(Device("046D", "C31C", None))
    assert s.is_whitelisted(Device("046D", "C31C", "X1"))
    wid = s.whitelist_list()[0]["id"]
    assert s.whitelist_remove(wid) and not s.is_whitelisted(FLASH)


def test_record_writes_db_and_log_fields(tmp_path):   # TC-04
    s = make(tmp_path)
    s.record(FLASH, UNKNOWN)
    s.record(FLASH, UNKNOWN, "DEVICE_DISCONNECTED")
    rows = s.events(since=timedelta(hours=1))
    assert [r["event_type"] for r in rows] == ["DEVICE_DISCONNECTED", "DEVICE_CONNECTED"]
    assert s.events(severity="critical") == []
    line = json.loads(s.log_file.read_text().splitlines()[0])
    for k in ("timestamp", "host", "user", "vid", "pid", "serial", "class", "status", "severity", "action"):
        assert line[k], k


def test_log_hash_chain_detects_tampering(tmp_path):
    s = make(tmp_path)
    for _ in range(3):
        s.record(FLASH, UNKNOWN)
    assert s.verify_log() == (True, 3)
    lines = s.log_file.read_text().splitlines()
    lines[1] = lines[1].replace('"HIGH"', '"INFO"')
    s.log_file.write_text("\n".join(lines) + "\n")
    assert s.verify_log() == (False, 2)
    # yangi Store ham zanjirni oxirgi yozuvdan davom ettiradi
    s2 = make(tmp_path)
    assert s2._last_hash() == json.loads(lines[-1])["hash"]
