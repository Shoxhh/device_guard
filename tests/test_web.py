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
    with pytest.raises(RuntimeError, match="admin_password"):
        WebServer(cfg)
    cfg["server"].update(admin_password=hash_password("parol1234"), agent_key="qisqa")
    with pytest.raises(RuntimeError, match="agent_key"):
        WebServer(cfg)
    cfg["server"]["agent_key"] = "AGENT_KALITI_SHU_YERGA"    # umumiy kalit o'chirilgan: faqat ulanish kodi
    assert WebServer(cfg).agent_key == ""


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


# --- ro'yxatdan o'tish, guruhlar, ulanish kodi, kompyuterning alohida kaliti ---

def _register(cfg, user, password="parol5678"):
    code, res, setc = _req(cfg, "/api/register", {"user": user, "password": password})
    assert code == 200, res
    return setc.split(";")[0]


def _enrolled_agent(cfg, store, tmp_path, cookie, name="pc"):
    """Kod yaratib, umumiy kalitsiz agentni ulaydi."""
    from deviceguard import hub as hub_mod
    _, ov, _ = _req(cfg, "/api/overview", cookie=cookie)
    gid = ov["groups"][0]["id"]
    code, res, _ = _req(cfg, "/api/codes", {"group": gid, "minutes": 60}, cookie=cookie)
    assert code == 200 and len(res["code"]) == 9
    acfg = copy.deepcopy(cfg)
    acfg["general"]["database"] = str(tmp_path / name / "dg.db")
    acfg["web"]["agent_key"] = ""                              # umumiy kalit yo'q
    st = Store(acfg["general"]["database"], str(tmp_path / name / "logs"))
    assert not hub_mod.configured(acfg)
    info = hub_mod.enroll(acfg, res["code"].lower().replace("-", " "))   # kichik harf/bo'shliq ham ishlaydi
    assert hub_mod.configured(acfg) and hub_mod.saved_key(acfg).startswith("dgk_")
    return acfg, st, HubClient(acfg, st), info


def test_public_and_register(env):
    cfg, srv, *_ = env
    assert _req(cfg, "/api/public")[1]["registration"] is True
    assert _req(cfg, "/api/register", {"user": "admin", "password": "parol5678"})[0] == 400   # bosh admin nomi
    assert _req(cfg, "/api/register", {"user": "ali", "password": "123"})[0] == 400
    assert _req(cfg, "/api/register", {"user": "ali", "password": "parol5678"},
                headers={"X-DeviceGuard": "0"})[0] == 403
    cookie = _register(cfg, "ali")
    assert _req(cfg, "/api/register", {"user": "ALI", "password": "parol5678"})[0] == 400       # band
    _, ov, _ = _req(cfg, "/api/overview", cookie=cookie)
    assert ov["admin"] == "ali" and ov["role"] == "admin"
    assert [g["name"] for g in ov["groups"]] == ["Asosiy guruh"]
    assert _req(cfg, "/api/login", {"user": "ali", "password": "parol5678"})[0] == 200
    assert _req(cfg, "/api/admins", cookie=cookie)[0] == 403          # faqat bosh admin
    srv.registration = False
    assert _req(cfg, "/api/register", {"user": "vali", "password": "parol5678"})[0] == 403


def test_enroll_code_gives_per_computer_key(env, tmp_path):
    cfg, srv, store, agent, _ = env
    owner = _login(cfg)
    ali = _register(cfg, "ali")
    acfg, st, client, info = _enrolled_agent(cfg, store, tmp_path, ali)
    assert info["group"] == "Asosiy guruh"
    client.sync_once()
    # ali faqat o'z kompyuterini ko'radi, eski umumiy kalitli agentni ko'rmaydi
    agent.sync_once()
    _, ov, _ = _req(cfg, "/api/overview", cookie=ali)
    assert [a["id"] for a in ov["agents"]] == [client.id]
    assert ov["agents"][0]["group_name"] == "Asosiy guruh" and "key_hash" not in ov["agents"][0]
    _, ov, _ = _req(cfg, "/api/overview", cookie=owner)
    assert {a["id"] for a in ov["agents"]} == {client.id, agent.id}      # bosh admin hammasini
    # boshqa adminning kompyuteri: ko'rinmaydi va boshqarib bo'lmaydi
    assert _req(cfg, f"/api/computer?id={agent.id}", cookie=ali)[0] == 404
    assert _req(cfg, "/api/forget", {"agent": agent.id}, cookie=ali)[0] == 404

    # kalit boshqa kompyuter nomidan ishlatilsa rad etiladi
    stolen = HubClient(cfg, store)
    stolen.key = client.key
    with pytest.raises(RuntimeError, match="403"):
        stolen.sync_once()
    # noto'g'ri kod
    from deviceguard import hub as hub_mod
    with pytest.raises(RuntimeError, match="noto'g'ri"):
        hub_mod.enroll(acfg, "AAAA-BBBB")
    # paneldan o'chirilsa kalit darhol ishlamay qoladi
    assert _req(cfg, "/api/forget", {"agent": client.id}, cookie=ali)[0] == 200
    with pytest.raises(RuntimeError, match="401"):
        client.sync_once()


def test_expired_and_revoked_codes(env, tmp_path):
    cfg, srv, store, *_ = env
    from deviceguard import hub as hub_mod
    owner = _login(cfg)
    _, ov, _ = _req(cfg, "/api/overview", cookie=owner)
    gid = ov["groups"][0]["id"]
    _, res, _ = _req(cfg, "/api/codes", {"group": gid, "minutes": 15}, cookie=owner)
    acfg = copy.deepcopy(cfg)
    acfg["general"]["database"] = str(tmp_path / "x" / "dg.db")
    _, g, _ = _req(cfg, "/api/groups", cookie=owner)
    assert g["groups"][0]["codes"][0]["code"] == res["code"]
    assert _req(cfg, "/api/codes/revoke", {"code": res["code"]}, cookie=owner)[1]["ok"]
    with pytest.raises(RuntimeError):
        hub_mod.enroll(acfg, res["code"])
    _, res, _ = _req(cfg, "/api/codes", {"group": gid, "minutes": 15}, cookie=owner)
    srv.hub.db.execute("UPDATE enroll_codes SET expires='2000-01-01T00:00:00+00:00'")
    srv.hub.db.commit()
    with pytest.raises(RuntimeError, match="muddati"):
        hub_mod.enroll(acfg, res["code"])
    assert _req(cfg, "/api/codes", {"group": gid, "minutes": 7}, cookie=owner)[0] == 400


def test_groups_and_move(env, tmp_path):
    cfg, srv, store, *_ = env
    ali = _register(cfg, "ali")
    vali = _register(cfg, "vali")
    acfg, st, client, _ = _enrolled_agent(cfg, store, tmp_path, ali)
    code, res, _ = _req(cfg, "/api/groups", {"name": "  Buxgalteriya  "}, cookie=ali)
    assert code == 200
    new = res["id"]
    assert _req(cfg, "/api/move", {"agent": client.id, "group": new}, cookie=ali)[0] == 200
    _, ov, _ = _req(cfg, "/api/overview", cookie=ali)
    assert ov["agents"][0]["group_name"] == "Buxgalteriya"
    # vali alining guruhi va kompyuteriga tega olmaydi
    assert _req(cfg, "/api/codes", {"group": new, "minutes": 60}, cookie=vali)[0] == 404
    assert _req(cfg, "/api/move", {"agent": client.id, "group": new}, cookie=vali)[0] == 404
    assert _req(cfg, "/api/groups/delete", {"id": new}, cookie=vali)[0] == 404
    # kompyuteri bor guruhni o'chirib bo'lmaydi
    assert _req(cfg, "/api/groups/delete", {"id": new}, cookie=ali)[0] == 400
    assert _req(cfg, "/api/groups/rename", {"id": new, "name": "Kassa"}, cookie=ali)[0] == 200
    _, g, _ = _req(cfg, "/api/groups", cookie=ali)
    assert sorted(x["name"] for x in g["groups"]) == ["Asosiy guruh", "Kassa"]


def test_owner_manages_admins(env):
    cfg, srv, *_ = env
    owner = _login(cfg)
    ali = _register(cfg, "ali")
    _, res, _ = _req(cfg, "/api/admins", cookie=owner)
    [a] = res["admins"]
    assert a["username"] == "ali" and a["disabled"] == 0
    # bloklash: sessiyasi yopiladi, kira olmaydi
    assert _req(cfg, "/api/admins/update", {"id": a["id"], "disabled": True}, cookie=owner)[0] == 200
    assert _req(cfg, "/api/overview", cookie=ali)[0] == 401
    assert _req(cfg, "/api/login", {"user": "ali", "password": "parol5678"})[0] == 403
    # parolini tiklash va blokdan chiqarish
    assert _req(cfg, "/api/admins/update", {"id": a["id"], "disabled": False, "password": "yangiParol9"},
                cookie=owner)[0] == 200
    assert _req(cfg, "/api/login", {"user": "ali", "password": "parol5678"})[0] == 401
    ali = _login_as(cfg, "ali", "yangiParol9")
    # o'z parolini almashtirish
    assert _req(cfg, "/api/account", {"current": "yangiParol9", "user": "ali2", "password": "boshqaParol1"},
                cookie=ali)[0] == 200
    assert _req(cfg, "/api/login", {"user": "ali2", "password": "boshqaParol1"})[0] == 200
    # bosh admin nomini olish mumkin emas
    ali = _login_as(cfg, "ali2", "boshqaParol1")
    assert _req(cfg, "/api/account", {"current": "boshqaParol1", "user": "admin", "password": ""},
                cookie=ali)[0] == 400


def _login_as(cfg, user, password):
    code, _, cookie = _req(cfg, "/api/login", {"user": user, "password": password})
    assert code == 200
    return cookie.split(";")[0]


def test_check_code_does_not_consume(env):
    cfg, srv, *_ = env
    owner = _login(cfg)
    _, ov, _ = _req(cfg, "/api/overview", cookie=owner)
    _, res, _ = _req(cfg, "/api/codes", {"group": ov["groups"][0]["id"], "minutes": 60}, cookie=owner)
    code, r, _ = _req(cfg, "/api/agent/check", {"code": res["code"]}, headers={"X-DeviceGuard": ""})
    assert code == 200 and r["group"] == "Asosiy guruh"
    assert '"group": "Asosiy guruh"' in json.dumps(r, ensure_ascii=False)   # o'rnatuvchi shu ko'rinishni o'qiydi
    assert _req(cfg, "/api/agent/check", {"code": "ZZZZ-ZZZZ"})[0] == 403
    _, g, _ = _req(cfg, "/api/groups", cookie=owner)
    assert g["groups"][0]["codes"][0]["uses"] == 0


# --- Telegram: raqamni tasdiqlash va parolni tiklash (Telegram API soxta) ---

@pytest.fixture
def tg(env):
    from deviceguard.tgauth import TelegramAuth
    cfg, srv, *_ = env
    bot = TelegramAuth("123:abc", srv.hub)
    bot.username = "dg_test_bot"
    bot.sent = []
    bot.async_send = False
    bot.send = lambda chat, text, **kw: bot.sent.append((str(chat), text))
    srv.tg = bot
    return bot


def _code(bot):
    import re
    return re.search(r"kodi: (\d{6})", bot.sent[-1][1]).group(1)


def _tg_verify_phone(cfg, bot, chat=111, phone="+998 90 123-45-67", purpose="register", cookie=None):
    code, res, _ = _req(cfg, "/api/tg/start", {"purpose": purpose}, cookie=cookie)
    assert code == 200 and res["url"] == f"https://t.me/dg_test_bot?start={res['token']}"
    token = res["token"]
    bot.handle({"message": {"chat": {"id": chat, "type": "private"}, "from": {"id": chat}, "text": "/start " + token}})
    assert _req(cfg, f"/api/tg/status?token={token}")[1]["state"] == "waiting"
    bot.handle({"message": {"chat": {"id": chat, "type": "private"}, "from": {"id": chat},
                            "contact": {"phone_number": phone, "user_id": chat}}})
    st = _req(cfg, f"/api/tg/status?token={token}")[1]
    assert st["state"] == "code_sent" and st["phone"].startswith("+998")
    assert _req(cfg, "/api/tg/verify", {"token": token, "code": _code(bot)})[0] == 200
    return token


def test_register_requires_telegram_and_reset_password(env, tg):
    cfg, srv, *_ = env
    assert _req(cfg, "/api/public")[1]["telegram"] is True
    assert _req(cfg, "/api/register", {"user": "ali", "password": "parol5678"})[0] == 403     # tokensiz
    token = _tg_verify_phone(cfg, tg)
    code, res, _ = _req(cfg, "/api/register", {"user": "ali", "password": "parol5678", "tg_token": token})
    assert code == 200
    assert _req(cfg, "/api/register", {"user": "ali2", "password": "parol5678", "tg_token": token})[0] == 404
    # o'sha raqam bilan ikkinchi hisob bo'lmaydi
    _, res, _ = _req(cfg, "/api/tg/start", {"purpose": "register"})
    tg.handle({"message": {"chat": {"id": 222, "type": "private"}, "from": {"id": 222}, "text": "/start " + res["token"]}})
    tg.handle({"message": {"chat": {"id": 222, "type": "private"}, "from": {"id": 222},
                           "contact": {"phone_number": "998901234567", "user_id": 222}}})
    assert "boshqa hisobga" in tg.sent[-1][1]

    # parolni unutdim: kod raqamga bog'langan chatga boradi, login ham aytiladi
    n = len(tg.sent)
    _, res, _ = _req(cfg, "/api/tg/forgot", {"phone": "+998901234567"})
    assert len(tg.sent) == n + 1 and tg.sent[-1][0] == "111" and "Loginingiz: ali" in tg.sent[-1][1]
    token = res["token"]
    assert _req(cfg, "/api/tg/reset", {"token": token, "user": "ali", "password": "yangiParol9"})[0] == 403
    assert _req(cfg, "/api/tg/verify", {"token": token, "code": "000000"})[0] == 403
    assert _req(cfg, "/api/tg/verify", {"token": token, "code": _code(tg)})[0] == 200
    code, res, _ = _req(cfg, "/api/tg/reset", {"token": token, "user": "alijon", "password": "yangiParol9"})
    assert code == 200 and res["user"] == "alijon"
    assert _req(cfg, "/api/login", {"user": "alijon", "password": "yangiParol9"})[0] == 200
    assert _req(cfg, "/api/login", {"user": "ali", "password": "parol5678"})[0] == 401
    assert _req(cfg, "/api/tg/reset", {"token": token, "user": "x1", "password": "yangiParol9"})[0] == 404  # bir martalik

    # ro'yxatda yo'q raqam: javob bir xil, lekin hech narsa yuborilmaydi
    n = len(tg.sent)
    code, res, _ = _req(cfg, "/api/tg/forgot", {"phone": "+998 99 000 00 00"})
    assert code == 200 and "token" in res and len(tg.sent) == n


def test_otp_attempts_and_foreign_contact(env, tg):
    cfg, *_ = env
    _, res, _ = _req(cfg, "/api/tg/start", {"purpose": "register"})
    token = res["token"]
    tg.handle({"message": {"chat": {"id": 5, "type": "private"}, "from": {"id": 5}, "text": "/start " + token}})
    # boshqa odamning kontaktini yuborish rad etiladi
    tg.handle({"message": {"chat": {"id": 5, "type": "private"}, "from": {"id": 5},
                           "contact": {"phone_number": "+998911111111", "user_id": 999}}})
    assert "o'zingizning" in tg.sent[-1][1]
    tg.handle({"message": {"chat": {"id": 5, "type": "private"}, "from": {"id": 5},
                           "contact": {"phone_number": "+998911111111", "user_id": 5}}})
    real = _code(tg)
    wrong = "111111" if real != "111111" else "222222"
    for left in (4, 3, 2, 1):
        code, res, _ = _req(cfg, "/api/tg/verify", {"token": token, "code": wrong})
        assert code == 403 and str(left) in res["error"]
    assert _req(cfg, "/api/tg/verify", {"token": token, "code": wrong})[0] == 403
    assert _req(cfg, "/api/tg/verify", {"token": token, "code": real})[0] == 404   # bekor bo'ldi
    # qayta yuborish 60 soniyadan oldin mumkin emas
    _, res, _ = _req(cfg, "/api/tg/start", {"purpose": "register"})
    tg.handle({"message": {"chat": {"id": 6, "type": "private"}, "from": {"id": 6}, "text": "/start " + res["token"]}})
    tg.handle({"message": {"chat": {"id": 6, "type": "private"}, "from": {"id": 6},
                           "contact": {"phone_number": "+998922222222", "user_id": 6}}})
    code, r, _ = _req(cfg, "/api/tg/resend", {"token": res["token"]})
    assert code == 400 and "soniya" in r["error"]


def test_owner_links_telegram_and_resets(env, tg):
    cfg, srv, *_ = env
    owner = _login(cfg)
    assert _req(cfg, "/api/tg/start", {"purpose": "link"})[0] == 401
    token = _tg_verify_phone(cfg, tg, chat=777, phone="+998933333333", purpose="link", cookie=owner)
    code, res, _ = _req(cfg, "/api/tg/link", {"token": token}, cookie=owner)
    assert code == 200 and res["phone"].endswith("333")
    assert _req(cfg, "/api/me", cookie=owner)[1]["phone"].endswith("333")
    _, res, _ = _req(cfg, "/api/tg/forgot", {"phone": "998933333333"})
    assert tg.sent[-1][0] == "777" and "Loginingiz: admin" in tg.sent[-1][1]
    assert _req(cfg, "/api/tg/verify", {"token": res["token"], "code": _code(tg)})[0] == 200
    assert _req(cfg, "/api/tg/reset", {"token": res["token"], "user": "boss", "password": "yangiParol1"})[0] == 200
    assert _req(cfg, "/api/login", {"user": "boss", "password": "yangiParol1"})[0] == 200
    assert WebServer(cfg).admin_user == "boss"


def test_forgot_is_rate_limited(env, tg):
    cfg, *_ = env
    for _ in range(10):
        _req(cfg, "/api/tg/forgot", {"phone": "+998900000001"})
    assert _req(cfg, "/api/tg/forgot", {"phone": "+998900000001"})[0] == 429


def _raw(cfg, path, cookie=None):
    """Yo'naltirishga ergashmaydigan GET: (status, headers, body)."""
    import http.client
    c = http.client.HTTPConnection("127.0.0.1", cfg["server"]["port"], timeout=5)
    c.request("GET", path, headers={"Cookie": cookie} if cookie else {})
    r = c.getresponse()
    return r.status, dict(r.getheaders()), r.read()


def test_download_setup_with_code_in_file_name(env, tmp_path):
    cfg, srv, *_ = env
    owner = _login(cfg)
    # papkada fayl yo'q: GitHub relizlariga yo'naltiriladi
    status, headers, _ = _raw(cfg, "/download/windows")
    assert status == 302 and headers["Location"] == srv.download_url
    assert _req(cfg, "/api/public")[1]["download"] == "external"
    srv.downloads.mkdir(parents=True, exist_ok=True)
    (srv.downloads / "DeviceGuard-Setup-0.4.0.exe").write_bytes(b"MZ" + b"x" * 1000)
    assert _req(cfg, "/api/public")[1]["download"] == "local"
    _, g, _ = _req(cfg, "/api/groups", cookie=owner)
    gid = g["groups"][0]["id"]
    _, res, _ = _req(cfg, "/api/codes", {"group": gid, "minutes": 15}, cookie=owner)
    status, headers, body = _raw(cfg, "/download/windows?code=" + res["code"].lower())
    assert status == 200 and body.startswith(b"MZ") and len(body) == 1002
    assert f'DeviceGuard-Setup-0.4.0_{res["code"]}.exe' in headers["Content-Disposition"]
    status, headers, _ = _raw(cfg, "/download/windows")         # kodsiz ham beriladi
    assert status == 200 and 'filename="DeviceGuard-Setup-0.4.0.exe"' in headers["Content-Disposition"]
    status, _, body = _raw(cfg, "/download/windows?code=ZZZZ-ZZZZ")
    assert status == 403 and "noto'g'ri".encode() in body


def test_download_linux_and_empty_files_ignored(env):
    cfg, srv, *_ = env
    srv.downloads.mkdir(parents=True, exist_ok=True)
    (srv.downloads / "DeviceGuard-Setup-0.4.0.exe").write_bytes(b"")          # chala yuklangan fayl
    assert _raw(cfg, "/download/windows")[0] == 302
    status, headers, _ = _raw(cfg, "/download/linux")
    assert status == 302 and _req(cfg, "/api/public")[1]["download_linux"] == "external"
    (srv.downloads / "deviceguard-0.4.0-linux.tar.gz").write_bytes(b"\x1f\x8b" + b"z" * 100)
    status, headers, body = _raw(cfg, "/download/linux")
    assert status == 200 and body.startswith(b"\x1f\x8b")
    assert 'filename="deviceguard-0.4.0-linux.tar.gz"' in headers["Content-Disposition"]


def test_enrolled_key_is_private(env, tmp_path):
    import os
    import stat
    from deviceguard import hub as hub_mod
    cfg, srv, store, *_ = env
    owner = _login(cfg)
    gid = _req(cfg, "/api/groups", cookie=owner)[1]["groups"][0]["id"]
    code = _req(cfg, "/api/codes", {"group": gid, "minutes": 15}, cookie=owner)[1]["code"]
    acfg = copy.deepcopy(cfg)
    acfg["general"]["database"] = str(tmp_path / "k" / "dg.db")
    hub_mod.enroll(acfg, code)
    mode = stat.S_IMODE(os.stat(hub_mod.key_path(acfg)).st_mode)
    if os.name == "posix":
        assert mode == 0o600


def test_report_audit_and_csv(env):
    cfg, srv, store, agent, _ = env
    token = _alert(store)
    agent.sync_once()
    owner = _login(cfg)
    assert _req(cfg, "/api/decide", {"agent": agent.id, "token": token, "kind": "d"}, cookie=owner)[0] == 200
    _req(cfg, "/api/login", {"user": "admin", "password": "xato"})           # muvaffaqiyatsiz urinish ham yoziladi

    code, rep, _ = _req(cfg, "/api/report", cookie=owner)
    assert code == 200
    assert rep["totals"]["computers"] == 1 and rep["totals"]["unknown"] >= 1
    assert rep["devices"][0]["vid"] == "0951"
    actions = [a["action"] for a in rep["audit"]]
    assert {"login", "decide_d", "login_failed"} <= set(actions)
    d = next(a for a in rep["audit"] if a["action"] == "decide_d")
    assert d["admin"] == "admin" and d["target"] == store.host and "0951:1666" in d["detail"]

    # sana oralig'i: kelajakdagi davrda hech narsa yo'q
    code, rep2, _ = _req(cfg, "/api/report?from=2099-01-01&to=2099-01-02", cookie=owner)
    assert code == 200 and rep2["totals"]["events"] == 0 and rep2["audit"] == []
    assert _req(cfg, "/api/report?from=ertaga", cookie=owner)[0] == 400

    status, headers, body = _raw(cfg, "/api/report.csv?kind=events", owner)
    assert status == 200 and headers["Content-Type"].startswith("text/csv")
    assert "attachment" in headers["Content-Disposition"]
    text = body.decode("utf-8")
    assert text.startswith("\ufeffVaqt;Kompyuter") and "Kingston" in text and "begona" in text
    status, _, body = _raw(cfg, "/api/report.csv?kind=audit", owner)
    assert status == 200 and "Qurilmani rad etdi" in body.decode()
    assert _raw(cfg, "/api/report.csv?kind=xyz", owner)[0] == 400
    assert _raw(cfg, "/api/report.csv?kind=events")[0] == 401                 # kirishsiz yo'q


def test_csv_formula_injection_escaped():
    from deviceguard.server import to_csv
    text = to_csv("files", [{"path": "=HYPERLINK(\"http://x\")", "name": "+cmd", "size": 5}]).decode()
    assert "'=HYPERLINK" in text and "'+cmd" in text and ";5;" in text


def test_file_activity_reaches_report(env):
    cfg, srv, store, agent, _ = env
    sid = store.session_start(FLASH, ["E:\\"])
    store.file_event(sid, "COPIED_TO_USB", "C:\\docs\\maosh.xlsx", "E:\\maosh.xlsx", 1234, "ab" * 32)
    store.file_event(sid, "USB_DELETED", "E:\\eski.txt")
    agent.sync_once()
    agent.sync_once()                                   # qayta yuborilsa ham takrorlanmaydi
    owner = _login(cfg)
    _, rep, _ = _req(cfg, "/api/report", cookie=owner)
    files = rep["files"]
    assert len(files) == 2 and rep["totals"]["to_usb"] == 1
    f = next(x for x in files if x["action"] == "COPIED_TO_USB")
    assert f["path"].endswith("maosh.xlsx") and f["size"] == 1234 and f["vid"] == "0951" and f["host"] == store.host
    status, _, body = _raw(cfg, "/api/report.csv?kind=files", owner)
    assert status == 200 and "Kompyuterdan fleshkaga nusxalandi" in body.decode()
    # boshqa admin bu kompyuterni (va uning fayllarini) ko'rmaydi
    other = _register(cfg, "ikkinchi")
    _, rep_o, _ = _req(cfg, "/api/report", cookie=other)
    assert rep_o["files"] == [] and rep_o["computers"] == []
    assert not any(a["admin"] == "admin" for a in rep_o["audit"])
