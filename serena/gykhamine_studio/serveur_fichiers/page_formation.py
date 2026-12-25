"""Onglet « Formation » de la page : barre latérale des cours de legal/formation/, contenu à droite. Lecture seule."""
from __future__ import annotations

import html

from .edition import _serena
from .rendu import decoder


def formation(chemin: str) -> dict:
    """Sans chemin : la liste des fichiers. Avec un chemin : le texte du fichier."""
    base = _serena("legal").FORMATION_DIR.resolve()

    def permis(f):      # fichier visible, resté dans le dossier des cours (liens symboliques compris)
        r = f.resolve()
        return r.is_file() and r.is_relative_to(base) and not any(x.startswith(".") for x in f.relative_to(base).parts)
    if not chemin:
        return {"fichiers": sorted(f.relative_to(base).as_posix() for f in base.rglob("*") if permis(f))}
    cible = base / chemin
    if ".." in cible.parts or not permis(cible):
        raise ValueError(chemin)
    return {"texte": decoder(cible.read_bytes())[0]}


def onglet(textes: dict) -> str:
    titre, vide = (html.escape(textes[k]) for k in ("fp_formation", "fp_formation_vide"))
    return (f'<details class="carte" open id="cours" data-onglet="{titre}" data-vide="{vide}"><summary>{titre}</summary>'
            '<div id="cours-zone"><nav id="cours-cote"></nav><article id="cours-texte"></article></div></details>' + _SCRIPT)


_SCRIPT = r"""<style>
#cours-zone{display:flex;gap:1em;align-items:flex-start}
#cours-cote{flex:0 0 15em;max-height:75vh;overflow:auto;overflow-wrap:anywhere}
#cours-cote button{display:block;width:100%;text-align:left;margin:.15em 0}
#cours-cote details{margin-left:.3em}#cours-cote details>:not(summary){margin-left:.8em}
#cours-texte{flex:1;min-width:0;max-height:75vh;overflow:auto;overflow-wrap:anywhere;white-space:pre-wrap}
#cours-texte pre{white-space:pre;overflow:auto;border:1px solid #8886;border-radius:.4em;padding:.5em}
@media(max-width:700px){#cours-zone{display:block}#cours-cote{max-height:35vh;margin-bottom:.8em}}
</style><script>
(()=>{const id=i=>document.getElementById(i),carte=id("cours"),cote=id("cours-cote"),zone=id("cours-texte");let charge=false,tour=0;
 const creer=(n,p)=>Object.assign(document.createElement(n),p);
 const lire=async chemin=>{const r=await fetch("/lire?"+new URLSearchParams({formation:1,chemin}),{method:"POST",headers:{"X-Code":id("c").value.trim()}});
  if(!r.ok)throw new Error(await r.text()||r.status);return r.json()};
 // Markdown simple : titres et blocs de code ; tout passe par textContent, rien n'est interprété
 const afficher=(nom,texte)=>{zone.replaceChildren();if(!/\.md$/i.test(nom))return zone.append(creer("pre",{textContent:texte}));
  texte.replace(/\r\n/g,"\n").split(/^```.*$\n?/m).forEach((bout,i)=>{if(i%2)return zone.append(creer("pre",{textContent:bout}));
   for(const ligne of bout.split("\n")){const t=ligne.match(/^(#{1,4}) +(.*)/);
    zone.append(t?creer("h"+(t[1].length+1),{textContent:t[2]}):document.createTextNode(ligne+"\n"))}})};
 const ouvrir=async chemin=>{const n=++tour;try{const r=await lire(chemin);if(n!=tour)return;afficher(chemin,r.texte);zone.scrollTop=0;
   if(innerWidth<=700)zone.scrollIntoView()}catch(e){zone.textContent=e.message}};
 const charger=async()=>{if(carte.hidden||charge||!id("c").value.trim())return;charge=true;
  try{const {fichiers}=await lire(""),dossiers={"":cote};zone.textContent="";
   if(!fichiers.length)cote.textContent=carte.dataset.vide;
   for(const f of fichiers){const morceaux=f.split("/"),nom=morceaux.pop();let chemin="",parent=cote;
    for(const d of morceaux){chemin+=d+"/";if(!dossiers[chemin]){const x=creer("details",{});x.append(creer("summary",{textContent:"📁 "+d}));parent.append(x);dossiers[chemin]=x}parent=dossiers[chemin]}
    parent.append(creer("button",{type:"button",textContent:nom,onclick:()=>ouvrir(f)}))}
  }catch(e){charge=false;zone.textContent=e.message}};
 // chargé à l'ouverture de l'onglet (ou dès la saisie du code)
 new MutationObserver(charger).observe(carte,{attributes:true,attributeFilter:["hidden"]});
 addEventListener("load",()=>{id("c").addEventListener("change",charger);charger()})})();
</script>"""
