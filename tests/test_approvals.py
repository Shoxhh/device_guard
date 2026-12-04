import copy

from deviceguard.alerts import Alerter
from deviceguard.approvals import ApprovalBot
from deviceguard.config import DEFAULTS
from deviceguard.models import Decision, Device, Severity, Status
from deviceguard.storage import Store

FLASH = Device("0951", "1666", "ABC123", {"DiskDrive"}, name="Kingston")
UNKNOWN = Decision(Status.UNKNOWN, Severity.HIGH, "ALERT_PENDING", "whitelistda yo'q")
ADMIN = "123456789"


class FakeTelegram:
    name = "telegram"
    chat_id = ADMIN

    def __init__(self):
        self.calls, self.sent, self.docs, self.buttons = [], [], [], []

    def send(self, text, approval=None, buttons=None):
        self.sent.append((text, approval))
        self.buttons.append(buttons)

    def send_document(self, filename, content, caption=""):
        self.docs.append((filename, content))

    def call(self, method, params=None, timeout=10):
        self.calls.append((method, params))
        return {}


def setup(tmp_path):
    store = Store(str(tmp_path / "dg.db"), str(tmp_path / "logs"))
    cfg = copy.deepcopy(DEFAULTS)
    alerter = Alerter(cfg, store)
    tg = FakeTelegram()
    alerter.channels = [tg]
    alerter.notify(store.make_entry(FLASH, UNKNOWN))
    token = tg.sent[0][1]
    return store, ApprovalBot(tg, store), tg, token


def click(data, user=ADMIN):
    return {"update_id": 1, "callback_query": {
        "id": "cb1", "data": data, "from": {"id": int(user), "username": "admin"},
        "message": {"message_id": 5, "chat": {"id": int(user)}, "text": "BEGONA QURILMA"}}}


def test_unknown_alert_has_buttons(tmp_path):
    _, _, _, token = setup(tmp_path)
    assert token and len(f"a:{token}") <= 64


def test_approve_adds_to_whitelist(tmp_path):   # TC-05
    store, bot, tg, token = setup(tmp_path)
    assert "Ruxsat berildi" in bot.handle_update(click(f"a:{token}"))
    assert store.is_whitelisted(FLASH)
    assert store.events()[0]["event_type"] == "ADMIN_APPROVED"
    assert [m for m, _ in tg.calls] == ["answerCallbackQuery", "editMessageText"]
    # ikkinchi bosish hech narsani o'zgartirmaydi
    assert bot.handle_update(click(f"d:{token}")) is None
    assert store.is_whitelisted(FLASH)


def test_deny(tmp_path):
    store, bot, _, token = setup(tmp_path)
    assert "Rad etildi" in bot.handle_update(click(f"d:{token}"))
    assert not store.is_whitelisted(FLASH)
    assert store.events()[0]["event_type"] == "ADMIN_DENIED"


def test_stranger_cannot_approve(tmp_path):
    store, bot, tg, token = setup(tmp_path)
    assert bot.handle_update(click(f"a:{token}", user="111")) is None
    assert not store.is_whitelisted(FLASH)
    assert tg.calls[0][1]["text"] == "Ruxsat yo'q"


def test_bad_token(tmp_path):
    _, bot, _, _ = setup(tmp_path)
    assert bot.handle_update(click("a:nope")) is None
    assert bot.handle_update({"update_id": 2, "message": {"text": "/start"}}) is None


def cmd(text, user=ADMIN):
    return {"update_id": 3, "message": {"text": text, "from": {"id": int(user)}, "chat": {"id": int(user)}}}


def test_devices_and_device_report(tmp_path):
    store, bot, tg, token = setup(tmp_path)
    store.record(FLASH, UNKNOWN)
    assert bot.handle_update(cmd("/devices")) == "devices"
    text, _ = tg.sent[-1]
    assert "Kingston" in text and "0951:1666" in text
    dev_button = tg.buttons[-1][0][0]
    assert dev_button["callback_data"] == "r:1"

    assert bot.handle_update(click("r:1")) == "report"
    report_text = tg.sent[-1][0]
    assert "VID 0951, PID 1666" in report_text and "BEGONA" in report_text
    fname, html = tg.docs[-1]
    assert fname.endswith(".html") and b"Kingston" in html


def test_toggle_audit_from_bot(tmp_path):
    store, bot, tg, token = setup(tmp_path)
    bot.handle_update(click(f"a:{token}"))               # ruxsat
    store.record(FLASH, UNKNOWN)
    assert not store.is_audited(FLASH)
    bot.handle_update(click("r:1"))
    assert tg.buttons[-1][0][0]["callback_data"] == "t:1"
    assert "yoqildi" in bot.handle_update(click("t:1"))
    assert store.is_audited(FLASH)


def test_watch_button_enables_audit(tmp_path):
    store, bot, _, token = setup(tmp_path)
    assert "kuzatiladi" in bot.handle_update(click(f"w:{token}"))
    assert store.is_audited(FLASH)


def test_period_report(tmp_path):
    store, bot, tg, _ = setup(tmp_path)
    store.record(FLASH, UNKNOWN)
    assert bot.handle_update(cmd("/report 7d")) == "period"
    assert "begona: 1" in tg.sent[-1][0]
    assert tg.docs[-1][0] == "deviceguard_hisobot_7d.html"
    assert bot.handle_update(cmd("/report kecha")) is None


def test_stranger_commands_ignored(tmp_path):
    _, bot, tg, _ = setup(tmp_path)
    n = len(tg.sent)
    assert bot.handle_update(cmd("/devices", user="111")) is None
    assert bot.handle_update(click("r:1", user="111")) is None
    assert len(tg.sent) == n and not tg.docs


def test_approve_unblocks_device_in_block_mode(tmp_path):   # TC-08
    store, _, tg, token = setup(tmp_path)
    unblocked = []
    bot = ApprovalBot(tg, store, on_approve=lambda *k: unblocked.append(k) or True)
    assert "Qurilma yoqildi" in bot.handle_update(click(f"a:{token}"))
    assert unblocked == [("0951", "1666", "ABC123")]


def test_deny_keeps_device_blocked(tmp_path):
    store, _, tg, token = setup(tmp_path)
    unblocked = []
    bot = ApprovalBot(tg, store, on_approve=lambda *k: unblocked.append(k) or True)
    bot.handle_update(click(f"d:{token}"))
    assert unblocked == []
