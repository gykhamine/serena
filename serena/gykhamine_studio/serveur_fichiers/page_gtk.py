"""Dernier onglet de la page : le projet ouvert dans GTK (l'application sur le serveur), et en ouvrir un autre.

Passe par /gestion (actions « etat » et « ouvrir »). Jamais en accès public.
"""
from __future__ import annotations

import html

CARTE = """<details class="carte" open id="gtkp" data-onglet="{titre}"><summary>{titre}</summary>
<p>{courant}<br><b id="gtka" aria-live="polite">…</b></p>
<label for="gtks">{choisir}</label><select id="gtks" disabled></select>
<button id="gtko" type="button" disabled data-cours="{cours}" data-aucun="{aucun}" data-erreur="{erreur}">{ouvrir}</button>
<button id="gtkr" type="button" hidden>{retour}</button>
<div id="gtkg" hidden data-ok="{reglage_ok}"><label for="gtkn">{entree}</label><select id="gtkn"></select>
<label><input id="gtkau" type="checkbox" style="width:auto"> {auto}</label><label><input id="gtkpl" type="checkbox" style="width:auto"> {plein}</label>
<button id="gtkl" type="button">{lancer}</button><button id="gtkls" type="button">{separe}</button></div>
<div id="gtkx" hidden data-admin="{code_requis}"><p id="gtkq"></p>
<button id="gtki" type="button" data-eq="{ext_question}" data-ei="{ext_installer}" data-em="{ext_maj}" data-pq="{plugin_question}" data-pi="{plugin_installer}" data-pm="{plugin_maj}"></button></div>
<p id="gtkok" role="status"></p>
<p id="gtke" role="alert" hidden></p></details>
<script>(()=>{{const $=i=>document.getElementById(i),carte=$("gtkp"),s=$("gtks"),b=$("gtko"),t=b.dataset;
let projets=[],liste="",occupe=false,lecture=false,gtk=null,vu="";
const bg=$("gtkg"),en=$("gtkn"),au=$("gtkau"),pl=$("gtkpl");
const reglage=()=>gtk?{{chemin:gtk.chemin,entree:en.value,auto:au.checked,plein_ecran:pl.checked}}:{{}};
function montrer(g){{gtk=g;bg.hidden=!g;const neuf=JSON.stringify(g);if(!g||neuf==vu){{vu=neuf;return}}vu=neuf;
 en.replaceChildren(...g.entrees.map(x=>new Option(x,x)));en.value=g.entree;au.checked=g.auto;pl.checked=g.plein_ecran}}
const ret=$("gtkr"),bx=$("gtkx"),bi=$("gtki");
const dire=x=>{{$("gtke").textContent=x;$("gtke").hidden=!x}};
const appel=async(action,d)=>{{const r=await fetch("/gestion?action="+action,{{method:"POST",headers:{{"X-Code":$("c").value.trim()}},body:JSON.stringify(d||{{}})}});
 if(!r.ok)throw new Error(await r.text()||t.erreur);return r.json()}};
const regler=()=>{{const p=projets.find(x=>x.chemin==s.value);s.disabled=occupe||!projets.length;b.disabled=occupe||!p||p.actif}};
async function lire(){{if(carte.hidden||document.hidden||occupe||lecture)return;lecture=true;
 try{{const e=await appel("etat");projets=e.projets;ret.hidden=!e.interface;montrer(e.gtk);const j=e.ajout;bx.hidden=!j;if(j){{bi.textContent=bi.dataset[j];$("gtkq").textContent=bi.dataset[j[0]+"q"]}}const a=projets.find(p=>p.actif);$("gtka").textContent=a?a.nom:t.aucun;$("gtka").title=a?a.chemin:"";
  const neuf=JSON.stringify(projets);
  if(neuf!=liste){{liste=neuf;const choix=s.value;
   s.replaceChildren(...projets.map(p=>new Option(projets.filter(x=>x.nom==p.nom).length>1?p.nom+" — "+p.chemin:p.nom,p.chemin)));
   if(projets.some(p=>p.chemin==choix))s.value=choix}}
  if(t.lu=="0")dire("");t.lu="1"}}
 catch(e){{ret.hidden=bx.hidden=true;montrer(null);t.lu="0";projets=[];liste="";s.replaceChildren();$("gtka").textContent=t.erreur}}
 lecture=false;regler()}}
s.onchange=()=>{{dire("");$("gtkok").textContent="";regler()}};
b.onclick=async()=>{{const texte=b.textContent;occupe=true;regler();b.textContent=t.cours;dire("");
 try{{await appel("ouvrir",{{chemin:s.value}});location.reload();return}}catch(e){{dire(e.message)}}
 occupe=false;b.textContent=texte;regler();lire()}};
ret.onclick=async()=>{{ret.disabled=true;dire("");
 try{{await appel("retour");ret.hidden=true}}catch(e){{dire(e.message)}}
 ret.disabled=false;lire()}};
bi.onclick=async()=>{{const a=$("cp_admin");if(a&&!a.value.trim()){{dire(bx.dataset.admin);return}}
 bi.disabled=true;dire("");$("gtkok").textContent="";
 try{{const r=await fetch("/gestion?action=installer_ajout",{{method:"POST",headers:{{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(a?.value.trim()||"")}},body:JSON.stringify(reglage())}});
  if(!r.ok)throw new Error(await r.text()||t.erreur);$("gtkok").textContent=(await r.json()).texte}}
 catch(e){{dire(e.message)}}
 bi.disabled=false;lire()}};
const agir=async(action,b2)=>{{b2.disabled=true;dire("");$("gtkok").textContent="";
 try{{await appel(action,reglage());if(action=="reglage_gtk")$("gtkok").textContent=bg.dataset.ok}}catch(e){{dire(e.message);vu=""}}
 b2.disabled=false;lire()}};
for(const x of [en,au,pl])x.onchange=()=>agir("reglage_gtk",x);
$("gtkl").onclick=()=>agir("lancer_gtk",$("gtkl"));$("gtkls").onclick=()=>agir("lancer_gtk_separe",$("gtkls"));
new MutationObserver(lire).observe(carte,{{attributes:true,attributeFilter:["hidden"]}});
$("c").addEventListener("change",lire);document.addEventListener("visibilitychange",lire);setInterval(lire,4000)}})();</script>"""


def onglet(textes: dict) -> str:
    return CARTE.format(**{c: html.escape(textes["gtk_" + c]) for c in ("titre", "courant", "choisir", "ouvrir", "retour", "ext_question", "ext_installer", "ext_maj", "plugin_question", "plugin_installer", "plugin_maj", "entree", "auto", "plein", "lancer", "separe", "reglage_ok", "cours", "aucun", "erreur")}, code_requis=html.escape(textes["sys_admin"]))
