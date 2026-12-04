import copy

from deviceguard.alerts import Alerter, format_alert
from deviceguard.config import DEFAULTS
from deviceguard.models import Decision, Device, Severity, Status
from deviceguard.storage import Store

FLASH = Device("0951", "1666", "ABC123", {"DiskDrive"}, name="Kingston")
UNKNOWN = Decision(Status.UNKNOWN, Severity.HIGH, "ALERT_PENDING", "whitelistda yo'q")


class FakeChannel:
    name = "telegram"

    def __init__(self, online=True):
        self.online, self.sent = online, []

    def send(self, text, approval=None):
        if not self.online:
            raise OSError("internet yo'q")
        self.sent.append((text, approval))


def make(tmp_path, telegram=None):
    cfg = copy.deepcopy(DEFAULTS)
    cfg["alerts"] = {"telegram": telegram or {}}
    store = Store(str(tmp_path / "dg.db"), str(tmp_path / "logs"))
    return Alerter(cfg, store), store


def test_unconfigured_placeholder_token_means_no_channel(tmp_path):
    a, _ = make(tmp_path, {"enabled": True, "bot_token": "BOT_TOKEN_SHU_YERGA", "chat_id": "1"})
    assert a.channels == []
    assert a.notify({}) == "NO_CHANNEL"


def test_configured_telegram(tmp_path):
    a, _ = make(tmp_path, {"enabled": True, "bot_token": "1:abc", "chat_id": 42})
    assert [c.name for c in a.channels] == ["telegram"]


def test_alert_text(tmp_path):
    _, store = make(tmp_path)
    text = format_alert(store.make_entry(FLASH, UNKNOWN))
    assert "BEGONA QURILMA" in text and "VID 0951, PID 1666, serial ABC123" in text
    assert "whitelist add 0951 1666 ABC123" in text


def test_offline_queue_then_flush(tmp_path):   # TC-06
    a, store = make(tmp_path)
    ch = FakeChannel(online=False)
    a.channels = [ch]
    entry = store.make_entry(FLASH, UNKNOWN)
    assert a.notify(entry) == "ALERT_QUEUED"
    assert a.flush_queue() == 0 and a.queue_size() == 1
    ch.online = True
    assert a.flush_queue() == 1 and a.queue_size() == 0
    text, approval = ch.sent[0]
    assert "kechikkan xabar" in text and approval   # tugmalar navbatdan keyin ham saqlanadi


def test_sent(tmp_path):
    a, store = make(tmp_path)
    a.channels = [FakeChannel()]
    assert a.notify(store.make_entry(FLASH, UNKNOWN)) == "ALERT_SENT"


def test_email_needs_real_password(tmp_path, monkeypatch):
    monkeypatch.delenv("DEVICEGUARD_SMTP_PASSWORD", raising=False)
    em = {"enabled": True, "username": "a@gmail.com", "password": "PAROL", "to": ["a@gmail.com"]}
    cfg = copy.deepcopy(DEFAULTS)
    cfg["alerts"] = {"email": em}
    store = Store(str(tmp_path / "dg.db"), str(tmp_path / "logs"))
    assert Alerter(cfg, store).channels == []
    monkeypatch.setenv("DEVICEGUARD_SMTP_PASSWORD", "abcdabcdabcdabcd")
    assert [c.name for c in Alerter(cfg, store).channels] == ["email"]


def test_email_send(monkeypatch):
    from deviceguard import alerts
    sent = {}

    class FakeSMTP:
        def __init__(self, host, port, timeout):
            sent["host"] = (host, port)

        def __enter__(self):
            return self

        def __exit__(self, *a):
            pass

        def starttls(self, context=None):
            sent["tls"] = True

        def login(self, u, p):
            sent["login"] = (u, p)

        def send_message(self, msg):
            sent["msg"] = msg

    monkeypatch.setattr(alerts.smtplib, "SMTP", FakeSMTP)
    alerts.Email({"username": "a@gmail.com", "password": "pw", "to": "b@gmail.com",
                  "smtp_host": "smtp.gmail.com"}).send("\U0001F6A8 BEGONA QURILMA ANIQLANDI\nbody")
    assert sent["tls"] and sent["login"] == ("a@gmail.com", "pw")
    assert sent["msg"]["Subject"] == "[DeviceGuard] BEGONA QURILMA ANIQLANDI"
    assert sent["msg"]["To"] == "b@gmail.com"
