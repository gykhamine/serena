"""Dernier onglet de la page : le projet ouvert dans GTK (l'application sur le serveur), et en ouvrir un autre.

Passe par /gestion (actions « etat » et « ouvrir »). Jamais en accès public.
"""
from __future__ import annotations

import html

CARTE = """<details class="carte" open id="gtkp" data-onglet="{titre}"><summary>{titre}</summary>
<p>{courant}<br><b id="gtka" aria-live="polite">…</b></p>
<label for="gtks">{choisir}</label><select id="gtks" disabled></select>
<button id="gtko" type="button" disabled data-cours="{cours}" data-aucun="{aucun}" data-erreur="{erreur}">{ouvrir}</button>
<p id="gtke" role="alert" hidden></p></details>
<script>(()=>{{const $=i=>document.getElementById(i),carte=$("gtkp"),s=$("gtks"),b=$("gtko"),t=b.dataset;
let projets=[],liste="",occupe=false,lecture=false;
const dire=x=>{{$("gtke").textContent=x;$("gtke").hidden=!x}};
const appel=async(action,d)=>{{const r=await fetch("/gestion?action="+action,{{method:"POST",headers:{{"X-Code":$("c").value.trim()}},body:JSON.stringify(d||{{}})}});
 if(!r.ok)throw new Error(await r.text()||t.erreur);return r.json()}};
const regler=()=>{{const p=projets.find(x=>x.chemin==s.value);s.disabled=occupe||!projets.length;b.disabled=occupe||!p||p.actif}};
async function lire(){{if(carte.hidden||document.hidden||occupe||lecture)return;lecture=true;
 try{{projets=(await appel("etat")).projets;const a=projets.find(p=>p.actif);$("gtka").textContent=a?a.nom:t.aucun;$("gtka").title=a?a.chemin:"";
  const neuf=JSON.stringify(projets);
  if(neuf!=liste){{liste=neuf;const choix=s.value;
   s.replaceChildren(...projets.map(p=>new Option(projets.filter(x=>x.nom==p.nom).length>1?p.nom+" — "+p.chemin:p.nom,p.chemin)));
   if(projets.some(p=>p.chemin==choix))s.value=choix}}
  if(t.lu=="0")dire("");t.lu="1"}}
 catch(e){{t.lu="0";projets=[];liste="";s.replaceChildren();$("gtka").textContent=t.erreur}}
 lecture=false;regler()}}
s.onchange=()=>{{dire("");regler()}};
b.onclick=async()=>{{const texte=b.textContent;occupe=true;regler();b.textContent=t.cours;dire("");
 try{{await appel("ouvrir",{{chemin:s.value}});location.reload();return}}catch(e){{dire(e.message)}}
 occupe=false;b.textContent=texte;regler();lire()}};
new MutationObserver(lire).observe(carte,{{attributes:true,attributeFilter:["hidden"]}});
$("c").addEventListener("change",lire);document.addEventListener("visibilitychange",lire);setInterval(lire,4000)}})();</script>"""


def onglet(textes: dict) -> str:
    return CARTE.format(**{c: html.escape(textes["gtk_" + c]) for c in ("titre", "courant", "choisir", "ouvrir", "cours", "aucun", "erreur")})
