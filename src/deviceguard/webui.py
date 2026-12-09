"""Veb-panel sahifasi (bitta HTML: tashqi kutubxona va CDN yo'q, oflayn LAN'da ham ishlaydi)."""

PAGE = r"""<!doctype html>
<html lang="uz">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>DeviceGuard panel</title>
<style>
:root{
  --bg:#f5f6fa;--panel:#fff;--panel-2:#f7f8fb;--hover:#f0f2f7;--line:#e6e8ef;--text:#111827;--muted:#6b7280;
  --accent:#4f46e5;--accent-2:#6366f1;--accent-soft:#eef0ff;--accent-ink:#fff;
  --ok:#059669;--ok-bg:#e7f8f1;--warn:#c2410c;--warn-bg:#fff1e6;--bad:#dc2626;--bad-bg:#fdecec;--off:#9ca3af;
  --shadow:0 1px 2px rgba(17,24,39,.04),0 4px 16px rgba(17,24,39,.05);--radius:14px;--side:244px;
}
:root[data-theme=dark]{
  --bg:#0b0f17;--panel:#121826;--panel-2:#161d2d;--hover:#1b2335;--line:#232c3f;--text:#e8ecf4;--muted:#8b95a9;
  --accent:#818cf8;--accent-2:#a5b4fc;--accent-soft:#1f2342;--accent-ink:#0b0f17;
  --ok:#34d399;--ok-bg:#0f2a22;--warn:#fb923c;--warn-bg:#2d1c10;--bad:#f87171;--bad-bg:#2e1416;--off:#64748b;
  --shadow:0 1px 0 rgba(255,255,255,.02);
}
*{box-sizing:border-box}
html,body{overflow-x:hidden}
body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 Inter,system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
button{font:inherit;cursor:pointer;color:inherit}
a{color:var(--accent)}
.mono{font-family:ui-monospace,SFMono-Regular,Consolas,monospace;font-size:12.5px}
.muted{color:var(--muted)}
.ico{width:18px;height:18px;flex:none}
[hidden]{display:none!important}

/* tugmalar */
.btn{display:inline-flex;align-items:center;gap:7px;border:1px solid var(--line);background:var(--panel);padding:7px 13px;border-radius:9px;font-weight:500;transition:background .15s,border-color .15s}
.btn:hover{background:var(--hover)}
.btn.primary{background:var(--accent);border-color:var(--accent);color:var(--accent-ink)}
.btn.primary:hover{filter:brightness(1.08)}
.btn.ok{background:var(--ok);border-color:var(--ok);color:#fff}
.btn.bad{color:var(--bad);border-color:color-mix(in srgb,var(--bad) 40%,var(--line))}
.btn.bad:hover{background:var(--bad-bg)}
.btn.ghost{border-color:transparent;background:transparent}
.btn.ghost:hover{background:var(--hover)}
.btn.icon{padding:7px}
.btn:disabled{opacity:.5;cursor:default}

/* login */
#login{min-height:100vh;display:grid;grid-template-columns:1fr 1fr}
#login .hero{background:linear-gradient(135deg,#312e81,#4f46e5 55%,#7c3aed);color:#fff;padding:48px;display:flex;flex-direction:column;justify-content:space-between}
#login .hero h2{font-size:30px;line-height:1.2;margin:0 0 12px;max-width:420px}
#login .hero p{opacity:.85;max-width:420px;margin:0}
#login .hero ul{list-style:none;padding:0;margin:28px 0 0;display:grid;gap:10px;opacity:.92}
#login .hero li{display:flex;gap:10px;align-items:center}
#login .side{display:grid;place-items:center;padding:24px}
#login form{width:100%;max-width:370px}
#login h1{font-size:24px;margin:22px 0 4px}
.field{display:block;margin-top:16px}
.field span{display:block;font-size:13px;font-weight:500;margin-bottom:6px}
.field input,.field select{width:100%;font:inherit;padding:10px 12px;border:1px solid var(--line);border-radius:10px;background:var(--panel);color:var(--text);outline:none;transition:border-color .15s,box-shadow .15s}
.field input:focus{border-color:var(--accent);box-shadow:0 0 0 4px var(--accent-soft)}
#login .btn{width:100%;justify-content:center;margin-top:22px;padding:11px}
.err{color:var(--bad);font-size:13px;margin-top:10px;min-height:1em}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:16.5px;letter-spacing:-.01em}
.logo .mark{width:32px;height:32px;border-radius:9px;background:linear-gradient(135deg,var(--accent),#7c3aed);display:grid;place-items:center;color:#fff}
@media (max-width:860px){#login{grid-template-columns:1fr}#login .hero{display:none}}
/* hisobotlar */
.rfilters{display:flex;flex-wrap:wrap;gap:10px;align-items:flex-end}
.rfilters label{display:flex;flex-direction:column;gap:4px;font-size:12px;color:var(--muted)}
.rfilters input,.rfilters select{font:inherit;font-size:14px;padding:7px 11px;border:1px solid var(--line);border-radius:9px;background:var(--panel);color:var(--text);min-width:150px}
.rstats{grid-template-columns:repeat(4,minmax(0,1fr));margin:16px 0}
.rsec{margin-top:16px}
.rsec header .btn{padding:5px 10px;font-size:13px}
.more{padding:10px 18px;color:var(--muted);font-size:13px;border-top:1px solid var(--line)}
td.path{max-width:340px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.print-head{display:none}
@media print{
  .snow,.sidebar,.topbar,#mobnav,.rfilters,.noprint,.drawer,.drawer-bg,.toast{display:none!important}
  body{background:#fff!important;color:#000}
  #app.shell{display:block!important}.content{margin:0!important}main{padding:0!important;max-width:none}
  [data-view]:not([data-view="reports"]){display:none!important}
  .card,.stat{box-shadow:none!important;break-inside:avoid;border-color:#ccc}
  .print-head{display:block;margin-bottom:12px}
  td.path{white-space:normal;max-width:none}
}

/* qishki fon: CSS bilan yog'ayotgan qor (tashqi rasm yo'q) */
:root{--bg:#eef4fa;--snow:rgba(148,190,226,.75)}
:root[data-theme=dark]{--bg:#0a1220;--snow:rgba(255,255,255,.55)}
body{background:linear-gradient(180deg,color-mix(in srgb,var(--bg) 85%,#7fb3e0) 0,var(--bg) 420px) fixed var(--bg)}
.snow,#login .hero::before{content:"";position:fixed;inset:0;pointer-events:none;z-index:-1;
  background-image:radial-gradient(3px 3px at 20px 30px,var(--snow) 50%,transparent 52%),radial-gradient(2px 2px at 70px 140px,var(--snow) 50%,transparent 52%),radial-gradient(4px 4px at 150px 60px,var(--snow) 50%,transparent 52%),radial-gradient(2px 2px at 190px 190px,var(--snow) 50%,transparent 52%),radial-gradient(3px 3px at 110px 200px,var(--snow) 50%,transparent 52%),radial-gradient(2px 2px at 40px 100px,var(--snow) 50%,transparent 52%),radial-gradient(5px 5px at 60px 40px,var(--snow) 50%,transparent 52%),radial-gradient(3px 3px at 250px 120px,var(--snow) 50%,transparent 52%),radial-gradient(4px 4px at 160px 270px,var(--snow) 50%,transparent 52%),radial-gradient(3px 3px at 300px 300px,var(--snow) 50%,transparent 52%),radial-gradient(6px 6px at 20px 220px,var(--snow) 50%,transparent 52%);
  background-size:220px 220px,220px 220px,220px 220px,220px 220px,220px 220px,220px 220px,330px 330px,330px 330px,330px 330px,330px 330px,330px 330px;
  animation:snow 30s linear infinite;opacity:.8}
@keyframes snow{from{background-position:0 0}to{background-position:40px 660px,40px 660px,40px 660px,40px 660px,40px 660px,40px 660px,-30px 660px,-30px 660px,-30px 660px,-30px 660px,-30px 660px}}
#login .hero{position:relative;overflow:hidden;isolation:isolate;background:linear-gradient(165deg,#0b2545 0,#13406f 45%,#2b6cb0 80%,#7fb8e6 100%)}
#login .hero::before{position:absolute;z-index:-1;--snow:rgba(255,255,255,.85);animation-duration:22s;opacity:1}
#login .hero::after{content:"";position:absolute;left:-10%;right:-10%;bottom:-60px;height:170px;z-index:-1;
  background:radial-gradient(60% 100% at 30% 100%,#f8fbff 60%,transparent 61%),radial-gradient(55% 90% at 80% 100%,#e3eef9 60%,transparent 61%)}
#login .hero small{color:#13406f;opacity:.8!important}
@media (prefers-reduced-motion:reduce){.snow,#login .hero::before{animation:none}}


/* karkas */
.shell{display:grid;grid-template-columns:var(--side) 1fr;min-height:100vh}
.sidebar{position:sticky;top:0;height:100vh;background:var(--panel);border-right:1px solid var(--line);padding:18px 12px;display:flex;flex-direction:column;gap:4px}
.sidebar .logo{padding:4px 10px 18px}
.nav{display:flex;align-items:center;gap:11px;padding:9px 11px;border-radius:10px;color:var(--muted);text-decoration:none;font-weight:500;border:0;background:none;width:100%;text-align:left}
.nav:hover{background:var(--hover);color:var(--text)}
.nav.on{background:var(--accent-soft);color:var(--accent)}
.nav .n{margin-left:auto;background:var(--bad);color:#fff;border-radius:999px;font-size:11.5px;padding:0 7px;font-weight:600;min-width:20px;text-align:center}
.nav .n.soft{background:var(--panel-2);color:var(--muted);border:1px solid var(--line)}
.sidebar .sp{flex:1}
.me{display:flex;align-items:center;gap:10px;padding:10px;border-top:1px solid var(--line);margin-top:8px}
.avatar{width:34px;height:34px;border-radius:50%;background:var(--accent-soft);color:var(--accent);display:grid;place-items:center;font-weight:700;text-transform:uppercase;flex:none}
.me .who{min-width:0;flex:1}
.me .who b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.me .who small{color:var(--muted)}
.content{min-width:0}
.topbar{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 85%,transparent);backdrop-filter:blur(10px);border-bottom:1px solid var(--line)}
.topbar .in{max-width:1320px;margin:0 auto;padding:14px 28px;display:flex;align-items:center;gap:12px}
.topbar h1{font-size:19px;margin:0;letter-spacing:-.01em}
.topbar .sp{flex:1}
.live{display:flex;align-items:center;gap:7px;color:var(--muted);font-size:12.5px;padding:5px 10px;border:1px solid var(--line);border-radius:999px;background:var(--panel)}
main{max-width:1320px;margin:0 auto;padding:24px 28px 64px}

/* kartalar */
.grid{display:grid;gap:16px}
.stats{grid-template-columns:repeat(4,minmax(0,1fr));margin-bottom:16px}
.stat{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);padding:16px 18px;box-shadow:var(--shadow);display:flex;gap:14px;align-items:flex-start}
.stat .ic{width:40px;height:40px;border-radius:11px;display:grid;place-items:center;flex:none}
.stat .k{color:var(--muted);font-size:13px}
.stat .v{font-size:28px;font-weight:700;letter-spacing:-.02em;font-variant-numeric:tabular-nums;line-height:1.2}
.stat .v small{font-size:15px;color:var(--muted);font-weight:500}
.ic.blue{background:var(--accent-soft);color:var(--accent)}.ic.green{background:var(--ok-bg);color:var(--ok)}
.ic.orange{background:var(--warn-bg);color:var(--warn)}.ic.red{background:var(--bad-bg);color:var(--bad)}
.stat.alert{border-color:color-mix(in srgb,var(--bad) 45%,var(--line))}
.stat.alert .v{color:var(--bad)}
.card{background:var(--panel);border:1px solid var(--line);border-radius:var(--radius);box-shadow:var(--shadow);overflow:hidden;min-width:0}
.card>header{padding:14px 18px;display:flex;align-items:center;gap:10px;flex-wrap:wrap;border-bottom:1px solid var(--line)}
.card>header h2{margin:0;font-size:15px;font-weight:650}
.card>header .sp{flex:1}
.card .pad{padding:16px 18px}
.two{grid-template-columns:minmax(0,1.6fr) minmax(0,1fr)}
.count{background:var(--panel-2);border:1px solid var(--line);border-radius:999px;padding:0 8px;font-size:12px;color:var(--muted);font-weight:500}
.empty{padding:36px 16px;color:var(--muted);text-align:center}
.empty .big{font-size:15px;color:var(--text);font-weight:600;margin:8px 0 2px}
.empty svg{color:var(--off)}
.link{background:none;border:0;color:var(--accent);font-weight:500;padding:0}

/* grafik */
.chart{display:flex;align-items:flex-end;gap:4px;height:150px;padding-top:8px}
.chart .col{flex:1;display:flex;flex-direction:column-reverse;height:100%;position:relative;border-radius:5px 5px 2px 2px;min-width:0}
.chart .col:hover{background:var(--hover)}
.chart .a{background:var(--accent);opacity:.75;border-radius:4px 4px 2px 2px}
.chart .b{background:var(--bad);border-radius:4px 4px 0 0}
.chart .col:hover .a{opacity:1}
.axis{display:flex;justify-content:space-between;color:var(--muted);font-size:11.5px;margin-top:6px}
.legend{display:flex;gap:14px;font-size:12.5px;color:var(--muted)}
.legend i{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:6px;vertical-align:-1px}
.tip{position:fixed;z-index:30;background:var(--text);color:var(--bg);font-size:12px;padding:6px 9px;border-radius:7px;pointer-events:none;white-space:nowrap}

/* jadval */
.tw{overflow-x:auto}
table{width:100%;border-collapse:collapse}
th,td{text-align:left;padding:11px 14px;border-bottom:1px solid var(--line);white-space:nowrap;vertical-align:middle}
th{font-size:12px;font-weight:600;color:var(--muted);background:var(--panel-2);text-transform:uppercase;letter-spacing:.03em}
tbody tr:last-child td{border-bottom:0}
tr.click{cursor:pointer}
tr.click:hover td{background:var(--hover)}
td.wrap{white-space:normal;min-width:200px}
.host{display:flex;align-items:center;gap:11px}
.pcico{width:34px;height:34px;border-radius:9px;background:var(--panel-2);border:1px solid var(--line);display:grid;place-items:center;color:var(--muted);flex:none;position:relative}
.pcico .st{position:absolute;right:-3px;bottom:-3px;width:11px;height:11px;border-radius:50%;background:var(--off);border:2px solid var(--panel)}
.pcico .st.on{background:var(--ok)}
.dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--off);margin-right:7px;vertical-align:middle}
.dot.on{background:var(--ok);box-shadow:0 0 0 3px var(--ok-bg)}
.badge{display:inline-flex;align-items:center;gap:5px;padding:2px 9px;border-radius:999px;font-size:12px;font-weight:600}
.b-INFO,.b-ok{background:var(--ok-bg);color:var(--ok)}
.b-HIGH,.b-warn{background:var(--warn-bg);color:var(--warn)}
.b-CRITICAL,.b-bad{background:var(--bad-bg);color:var(--bad)}
.b-off{background:var(--panel-2);color:var(--muted);border:1px solid var(--line)}
.b-acc{background:var(--accent-soft);color:var(--accent)}

/* tasdiq kartalari */
.reqs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(340px,100%),1fr));gap:14px;padding:16px}
.req{border:1px solid var(--line);border-radius:12px;padding:16px;background:var(--panel);position:relative;overflow:hidden}
.req::before{content:"";position:absolute;inset:0 auto 0 0;width:4px;background:var(--warn)}
.req.CRITICAL::before{background:var(--bad)}
.req h3{margin:0 0 2px;font-size:15px;display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.req dl{display:grid;grid-template-columns:auto 1fr;gap:4px 14px;margin:12px 0 14px;font-size:13px}
.req dt{color:var(--muted)}
.req dd{margin:0;overflow-wrap:anywhere}
.req .acts{display:flex;gap:8px;flex-wrap:wrap}
.mini{display:flex;align-items:center;gap:12px;padding:12px 18px;border-bottom:1px solid var(--line)}
.mini:last-child{border-bottom:0}
.mini .t{min-width:0;flex:1}
.mini .t b{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mini .t small{color:var(--muted)}

/* filtrlar */
.filters{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.search{position:relative}
.search svg{position:absolute;left:10px;top:50%;transform:translateY(-50%);color:var(--muted);width:16px;height:16px}
.filters input,.filters select{font:inherit;padding:7px 11px;border:1px solid var(--line);border-radius:9px;background:var(--panel);color:var(--text);outline:none}
.search input{padding-left:32px;width:260px}
.filters input:focus{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}
.seg{display:inline-flex;background:var(--panel-2);border:1px solid var(--line);border-radius:9px;padding:2px}
.seg button{border:0;background:none;color:var(--muted);padding:5px 11px;border-radius:7px;font-weight:500}
.seg button.on{background:var(--panel);color:var(--text);box-shadow:0 1px 2px rgba(0,0,0,.08)}

/* drawer */
.drawer-bg{position:fixed;inset:0;background:rgba(8,11,20,.5);backdrop-filter:blur(2px);z-index:10;display:none}
.drawer-bg.open{display:block}
.drawer{position:fixed;top:0;right:0;bottom:0;width:min(900px,100%);background:var(--bg);z-index:11;overflow:auto;transform:translateX(100%);transition:transform .22s ease}
.drawer.open{transform:none;box-shadow:-10px 0 40px rgba(0,0,0,.15)}
.drawer .dh{position:sticky;top:0;z-index:2;background:var(--panel);border-bottom:1px solid var(--line);padding:16px 20px;display:flex;align-items:center;gap:12px}
.drawer .dh h2{margin:0;font-size:18px}
.drawer .db{padding:20px;display:grid;gap:16px}
.kv{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px}
.kv div{background:var(--panel);border:1px solid var(--line);border-radius:11px;padding:10px 13px}
.kv b{display:block;font-size:12px;color:var(--muted);font-weight:500}

/* profil */
.form-card{max-width:560px}
.form-card .acts{display:flex;gap:8px;justify-content:flex-end;margin-top:20px}
.row2{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.hint{font-size:12.5px;color:var(--muted);margin-top:4px}
.meter{height:5px;border-radius:5px;background:var(--panel-2);margin-top:8px;overflow:hidden}
.meter i{display:block;height:100%;width:0;transition:width .2s,background .2s}

/* guruhlar */
.groups{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(380px,100%),1fr));gap:16px}
.grp header .gname{font-size:15.5px;font-weight:650;margin:0}
.grp .meta{color:var(--muted);font-size:12.5px}
.codebox{display:flex;flex-direction:column;align-items:stretch;gap:10px;background:var(--accent-soft);border:1px dashed color-mix(in srgb,var(--accent) 50%,transparent);border-radius:12px;padding:12px 14px;margin-top:10px}
.codebox .code{font:700 24px/1.1 ui-monospace,SFMono-Regular,Consolas,monospace;letter-spacing:.12em;color:var(--accent);white-space:nowrap}
.codebox .acts{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.grp header{flex-wrap:wrap;row-gap:6px}
a.btn{text-decoration:none;color:inherit}
.codebox .left{flex:1;min-width:0}
.codebox small{display:block;color:var(--muted);margin-top:3px}
.inline{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.inline input,.inline select{font:inherit;padding:7px 11px;border:1px solid var(--line);border-radius:9px;background:var(--panel);color:var(--text)}
.steps{margin:0;padding-left:20px;color:var(--muted);font-size:13px;display:grid;gap:4px}
.modal-bg{position:fixed;inset:0;background:rgba(8,11,20,.5);z-index:15;display:grid;place-items:center;padding:16px}
.modal{width:100%;max-width:420px;background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:24px;box-shadow:0 20px 50px rgba(0,0,0,.25)}
.modal h2{margin:0 0 4px;font-size:17px}
.modal .acts{display:flex;gap:8px;justify-content:flex-end;margin-top:20px}
.switch{color:var(--muted);font-size:13.5px;margin-top:16px;text-align:center}
/* telegram */
.tgbox{border:1px solid var(--line);border-radius:12px;padding:14px;margin-top:16px;background:var(--panel)}
.tgbox .st{font-size:13px;color:var(--muted);margin:8px 0 0}
.tgbox .st.ok{color:var(--ok)}
.tgbtn{display:inline-flex;align-items:center;justify-content:center;gap:8px;width:100%;padding:10px;border-radius:10px;background:#229ED9;color:#fff;text-decoration:none;font-weight:600;margin-top:10px}
.tgbtn:hover{filter:brightness(1.07)}
.otp{display:flex;gap:8px;margin-top:10px}
.otp input{flex:1;min-width:0;font:600 20px/1 ui-monospace,Consolas,monospace;letter-spacing:.35em;text-align:center;padding:9px;border:1px solid var(--line);border-radius:10px;background:var(--panel);color:var(--text)}
.otp input:focus{outline:none;border-color:var(--accent);box-shadow:0 0 0 4px var(--accent-soft)}
.linkrow{display:flex;justify-content:space-between;margin-top:10px;font-size:13px}
.toast{position:fixed;bottom:22px;left:50%;transform:translate(-50%,10px);background:var(--text);color:var(--bg);padding:10px 16px;border-radius:10px;z-index:40;opacity:0;transition:opacity .2s,transform .2s;pointer-events:none;box-shadow:0 8px 30px rgba(0,0,0,.2)}
.toast.show{opacity:1;transform:translate(-50%,0)}

.mobnav{display:none}
@media (max-width:1100px){.stats{grid-template-columns:repeat(2,minmax(0,1fr))}.two{grid-template-columns:1fr}}
@media (max-width:800px){
  .shell{grid-template-columns:1fr}.sidebar{display:none}
  .topbar .in{padding:12px 16px}main{padding:16px 16px 90px}
  .live span:last-child{display:none}
  .search input{width:100%}.search{flex:1}
  .mobnav{display:flex;position:fixed;bottom:0;left:0;right:0;z-index:9;background:var(--panel);border-top:1px solid var(--line);padding:6px 6px calc(6px + env(safe-area-inset-bottom))}
  .mobnav .nav{flex-direction:column;gap:2px;font-size:11px;padding:6px 2px;align-items:center;text-align:center;position:relative}
  .mobnav .nav .n{position:absolute;top:0;right:calc(50% - 22px);margin:0}
  .row2{grid-template-columns:1fr}
}
@media (max-width:480px){.stats{grid-template-columns:1fr 1fr;gap:10px}.stat{padding:12px;gap:10px}.stat .ic{display:none}.stat .v{font-size:23px}}

/* ===== DeviceGuard: ko'k + kumush mavzu (fayl oxirida, shuning uchun hamma narsani bosib o'tadi) ===== */
:root{
  --bg:#e9eff8;--panel:rgba(255,255,255,.82);--panel-2:#eef3fa;--hover:#e3ecf8;--line:#cdd7e6;
  --text:#0d1b33;--muted:#5b6b86;--accent:#1d63e8;--accent-2:#38a8ff;--accent-soft:#dcebff;--accent-ink:#fff;
  --silver:linear-gradient(135deg,#ffffff 0%,#dfe6f1 35%,#b8c4d6 60%,#f3f6fb 100%);
  --metal:linear-gradient(135deg,#f7f9fc,#c5d0e0 50%,#eef2f8);
  --glow:0 0 0 1px rgba(29,99,232,.15),0 12px 34px rgba(29,99,232,.16);
  --shadow:0 1px 0 rgba(255,255,255,.9) inset,0 8px 28px rgba(26,52,98,.10);--radius:16px;
}
:root[data-theme=dark]{
  --bg:#050b17;--panel:rgba(16,28,52,.72);--panel-2:#0d1830;--hover:#15233f;--line:#25365a;
  --text:#e8eefb;--muted:#92a3c4;--accent:#5aa9ff;--accent-2:#9fd2ff;--accent-soft:#12284a;--accent-ink:#06101f;
  --silver:linear-gradient(135deg,#f2f6fc 0%,#b9c6dc 45%,#8796b1 70%,#e3eaf6 100%);
  --metal:linear-gradient(135deg,#dfe7f4,#8b9ab6 55%,#c9d4e8);
  --glow:0 0 0 1px rgba(90,169,255,.28),0 12px 40px rgba(60,140,255,.22);
  --shadow:0 1px 0 rgba(255,255,255,.05) inset,0 10px 34px rgba(0,0,0,.45);
}
body{background:var(--bg) fixed;font-family:Inter,"Segoe UI",system-ui,sans-serif}
/* jonli fon: sekin suzuvchi ko'k nur + nozik to'r */
.snow{position:fixed;inset:0;z-index:-1;pointer-events:none;opacity:1;animation:none;overflow:hidden;
  background:
   linear-gradient(rgba(29,99,232,.05) 1px,transparent 1px) 0 0/44px 44px,
   linear-gradient(90deg,rgba(29,99,232,.05) 1px,transparent 1px) 0 0/44px 44px;
  mask-image:radial-gradient(ellipse at 50% 20%,#000 30%,transparent 80%)}
.snow::before,.snow::after{content:"";position:absolute;width:60vmax;height:60vmax;border-radius:50%;filter:blur(90px);opacity:.55;animation:drift 26s ease-in-out infinite alternate}
.snow::before{left:-15vmax;top:-20vmax;background:radial-gradient(circle,#4c8dff,transparent 65%)}
.snow::after{right:-18vmax;bottom:-25vmax;background:radial-gradient(circle,#b9c7de,transparent 65%);animation-duration:34s}
:root[data-theme=dark] .snow::before{background:radial-gradient(circle,#1f5fe0,transparent 65%);opacity:.5}
:root[data-theme=dark] .snow::after{background:radial-gradient(circle,#51648a,transparent 65%);opacity:.4}
@keyframes drift{to{transform:translate(8vmax,6vmax) scale(1.15)}}

.logo .mark{background:var(--silver);color:#143a86;box-shadow:0 2px 10px rgba(29,99,232,.35),0 0 0 1px rgba(255,255,255,.6) inset}
.logo{background:linear-gradient(90deg,var(--text),var(--accent));-webkit-background-clip:text;background-clip:text}
.logo .mark{-webkit-text-fill-color:initial}

/* yon panel: shishasimon */
.sidebar{background:linear-gradient(180deg,var(--panel),color-mix(in srgb,var(--panel) 70%,var(--accent-soft)));backdrop-filter:blur(16px);border-right:1px solid var(--line)}
.nav{position:relative;transition:background .2s,color .2s,transform .2s}
.nav:hover{transform:translateX(3px)}
.nav.on{background:linear-gradient(90deg,var(--accent-soft),transparent);color:var(--accent);font-weight:600}
.nav.on::before{content:"";position:absolute;left:-12px;top:20%;bottom:20%;width:4px;border-radius:0 4px 4px 0;background:linear-gradient(var(--accent-2),var(--accent));box-shadow:0 0 12px var(--accent)}
.avatar{background:var(--silver);color:#143a86}
.topbar{background:color-mix(in srgb,var(--bg) 70%,transparent);backdrop-filter:blur(16px) saturate(1.4);border-bottom:1px solid var(--line)}
.topbar h1{background:linear-gradient(90deg,var(--text),var(--accent));-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.live{background:var(--panel);backdrop-filter:blur(8px)}
.live .dot.on{animation:ping 2s infinite}
@keyframes ping{70%{box-shadow:0 0 0 7px transparent}}

/* kartalar: kumush hoshiya + jonli kirish */
.card,.stat,.req,.kv div,.modal,.tgbox{background:var(--panel);backdrop-filter:blur(14px);border:1px solid var(--line);box-shadow:var(--shadow);border-top:1px solid color-mix(in srgb,#fff 55%,var(--line))}
.card,.stat{animation:rise .6s cubic-bezier(.2,.7,.2,1) both}
.stats .stat:nth-child(2){animation-delay:.07s}.stats .stat:nth-child(3){animation-delay:.14s}.stats .stat:nth-child(4){animation-delay:.21s}
@keyframes rise{from{opacity:0;transform:translateY(16px) scale(.98)}}
.stat{position:relative;overflow:hidden;transition:transform .25s,box-shadow .25s}
.stat::after{content:"";position:absolute;right:-30px;top:-30px;width:110px;height:110px;border-radius:50%;background:radial-gradient(circle,var(--accent-soft),transparent 70%);opacity:.9}
.stat:hover,.card.grp:hover,.req:hover{transform:translateY(-4px);box-shadow:var(--glow)}
.stat .ic{background:var(--silver)!important;color:var(--accent)!important;box-shadow:0 1px 0 #fff inset,0 4px 12px rgba(29,99,232,.2)}
.stat .ic.red{color:var(--bad)!important}.stat .ic.green{color:var(--ok)!important}.stat .ic.orange{color:var(--warn)!important}
.stat .v{background:linear-gradient(180deg,var(--text),color-mix(in srgb,var(--text) 55%,var(--accent)));-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.stat.alert .v{background:none;-webkit-text-fill-color:var(--bad)}
.card>header{background:linear-gradient(90deg,color-mix(in srgb,var(--accent-soft) 60%,transparent),transparent 70%)}
.card>header h2{letter-spacing:-.01em}

/* tugmalar */
.btn{background:var(--panel);border-color:var(--line);position:relative;overflow:hidden;transition:transform .15s,box-shadow .2s,background .2s}
.btn:hover{transform:translateY(-1px);box-shadow:0 6px 16px rgba(29,99,232,.15)}
.btn.primary{background:linear-gradient(135deg,var(--accent-2),var(--accent) 60%,#1446b8);border-color:transparent;color:#fff;box-shadow:0 6px 18px rgba(29,99,232,.38),0 1px 0 rgba(255,255,255,.35) inset}
.btn.primary::after{content:"";position:absolute;inset:0;background:linear-gradient(110deg,transparent 30%,rgba(255,255,255,.45) 50%,transparent 70%);transform:translateX(-120%);transition:transform .7s}
.btn.primary:hover::after{transform:translateX(120%)}
:root[data-theme=dark] .btn.primary{color:#04101f}
.badge{backdrop-filter:blur(4px)}
.b-CRITICAL,.b-bad{animation:none}

/* jadvallar */
th{background:linear-gradient(180deg,var(--panel-2),transparent);color:var(--muted)}
tbody tr{transition:background .15s}
tbody tr:hover td{background:color-mix(in srgb,var(--accent-soft) 55%,transparent)}
.pcico{background:var(--silver);color:var(--accent)}
.chart .a{background:linear-gradient(180deg,var(--accent-2),var(--accent));opacity:.9;transition:filter .2s,transform .2s;transform-origin:bottom}
.chart .col:hover .a{filter:brightness(1.15) drop-shadow(0 0 6px var(--accent))}
.chart .b{background:linear-gradient(180deg,#ff8a9b,var(--bad))}
.chart .col{animation:grow .8s cubic-bezier(.2,.7,.2,1) both}
@keyframes grow{from{transform:scaleY(0)}}
.codebox{background:linear-gradient(135deg,var(--accent-soft),transparent);border-style:solid;border-color:var(--line)}
.codebox .code{background:linear-gradient(90deg,var(--accent),var(--accent-2));-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.drawer,.drawer .dh{background:color-mix(in srgb,var(--bg) 92%,var(--accent-soft))}
.seg button.on{background:var(--silver);color:#143a86}
.search input:focus,.field input:focus,.field select:focus{border-color:var(--accent);box-shadow:0 0 0 4px var(--accent-soft)}

/* kirish sahifasi */
#login{background:transparent}
#login .hero{background:linear-gradient(160deg,#030a1a 0%,#0b2a66 45%,#1d63e8 100%);position:relative;overflow:hidden;isolation:isolate}
#login .hero::before{content:"";position:absolute;inset:0;z-index:-1;animation:none;opacity:1;
  background:radial-gradient(circle at 80% 15%,rgba(185,199,222,.35),transparent 40%),
  linear-gradient(rgba(255,255,255,.06) 1px,transparent 1px) 0 0/38px 38px,linear-gradient(90deg,rgba(255,255,255,.06) 1px,transparent 1px) 0 0/38px 38px}
#login .hero::after{content:"";position:absolute;width:520px;height:520px;right:-180px;bottom:-200px;border-radius:50%;z-index:-1;left:auto;
  border:1px solid rgba(255,255,255,.25);box-shadow:0 0 0 70px rgba(255,255,255,.04),0 0 0 140px rgba(255,255,255,.03);background:none;height:520px;animation:spin 60s linear infinite}
@keyframes spin{to{transform:rotate(360deg)}}
#login .hero h2{font-size:34px;background:linear-gradient(90deg,#fff,#c9d6ec);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
#login .hero small{color:#c9d6ec}
#login .hero .logo{color:#fff;-webkit-text-fill-color:#fff}
#login .side{background:color-mix(in srgb,var(--bg) 80%,transparent);backdrop-filter:blur(10px)}
#login form{background:var(--panel);border:1px solid var(--line);border-radius:22px;padding:34px 30px;box-shadow:var(--glow);animation:rise .7s both}
#backIntro{margin-top:14px;background:none;border:0;color:var(--muted);cursor:pointer;width:100%}
#backIntro:hover{color:var(--accent)}

/* ===== TANISHTIRUV SAHIFASI ===== */
#intro{position:relative;color:var(--text)}
#intro .wrap{max-width:1180px;margin:0 auto;padding:0 24px}
.inav{position:sticky;top:0;z-index:20;backdrop-filter:blur(16px) saturate(1.5);background:color-mix(in srgb,var(--bg) 72%,transparent);border-bottom:1px solid var(--line)}
.inav .wrap{display:flex;align-items:center;gap:22px;height:66px}
.inav nav{display:flex;gap:6px;margin-left:auto}
.inav nav a{padding:8px 13px;border-radius:9px;color:var(--muted);text-decoration:none;font-weight:500;transition:.2s}
.inav nav a:hover{background:var(--hover);color:var(--text)}
@media(max-width:760px){.inav nav{display:none}.inav .wrap>.btn.primary{margin-left:auto}}
.ihero{padding:76px 0 40px;display:grid;grid-template-columns:1.05fr .95fr;gap:36px;align-items:center}
@media(max-width:900px){.ihero{grid-template-columns:1fr;padding-top:40px}}
.pill{display:inline-flex;gap:8px;align-items:center;padding:6px 13px;border-radius:999px;background:var(--silver);color:#143a86;font-weight:600;font-size:13px;box-shadow:0 2px 10px rgba(29,99,232,.15)}
.pill i{width:8px;height:8px;border-radius:50%;background:#16a34a;animation:ping 2s infinite}
.ihero h1{font-size:clamp(32px,4.6vw,52px);line-height:1.06;letter-spacing:-.03em;margin:18px 0 16px}
.grad{background:linear-gradient(90deg,var(--accent),var(--accent-2) 50%,#9aa9c4);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.rot{display:inline;border-right:3px solid var(--accent);padding-right:4px;animation:caret 1s steps(1) infinite}
@keyframes caret{50%{border-color:transparent}}
.ihero p.lead{font-size:18px;color:var(--muted);max-width:560px;margin:0 0 26px}
.ictas{display:flex;gap:12px;flex-wrap:wrap}
.btn.lg{padding:13px 24px;font-size:15.5px;border-radius:12px}
.trust{display:flex;gap:22px;margin-top:30px;flex-wrap:wrap;color:var(--muted);font-size:13.5px}
.trust span{display:flex;align-items:center;gap:7px}
.trust svg{color:var(--accent)}
/* sahna: kompyuter + USB */
.stage{position:relative;aspect-ratio:1/.92;border-radius:28px;background:linear-gradient(160deg,var(--panel),color-mix(in srgb,var(--accent-soft) 70%,transparent));border:1px solid var(--line);box-shadow:var(--glow);overflow:hidden;backdrop-filter:blur(14px)}
.stage::before{content:"";position:absolute;inset:0;background:radial-gradient(circle at 50% 38%,rgba(56,168,255,.28),transparent 55%)}
.pcbox{position:absolute;left:50%;top:13%;transform:translateX(-50%);width:62%}
.pcbox .scr{aspect-ratio:16/10;border-radius:14px 14px 4px 4px;background:linear-gradient(160deg,#0b1d44,#14397f);border:5px solid #aeb9cc;box-shadow:0 0 0 1px #fff inset,0 20px 40px rgba(10,30,80,.35);position:relative;overflow:hidden;display:grid;place-items:center;color:#fff}
.pcbox .base{height:12px;width:122%;margin-left:-11%;border-radius:0 0 14px 14px;background:var(--metal);box-shadow:0 8px 18px rgba(10,30,80,.25)}
.scan{position:absolute;left:0;right:0;height:34%;background:linear-gradient(180deg,transparent,rgba(120,200,255,.45),transparent);animation:scan 2.4s linear infinite}
@keyframes scan{from{top:-34%}to{top:100%}}
.verdict{position:relative;z-index:1;text-align:center;font-weight:700;transition:.3s}
.verdict svg{width:44px;height:44px;display:block;margin:0 auto 6px}
.verdict small{display:block;font-weight:500;opacity:.8;font-size:12px}
.verdict.ok{color:#6ff0b4}.verdict.bad{color:#ff8da0}.verdict.wait{color:#bcd8ff}
.usb{position:absolute;left:50%;bottom:4%;width:64px;transform:translateX(-50%);transition:transform 1s cubic-bezier(.3,.8,.2,1)}
.usb .body{height:74px;border-radius:10px 10px 14px 14px;background:var(--silver);border:1px solid #9aa8c0;box-shadow:0 8px 18px rgba(10,30,80,.3);position:relative}
.usb .body::after{content:"";position:absolute;left:14px;right:14px;top:14px;height:8px;border-radius:4px;background:#1d63e8;opacity:.8}
.usb .plug{height:26px;margin:0 12px;background:linear-gradient(180deg,#e8eef8,#9aa8c0);border-radius:4px 4px 0 0}
.stage.go .usb{transform:translate(-50%,-62px)}
.chip{position:absolute;padding:8px 13px;border-radius:12px;background:var(--panel);border:1px solid var(--line);box-shadow:var(--shadow);font-size:12.5px;font-weight:600;display:flex;gap:7px;align-items:center;animation:bob 5s ease-in-out infinite;backdrop-filter:blur(10px)}
.chip.c1{left:4%;bottom:7%}.chip.c2{right:4%;bottom:7%;animation-delay:-1.5s}.chip.c3{right:5%;top:3%;animation-delay:-3s}
.chip i{width:8px;height:8px;border-radius:50%;background:var(--ok)}.chip.c2 i{background:var(--bad)}.chip.c3 i{background:var(--accent)}
@keyframes bob{50%{transform:translateY(-9px)}}
/* bo'limlar */
.isec{padding:78px 0}
.isec h2{font-size:clamp(26px,3.6vw,40px);letter-spacing:-.02em;margin:0 0 10px;text-align:center}
.isec .sub{color:var(--muted);text-align:center;max-width:620px;margin:0 auto 42px;font-size:16.5px}
.eyebrow{display:block;text-align:center;color:var(--accent);font-weight:700;letter-spacing:.14em;text-transform:uppercase;font-size:12px;margin-bottom:10px}
.hin{animation:rise .9s cubic-bezier(.2,.7,.2,1) both}.hin+.hin{animation-delay:.15s}
.rev{opacity:0;transform:translateY(26px);transition:opacity .8s,transform .8s cubic-bezier(.2,.7,.2,1)}
.rev.in{opacity:1;transform:none}
/* sinov maydoni */
.sim{display:grid;grid-template-columns:.9fr 1.1fr;gap:20px}
@media(max-width:860px){.sim{grid-template-columns:1fr}}
.sim .picks{display:grid;gap:12px;align-content:start}
.pick{display:flex;gap:14px;align-items:center;text-align:left;padding:16px;border-radius:16px;border:1px solid var(--line);background:var(--panel);cursor:pointer;transition:.25s;font:inherit;color:var(--text)}
.pick:hover{transform:translateX(5px);box-shadow:var(--glow)}
.pick.on{border-color:var(--accent);box-shadow:var(--glow);background:linear-gradient(90deg,var(--accent-soft),var(--panel))}
.pick .em{width:46px;height:46px;border-radius:13px;background:var(--silver);display:grid;place-items:center;font-size:22px;flex:none}
.pick b{display:block}.pick small{color:var(--muted)}
.flow{padding:24px;border-radius:20px;background:var(--panel);border:1px solid var(--line);box-shadow:var(--shadow);min-height:330px}
.flow ol{list-style:none;margin:0;padding:0;display:grid;gap:12px}
.flow li{display:flex;gap:13px;align-items:flex-start;padding:12px 14px;border-radius:12px;background:var(--panel-2);border:1px solid transparent;opacity:.35;transform:translateX(-8px);transition:.45s}
.flow li.show{opacity:1;transform:none;border-color:var(--line)}
.flow li .n{width:26px;height:26px;border-radius:50%;background:var(--silver);color:#143a86;font-weight:700;display:grid;place-items:center;flex:none;font-size:13px}
.flow li.bad .n{background:linear-gradient(135deg,#ffb3bf,#e0334f);color:#fff}
.flow li.good .n{background:linear-gradient(135deg,#9af0c6,#0f9f62);color:#fff}
.flow li small{display:block;color:var(--muted)}
/* qadamlar */
.steps4{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;position:relative}
@media(max-width:900px){.steps4{grid-template-columns:1fr 1fr}}@media(max-width:520px){.steps4{grid-template-columns:1fr}}
.st4{padding:24px 20px;border-radius:20px;background:var(--panel);border:1px solid var(--line);box-shadow:var(--shadow);position:relative;transition:.3s}
.st4:hover{transform:translateY(-6px);box-shadow:var(--glow)}
.st4 .big{font-size:44px;font-weight:800;line-height:1;background:linear-gradient(135deg,var(--accent-2),var(--accent) 55%,#7f90ad);-webkit-background-clip:text;background-clip:text;-webkit-text-fill-color:transparent}
.st4 h3{margin:10px 0 6px}.st4 p{margin:0;color:var(--muted)}
/* imkoniyatlar */
.feat{display:grid;grid-template-columns:repeat(3,1fr);gap:18px}
@media(max-width:900px){.feat{grid-template-columns:1fr 1fr}}@media(max-width:560px){.feat{grid-template-columns:1fr}}
.ft{padding:24px;border-radius:20px;background:var(--panel);border:1px solid var(--line);box-shadow:var(--shadow);transition:.3s;position:relative;overflow:hidden}
.ft::before{content:"";position:absolute;inset:0;background:radial-gradient(circle at var(--mx,50%) var(--my,0%),rgba(56,168,255,.22),transparent 55%);opacity:0;transition:.3s}
.ft:hover::before{opacity:1}.ft:hover{transform:translateY(-6px);box-shadow:var(--glow)}
.ft .ic2{width:50px;height:50px;border-radius:15px;background:var(--silver);display:grid;place-items:center;color:var(--accent);margin-bottom:14px;box-shadow:0 1px 0 #fff inset,0 6px 14px rgba(29,99,232,.2)}
.ft .ic2 .ico{width:26px;height:26px}.ft h3{margin:0 0 6px;position:relative}.ft p{margin:0;color:var(--muted);position:relative}
/* platformalar + FAQ */
.plat{display:flex;gap:16px;justify-content:center;flex-wrap:wrap}
.plat div{padding:14px 24px;border-radius:14px;background:var(--silver);color:#143a86;font-weight:700;box-shadow:var(--shadow)}
.faq{max-width:760px;margin:0 auto;display:grid;gap:12px}
.faq details{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:4px 18px;transition:.2s}
.faq details[open]{box-shadow:var(--glow);border-color:var(--accent)}
.faq summary{cursor:pointer;font-weight:600;padding:14px 0;list-style:none;display:flex;justify-content:space-between;gap:12px}
.faq summary::after{content:"+";color:var(--accent);font-size:22px;line-height:1;transition:transform .25s}
.faq details[open] summary::after{transform:rotate(45deg)}
.faq p{margin:0 0 16px;color:var(--muted)}
.cta{margin:20px 0 70px;padding:54px 24px;border-radius:30px;text-align:center;color:#fff;position:relative;overflow:hidden;
  background:linear-gradient(135deg,#0a1f4f,#1d63e8 60%,#8da0c4);box-shadow:var(--glow)}
.cta::before{content:"";position:absolute;inset:0;background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='56' height='56'%3E%3Cpath d='M28 4l6 15 16 2-12 11 4 16-14-9-14 9 4-16L6 21l16-2z' fill='none' stroke='white' stroke-opacity='.14'/%3E%3C/svg%3E");animation:uzpat 50s linear infinite}
@keyframes uzpat{to{background-position:112px 112px}}
.cta *{position:relative}.cta h2{color:#fff;margin:0 0 10px;font-size:clamp(24px,3.4vw,36px)}.cta p{opacity:.9;margin:0 0 24px}
.cta .btn{background:var(--silver);color:#0d2d6b;border:0;font-weight:700}
.ifoot{text-align:center;color:var(--muted);padding:0 0 40px;font-size:13.5px}
.ifoot .strip{height:14px;margin-bottom:16px;border-radius:7px;opacity:.7;
  background:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='28' height='14'%3E%3Cpath d='M14 1l3 6-3 6-3-6z' fill='none' stroke='%23778bb0' stroke-width='1.2'/%3E%3C/svg%3E") repeat-x center}
@media (prefers-reduced-motion:reduce){*,*::before,*::after{animation:none!important;transition:none!important}.rev{opacity:1;transform:none}}
</style>
</head>
<body>
<div class="snow" aria-hidden="true"></div>
<svg width="0" height="0" style="position:absolute" aria-hidden="true">
 <symbol id="i-shield" viewBox="0 0 24 24"><path fill="currentColor" d="M12 2 4 5v6c0 5 3.4 9.7 8 11 4.6-1.3 8-6 8-11V5l-8-3Zm-1.2 14.2-3.5-3.5 1.4-1.4 2.1 2.1 4.6-4.6 1.4 1.4-6 6Z"/></symbol>
 <symbol id="i-home" viewBox="0 0 24 24"><path d="M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></symbol>
 <symbol id="i-pc" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/></g></symbol>
 <symbol id="i-bell" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 8a6 6 0 1 1 12 0c0 7 3 8 3 8H3s3-1 3-8"/><path d="M10 20a2 2 0 0 0 4 0"/></g></symbol>
 <symbol id="i-list" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><path d="M9 6h12M9 12h12M9 18h12"/><circle cx="4" cy="6" r="1"/><circle cx="4" cy="12" r="1"/><circle cx="4" cy="18" r="1"/></g></symbol>
 <symbol id="i-user" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="8" r="4"/><path d="M4 21a8 8 0 0 1 16 0"/></g></symbol>
 <symbol id="i-usb" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M12 2v14"/><path d="m9 5 3-3 3 3"/><circle cx="12" cy="19" r="3"/><path d="M12 12 7 9V7M12 14l5-3V9"/></g></symbol>
 <symbol id="i-alert" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10.3 3.9 2 18a2 2 0 0 0 1.7 3h16.6a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/><path d="M12 9v4M12 17h.01"/></g></symbol>
 <symbol id="i-activity" viewBox="0 0 24 24"><path d="M22 12h-4l-3 9L9 3l-3 9H2" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></symbol>
 <symbol id="i-clock" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></g></symbol>
 <symbol id="i-search" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></g></symbol>
 <symbol id="i-sun" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/></g></symbol>
 <symbol id="i-moon" viewBox="0 0 24 24"><path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8Z" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"/></symbol>
 <symbol id="i-out" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="m16 17 5-5-5-5M21 12H9"/></g></symbol>
 <symbol id="i-x" viewBox="0 0 24 24"><path d="M6 6l12 12M18 6 6 18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></symbol>
 <symbol id="i-groups" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9" cy="8" r="3.5"/><path d="M2.5 20a6.5 6.5 0 0 1 13 0"/><path d="M16 4.5a3.5 3.5 0 0 1 0 7M18 14.5a6.5 6.5 0 0 1 3.5 5.5"/></g></symbol>
 <symbol id="i-key" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="7.5" cy="15.5" r="4.5"/><path d="m10.7 12.3 9.8-9.8M17 6l3 3M14.5 8.5l2 2"/></g></symbol>
 <symbol id="i-copy" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round"><rect x="9" y="9" width="12" height="12" rx="2"/><path d="M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1"/></g></symbol>
 <symbol id="i-report" viewBox="0 0 24 24"><g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 3H6a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V9z"/><path d="M14 3v6h6M8 17v-3M12 17v-6M16 17v-2"/></g></symbol>
 <symbol id="i-down" viewBox="0 0 24 24"><path d="M12 4v11m-5-5 5 5 5-5M5 20h14" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
 <symbol id="i-check" viewBox="0 0 24 24"><path d="m5 12 5 5 9-10" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/></symbol>
</svg>

<div id="intro" hidden>
  <header class="inav"><div class="wrap">
    <div class="logo"><span class="mark"><svg class="ico"><use href="#i-shield"/></svg></span>DeviceGuard</div>
    <nav><a href="#iNima">Nima bu</a><a href="#iSinov">Sinab ko'ring</a><a href="#iQanday">Qanday ishlaydi</a><a href="#iImkon">Imkoniyatlar</a><a href="#iSavol">Savollar</a></nav>
    <button class="btn ghost icon" id="introTheme" type="button" title="Kun / tun" aria-label="Mavzuni almashtirish"><svg class="ico"><use href="#i-moon"/></svg></button>
    <button class="btn primary" type="button" data-enter>Panelga kirish</button>
  </div></header>

  <div class="wrap">
    <section class="ihero" id="iNima">
      <div class="hin">
        <span class="pill"><i></i>Windows va Linux uchun · real vaqt himoya</span>
        <h1>Kompyuteringizga <span class="grad">begona USB</span> kira olmaydi: <span class="rot" id="rot"></span></h1>
        <p class="lead">DeviceGuard har bir ulangan flesh, tashqi disk va klaviaturani tekshiradi. Ishonchli ro'yxatda bo'lmasa, uni to'xtatadi va sizga darhol xabar beradi. Hammasi bitta oddiy panelda.</p>
        <div class="ictas">
          <button class="btn primary lg" type="button" data-enter>Panelga kirish</button>
          <a class="btn lg" href="#iSinov">Qanday ishlashini ko'rish</a>
        </div>
        <div class="trust">
          <span><svg class="ico"><use href="#i-check"/></svg>Tashqi kutubxonasiz</span>
          <span><svg class="ico"><use href="#i-check"/></svg>HTTPS himoyasi</span>
          <span><svg class="ico"><use href="#i-check"/></svg>Telegram ogohlantirish</span>
        </div>
      </div>
      <div class="hin">
        <div class="stage" id="stage" aria-hidden="true">
          <div class="chip c1"><i></i>Ishonchli: Kingston</div>
          <div class="chip c2"><i></i>Begona klaviatura</div>
          <div class="chip c3"><i></i>Hodisa jurnali yozildi</div>
          <div class="pcbox"><div class="scr"><div class="scan"></div>
            <div class="verdict wait" id="verdict"><svg><use href="#i-shield"/></svg><span id="vText">Kutilmoqda</span><small id="vSub">USB ulanishi kutilmoqda</small></div></div><div class="base"></div></div>
          <div class="usb"><div class="plug"></div><div class="body"></div></div>
        </div>
      </div>
    </section>

    <section class="isec" id="iSinov">
      <span class="eyebrow">Jonli namuna</span>
      <h2>O'zingiz sinab ko'ring</h2>
      <p class="sub">Qurilmani tanlang. DeviceGuard uni qadamma-qadam qanday tekshirishini ko'rasiz. Bu namuna, haqiqiy ma'lumot emas.</p>
      <div class="sim rev">
        <div class="picks" id="picks">
          <button class="pick on" type="button" data-k="ok"><span class="em">💾</span><span><b>Xodimning ishonchli fleshkasi</b><small>Whitelistda bor</small></span></button>
          <button class="pick" type="button" data-k="unk"><span class="em">🔌</span><span><b>Noma'lum fleshka</b><small>Yo'lda topib olingan</small></span></button>
          <button class="pick" type="button" data-k="bad"><span class="em">⌨️</span><span><b>Soxta klaviatura (BadUSB)</b><small>Fleshka klaviatura bo'lib ko'rinadi</small></span></button>
        </div>
        <div class="flow"><ol id="flow"></ol></div>
      </div>
    </section>

    <section class="isec" id="iQanday">
      <span class="eyebrow">4 qadamda</span>
      <h2>Qanday ishlaydi</h2>
      <p class="sub">O'rnatish bir necha daqiqa oladi, keyin DeviceGuard o'zi ishlaydi.</p>
      <div class="steps4">
        <div class="st4 rev"><div class="big">01</div><h3>Guruh yarating</h3><p>Masalan "Buxgalteriya". Har guruhga alohida ulanish kodi beriladi.</p></div>
        <div class="st4 rev"><div class="big">02</div><h3>O'rnating</h3><p>Kompyuterga DeviceGuard'ni o'rnating va kodni kiriting. Keyingi → Keyingi → Tayyor.</p></div>
        <div class="st4 rev"><div class="big">03</div><h3>Kuzating</h3><p>Barcha kompyuterlar, qurilmalar va hodisalar panelda real vaqtda ko'rinadi.</p></div>
        <div class="st4 rev"><div class="big">04</div><h3>Qaror qiling</h3><p>Begona qurilma uchun bir bosishda "Ruxsat" yoki "Rad etish". Telegramga xabar keladi.</p></div>
      </div>
    </section>

    <section class="isec" id="iImkon">
      <span class="eyebrow">Imkoniyatlar</span>
      <h2>Kerakli hamma narsa bir joyda</h2>
      <p class="sub">Murakkab sozlamalarsiz, tushunarli va tez.</p>
      <div class="feat" id="feat">
        <div class="ft rev"><div class="ic2"><svg class="ico"><use href="#i-usb"/></svg></div><h3>Qurilmani aniqlash</h3><p>Flesh, disk va klaviatura: nomi, VID:PID, seriya raqami va klassigacha.</p></div>
        <div class="ft rev"><div class="ic2"><svg class="ico"><use href="#i-shield"/></svg></div><h3>Avtomatik bloklash</h3><p>Begona qurilma admin qarorigacha to'xtatib turiladi.</p></div>
        <div class="ft rev"><div class="ic2"><svg class="ico"><use href="#i-bell"/></svg></div><h3>Telegram xabari</h3><p>Xavfli hodisa bo'lsa, telefoningizga darhol bildirishnoma keladi.</p></div>
        <div class="ft rev"><div class="ic2"><svg class="ico"><use href="#i-groups"/></svg></div><h3>Guruhlar va adminlar</h3><p>Har bir admin faqat o'z guruhini ko'radi. Bosh admin hammasini boshqaradi.</p></div>
        <div class="ft rev"><div class="ic2"><svg class="ico"><use href="#i-report"/></svg></div><h3>Hisobot, PDF va Excel</h3><p>Davr, guruh yoki kompyuter bo'yicha hisobot. CSV yuklab olish mumkin.</p></div>
        <div class="ft rev"><div class="ic2"><svg class="ico"><use href="#i-key"/></svg></div><h3>Ulanish kodi</h3><p>Kalitni ko'chirish shart emas. Kod bilan kompyuter guruhga o'zi qo'shiladi.</p></div>
      </div>
      <div class="plat rev" style="margin-top:34px"><div>🪟 Windows</div><div>🐧 Linux (Ubuntu, Debian)</div><div>🌐 Brauzerdan boshqarish</div></div>
    </section>

    <section class="isec" id="iSavol">
      <span class="eyebrow">Savollar</span>
      <h2>Ko'p so'raladigan savollar</h2>
      <p class="sub"></p>
      <div class="faq rev">
        <details><summary>DeviceGuard kompyuterni sekinlashtiradimi?</summary><p>Yo'q. Agent yengil ishlaydi va faqat qurilma ulanganda tekshiradi.</p></details>
        <details><summary>Ma'lumotlarim qayerda saqlanadi?</summary><p>Hodisalar sizning o'zingizning serveringizdagi bazada saqlanadi. Uchinchi tomonga yuborilmaydi.</p></details>
        <details><summary>Telegram shartmi?</summary><p>Yo'q. Telegram faqat xabarnoma va parolni tiklash uchun. Panelning o'zi Telegramsiz ham ishlaydi.</p></details>
        <details><summary>Ro'yxatdan qanday o'taman?</summary><p>Kirish sahifasida "Ro'yxatdan o'tish" bor (bosh admin ruxsat bergan bo'lsa). Yoki bosh admin sizga hisob ochadi.</p></details>
      </div>
    </section>

    <section class="cta rev">
      <h2>Qurilmalaringizni bugunoq himoyalang</h2>
      <p>Panelga kiring, birinchi guruhni yarating va kompyuterni ulang.</p>
      <button class="btn lg" type="button" data-enter>Panelga kirish →</button>
    </section>
    <footer class="ifoot"><div class="strip"></div>DeviceGuard · boshqaruv paneli · Xavfsizlik, ishonch, osoyishtalik</footer>
  </div>
</div>

<div id="login" hidden>
  <div class="hero">
    <div class="logo"><span class="mark"><svg class="ico"><use href="#i-shield"/></svg></span>DeviceGuard</div>
    <div>
      <h2>USB qurilmalarni bitta joydan boshqaring</h2>
      <p>Barcha kompyuterlar holati, begona qurilmalar va tasdiq so'rovlari real vaqtda.</p>
      <ul><li><svg class="ico"><use href="#i-check"/></svg>Begona fleshkalarni darhol bloklash</li>
        <li><svg class="ico"><use href="#i-check"/></svg>Bir bosishda ruxsat berish yoki rad etish</li>
        <li><svg class="ico"><use href="#i-check"/></svg>Har bir kompyuter tarixi va hodisalari</li></ul>
    </div>
    <small style="opacity:.7">DeviceGuard · boshqaruv paneli</small>
  </div>
  <div class="side">
    <form id="loginForm" autocomplete="on">
      <div class="logo"><span class="mark"><svg class="ico"><use href="#i-shield"/></svg></span>DeviceGuard</div>
      <h1 id="lTitle">Xush kelibsiz</h1>
      <div class="muted" id="lSub">Davom etish uchun hisobingizga kiring</div>
      <div id="regTg" hidden></div>
      <div id="credBox">
      <label class="field"><span>Login</span><input id="u" name="username" autocomplete="username" required></label>
      <label class="field"><span>Parol</span><input id="p" name="password" type="password" autocomplete="current-password" required></label>
      <label class="field" id="p2Box" hidden><span>Parolni qayta kiriting</span><input id="p2" type="password" autocomplete="new-password"></label>
      <button class="btn primary" type="submit" id="loginBtn">Kirish</button>
      </div>
      <div class="err" id="loginErr"></div>
      <div class="switch" id="forgotRow" hidden><button class="link" type="button" id="forgotBtn">Login yoki parolni unutdim</button></div>
      <div class="switch" id="lSwitch" hidden><span id="lSwitchText">Hisobingiz yo'qmi?</span>
        <button class="link" type="button" id="lSwitchBtn">Ro'yxatdan o'tish</button></div>
      <button type="button" id="backIntro">← DeviceGuard haqida</button>
    </form>
    <form id="forgotForm" hidden autocomplete="off">
      <div class="logo"><span class="mark"><svg class="ico"><use href="#i-shield"/></svg></span>DeviceGuard</div>
      <h1>Hisobni tiklash</h1>
      <div class="muted" id="fSub">Hisobingizga ulangan Telegram raqamini kiriting. Botga 6 xonali kod va loginingiz yuboriladi.</div>
      <div id="fStep1">
        <label class="field"><span>Telefon raqam</span><input id="fPhone" inputmode="tel" placeholder="+998 90 123 45 67" autocomplete="tel"></label>
        <button class="btn primary" type="button" id="fSend">Kod yuborish</button>
      </div>
      <div id="fStep2" hidden>
        <div class="tgbox"><b>Telegramga kelgan kod</b>
          <div class="otp"><input id="fCode" inputmode="numeric" maxlength="6" placeholder="••••••" autocomplete="one-time-code"></div>
          <div class="linkrow"><button class="link" type="button" id="fResend">Qayta yuborish</button><span class="muted" id="fWait"></span></div></div>
        <button class="btn primary" type="button" id="fVerify">Tasdiqlash</button>
      </div>
      <div id="fStep3" hidden>
        <label class="field"><span>Yangi login</span><input id="fUser" autocomplete="username"></label>
        <label class="field"><span>Yangi parol (kamida 8 belgi)</span><input id="fPass" type="password" autocomplete="new-password"></label>
        <label class="field"><span>Yangi parolni qayta kiriting</span><input id="fPass2" type="password" autocomplete="new-password"></label>
        <button class="btn primary" type="button" id="fSave">Saqlash va kirish</button>
      </div>
      <div class="err" id="fErr"></div>
      <div class="switch"><button class="link" type="button" id="fBack">Kirish sahifasiga qaytish</button></div>
    </form>
  </div>
</div>

<div id="app" class="shell" hidden>
  <aside class="sidebar">
    <div class="logo"><span class="mark"><svg class="ico"><use href="#i-shield"/></svg></span>DeviceGuard</div>
    <nav id="nav"></nav>
    <div class="sp"></div>
    <button class="nav" id="theme" type="button"><svg class="ico"><use href="#i-moon"/></svg><span>Qorong'i rejim</span></button>
    <div class="me"><div class="avatar" id="avatar">A</div>
      <div class="who"><b id="who">admin</b><small id="role">Administrator</small></div>
      <button class="btn ghost icon" id="logout" title="Chiqish" aria-label="Chiqish"><svg class="ico"><use href="#i-out"/></svg></button></div>
  </aside>

  <div class="content">
    <div class="topbar"><div class="in">
      <h1 id="title">Umumiy ko'rinish</h1><span class="sp"></span>
      <div class="live" title="Ma'lumot har 5 soniyada yangilanadi"><span class="dot on" id="liveDot"></span><span id="liveText">yangilanmoqda</span></div>
      <button class="btn ghost icon" id="themeTop" title="Mavzu" aria-label="Mavzuni almashtirish"><svg class="ico"><use href="#i-moon"/></svg></button>
    </div></div>

    <main>
      <!-- UMUMIY -->
      <div data-view="overview">
        <div class="grid stats">
          <div class="stat"><div class="ic blue"><svg class="ico"><use href="#i-pc"/></svg></div><div><div class="k">Onlayn kompyuterlar</div><div class="v" id="sOnline">–</div></div></div>
          <div class="stat" id="sPendingBox"><div class="ic orange"><svg class="ico"><use href="#i-bell"/></svg></div><div><div class="k">Tasdiq kutmoqda</div><div class="v" id="sPending">–</div></div></div>
          <div class="stat"><div class="ic red"><svg class="ico"><use href="#i-alert"/></svg></div><div><div class="k">Begona qurilmalar, 24 soat</div><div class="v" id="sUnknown">–</div></div></div>
          <div class="stat"><div class="ic green"><svg class="ico"><use href="#i-activity"/></svg></div><div><div class="k">Barcha hodisalar, 24 soat</div><div class="v" id="sEvents">–</div></div></div>
        </div>
        <div class="grid two">
          <div class="card"><header><h2>Faollik, oxirgi 24 soat</h2><span class="sp"></span>
            <span class="legend"><span><i style="background:var(--accent)"></i>Hodisalar</span><span><i style="background:var(--bad)"></i>Begona</span></span></header>
            <div class="pad"><div class="chart" id="chart"></div><div class="axis" id="axis"></div></div></div>
          <div class="card"><header><h2>Tasdiq so'rovlari</h2><span class="count" id="ovPendCount">0</span><span class="sp"></span>
            <button class="link" data-go="approvals">Hammasi</button></header><div id="ovPend"></div></div>
        </div>
        <div class="grid two" style="margin-top:16px">
          <div class="card"><header><h2>So'nggi begona qurilmalar</h2><span class="sp"></span><button class="link" data-go="events" data-bad="1">Hammasi</button></header><div id="ovBad"></div></div>
          <div class="card"><header><h2>Kompyuterlar</h2><span class="sp"></span><button class="link" data-go="computers">Hammasi</button></header><div id="ovPcs"></div></div>
        </div>
      </div>

      <!-- TASDIQLAR -->
      <div data-view="approvals" hidden>
        <div class="card"><header><h2>Admin tasdig'ini kutayotgan qurilmalar</h2><span class="count" id="pendingCount">0</span></header>
          <div class="reqs" id="pending"></div>
          <div class="empty" id="pendingEmpty"><svg width="40" height="40"><use href="#i-check"/></svg><div class="big">Hammasi joyida</div>Kutilayotgan so'rov yo'q</div></div>
      </div>

      <!-- KOMPYUTERLAR -->
      <div data-view="computers" hidden>
        <div class="card"><header><h2>Kompyuterlar</h2><span class="count" id="agentCount">0</span><span class="sp"></span>
          <span class="filters">
            <span class="seg" id="pcSeg"><button data-f="all" class="on">Hammasi</button><button data-f="on">Onlayn</button><button data-f="off">Oflayn</button></span>
            <span class="search"><svg><use href="#i-search"/></svg><input id="agentQ" placeholder="Nom, foydalanuvchi, IP" aria-label="Kompyuterlarni qidirish"></span>
          </span></header>
          <div class="tw"><table>
            <thead><tr><th>Kompyuter</th><th>Guruh</th><th>Foydalanuvchi</th><th>IP</th><th>Rejim</th><th>Whitelist</th>
            <th>Begona (24s)</th><th>Hodisalar (24s)</th><th>Versiya</th><th>Oxirgi aloqa</th></tr></thead>
            <tbody id="agents"></tbody></table></div>
          <div class="empty" id="agentsEmpty" hidden><svg width="40" height="40"><use href="#i-pc"/></svg><div class="big">Hali kompyuter yo'q</div>
            <span>"Guruhlar" sahifasida ulanish kodini oling va kompyuterga DeviceGuard o'rnatishda kiriting.</span>
            <div style="margin-top:12px"><button class="btn primary" data-go="groups">Ulanish kodi olish</button></div></div></div>
      </div>

      <!-- HODISALAR -->
      <div data-view="events" hidden>
        <div class="card"><header><h2>So'nggi hodisalar</h2><span class="sp"></span>
          <span class="filters">
            <span class="seg" id="evSeg"><button data-f="all" class="on">Hammasi</button><button data-f="bad">Begona</button></span>
            <select id="evHost" aria-label="Kompyuter bo'yicha"><option value="">Barcha kompyuterlar</option></select>
            <span class="search"><svg><use href="#i-search"/></svg><input id="evQ" placeholder="Qurilma, VID:PID, foydalanuvchi" aria-label="Hodisalarni qidirish"></span>
          </span></header>
          <div class="tw"><table>
            <thead><tr><th>Vaqt</th><th>Kompyuter</th><th>Hodisa</th><th>Qurilma</th><th>VID:PID</th><th>Xavf</th><th>Natija</th><th>Foydalanuvchi</th></tr></thead>
            <tbody id="events"></tbody></table></div>
          <div class="empty" id="eventsEmpty" hidden><svg width="40" height="40"><use href="#i-list"/></svg><div class="big">Hodisa yo'q</div>Filtr bo'yicha hech narsa topilmadi</div></div>
      </div>

      <!-- HISOBOTLAR -->
      <div data-view="reports" hidden>
        <div class="print-head"><h1 style="margin:0">DeviceGuard hisoboti</h1><div id="rPrintSub"></div></div>
        <div class="card noprint"><div class="pad"><div class="rfilters">
          <label>Davr<select id="rPeriod"><option value="1">Bugun</option><option value="7" selected>Oxirgi 7 kun</option>
            <option value="30">Oxirgi 30 kun</option><option value="90">Oxirgi 90 kun</option><option value="c">Boshqa sana</option></select></label>
          <label id="rFromBox" hidden>Boshlanish<input type="date" id="rFrom"></label>
          <label id="rToBox" hidden>Tugash<input type="date" id="rTo"></label>
          <label>Guruh<select id="rGroup"><option value="">Barcha guruhlar</option></select></label>
          <label>Kompyuter<select id="rAgent"><option value="">Barcha kompyuterlar</option></select></label>
          <button class="btn primary" id="rShow" type="button">Ko'rsatish</button>
          <span class="sp" style="flex:1"></span>
          <button class="btn" id="rPrint" type="button"><svg class="ico"><use href="#i-report"/></svg>Chop etish / PDF</button>
        </div></div></div>
        <div class="grid stats rstats" id="rStats"></div>
        <div class="card rsec"><header><h2>Kompyuterlar bo'yicha</h2><span class="sp"></span><a class="btn noprint" data-csv="computers"><svg class="ico"><use href="#i-down"/></svg>Excel (CSV)</a></header>
          <div class="tw"><table><thead><tr><th>Kompyuter</th><th>Guruh</th><th>Foydalanuvchi</th><th>Hodisalar</th><th>Ulanishlar</th><th>Begona</th><th>Bloklangan</th><th>Ruxsat / rad</th><th>Oxirgi aloqa</th></tr></thead>
          <tbody id="rPcs"></tbody></table></div></div>
        <div class="card rsec"><header><h2>Eng ko'p uchragan begona qurilmalar</h2></header>
          <div class="tw"><table><thead><tr><th>Qurilma</th><th>VID:PID</th><th>Klass</th><th>Marta</th><th>Kompyuterlar</th><th>Bloklangan</th></tr></thead>
          <tbody id="rDevs"></tbody></table></div></div>
        <div class="card rsec"><header><h2>Fleshkadagi fayl faoliyati</h2><span class="count" id="rFilesN">0</span><span class="sp"></span><a class="btn noprint" data-csv="files"><svg class="ico"><use href="#i-down"/></svg>Excel (CSV)</a></header>
          <div class="tw"><table><thead><tr><th>Vaqt</th><th>Kompyuter</th><th>Foydalanuvchi</th><th>Qurilma</th><th>Amal</th><th>Fayl</th><th>Hajmi</th></tr></thead>
          <tbody id="rFiles"></tbody></table></div><div id="rFilesMore"></div></div>
        <div class="card rsec"><header><h2>Adminlar amallari</h2><span class="count" id="rAuN">0</span><span class="sp"></span><a class="btn noprint" data-csv="audit"><svg class="ico"><use href="#i-down"/></svg>Excel (CSV)</a></header>
          <div class="tw"><table><thead><tr><th>Vaqt</th><th>Admin</th><th>Amal</th><th>Obyekt</th><th>Tafsilot</th><th>IP</th></tr></thead>
          <tbody id="rAudit"></tbody></table></div><div id="rAuMore"></div></div>
        <div class="card rsec"><header><h2>Hodisalar</h2><span class="count" id="rEvN">0</span><span class="sp"></span><a class="btn noprint" data-csv="events"><svg class="ico"><use href="#i-down"/></svg>Excel (CSV)</a></header>
          <div class="tw"><table><thead><tr><th>Vaqt</th><th>Kompyuter</th><th>Hodisa</th><th>Qurilma</th><th>VID:PID</th><th>Xavf</th><th>Natija</th><th>Foydalanuvchi</th></tr></thead>
          <tbody id="rEvents"></tbody></table></div><div id="rEvMore"></div></div>
      </div>

      <!-- GURUHLAR -->
      <div data-view="groups" hidden>
        <div class="card" style="margin-bottom:16px"><header><h2>Yangi kompyuterni qanday ulash mumkin</h2></header>
          <div class="pad"><ol class="steps">
            <li>Quyida kerakli guruhda <b>"Ulanish kodi olish"</b> tugmasini bosing. Yuklab olish havolasi avtomatik nusxalanadi.</li>
            <li>Havolani xodimga yuboring yoki kompyuterda o'zingiz oching. Yuklangan o'rnatuvchida kod allaqachon yozilgan bo'ladi.</li>
            <li>O'rnatuvchini Next-Next bilan o'rnating. Kompyuter shu guruhga avtomatik qo'shiladi.</li>
            <li>Bitta kod muddati tugaguncha istalgancha kompyuterga ishlaydi. Kalitni qo'lda ko'chirish kerak emas.</li>
          </ol>
          <div class="inline" style="margin-top:12px"><a class="btn" href="/download/windows" download>Windows uchun o'rnatuvchi (kodsiz)</a>
            <a class="btn" href="/download/linux" download>Linux uchun arxiv</a>
            <span class="muted" style="font-size:13px">Kodsiz faylda kod o'rnatish paytida qo'lda kiritiladi. Linux uchun kod yonidagi "Linux buyrug'i" tugmasidan foydalaning.</span></div></div></div>
        <div class="card" style="margin-bottom:16px"><header><h2>Yangi guruh</h2></header>
          <form class="pad inline" id="grpForm"><input id="grpName" placeholder="Masalan: Buxgalteriya" maxlength="60" required style="flex:1;min-width:200px">
            <button class="btn primary" type="submit">Qo'shish</button></form></div>
        <div class="groups" id="groups"></div>
      </div>

      <!-- ADMINLAR -->
      <div data-view="admins" hidden>
        <div class="card"><header><h2>Adminlar</h2><span class="count" id="admCount">0</span><span class="sp"></span>
          <span class="muted" id="regState"></span></header>
          <div class="tw"><table><thead><tr><th>Login</th><th>Telegram</th><th>Holat</th><th>Guruhlar</th><th>Kompyuterlar</th><th>Ro'yxatdan o'tgan</th><th>Oxirgi kirish</th><th></th></tr></thead>
            <tbody id="admins"></tbody></table></div>
          <div class="empty" id="admEmpty" hidden><svg width="40" height="40"><use href="#i-user"/></svg><div class="big">Boshqa admin yo'q</div>
            Yangi adminlar login sahifasidagi "Ro'yxatdan o'tish" orqali qo'shiladi va faqat o'z guruhlarini ko'radi.</div></div>
      </div>

      <!-- PROFIL -->
      <div data-view="profile" hidden>
        <div class="card form-card" style="margin-bottom:16px" id="tgCard" hidden><header><h2>Telegram</h2><span class="sp"></span><span id="tgState"></span></header>
          <div class="pad"><div class="muted" id="tgInfo"></div><div id="tgLinkBox"></div>
            <div style="margin-top:12px"><button class="btn" type="button" id="tgLinkBtn">Telegramni ulash</button></div></div></div>
        <div class="card form-card"><header><h2>Login va parolni almashtirish</h2></header>
          <form class="pad" id="acctForm" autocomplete="off">
            <div class="muted">Saqlangandan keyin boshqa barcha brauzerlardagi kirishlar yopiladi.</div>
            <label class="field"><span>Joriy parol</span><input id="aCur" type="password" autocomplete="current-password" required></label>
            <label class="field"><span>Yangi login</span><input id="aUser" autocomplete="username" maxlength="64" required></label>
            <div class="row2">
              <label class="field"><span>Yangi parol</span><input id="aNew" type="password" autocomplete="new-password" minlength="8">
                <div class="meter"><i id="pwMeter"></i></div><div class="hint" id="pwHint">Kamida 8 belgi. O'zgartirmaslik uchun bo'sh qoldiring.</div></label>
              <label class="field"><span>Yangi parolni qayta kiriting</span><input id="aNew2" type="password" autocomplete="new-password"></label>
            </div>
            <div class="err" id="acctErr"></div>
            <div class="acts"><button class="btn" type="reset" id="acctCancel">Tozalash</button>
              <button class="btn primary" type="submit" id="acctSave">Saqlash</button></div>
          </form></div>
      </div>
    </main>
  </div>
  <nav class="mobnav" id="mobnav"></nav>
</div>

<aside class="drawer" id="drawer" aria-label="Kompyuter tafsilotlari">
  <div class="dh"><div class="pcico"><svg class="ico"><use href="#i-pc"/></svg><span class="st" id="dDot"></span></div>
    <div style="min-width:0"><h2 id="dTitle"></h2><div class="muted" id="dSub" style="font-size:12.5px"></div></div><span style="flex:1"></span>
    <button class="btn bad" id="dForget">Ro'yxatdan o'chirish</button><button class="btn ghost icon" id="dClose" aria-label="Yopish"><svg class="ico"><use href="#i-x"/></svg></button></div>
  <div class="db">
    <div class="kv" id="dKv"></div>
    <div class="card"><div class="pad inline"><b>Guruh:</b><select id="dGroup" aria-label="Guruh"></select>
      <button class="btn" id="dMove">Ko'chirish</button><span class="muted" style="font-size:12.5px">Kompyuterni boshqa guruhga o'tkazish</span></div></div>
    <div class="card"><header><h2>Ulangan qurilmalar</h2><span class="count" id="dDevCount">0</span></header>
      <div class="tw"><table><thead><tr><th>Qurilma</th><th>Klass</th><th>VID:PID</th><th>Serial</th><th>Holat</th><th>Hozir</th><th>Hodisalar</th><th>Oxirgi marta</th></tr></thead>
      <tbody id="dDevices"></tbody></table></div></div>
    <div class="card"><header><h2>Hodisalar</h2></header>
      <div class="tw"><table><thead><tr><th>Vaqt</th><th>Hodisa</th><th>Qurilma</th><th>Xavf</th><th>Natija</th><th>Sabab</th></tr></thead>
      <tbody id="dEvents"></tbody></table></div></div>
  </div>
</aside>
<div class="drawer-bg" id="drawerBg"></div>
<div class="modal-bg" id="pwBg" hidden>
  <form class="modal" id="pwForm" autocomplete="off">
    <h2>Parolni tiklash</h2><div class="muted" id="pwFor"></div>
    <label class="field"><span>Yangi parol (kamida 8 belgi)</span><input id="pwNew" type="text" minlength="8" required></label>
    <div class="hint">Parolni adminga xavfsiz yo'l bilan yetkazing. U kirgach "Profil" sahifasida o'zgartirsin.</div>
    <div class="err" id="pwErr"></div>
    <div class="acts"><button class="btn" type="button" id="pwCancel">Bekor qilish</button><button class="btn primary" type="submit">Saqlash</button></div>
  </form>
</div>
<div class="toast" id="toast" role="status"></div>

<script>
"use strict";
const $ = id => document.getElementById(id);
const EVENT = {DEVICE_CONNECTED:"Ulandi",DEVICE_DISCONNECTED:"Uzildi",DEVICE_PRESENT:"Ulangan (ishga tushganda)",
  ADMIN_APPROVED:"Admin ruxsat berdi",ADMIN_DENIED:"Admin rad etdi"};
const MODE = {log_only:"faqat log",alert:"ogohlantirish",block:"bloklash"};
const ACTION = {BLOCKED:"bloklandi",BLOCK_FAILED:"bloklab bo'lmadi",BLOCK_PENDING:"bloklanmoqda",ALLOWED:"ruxsat",LOGGED:"logga yozildi",
  ALERT_PENDING:"ogohlantirish kutilmoqda",ALERT_SENT:"ogohlantirildi",ALERT_QUEUED:"ogohlantirish navbatda",ALERT_FAILED:"ogohlantirish xatosi",ALERT_WEB:"panelga yuborildi"};
function act(a){ if(!a) return ""; return String(a).split(/[+, ]+/).map(x=>ACTION[x]||x).join(", "); }
const STATE = {open:"Kutilmoqda",sent:"Yuborildi, kompyuter javobini kutmoqda"};
const VIEWS = [
  {id:"overview",  label:"Umumiy ko'rinish", short:"Umumiy",   icon:"i-home"},
  {id:"approvals", label:"Tasdiq so'rovlari", short:"Tasdiqlar", icon:"i-bell"},
  {id:"computers", label:"Kompyuterlar",     short:"Kompyuter", icon:"i-pc"},
  {id:"events",    label:"Hodisalar",        short:"Hodisalar", icon:"i-list"},
  {id:"reports",   label:"Hisobotlar",       short:"Hisobot",   icon:"i-report"},
  {id:"groups",    label:"Guruhlar va ulanish", short:"Guruhlar", icon:"i-key"},
  {id:"admins",    label:"Adminlar",         short:"Adminlar",  icon:"i-groups"},
  {id:"profile",   label:"Profil va parol",  short:"Profil",    icon:"i-user"},
];
let data = null, evFilter = "all", pcFilter = "all", openAgent = null, timer = null, view = "overview";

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
function svg(id, cls){ const s=document.createElementNS("http://www.w3.org/2000/svg","svg"); s.setAttribute("class",cls||"ico");
  const u=document.createElementNS("http://www.w3.org/2000/svg","use"); u.setAttribute("href","#"+id); s.append(u); return s; }
function fmt(ts){ if(!ts) return "–"; const d=new Date(ts); if(isNaN(d)) return ts;
  return d.toLocaleString("uz-UZ",{year:"numeric",month:"2-digit",day:"2-digit",hour:"2-digit",minute:"2-digit",second:"2-digit"}); }
function ago(ts){ if(!ts) return "–"; const s=Math.max(0,(Date.now()-new Date(ts))/1000);
  if(s<60) return Math.floor(s)+" soniya oldin"; if(s<3600) return Math.floor(s/60)+" daqiqa oldin";
  if(s<86400) return Math.floor(s/3600)+" soat oldin"; return Math.floor(s/86400)+" kun oldin"; }
function sev(s){ const t={INFO:"xavfsiz",HIGH:"begona",CRITICAL:"kritik"}[s]||s||"–"; return h("span",{class:"badge b-"+(s||"off")},t); }
function vp(r){ return h("span",{class:"mono"},(r.vid||"?")+":"+(r.pid||"?")); }
function toast(t){ const el=$("toast"); el.textContent=t; el.classList.add("show"); clearTimeout(el._t); el._t=setTimeout(()=>el.classList.remove("show"),2800); }
function emptyRow(text){ return h("div",{class:"empty",style:"padding:24px 16px"},text); }
function isBad(e){ return e.severity && e.severity!=="INFO" && e.event!=="DEVICE_DISCONNECTED"; }

/* mavzu */
function applyTheme(t){
  const dark = t ? t==="dark" : matchMedia("(prefers-color-scheme:dark)").matches;
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  for (const b of [$("theme"),$("themeTop")]){ b.querySelector("use").setAttribute("href", dark?"#i-sun":"#i-moon"); }
  $("theme").querySelector("span").textContent = dark ? "Yorug' rejim" : "Qorong'i rejim";
}
function toggleTheme(){ const t = document.documentElement.dataset.theme==="dark" ? "light" : "dark";
  try{ localStorage.setItem("dg-theme", t); }catch(e){} applyTheme(t); }
let savedTheme = null; try{ savedTheme = localStorage.getItem("dg-theme"); }catch(e){}
applyTheme(savedTheme);
$("theme").addEventListener("click", toggleTheme); $("themeTop").addEventListener("click", toggleTheme);

/* navigatsiya */
function buildNav(){
  const mk = (v, mobile) => h("button",{class:"nav",type:"button","data-v":v.id,onclick:()=>go(v.id)},
    svg(v.icon), h("span",{}, mobile ? v.short : v.label), h("span",{class:"n",hidden:true,"data-n":v.id}));
  $("nav").replaceChildren(...VIEWS.map(v=>mk(v,false)));
  $("mobnav").replaceChildren(...VIEWS.filter(v=>v.id!=="admins"&&v.id!=="events"&&v.id!=="reports").map(v=>mk(v,true)));
  syncOwnerNav();
}
function isOwner(){ return data && data.role === "owner"; }
function syncOwnerNav(){ for (const el of document.querySelectorAll('.nav[data-v="admins"]')) el.hidden = !isOwner(); }
function go(v, keepHash){
  if (!VIEWS.some(x=>x.id===v) || (v==="admins" && data && !isOwner())) v = "overview";
  view = v;
  for (const el of document.querySelectorAll("[data-view]")) el.hidden = el.dataset.view !== v;
  for (const el of document.querySelectorAll(".nav[data-v]")) el.classList.toggle("on", el.dataset.v===v);
  $("title").textContent = VIEWS.find(x=>x.id===v).label;
  if (!keepHash) setHash();
  if (v==="profile" && data && !$("aUser").value) $("aUser").value = data.admin;
  if (v==="admins") loadAdmins();
  if (v==="reports") initReport();
  if (v==="profile") loadMe();
  window.scrollTo(0,0);
}
function setHash(){ const h = "#"+view+(openAgent?"/"+encodeURIComponent(openAgent):"");
  if (location.hash !== h) history.replaceState(null,"",h); }
document.addEventListener("click", e => { const b = e.target.closest("[data-go]"); if (!b) return;
  if (b.dataset.bad){ setEvFilter("bad"); } go(b.dataset.go); });

async function api(path, body){
  const opt = body ? {method:"POST",headers:{"Content-Type":"application/json","X-DeviceGuard":"1"},body:JSON.stringify(body)} : {};
  const r = await fetch(path, {...opt, credentials:"same-origin"});
  if (r.status === 401 && path !== "/api/login"){ showLogin(); throw new Error("401"); }
  const j = await r.json().catch(()=>({}));
  if (!r.ok) throw new Error(j.error || ("HTTP "+r.status));
  return j;
}

function showLogin(){ clearInterval(timer); timer=null; $("app").hidden=true; closeDrawer(true);
  if (window.introVisible && introVisible()){ $("login").hidden=true; $("intro").hidden=false; introStart(); }
  else { $("intro").hidden=true; $("login").hidden=false; $("u").focus(); } }
function showApp(){ $("intro").hidden=true; $("login").hidden=true; $("app").hidden=false; if(!timer) timer=setInterval(refresh,5000); }

/* Telegram orqali raqamni tasdiqlash: havola -> botga raqam -> kod */
let pub = {registration:false, telegram:false};
function tgFlow(box, purpose, onDone){
  let token = null, poll = null;
  const st = h("div",{class:"st"},"Havola tayyorlanmoqda...");
  const code = h("input",{inputmode:"numeric",maxlength:"6",placeholder:"••••••",autocomplete:"one-time-code"});
  const otp = h("div",{hidden:true}, h("div",{class:"otp"},code),
    h("div",{class:"linkrow"}, h("button",{class:"link",type:"button",onclick:resend},"Qayta yuborish"), h("span",{class:"muted"})),
    h("button",{class:"btn primary",type:"button",style:"width:100%;margin-top:10px;justify-content:center",onclick:verify},"Kodni tasdiqlash"));
  const a = h("a",{class:"tgbtn",target:"_blank",rel:"noopener",hidden:true},"Telegram botni ochish");
  box.replaceChildren(h("div",{class:"tgbox"},
    h("b",{}, purpose==="register" ? "1-qadam: Telegram raqamingizni tasdiqlang" : "Telegram raqamingizni ulang"),
    h("ol",{class:"steps",style:"margin-top:8px"}, h("li",{},"Pastdagi tugma bilan botni oching va Start bosing."),
      h("li",{},"\"Raqamni yuborish\" tugmasini bosing."), h("li",{},"Bot yuborgan 6 xonali kodni shu yerga kiriting.")),
    a, st, otp));
  function stop(){ clearInterval(poll); poll = null; }
  async function check(){
    if (!token) return;
    let r; try { r = await (await fetch("/api/tg/status?token="+encodeURIComponent(token))).json(); } catch(e){ return; }
    if (r.state === "code_sent" || r.state === "verified"){ st.textContent = "Kod "+r.phone+" raqamli Telegramga yuborildi."; otp.hidden = false;
      if (document.activeElement !== code) code.focus(); stop(); }
    else if (r.state === "expired"){ st.textContent = "Muddati tugadi yoki bekor qilindi. Sahifani yangilab qaytadan boshlang."; stop(); }
  }
  async function resend(){ try { await api("/api/tg/resend",{token}); st.textContent="Kod qayta yuborildi."; }
    catch(e){ st.textContent = e.message; } }
  async function verify(){
    try { await api("/api/tg/verify",{token, code:code.value}); stop();
      box.replaceChildren(h("div",{class:"tgbox"}, h("div",{class:"st ok"},"✓ Telegram raqami tasdiqlandi"))); onDone(token); }
    catch(e){ st.textContent = e.message; }
  }
  code.addEventListener("keydown", e => { if (e.key==="Enter"){ e.preventDefault(); verify(); } });
  (async () => {
    try { const r = await api("/api/tg/start",{purpose}); token = r.token; a.href = r.url; a.hidden = false;
      st.textContent = "Bot: @"+r.bot+". Raqamingizni yuborishingizni kutyapmiz..."; poll = setInterval(check, 2000); }
    catch(e){ st.textContent = "Xato: "+e.message; }
  })();
  return { stop };
}

let regMode = false, regToken = null, regFlow = null;
function setRegMode(on){
  regMode = on; $("loginErr").textContent = "";
  $("lTitle").textContent = on ? "Ro'yxatdan o'tish" : "Xush kelibsiz";
  $("lSub").textContent = on ? "Yangi admin hisobini yarating. Siz faqat o'z guruhlaringizdagi kompyuterlarni ko'rasiz."
                             : "Davom etish uchun hisobingizga kiring";
  $("p2Box").hidden = !on; $("p2").required = on;
  if (regFlow){ regFlow.stop(); regFlow = null; }
  regToken = null;
  const needTg = on && pub.telegram;
  $("regTg").hidden = !needTg; $("credBox").hidden = needTg; $("forgotRow").hidden = on || !pub.telegram;
  if (needTg){ $("lSub").textContent = "Avval Telegram raqamingizni tasdiqlang, keyin login va parol tanlaysiz.";
    regFlow = tgFlow($("regTg"), "register", t => { regToken = t; $("credBox").hidden = false; $("u").focus();
      $("lSub").textContent = "2-qadam: login va parol tanlang."; }); }
  $("p").autocomplete = on ? "new-password" : "current-password";
  $("loginBtn").textContent = on ? "Hisob yaratish" : "Kirish";
  $("lSwitchText").textContent = on ? "Hisobingiz bormi?" : "Hisobingiz yo'qmi?";
  $("lSwitchBtn").textContent = on ? "Kirish" : "Ro'yxatdan o'tish";
}
$("lSwitchBtn").addEventListener("click", ()=>setRegMode(!regMode));
fetch("/api/public").then(r=>r.json()).then(j=>{ pub = j; $("lSwitch").hidden = !j.registration;
  $("forgotRow").hidden = !j.telegram || regMode; }).catch(()=>{});
$("loginForm").addEventListener("submit", async e=>{
  e.preventDefault(); $("loginErr").textContent="";
  const reg = regMode;
  if (reg){
    if ($("p").value !== $("p2").value){ $("loginErr").textContent="Parollar mos emas"; return; }
    if ($("p").value.length < 8){ $("loginErr").textContent="Parol kamida 8 belgi bo'lsin"; return; }
  }
  $("loginBtn").disabled=true;
  try { await api(reg ? "/api/register" : "/api/login",{user:$("u").value.trim(),password:$("p").value,tg_token:regToken});
    $("p").value=""; $("p2").value="";
    if (reg){ setRegMode(false); go("groups"); toast("Hisob yaratildi. Kompyuterlarni ulash uchun kod oling"); }
    showApp(); refresh(); }
  catch(err){ $("loginErr").textContent = err.message; }
  finally { $("loginBtn").disabled=false; }
});
$("logout").addEventListener("click", async ()=>{ try{ await api("/api/logout",{}); }catch(e){} showLogin(); });

async function refresh(){
  try {
    data = await api("/api/overview");
    showApp(); render();
    $("liveDot").className="dot on"; $("liveText").textContent="yangilandi "+new Date().toLocaleTimeString("uz-UZ");
    if (openAgent) loadAgent(openAgent, true);
    if (view==="admins") loadAdmins();
  } catch(e){
    if (e.message !== "401"){ $("liveDot").className="dot"; $("liveText").textContent="server bilan aloqa yo'q"; }
  }
}

function setBadge(id, n, soft){ for (const el of document.querySelectorAll('[data-n="'+id+'"]')){
  el.hidden = !n; el.textContent = n; el.classList.toggle("soft", !!soft); } }

function render(){
  const s = data.stats;
  if (!$("aUser").value && document.activeElement !== $("aUser")) $("aUser").value = data.admin;
  $("who").textContent = data.admin; $("avatar").textContent = (data.admin||"A").slice(0,1);
  $("role").textContent = isOwner() ? "Bosh admin" : "Administrator"; syncOwnerNav();
  if (view==="admins" && !isOwner()) go("overview");
  $("sOnline").replaceChildren(String(s.online), h("small",{}," / "+s.computers));
  $("sPending").textContent = s.pending; $("sPendingBox").classList.toggle("alert", s.pending>0);
  $("sUnknown").textContent = s.unknown_24h; $("sEvents").textContent = s.events_24h;
  document.title = (s.pending ? "("+s.pending+") " : "") + "DeviceGuard panel";
  setBadge("approvals", s.pending); setBadge("computers", s.computers, true);
  renderOverview(); renderPending(); renderAgents(); renderEvents(); renderGroups();
}

function renderOverview(){
  // grafik
  const hrs = data.hourly || [];
  const max = Math.max(1, ...hrs.map(x=>x.events));
  $("chart").replaceChildren(...hrs.map(x => {
    const ok = x.events - x.unknown;
    const col = h("div",{class:"col"},
      h("div",{class:"a",style:"height:"+(ok/max*100)+"%"}),
      h("div",{class:"b",style:"height:"+(x.unknown/max*100)+"%"}));
    const hr = new Date(x.hour).toLocaleTimeString("uz-UZ",{hour:"2-digit",minute:"2-digit"});
    col.addEventListener("mousemove", e => tip(e, hr+" · "+x.events+" hodisa"+(x.unknown?", "+x.unknown+" begona":"")));
    col.addEventListener("mouseleave", ()=>tip());
    return col;
  }));
  const lab = i => hrs[i] ? new Date(hrs[i].hour).toLocaleTimeString("uz-UZ",{hour:"2-digit",minute:"2-digit"}) : "";
  $("axis").replaceChildren(h("span",{},lab(0)), h("span",{},lab(12)), h("span",{},"hozir"));

  // tasdiqlar
  $("ovPendCount").textContent = data.pending.length;
  $("ovPend").replaceChildren(...(data.pending.length ? data.pending.slice(0,5).map(p =>
    h("div",{class:"mini"}, h("div",{class:"pcico"},svg("i-usb")),
      h("div",{class:"t"}, h("b",{},p.name||"Noma'lum qurilma"), h("small",{},(p.host||"?")+" · "+ago(p.created))),
      sev(p.severity))) : [emptyRow("Kutilayotgan so'rov yo'q")]));

  // begona
  const bad = data.events.filter(isBad).slice(0,6);
  $("ovBad").replaceChildren(...(bad.length ? bad.map(e =>
    h("div",{class:"mini"}, h("div",{class:"pcico"},svg("i-usb")),
      h("div",{class:"t"}, h("b",{},e.name||"?"), h("small",{},e.host+" · "+ago(e.ts))),
      h("span",{class:"muted",title:e.action||""},act(e.action)))) : [emptyRow("Oxirgi paytda begona qurilma yo'q")]));

  // kompyuterlar
  const pcs = [...data.agents].sort((a,b)=> (b.online-a.online) || String(b.last_seen).localeCompare(String(a.last_seen))).slice(0,6);
  $("ovPcs").replaceChildren(...(pcs.length ? pcs.map(a =>
    h("div",{class:"mini",style:"cursor:pointer",onclick:()=>loadAgent(a.id)}, pcIcon(a),
      h("div",{class:"t"}, h("b",{},a.host||"?"), h("small",{},(a.username||"–")+" · "+ago(a.last_seen))),
      a.pending ? h("span",{class:"badge b-warn"},a.pending+" so'rov") : h("span",{class:"badge "+(a.online?"b-ok":"b-off")},a.online?"onlayn":"oflayn"))) :
    [emptyRow("Hali kompyuter ulanmagan")]));
}
const tipEl = h("div",{class:"tip",hidden:true}); document.body.append(tipEl);
function tip(e, text){ if(!e){ tipEl.hidden=true; return; } tipEl.textContent=text; tipEl.hidden=false;
  tipEl.style.left=(e.clientX+12)+"px"; tipEl.style.top=(e.clientY-34)+"px"; }
function groupOwner(gid){ if (!isOwner()) return null; const g = (data.groups||[]).find(x=>x.id===gid);
  return g && !g.mine ? h("div",{class:"muted",style:"font-size:12px"},g.owner_name) : null; }
function pcIcon(a){ return h("div",{class:"pcico"}, svg("i-pc"), h("span",{class:"st"+(a.online?" on":"")})); }

function renderPending(){
  $("pendingCount").textContent = data.pending.length;
  $("pendingEmpty").hidden = data.pending.length>0;
  $("pending").hidden = !data.pending.length;
  $("pending").replaceChildren(...data.pending.map(p=>{
    const sent = p.state === "sent";
    const act = (kind,label,cls) => h("button",{class:"btn "+cls,disabled:sent||null,onclick:ev=>decide(p,kind,ev.currentTarget)},label);
    return h("div",{class:"req "+(p.severity||"")},
      h("h3",{},p.name || "Noma'lum qurilma", sev(p.severity)),
      h("div",{class:"muted",style:"font-size:12.5px"},fmt(p.created)," · ",ago(p.created)),
      h("dl",{},
        h("dt",{},"Kompyuter"),h("dd",{},p.host||"?"),
        h("dt",{},"Foydalanuvchi"),h("dd",{},p.username||"–"),
        h("dt",{},"Qurilma"),h("dd",{},h("span",{class:"mono"},p.vid+":"+p.pid+(p.serial?"  "+p.serial:"")),"  ",p.class||""),
        String(p.action||"").startsWith("BLOCKED") ? [h("dt",{},"Holat"),h("dd",{},h("span",{class:"badge b-bad"},"Bloklangan"))] : null,
        h("dt",{},"So'rov"),h("dd",{},STATE[p.state]||p.state)),
      h("div",{class:"acts"}, act("a","Ruxsat berish","ok"), act("w","Ruxsat + fayllarni kuzatish",""), act("d","Rad etish","bad")));
  }));
}

function renderAgents(){
  const q = $("agentQ").value.trim().toLowerCase();
  const agents = data.agents.filter(a => (!q || [a.host,a.username,a.ip,a.os,a.group_name].join(" ").toLowerCase().includes(q))
    && (pcFilter==="all" || (pcFilter==="on") === !!a.online));
  $("agentCount").textContent = data.agents.length;
  $("agentsEmpty").hidden = agents.length>0;
  if (data.agents.length && !agents.length) $("agentsEmpty").querySelector(".big").textContent = "Topilmadi";
  $("agents").replaceChildren(...agents.map(a => h("tr",{class:"click",onclick:()=>loadAgent(a.id)},
    h("td",{},h("div",{class:"host"}, pcIcon(a), h("div",{},
      h("b",{},a.host||"?"), a.pending ? [" ",h("span",{class:"badge b-warn"},a.pending+" so'rov")] : null,
      h("div",{class:"muted",style:"font-size:12px"},(a.online?"onlayn":"oflayn")+(a.os?" · "+a.os:""))))),
    h("td",{},a.group_name ? [a.group_name, groupOwner(a.group_id)] : h("span",{class:"badge b-off",title:"Eski umumiy kalit bilan ulangan. Yangi o'rnatuvchi va ulanish kodi bilan qayta ulang"},"biriktirilmagan")),
    h("td",{},a.username||"–"), h("td",{class:"mono"},a.ip||"–"),
    h("td",{},h("span",{class:"badge "+(a.mode==="block"?"b-acc":"b-off")},MODE[a.mode]||a.mode||"–")),
    h("td",{},a.whitelist ?? "–"),
    h("td",{},a.unknown_24h ? h("span",{class:"badge b-HIGH"},a.unknown_24h) : "0"),
    h("td",{},a.events_24h), h("td",{class:"mono"},a.version||"–"),
    h("td",{title:fmt(a.last_seen)},ago(a.last_seen)))));
}

function renderEvents(){
  const hosts = [...new Set(data.agents.map(a=>a.host))].sort();
  const sel = $("evHost"), cur = sel.value;
  sel.replaceChildren(h("option",{value:""},"Barcha kompyuterlar"), ...hosts.map(x=>h("option",{value:x},x)));
  sel.value = hosts.includes(cur) ? cur : "";
  const q = $("evQ").value.trim().toLowerCase();
  const evs = data.events.filter(e => (evFilter==="all" || isBad(e)) && (!sel.value || e.host===sel.value)
    && (!q || [e.name,e.vid+":"+e.pid,e.username,e.host,e.class].join(" ").toLowerCase().includes(q)));
  $("eventsEmpty").hidden = evs.length>0;
  $("events").replaceChildren(...evs.map(e => h("tr",{},
    h("td",{title:e.ts},fmt(e.ts)), h("td",{},e.host), h("td",{},EVENT[e.event]||e.event),
    h("td",{},e.name||"?", h("span",{class:"muted"}," ",e.class||"")), h("td",{},vp(e)),
    h("td",{},e.event==="DEVICE_DISCONNECTED"?h("span",{class:"badge b-off"},"–"):sev(e.severity)),
    h("td",{title:e.action||""},act(e.action)), h("td",{},e.username||""))));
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
  let d; try { d = await api("/api/computer?id="+encodeURIComponent(id)); }
  catch(e){ if(!quiet) toast("Xato: "+e.message); if (e.message.includes("topilmadi")) closeDrawer(); return; }
  const a = d.agent;
  $("dDot").className = "st"+(a.online?" on":""); $("dTitle").textContent = a.host || a.id;
  $("dSub").textContent = (a.online?"onlayn":"oflayn")+" · "+(a.username||"–")+" · "+(a.ip||"");
  const kv = (k,v) => h("div",{},h("b",{},k),v);
  $("dKv").replaceChildren(kv("Holat",a.online?"onlayn":"oflayn"), kv("Foydalanuvchi",a.username||"–"),
    kv("IP",h("span",{class:"mono"},a.ip||"–")), kv("Tizim",a.os||"–"), kv("Rejim",MODE[a.mode]||a.mode||"–"),
    kv("Whitelist",a.whitelist??"–"), kv("Versiya",a.version||"–"), kv("Oxirgi aloqa",ago(a.last_seen)),
    kv("Birinchi ulangan",fmt(a.first_seen)), kv("Agent ID",h("span",{class:"mono",style:"font-size:11px"},a.id)));
  const mine = (data && data.groups || []).filter(g => isOwner() || g.mine);
  if (document.activeElement !== $("dGroup")) $("dGroup").replaceChildren(...(a.group_id ? [] : [h("option",{value:""},"— biriktirilmagan —")]),
    ...mine.map(g => h("option",{value:g.id}, g.name + (isOwner() && !g.mine ? " ("+g.owner_name+")" : ""))));
  if (document.activeElement !== $("dGroup")) $("dGroup").value = a.group_id || "";
  $("dDevCount").textContent = d.devices.length;
  $("dDevices").replaceChildren(...d.devices.map(x => {
    const now = x.last_event==="DEVICE_DISCONNECTED" ? h("span",{class:"badge b-off"},"uzilgan") : h("span",{class:"badge b-ok"},"ulangan");
    const st = x.status==="ALLOWED" ? h("span",{class:"badge b-ok"},"ruxsat etilgan") : h("span",{class:"badge b-warn"},"begona");
    return h("tr",{}, h("td",{},x.name||"?"), h("td",{},x.class||""), h("td",{},vp(x)), h("td",{class:"mono"},x.serial||"–"),
      h("td",{},st), h("td",{},now), h("td",{},x.n), h("td",{title:fmt(x.last_seen)},ago(x.last_seen)));
  }));
  $("dEvents").replaceChildren(...d.events.map(e => h("tr",{},
    h("td",{},fmt(e.ts)), h("td",{},EVENT[e.event]||e.event), h("td",{},e.name||"?"," ",vp(e)),
    h("td",{},e.event==="DEVICE_DISCONNECTED"?"–":sev(e.severity)), h("td",{title:e.action||""},act(e.action)),
    h("td",{class:"wrap"},e.reason||""))));
  $("drawer").classList.add("open"); $("drawerBg").classList.add("open");
  setHash();
}
function closeDrawer(silent){ openAgent=null; $("drawer").classList.remove("open"); $("drawerBg").classList.remove("open");
  if (!silent) setHash(); }
/* hisobotlar */
const AUDIT = {login:"Panelga kirdi",logout:"Chiqdi",login_failed:"Kirish rad etildi",register:"Ro'yxatdan o'tdi",
  decide_a:"Qurilmaga ruxsat berdi",decide_w:"Ruxsat + fayl kuzatuvi",decide_d:"Qurilmani rad etdi",forget:"Kompyuterni o'chirdi",
  group_create:"Guruh yaratdi",group_rename:"Guruh nomini o'zgartirdi",group_delete:"Guruhni o'chirdi",move:"Kompyuterni ko'chirdi",
  code_new:"Ulanish kodi oldi",code_revoke:"Kodni bekor qildi",enroll:"Kompyuter ulandi",account:"Login/parolni o'zgartirdi",
  admin_update:"Adminni o'zgartirdi",tg_link:"Telegramni uladi",tg_reset:"Telegram orqali tikladi",report:"Hisobot yuklab oldi"};
const FILEACT = {USB_CREATED:"Fleshkaga yozildi",USB_MODIFIED:"Fleshkada o'zgartirildi",USB_DELETED:"Fleshkadan o'chirildi",
  USB_RENAMED:"Nomi o'zgartirildi",COPIED_TO_HOST:"Fleshkadan kompyuterga nusxalandi",COPIED_TO_USB:"Kompyuterdan fleshkaga nusxalandi"};
const SHOW = 300;
let rInit = false, rLast = null;
function size(n){ if(n==null) return "–"; const u=["B","KB","MB","GB"]; let i=0; while(n>=1024&&i<3){n/=1024;i++;} return (i?n.toFixed(1):n)+" "+u[i]; }
function dayStart(d){ const x=new Date(d); x.setHours(0,0,0,0); return x; }
function rQuery(){
  const p = $("rPeriod").value; let from, to;
  if (p==="c"){ from = $("rFrom").value ? dayStart($("rFrom").value+"T00:00") : dayStart(Date.now()-6*864e5);
    to = $("rTo").value ? new Date(dayStart($("rTo").value+"T00:00").getTime()+864e5) : new Date(); }
  else from = dayStart(Date.now()-(Number(p)-1)*864e5);          // "to" yo'q: server hozirgi vaqtni oladi
  const q = new URLSearchParams({from:from.toISOString()});
  if (to) q.set("to", to.toISOString());
  if ($("rGroup").value) q.set("group",$("rGroup").value);
  if ($("rAgent").value) q.set("agent",$("rAgent").value);
  return q;
}
function rFillSelects(){
  if (!data) return;
  const g = $("rGroup").value, a = $("rAgent").value;
  $("rGroup").replaceChildren(h("option",{value:""},"Barcha guruhlar"),
    ...(data.groups||[]).filter(x=>isOwner()||x.mine).map(x=>h("option",{value:x.id},x.name+(isOwner()&&!x.mine?" ("+x.owner_name+")":""))));
  $("rAgent").replaceChildren(h("option",{value:""},"Barcha kompyuterlar"),
    ...(data.agents||[]).filter(x=>!g||String(x.group_id)===g).map(x=>h("option",{value:x.id},x.host||x.id)));
  $("rGroup").value = g; $("rAgent").value = [...$("rAgent").options].some(o=>o.value===a) ? a : "";
}
function initReport(){
  rFillSelects();
  if (!rInit){ rInit = true;
    $("rPeriod").addEventListener("change", ()=>{ const c=$("rPeriod").value==="c"; $("rFromBox").hidden=!c; $("rToBox").hidden=!c; if(!c) loadReport(); });
    $("rGroup").addEventListener("change", ()=>{ rFillSelects(); loadReport(); });
    $("rAgent").addEventListener("change", loadReport);
    $("rShow").addEventListener("click", loadReport);
    $("rPrint").addEventListener("click", ()=>window.print());
  }
  loadReport();
}
function more(el, shown, total, truncated){
  el.replaceChildren(); if (total > shown || truncated)
    el.append(h("div",{class:"more"}, "Ekranda "+shown+" tasi ko'rsatildi"+(truncated?" (5000 tadan ko'p)":", jami "+total)+". To'liq ro'yxat uchun Excel (CSV) ni yuklab oling."));
}
async function loadReport(){
  const q = rQuery();
  for (const a of document.querySelectorAll("[data-csv]")){ const qq = new URLSearchParams(q); qq.set("kind",a.dataset.csv);
    a.href = "/api/report.csv?"+qq; a.setAttribute("download",""); }
  let r; try { r = await api("/api/report?"+q); } catch(e){ if (e.message!=="401") toast("Xato: "+e.message); return; }
  rLast = r; const t = r.totals;
  const gname = $("rGroup").selectedOptions[0].textContent, pc = $("rAgent").selectedOptions[0].textContent;
  $("rPrintSub").textContent = fmt(r.from)+" — "+fmt(r.to)+" · "+gname+" · "+pc+" · tayyorladi: "+(data?data.admin:"");
  const st = (ic, cls, k, v) => h("div",{class:"stat"}, h("div",{class:"ic "+cls}, svg(ic)), h("div",{}, h("div",{class:"k"},k), h("div",{class:"v"},v)));
  $("rStats").replaceChildren(
    st("i-pc","blue","Faol kompyuterlar", h("span",{}, String(t.active), h("small",{}," / "+t.computers))),
    st("i-activity","green","Hodisalar / ulanishlar", h("span",{}, String(t.events), h("small",{}," / "+t.connected))),
    st("i-alert","red","Begona / bloklangan", h("span",{}, String(t.unknown), h("small",{}," / "+t.blocked))),
    st("i-usb","orange","Fayllar: fleshkaga / undan", h("span",{}, String(t.to_usb), h("small",{}," / "+t.from_usb))));
  $("rPcs").replaceChildren(...(r.computers.length ? r.computers.map(c => h("tr",{},
    h("td",{},h("b",{},c.host||c.id)), h("td",{},c.group_name||"–"), h("td",{},c.username||"–"), h("td",{},c.events),
    h("td",{},c.connected), h("td",{}, c.unknown ? h("span",{class:"badge b-warn"},c.unknown) : "0"), h("td",{},c.blocked),
    h("td",{},c.approved+" / "+c.denied), h("td",{title:fmt(c.last_seen)},ago(c.last_seen)))) : [h("tr",{},h("td",{colspan:9,class:"muted"},"Kompyuter yo'q"))]));
  $("rDevs").replaceChildren(...(r.devices.length ? r.devices.map(d => h("tr",{},
    h("td",{},d.name||"?"), h("td",{},vp(d)), h("td",{},d.class||""), h("td",{},d.n), h("td",{},d.computers), h("td",{},d.blocked||0)))
    : [h("tr",{},h("td",{colspan:6,class:"muted"},"Bu davrda begona qurilma bo'lmagan"))]));
  $("rFilesN").textContent = r.files.length;
  $("rFiles").replaceChildren(...(r.files.length ? r.files.slice(0,SHOW).map(f => h("tr",{},
    h("td",{},fmt(f.ts)), h("td",{},f.host||""), h("td",{},f.username||""), h("td",{},(f.name||"?")+" ",vp(f)),
    h("td",{},FILEACT[f.action]||f.action), h("td",{class:"path mono",title:(f.path||"")+(f.dest_path?" → "+f.dest_path:"")},
      f.path||"", f.dest_path?" → "+f.dest_path:""), h("td",{},size(f.size))))
    : [h("tr",{},h("td",{colspan:7,class:"muted"},"Fayl faoliyati yo'q. U faqat \"Ruxsat + fayllarni kuzatish\" berilgan qurilmalar uchun yoziladi."))]));
  more($("rFilesMore"), Math.min(SHOW,r.files.length), r.files.length, r.files_truncated);
  $("rEvN").textContent = r.events.length;
  $("rEvents").replaceChildren(...(r.events.length ? r.events.slice(0,SHOW).map(e => h("tr",{},
    h("td",{},fmt(e.ts)), h("td",{},e.host||""), h("td",{},EVENT[e.event]||e.event), h("td",{},e.name||"?"), h("td",{},vp(e)),
    h("td",{},e.event==="DEVICE_DISCONNECTED"?"–":sev(e.severity)), h("td",{title:e.action||""},act(e.action)), h("td",{},e.username||"")))
    : [h("tr",{},h("td",{colspan:8,class:"muted"},"Bu davrda hodisa yo'q"))]));
  more($("rEvMore"), Math.min(SHOW,r.events.length), r.events.length, r.events_truncated);
  $("rAuN").textContent = r.audit.length;
  $("rAudit").replaceChildren(...(r.audit.length ? r.audit.slice(0,SHOW).map(a => h("tr",{},
    h("td",{},fmt(a.ts)), h("td",{},a.admin||"–"), h("td",{}, a.action==="login_failed" ? h("span",{class:"badge b-bad"},AUDIT[a.action]) : (AUDIT[a.action]||a.action)),
    h("td",{},a.target||""), h("td",{class:"wrap"},a.detail||""), h("td",{class:"mono"},a.ip||"")))
    : [h("tr",{},h("td",{colspan:6,class:"muted"},"Bu davrda amal yo'q"))]));
  more($("rAuMore"), Math.min(SHOW,r.audit.length), r.audit.length, r.audit_truncated);
}
$("dClose").addEventListener("click", ()=>closeDrawer());
$("drawerBg").addEventListener("click", ()=>closeDrawer());
document.addEventListener("keydown", e => { if (e.key==="Escape") closeDrawer(); });
$("dMove").addEventListener("click", async ()=>{
  const g = $("dGroup").value; if (!openAgent || !g) return;
  try { await api("/api/move",{agent:openAgent, group:Number(g)}); toast("Kompyuter ko'chirildi"); refresh(); } catch(e){ toast("Xato: "+e.message); }
});
$("dForget").addEventListener("click", async ()=>{
  if (!openAgent || !confirm("Kompyuter va uning barcha hodisalari paneldan o'chirilsinmi?\nUning kaliti darhol bekor bo'ladi. Qayta ulash uchun yangi ulanish kodi kerak bo'ladi.")) return;
  try { await api("/api/forget",{agent:openAgent}); closeDrawer(); toast("O'chirildi"); refresh(); } catch(e){ toast("Xato: "+e.message); }
});

/* login/parolni unutdim */
let fToken = null;
function fShow(n){ for (const i of [1,2,3]) $("fStep"+i).hidden = i!==n; $("fErr").textContent=""; }
$("forgotBtn").addEventListener("click", ()=>{ $("loginForm").hidden=true; $("forgotForm").hidden=false; fShow(1); $("fPhone").focus(); });
$("fBack").addEventListener("click", ()=>{ $("forgotForm").hidden=true; $("loginForm").hidden=false; fToken=null; });
$("fSend").addEventListener("click", async ()=>{
  $("fErr").textContent="";
  try { const r = await api("/api/tg/forgot",{phone:$("fPhone").value}); fToken = r.token; fShow(2);
    $("fSub").textContent = r.message; $("fCode").focus(); }
  catch(e){ $("fErr").textContent = e.message; }
});
$("fResend").addEventListener("click", async ()=>{ try { await api("/api/tg/resend",{token:fToken}); $("fWait").textContent="yuborildi"; }
  catch(e){ $("fErr").textContent = e.message; } });
async function fVerify(){ $("fErr").textContent="";
  try { await api("/api/tg/verify",{token:fToken, code:$("fCode").value}); fShow(3);
    $("fSub").textContent = "Kod tasdiqlandi. Yangi login va parolni kiriting (loginingiz botdagi xabarda)."; $("fUser").focus(); }
  catch(e){ $("fErr").textContent = e.message; } }
$("fVerify").addEventListener("click", fVerify);
$("fCode").addEventListener("keydown", e => { if (e.key==="Enter"){ e.preventDefault(); fVerify(); } });
$("fSave").addEventListener("click", async ()=>{
  $("fErr").textContent="";
  if ($("fPass").value !== $("fPass2").value){ $("fErr").textContent="Parollar mos emas"; return; }
  try { await api("/api/tg/reset",{token:fToken, user:$("fUser").value.trim(), password:$("fPass").value});
    $("forgotForm").hidden=true; $("loginForm").hidden=false; for (const id of ["fPass","fPass2","fCode","fPhone"]) $(id).value="";
    toast("Login va parol yangilandi"); showApp(); refresh(); }
  catch(e){ $("fErr").textContent = e.message; }
});

/* profil: Telegramni ulash */
let linkFlow = null;
async function loadMe(){
  let me; try { me = await api("/api/me"); } catch(e){ return; }
  $("tgCard").hidden = !me.telegram;
  $("tgState").replaceChildren(me.phone ? h("span",{class:"badge b-ok"},"ulangan") : h("span",{class:"badge b-warn"},"ulanmagan"));
  $("tgInfo").textContent = me.phone ? "Raqam: "+me.phone+". Login yoki parolni unutsangiz, login sahifasidagi \"Login yoki parolni unutdim\" orqali tiklaysiz."
    : "Telegram ulansa, login yoki parolni unutganingizda botga keladigan kod bilan tiklay olasiz.";
  $("tgLinkBtn").textContent = me.phone ? "Boshqa raqamga almashtirish" : "Telegramni ulash";
}
$("tgLinkBtn").addEventListener("click", ()=>{
  if (linkFlow) linkFlow.stop();
  linkFlow = tgFlow($("tgLinkBox"), "link", async t => {
    try { const r = await api("/api/tg/link",{token:t}); toast("Telegram ulandi: "+r.phone); loadMe(); }
    catch(e){ toast("Xato: "+e.message); }
  });
});

/* guruhlar va ulanish kodlari */
const MINUTES = [[15,"15 daqiqa"],[60,"1 soat"],[240,"4 soat"],[1440,"1 kun"]];
function left(ts){ const s = Math.max(0, (new Date(ts) - Date.now())/1000);
  if (s < 60) return Math.floor(s)+" soniya"; if (s < 3600) return Math.floor(s/60)+" daqiqa";
  return Math.floor(s/3600)+" soat "+Math.floor(s%3600/60)+" daqiqa"; }
function dlink(code){ return location.origin + "/download/windows?code=" + encodeURIComponent(code); }
function linuxCmd(code){ return "curl -fsSL " + location.origin + "/download/linux -o deviceguard.tar.gz && tar xzf deviceguard.tar.gz && sudo ./deviceguard/install.sh --code " + code + " --server " + location.origin; }
async function copy(text){ try { await navigator.clipboard.writeText(text); toast("Nusxalandi: "+text); }
  catch(e){ toast(text); } }
function renderGroups(){
  if (!data || !data.groups) return;
  const box = $("groups");
  if (box.contains(document.activeElement) && document.activeElement.tagName==="SELECT") return;  // tanlash paytida yangilamaslik
  box.replaceChildren(...data.groups.map(g => {
    const sel = h("select",{"aria-label":"Kod muddati"}, ...MINUTES.map(([m,t])=>h("option",{value:m},t)));
    sel.value = "60";
    const codes = g.codes.map(c => h("div",{class:"codebox"},
      h("div",{class:"left"}, h("div",{class:"code"},c.code),
        h("small",{},"Yana "+left(c.expires)+" amal qiladi · "+c.uses+" ta kompyuter ulandi")),
      h("div",{class:"acts"},
      h("button",{class:"btn icon",title:"Kodni nusxalash","aria-label":"Kodni nusxalash",onclick:()=>copy(c.code)},svg("i-copy")),
      h("button",{class:"btn",title:"Kod yozilgan o'rnatuvchini yuklab olish havolasi",onclick:()=>copy(dlink(c.code))},"Windows havolasi"),
      h("button",{class:"btn",title:"Linux terminalida ishga tushiriladigan buyruq (Ubuntu, Debian)",onclick:()=>copy(linuxCmd(c.code))},"Linux buyrug'i"),
      h("button",{class:"btn bad",onclick:()=>revoke(c.code)},"Bekor qilish"))));
    return h("div",{class:"card grp"},
      h("header",{}, h("div",{}, h("div",{class:"gname"},g.name),
          h("div",{class:"meta"}, g.computers+" ta kompyuter", isOwner() && !g.mine ? " · egasi: "+g.owner_name : "")),
        h("span",{class:"sp"}),
        h("button",{class:"btn ghost",onclick:()=>renameGroup(g)},"Nomini o'zgartirish"),
        h("button",{class:"btn ghost",onclick:()=>deleteGroup(g),disabled:g.computers>0||null,
          title:g.computers>0?"Avval kompyuterlarni boshqa guruhga o'tkazing":"Guruhni o'chirish"},"O'chirish")),
      h("div",{class:"pad"},
        h("div",{class:"inline"}, h("button",{class:"btn primary",onclick:ev=>newCode(g, sel.value, ev.currentTarget)},svg("i-key"),"Ulanish kodi olish"),
          h("span",{class:"muted"},"muddati:"), sel),
        codes.length ? codes : h("div",{class:"muted",style:"margin-top:10px;font-size:13px"},"Faol kod yo'q")));
  }));
}
async function newCode(g, minutes, btn){
  btn.disabled = true;
  try { const r = await api("/api/codes",{group:g.id, minutes:Number(minutes)});
    await refresh(); copy(dlink(r.code)); }
  catch(e){ toast("Xato: "+e.message); }
  finally { btn.disabled = false; }
}
async function revoke(code){
  if (!confirm(code+" kodi bekor qilinsinmi? U bilan ulangan kompyuterlar ishlashda davom etadi.")) return;
  try { await api("/api/codes/revoke",{code}); refresh(); } catch(e){ toast("Xato: "+e.message); }
}
async function renameGroup(g){
  const name = prompt("Guruhning yangi nomi", g.name); if (!name || name===g.name) return;
  try { await api("/api/groups/rename",{id:g.id, name}); refresh(); } catch(e){ toast("Xato: "+e.message); }
}
async function deleteGroup(g){
  if (!confirm('"'+g.name+'" guruhi o\'chirilsinmi?')) return;
  try { await api("/api/groups/delete",{id:g.id}); toast("Guruh o'chirildi"); refresh(); } catch(e){ toast("Xato: "+e.message); }
}
$("grpForm").addEventListener("submit", async e=>{
  e.preventDefault();
  try { await api("/api/groups",{name:$("grpName").value}); $("grpName").value=""; toast("Guruh qo'shildi"); refresh(); }
  catch(err){ toast("Xato: "+err.message); }
});

/* adminlar (faqat bosh admin) */
let pwTarget = null;
async function loadAdmins(){
  if (!isOwner()) return;
  let r; try { r = await api("/api/admins"); } catch(e){ return; }
  $("admCount").textContent = r.admins.length; $("admEmpty").hidden = r.admins.length>0;
  $("regState").textContent = r.registration ? "Ro'yxatdan o'tish ochiq" : "Ro'yxatdan o'tish yopiq";
  $("admins").replaceChildren(...r.admins.map(a => h("tr",{},
    h("td",{},h("div",{class:"host"},h("div",{class:"avatar",style:"width:30px;height:30px;font-size:13px"},a.username.slice(0,1)),h("b",{},a.username))),
    h("td",{class:"mono"},a.phone || "–"),
    h("td",{},a.disabled ? h("span",{class:"badge b-bad"},"bloklangan") : h("span",{class:"badge b-ok"},"faol")),
    h("td",{},a.groups), h("td",{},a.computers), h("td",{title:fmt(a.created)},ago(a.created)),
    h("td",{title:fmt(a.last_login)},a.last_login?ago(a.last_login):"hali kirmagan"),
    h("td",{},h("div",{class:"inline"},
      h("button",{class:"btn",onclick:()=>{ pwTarget=a; $("pwFor").textContent=a.username; $("pwNew").value=""; $("pwErr").textContent=""; $("pwBg").hidden=false; $("pwNew").focus(); }},"Parolni tiklash"),
      h("button",{class:"btn "+(a.disabled?"":"bad"),onclick:()=>toggleAdmin(a)},a.disabled?"Blokdan chiqarish":"Bloklash"))))));
}
async function toggleAdmin(a){
  if (!a.disabled && !confirm(a.username+" bloklansinmi? U panelga kira olmaydi, kompyuterlari ishlashda davom etadi.")) return;
  try { await api("/api/admins/update",{id:a.id, disabled:!a.disabled}); toast("Saqlandi"); loadAdmins(); } catch(e){ toast("Xato: "+e.message); }
}
$("pwCancel").addEventListener("click", ()=>{ $("pwBg").hidden=true; });
$("pwForm").addEventListener("submit", async e=>{
  e.preventDefault(); $("pwErr").textContent="";
  try { await api("/api/admins/update",{id:pwTarget.id, password:$("pwNew").value}); $("pwBg").hidden=true;
    toast(pwTarget.username+" paroli yangilandi"); loadAdmins(); }
  catch(err){ $("pwErr").textContent = err.message; }
});

/* profil */
function pwScore(p){ let s=0; if(p.length>=8)s++; if(p.length>=12)s++; if(/[a-z]/.test(p)&&/[A-Z]/.test(p))s++; if(/\d/.test(p))s++; if(/[^A-Za-z0-9]/.test(p))s++; return s; }
$("aNew").addEventListener("input", ()=>{ const p=$("aNew").value, s=pwScore(p);
  const c = ["var(--bad)","var(--bad)","var(--warn)","var(--warn)","var(--ok)","var(--ok)"][s];
  $("pwMeter").style.width = p ? (Math.max(1,s)/5*100)+"%" : "0"; $("pwMeter").style.background = c;
  $("pwHint").textContent = !p ? "Kamida 8 belgi. O'zgartirmaslik uchun bo'sh qoldiring." :
    p.length<8 ? "Juda qisqa" : ["Kuchsiz","Kuchsiz","O'rtacha","Yaxshi","Kuchli","Juda kuchli"][s]; });
$("acctForm").addEventListener("reset", ()=>{ setTimeout(()=>{ $("acctErr").textContent=""; $("aUser").value = data ? data.admin : "";
  $("pwMeter").style.width="0"; $("pwHint").textContent="Kamida 8 belgi. O'zgartirmaslik uchun bo'sh qoldiring."; }); });
$("acctForm").addEventListener("submit", async e=>{
  e.preventDefault(); $("acctErr").textContent="";
  const user=$("aUser").value.trim(), pw=$("aNew").value;
  if (pw !== $("aNew2").value){ $("acctErr").textContent="Yangi parollar mos emas"; return; }
  if (pw && pw.length < 8){ $("acctErr").textContent="Yangi parol kamida 8 belgi bo'lsin"; return; }
  if (data && user===data.admin && !pw){ $("acctErr").textContent="Hech narsa o'zgarmadi"; return; }
  $("acctSave").disabled=true;
  try { const r = await api("/api/account",{current:$("aCur").value,user,password:pw});
    $("acctForm").reset(); toast("Saqlandi. Login: "+r.user); refresh(); }
  catch(err){ if (err.message !== "401") $("acctErr").textContent = err.message; }
  finally { $("acctSave").disabled=false; }
});

/* filtrlar */
function setEvFilter(f){ evFilter=f; for (const b of $("evSeg").children) b.classList.toggle("on", b.dataset.f===f); if (data) render(); }
$("agentQ").addEventListener("input", ()=> data && renderAgents());
$("evQ").addEventListener("input", ()=> data && renderEvents());
$("evHost").addEventListener("change", ()=> data && renderEvents());
$("evSeg").addEventListener("click", e => { const f=e.target.dataset.f; if(f) setEvFilter(f); });
$("pcSeg").addEventListener("click", e => { const f=e.target.dataset.f; if(!f) return; pcFilter=f;
  for (const b of $("pcSeg").children) b.classList.toggle("on", b.dataset.f===f); data && renderAgents(); });

/* ishga tushirish: #view yoki #view/agentId (eski #pc=ID havolalari ham ishlaydi) */
buildNav();
(function(){
  const raw = location.hash.slice(1);
  if (raw.startsWith("pc=")){ go("computers", true); openAgent = decodeURIComponent(raw.slice(3)); return; }
  const [v, pc] = raw.split("/");
  go(v || "overview", true);
  if (pc) openAgent = decodeURIComponent(pc);
})();
refresh();

/* ===== tanishtiruv sahifasi ===== */
(function(){
  const intro = document.getElementById("intro");
  if (!intro) return;
  const q = (s,r)=> (r||document).querySelector(s), qa = (s,r)=> [...(r||document).querySelectorAll(s)];
  let started = false;

  window.introVisible = ()=> !sessionStorage.getItem("dgIntroSeen") && location.hash !== "#kirish";
  function enter(){
    sessionStorage.setItem("dgIntroSeen","1");
    intro.hidden = true; document.getElementById("login").hidden = false;
    window.scrollTo(0,0);
    const u = document.getElementById("u"); if (u) u.focus();
  }
  qa("[data-enter]", intro).forEach(b => b.addEventListener("click", enter));
  const back = document.getElementById("backIntro");
  if (back) back.addEventListener("click", ()=>{
    sessionStorage.removeItem("dgIntroSeen"); document.getElementById("login").hidden = true; intro.hidden = false; window.scrollTo(0,0); start(); });

  /* kun/tun: asosiy mavzu tugmasi bilan bir xil */
  q("#introTheme").addEventListener("click", ()=>{
    const t = document.getElementById("themeTop"); if (t) t.click();
    else { const r = document.documentElement; r.dataset.theme = r.dataset.theme==="dark" ? "light" : "dark"; try{localStorage.setItem("dg-theme", r.dataset.theme);}catch(e){} }
  });

  /* silliq skroll (CSP/hash bilan to'qnashmasligi uchun) */
  qa('.inav nav a, .ictas a', intro).forEach(a => a.addEventListener("click", e=>{
    const t = q(a.getAttribute("href")); if (t){ e.preventDefault(); t.scrollIntoView({behavior:"smooth", block:"start"}); } }));

  /* sarlavhadagi yozuv */
  const words = ["real vaqtda ushlanadi","bir soniyada bloklanadi","adminga xabar beriladi","izsiz qolmaydi"];
  function typer(){
    const el = q("#rot"); let w=0, c=0, del=false;
    (function tick(){
      const s = words[w];
      el.textContent = s.slice(0,c);
      if (!del && c===s.length){ del=true; return setTimeout(tick,1500); }
      if (del && c===0){ del=false; w=(w+1)%words.length; }
      c += del ? -1 : 1;
      setTimeout(tick, del ? 28 : 65);
    })();
  }

  /* hero sahnasi: USB ulanadi -> tekshiriladi -> qaror */
  function stageLoop(){
    const st = q("#stage"), v = q("#verdict"), t = q("#vText"), sub = q("#vSub");
    const ic = v.querySelector("use");
    const set = (cls,txt,s,icon)=>{ v.className="verdict "+cls; t.textContent=txt; sub.textContent=s; ic.setAttribute("href",icon); };
    const seq = [["wait","Tekshirilmoqda…","VID:PID va seriya raqami o'qilmoqda","#i-activity"],
                 ["ok","Ruxsat etildi","Ishonchli ro'yxatda","#i-check"],
                 ["wait","Tekshirilmoqda…","Qurilma klassi tahlil qilinmoqda","#i-activity"],
                 ["bad","Bloklandi","Begona qurilma, admin xabardor","#i-x"]];
    let i=0;
    (function run(){
      st.classList.remove("go"); set("wait","Kutilmoqda","USB ulanishi kutilmoqda","#i-shield");
      setTimeout(()=>{ st.classList.add("go"); set(...seq[i%4]); },900);
      setTimeout(()=>set(...seq[(i%4)+1 > 3 ? 3 : (i%4)+1]),2600);
      i += 2;
      setTimeout(run, 6200);
    })();
  }

  /* sinov maydoni */
  const FLOWS = {
    ok:[["Qurilma ulandi","Kingston DataTraveler 32GB, VID:PID 0951:1666"],["Whitelist tekshiruvi","Qurilma ishonchli ro'yxatda topildi","good"],
        ["Natija: RUXSAT","Hodisa jurnalga INFO sifatida yozildi","good"]],
    unk:[["Qurilma ulandi","Noma'lum flesh, VID:PID 058F:6387"],["Whitelist tekshiruvi","Ro'yxatda yo'q","bad"],
        ["Qurilma to'xtatildi","Admin qarorigacha foydalanib bo'lmaydi","bad"],["Telegramga xabar yuborildi","Admin panelda 'Ruxsat' yoki 'Rad etish' ni bosadi"],["Hodisa yozildi","Xavf darajasi: HIGH"]],
    bad:[["Qurilma ulandi","Flesh o'zini klaviatura deb tanishtirdi"],["Klass tekshiruvi","Disk + HID klaviatura aralash: BadUSB belgisi","bad"],
        ["Darhol bloklandi","Buyruq yuborishdan oldin to'xtatildi","bad"],["Admin ogohlantirildi","Telegram + panelda qizil belgi"],["Hodisa yozildi","Xavf darajasi: CRITICAL"]]
  };
  let simTimer=[];
  function play(k){
    simTimer.forEach(clearTimeout); simTimer=[];
    const ol = q("#flow"); ol.replaceChildren();
    FLOWS[k].forEach((s,i)=>{
      const li = document.createElement("li"); if (s[2]) li.className = s[2];
      const n = document.createElement("span"); n.className="n"; n.textContent=i+1;
      const d = document.createElement("div"), b = document.createElement("b"), sm = document.createElement("small");
      b.textContent = s[0]; sm.textContent = s[1]; d.append(b,sm); li.append(n,d); ol.append(li);
      simTimer.push(setTimeout(()=>li.classList.add("show"), 350 + i*750));
    });
  }
  qa(".pick", intro).forEach(b => b.addEventListener("click", ()=>{
    qa(".pick",intro).forEach(x=>x.classList.toggle("on", x===b)); play(b.dataset.k); }));

  /* ko'ringanda paydo bo'lish + kartada kursor nuri */
  const io = new IntersectionObserver(es=>es.forEach(e=>{ if(e.isIntersecting){ e.target.classList.add("in"); io.unobserve(e.target);} }),{threshold:.12});
  qa(".ft", intro).forEach(c => c.addEventListener("pointermove", e=>{
    const r=c.getBoundingClientRect(); c.style.setProperty("--mx",(e.clientX-r.left)+"px"); c.style.setProperty("--my",(e.clientY-r.top)+"px"); }));

  function start(){
    qa(".rev", intro).forEach(el => io.observe(el));
    setTimeout(()=>qa('.rev', intro).forEach(e=>e.classList.add('in')), 3500);
    if (started) return; started = true;
    typer(); stageLoop(); play("ok");
  }
  window.introStart = start;
})();
</script>
</body>
</html>
"""
