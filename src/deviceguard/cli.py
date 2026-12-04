"""deviceguard buyruqlar qatori interfeysi."""
from __future__ import annotations

import argparse
import logging
import re
import sqlite3
import sys
from datetime import timedelta

import threading
import time

from . import __version__, config, monitor, report
from . import hub as hub_mod
from .alerts import Alerter, Telegram, new_approval
from .approvals import ApprovalBot
from .blocker import Blocker
from .mounts import find_mounts
from .models import Severity
from .policy import Policy
from .storage import Store
from .storage import current_user as store_user

log = logging.getLogger("deviceguard")
LOG_LEVELS = {Severity.INFO: logging.INFO, Severity.HIGH: logging.WARNING,
              Severity.CRITICAL: logging.CRITICAL}


def _store(cfg: dict) -> Store:
    return Store(cfg["general"]["database"], cfg["general"]["log_path"])


def _blocker(cfg: dict) -> Blocker | None:
    """Faqat block rejimida; holat fayli baza yonida (ProgramData, faqat SYSTEM/Admin)."""
    if cfg["policy"].get("mode") != "block":
        return None
    from pathlib import Path
    return Blocker(Path(cfg["general"]["database"]).parent / "blocked.json")


def _duration(text: str) -> timedelta:
    m = re.fullmatch(r"(\d+)([mhd])", text)
    if not m:
        raise argparse.ArgumentTypeError("format: 30m, 24h, 7d")
    n, unit = int(m.group(1)), m.group(2)
    unit_name = {"m": "minutes", "h": "hours", "d": "days"}[unit]
    return timedelta(**{unit_name: n})


def _hex4(text: str) -> str:
    text = text.lower().removeprefix("0x")
    if not re.fullmatch(r"[0-9a-f]{4}", text):
        raise argparse.ArgumentTypeError("4 xonali hex kutilgan, masalan 0951")
    return text.upper()


def _single_instance(cfg) -> object | None:
    """Monitor bitta nusxada ishlashi kerak (xizmat qayta ishga tushirganda ham)."""
    if sys.platform == "win32":
        import ctypes
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateMutexW.restype = ctypes.c_void_p
        handle = kernel32.CreateMutexW(None, False, "Global\\DeviceGuardMonitor")
        err = ctypes.get_last_error()
        # 183 ERROR_ALREADY_EXISTS; 5 ERROR_ACCESS_DENIED - mutex'ni boshqa sessiyadagi
        # (masalan SYSTEM xizmati) nusxa yaratgan, demak monitor ishlayapti
        if err in (183, 5) or not handle:
            return None
        return handle
    import fcntl
    from pathlib import Path
    lock = open(Path(cfg["general"]["log_path"]) / "monitor.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return None
    return lock


def _file_logging(cfg) -> None:
    from logging.handlers import RotatingFileHandler
    from pathlib import Path
    path = Path(cfg["general"]["log_path"]) / "deviceguard.log"
    h = RotatingFileHandler(path, maxBytes=5 * 1024 * 1024, backupCount=5, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)-8s %(threadName)s %(message)s"))
    logging.getLogger().addHandler(h)


def cmd_run(args, cfg):
    store = _store(cfg)
    lock = _single_instance(cfg)
    if lock is None:
        print("DeviceGuard monitori allaqachon ishlayapti", file=sys.stderr)
        return 3
    _file_logging(cfg)
    log.info("DeviceGuard %s ishga tushdi (foydalanuvchi: %s)", __version__, store_user())
    try:
        return _run(args, cfg, store)
    except Exception:
        # xizmat sifatida stderr ko'rinmaydi: sababi log faylda qolishi shart
        log.exception("Monitor kutilmagan xato bilan to'xtadi")
        raise


def _run(args, cfg, store):
    policy = Policy(cfg, store)
    alerter = Alerter(cfg, store)
    alerter.start_retry_loop()
    blocker = _blocker(cfg)
    on_approve = blocker.unblock if blocker else None
    hub = None
    if hub_mod.configured(cfg):
        hub = hub_mod.HubClient(cfg, store, on_approve=on_approve)
        hub.start()
        log.info("Veb-panel agenti faol: %s (kompyuter ID %s)", cfg["web"]["url"], hub.id)
    if not alerter.channels and hub is None and policy.mode != "log_only":
        log.warning("Ogohlantirish kanali sozlanmagan (web yoki alerts.telegram) - faqat log yoziladi")
    for ch in alerter.channels:
        if isinstance(ch, Telegram):
            ApprovalBot(ch, store, on_approve=on_approve).start()
            log.info("Telegram tasdiq tugmalari faol")

    auditor = _start_auditor(cfg, store, alerter)

    def handle(event, dev):
        if blocker and blocker.is_echo(dev):
            log.debug("o'zimiz yoqqan/o'chirgan qurilmaning ichki yozuvi: %s %s", event, dev.describe())
            return
        decision = policy.evaluate(dev)
        if event == "DEVICE_DISCONNECTED":
            decision.action = "LOGGED"
        blocked = False
        if blocker and event != "DEVICE_DISCONNECTED":
            if decision.action == "BLOCK_PENDING" and _should_block(event, dev):
                blocked = blocker.block(dev)
                decision.action = "BLOCKED" if blocked else "BLOCK_FAILED"
            elif decision.action == "BLOCK_PENDING":
                decision.action = "ALERT_PENDING"   # ishga tushishda ulangan HID: faqat ogohlantirish
            elif decision.status.value == "ALLOWED":
                blocker.allow_if_blocked(dev)
        entry = store.make_entry(dev, decision, event)
        approval = None
        if hub and decision.action in ("ALERT_PENDING", "BLOCKED", "BLOCK_FAILED") \
                and entry["status"] == "UNKNOWN":
            approval = new_approval(store, entry)     # veb-panel va Telegram uchun bitta so'rov
            entry["approval"] = approval
        if decision.action == "ALERT_PENDING":
            entry["action"] = _alert_result(alerter.notify(entry, approval), hub)
        elif decision.action in ("BLOCKED", "BLOCK_FAILED"):
            entry["action"] = f"{decision.action}/{_alert_result(alerter.notify(entry, approval), hub)}"
        store.record(dev, decision, event, entry)
        level = LOG_LEVELS[decision.severity] if event != "DEVICE_DISCONNECTED" else logging.INFO
        log.log(level, "%s %s -> %s/%s (%s)", event, dev.describe(), decision.status.value,
                decision.severity.value, decision.reason)
        if auditor is None:
            return
        if event == "DEVICE_DISCONNECTED":
            auditor.end(dev)
        elif not blocked and _should_audit(cfg, store, dev, decision):
            threading.Thread(target=_begin_audit, args=(cfg, auditor, dev), daemon=True).start()

    if not args.no_initial_scan:
        devices = monitor.snapshot()
        log.info("Boshlang'ich skanerlash: %d ta USB qurilma", len(devices))
        for dev in devices:
            handle("DEVICE_PRESENT", dev)
    log.info("Monitor ishga tushdi (rejim: %s). To'xtatish: Ctrl+C", policy.mode)
    try:
        monitor.run(handle, cfg["monitor"]["poll_seconds"], cfg["monitor"]["settle_seconds"])
    except KeyboardInterrupt:
        log.info("To'xtatildi")
    finally:
        if auditor:
            auditor.stop()


def _alert_result(result: str, hub) -> str:
    """Telegram/email yo'q, lekin veb-panel bor: hodisa panelga navbat orqali yetadi."""
    return "ALERT_WEB" if hub and result == "NO_CHANNEL" else result


def _start_auditor(cfg, store, alerter):
    a = cfg["audit"]
    if not a.get("enabled"):
        return None
    from .audit import Auditor

    def on_end(summary):
        log.info("Sessiya #%d tugadi: %s", summary["session_id"], report.summary_line(summary["counts"]))
        if a.get("telegram_summary") and alerter.channels:
            alerter.broadcast(report.telegram_summary(summary, store))

    auditor = Auditor(store, a.get("host_paths") or None, a.get("stable_seconds", 1.5), on_end)
    auditor.start()
    log.info("Fayl auditi yoqilgan, kompyuter papkalari: %s", ", ".join(auditor.host_paths) or "-")
    return auditor


def _should_block(event: str, dev) -> bool:
    """Yangi ulangan begona qurilma - bloklanadi. Monitor ishga tushganda allaqachon ulangan
    qurilmalardan faqat disklar: begona klaviaturani o'chirib, adminni kompyuterdan
    qulflab qo'ymaslik uchun (u CRITICAL ogohlantirish bilan qoladi)."""
    return event == "DEVICE_CONNECTED" or "DiskDrive" in dev.classes


def _should_audit(cfg, store, dev, decision) -> bool:
    if "DiskDrive" not in dev.classes:
        return False                       # fayl tizimi faqat saqlash qurilmalarida
    if decision.status.value == "UNKNOWN":
        return bool(cfg["audit"].get("unknown_devices"))
    return store.is_audited(dev)


def _begin_audit(cfg, auditor, dev):
    deadline = time.monotonic() + cfg["audit"].get("mount_wait_seconds", 30)
    while time.monotonic() < deadline:
        mounts = find_mounts(dev)
        if mounts:
            auditor.begin(dev, mounts)
            return
        time.sleep(1)
    log.warning("Disk ulandi, lekin fayl tizimi topilmadi (mount/disk harfi yo'q): %s", dev.describe())


def cmd_scan(args, cfg):
    store = _store(cfg)
    policy = Policy(cfg, store)
    devices = monitor.snapshot()
    for i, dev in enumerate(devices, 1):
        d = policy.evaluate(dev)
        print(f"{i:>2}. {d.severity.value:<8} {dev.describe()}  ({d.reason})")
    if not devices:
        print("USB qurilma topilmadi")


def cmd_status(args, cfg):
    store = _store(cfg)
    ok, n = store.verify_log()
    day = store.events(since=timedelta(hours=24))
    print(f"DeviceGuard {__version__}")
    print(f"Konfiguratsiya : {cfg['_source'] or 'standart (config.yaml topilmadi)'}")
    print(f"Rejim          : {cfg['policy']['mode']}")
    print(f"Baza           : {cfg['general']['database']}")
    print(f"Whitelist      : {len(store.whitelist_list())} ta yozuv")
    print(f"24 soat        : {len(day)} hodisa, "
          f"{sum(r['severity'] != 'INFO' for r in day)} tasi begona")
    print(f"Log butunligi  : {'OK' if ok else 'BUZILGAN, qator ' + str(n)} ({store.log_file})")
    alerter = Alerter(cfg, store)
    print(f"Ogohlantirish  : {', '.join(c.name for c in alerter.channels) or 'sozlanmagan'}, "
          f"navbatda {alerter.queue_size()} ta")
    if hub_mod.configured(cfg):
        store.db.executescript(hub_mod.OUTBOX_SCHEMA)
        pending = store.db.execute("SELECT COUNT(*) FROM hub_outbox").fetchone()[0]
        print(f"Veb-panel      : {cfg['web']['url']}, yuborilmagan hodisalar: {pending} ta")
    else:
        print("Veb-panel      : sozlanmagan (web:)")
    return 0 if ok else 2


def cmd_whitelist(args, cfg):
    store = _store(cfg)
    if args.wl_cmd == "list":
        rows = store.whitelist_list()
        if not rows:
            print("Whitelist bo'sh")
        for r in rows:
            audit = "kuzatiladi" if r["audit"] else "-"
            print(f"{r['id']:>3}  VID {r['vid']} PID {r['pid']} serial {r['serial'] or '*':<20} "
                  f"audit: {audit:<10} {r['approved_at']} {r['approved_by']}  {r['note'] or ''}")
    elif args.wl_cmd == "add":
        added = store.whitelist_add(args.vid, args.pid, args.serial, args.note or "")
        print("Qo'shildi" if added else "Allaqachon bor")
        blocker = _blocker(cfg)
        if blocker and blocker.unblock(args.vid, args.pid, args.serial):
            print("Qurilma bloki olib tashlandi (bloklangan bo'lsa)")
    elif args.wl_cmd == "remove":
        if not store.whitelist_remove(args.id):
            print(f"#{args.id} topilmadi", file=sys.stderr)
            return 1
        print("O'chirildi")
    elif args.wl_cmd == "audit":
        if not store.whitelist_set_audit(args.id, args.state == "on"):
            print(f"#{args.id} topilmadi", file=sys.stderr)
            return 1
        print(f"#{args.id}: fayl kuzatuvi {'yoqildi' if args.state == 'on' else 'o`chirildi'}")
    elif args.wl_cmd == "learn":
        devices = monitor.snapshot()
        for dev in devices:
            if store.whitelist_add(dev.vid, dev.pid, dev.serial, note=f"learn: {dev.name}"):
                print(f"+ {dev.describe()}")
        print(f"{len(devices)} ta qurilma ko'rib chiqildi")


def cmd_events(args, cfg):
    store = _store(cfg)
    rows = store.events(since=args.last, severity=args.severity, limit=args.limit)
    for r in reversed(rows):
        print(f"{r['timestamp']}  {r['severity']:<8} {r['event_type']:<19} {r['name'] or ''} "
              f"VID {r['vid']} PID {r['pid']} serial {r['serial'] or '-'}  [{r['device_class']}] "
              f"{r['username']}@{r['host']} {r['action']}")
    if not rows:
        print("Hodisa yo'q")


def cmd_alert(args, cfg):
    tg = Telegram((cfg.get("alerts") or {}).get("telegram") or {})
    if args.alert_cmd == "chat-id":
        me = tg.call("getMe")
        chats = tg.chats()
        if not chats:
            print(f"Hech kim yozmagan. Telegramda @{me['username']} ga /start yuboring va qayta urinib ko'ring.")
            return 1
        for c in chats:
            title = c.get("title") or " ".join(filter(None, [c.get("first_name"), c.get("last_name")]))
            print(f"chat_id: {c['id']}  ({c['type']}: {title} @{c.get('username', '')})")
        print("Shu raqamni config.yaml dagi alerts.telegram.chat_id ga yozing.")
    elif args.alert_cmd == "test":
        alerter = Alerter(cfg, _store(cfg))
        if not alerter.channels:
            print("Kanal sozlanmagan: alerts.telegram yoki alerts.email", file=sys.stderr)
            return 1
        for ch in alerter.channels:
            ch.send(f"DeviceGuard test xabari ({_store(cfg).host})")
            print(f"{ch.name}: yuborildi")
    elif args.alert_cmd == "flush":
        alerter = Alerter(cfg, _store(cfg))
        print(f"{alerter.flush_queue()} ta yuborildi, navbatda {alerter.queue_size()} ta qoldi")


def cmd_report(args, cfg):
    data = report.collect(_store(cfg), since=args.last, device=args.device, session_id=args.session)
    text = {"text": report.to_text, "html": report.to_html, "json": report.to_json}[args.format](data)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"Hisobot saqlandi: {args.output} ({len(data)} ta sessiya)")
    else:
        print(text)


def cmd_server(args, cfg):
    if args.new_key:
        import secrets
        print(secrets.token_urlsafe(32))
        return 0
    if args.hash_password:
        import getpass
        from .server import hash_password
        pw = getpass.getpass("Yangi admin paroli: ")
        if len(pw) < 8:
            print("Parol kamida 8 belgi bo'lsin", file=sys.stderr)
            return 1
        if pw != getpass.getpass("Qayta kiriting: "):
            print("Parollar mos emas", file=sys.stderr)
            return 1
        print(hash_password(pw))
        print("Shu qatorni config.yaml dagi server.admin_password ga yozing.", file=sys.stderr)
        return 0
    if args.reset_admin:
        from .server import Hub
        if Hub(cfg["server"]["database"]).reset_admin():
            print("Panelda o'rnatilgan login/parol o'chirildi: endi config.yaml dagisi ishlaydi. "
                  "Serverni qayta ishga tushiring.")
        else:
            print("Panelda o'rnatilgan login/parol yo'q: config.yaml dagisi ishlatilmoqda.")
        return 0
    from .server import WebServer
    if args.port:
        cfg["server"]["port"] = args.port
    try:
        srv = WebServer(cfg)
    except RuntimeError as exc:
        print(f"Xato: {exc}", file=sys.stderr)
        return 1
    try:
        srv.serve()
    except KeyboardInterrupt:
        log.info("Server to'xtatildi")
    return 0


def _web_test(cfg):
    """`deviceguard web test`: serverga ulanishni tekshirish."""
    if not hub_mod.configured(cfg):
        print("web: bo'limi sozlanmagan (enabled, url) yoki kompyuter ulanmagan: deviceguard enroll KOD",
              file=sys.stderr)
        return 1
    client = hub_mod.HubClient(cfg, _store(cfg))
    client.sync_once()
    print(f"OK: {cfg['web']['url']} ga ulandi (kompyuter ID {client.id}, "
          f"navbatda qolgan hodisalar: {client.pending()})")
    return 0


def cmd_web(args, cfg):
    return _web_test(cfg)


def cmd_enroll(args, cfg):
    """`deviceguard enroll KOD`: paneldagi ulanish kodi bilan kompyuterni serverga ulash."""
    res = hub_mod.enroll(cfg, args.code, args.url)
    print(f"OK: kompyuter {res['url']} ga ulandi, guruh: {res['group']}. "
          "Kalit shu kompyuterda saqlandi, uni hech qayerga ko'chirish shart emas.")
    return 0


def cmd_verify(args, cfg):
    ok, n = _store(cfg).verify_log()
    print(f"OK: {n} ta yozuv, zanjir butun" if ok else f"BUZILGAN: {n}-qator")
    return 0 if ok else 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="deviceguard", description="Begona qurilmalarni aniqlash tizimi")
    p.add_argument("-c", "--config", help="config.yaml yo'li")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("--version", action="version", version=__version__)
    sub = p.add_subparsers(dest="cmd", required=True)

    r = sub.add_parser("run", help="monitorni ishga tushirish")
    r.add_argument("--no-initial-scan", action="store_true")
    r.set_defaults(func=cmd_run)
    sub.add_parser("scan", help="hozir ulangan qurilmalar va qaror").set_defaults(func=cmd_scan)
    sub.add_parser("status", help="holat").set_defaults(func=cmd_status)
    sub.add_parser("verify-log", help="log hash-zanjirini tekshirish").set_defaults(func=cmd_verify)

    al = sub.add_parser("alert", help="ogohlantirish kanallari")
    al.set_defaults(func=cmd_alert)
    als = al.add_subparsers(dest="alert_cmd", required=True)
    als.add_parser("chat-id", help="botga yozgan Telegram chatlarining ID si")
    als.add_parser("test", help="test xabar yuborish")
    als.add_parser("flush", help="navbatdagi xabarlarni hozir yuborish")

    w = sub.add_parser("whitelist", help="whitelist boshqaruvi")
    w.set_defaults(func=cmd_whitelist)
    ws = w.add_subparsers(dest="wl_cmd", required=True)
    ws.add_parser("list")
    a = ws.add_parser("add")
    a.add_argument("vid", type=_hex4)
    a.add_argument("pid", type=_hex4)
    a.add_argument("serial", nargs="?", help="bo'sh qolsa shu VID/PID ning barchasi")
    a.add_argument("--note")
    rm = ws.add_parser("remove")
    rm.add_argument("id", type=int)
    ws.add_parser("learn", help="hozir ulangan qurilmalarni qo'shish")
    au = ws.add_parser("audit", help="qurilma fayl faoliyatini kuzatishni yoqish/o'chirish")
    au.add_argument("id", type=int)
    au.add_argument("state", choices=["on", "off"])

    sv = sub.add_parser("server", help="markaziy veb-panelni ishga tushirish (barcha kompyuterlar)")
    sv.add_argument("--port", type=int, help="config'dagi server.port o'rniga")
    sv.add_argument("--new-key", action="store_true", help="tasodifiy agent_key yaratish")
    sv.add_argument("--hash-password", action="store_true", help="admin paroli xeshini olish")
    sv.add_argument("--reset-admin", action="store_true",
                    help="panelda almashtirilgan login/parolni o'chirib, config.yaml dagisiga qaytish")
    sv.set_defaults(func=cmd_server)
    en = sub.add_parser("enroll", help="paneldagi ulanish kodi bilan kompyuterni serverga ulash")
    en.add_argument("code", help="masalan K7P4-2XQM")
    en.add_argument("--url", help="server manzili (config.yaml dagi web.url o'rniga)")
    en.set_defaults(func=cmd_enroll)
    wb = sub.add_parser("web", help="veb-panel agenti")
    wbs = wb.add_subparsers(dest="web_cmd", required=True)
    wbs.add_parser("test", help="serverga ulanishni tekshirish")
    wb.set_defaults(func=cmd_web)

    rp = sub.add_parser("report", help="qurilmalar bo'yicha fayl faoliyati hisoboti")
    rp.add_argument("--last", type=_duration, help="masalan 24h, 7d")
    rp.add_argument("--device", help="VID:PID yoki VID:PID:SERIAL")
    rp.add_argument("--session", type=int, help="sessiya raqami")
    rp.add_argument("--format", choices=["text", "html", "json"], default="text")
    rp.add_argument("-o", "--output", help="faylga saqlash")
    rp.set_defaults(func=cmd_report)

    e = sub.add_parser("events", help="hodisalar")
    e.add_argument("--last", type=_duration, help="masalan 24h, 30m, 7d")
    e.add_argument("--severity", choices=[s.value.lower() for s in Severity])
    e.add_argument("--limit", type=int, default=200)
    e.set_defaults(func=cmd_events)
    return p


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    cfg = config.load(args.config)
    level = logging.DEBUG if args.verbose else getattr(logging, cfg["general"]["log_level"], logging.INFO)
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)-8s %(message)s")
    try:
        return args.func(args, cfg) or 0
    except RuntimeError as exc:
        print(f"Xato: {exc}", file=sys.stderr)
        return 1
    except sqlite3.OperationalError as exc:
        print(f"Xato: baza ochilmadi ({cfg['general']['database']}): {exc}. "
              "Administrator sifatida ishga tushiring va papka ruxsatlarini tekshiring.", file=sys.stderr)
        return 1
