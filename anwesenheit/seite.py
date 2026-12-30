"""Die Weboberfläche (eine Seite). Stil wie die übrigen Dashboards."""

PAGE = r"""<!doctype html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<meta name="apple-mobile-web-app-title" content="BT-Anwesenheit">
<meta name="theme-color" content="#0b0e11">
<title>BT-Anwesenheit MK1</title>
<link rel="apple-touch-icon" href="icon.png">
<link rel="icon" type="image/png" href="icon.png">
<style>
:root{
  --bg:#0b0e11;--bg2:#11161b;--panel:#151b21;--panel2:#1b232b;--line:#26313b;--line2:#33414d;
  --txt:#d9e1e8;--dim:#8796a3;--mute:#5d6b77;
  --amber:#f5a524;--amber2:#ffc463;--teal:#2dd4bf;--teal2:#5eead4;
  --red:#f26d6d;--green:#4ade80;--blue:#60a5fa;--violet:#a78bfa;
  --mono:ui-monospace,"SF Mono","Cascadia Mono",Consolas,"Roboto Mono",monospace;
  --sans:system-ui,-apple-system,"Segoe UI",Roboto,"Helvetica Neue",Arial,sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;background:var(--bg);color:var(--txt);font-family:var(--sans);font-size:14px}
body{background-image:linear-gradient(rgba(45,212,191,.025) 1px,transparent 1px),
  linear-gradient(90deg,rgba(45,212,191,.025) 1px,transparent 1px);background-size:32px 32px;min-height:100vh}
a{color:var(--teal);text-decoration:none}
button,input,select{font:inherit;color:var(--txt)}
.top{position:sticky;top:0;z-index:20;display:flex;align-items:center;gap:14px;padding:12px 20px;
  padding-top:max(12px,env(safe-area-inset-top));
  background:rgba(11,14,17,.92);backdrop-filter:blur(8px);-webkit-backdrop-filter:blur(8px);border-bottom:1px solid var(--line);flex-wrap:wrap}
.brand{display:flex;align-items:center;gap:12px;min-width:0}
.logo{width:28px;height:28px;border:1.5px solid var(--amber);display:grid;place-items:center;transform:rotate(45deg);flex:none}
.logo i{width:9px;height:9px;background:var(--amber);display:block}
.brand h1{margin:0;font-size:14px;letter-spacing:.18em;text-transform:uppercase;font-weight:600}
.brand .sub{font-family:var(--mono);font-size:11px;color:var(--dim);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:56vw}
.ver{font-family:var(--mono);font-size:10px;color:var(--amber);border:1px solid rgba(245,165,36,.4);padding:2px 6px;letter-spacing:.08em}
.spacer{flex:1}
.chips{display:flex;gap:8px;flex-wrap:wrap}
.chip{display:flex;align-items:center;gap:7px;font-family:var(--mono);font-size:11px;color:var(--dim);
  border:1px solid var(--line);background:var(--bg2);padding:5px 9px;text-transform:uppercase;letter-spacing:.08em}
.dot{width:7px;height:7px;border-radius:50%;background:var(--mute)}
.dot.ok{background:var(--green);box-shadow:0 0 8px rgba(74,222,128,.6)}
.dot.err{background:var(--red);box-shadow:0 0 8px rgba(242,109,109,.6)}
.dot.warn{background:var(--amber);box-shadow:0 0 8px rgba(245,165,36,.6)}
.dot.off{background:var(--mute)}
.tabs{display:flex;gap:2px}
.tab{background:transparent;border:1px solid transparent;border-bottom:2px solid transparent;color:var(--dim);
  padding:7px 12px;cursor:pointer;font-size:12px;letter-spacing:.12em;text-transform:uppercase}
.tab:hover{color:var(--txt)}
.tab.on{color:var(--amber);border-bottom-color:var(--amber)}
main{padding:18px 20px 40px;max-width:1500px;margin:0 auto}
.view{display:none}.view.on{display:block}
.grid{display:grid;gap:14px}
.kpis{grid-template-columns:repeat(auto-fill,minmax(150px,1fr))}
.panel{background:var(--panel);border:1px solid var(--line);position:relative;min-width:0}
.panel::before{content:"";position:absolute;left:-1px;top:-1px;width:10px;height:10px;border-left:2px solid var(--amber);border-top:2px solid var(--amber)}
.ph{display:flex;align-items:center;gap:10px;padding:10px 14px;border-bottom:1px solid var(--line);
  font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim);flex-wrap:wrap}
.ph b{color:var(--txt);font-weight:600}
.ph .r{margin-left:auto;font-family:var(--mono);letter-spacing:.04em;text-transform:none}
.pb{padding:14px}
.kpi{padding:12px 14px}
.kpi .l{font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim);display:flex;align-items:center;gap:7px}
.kpi .l i{width:8px;height:8px;display:inline-block;flex:none}
.kpi .v{font-family:var(--mono);font-size:25px;margin-top:6px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.kpi .v small{font-size:13px;color:var(--dim);margin-left:4px}
.kpi .s{font-family:var(--mono);font-size:11px;color:var(--dim);margin-top:4px;min-height:14px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.main2{grid-template-columns:minmax(0,1.45fr) minmax(0,1fr);margin-top:14px}
.cols3{grid-template-columns:repeat(auto-fit,minmax(300px,1fr));margin-top:14px;align-items:start}
@media (max-width:1000px){.main2{grid-template-columns:1fr}}
.schema{display:flex;flex-direction:column}.schema .pb{flex:1;display:flex;align-items:center}
.schema svg{width:100%;height:auto;display:block}
.kv.wrap dd{white-space:normal;text-align:right}
.box{fill:#11161b;stroke:#33414d;stroke-width:1.2}
.box.act{stroke:#f5a524}
.bt{font-family:ui-monospace,Consolas,monospace;font-size:9px;fill:#8796a3;letter-spacing:.14em}
.bv{font-family:ui-monospace,Consolas,monospace;font-size:12px;fill:#d9e1e8}
.bs{font-family:ui-monospace,Consolas,monospace;font-size:9.5px;fill:#5d6b77}
.pipe{stroke:#26313b;stroke-width:5;fill:none;stroke-linecap:round}
.fl{stroke-width:2.5;fill:none;stroke-dasharray:6 9;animation:dash 1.1s linear infinite;opacity:0;stroke-linecap:round}
.fl.on{opacity:1}.fl.rev{animation-direction:reverse}
@keyframes dash{to{stroke-dashoffset:-30}}
.glow{opacity:.15;transition:opacity .4s}.glow.on{opacity:1}
.kv{display:grid;grid-template-columns:auto 1fr;gap:6px 14px;font-size:12.5px;align-items:baseline}
.kv dt{color:var(--dim);min-width:0}
.kv dd{margin:0;font-family:var(--mono);text-align:right;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;line-height:1.75}
.kv dt.sec{grid-column:1/3;color:var(--mute);font-size:10px;letter-spacing:.16em;text-transform:uppercase;margin-top:6px;border-bottom:1px solid var(--line);padding-bottom:3px}
.tbl{width:100%;border-collapse:collapse;font-size:12.5px}
.tbl th{font-size:10px;letter-spacing:.14em;text-transform:uppercase;color:var(--mute);font-weight:500;text-align:right;padding:6px 8px;border-bottom:1px solid var(--line)}
.tbl th:first-child,.tbl td:first-child{text-align:left}
.tbl td{padding:7px 8px;border-bottom:1px solid rgba(38,49,59,.6);font-family:var(--mono);text-align:right;white-space:nowrap}
.tbl td.t{font-family:var(--sans);color:var(--dim);white-space:normal}
.tbl tr.grp td{font-family:var(--sans);color:var(--amber);font-size:10.5px;letter-spacing:.16em;text-transform:uppercase;padding-top:14px;border-bottom:1px solid var(--line2)}
.badge{font-family:var(--mono);font-size:11px;padding:2px 7px;border:1px solid var(--line2);color:var(--dim);white-space:nowrap}
.badge.ok{color:var(--green);border-color:rgba(74,222,128,.35)}
.badge.warn{color:var(--amber);border-color:rgba(245,165,36,.4)}
.badge.err{color:var(--red);border-color:rgba(242,109,109,.4)}
.badge.info{color:var(--blue);border-color:rgba(96,165,250,.4)}
.chartwrap{position:relative;height:300px}
canvas{display:block;width:100%;height:100%}
.rng{display:flex;gap:4px;margin-left:auto;flex-wrap:wrap}
.rng button,.btn{background:var(--bg2);border:1px solid var(--line2);color:var(--dim);padding:5px 10px;cursor:pointer;
  font-family:var(--mono);font-size:11px;letter-spacing:.06em}
.rng button.on{color:var(--amber);border-color:var(--amber)}
.btn:hover,.rng button:hover{color:var(--txt);border-color:var(--dim)}
.btn.pri{color:#111;background:var(--amber);border-color:var(--amber);font-weight:600}
.btn.pri:hover{background:var(--amber2)}
.btn.dng{color:var(--red);border-color:rgba(242,109,109,.4)}
.btn:disabled{opacity:.5;cursor:default}
.legend{display:flex;gap:14px;flex-wrap:wrap;font-family:var(--mono);font-size:11px;color:var(--dim);padding:8px 14px 10px}
.legend span{cursor:pointer;user-select:none}
.legend span.aus{opacity:.35;text-decoration:line-through}
.legend i{display:inline-block;width:12px;height:3px;margin-right:6px;vertical-align:middle}
.tip{position:absolute;pointer-events:none;background:rgba(11,14,17,.95);border:1px solid var(--line2);padding:8px 10px;
  font-family:var(--mono);font-size:11px;display:none;white-space:nowrap;z-index:5}
.form{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:12px 16px}
.f label{display:block;font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--dim);margin-bottom:5px}
.f input[type=text],.f input[type=number],.f input[type=password]{width:100%;background:var(--bg2);border:1px solid var(--line2);
  padding:8px 10px;font-family:var(--mono);font-size:13px;outline:none;border-radius:0}
.f input:focus{border-color:var(--teal)}
.f .h{font-size:11px;color:var(--mute);margin-top:4px}
.chk{display:flex;align-items:center;gap:8px;font-size:13px;cursor:pointer;margin-top:22px;text-transform:none!important;letter-spacing:0!important;color:var(--txt)!important}
.chk input{accent-color:var(--amber);width:16px;height:16px}
.acts{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:16px}
.msg{font-family:var(--mono);font-size:12px;color:var(--dim)}
.msg.ok{color:var(--green)}.msg.err{color:var(--red)}
.log{font-family:var(--mono);font-size:11.5px;color:var(--dim);max-height:260px;overflow:auto;white-space:pre-wrap;line-height:1.55}
.search{background:var(--bg2);border:1px solid var(--line2);padding:6px 10px;font-family:var(--mono);font-size:12px;width:220px;outline:none}
.topic{color:var(--teal);font-size:11.5px}
.werkzeug{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
.werkzeug select.search{width:auto;cursor:pointer}
.tbl th.mq,.tbl td.mq{width:34px;text-align:center;padding-left:4px;padding-right:4px}
.tbl td.mq input{accent-color:var(--amber);width:16px;height:16px;cursor:pointer;vertical-align:middle;margin:0}
.tbl td.mq input:disabled{cursor:not-allowed;opacity:.4}
.tbl tr.aus td.topic{color:var(--mute);text-decoration:line-through}
.tbl tr.aus td.t{opacity:.6}
.tbl tr.grp td.mq{border-bottom:1px solid var(--line2)}
#allTbl td.t,#allTbl th.l,#allTbl tr.grp td{text-align:left}
.tbl tr.grp .cnt{color:var(--mute);letter-spacing:.04em;margin-left:6px;font-family:var(--mono);text-transform:none}
.pfad{color:var(--mute);font-size:11px}
.empty{color:var(--mute);font-family:var(--mono);font-size:12px;padding:6px 0}
.banner{border:1px solid rgba(242,109,109,.4);background:rgba(242,109,109,.07);color:var(--red);padding:10px 14px;
  font-family:var(--mono);font-size:12px;margin-bottom:14px;display:none}
.banner.info{border-color:rgba(245,165,36,.4);background:rgba(245,165,36,.06);color:var(--amber)}
.banner a{color:inherit;text-decoration:underline;cursor:pointer}
.prog{height:3px;background:var(--bg2);margin-top:8px;position:relative;overflow:hidden}
.prog i{position:absolute;left:0;top:0;bottom:0;background:var(--amber);transition:width .4s}
.steps{margin:0 0 12px;padding-left:20px;color:var(--dim);font-size:13px;line-height:1.7}
.steps b{color:var(--txt)}
.key{display:inline-block;font-family:var(--mono);font-size:11px;border:1px solid var(--line2);padding:0 6px;color:var(--teal)}
.sub2{border-top:1px solid var(--line);margin-top:16px;padding-top:14px}
.sub2 h3{margin:0 0 10px;font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--dim);font-weight:600}
.found button{display:block;margin-top:6px}
.note{font-size:12px;color:var(--mute);margin-top:8px;line-height:1.5}
@media (min-width:760px){.span2{grid-column:span 2}}
@media (max-width:600px){
  .top{padding:10px 12px}.brand h1{font-size:12px;letter-spacing:.12em}
  main{padding:12px 10px 30px}
  .kpis{grid-template-columns:1fr 1fr;gap:10px}
  .kpi .v{font-size:20px}
  .tabs{width:100%}.tab{flex:1;padding:8px 2px;font-size:11px;letter-spacing:.06em}
  .chartwrap{height:240px}
  .search{width:100%}
  .brand .sub{max-width:70vw}
}

.f input,.f select{width:100%;background:var(--bg2);border:1px solid var(--line2);padding:8px 10px;font-family:var(--mono);font-size:13px}
.f input[type=checkbox]{width:16px}
.pers{grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}
.z{font-family:var(--mono);font-size:44px;font-weight:700;line-height:1}
.z1{color:var(--teal)}.z0{color:var(--mute)}.zx{color:var(--amber)}
.zeile{display:flex;justify-content:space-between;gap:12px;font-size:12.5px;color:var(--dim);padding:3px 0}
.zeile span:last-child{font-family:var(--mono);color:var(--mute);text-align:right}
.abstand{margin-top:14px}
.abdeck{position:fixed;inset:0;z-index:50;background:rgba(11,14,17,.93);display:none;align-items:center;justify-content:center;padding:20px}
.abdeck .panel{width:100%;max-width:420px}
pre{margin:0;font-family:var(--mono);font-size:12px;white-space:pre-wrap;color:var(--dim)}
.wrapx{overflow-x:auto}
</style>
</head>
<body>
<div class="top">
  <div class="brand"><div class="logo"><i></i></div><h1>BT-Anwesenheit</h1><span class="ver" id="ver"></span></div>
  <div class="tabs">
    <button class="tab on" data-v="uebersicht">Übersicht</button><button class="tab" data-v="personen">Personen</button>
    <button class="tab" data-v="einstellungen">Einstellungen</button><button class="tab" data-v="protokoll">Protokoll</button>
  </div>
  <div class="spacer"></div>
  <div class="chips"><div class="chip"><span class="dot" id="dBt"></span>Bluetooth</div>
    <div class="chip"><span class="dot" id="dMq"></span><span id="tMq">MQTT</span></div></div>
</div>
<div class="abdeck" id="erst"><div class="panel"><div class="ph"><b>Kennwort vergeben</b></div><div class="pb">
  <div class="msg">Ohne Kennwort kann jeder im Netzwerk sehen, wer zu Hause ist, und alles ändern.</div>
  <div class="form abstand"><div class="f"><label>Neues Kennwort (mind. 8 Zeichen)</label><input id="k1" type="password" autocomplete="new-password"></div>
    <div class="f"><label>Wiederholen</label><input id="k2" type="password" autocomplete="new-password"></div></div>
  <div class="acts"><button class="btn pri" id="kSetzen">Kennwort speichern</button><button class="btn" id="kOhne">Ohne Kennwort weiter</button></div>
  <div class="msg abstand" id="kMsg"></div></div></div></div>
<main>
<section class="view on" id="v-uebersicht"><div class="grid pers" id="karten"></div></section>

<section class="view" id="v-personen">
  <div class="panel"><div class="ph"><b>Person anlegen</b></div><div class="pb">
    <div class="form"><div class="f"><label>Name</label><input id="pName" maxlength="40"></div></div>
    <div class="acts"><button class="btn pri" id="pNeu">Anlegen</button>
      <span class="msg">Nur Personen eintragen, die davon wissen und einverstanden sind.</span></div></div></div>
  <div class="panel abstand"><div class="ph"><b>Gerät eintragen</b></div><div class="pb">
    <div class="form">
      <div class="f"><label>Person</label><select id="gPerson"></select></div>
      <div class="f"><label>Bezeichnung</label><input id="gBez" maxlength="40"></div>
      <div class="f"><label>Art</label><select id="gArt"></select></div>
      <div class="f"><label>Kennung</label><input id="gWert" autocomplete="off">
        <div class="h">iPhone/Watch: Einstellungen &gt; Allgemein &gt; Info &gt; Bluetooth</div></div>
      <div class="f"><label>Mindest-Signal dBm (nur BLE)</label><input id="gRssi" type="number" value="-100"></div>
    </div>
    <div class="acts"><button class="btn pri" id="gNeu">Speichern</button><button class="btn" id="gTest">Abfrage testen</button>
      <button class="btn" id="gLern">In der Nähe anlernen</button><span class="msg" id="gMsg"></span></div>
    <div id="lern" class="wrapx abstand"></div>
  </div></div>
  <div class="panel abstand"><div class="ph"><b>Eingetragen</b></div><div class="pb wrapx" id="liste"></div></div>
</section>

<section class="view" id="v-einstellungen">
  <div class="panel"><div class="ph"><b>MQTT und Erkennung</b></div><div class="pb">
    <div class="form">
      <label class="chk"><input type="checkbox" id="mqtt_aktiv">MQTT senden</label>
      <div class="f"><label>Broker</label><input id="mqtt_host"></div>
      <div class="f"><label>Port</label><input id="mqtt_port" type="number"></div>
      <div class="f"><label>Benutzer</label><input id="mqtt_benutzer" autocomplete="off"></div>
      <div class="f"><label>MQTT-Passwort</label><input id="mqtt_passwort" type="password" autocomplete="new-password">
        <div class="h">leer = unverändert</div></div>
      <label class="chk"><input type="checkbox" id="pw_loeschen">MQTT-Passwort löschen</label>
      <div class="f"><label>Basis-Topic</label><input id="mqtt_basis_topic"></div>
      <div class="f"><label>Client-ID</label><input id="mqtt_client_id"></div>
      <label class="chk"><input type="checkbox" id="mqtt_retain">Retain</label>
      <div class="f"><label>Abwesend nach (s)</label><input id="abwesend_nach_s" type="number"></div>
      <div class="f"><label>Abfrage alle (s)</label><input id="abfrage_alle_s" type="number"></div>
    </div></div></div>
  <div class="panel abstand"><div class="ph"><b>Webseite und Programm</b></div><div class="pb">
    <div class="form">
      <div class="f"><label>Port der Webseite</label><input id="web_port" type="number"><div class="h">gilt nach Neustart</div></div>
      <div class="f"><label>Neues Kennwort fürs Netzwerk</label><input id="web_kennwort" type="password" autocomplete="new-password">
        <div class="h" id="pwHinweis"></div></div>
      <label class="chk"><input type="checkbox" id="web_ohne">Kennwort entfernen</label>
      <label class="chk"><input type="checkbox" id="autostart">Mit Windows starten</label>
    </div>
    <div class="acts"><button class="btn pri" id="eSpeichern">Speichern</button><button class="btn" id="eTest">Broker testen</button>
      <button class="btn dng" id="eEnde">Programm beenden</button><span class="msg" id="eMsg"></span></div>
    <div class="msg abstand" id="pfad"></div>
  </div></div>
</section>

<section class="view" id="v-protokoll"><div class="panel"><div class="pb"><pre id="log"></pre></div></div></section>
</main>
<script>
"use strict";
const $=id=>document.getElementById(id);
const esc=s=>String(s).replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
let S=null, listeAlt="", gefuellt=false, lernTimer=null, gefunden={};

async function api(pfad,daten){
  const r=await fetch(pfad,daten===undefined?{cache:"no-store"}:{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(daten)});
  let j={}; try{j=await r.json()}catch(e){}
  if(!r.ok) throw new Error(j.fehler||("Fehler "+r.status));
  return j;
}
const punkt=(id,k)=>$(id).className="dot "+k;
const alter=s=>s<120?"vor "+s+" s":"vor "+Math.floor(s/60)+" min";

function zeichnen(){
  $("eEnde").style.display=S.dienst?"none":"";
  $("erst").style.display=S.kennwort_fragen?"flex":"none";
  $("pwHinweis").textContent=S.kennwort_gesetzt?"Kennwort ist vergeben. Leer = unverändert.":"Zurzeit ohne Kennwort.";
  $("ver").textContent="MK1 v"+S.version;
  punkt("dBt",S.stoerung?"err":"ok");
  punkt("dMq",S.mqtt.verbunden?"ok":S.mqtt.aktiv?"err":"off");
  $("tMq").textContent=S.mqtt.verbunden?"MQTT verbunden":S.mqtt.aktiv?"MQTT getrennt":"MQTT aus";
  $("karten").innerHTML=S.personen.length?S.personen.map(p=>{
    const k=p.z===1?"z1":p.z===0?"z0":"zx", t=p.z===1?"anwesend":p.z===0?"abwesend":"wird gesucht";
    return `<div class="panel"><div class="ph"><b>${esc(p.name)}</b><span class="r ${k}">${t}</span></div><div class="pb">
      <div class="z ${k}">${p.z===null?"?":p.z}</div><div class="abstand">${p.geraete.map(g=>`<div class="zeile"><span>${esc(g.bezeichnung)}</span>
      <span>${g.alter===null?"noch nicht erkannt":alter(g.alter)+(g.rssi===null?"":" · "+g.rssi+" dBm")}</span></div>`).join("")}</div></div></div>`;
  }).join(""):'<div class="msg">Noch keine Personen. Lege sie im Reiter „Personen“ an.</div>';
  $("log").textContent=S.log.join("\n");
  const neu=JSON.stringify(S.personen.map(p=>[p.id,p.name,p.geraete.map(g=>[g.id,g.bezeichnung,g.wert])]));
  if(neu!==listeAlt){
    listeAlt=neu;
    const wahl=$("gPerson").value;
    $("gPerson").innerHTML=S.personen.map(p=>`<option value="${esc(p.id)}">${esc(p.name)}</option>`).join("");
    if(S.personen.some(p=>p.id===wahl)) $("gPerson").value=wahl;
    $("liste").innerHTML='<table class="tbl"><tr><th>Person / Gerät</th><th>Art</th><th>Kennung</th><th></th></tr>'+S.personen.map(p=>
      `<tr class="grp"><td colspan="3">${esc(p.name)}</td><td><button class="btn dng" data-p="${esc(p.id)}">Löschen</button></td></tr>`+
      p.geraete.map(g=>`<tr><td class="t">${esc(g.bezeichnung)}</td><td class="t">${esc(S.arten[g.art]||g.art)}</td><td>${esc(g.wert)}</td>
      <td><button class="btn dng" data-g="${esc(g.id)}">Löschen</button></td></tr>`).join("")).join("")+"</table>";
  }
}
function formular(){
  const e=S.einstellungen;
  for(const k of ["host","port","benutzer","basis_topic","client_id"]) $("mqtt_"+k).value=e.mqtt[k];
  $("mqtt_aktiv").checked=e.mqtt.aktiv; $("mqtt_retain").checked=e.mqtt.retain;
  $("abwesend_nach_s").value=e.abwesend_nach_s; $("abfrage_alle_s").value=e.abfrage_alle_s;
  $("web_port").value=e.web.port;
  $("autostart").checked=e.autostart; $("autostart").disabled=!e.autostart_moeglich;
  $("gArt").innerHTML=Object.entries(S.arten).map(([k,v])=>`<option value="${esc(k)}">${esc(v)}</option>`).join("");
  $("pfad").textContent="Daten: "+S.pfad;
}
async function laden(){
  try{ S=await api("api/status"); if(!gefuellt){formular();gefuellt=true} zeichnen(); }
  catch(e){ punkt("dBt","err"); punkt("dMq","err"); $("tMq").textContent="Keine Verbindung"; }
}
async function tun(msg,fn){ try{ $(msg).textContent=""; const t=await fn(); if(t)$(msg).textContent=t; await laden(); }catch(e){ $(msg).textContent=e.message } }

document.querySelectorAll(".tab").forEach(b=>b.onclick=()=>{
  document.querySelectorAll(".tab,.view").forEach(x=>x.classList.remove("on"));
  b.classList.add("on"); $("v-"+b.dataset.v).classList.add("on");
});
$("pNeu").onclick=()=>tun("gMsg",async()=>{const r=await api("api/person",{name:$("pName").value});$("pName").value="";await laden();$("gPerson").value=r.id})
  .then(()=>{ if($("gMsg").textContent) alert($("gMsg").textContent) });
$("gNeu").onclick=()=>tun("gMsg",async()=>{await api("api/geraet",{person:$("gPerson").value,bezeichnung:$("gBez").value,art:$("gArt").value,wert:$("gWert").value,min_rssi:$("gRssi").value});
  $("gBez").value="";$("gWert").value="";return "Gespeichert."});
$("gTest").onclick=()=>{ $("gMsg").textContent="Frage an …"; tun("gMsg",async()=>(await api("api/test_abfrage",{wert:$("gWert").value})).text) };
$("gLern").onclick=()=>tun("gMsg",async()=>{
  await api("api/anlernen",{}); clearInterval(lernTimer); let n=0;
  lernTimer=setInterval(async()=>{
    const r=await api("api/anlernen"); gefunden=r.geraete;
    $("lern").innerHTML='<table class="tbl"><tr><th>Name</th><th>Kennung</th><th>dBm</th><th></th></tr>'+Object.entries(gefunden).map(([a,g])=>
      `<tr><td class="t">${esc(g.name||"(ohne Name)")}</td><td>${esc(a)}</td><td>${g.rssi}</td><td><button class="btn" data-a="${esc(a)}">Übernehmen</button></td></tr>`).join("")+"</table>";
    if(++n>=30){clearInterval(lernTimer);$("gMsg").textContent="Anlernen beendet."}
  },1000);
  return "Gerät 30 s lang direkt an den Rechner halten, auf dem das Programm läuft.";
});
$("lern").onclick=e=>{const a=e.target.dataset.a; if(!a)return; const g=gefunden[a];
  $("gArt").value=g.ibeacon?"ibeacon":"ble_adresse"; $("gWert").value=g.ibeacon||a; if(!$("gBez").value)$("gBez").value=g.name;
  clearInterval(lernTimer); $("lern").innerHTML=""; $("gMsg").textContent="Übernommen, jetzt speichern.";
  api("api/anlernen",{ende:true}).catch(()=>{}) };
$("liste").onclick=e=>{const d=e.target.dataset; if((!d.p&&!d.g)||!confirm("Wirklich löschen?"))return;
  tun("gMsg",async()=>{await api("api/loeschen",d.p?{person:d.p}:{geraet:d.g})}) };
const mqttFelder=()=>({aktiv:$("mqtt_aktiv").checked,host:$("mqtt_host").value,port:$("mqtt_port").value,benutzer:$("mqtt_benutzer").value,
  passwort:$("mqtt_passwort").value,passwort_loeschen:$("pw_loeschen").checked,basis_topic:$("mqtt_basis_topic").value,
  client_id:$("mqtt_client_id").value,retain:$("mqtt_retain").checked});
$("eSpeichern").onclick=()=>tun("eMsg",async()=>{
  await api("api/einstellungen",{mqtt:mqttFelder(),abwesend_nach_s:$("abwesend_nach_s").value,abfrage_alle_s:$("abfrage_alle_s").value,
    web:{port:$("web_port").value,kennwort:$("web_kennwort").value,kennwort_entfernen:$("web_ohne").checked},autostart:$("autostart").checked});
  const neuesKennwort=$("web_kennwort").value&&!$("web_ohne").checked;
  $("mqtt_passwort").value="";$("pw_loeschen").checked=false;$("web_kennwort").value="";$("web_ohne").checked=false;
  if(neuesKennwort&&!S.lokal) location.reload(); // Browser fragt die neue Anmeldung ab
  return "Gespeichert."});
$("eTest").onclick=()=>tun("eMsg",async()=>(await api("api/test_broker",{mqtt:mqttFelder()})).text);
$("eEnde").onclick=()=>{ if(confirm("Programm wirklich beenden? Die Erkennung stoppt dann.")) tun("eMsg",async()=>{await api("api/beenden",{});return "Programm wird beendet."}) };
async function kennwort(wert){
  try{ await api("api/kennwort",{kennwort:wert}); if(wert&&!S.lokal){location.reload();return} $("k1").value=$("k2").value=""; await laden(); }
  catch(e){ $("kMsg").textContent=e.message }
}
$("kSetzen").onclick=()=>{ if(!$("k1").value||$("k1").value!==$("k2").value){$("kMsg").textContent="Die Eingaben stimmen nicht überein.";return} kennwort($("k1").value) };
$("kOhne").onclick=()=>kennwort("");
laden(); setInterval(laden,2000);
</script>
</body>
</html>
"""
