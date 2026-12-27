"""page_services — page web : mini control panel PostgreSQL, Redis, NFS (route /services, logique widgets/mini_services.py)."""

SCRIPT = r"""<script>(()=>{const carte=$("msc");if(!carte)return;
const admin=$("msa"),etat=$("mse"),zone=$("msz");
const appel=async demande=>{if($("c").value.trim().length!=$("c").maxLength)return;zone.inert=true;
 try{const r=await fetch("/services",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(admin.value.trim())},body:JSON.stringify(demande)});
  if(!r.ok)throw await r.text()||T.echec;const d=await r.json();if(d.services)montrer(d.services);etat.textContent=d.erreur=="absent"?T.ms_absent:d.erreur||""}
 catch(e){etat.textContent=String(e)}finally{zone.inert=false}};
const montrer=liste=>zone.replaceChildren(...liste.map(s=>{const l=creerEl("p"),point=creerEl("span");
 point.style.cssText="display:inline-block;width:.8em;height:.8em;border-radius:50%;margin-right:.5em;background:"+(s.actif?"#2ec27e":"#e01b24");
 l.append(point,creerEl("b",{textContent:s.nom}),creerEl("span",{textContent:" — "+(!s.installe?T.ms_absent:s.actif?T.ms_actif:T.ms_arrete)+" ("+s.port+")"}),creerEl("br"));
 for(const[a,t]of[["start",T.ms_demarrer],["stop",T.ms_arreter],["restart",T.ms_redemarrer]]){const b=bouton(t,()=>appel({action:a,service:s.cle}));b.disabled=!s.installe||(a=="start")==s.actif&&a!="restart";l.append(b)}
 return l}));
$("msr").onclick=()=>appel({action:"etat"});carte.addEventListener("pointerenter",()=>{if(!zone.childElementCount)appel({action:"etat"})});
new MutationObserver(()=>{if(!carte.hidden)appel({action:"etat"})}).observe(carte,{attributes:true,attributeFilter:["hidden"]});
if(admin.value||!zone.childElementCount)appel({action:"etat"})})()</script>"""


def carte(textes: dict) -> str:
    from html import escape
    t = {k: escape(textes["ms_" + k]) for k in ("titre", "code_admin", "actualiser")}
    return (f'<details class="carte" open id="msc" data-onglet="{t["titre"]}"><summary>{t["titre"]}</summary>'
            f'<label for="msa">{t["code_admin"]}</label><input id="msa" type="password" autocomplete="off">'
            f'<button id="msr" type="button">{t["actualiser"]}</button><p id="mse" role="status" style="white-space:pre-wrap"></p><div id="msz"></div><div id="opz"></div><div id="clz"></div></details>')
