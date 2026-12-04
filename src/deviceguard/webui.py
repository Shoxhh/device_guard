"""Veb-panel sahifasi (bitta HTML: tashqi kutubxona va CDN yo'q, oflayn LAN'da ham ishlaydi)."""

PAGE = r"""<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>DeviceGuard panel</title>
<style>
:root{
  --bg:#f4f6f9;--panel:#fff;--panel-2:#f8fafc;--line:#e3e8ef;--text:#152033;--muted:#5f6b7d;
  --accent:#2557d6;--accent-ink:#fff;--ok:#16834a;--ok-bg:#e5f5ec;--warn:#b45309;--warn-bg:#fdf1e1;
  --bad:#c0262d;--bad-bg:#fde8e8;--off:#8a94a6;--shadow:0 1px 2px rgba(16,24,40,.06),0 1px 3px rgba(16,24,40,.08);
}
@media (prefers-color-scheme:dark){:root{
  --bg:#0f141b;--panel:#171e28;--panel-2:#1c2431;--line:#283243;--text:#e6ebf2;--muted:#95a1b3;
  --accent:#5b8cff;--accent-ink:#0b1020;--ok:#4cc38a;--ok-bg:#12301f;--warn:#f0a44b;--warn-bg:#352612;
  --bad:#ff6b6b;--bad-bg:#3a1719;--off:#6b7587;--shadow:none;
}}
*{box-sizing:border-box}
html,body{overflow-x:hidden}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.45 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
button{font:inherit;cursor:pointer}
.mono{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12.5px}
.muted{color:var(--muted)}
header{position:sticky;top:0;z-index:5;background:var(--panel);border-bottom:1px solid var(--line)}
.bar{max-width:1280px;margin:0 auto;padding:12px 16px;display:flex;align-items:center;gap:12px}
.logo{display:flex;align-items:center;gap:10px;font-weight:650;font-size:16px}
.logo svg{color:var(--accent)}
.bar .sp{flex:1}
.live{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:12.5px}
.btn{border:1px solid var(--line);background:var(--panel);color:var(--text);padding:6px 12px;border-radius:7px}
.btn:hover{background:var(--panel-2)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.btn.ok{background:var(--ok);border-color:var(--ok);color:#fff}
.btn.bad{color:var(--bad);border-color:var(--bad)}
.btn:disabled{opacity:.5;cursor:default}
main{max-width:1280px;margin:0 auto;padding:20px 16px 48px}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(180px,100%),1fr));gap:12px;margin-bottom:20px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px 16px;box-shadow:var(--shadow)}
.stat .k{color:var(--muted);font-size:12.5px}
.stat .v{font-size:26px;font-weight:650;margin-top:2px;font-variant-numeric:tabular-nums}
.stat .v small{font-size:14px;color:var(--muted);font-weight:500}
.stat.alert .v{color:var(--bad)}
section{background:var(--panel);border:1px solid var(--line);border-radius:10px;margin-bottom:20px;box-shadow:var(--shadow);overflow:hidden}
section>h2{margin:0;padding:12px 16px;font-size:14.5px;font-weight:650;border-bottom:1px solid var(--line);display:flex;align-items:center;gap:10px;flex-wrap:wrap}
section>h2 .sp{flex:1}
.count{background:var(--panel-2);border:1px solid var(--line);border-radius:999px;padding:0 8px;font-size:12px;color:var(--muted);font-weight:500}
.empty{padding:22px 16px;color:var(--muted);text-align:center}
.tw{overflow-x:auto}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);white-space:nowrap;vertical-align:middle}
th{font-size:12px;font-weight:600;color:var(--muted);background:var(--panel-2)}
tbody tr:last-child td{border-bottom:0}
tr.click{cursor:pointer}
tr.click:hover td{background:var(--panel-2)}
td.wrap{white-space:normal;min-width:200px}
.dot{display:inline-block;width:9px;height:9px;border-radius:50%;background:var(--off);margin-right:7px;vertical-align:middle}
.dot.on{background:var(--ok);box-shadow:0 0 0 3px var(--ok-bg)}
.badge{display:inline-block;padding:1px 8px;border-radius:999px;font-size:12px;font-weight:600;border:1px solid transparent}
.b-INFO,.b-ok{background:var(--ok-bg);color:var(--ok)}
.b-HIGH,.b-warn{background:var(--warn-bg);color:var(--warn)}
.b-CRITICAL,.b-bad{background:var(--bad-bg);color:var(--bad)}
.b-off{background:var(--panel-2);color:var(--muted);border-color:var(--line)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(330px,100%),1fr));gap:12px;padding:14px}
.card{border:1px solid var(--line);border-left:4px solid var(--warn);border-radius:8px;padding:12px 14px;background:var(--panel)}
.card.CRITICAL{border-left-color:var(--bad)}
.card h3{margin:0 0 4px;font-size:14.5px;display:flex;gap:8px;align-items:center}
.card dl{display:grid;grid-template-columns:auto 1fr;gap:2px 12px;margin:8px 0 12px;font-size:13px}
.card dt{color:var(--muted)}
.card dd{margin:0;overflow-wrap:anywhere}
.card .acts{display:flex;gap:8px;flex-wrap:wrap}
.filters{display:flex;gap:8px;align-items:center;font-weight:400}
.filters input,.filters select{font:inherit;padding:5px 9px;border:1px solid var(--line);border-radius:7px;background:var(--panel);color:var(--text)}
.seg{display:inline-flex;border:1px solid var(--line);border-radius:7px;overflow:hidden}
.seg button{border:0;background:var(--panel);color:var(--muted);padding:5px 10px}
.seg button.on{background:var(--accent);color:var(--accent-ink)}
#login{min-height:100vh;display:grid;place-items:center;padding:16px}
#login form{width:100%;max-width:360px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:28px;box-shadow:var(--shadow)}
#login h1{font-size:19px;margin:12px 0 4px}
#login label{display:block;font-size:12.5px;color:var(--muted);margin:14px 0 4px}
#login input{width:100%;font:inherit;padding:9px 11px;border:1px solid var(--line);border-radius:8px;background:var(--panel);color:var(--text)}
#login .btn{width:100%;margin-top:18px;padding:9px}
.err{color:var(--bad);font-size:13px;margin-top:10px;min-height:1em}
.drawer-bg{position:fixed;inset:0;background:rgba(10,15,25,.45);z-index:10;display:none}
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(860px,100%);background:var(--bg);z-index:11;overflow:auto;transform:translateX(100%);transition:transform .2s}
.drawer.open{transform:none}
.drawer.open+.drawer-bg,.drawer-bg.open{display:block}
.drawer .dh{position:sticky;top:0;background:var(--panel);border-bottom:1px solid var(--line);padding:14px 16px;display:flex;align-items:center;gap:12px}
.drawer .dh h2{margin:0;font-size:17px}
.drawer .db{padding:16px}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-bottom:16px}
.kv div{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:9px 12px}
.kv b{display:block;font-size:12px;color:var(--muted);font-weight:500}
.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:var(--text);color:var(--bg);padding:9px 16px;border-radius:8px;z-index:20;opacity:0;transition:opacity .2s;pointer-events:none}
.toast.show{opacity:1}
.modal-bg{position:fixed;inset:0;background:rgba(10,15,25,.45);z-index:15;display:grid;place-items:center;padding:16px}
.modal{width:100%;max-width:420px;background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:24px;box-shadow:var(--shadow);max-height:100%;overflow:auto}
.modal h2{margin:0 0 4px;font-size:17px}
.modal label{display:block;font-size:12.5px;color:var(--muted);margin:14px 0 4px}
.modal input{width:100%;font:inherit;padding:9px 11px;border:1px solid var(--line);border-radius:8px;background:var(--panel);color:var(--text)}
.modal hr{border:0;border-top:1px solid var(--line);margin:18px 0 4px}
.modal .acts{display:flex;gap:8px;justify-content:flex-end;margin-top:18px}
[hidden]{display:none!important}
@media (max-width:640px){.bar .live,.bar .sub,#who{display:none}.stats{grid-template-columns:1fr 1fr}
  .stat{padding:10px 12px}.stat .v{font-size:22px}.cards{grid-template-columns:1fr;padding:10px}
  section>h2 .filters{width:100%}.filters input{flex:1;min-width:0}}
</style>
</head>
<body>
<svg width="0" height="0" style="position:absolute"><symbol id="shield" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2 4 5v6c0 5 3.4 9.7 8 11 4.6-1.3 8-6 8-11V5l-8-3Zm-1.2 14.2-3.5-3.5 1.4-1.4 2.1 2.1 4.6-4.6 1.4 1.4-6 6Z"/></symbol></svg>

<div id="login" hidden>
  <form id="loginForm" autocomplete="on">
    <div class="logo"><svg width="26" height="26"><use href="#shield"/></svg>DeviceGuard</div>
    <h1>Boshqaruv paneli</h1>
    <div class="muted">Administrator sifatida kiring</div>
    <label for="u">Login</label><input id="u" name="username" autocomplete="username" required>
    <label for="p">Parol</label><input id="p" name="password" type="password" autocomplete="current-password" required>
    <button class="btn primary" type="submit">Kirish</button>
    <div class="err" id="loginErr"></div>
  </form>
</div>

<div id="app" hidden>
<header><div class="bar">
  <div class="logo"><svg width="24" height="24"><use href="#shield"/></svg>DeviceGuard <span class="muted sub" style="font-weight:400">· boshqaruv paneli</span></div>
  <div class="sp"></div>
  <div class="live"><span class="dot on" id="liveDot"></span><span id="liveText">yangilanmoqda</span></div>
  <span class="muted" id="who"></span>
  <button class="btn" id="settings" title="Login va parolni almashtirish">Sozlamalar</button>
  <button class="btn" id="logout">Chiqish</button>
</div></header>
<main>
  <div class="stats">
    <div class="stat"><div class="k">Kompyuterlar (onlayn / jami)</div><div class="v" id="sOnline">–</div></div>
    <div class="stat" id="sPendingBox"><div class="k">Tasdiq kutmoqda</div><div class="v" id="sPending">–</div></div>
    <div class="stat"><div class="k">Begona qurilma hodisalari, 24 soat</div><div class="v" id="sUnknown">–</div></div>
    <div class="stat"><div class="k">Barcha hodisalar, 24 soat</div><div class="v" id="sEvents">–</div></div>
  </div>

  <section id="pendingSec">
    <h2>Admin tasdig'ini kutayotgan qurilmalar <span class="count" id="pendingCount">0</span></h2>
    <div class="cards" id="pending"></div>
    <div class="empty" id="pendingEmpty">Kutilayotgan so'rov yo'q</div>
  </section>

  <section>
    <h2>Kompyuterlar <span class="count" id="agentCount">0</span><span class="sp"></span>
      <span class="filters"><input id="agentQ" placeholder="Qidirish: nom, foydalanuvchi, IP" aria-label="Kompyuterlarni qidirish"></span></h2>
    <div class="tw"><table>
      <thead><tr><th>Holat</th><th>Kompyuter</th><th>Foydalanuvchi</th><th>IP</th><th>Rejim</th><th>Whitelist</th>
      <th>Begona (24s)</th><th>Hodisalar (24s)</th><th>Versiya</th><th>Oxirgi aloqa</th></tr></thead>
      <tbody id="agents"></tbody></table></div>
    <div class="empty" id="agentsEmpty" hidden>Hali birorta kompyuter ulanmagan. DeviceGuard o'rnatilgan kompyuterning
      config.yaml faylida <span class="mono">web:</span> bo'limini sozlang.</div>
  </section>

  <section>
    <h2>So'nggi hodisalar<span class="sp"></span>
      <span class="filters">
        <span class="seg" id="evSeg"><button data-f="all" class="on">Hammasi</button><button data-f="bad">Begona</button></span>
        <select id="evHost" aria-label="Kompyuter bo'yicha"><option value="">Barcha kompyuterlar</option></select>
      </span></h2>
    <div class="tw"><table>
      <thead><tr><th>Vaqt</th><th>Kompyuter</th><th>Hodisa</th><th>Qurilma</th><th>VID:PID</th><th>Xavf</th><th>Natija</th><th>Foydalanuvchi</th></tr></thead>
      <tbody id="events"></tbody></table></div>
    <div class="empty" id="eventsEmpty" hidden>Hodisa yo'q</div>
  </section>
</main>
</div>

<aside class="drawer" id="drawer" aria-label="Kompyuter tafsilotlari">
  <div class="dh"><span class="dot" id="dDot"></span><h2 id="dTitle"></h2><span class="sp" style="flex:1"></span>
    <button class="btn bad" id="dForget">Ro'yxatdan o'chirish</button><button class="btn" id="dClose">Yopish</button></div>
  <div class="db">
    <div class="kv" id="dKv"></div>
    <section><h2>Ulangan qurilmalar <span class="count" id="dDevCount">0</span></h2>
      <div class="tw"><table><thead><tr><th>Qurilma</th><th>Klass</th><th>VID:PID</th><th>Serial</th><th>Holat</th><th>Hozir</th><th>Hodisalar</th><th>Oxirgi marta</th></tr></thead>
      <tbody id="dDevices"></tbody></table></div></section>
    <section><h2>Hodisalar</h2>
      <div class="tw"><table><thead><tr><th>Vaqt</th><th>Hodisa</th><th>Qurilma</th><th>Xavf</th><th>Natija</th><th>Sabab</th></tr></thead>
      <tbody id="dEvents"></tbody></table></div></section>
  </div>
</aside>
<div class="drawer-bg" id="drawerBg"></div>
<div class="modal-bg" id="acctBg" hidden>
  <form class="modal" id="acctForm" role="dialog" aria-modal="true" aria-labelledby="acctTitle" autocomplete="off">
    <h2 id="acctTitle">Login va parolni almashtirish</h2>
    <div class="muted">Saqlangandan keyin boshqa barcha brauzerlardagi kirishlar yopiladi.</div>
    <label for="aCur">Joriy parol</label>
    <input id="aCur" type="password" autocomplete="current-password" required>
    <hr>
    <label for="aUser">Yangi login</label>
    <input id="aUser" autocomplete="username" maxlength="64" required>
    <label for="aNew">Yangi parol <span class="muted">(kamida 8 belgi; o'zgartirmaslik uchun bo'sh qoldiring)</span></label>
    <input id="aNew" type="password" autocomplete="new-password" minlength="8">
    <label for="aNew2">Yangi parolni qayta kiriting</label>
    <input id="aNew2" type="password" autocomplete="new-password">
    <div class="err" id="acctErr"></div>
    <div class="acts"><button class="btn" type="button" id="acctCancel">Bekor qilish</button>
      <button class="btn primary" type="submit" id="acctSave">Saqlash</button></div>
  </form>
</div>
<div class="toast" id="toast"></div>

<script>
"use strict";
const $ = id => document.getElementById(id);
const EVENT = {DEVICE_CONNECTED:"Ulandi",DEVICE_DISCONNECTED:"Uzildi",DEVICE_PRESENT:"Ulangan (ishga tushganda)",
  ADMIN_APPROVED:"Admin ruxsat berdi",ADMIN_DENIED:"Admin rad etdi"};
const MODE = {log_only:"faqat log",alert:"ogohlantirish",block:"bloklash"};
const STATE = {open:"Kutilmoqda",sent:"Yuborildi, kompyuter javobini kutmoqda"};
let data = null, evFilter = "all", openAgent = null, timer = null;

function h(tag, attrs, ...kids){
  const el = document.createElement(tag);
  for (const [k,v] of Object.entries(attrs||{})){
    if (v == null || v === false) continue;
    if (k === "class") el.className = v; else if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v);
  }
  for (const k of kids.flat()) if (k != null && k !== false) el.append(k instanceof Node ? k : String(k));
  return el;
}
function fmt(ts){ if(!ts) return "–"; const d=new Date(ts); if(isNaN(d)) return ts;
  return d.toLocaleString("uz-UZ",{year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"}); }
function ago(ts){ if(!ts) return "–"; const s=Math.max(0,(Date.now()-new Date(ts))/1000);
  if(s<60) return Math.floor(s)+" soniya oldin"; if(s<3600) return Math.floor(s/60)+" daqiqa oldin";
  if(s<86400) return Math.floor(s/3600)+" soat oldin"; return Math.floor(s/86400)+" kun oldin"; }
function sev(s){ const t={INFO:"xavfsiz",HIGH:"begona",CRITICAL:"kritik"}[s]||s||"–"; return h("span",{class:"badge b-"+(s||"off")},t); }
function vp(r){ return h("span",{class:"mono"},(r.vid||"?")+":"+(r.pid||"?")); }
function toast(t){ const el=$("toast"); el.textContent=t; el.classList.add("show"); clearTimeout(el._t); el._t=setTimeout(()=>el.classList.remove("show"),2600); }

async function api(path, body){
  const opt = body ? {method:"POST",headers:{"Content-Type":"application/json","X-DeviceGuard":"1"},body:JSON.stringify(body)} : {};
  const r = await fetch(path, {...opt, credentials:"same-origin"});
  if (r.status === 401 && path !== "/api/login"){ showLogin(); throw new Error("401"); }
  const j = await r.json().catch(()=>({}));
  if (!r.ok) throw new Error(j.error || ("HTTP "+r.status));
  return j;
}

function showLogin(){ clearInterval(timer); timer=null; $("app").hidden=true; $("login").hidden=false; closeDrawer(); closeAcct(); $("u").focus(); }
function showApp(){ $("login").hidden=true; $("app").hidden=false; if(!timer) timer=setInterval(refresh,5000); }

$("loginForm").addEventListener("submit", async e=>{
  e.preventDefault(); $("loginErr").textContent="";
  try { await api("/api/login",{user:$("u").value,password:$("p").value}); $("p").value=""; showApp(); refresh(); }
  catch(err){ $("loginErr").textContent = err.message; }
});
$("logout").addEventListener("click", async ()=>{ try{ await api("/api/logout",{}); }catch(e){} showLogin(); });

async function refresh(){
  try {
    data = await api("/api/overview");
    showApp(); render();
    $("liveDot").className="dot on"; $("liveText").textContent="yangilandi "+new Date().toLocaleTimeString("uz-UZ");
    if (!openAgent && location.hash.startsWith("#pc=")) openAgent = decodeURIComponent(location.hash.slice(4));
    if (openAgent) loadAgent(openAgent, true);
  } catch(e){
    if (e.message !== "401"){ $("liveDot").className="dot"; $("liveText").textContent="server bilan aloqa yo'q"; }
  }
}

function render(){
  const s = data.stats;
  $("who").textContent = data.admin;
  $("sOnline").replaceChildren(String(s.online), h("small",{}," / "+s.computers));
  $("sPending").textContent = s.pending; $("sPendingBox").classList.toggle("alert", s.pending>0);
  $("sUnknown").textContent = s.unknown_24h; $("sEvents").textContent = s.events_24h;
  document.title = (s.pending ? "("+s.pending+") " : "") + "DeviceGuard panel";

  // tasdiqlar
  $("pendingCount").textContent = data.pending.length;
  $("pendingEmpty").hidden = data.pending.length>0;
  $("pending").replaceChildren(...data.pending.map(p=>{
    const sent = p.state === "sent";
    const act = (kind,label,cls) => h("button",{class:"btn "+cls,disabled:sent||null,onclick:ev=>decide(p,kind,ev.target)},label);
    return h("div",{class:"card "+(p.severity||"")},
      h("h3",{},sev(p.severity), p.name || "Noma'lum qurilma"),
      h("dl",{},
        h("dt",{},"Kompyuter"),h("dd",{},p.host||"?"),
        h("dt",{},"Foydalanuvchi"),h("dd",{},p.username||"–"),
        h("dt",{},"Qurilma"),h("dd",{},h("span",{class:"mono"},p.vid+":"+p.pid+(p.serial?"  "+p.serial:"")),"  ",p.class||""),
        h("dt",{},"Vaqt"),h("dd",{},fmt(p.created)," (",ago(p.created),")"),
        String(p.action||"").startsWith("BLOCKED") ? [h("dt",{},"Holat"),h("dd",{},h("span",{class:"badge b-bad"},"Bloklangan"))] : null,
        h("dt",{},"So'rov"),h("dd",{},STATE[p.state]||p.state)),
      h("div",{class:"acts"}, act("a","Ruxsat berish","ok"), act("w","Ruxsat + fayllarni kuzatish",""), act("d","Rad etish","bad")));
  }));

  // kompyuterlar
  const q = $("agentQ").value.trim().toLowerCase();
  const agents = data.agents.filter(a => !q || [a.host,a.username,a.ip,a.os].join(" ").toLowerCase().includes(q));
  $("agentCount").textContent = data.agents.length;
  $("agentsEmpty").hidden = data.agents.length>0;
  $("agents").replaceChildren(...agents.map(a => h("tr",{class:"click",onclick:()=>loadAgent(a.id)},
    h("td",{},h("span",{class:"dot"+(a.online?" on":"")}), a.online?"onlayn":"oflayn"),
    h("td",{},h("b",{},a.host||"?"), a.pending ? [" ",h("span",{class:"badge b-warn"},a.pending+" so'rov")] : null,
      h("div",{class:"muted",style:"font-size:12px"},a.os||"")),
    h("td",{},a.username||"–"), h("td",{class:"mono"},a.ip||"–"), h("td",{},MODE[a.mode]||a.mode||"–"),
    h("td",{},a.whitelist ?? "–"),
    h("td",{},a.unknown_24h ? h("span",{class:"badge b-HIGH"},a.unknown_24h) : "0"),
    h("td",{},a.events_24h), h("td",{class:"mono"},a.version||"–"),
    h("td",{title:fmt(a.last_seen)},ago(a.last_seen)))));

  // hodisalar
  const hosts = [...new Set(data.agents.map(a=>a.host))].sort();
  const sel = $("evHost"), cur = sel.value;
  sel.replaceChildren(h("option",{value:""},"Barcha kompyuterlar"), ...hosts.map(x=>h("option",{value:x},x)));
  sel.value = hosts.includes(cur) ? cur : "";
  const evs = data.events.filter(e => (evFilter==="all" || (e.severity!=="INFO" && e.event!=="DEVICE_DISCONNECTED"))
    && (!sel.value || e.host===sel.value));
  $("eventsEmpty").hidden = evs.length>0;
  $("events").replaceChildren(...evs.map(e => h("tr",{},
    h("td",{title:e.ts},fmt(e.ts)), h("td",{},e.host), h("td",{},EVENT[e.event]||e.event),
    h("td",{},e.name||"?", h("span",{class:"muted"}," ",e.class||"")), h("td",{},vp(e)),
    h("td",{},e.event==="DEVICE_DISCONNECTED"?h("span",{class:"badge b-off"},"–"):sev(e.severity)),
    h("td",{class:"mono"},e.action||""), h("td",{},e.username||""))));
}

async function decide(p, kind, btn){
  const name = p.name || (p.vid+":"+p.pid);
  if (kind==="d" && !confirm(name+" ("+p.host+") rad etilsinmi?")) return;
  btn.disabled = true;
  try { await api("/api/decide",{agent:p.agent_id,token:p.token,kind});
    toast("Buyruq yuborildi: "+p.host+" keyingi aloqada bajaradi"); refresh(); }
  catch(e){ toast("Xato: "+e.message); btn.disabled=false; }
}

async function loadAgent(id, quiet){
  openAgent = id;
  let d; try { d = await api("/api/computer?id="+encodeURIComponent(id)); } catch(e){ if(!quiet) toast("Xato: "+e.message); return; }
  const a = d.agent;
  $("dDot").className = "dot"+(a.online?" on":""); $("dTitle").textContent = a.host || a.id;
  const kv = (k,v) => h("div",{},h("b",{},k),v);
  $("dKv").replaceChildren(kv("Holat",a.online?"onlayn":"oflayn"), kv("Foydalanuvchi",a.username||"–"),
    kv("IP",h("span",{class:"mono"},a.ip||"–")), kv("Tizim",a.os||"–"), kv("Rejim",MODE[a.mode]||a.mode||"–"),
    kv("Whitelist",a.whitelist??"–"), kv("Versiya",a.version||"–"), kv("Oxirgi aloqa",ago(a.last_seen)),
    kv("Birinchi ulangan",fmt(a.first_seen)), kv("Agent ID",h("span",{class:"mono",style:"font-size:11px"},a.id)));
  $("dDevCount").textContent = d.devices.length;
  $("dDevices").replaceChildren(...d.devices.map(x => {
    const now = x.last_event==="DEVICE_DISCONNECTED" ? h("span",{class:"badge b-off"},"uzilgan") : h("span",{class:"badge b-ok"},"ulangan");
    const st = x.status==="ALLOWED" ? h("span",{class:"badge b-ok"},"ruxsat etilgan") : h("span",{class:"badge b-warn"},"begona");
    return h("tr",{}, h("td",{},x.name||"?"), h("td",{},x.class||""), h("td",{},vp(x)), h("td",{class:"mono"},x.serial||"–"),
      h("td",{},st), h("td",{},now), h("td",{},x.n), h("td",{title:fmt(x.last_seen)},ago(x.last_seen)));
  }));
  $("dEvents").replaceChildren(...d.events.map(e => h("tr",{},
    h("td",{},fmt(e.ts)), h("td",{},EVENT[e.event]||e.event), h("td",{},e.name||"?"," ",vp(e)),
    h("td",{},e.event==="DEVICE_DISCONNECTED"?"–":sev(e.severity)), h("td",{class:"mono"},e.action||""),
    h("td",{class:"wrap"},e.reason||""))));
  $("drawer").classList.add("open"); $("drawerBg").classList.add("open");
  if (location.hash !== "#pc="+id) history.replaceState(null, "", "#pc="+id);
}
function closeDrawer(){ openAgent=null; $("drawer").classList.remove("open"); $("drawerBg").classList.remove("open");
  if (location.hash) history.replaceState(null, "", location.pathname); }
$("dClose").addEventListener("click", closeDrawer);
$("drawerBg").addEventListener("click", closeDrawer);
document.addEventListener("keydown", e => { if (e.key==="Escape") closeDrawer(); });
$("dForget").addEventListener("click", async ()=>{
  if (!openAgent || !confirm("Kompyuter va uning barcha hodisalari paneldan o'chirilsinmi?\nAgent ishlayotgan bo'lsa, keyingi aloqada qayta paydo bo'ladi.")) return;
  try { await api("/api/forget",{agent:openAgent}); closeDrawer(); toast("O'chirildi"); refresh(); } catch(e){ toast("Xato: "+e.message); }
});
function openAcct(){ $("acctForm").reset(); $("acctErr").textContent=""; $("aUser").value = data ? data.admin : "";
  $("acctBg").hidden=false; $("aCur").focus(); }
function closeAcct(){ $("acctBg").hidden=true; $("acctForm").reset(); }
$("settings").addEventListener("click", openAcct);
$("acctCancel").addEventListener("click", closeAcct);
$("acctBg").addEventListener("click", e => { if (e.target === $("acctBg")) closeAcct(); });
document.addEventListener("keydown", e => { if (e.key==="Escape" && !$("acctBg").hidden) closeAcct(); });
$("acctForm").addEventListener("submit", async e=>{
  e.preventDefault(); $("acctErr").textContent="";
  const user=$("aUser").value.trim(), pw=$("aNew").value;
  if (pw !== $("aNew2").value){ $("acctErr").textContent="Yangi parollar mos emas"; return; }
  if (pw && pw.length < 8){ $("acctErr").textContent="Yangi parol kamida 8 belgi bo'lsin"; return; }
  if (data && user===data.admin && !pw){ $("acctErr").textContent="Hech narsa o'zgarmadi"; return; }
  $("acctSave").disabled=true;
  try { const r = await api("/api/account",{current:$("aCur").value,user,password:pw});
    closeAcct(); toast("Saqlandi. Login: "+r.user); refresh(); }
  catch(err){ if (err.message !== "401") $("acctErr").textContent = err.message; }
  finally { $("acctSave").disabled=false; }
});
$("agentQ").addEventListener("input", ()=> data && render());
$("evHost").addEventListener("change", ()=> data && render());
$("evSeg").addEventListener("click", e => { const f=e.target.dataset.f; if(!f) return; evFilter=f;
  for (const b of $("evSeg").children) b.classList.toggle("on", b.dataset.f===f); render(); });

refresh();
</script>
</body>
</html>
"""
