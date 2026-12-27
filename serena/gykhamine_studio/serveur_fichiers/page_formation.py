"""Onglet « Formation » de la page : barre latérale des cours de legal/formation/, contenu à droite. Lecture seule."""
from __future__ import annotations

import html

from ..erreurs import signaler_erreur
from .carnet import _html_md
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
    texte = decoder(cible.read_bytes())[0]
    if cible.suffix.lower() == ".md":
        try:
            return {"texte": texte, "html": _html_md(texte)}     # rendu puis nettoyé (html_sure)
        except Exception:
            signaler_erreur()     # pas de convertisseur : le texte brut reste lisible
    return {"texte": texte}


def onglet(textes: dict) -> str:
    titre, vide = (html.escape(textes[k]) for k in ("fp_formation", "fp_formation_vide"))
    return (f'<details class="carte" open id="cours" data-onglet="{titre}" data-vide="{vide}"><summary>{titre}</summary>'
            '<div id="cours-zone"><nav id="cours-cote"></nav></div></details>' + _SCRIPT)


_SCRIPT = r"""<style>
#cours-zone,#cours-cote{min-width:0;max-width:100%}#cours-cote{overflow-wrap:anywhere}
#cours-cote button{display:block;box-sizing:border-box;width:100%;max-width:100%;min-width:0;text-align:left;margin:.25em 0;overflow-wrap:anywhere;white-space:normal}
#cours-cote details{min-width:0;margin:.25em 0}#cours-cote details>:not(summary){margin-left:.8em;width:calc(100% - .8em)}
#cours-cote summary{--t:88,128,184;display:flex;gap:.5em;align-items:baseline;list-style:none;cursor:pointer;box-sizing:border-box;margin:.25em 0;font-size:.82em;padding:.45em .7em;border:1px solid rgba(var(--t),.45);border-radius:.55em;background:linear-gradient(135deg,rgba(var(--t),.16),rgba(var(--t),.07));font-weight:600;overflow-wrap:anywhere}
#cours-cote summary::-webkit-details-marker{display:none}#cours-cote summary::before{content:"▸";flex:none}#cours-cote details[open]>summary::before{content:"▾"}
.cours-fenetre{width:min(46em,96vw)!important;max-height:90vh!important;overflow-x:hidden!important}
.cours-rch{display:flex;gap:.3em;align-items:center;flex-basis:100%}.cours-rch input{flex:1;min-width:0;margin:0}.cours-rch button{margin:0}
mark.rch-m{background:#fd0a;color:inherit}mark.rch-m.ici{background:#f80;color:#000}
.cours-tete{flex-wrap:wrap;position:sticky;top:-1em;z-index:1;background:Canvas;display:flex;gap:.3em;align-items:center;padding:.5em 0}
.cours-tete b{flex:1;min-width:0;overflow-wrap:anywhere}.cours-tete button{flex:none;width:auto}
.cours-corps{font-size:var(--z,14px);overflow-wrap:anywhere;min-width:0}
.cours-corps pre{white-space:pre;overflow:auto;max-width:100%;border:1px solid #8886;border-radius:.4em;padding:.5em;font-size:1em}
.cours-corps>pre.brut{white-space:pre-wrap}
.cours-corps table{display:block;overflow:auto;max-width:100%;border-collapse:collapse}.cours-corps td,.cours-corps th{border:1px solid #8886;padding:.2em .4em}
.cours-corps img{max-width:100%;height:auto}
</style><script>
(()=>{const id=i=>document.getElementById(i),carte=id("cours"),cote=id("cours-cote");let charge=false,tour=0;
 const creer=(n,p)=>Object.assign(document.createElement(n),p);
 const lire=async chemin=>{const r=await fetch("/lire?"+new URLSearchParams({formation:1,chemin}),{method:"POST",headers:{"X-Code":id("c").value.trim()}});
  if(!r.ok)throw new Error(await r.text()||r.status);return r.json()};
 // le cours s'ouvre dans une fenêtre ; le HTML vient du serveur, déjà nettoyé
 const afficher=(chemin,r)=>{const d=boite(""),tete=creer("div",{className:"cours-tete"}),corps=creer("div",{className:"cours-corps"});d.className="cours-fenetre";
  if(r.html)corps.innerHTML=r.html;else corps.append(creer("pre",{className:"brut",textContent:r.texte}));
  tete.append(creer("b",{textContent:chemin}),bouton("A−",()=>zoomer(-2)),bouton("A+",()=>zoomer(2)),bouton("✕",()=>d.close()));
  tete.append(recherche(corps));d.replaceChildren(tete,corps);if(id("ia"))d.append(formateur(chemin));d.showModal();d.scrollTop=0};
 // recherche dans le cours affiché : passages surlignés, ◀ ▶ (ou Entrée) pour aller de l'un à l'autre
 const recherche=corps=>{const z=creer("div",{className:"cours-rch"}),q=creer("input",{type:"search",placeholder:T.fp_chercher,autocomplete:"off",autocapitalize:"none"}),n=creer("span",{role:"status"});
  let trouves=[],ici=0,delai;
  const plier=c=>c.normalize("NFD").replace(/\p{M}/gu,"").toLowerCase();   // sans accents ni majuscules
  const aller=k=>{if(!trouves.length)return;trouves[ici]?.forEach(m=>m.classList.remove("ici"));ici=(k+trouves.length)%trouves.length;
   trouves[ici].forEach(m=>m.classList.add("ici"));trouves[ici][0].scrollIntoView({block:"center"});n.textContent=(ici+1)+"/"+trouves.length};
  const chercher=()=>{clearTimeout(delai);for(const m of corps.querySelectorAll("mark.rch-m"))m.replaceWith(...m.childNodes);corps.normalize();
   trouves=[];ici=0;n.textContent="";const mot=plier(q.value.trim());if(!mot)return;
   // tout le texte mis bout à bout : un terme coupé par du gras ou du code est quand même trouvé
   let texte="";const places=[],w=document.createTreeWalker(corps,NodeFilter.SHOW_TEXT);
   for(let t;t=w.nextNode();)for(let i=0;i<t.data.length;i++)for(const c of plier(t.data[i])){texte+=c;places.push([t,i])}
   const spans=[];for(let i=texte.indexOf(mot);i>=0&&spans.length<500;i=texte.indexOf(mot,i+mot.length))spans.push([places[i],places[i+mot.length-1]]);
   // posés de la fin vers le début : les positions précédentes restent justes
   for(const [[d,a],[f,b]] of spans.reverse()){const noeuds=[];const v=document.createTreeWalker(corps,NodeFilter.SHOW_TEXT);v.currentNode=d;
    for(let t=d;t;t=v.nextNode()){noeuds.push(t);if(t===f)break}
    trouves.unshift(noeuds.map(t=>{const r=document.createRange(),m=creer("mark",{className:"rch-m"});r.setStart(t,t===d?a:0);r.setEnd(t,t===f?b+1:t.length);r.surroundContents(m);return m}))}
   if(trouves.length)aller(0);else n.textContent="0"};
  q.oninput=()=>{clearTimeout(delai);delai=setTimeout(chercher,300)};
  q.onkeydown=e=>{if(e.key!="Enter")return;e.preventDefault();if(trouves.length)aller(ici+(e.shiftKey?-1:1));else chercher()};
  z.append(q,n,bouton("◀",()=>aller(ici-1)),bouton("▶",()=>aller(ici+1)));return z};
 // question courte au formateur (IA locale) : une question, une réponse, sans historique
 const formateur=chemin=>{const z=creer("div"),q=creer("input",{maxLength:500,placeholder:T.fp_formateur}),rep=creer("p",{role:"status"});
  q.style.cssText="width:100%;box-sizing:border-box;font:inherit";rep.style.whiteSpace="pre-wrap";
  const go=bouton(T.fp_demander,async()=>{if(!q.value.trim()||go.disabled)return;go.disabled=true;rep.textContent=T.ia_cours;
   try{const r=await fetch("/ia",{method:"POST",headers:{"X-Code":id("c").value.trim()},body:JSON.stringify({formation:chemin,question:q.value})}),t=await r.text();
    rep.textContent=r.ok&&r.status!=202?JSON.parse(t).texte:t||T.echec}catch(e){rep.textContent=T.echec}finally{go.disabled=false}});
  q.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();go.click()}};z.append(q,boutonDictee(q),go,rep);return z};
 const ouvrir=async chemin=>{const n=++tour;try{const r=await lire(chemin);if(n==tour)afficher(chemin,r)}catch(e){noter(e.message,false)}};
 const charger=async()=>{if(carte.hidden||charge||!id("c").value.trim())return;charge=true;
  try{const {fichiers}=await lire(""),dossiers={"":cote};cote.textContent="";
   if(!fichiers.length)cote.textContent=carte.dataset.vide;
   for(const f of fichiers){const morceaux=f.split("/"),nom=morceaux.pop();let chemin="",parent=cote;
    for(const d of morceaux){chemin+=d+"/";if(!dossiers[chemin]){const x=creer("details",{});x.append(creer("summary",{textContent:d}));parent.append(x);dossiers[chemin]=x}parent=dossiers[chemin]}
    parent.append(creer("button",{type:"button",textContent:nom,onclick:()=>ouvrir(f)}))}
  }catch(e){charge=false;cote.textContent=e.message}};
 // chargé à l'ouverture de l'onglet (ou dès la saisie du code)
 new MutationObserver(charger).observe(carte,{attributes:true,attributeFilter:["hidden"]});
 addEventListener("load",()=>{id("c").addEventListener("change",charger);charger()})})();
</script>"""
