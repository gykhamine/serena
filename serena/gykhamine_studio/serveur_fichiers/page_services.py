"""page_services — page web : mini control panel PostgreSQL, Redis, NFS (route /services, logique widgets/mini_services.py)."""

SCRIPT = r"""<script>(()=>{const carte=$("msc");if(!carte)return;
const admin=$("cp_admin")||{value:""},zone=$("msz");
// liste de boutons : un par service, chacun ouvre son pop-up (état, réglages, réplication) ; messages et journaux vont dans le Log
const style=creerEl("style",{textContent:".svc-liste>button{display:block;width:100%;margin:.35em 0;text-align:left}dialog.svc{box-sizing:border-box;width:min(34em,96vw);max-height:90vh;overflow:auto;background:Canvas;color:CanvasText;border:1px solid #8886;border-radius:.8em;padding:.8em}dialog.svc::backdrop{background:#0008}dialog.svc details[data-svc-auto]>summary{display:none}"});
const liste=creerEl("div",{className:"svc-liste"}),cartes=new Map();zone.after(style,liste);
window.carteService=nom=>{let k=cartes.get(nom);if(k)return k;
 const d=creerEl("dialog",{className:"svc"}),point=creerEl("span"),ouvre=creerEl("button",{type:"button"});d.setAttribute("aria-label",nom);
 k={dlg:d,point,etat:creerEl("div"),conf:creerEl("div"),repl:creerEl("div")};cartes.set(nom,k);
 ouvre.append(point,nom);liste.append(ouvre,d);
 d.append(creerEl("h3",{textContent:nom}),k.etat,k.conf,k.repl,bouton(T.fermer,()=>d.close()));
 const auto=v=>d.querySelectorAll("details[data-svc-auto]").forEach(x=>x.open=v);
 ouvre.onclick=()=>{d.showModal();auto(true)};
 d.addEventListener("close",()=>auto(false));
 return k};
let derniere="";const signaler=m=>{if(m&&m!==derniere)noter(m,false);derniere=m};
const appel=async demande=>{if($("c").value.trim().length!=$("c").maxLength)return;liste.inert=true;
 try{const r=await fetch("/services",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(admin.value.trim())},body:JSON.stringify(demande)});
  if(!r.ok)throw await r.text()||T.echec;const d=await r.json();if(d.services)montrer(d.services);const s=d.services?.find(x=>x.cle==demande.service),qui=s?s.nom+" : ":"";if(demande.action!="etat")derniere="";
  // chaque geste laisse une entrée dans le Log : résultat en première ligne, puis tout le journal du service
  const erreur=d.erreur?qui+(d.erreur=="absent"?T.ms_absent:d.erreur):"";
  if(d.journal){const etat=s?qui+(s.actif?T.ms_actif:T.ms_arrete)+" ("+s.port+")":"";noter((d.erreur?qui+T.echec:etat)+"\n"+d.journal,!d.erreur)}
  else{signaler(erreur);if(!erreur&&s&&demande.action!="etat")noter(qui+(s.actif?T.ms_actif:T.ms_arrete)+" ("+s.port+")")}}
 catch(e){signaler(String(e))}finally{liste.inert=false}};
const montrer=services=>services.forEach(s=>{const k=window.carteService(s.nom),l=creerEl("p");
 k.point.style.cssText="display:inline-block;width:.8em;height:.8em;border-radius:50%;margin-right:.5em;background:"+(s.actif?"#2ec27e":"#e01b24");
 l.append(creerEl("span",{textContent:(!s.installe?T.ms_absent:s.actif?T.ms_actif:T.ms_arrete)+" ("+s.port+")"}),creerEl("br"));
 for(const[a,t]of[["start",T.ms_demarrer],["stop",T.ms_arreter],["restart",T.ms_redemarrer]]){const b=bouton(t,()=>appel({action:a,service:s.cle}));b.disabled=!s.installe||(a=="start")==s.actif&&a!="restart";l.append(b)}
 k.etat.replaceChildren(l)});
$("msr").onclick=()=>appel({action:"etat"});carte.addEventListener("pointerenter",()=>{if(!cartes.size)appel({action:"etat"})});
new MutationObserver(()=>{if(!carte.hidden)appel({action:"etat"})}).observe(carte,{attributes:true,attributeFilter:["hidden"]});
if(admin.value||!cartes.size)appel({action:"etat"})})()</script>"""


def carte(textes: dict) -> str:
    from html import escape
    t = {k: escape(textes["ms_" + k]) for k in ("titre", "code_admin", "actualiser")}
    return (f'<details class="carte" open id="msc" data-onglet="{t["titre"]}"><summary>{t["titre"]}</summary>'
            f'<button id="msr" type="button">{t["actualiser"]}</button><div id="msz"></div><div id="opz"></div><div id="clz"></div></details>')
