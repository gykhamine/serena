"""Modèle HTML de la page de connexion."""
from __future__ import annotations




_CONNEXION = """<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Serena</title>
<link rel="icon" href="/icone.png"><style>[hidden]{display:none!important}:root{background:Canvas;color-scheme:light dark}body{overflow-wrap:anywhere;font:17px system-ui,sans-serif;max-width:30em;margin:0 auto;padding:1em}
input,button{display:block;width:100%;box-sizing:border-box;margin:.4em 0;font:inherit;padding:.7em}img{display:block;width:96px;height:96px;object-fit:contain;margin:0 auto}.nom{text-align:center;font-size:1.6em;font-weight:bold;margin:.2em 0 0}img.serena{filter:drop-shadow(0 0 5px rgba(88,128,184,.8)) drop-shadow(0 0 14px rgba(88,128,184,.5))}.nom.serena{text-shadow:0 0 6px rgba(88,128,184,.85),0 0 16px rgba(88,128,184,.55)}.carte{border:1px solid #8886;border-radius:.5em;padding:.4em .8em;margin:.6em 0}
button{width:fit-content;border-radius:.5em;color:inherit;cursor:pointer;padding:.45em .9em;--t:88,128,184;border:1.5px solid rgba(var(--t),.75);background:linear-gradient(135deg,rgba(var(--t),.30),rgba(var(--t),.12));box-shadow:0 2px 8px rgba(var(--t),.22)}
__CSS_CHAMPS__</style></head><body>
<img class="serena" src="/logo.png" alt=""><div class="nom serena">Serena</div>
<div class="carte"><form id="f"><input id="c" type="password" autocomplete="new-password" inputmode="numeric" maxlength="__LONGUEUR__" placeholder="__code__" aria-label="__code__" required>
<button id="v" type="button">__voir_code__</button>
<input id="o" autocomplete="one-time-code" placeholder="__otp_titre__" aria-label="__otp_titre__" hidden><button id="b">__connexion_bouton__</button></form><p id="m" role="alert"></p></div>
<script>const T=__JS__,$=i=>document.getElementById(i);try{localStorage.removeItem("code");sessionStorage.removeItem("onglet");sessionStorage.removeItem("admin")}catch(e){}
$("v").onclick=()=>{const v=$("c").type=="password";$("c").type=v?"text":"password";$("v").textContent=v?"__masquer_code__":"__voir_code__"};
const post=(u,corps)=>fetch(u,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
$("f").onsubmit=async e=>{e.preventDefault();$("b").disabled=true;$("m").textContent="";
try{if(!$("o").hidden){const r=await post("/otp",$("o").value.trim());if(!r.ok)throw T.otp_faux}
const r=await post("/connexion");if(r.status==428){$("o").hidden=false;$("o").required=true;$("b").textContent="__otp_valider__";$("o").focus()}
else if(r.ok){const u=await r.text();try{u&&sessionStorage.setItem("adr",u)}catch(x){}return location.reload()}else throw await r.text()||T.refus}catch(x){$("m").textContent=typeof x=="string"?x:T.echec}$("b").disabled=false};
const scan=decodeURIComponent(location.hash.slice(1));if(scan){history.replaceState(null,"",location.pathname);$("c").value=scan;$("f").requestSubmit()}</script></body></html>"""
