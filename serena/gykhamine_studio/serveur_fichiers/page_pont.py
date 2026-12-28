"""Pont entre la page d'un script (iframe isolée) et le serveur : ses boutons lancent les compétences de son projet.

La page envoie à son parent {serena: "lancer", script, donnees?, fichiers?} | {serena: "fichier", nom} | {serena: "repondre", valeur} | {serena: "arreter"} et reçoit
{serena: "etat", script, etat, journal, demande, fichiers, resultat}. Le code d'accès reste dans la page de Serena."""
import json

from .page_appareil import SCRIPT as _APPAREIL

SCRIPT = r"""<script>(()=>{const C=__CONF__,cadre=document.querySelector("iframe"),zone=document.getElementById("rendus");
let id=null,script="",question=null,occupe=false,minuteur=null;
const rendus=new Map();      // fichiers de la dernière exécution : la page les demande par leur nom
const dire=m=>cadre.contentWindow.postMessage({serena:"etat",script,etat:"cours",journal:"",demande:null,fichiers:[],...m},"*");
async function appel(route,q,corps){const r=await fetch(route+"?"+new URLSearchParams(q),{method:"POST",headers:{"X-Code":C.code},body:corps||""});
 if(!r.ok)throw new Error(await r.text()||"HTTP "+r.status);return r.json()}
function echec(e){clearTimeout(minuteur);occupe=false;id=null;dire({etat:"refuse",journal:String(e.message||e)})}
async function suivre(){try{const e=(await appel("/canal",{action:"liste"})).executions.find(x=>x.id===id);
 if(!e)throw new Error(C.introuvable);
 question=e.demande||null;const fini=e.etat!=="cours";
 if(question?.genre=="appareil"){const ident=e.id;SerenaAppareil.ouvrir(question,{cle:ident,
  lire:async()=>{const x=(await appel("/canal",{action:"liste"})).executions.find(y=>y.id===ident);return {fini:!x||x.etat!=="cours",demande:x?.demande}},
  envoyer:async(nom,blob)=>(await appel("/canal",{action:"envoyer",projet:C.projet,nom},blob)).chemin,
  repondre:(n,v)=>appel("/canal",{action:"repondre",id:ident,n},v)});question=null}
 for(const [nom,,url] of e.fichiers)rendus.set(nom,url);
 dire({etat:e.etat,journal:e.journal,resultat:e.resultat,demande:question,fichiers:e.fichiers.map(f=>f[0])});
 if(!fini){minuteur=setTimeout(suivre,700);return}
 occupe=false;id=null;
 if(e.fichiers.length){const x=document.createElement("button");x.type="button";x.textContent=C.fermer;x.onclick=()=>zone.replaceChildren();zone.append(x)}
 for(const [nom,,url] of e.fichiers){
  const genre=/[.](png|jpe?g|gif|webp|bmp|svg)$/i.test(nom)?"img":/[.](mp3|wav|ogg|m4a|aac|flac|opus)$/i.test(nom)?"audio":/[.](mp4|webm|mkv|mov|m4v|ogv)$/i.test(nom)?"video":"";
  if(genre){const m=document.createElement(genre);m.src=url+"&voir=1";if(genre==="img")m.alt=nom;else{m.controls=true;m.preload="metadata";m.playsInline=true}zone.append(m)}if(nom.endsWith(".page.html")){location.href=url+"&page=1";return}
  const a=document.createElement("a");const page=/[.]html?$/i.test(nom);a.href=page?url+"&page=1&onglet=1":url;if(page){a.target="_blank";a.rel="noopener"}a.textContent=(page?"↗ ":"↓ ")+nom;zone.append(a)}
}catch(e){echec(e)}}
addEventListener("message",async ev=>{if(ev.source!==cadre.contentWindow)return;const m=ev.data||{};
 try{
  if(m.serena==="lancer"){if(occupe)return;
   if(!C.scripts.includes(m.script))throw new Error(C.nonExpose+m.script);
   occupe=true;script=m.script;question=null;rendus.clear();zone.replaceChildren();dire({});
   let donnees=m.donnees;
   if(m.fichiers?.length){const chemins=[];      // la page donne des File : ils partent d'abord sur le serveur
    for(const x of m.fichiers)chemins.push((await appel("/canal",{action:"envoyer",projet:C.projet,nom:x.name},x)).chemin);
    donnees={...donnees,fichiers:chemins}}
   const q={projet:C.projet,competence:"@"+C.boite+"/"+script},envoi=donnees===undefined?"":JSON.stringify(donnees);if(envoi)q.donnees="1";
   id=(await appel("/executer",q,envoi)).id;suivre()}
  else if(m.serena==="fichier"){const url=rendus.get(m.nom);let blob=null;      // ne doit pas arrêter le suivi
   if(url){const x=await fetch(url).catch(()=>null);if(x?.ok)blob=await x.blob().catch(()=>null)}
   cadre.contentWindow.postMessage({serena:"fichier",nom:m.nom,blob},"*")}
  else if(m.serena==="repondre"&&id&&question){const n=question.n;question=null;
   await appel("/canal",{action:"repondre",id,n},String(m.valeur))}
  else if(m.serena==="arreter"&&id)await appel("/canal",{action:"arreter",id});
 }catch(e){echec(e)}});
})()</script>"""


def script_pont(code: str, projet: str, boite: str, scripts: list[str], fermer: str, textes: dict | None = None) -> str:
    conf = json.dumps({"code": code, "projet": projet, "boite": boite, "scripts": scripts, "fermer": fermer,
                       "introuvable": (textes or {}).get("fp_pont_introuvable", ""), "nonExpose": (textes or {}).get("fp_pont_non_expose", "")})
    t = {k: v for k, v in (textes or {}).items() if k.startswith("ap_")}
    libelles = json.dumps({**t, "fermer": fermer}).replace("<", "\\u003c")
    return (f"<script>window.APPAREIL_T={libelles}</script>" + _APPAREIL
            + SCRIPT.replace("__CONF__", conf.replace("<", "\\u003c")))
