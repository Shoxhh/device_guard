"""Veb-panel: agent <-> server oqimi (haqiqiy HTTP, localhost)."""
import copy
import json
import socket
import threading
import urllib.error
import urllib.request

import pytest

from deviceguard.alerts import new_approval
from deviceguard.config import DEFAULTS
from deviceguard.hub import HubClient
from deviceguard.models import Decision, Device, Severity, Status
from deviceguard.server import WebServer, check_password, hash_password
from deviceguard.storage import Store

FLASH = Device("0951", "1666", "ABC123", {"DiskDrive"}, name="Kingston")
UNKNOWN = Decision(Status.UNKNOWN, Severity.HIGH, "ALERT_PENDING", "whitelistda yo'q")
KEY = "k" * 32


def _port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
def env(tmp_path):
    cfg = copy.deepcopy(DEFAULTS)
    port = _port()
    cfg["server"].update(host="127.0.0.1", port=port, database=str(tmp_path / "server.db"),
                         agent_key=KEY, admin_password=hash_password("parol1234"))
    cfg["general"]["database"] = str(tmp_path / "agent" / "dg.db")
    cfg["web"].update(enabled=True, url=f"http://127.0.0.1:{port}", agent_key=KEY)
    srv = WebServer(cfg)
    stop = threading.Event()
    threading.Thread(target=srv.serve, args=(stop,), daemon=True).start()
    store = Store(cfg["general"]["database"], str(tmp_path / "logs"))
    unblocked = []
    agent = HubClient(cfg, store, on_approve=lambda *a: unblocked.append(a) or True)
    for _ in range(50):          # server tayyor bo'lguncha
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=1)
            break
        except OSError:
            threading.Event().wait(0.05)
    yield cfg, srv, store, agent, unblocked
    stop.set()


def _req(cfg, path, body=None, cookie=None, headers=None):
    url = f"http://127.0.0.1:{cfg['server']['port']}{path}"
    h = {"Content-Type": "application/json", "X-DeviceGuard": "1", **(headers or {})}
    if cookie:
        h["Cookie"] = cookie
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=h)
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            return r.status, json.load(r), r.headers.get("Set-Cookie")
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc), None


def _login(cfg):
    code, _, cookie = _req(cfg, "/api/login", {"user": "admin", "password": "parol1234"})
    assert code == 200
    return cookie.split(";")[0]


def _alert(store):
    entry = store.make_entry(FLASH, UNKNOWN)
    entry["approval"] = new_approval(store, entry)
    store.record(FLASH, UNKNOWN, "DEVICE_CONNECTED", entry)
    return entry["approval"]


def test_password_hash():
    h = hash_password("salom12345")
    assert check_password("salom12345", h) and not check_password("boshqa", h)
    assert check_password("ochiq", "ochiq")


def test_api_requires_login(env):
    cfg, *_ = env
    assert _req(cfg, "/api/overview")[0] == 401
    assert _req(cfg, "/api/login", {"user": "admin", "password": "xato"})[0] == 401


def test_bad_agent_key_rejected(env):
    cfg, _, _, agent, _ = env
    agent.key = "noto'g'ri"
    with pytest.raises(RuntimeError, match="401"):
        agent.sync_once()


def test_agent_appears_and_approval_flow(env):
    cfg, srv, store, agent, unblocked = env
    token = _alert(store)
    assert agent.pending() == 1
    agent.sync_once()
    assert agent.pending() == 0

    cookie = _login(cfg)
    _, ov, _ = _req(cfg, "/api/overview", cookie=cookie)
    assert ov["stats"]["computers"] == 1 and ov["stats"]["online"] == 1
    assert ov["agents"][0]["host"] == store.host
    [p] = ov["pending"]
    assert p["token"] == token and p["vid"] == "0951"
    assert len(ov["hourly"]) == 24                       # dashboard grafigi: oxirgi 24 soat
    assert ov["hourly"][-1]["events"] >= 1 and ov["hourly"][-1]["unknown"] >= 1
    assert sum(x["events"] for x in ov["hourly"]) == ov["stats"]["events_24h"]

    code, res, _ = _req(cfg, "/api/decide", {"agent": agent.id, "token": token, "kind": "w"}, cookie=cookie)
    assert code == 200 and res["state"] == "sent"

    agent.sync_once()                       # buyruqni oladi va bajaradi
    assert store.is_whitelisted(FLASH) and store.is_audited(FLASH)
    assert unblocked == [("0951", "1666", "ABC123")]
    agent.sync_once()                       # ADMIN_APPROVED hodisasi + ack serverga
    _, ov, _ = _req(cfg, "/api/overview", cookie=cookie)
    assert ov["pending"] == []
    assert ov["events"][0]["event"] == "ADMIN_APPROVED"
    row = srv.hub.db.execute("SELECT state, decided_by FROM approvals").fetchone()
    assert row["state"] == "APPROVED_AUDIT" and row["decided_by"] == "web:admin"
    assert srv.hub.db.execute("SELECT COUNT(*) FROM commands WHERE done_at IS NULL").fetchone()[0] == 0

    _, comp, _ = _req(cfg, f"/api/computer?id={agent.id}", cookie=cookie)
    assert comp["devices"][0]["status"] == "ALLOWED"


def test_deny_and_already_decided_elsewhere(env):
    cfg, srv, store, agent, _ = env
    token = _alert(store)
    agent.sync_once()
    cookie = _login(cfg)
    # Telegramda allaqachon hal qilingan (kompyuterda), panel buyrug'i esa keyin yetadi
    srv.hub.decide(agent.id, token, "d", "admin")
    store.db.execute("UPDATE approvals SET decision='APPROVED' WHERE token=?", (token,))
    store.db.commit()
    agent.sync_once()
    agent.sync_once()
    assert not store.is_whitelisted(FLASH)
    row = srv.hub.db.execute("SELECT state, note FROM approvals").fetchone()
    assert row["state"] == "CLOSED" and "Allaqachon" in row["note"]
    _, ov, _ = _req(cfg, "/api/overview", cookie=cookie)
    assert ov["pending"] == []


def test_events_not_duplicated_on_resend(env):
    cfg, srv, store, agent, _ = env
    _alert(store)
    rows = store.db.execute("SELECT payload FROM hub_outbox").fetchall()
    agent.sync_once()
    for r in rows:   # javob yo'qolgan deb faraz qilamiz: xuddi shu hodisalar qayta yuboriladi
        store.db.execute("INSERT INTO hub_outbox (payload) VALUES (?)", (r["payload"],))
    store.db.commit()
    agent.sync_once()
    assert srv.hub.db.execute("SELECT COUNT(*) FROM events").fetchone()[0] == 1


def test_csrf_header_required(env):
    cfg, *_ = env
    cookie = _login(cfg)
    code, _, _ = _req(cfg, "/api/forget", {"agent": "x"}, cookie=cookie, headers={"X-DeviceGuard": "0"})
    assert code == 403


def test_server_refuses_placeholder_secrets(tmp_path):
    cfg = copy.deepcopy(DEFAULTS)
    cfg["server"]["database"] = str(tmp_path / "s.db")
    with pytest.raises(RuntimeError, match="agent_key"):
        WebServer(cfg)


def test_change_login_and_password(env):
    cfg, srv, *_ = env
    cookie = _login(cfg)
    other = _login(cfg)                                    # boshqa brauzer
    # joriy parol noto'g'ri
    code, res, _ = _req(cfg, "/api/account", {"current": "xato", "user": "shox", "password": "yangiParol1"},
                        cookie=cookie)
    assert code == 403
    # yangi parol juda qisqa
    code, _, _ = _req(cfg, "/api/account", {"current": "parol1234", "user": "shox", "password": "123"},
                      cookie=cookie)
    assert code == 400
    code, _, _ = _req(cfg, "/api/account", {"current": "parol1234", "user": "a b", "password": "yangiParol1"},
                      cookie=cookie)
    assert code == 400
    # CSRF sarlavhasisiz rad etiladi
    code, _, _ = _req(cfg, "/api/account", {"current": "parol1234", "user": "shox", "password": "yangiParol1"},
                      cookie=cookie, headers={"X-DeviceGuard": "0"})
    assert code == 403

    code, res, setc = _req(cfg, "/api/account", {"current": "parol1234", "user": "shox", "password": "yangiParol1"},
                           cookie=cookie)
    assert code == 200 and res["user"] == "shox"
    new_cookie = setc.split(";")[0]
    _, ov, _ = _req(cfg, "/api/overview", cookie=new_cookie)
    assert ov["admin"] == "shox"
    assert _req(cfg, "/api/overview", cookie=cookie)[0] == 401      # eski sessiyalar yopildi
    assert _req(cfg, "/api/overview", cookie=other)[0] == 401
    assert _req(cfg, "/api/login", {"user": "admin", "password": "parol1234"})[0] == 401
    assert _req(cfg, "/api/login", {"user": "shox", "password": "parol1234"})[0] == 401
    assert _req(cfg, "/api/login", {"user": "shox", "password": "yangiParol1"})[0] == 200

    # faqat loginni almashtirish (parol bo'sh): parol o'zgarmaydi
    code, _, setc = _req(cfg, "/api/account", {"current": "yangiParol1", "user": "boss", "password": ""},
                         cookie=new_cookie)
    assert code == 200
    assert _req(cfg, "/api/login", {"user": "boss", "password": "yangiParol1"})[0] == 200

    # server qayta ishga tushganda ham saqlanadi (bazada), config.yaml dagisidan ustun
    again = WebServer(cfg)
    assert again.admin_user == "boss" and check_password("yangiParol1", again.admin_password)
    # --reset-admin: config.yaml dagisiga qaytish
    assert srv.hub.reset_admin()
    again = WebServer(cfg)
    assert again.admin_user == "admin" and check_password("parol1234", again.admin_password)


def test_change_password_wrong_current_is_rate_limited(env):
    cfg, *_ = env
    cookie = _login(cfg)
    for _ in range(10):
        _req(cfg, "/api/account", {"current": "xato", "user": "admin", "password": "yangiParol1"}, cookie=cookie)
    code, _, _ = _req(cfg, "/api/account", {"current": "parol1234", "user": "admin", "password": "yangiParol1"},
                      cookie=cookie)
    assert code == 429
