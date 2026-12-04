import shutil
import sys
import threading

import pytest

from deviceguard import monitor_linux as ml

# sysfs interfeys nomlarida ':' bor - Windows fayl tizimida yaratib bo'lmaydi
pytestmark = pytest.mark.skipif(sys.platform == "win32", reason="Linux sysfs backend")


def make_dev(root, name, vid, pid, serial=None, ifaces=(), product="Dev", dev_class="00"):
    d = root / name
    d.mkdir()
    (d / "idVendor").write_text(vid + "\n")
    (d / "idProduct").write_text(pid + "\n")
    (d / "bDeviceClass").write_text(dev_class + "\n")
    (d / "product").write_text(product + "\n")
    if serial:
        (d / "serial").write_text(serial + "\n")
    for i, (cls, sub, proto) in enumerate(ifaces):
        f = d / f"{name}:1.{i}"
        f.mkdir()
        (f / "bInterfaceClass").write_text(cls)
        (f / "bInterfaceSubClass").write_text(sub)
        (f / "bInterfaceProtocol").write_text(proto)
    return d


def test_classes_mapping(tmp_path):
    make_dev(tmp_path, "1-1", "0951", "1666", "abc123", [("08", "06", "50")], "DataTraveler")
    make_dev(tmp_path, "1-2", "046d", "c31c", None, [("03", "01", "01"), ("03", "00", "00")])
    make_dev(tmp_path, "1-3", "30fa", "1440", None, [("03", "01", "02")])
    make_dev(tmp_path, "usb1", "1d6b", "0002", "0000:05:00.3", dev_class="09")   # root hub
    devs = {d.vid: d for d in ml.snapshot(tmp_path)}
    assert set(devs) == {"0951", "046D", "30FA"}
    assert devs["0951"].classes == {"USB", "DiskDrive"} and devs["0951"].serial == "ABC123"
    assert devs["046D"].classes == {"USB", "Keyboard", "HIDClass"}
    assert devs["30FA"].classes == {"USB", "Mouse"}


def test_watch_connect_disconnect(tmp_path):
    make_dev(tmp_path, "1-1", "30fa", "1440", None, [("03", "01", "02")])
    stop = threading.Event()
    gen = ml.watch(poll=0.05, settle=0.05, stop=stop, root=tmp_path)
    # generator next() da boshlanadi: qurilma boshlang'ich skanerlashdan keyin "ulanadi"
    timer = threading.Timer(0.2, make_dev, (tmp_path, "1-2", "0951", "1666", "ABC", [("08", "06", "50")]))
    timer.start()
    event, dev = next(gen)
    assert event == "DEVICE_CONNECTED" and dev.vid == "0951"
    shutil.rmtree(tmp_path / "1-2")
    event, dev = next(gen)
    assert event == "DEVICE_DISCONNECTED" and dev.vid == "0951"
    stop.set()
