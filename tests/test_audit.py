import os
import shutil
import time

import pytest

from deviceguard import report
from deviceguard.audit import Auditor
from deviceguard.models import Device
from deviceguard.storage import Store

FLASH = Device("0951", "1666", "ABC123", {"USB", "DiskDrive"}, name="DataTraveler")


def wait_for(fn, timeout=10):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if fn():
            return True
        time.sleep(0.1)
    return False


@pytest.fixture
def env(tmp_path):
    usb, host = tmp_path / "usb", tmp_path / "host"
    usb.mkdir()
    host.mkdir()
    (usb / "eski.txt").write_text("flesh ichidagi eski fayl")
    (host / "maxfiy.docx").write_bytes(b"kompyuterdagi maxfiy hujjat" * 100)
    store = Store(str(tmp_path / "dg.db"), str(tmp_path / "logs"))
    ended = []
    a = Auditor(store, [str(host)], stable_seconds=0.3, on_session_end=ended.append)
    a.start()
    sess = a.begin(FLASH, [str(usb)])
    yield a, store, sess, usb, host, ended
    a.stop()


def actions(store, sess):
    return [(e["action"], os.path.basename(e["path"]), os.path.basename(e["dest_path"] or ""))
            for e in store.file_events(sess.session_id)]


def test_full_session(env):
    a, store, sess, usb, host, ended = env

    (usb / "yangi.txt").write_text("USB'da yaratilgan")                        # USB_CREATED
    assert wait_for(lambda: ("USB_CREATED", "yangi.txt", "") in actions(store, sess))

    shutil.copy(host / "maxfiy.docx", usb / "maxfiy.docx")                     # kompyuter -> USB
    assert wait_for(lambda: ("COPIED_TO_USB", "maxfiy.docx", "maxfiy.docx") in actions(store, sess))

    shutil.copy(usb / "eski.txt", host / "eski.txt")                           # USB -> kompyuter
    assert wait_for(lambda: ("COPIED_TO_HOST", "eski.txt", "eski.txt") in actions(store, sess))

    (usb / "yangi.txt").rename(usb / "boshqa.txt")                             # nomi o'zgardi
    assert wait_for(lambda: ("USB_RENAMED", "yangi.txt", "boshqa.txt") in actions(store, sess))

    (usb / "boshqa.txt").unlink()                                              # o'chirildi
    assert wait_for(lambda: ("USB_DELETED", "boshqa.txt", "") in actions(store, sess))

    copied = next(e for e in store.file_events(sess.session_id) if e["action"] == "COPIED_TO_USB")
    assert copied["sha256"] and copied["size"] == 2700

    summary = a.end(FLASH)
    assert ended and summary["counts"]["COPIED_TO_USB"] == 1
    assert store.sessions()[0]["ended_at"]

    data = report.collect(store, device="0951:1666")
    assert len(data) == 1
    text = report.to_text(data)
    assert "Kompyuter -> USB'ga nusxalandi" in text and "maxfiy.docx" in text
    html = report.to_html(data)
    assert 'class="risky"' in html and "<script" not in html
    tg = report.telegram_summary(summary, store)
    assert "Qurilma sessiyasi tugadi" in tg and "maxfiy.docx" in tg


def test_same_name_different_content_is_not_copy(env):
    a, store, sess, usb, host, _ = env
    (usb / "maxfiy.docx").write_bytes(b"boshqa mazmun!!" * 180)                # hajmi bir xil (2700)
    assert wait_for(lambda: actions(store, sess))
    assert actions(store, sess)[0][0] == "USB_CREATED"


def test_report_html_escapes(tmp_path):
    store = Store(str(tmp_path / "dg.db"), str(tmp_path / "logs"))
    sid = store.session_start(Device("0951", "1666", None, name="<b>x</b>"), ["/m/"])
    store.file_event(sid, "USB_CREATED", "/m/<script>alert(1)</script>.txt")
    html = report.to_html(report.collect(store))
    assert "<script>" not in html and "&lt;script&gt;" in html
