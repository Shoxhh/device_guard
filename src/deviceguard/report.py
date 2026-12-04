"""Qurilmalar bo'yicha fayl faoliyati hisoboti (matn, HTML, JSON)."""
from __future__ import annotations

import html
import json
from datetime import timedelta
from typing import Optional

ACTION_LABELS = {
    "USB_CREATED": "USB'da yaratildi",
    "USB_MODIFIED": "USB'da o'zgartirildi",
    "USB_DELETED": "USB'dan o'chirildi",
    "USB_RENAMED": "USB'da nomi o'zgardi",
    "COPIED_TO_HOST": "USB -> kompyuterga nusxalandi",
    "COPIED_TO_USB": "Kompyuter -> USB'ga nusxalandi",
}
# Ma'lumot chiqib ketishi (exfiltration) xavfi yuqori amallar
RISKY = {"COPIED_TO_USB"}


def _size(n: Optional[int]) -> str:
    if n is None:
        return "-"
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def collect(store, since: Optional[timedelta] = None, device: Optional[str] = None,
            session_id: Optional[int] = None) -> list:
    data = []
    for s in store.sessions(since=since, device=device):
        if session_id is not None and s["id"] != session_id:
            continue
        events = [dict(e) for e in store.file_events(s["id"])]
        counts: dict = {}
        for e in events:
            counts[e["action"]] = counts.get(e["action"], 0) + 1
        data.append({"session": dict(s), "events": events, "counts": counts})
    return data


def summary_line(counts: dict) -> str:
    if not counts:
        return "fayl amallari yo'q"
    return ", ".join(f"{ACTION_LABELS.get(a, a)}: {n}" for a, n in sorted(counts.items()))


def _describe(e: dict) -> str:
    return f"{e['path']}  ->  {e['dest_path']}" if e.get("dest_path") else e["path"]


def to_text(data: list) -> str:
    if not data:
        return "Kuzatilgan qurilma sessiyalari yo'q"
    out = []
    for d in data:
        s = d["session"]
        out.append("=" * 78)
        out.append(f"Qurilma : {s['name'] or '?'}  VID {s['vid']} PID {s['pid']} serial {s['serial'] or '-'}")
        out.append(f"Joy     : {s['mounts']}   Kompyuter: {s['username']}@{s['host']}")
        out.append(f"Vaqt    : {s['started_at']}  ->  {s['ended_at'] or 'hali ulangan'}")
        out.append(f"Jami    : {summary_line(d['counts'])}")
        out.append("-" * 78)
        for e in d["events"]:
            mark = "!" if e["action"] in RISKY else " "
            out.append(f"{mark} {e['timestamp'][11:19]}  {ACTION_LABELS.get(e['action'], e['action']):<32} "
                       f"{_size(e['size']):>9}  {_describe(e)}")
    return "\n".join(out)


def to_json(data: list) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def to_html(data: list, title: str = "DeviceGuard: qurilmalar faoliyati hisoboti") -> str:
    esc = html.escape
    parts = [f"""<!doctype html><html lang="uz"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title>
<style>
body{{font:14px/1.45 system-ui,Segoe UI,sans-serif;margin:0;padding:24px;background:#f6f7f9;color:#1d2330}}
h1{{font-size:20px;margin:0 0 16px}} .card{{background:#fff;border:1px solid #dfe3ea;border-radius:8px;
padding:16px;margin:0 0 16px}} .meta{{color:#5b6475;margin:2px 0}} .wrap{{overflow-x:auto}}
table{{border-collapse:collapse;width:100%;margin-top:10px}} th,td{{text-align:left;padding:6px 8px;
border-bottom:1px solid #eef0f4;vertical-align:top}} th{{color:#5b6475;font-weight:600}}
td.path{{font-family:ui-monospace,Consolas,monospace;word-break:break-all}}
.risky td{{background:#fff3f0}} .tag{{display:inline-block;padding:1px 8px;border-radius:10px;
background:#eef0f4;margin:2px 4px 0 0;font-size:12px}} .tag.risky{{background:#ffd9cf}}
</style></head><body><h1>{esc(title)}</h1>"""]
    if not data:
        parts.append("<p>Kuzatilgan qurilma sessiyalari yo'q.</p>")
    for d in data:
        s = d["session"]
        tags = "".join(
            f'<span class="tag{" risky" if a in RISKY else ""}">{esc(ACTION_LABELS.get(a, a))}: {n}</span>'
            for a, n in sorted(d["counts"].items())) or '<span class="tag">fayl amallari yo\'q</span>'
        parts.append(f"""<div class="card"><b>{esc(s['name'] or '?')}</b>
<p class="meta">VID {esc(s['vid'])} · PID {esc(s['pid'])} · serial {esc(s['serial'] or '-')} ·
{esc(s['mounts'] or '')}</p>
<p class="meta">{esc(s['username'] or '')}@{esc(s['host'] or '')} · {esc(s['started_at'])} →
{esc(s['ended_at'] or 'hali ulangan')}</p><div>{tags}</div>""")
        if d["events"]:
            parts.append('<div class="wrap"><table><tr><th>Vaqt</th><th>Amal</th><th>Hajm</th>'
                         '<th>Fayl</th><th>SHA-256</th></tr>')
            for e in d["events"]:
                cls = ' class="risky"' if e["action"] in RISKY else ""
                parts.append(
                    f"<tr{cls}><td>{esc(e['timestamp'][11:19])}</td>"
                    f"<td>{esc(ACTION_LABELS.get(e['action'], e['action']))}</td>"
                    f"<td>{esc(_size(e['size']))}</td><td class=\"path\">{esc(_describe(e))}</td>"
                    f"<td class=\"path\">{esc((e['sha256'] or '-')[:16])}</td></tr>")
            parts.append("</table></div>")
        parts.append("</div>")
    parts.append("</body></html>")
    return "\n".join(parts)


def telegram_summary(summary: dict, store) -> str:
    dev = summary["device"]
    lines = [f"\U0001F4CB Qurilma sessiyasi tugadi: {dev.name or '?'}",
             f"VID {dev.vid}, PID {dev.pid}, serial {dev.serial or '-'}",
             summary_line(summary["counts"])]
    events = store.file_events(summary["session_id"])
    shown = [e for e in events if e["action"] in ("COPIED_TO_USB", "COPIED_TO_HOST", "USB_DELETED")][:10]
    for e in shown:
        lines.append(f"• {ACTION_LABELS[e['action']]}: {_describe(dict(e))}")
    if len(events) > len(shown):
        lines.append(f"To'liq: deviceguard report --session {summary['session_id']}")
    return "\n".join(lines)


EVENT_LABELS = {
    "DEVICE_CONNECTED": "ulandi", "DEVICE_DISCONNECTED": "uzildi", "DEVICE_PRESENT": "ishga tushishda ulangan",
    "ADMIN_APPROVED": "admin ruxsat berdi", "ADMIN_DENIED": "admin rad etdi",
}


def device_data(store, device_id: int, since: Optional[timedelta] = None) -> Optional[dict]:
    dev = store.device(device_id)
    if dev is None:
        return None
    key = f"{dev['vid']}:{dev['pid']}" + (f":{dev['serial']}" if dev["serial"] else "")
    return {
        "device": dict(dev),
        "events": [dict(e) for e in store.events(since=since, device_id=device_id, limit=500)],
        "sessions": collect(store, since=since, device=key),
    }


def _status(dev: dict) -> str:
    if not dev.get("wl_id"):
        return "BEGONA (whitelistda yo'q)"
    return "ruxsat etilgan" + (", fayllari kuzatiladi" if dev.get("audit") else "")


def device_text(d: dict, max_events: int = 15) -> str:
    dev = d["device"]
    files: dict = {}
    for s in d["sessions"]:
        for a, n in s["counts"].items():
            files[a] = files.get(a, 0) + n
    out = [
        f"\U0001F4CB {dev['name'] or 'Noma`lum qurilma'}",
        f"VID {dev['vid']}, PID {dev['pid']}, serial {dev['serial'] or '-'}",
        f"Klass: {dev['device_class'] or '?'}",
        f"Holat: {_status(dev)}" + (f" ({dev['approved_by']})" if dev.get("approved_by") else ""),
        f"Birinchi ko'rilgan: {dev['first_seen']}",
        f"Oxirgi: {dev['last_seen']}",
        f"Ulanishlar: {sum(e['event_type'] in ('DEVICE_CONNECTED', 'DEVICE_PRESENT') for e in d['events'])}, "
        f"fayl sessiyalari: {len(d['sessions'])}",
        f"Fayl amallari: {summary_line(files) if files else 'yo`q'}",
        "",
        "Oxirgi hodisalar:",
    ]
    for e in d["events"][:max_events]:
        out.append(f"• {e['timestamp'][:19].replace('T', ' ')} {EVENT_LABELS.get(e['event_type'], e['event_type'])}"
                   f" [{e['severity']}] {e['username']}@{e['host']}")
    risky = [e for s in d["sessions"] for e in s["events"] if e["action"] in RISKY][:5]
    if risky:
        out += ["", "⚠ Kompyuterdan USB'ga nusxalangan:"]
        out += [f"• {e['path']}" for e in risky]
    return "\n".join(out)


def device_html(d: dict) -> str:
    esc = html.escape
    dev = d["device"]
    rows = "".join(
        f"<tr><td>{esc(e['timestamp'][:19].replace('T', ' '))}</td>"
        f"<td>{esc(EVENT_LABELS.get(e['event_type'], e['event_type']))}</td><td>{esc(e['severity'])}</td>"
        f"<td>{esc(e['action'])}</td><td>{esc((e['username'] or '') + '@' + (e['host'] or ''))}</td></tr>"
        for e in d["events"])
    head = (f"<div class=\"card\"><b>{esc(dev['name'] or '?')}</b>"
            f"<p class=\"meta\">VID {esc(dev['vid'])} · PID {esc(dev['pid'])} · serial "
            f"{esc(dev['serial'] or '-')} · {esc(dev['device_class'] or '')}</p>"
            f"<p class=\"meta\">{esc(_status(dev))} · birinchi: {esc(dev['first_seen'])} · "
            f"oxirgi: {esc(dev['last_seen'])}</p>"
            f"<div class=\"wrap\"><table><tr><th>Vaqt</th><th>Hodisa</th><th>Daraja</th><th>Harakat</th>"
            f"<th>Foydalanuvchi</th></tr>{rows}</table></div></div>")
    page = to_html(d["sessions"], title=f"DeviceGuard: {dev['name'] or dev['vid'] + ':' + dev['pid']}")
    return page.replace("</h1>", "</h1>" + head, 1)
