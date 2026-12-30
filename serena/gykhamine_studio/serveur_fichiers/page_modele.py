"""Modèle HTML de la page principale."""
from __future__ import annotations




_PAGE = """<!doctype html><html><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,minimum-scale=0.1,maximum-scale=10"><title>__TITRE__</title><link rel="icon" type="image/png" sizes="192x192" href="/icone.png"><link rel="apple-touch-icon" href="/icone.png"><style>
img{display:block;width:96px;height:96px;object-fit:contain;margin:0 auto}.nom{text-align:center;font-size:1.6em;font-weight:bold;margin:.2em 0 0}h1{text-align:center}
img.serena{filter:drop-shadow(0 0 5px rgba(47,128,237,.8)) drop-shadow(0 0 14px rgba(47,128,237,.5))}.nom.serena{text-shadow:0 0 6px rgba(47,128,237,.85),0 0 16px rgba(47,128,237,.55)}
:root{background:Canvas;color-scheme:light dark;-webkit-text-size-adjust:none;text-size-adjust:none}body{overflow-wrap:anywhere;font:17px system-ui,sans-serif;max-width:30em;margin:0 auto;padding:1em}
#iam>summary,#cp>summary,#cpc>summary{margin:.6em 0;padding:.7em;border-radius:.6em;background:#3b6ea8;color:#fff;font-weight:700;cursor:pointer}
label,input,button{display:block;width:100%;box-sizing:border-box;margin:.4em 0}select{display:block;width:100%;box-sizing:border-box;margin:.4em 0}input,button,select{font:inherit;padding:.7em}
.oeil{display:inline;width:auto;margin:0 0 0 .5em;padding:0 .25em;border:0;background:none;color:inherit;font-size:.8em;line-height:1;vertical-align:middle;cursor:pointer}#cv{position:fixed;inset:0;z-index:8;background:Canvas;overflow:auto;padding:.8em}#cv #ce{max-height:75vh}progress{width:100%}#a{margin:.6em 0}#a label,#a summary{overflow-wrap:anywhere;padding:.35em 0;margin:0}#a details>div{margin-left:1.1em}#a label{padding-left:1.1em}#a input{display:inline;width:auto;margin:0 .5em 0 0}li{overflow-wrap:anywhere}
[hidden]{display:none!important}#a{max-height:50vh;overflow:auto}.rg{display:flex;align-items:flex-start}.rg>.ln{flex:1;min-width:0}.rg>.pp{width:auto;flex:none;margin:0;padding:.35em .8em;border:0;background:none;color:inherit}.sm{margin:0 0 .4em 2em}
.go{width:auto!important;flex:none;margin:0 .4em 0 0!important;padding:.35em .7em!important}.sm button{margin:.2em 0;padding:.5em;text-align:left}.ln{margin:0;padding-block:.35em;border:0;background:none;text-align:left;overflow-wrap:anywhere}.mod{color:#c77700;font-weight:bold}.actions{display:flex;gap:.3em;flex-wrap:wrap}.actions button{flex:1;width:auto}.carte{border:1px solid #8886;border-radius:.5em;padding:.4em .8em;margin:.6em 0}.carte>summary{font-weight:bold;padding:.4em 0;overflow-wrap:anywhere}
body{padding-top:4.2em}#t h3{font-size:.8em;text-transform:uppercase;letter-spacing:.05em;opacity:.65;margin:1em 0 .4em}.dl{display:flex;align-items:center;gap:.75em;margin:.5em 0;padding:.65em;border:1px solid #8884;border-radius:.9em;background:#8881;color:inherit;text-decoration:none}.dl:active,.dl:hover{border-color:#2a7de1;background:#2a7de11a}.vg{flex:none;position:relative;width:3em;height:3em;border-radius:.7em;overflow:hidden;display:flex;align-items:center;justify-content:center;color:#fff;font-size:.9em;font-weight:bold;background:#667}.vg img{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;background:Canvas}#invc{margin:.8em 0 .4em}#invc button[aria-pressed=true]{background:#2a7de1!important;border-color:#2a7de1!important;color:#fff!important}#invr .bilan{font-weight:bold;margin:.8em 0 .2em}.res .dn b{overflow-wrap:anywhere}
.dn{flex:1;min-width:0}.dn b,.dn small{display:block}.dn b{font-size:.95em;line-height:1.3}.dn small{opacity:.65;margin-top:.15em}.fl{flex:none;width:2.1em;height:2.1em;border-radius:50%;background:#2a7de1;color:#fff;display:flex;align-items:center;justify-content:center}#av{flex:none;position:relative;width:2.5em;height:2.5em;border-radius:50%;overflow:hidden;background:#667;color:#fff;border:1px solid #8886}#av:has(#ph:not([hidden])) svg{display:none}#av svg,#av img{position:absolute;inset:0;width:100%;height:100%;margin:0;object-fit:cover}#qd{white-space:pre}#tete{position:fixed;top:0;left:0;right:0;z-index:5;display:flex;justify-content:flex-end;align-items:center;gap:.5em;background:transparent;padding:.35em .6em;pointer-events:none}#tete>*{pointer-events:auto}#qui{margin-right:auto;min-width:0;font-size:.8em;line-height:1.25}#qui b,#qui span{display:block;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}#c{background:Canvas;color:CanvasText;flex:0 1 9em;width:9em;min-width:6.5em;margin:0;padding:.55em}#cc{flex:none;width:auto;margin:0;padding:.55em .6em}#barre{position:relative;flex:none;display:flex;gap:.4em;align-items:center}#barre>button{display:flex;gap:.4em;align-items:center;margin:0;padding:.55em .7em}#ot{max-width:7em;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}@media(max-width:30em){body{padding-top:5.4em}#ot{display:none}#qui span{white-space:pre}#qui b{white-space:normal;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical}}
.menu{display:grid;grid-template-rows:0fr;visibility:hidden;opacity:0;transition:grid-template-rows .25s,opacity .25s,visibility .25s}.menu>div{overflow:hidden;min-height:0}.menu.ouvert{grid-template-rows:1fr;visibility:visible;opacity:1}
.menu button{text-align:left}.menu button[aria-selected=true]{font-weight:bold;border-left:.3em solid #2a7de1}
#barre>button{width:auto}#mo{display:block;position:absolute;top:100%;right:0;width:max-content;min-width:14em;max-width:85vw;max-height:70vh;overflow:auto;background:Canvas;border:1px solid #8886;border-radius:.6em;box-shadow:0 .5em 1.5em #0006;padding:.3em;box-sizing:border-box;transition:opacity .15s,visibility .15s}
#mo button{display:block;width:100%;margin:0;border:0;border-left:.3em solid transparent;background:none;color:inherit;padding:.8em}#mo button[aria-selected=true]{border-left-color:#2a7de1}
#sb,#ma{position:fixed;top:0;bottom:0;left:0;width:min(22em,85vw);box-sizing:border-box;z-index:7;background:Canvas;border-right:1px solid #8886;padding:.8em;overflow:auto;overscroll-behavior:contain;transform:translateX(-105%);visibility:hidden;transition:transform .25s,visibility .25s}
#sb.ouvert,#ma.ouvert{transform:none;visibility:visible}#ma #a{max-height:none;overflow:visible}#vo,#mv{position:fixed;inset:0;z-index:6;background:#0007}
#w{position:fixed;left:.5em;right:.5em;bottom:.5em;margin:0 auto;max-width:30em;z-index:8;display:flex;gap:.7em;align-items:center;background:#222e;color:#fff;padding:.8em;border-radius:.5em;overflow-wrap:anywhere}
#sl i,#o .alerte::after,#om.alerte::after{content:"";display:inline-block;width:.7em;height:.7em;border-radius:50%;background:#f39c12;box-shadow:0 0 .5em #f39c12;margin:0 .5em;animation:veille 1.4s ease-in-out infinite}@keyframes veille{50%{opacity:.3}}@media(prefers-reduced-motion:reduce){#sl i,.alerte::after{animation:none}}
#w i{flex:none;width:1.4em;height:1.4em;border:.22em solid #fff5;border-top-color:#fff;border-radius:50%;animation:tourne .8s linear infinite}@keyframes tourne{to{transform:rotate(360deg)}}body{padding-bottom:5em}
@media(prefers-reduced-motion:reduce){.menu,#sb,#ma{transition:none}}
#n{position:fixed;top:.5em;left:.5em;right:.5em;margin:0 auto;max-width:30em;background:#1b6e3a;color:#fff;padding:.8em;border-radius:.5em;white-space:pre-wrap;overflow-wrap:anywhere;max-height:40vh;overflow:auto;z-index:9;display:flex;align-items:flex-start;gap:.7em}#n[hidden]{display:none}#n img{width:2.6em;height:2.6em;flex:none;margin:0;border-radius:.4em;background:#fff}#n div{min-width:0}#n b{display:block}#n.err{background:#a12a2a}#lj p,#boj p{margin:.5em 0;padding:.4em .6em;border-left:.3em solid #1b6e3a;background:#8881;white-space:pre-wrap;overflow-wrap:anywhere;font-size:.85em}#lj p.err,#boj p.err{border-left-color:#a12a2a}#lj small>span{order:-1;flex-basis:100%}
#lj small,#boj small{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:.5em;opacity:.65}#lj small button,#boj small button{width:auto;flex:none;margin:0;padding:.3em .7em;border:1px solid #8886;border-radius:.4em;background:none;color:inherit;font-size:1em}
button{width:fit-content;max-width:100%;padding:.3em .7em;font-size:.82em;border:1px solid #8886;border-radius:.5em;background:#8882;color:inherit;cursor:pointer}button:disabled{opacity:.45}
.ln,.sm button{width:100%}.ln{border:0;background:none}.oeil,.rg>.pp{border:0;background:none}
.tf{display:flex;align-items:center;gap:.5em}.tf>p{flex:1;min-width:0}.coin{position:relative;flex:none}#fa{margin:0;width:2em;height:2em;padding:0;border-radius:50%;font-size:1em}
#fm{position:absolute;top:calc(100% + .3em);right:0;width:max-content;min-width:11em;max-width:80vw;z-index:5}#fm>div{background:Canvas;border-radius:.7em;box-shadow:0 .5em 1.5em #0006}.menu.ouvert#fm>div{border:1px solid #8886;padding:.25em}
#fm button{width:100%;margin:0;border:0;background:none;padding:.45em .7em;border-radius:.4em}#fm button:hover,#fm button:active{background:#2a7de133}
__CSS_CODE__
button,a.dl,::file-selector-button{--t:88,128,184;border:1.5px solid rgba(var(--t),.5)!important;background:linear-gradient(135deg,rgba(var(--t),.20),rgba(var(--t),.08))!important;box-shadow:0 2px 6px rgba(var(--t),.14)}
::file-selector-button{color:inherit;font:inherit;border-radius:.5em;padding:.4em .8em;margin-right:.6em}
button:active,a.dl:active,#fm button:hover{background:rgba(var(--t),.45)!important}
[data-ton=vert]{--t:34,160,90}[data-ton=rouge]{--t:220,55,60}[data-ton=ambre]{--t:214,137,16}[data-ton=violet]{--t:142,68,200}[data-ton=gris]{--t:128,128,140}
.ln{border-width:1px!important;border-color:rgba(var(--t),.35)!important;background:rgba(var(--t),.08)!important;box-shadow:none;border-radius:.5em}
#mo button[aria-selected=true]{border-left:.35em solid rgb(var(--t))!important;background:rgba(var(--t),.35)!important}
.tuile{border:1px solid #8886;border-radius:.8em;padding:.8em .3em;background:none}.dossier{font-size:2.4em}.apps{display:grid;grid-template-columns:repeat(var(--c),minmax(0,1fr));gap:.6em}.app{display:flex;flex-direction:column;align-items:center;gap:.2em;min-width:0;text-align:center}.app button{width:auto;margin:.1em;padding:.2em .4em}.app button.envoi{font-size:.62em;line-height:1.2;padding:.2em .3em;border-radius:.4em}.app .logo{background:none;border:0;padding:0}.app .logo{max-width:100%}.app .logo img{display:block;width:clamp(50px,18vw,100px);max-width:100%;aspect-ratio:1;object-fit:contain;border-radius:18%}.app .nom{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden;overflow-wrap:anywhere;max-width:100%;font-size:.85em}#bl .carte>img{width:50px;height:50px;object-fit:contain;margin-right:.5em}.pop{width:min(30em,90vw);border-radius:.8em;white-space:pre-wrap;overflow-wrap:anywhere}
#bd{position:fixed;inset:5vh 0 auto;margin:auto;width:min(34em,94vw);max-height:88vh;box-sizing:border-box;overflow:auto;z-index:6;background:Canvas;color:CanvasText;border:1px solid #8886;border-radius:1em;padding:.8em;box-shadow:0 0 0 100vmax #000a}#bc>summary{list-style:none;pointer-events:none;font-weight:700;margin:.4em 0}
/* compétences seules : le choix et la gestion restent masqués tant que ⋯ n'est pas touché */
#bd:not(.gestion)>:is(#bx,select),#bd:not(.gestion) #bc>summary,#bd:not(.gestion) #bl>details,#bd:not(.gestion) #ba,#bd:not(.gestion) .app>div>button:not(.plus){display:none!important}
#bd>#bgx{display:block;width:auto;min-width:2.8em;margin:0 0 0 auto}
#bd .apps{gap:10px}
#bd .app .logo{width:100%;max-width:120px;box-sizing:border-box;padding:.25em;margin:0}
#bd .app .logo img{width:100%;height:auto;max-width:100%;aspect-ratio:1;object-fit:contain}
/* actions d'un fichier : une seule teinte, de plus en plus sombre jusqu'au noir de « Fermer » */
#fm>div{background:#000}#fm button{color:#fff!important;border:1px solid #fff3!important;box-shadow:none}#fm button:hover,#fm button:active{box-shadow:inset 0 0 0 2px #fff9}
#fm #fex{background:rgba(255,255,255,.45)!important}#fm #fbc{background:rgba(255,255,255,.39)!important}#fm #fcp{background:rgba(255,255,255,.33)!important}#fm #fdl{background:rgba(255,255,255,.27)!important}#fm #frp{background:rgba(255,255,255,.21)!important}#fm #frn{background:rgba(255,255,255,.15)!important}#fm #fsu{background:rgba(255,255,255,.09)!important}#fm #fx{background:rgba(255,255,255,0)!important}
dialog.integre{position:static;display:block;box-sizing:border-box;width:auto!important;max-width:100%;max-height:none!important;margin:.8em auto!important;grid-column:1/-1;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText}dialog.integre:not([open]){display:none}
#etat{width:min(92vw,28em);max-height:85vh;overflow:auto;box-sizing:border-box;border:1px solid #8886;border-radius:1em;background:Canvas;color:CanvasText;text-align:left}#etat::backdrop{background:#000a}#etat section{border:1px solid #8884;border-radius:.8em;padding:.1em .8em .5em;margin:.6em 0}#etat h4{margin:.6em 0 .2em;opacity:.7;font-size:.85em}#etat section div{margin:.4em 0}#etat b,#etat small{display:block}#etat small{opacity:.7;white-space:pre-wrap}#etat progress{width:100%;height:.5em}#etat>button{position:sticky;bottom:0;float:right}
#tete:has(#c[type=text]:not([hidden])) #qui{display:none}#tete #c[type=text]{flex:1 1 9em}
__CSS_CHAMPS__#tete #c{margin:0;padding:.5em .7em;background:linear-gradient(135deg,rgba(var(--t),.13),rgba(var(--t),.04)),Canvas}
#qui:not([hidden]){background:Canvas;border-radius:.6em;padding:.2em .5em}
/* photo, nom et profession : encadrés du même bleu que les boutons de la barre */
#av,#qui:not([hidden]){border:1.5px solid rgba(88,128,184,.5);box-shadow:0 2px 6px rgba(88,128,184,.14)}
#tete #qui{flex:none;max-width:7em}#tete #qui b{display:block;white-space:nowrap}#tete #c{min-width:4em}
#tete>button,#barre>button{background:linear-gradient(135deg,rgba(var(--t),.20),rgba(var(--t),.08)),Canvas!important}
#tete>button:active,#barre>button:active{background:linear-gradient(rgba(var(--t),.45),rgba(var(--t),.45)),Canvas!important}
</style></head><body>
<header id="tete"><div id="av" hidden><svg viewBox="0 0 24 24" aria-hidden="true" fill="currentColor"><circle cx="12" cy="9" r="4.2"/><path d="M3.5 22c.6-4.8 4.1-7.5 8.5-7.5s7.9 2.7 8.5 7.5z"/></svg><img id="ph" alt="" hidden></div><div id="qui" hidden><b id="qn"></b><span id="qd"></span></div>
<input id="c" form="f" type="password" autocomplete="off" inputmode="numeric" maxlength="__LONGUEUR__" placeholder="__CODE__" aria-label="__CODE__" title="__CODE__" required>
<button id="cc" type="button" data-masquer="__MASQUER_CODE__">__VOIR_CODE__</button>
<div id="barre"><button id="sys" type="button" title="__SYS_TITRE__" aria-label="__SYS_TITRE__">__SYS_TITRE__</button><button id="om" type="button" aria-expanded="false" aria-controls="mo">☰ <b id="ot"></b></button><nav class="menu" id="mo" aria-label="__MENU__"><div id="o"></div></nav></div></header>
__LOGO__
<div class="nom serena">Serena</div>
<div id="n" role="alert" hidden></div>
<div id="w" role="status" hidden><i></i><span id="wt"></span></div>
<details class="carte" open data-onglet="__ENVOYER__"><summary>__ENVOYER__</summary><form id="f">
<label for="x">__CHOISIR__</label><input id="x" type="file" multiple required><div id="xn" role="status" style="white-space:pre-wrap;overflow-wrap:anywhere;font-weight:bold"></div>__MAJ____INSTALLER____MODELE__<button id="b">__ENVOYER__</button></form>
<ul id="l"></ul></details>__GIT__
__TOR____FP____CANAL____DOCAPI____SERENA____HUB____IA____LLAMA__
<details class="carte" open data-onglet="__TELECHARGER__"><summary>__TELECHARGER__</summary><button id="v" type="button">__AFFICHER__</button><div id="t"></div></details>__CREER__<details class="carte" open id="lg" data-onglet="__LOG__"><summary>__LOG__</summary><button id="lv" type="button">__LOG_VIDER__</button><button id="bnotif" type="button" hidden></button><div id="lj" role="log"></div></details>__GTK__<div id="cv" hidden><div class="actions"><button type="button" class="zm" data-d="-2">A−</button><button type="button" class="zm" data-d="2">A+</button><button type="button" id="cx">✕</button></div><p><b id="cn"></b></p><pre id="ce" tabindex="0"></pre></div><script>
const T=__JS__,$=i=>document.getElementById(i);
function teinter(s){const t=s.selectedOptions[0]?.dataset.t;s.className=t?"t-"+t:""}
for(const s of document.querySelectorAll("select"))if(s.querySelector("option[data-t]")){
 for(const o of s.options)if(o.dataset.t)o.className="t-"+o.dataset.t;s.addEventListener("change",()=>teinter(s));setTimeout(()=>teinter(s))}
function memoire(){try{localStorage.removeItem("code")}catch(e){}}
memoire();$("c").value=decodeURIComponent(location.hash.slice(1))||$("c").value;
if(location.hash){history.replaceState(null,"",location.pathname+location.search)}
const champCode=()=>{$("c").hidden=$("c").type=="password"};
const voirCode=oui=>{$("c").type=oui?"text":"password";$("cc").textContent=oui?$("cc").dataset.masquer:$("cc").dataset.voir;champCode()};
$("cc").dataset.voir=$("cc").textContent;$("cc").onclick=()=>voirCode($("c").type=="password");champCode();
document.addEventListener("visibilitychange",()=>{if(document.hidden)voirCode(false)});
let minuterie;
let journal=[];try{journal=JSON.parse(sessionStorage.getItem("log"))||[]}catch(e){}
async function copier(t){try{await navigator.clipboard.writeText(t);return true}catch(e){const z=document.createElement("textarea");z.value=t;([...document.querySelectorAll("dialog[open]")].filter(d=>d.matches(":modal")).pop()||document.body).append(z);z.select();const ok=document.execCommand("copy");z.remove();return ok}}
const creerEl=(n,p={})=>Object.assign(document.createElement(n),p);
function boite(titre){const d=creerEl("dialog");d.style.cssText="width:min(26em,92vw);max-height:85vh;box-sizing:border-box;overflow:auto;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText";
 d.append(creerEl("b",{textContent:titre}));document.body.append(d);d.addEventListener("close",()=>d.remove());return d}
const bouton=(texte,f)=>creerEl("button",{type:"button",textContent:texte,onclick:f});
// parler() d'un script : seul l'appareil qui l'a lancé entend, chaque phrase une fois, l'une après l'autre
const SerenaVoix=window.SerenaVoix=(()=>{let m={ids:[],dites:[]},ctx,file=Promise.resolve();
 try{m=JSON.parse(sessionStorage.getItem("voix"))||m}catch(e){}
 const garder=()=>{try{sessionStorage.setItem("voix",JSON.stringify({ids:m.ids.slice(-50),dites:m.dites.slice(-300)}))}catch(e){}};
 // les navigateurs n'autorisent le son qu'après un toucher
 const ouvrir=()=>{ctx=ctx||new (window.AudioContext||window.webkitAudioContext)();if(ctx.state!="running")ctx.resume()};
 addEventListener("pointerdown",ouvrir,true);addEventListener("keydown",ouvrir,true);
 const jouer=async url=>{try{const r=await fetch(url);if(!r.ok)throw await r.text();ouvrir();
   const son=await ctx.decodeAudioData(await r.arrayBuffer()),s=ctx.createBufferSource();s.buffer=son;s.connect(ctx.destination);
   await new Promise(f=>{s.onended=f;s.start()})}catch(e){noter(String(e),false,12000)}};
 return{attendre(id){if(id&&!m.ids.includes(id)){m.ids.push(id);garder()}},
  entendre(liste){for(const e of liste)if(m.ids.includes(e.id))for(const[n,url]of e.paroles||[]){const cle=e.id+"/"+n;
   if(!m.dites.includes(cle)){m.dites.push(cle);garder();file=file.then(()=>jouer(url))}}}}})();
const canalAppel=async(q,corps)=>{const r=await fetch("/canal?"+new URLSearchParams(q),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});if(!r.ok)throw await r.text()||T.echec;return r.json()};
// fichier : arbre du projet, envoi depuis l'appareil, ou chemin sur le serveur
// téléversement seulement quand on demande un fichier à lire, pas un dossier ni un emplacement d'enregistrement
const demandeFichier=t=>/fichier|file|photo|image|logo|document|pdf|csv|excel|zip|vid[ée]o|audio/i.test(t)&&
 !/dossier|r[ée]pertoire|folder|director|emplacement|destination|sortie|output|enregistr|sauvegard|export/i.test(t);
// referme l'exploration sans rien choisir (bouton en haut et en bas : la liste peut être longue)
function fermable(bloc){const b=()=>bouton(T.fp_fermer_arbre,()=>bloc.replaceChildren());bloc.prepend(b());bloc.append(b())}
// parcours du serveur depuis « / » : un arbre, chaque dossier se déplie sur place (choix d'un chemin, ouverture d'un projet)
function arbreServeur(choisi,{avecFichiers=true,deplier=()=>{}}={}){
 const racine=creerEl("div",{className:"arbre-fs"}),corpsFs=creerEl("div"),filtre=champ(T.fp_chercher);
 const trier=(bloc,q)=>[...bloc.children].filter(x=>x.dataset.nom!=null).map(x=>{const moi=normer(x.dataset.nom).includes(q),
   dedans=x.tagName=="DETAILS"&&trier(x.lastChild,moi?"":q);x.hidden=!!q&&!moi&&!dedans;return !x.hidden}).includes(true);
 filtre.oninput=()=>trier(corpsFs,normer(filtre.value.trim()));
 const remplir=async(dossier,dans)=>{
   const d=await canalAppel({action:"parcourir",chemin:dossier}),sous=n=>(d.chemin=="/"?"":d.chemin)+"/"+n;
   const dossiers=d.dossiers.map(n=>{const p=creerEl("details"),c=creerEl("div");p.dataset.nom=n;c.style.marginLeft=".8em";
     p.append(creerEl("summary",{textContent:"📁 "+n}),c);
     p.charger=()=>p.attente||=remplir(sous(n),c).catch(x=>{p.attente=null;noter(String(x),false)});
     p.ontoggle=()=>{if(p.open){deplier(sous(n));p.charger()}};return p});
   const fichiers=(avecFichiers?d.fichiers:[]).map(n=>{const b=bouton("📄 "+n,()=>choisi(sous(n)));b.dataset.nom=n;b.style.display="block";return b});
   dans.replaceChildren(bouton(T.fp_choisir_dossier,()=>choisi(d.chemin)),...dossiers,...fichiers,
     ...(d.plus?[creerEl("small",{textContent:T.fp_liste_coupee})]:[]));filtre.oninput()};
 return async(vise="")=>{await remplir("/",corpsFs);racine.replaceChildren(filtre,corpsFs);fermable(racine);
   let bloc=corpsFs;// un chemin déjà saisi est déplié jusqu'à lui
   for(const nom of vise.startsWith("/")?vise.split("/").filter(Boolean):[]){const p=[...bloc.children].find(x=>x.tagName=="DETAILS"&&x.dataset.nom==nom);
     if(!p)break;await p.charger();p.open=true;bloc=p.lastChild}
   return racine}}
function zoneFichier(projet,choisi,libelle=""){const z=creerEl("div"),arbre=creerEl("div"),envoi=creerEl("input",{type:"file"}),chemin=creerEl("input",{autocomplete:"off",autocapitalize:"none",spellcheck:false});
 z.append(bouton(T.canal_arbre,async()=>{try{const d=await canalAppel({action:"arbre",projet}),dossiers=new Map([["",arbre]]);arbre.replaceChildren();
   for(const f of d.fichiers){const parties=f.split("/");let cle="",parent=arbre;
    for(const nom of parties.slice(0,-1)){cle+=nom+"/";let n=dossiers.get(cle);if(!n){n=creerEl("details");n.style.marginLeft=".8em";n.append(creerEl("summary",{textContent:""+nom}));parent.append(n);dossiers.set(cle,n)}parent=n}
    parent.append(bouton(""+parties.at(-1),()=>choisi(f)))}
   arbre.prepend(filtreArbre(arbre,"button"));fermable(arbre)}catch(e){noter(String(e),false)}}),arbre,
  ...(demandeFichier(libelle)?[creerEl("label",{textContent:T.canal_appareil}),envoi]:[]),creerEl("label",{textContent:T.canal_chemin}),chemin,bouton(T.canal_valider,()=>{if(chemin.value.trim())choisi(chemin.value.trim())}));
 arbre.className="arbre-fs";
 const boiteFs=creerEl("div"),parcourirFs=arbreServeur(choisi,{deplier:c=>{chemin.value=c}});
 z.append(bouton(T.fp_parcourir,async()=>{try{boiteFs.replaceChildren(await parcourirFs(chemin.value.trim()))}catch(e){noter(String(e),false)}}),boiteFs);
 envoi.onchange=async()=>{const f=envoi.files[0];if(!f)return;const w=attente(T.attente);try{choisi((await canalAppel({action:"envoyer",projet,nom:f.name},f)).chemin)}catch(e){noter(String(e),false)}w.fin()};
 return z}
const questions=new Set();let questionOuverte=null;
function questionner(e,suite,forcer){if(e.demande?.genre=="appareil")return SerenaAppareil.canal(e,suite);
 const q=e.demande;if(!q||questionOuverte||!forcer&&questions.has(q.n))return;questions.add(q.n);
 const d=questionOuverte=boite(e.projet+" / "+e.script);d.addEventListener("close",()=>{questionOuverte=null});
 const texte=creerEl("p",{textContent:q.invite||T.canal_question});texte.style.whiteSpace="pre-wrap";d.append(texte);
 let parti=false;const repondre=async v=>{if(parti)return;parti=true;try{await canalAppel({action:"repondre",id:e.id,n:q.n},v)}catch(x){noter(String(x),false)}d.close();suite()};
 if(q.genre=="oui_non")d.append(bouton(T.canal_oui,()=>repondre(q.oui)),bouton(T.canal_non,()=>repondre(q.non)));
 else if(q.genre=="chemin")d.append(zoneFichier(e.projet,repondre,q.invite||""));
 else{const f=creerEl("form"),s=creerEl("input",{type:q.secret?"password":"text",autocomplete:"off",autocapitalize:"none",spellcheck:false});f.append(s,creerEl("button",{textContent:T.canal_valider}));f.onsubmit=x=>{x.preventDefault();repondre(s.value)};d.append(f)}
 d.append(bouton(T.fermer,()=>d.close()));d.classList.add("saisie");integrer(d,true);
 viser(d,q.genre=="oui_non"?null:d.querySelector("input:not([type=file]),button"))}
let dernierClic=null;addEventListener("click",e=>{dernierClic=e.target},true);
// tout s'affiche dans la page, à côté de ce qui l'a demandé ; partout=true : en tête de page
function integrer(d,partout){
 // panneau du notebook ouvert : une fenêtre dans la page passerait derrière lui, elle s'ouvre donc au premier plan
 if($("nbcote")?.getClientRects().length){d.classList.remove("integre");d.showModal();return}
 const c=!partout&&(dernierClic?.isConnected&&dernierClic.closest("dialog,aside,details.carte")||document.querySelector("#sb.ouvert,#ma.ouvert"));
 d.classList.add("integre");if(c&&c!==d&&c.firstElementChild)c.firstElementChild.after(d);else $("w").after(d);d.show();d.scrollIntoView({block:"nearest"})}
// demander(texte) : true ou false ; demander(texte,defaut) : texte saisi, ou null
function demander(texte,defaut,modele){return new Promise(fin=>{const saisie=defaut!==undefined,d=boite(""),p=creerEl("p",{textContent:texte});let v=saisie?null:false;p.style.whiteSpace="pre-wrap";d.append(p);
 const clore=x=>{v=x;d.close()};d.addEventListener("close",()=>fin(v));
 if(saisie){const f=creerEl("form"),s=creerEl("input",{value:defaut,autocomplete:"off",autocapitalize:"none",spellcheck:false});f.append(s,creerEl("button",{textContent:T.canal_valider}),bouton(T.fermer,()=>d.close()));f.onsubmit=e=>{e.preventDefault();clore(s.value)};
  // nom à retaper pour confirmer : « Copier » le prend, « Coller » le pose au caractère près (aussi en HTTP, sans lire le presse-papiers)
  if(modele){const coller=bouton(T.fp_coller,()=>{s.value=modele;s.focus()});coller.disabled=true;
   f.prepend(bouton(T.fp_copier,async()=>{coller.disabled=false;noter(await copier(modele)?T.fp_copier+" : "+modele:T.echec)}),coller)}
  d.append(f);integrer(d);s.focus()}
 else{d.append(bouton(T.canal_oui,()=>clore(true)),bouton(T.canal_non,()=>clore(false)));integrer(d)}})}
const saisies=new Map();
if($("cp")){const v=n=>$("cp_"+n)?$("cp_"+n).value.trim():"";
 const agir=async(action,donnees)=>{try{const r=await fetch("/comptes?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(v("admin"))},body:JSON.stringify(donnees||{})});
   if(!r.ok)throw await r.text()||T.echec;return await r.json()}catch(e){noter(String(e),false)}};
 const charger=async()=>{const d=await agir("etat");if(!d)return;$("cp_nom").value=d.nom;$("cp_email").value=d.email;
  $("cpl").replaceChildren(...d.logins.map(([hote,u])=>{const l=creerEl("p",{textContent:hote+" · "+u+" "});l.append(bouton($("cp").dataset.retirer,async()=>{if(await demander($("cp").dataset.retirer+" "+hote+" ?")&&await agir("retirer",{hote}))charger()}));return l}))};
 $("cp").addEventListener("toggle",()=>{if($("cp").open)charger()});
 for(const b of document.querySelectorAll("[data-cp]"))b.onclick=async()=>{const a=b.dataset.cp,champs={git:["hote","utilisateur","jeton"],identite:["nom","email"],api:["api"],code:["code"],admin:["code_admin"]}[a];
  const donnees=a=="git"||a=="identite"?Object.fromEntries(champs.map(n=>[n,v(n)])):{valeur:v(champs[0])};
  if(!await agir(a,donnees))return;noter($("cp").dataset.ok);
  if(a=="code"){$("c").value=donnees.valeur;location.reload();return}
  if(a=="admin"&&$("cp_admin")){$("cp_admin").value=donnees.valeur;try{sessionStorage.setItem("admin",donnees.valeur)}catch(e){}}
  for(const n of ["jeton","api","code_admin"])$("cp_"+n).value="";charger()}}
async function parametres(appel,q,titre,parti){
 // spinner dès le lancement : un script court finit avant la première liste des exécutions
 const lancer=async demande=>{const w=attente(T.canal_cours+" : "+titre);w.executer();try{await parti(await demande())}finally{w.fin()}};
 const i=(await appel("/executer",{...q,formulaire:"champs"})).formulaire;
 if(!i)return lancer(()=>appel("/executer",q,""));
 const el=(n,p={})=>Object.assign(document.createElement(n),p),cle=JSON.stringify(q),m=saisies.get(cle)||{v:{},commande:null,extra:""};
 const d=el("dialog"),f=el("form"),erreur=el("p",{role:"alert"}),lecteurs=[],lignes=[];
 d.style.cssText="width:min(26em,92vw);max-height:85vh;box-sizing:border-box;overflow:auto;border:1px solid #8886;border-radius:.8em;background:Canvas;color:CanvasText";erreur.style.color="#d33";
 f.append(el("b",{textContent:T.param_titre.replace("{0}",titre)}));
 let menu=null;
 if(i.commandes.length){menu=el("select");menu.append(...i.commandes.map(c=>new Option(c,c)));if(i.commandes.includes(m.commande))menu.value=m.commande;f.append(el("label",{textContent:T.param_commande}),menu)}
 for(const c of i.champs){const bloc=el("div"),nom=c.nom+(c.requis?" *":""),k=c.commande+"|"+c.nom,a=m.v[k];let w;
  if(c.genre=="drapeau"){w=el("input",{type:"checkbox",checked:!!a});w.style.cssText="display:inline;width:auto;margin-right:.6em";
   const l=el("label",{title:c.aide});l.append(w,nom);bloc.append(l)}
  else{bloc.append(el("label",{textContent:nom}));if(c.aide)bloc.append(el("small",{textContent:c.aide}));
   if(c.genre=="choix"||c.genre=="bascule"){const v=(c.requis?[]:[""]).concat(c.choix),p=a??c.defaut;w=el("select");w.append(...v.map(x=>new Option(x||T.param_defaut,x)));if(v.includes(p))w.value=p}
   else{w=el("input",{type:c.secret?"password":"text",value:a||"",autocomplete:"off",autocapitalize:"none",spellcheck:false,
     placeholder:c.defaut!==null?T.param_si_vide.replace("{0}",c.defaut):c.multiple||c.repeter?T.param_plusieurs:""})}
   bloc.append(w);
   if(!c.secret&&c.genre!="choix"&&c.genre!="bascule"&&["fichier","file","chemin","path","dossier","répertoire","folder","directory","emplacement"].some(x=>(c.nom+" "+c.aide).toLowerCase().includes(x))){
    const champ=w;bloc.append(bouton(""+T.canal_choisir,()=>{const b=boite(c.nom);b.append(zoneFichier(q.projet,v=>{const p=v.includes(" ")?"'"+v+"'":v;champ.value=c.multiple||c.repeter?(champ.value+" "+(c.multiple||c.repeter?p:v)).trim():v;b.close()},c.nom+" "+c.aide),bouton(T.fermer,()=>b.close()));integrer(b)}))}}
  lecteurs.push([k,c,()=>c.genre=="drapeau"?w.checked:w.value]);lignes.push([c,bloc]);f.append(bloc)}
 const extra=el("input",{value:m.extra,autocomplete:"off",autocapitalize:"none"}),ok=el("button",{textContent:T.param_lancer}),non=el("button",{type:"button",textContent:T.fermer,onclick:()=>d.close()});
 f.append(el("label",{textContent:T.param_libres}),extra,erreur,ok,non);
 const filtrer=()=>{for(const[c,b]of lignes)b.hidden=c.commande!==null&&c.commande!==menu?.value};
 if(menu)menu.onchange=filtrer;filtrer();
 f.onsubmit=async e=>{e.preventDefault();ok.disabled=true;erreur.textContent="";
  const valeurs=lecteurs.map(x=>x[2]()),commande=menu?menu.value:null;
  try{await lancer(async()=>{const r=await appel("/executer",{...q,formulaire:"valeurs"},JSON.stringify({valeurs,commande,extra:extra.value}));
   saisies.set(cle,{commande,extra:extra.value,v:Object.fromEntries(lecteurs.flatMap(([k,c],n)=>c.secret?[]:[[k,valeurs[n]]]))});
   d.close();return r})}catch(x){erreur.textContent=String(x);ok.disabled=false;
   const fautif=i.champs.find(c=>String(x).endsWith(" "+c.nom));if(fautif)cibler(fautif.nom)}};
 const cibler=nom=>{const l=lignes.filter(([,b])=>!b.hidden),[,b]=(nom?l.find(([c])=>c.nom==nom):l.find(([c,b])=>c.requis&&!b.querySelector("input,select")?.value)||l[0])||[];
  viser(b||extra,b?b.querySelector("button")||b.querySelector("input,select"):extra)};
 d.onclose=()=>d.remove();d.append(f);document.body.append(d);d.classList.add("saisie");integrer(d);cibler()}
const lignes=new WeakMap();
const TONS={vert:["#b","#ba","#fb","#fdl","#nb","#kb","#gc","#commit","#mga","a[download]","fp_telecharger","maj_valider","otp_valider"],violet:["#fex","canal_executer","canal_relancer","param_lancer"],
 ambre:["#fu","#push","#fm_git","#mgm","#sm","#sg","#frp","#frn","fp_renommer","fp_remplacer"],rouge:["#fsu","#lv","#exs","#lsu","#bosu","[id^=sdu]","fp_supprimer","canal_supprimer","canal_arreter"],gris:["#cx","#sx","#fx","#mx","maj_annuler","param_fermer"]};
function teindre(){for(const b of document.querySelectorAll("button,a.dl")){const texte=b.textContent.trim();
 const ton=Object.keys(TONS).find(n=>TONS[n].some(c=>c[0]=="#"||c[0]=="a"&&c[1]=="["?b.matches(c):T[c]===texte));if(ton&&b.dataset.ton!=ton)b.dataset.ton=ton;else if(!ton&&b.dataset.ton)delete b.dataset.ton}}
new MutationObserver(teindre).observe(document.body,{childList:true,subtree:true,characterData:true});teindre();
function instant(){const d=new Date(),z=n=>String(n).padStart(2,"0");return d.getFullYear()+"-"+z(d.getMonth()+1)+"-"+z(d.getDate())+" "+z(d.getHours())+":"+z(d.getMinutes())+":"+z(d.getSeconds())}
// aperçu dans la page : image, vidéo, son, PDF et texte ; les autres fichiers gardent seulement leurs boutons
const GENRES=[["#c77700",/\\.(zip|tar|gz|xz|7z|rar)$/i],["#c0392b",/\\.pdf$/i],["#1e8e5a",/\\.(csv|xlsx?|json|parquet|ods)$/i],["#2a7de1",/\\.(py|js|ts|html|css|c|h|cpp|sh|md|txt|docx?|odt)$/i],["#8e44ad",/\\.(mp3|wav|ogg|mp4|mkv|webm)$/i],["#00838f",/\\.(png|jpe?g|gif|webp|bmp)$/i]];
function apercu(n,taille,url){const ext=n.split(".").pop().toLowerCase(),voir=url+"&voir=1";
 const creer=(t,attributs)=>{const e=Object.assign(document.createElement(t),attributs);e.style.cssText="display:block;max-width:100%;margin:.4em 0";return e};
 if(/^(png|jpe?g|gif|webp|bmp|svg)$/.test(ext))return creer("img",{src:voir,alt:n,loading:"lazy"});
 if(/^(mp4|webm|mkv|mov|m4v|ogv)$/.test(ext))return creer("video",{src:voir,controls:true,preload:"metadata",playsInline:true});
 if(/^(mp3|wav|ogg|m4a|aac|flac|opus)$/.test(ext)){const a=creer("audio",{src:voir,controls:true,preload:"metadata"});a.style.width="100%";return a}
 if(ext=="pdf"){if(!navigator.pdfViewerEnabled)return null;      // sans lecteur intégré (Android) : bouton Ouvrir
  const f=creer("iframe",{src:voir,title:n,loading:"lazy"});f.style.cssText="width:100%;height:70vh;border:0";return f}
 if(/^(txt|md|log|csv|tsv|json|xml|ya?ml|toml|ini|cfg|conf|py|js|ts|css|html|sh|sql|c|h|cpp|rs|go|java)$/.test(ext)){
  const t=creer("pre",{});t.style.cssText="max-height:18em;overflow:auto;white-space:pre-wrap;overflow-wrap:anywhere";
  fetch(voir,taille>100000?{headers:{Range:"bytes=0-99999"}}:{}).then(x=>x.ok?x.text():Promise.reject()).then(x=>t.textContent=x+(taille>100000?"\\n…":"")).catch(()=>t.remove());return t}
 return null}
// aperçus chargés quand ils arrivent à l'écran : un Log fermé ou loin ne télécharge rien
const aLaVue=new IntersectionObserver(es=>{for(const e of es)if(e.isIntersecting){aLaVue.unobserve(e.target);e.target.charger()}},{rootMargin:"200px"});
function retours(liste){const boite=document.createElement("div");      // chaque fichier rendu : Télécharger toujours, Ouvrir en plus
 for(const[n,taille,url]of liste||[]){const c=document.createElement("div"),o=document.createElement("a");
  if(/[.]html?$/i.test(n)){o.textContent=n.replace(/([.]page)?[.]html?$/i,"")+" — "+T.canal_ouvrir;o.href=url+"&page=1&onglet=1";o.target="_blank";o.rel="noopener";o.className="dl";boite.append(o);continue}
  o.textContent=T.canal_ouvrir+" ↗";o.href=url+"&voir=1";o.target="_blank";o.rel="noopener";o.className="dl";const place=document.createElement("div");place.style.minHeight="1px";place.charger=()=>{const v=apercu(n,taille,url);if(v)place.append(v)};aLaVue.observe(place);c.append(place,carte({nom:n,taille,url}),o);boite.append(c)}
 return boite}
function ligne(x){const p=document.createElement("p"),h=document.createElement("small"),s=document.createElement("span"),b=document.createElement("button");p.className=x.ok?"":"err";s.textContent=x.heure;
 b.type="button";b.textContent=T.fp_copier;b.onclick=async()=>{b.textContent=await copier(x.texte)?T.fp_copie:T.echec;setTimeout(()=>b.textContent=T.fp_copier,1500)};

 const d=document.createElement("button");d.type="button";d.textContent=T.fp_supprimer;d.onclick=()=>{journal=journal.filter(j=>j!==x);p.remove();try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()};
 const m=document.createElement("span");m.textContent=x.texte;if(/^ *\\^$/m.test(x.texte))m.style.fontFamily="monospace";  // le ^ reste sous la faute
 const coche=creerEl("input",{type:"checkbox",className:"lc",entree:x});coche.style.cssText="display:inline;width:auto;margin-right:.6em";coche.setAttribute("aria-label",x.heure);
 // « Garder » : l'entrée reste quand on vide le log
 const g=creerEl("input",{type:"checkbox",checked:!!x.garde}),gl=creerEl("label");g.style.cssText="display:inline;width:auto;margin:0 .3em 0 .6em";gl.style.display="inline";gl.append(g,T.fp_log_garder);
 g.onchange=e=>{e.stopPropagation();x.garde=g.checked;try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(y){}garder()};
 h.append(coche,s,b,d,gl);p.append(h,m,retours(x.fichiers));lignes.set(x,p);$("lj").prepend(p)}
// sélection multiple dans le Log, comme pour les exécutions du Canal
{const barre=creerEl("div",{hidden:true}),tout=creerEl("input",{type:"checkbox"}),etiquette=creerEl("label"),effacer=creerEl("button",{type:"button",id:"lsu"});
 tout.style.cssText="display:inline;width:auto;margin-right:.6em";etiquette.append(tout,T.canal_tout);barre.append(etiquette,effacer);$("lj").before(barre);
 const coches=()=>[...$("lj").querySelectorAll("input.lc")];
 const compter=()=>{const c=coches(),n=c.filter(x=>x.checked).length;barre.hidden=!c.length;effacer.disabled=!n;effacer.textContent=T.canal_suppr_selection+(n?" ("+n+")":"");
  tout.checked=!!n&&n==c.length;tout.indeterminate=!!n&&n<c.length};
 tout.onchange=()=>{for(const x of coches())x.checked=tout.checked;compter()};
 $("lj").addEventListener("change",e=>{if(e.target.matches("input.lc"))compter()});
 effacer.onclick=async()=>{const choisies=coches().filter(x=>x.checked);if(!await demander(T.canal_log_confirmer.replace("{0}",choisies.length)))return;
  const retirees=new Set(choisies.map(x=>x.entree));journal=journal.filter(j=>!retirees.has(j));for(const x of choisies)x.closest("p").remove();
  try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()};
 new MutationObserver(compter).observe($("lj"),{childList:true});compter()}
journal.forEach(ligne);
let garder=()=>{},fpEtat=null;
// log envoyé sur les notifications du système : permission demandée au navigateur, sur clic seulement
let notifOui=false,swPret=null,numero=0;try{notifOui=localStorage.getItem("notifs")=="1"}catch(e){}
const notifActives=()=>notifOui&&window.isSecureContext&&"Notification" in window&&Notification.permission=="granted";
// Web Push : c'est le serveur qui prévient à la fin d'un script, même page quittée
let pushActif=false;
const appelPush=async(action,corps)=>{const r=await fetch("/push?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});if(!r.ok)throw await r.text();return r.json()};
// certificat non reconnu : le service worker est refusé ; un seul message, avec le certificat à installer
let avisFait=false;
function avisCertificat(){if(avisFait)return;avisFait=true;const a=document.createElement("a");
 a.href="/ac.crt";a.target="_blank";a.rel="noopener";a.textContent=T.notif_ac;a.className="dl";$("bnotif").after(a);consigner(T.notif_certificat,false,true)}
const preparerSW=()=>swPret||=navigator.serviceWorker?navigator.serviceWorker.register("/sw.js").then(()=>navigator.serviceWorker.ready).catch(e=>{if(e.name=="SecurityError")avisCertificat();return null}):Promise.resolve(null);
async function abonnerPush(){if(!window.PushManager)throw"Push API";const r=await preparerSW();if(!r)throw"Service Worker";
 const{cle}=await appelPush("cle");
 const octets=Uint8Array.from(atob(cle.replace(/-/g,"+").replace(/_/g,"/")),c=>c.charCodeAt(0));
 let a=await r.pushManager.getSubscription();
 if(a&&new Uint8Array(a.options.applicationServerKey).join()!=octets.join()){await a.unsubscribe();a=null}
 a||=await r.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:octets});
 await appelPush("abonner",JSON.stringify(a));pushActif=true}
async function couperPush(){pushActif=false;try{const a=await(await navigator.serviceWorker.ready).pushManager.getSubscription();if(a){await appelPush("retirer",JSON.stringify(a));await a.unsubscribe()}}catch(e){consigner(String(e),false)}}
async function notifier(x){if(!notifActives()||pushActif&&/^\\d{15,}$/.test(x.id))return;
 const titre="Serena",options={body:x.texte.trim().slice(-300),tag:String(x.id||"log-"+Date.now()+"-"+ ++numero),renotify:true,icon:"/icone.png"};
 // Android n'accepte que la notification d'un service worker ; à défaut, notification directe
 try{const r=await preparerSW();if(r)await r.showNotification(titre.slice(0,120),options);else new Notification(titre.slice(0,120),options).onclick=()=>window.focus()}catch(e){if(e.name=="TypeError")avisCertificat();else consigner(String(e),false,true)}}
// les entrées gardées ne sont jamais poussées dehors par la limite
function rogner(l,max){let trop=l.length-max;return trop>0?l.filter(x=>x.garde||trop--<=0):l}
function consigner(texte,ok=true,muet=false){const x={texte:String(texte).slice(0,20000),ok,heure:instant()};journal=rogner([...journal,x],200);ligne(x);if(!muet)notifier(x);try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()}
function sortie(id,texte,ok=true,fichiers=[]){let x=journal.find(j=>j.id==id);
 if(!x){x={id,texte,ok,fichiers,heure:instant()};journal=rogner([...journal,x],200);ligne(x);notifier(x)}
 else if(x.texte!=texte||x.ok!=ok||JSON.stringify(x.fichiers||[])!=JSON.stringify(fichiers)){const memes=JSON.stringify(x.fichiers||[])==JSON.stringify(fichiers),change=x.ok!=ok||x.texte.split("\\n")[0]!=texte.split("\\n")[0];Object.assign(x,{texte,ok,fichiers});if(change)notifier(x);const p=lignes.get(x);if(p){p.className=ok?"":"err";p.childNodes[1].textContent=texte;if(!memes)p.lastChild.replaceWith(retours(fichiers))}}else return;
 try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()}
$("lv").onclick=()=>{journal=journal.filter(x=>x.garde);$("lj").replaceChildren();journal.forEach(ligne);try{sessionStorage.setItem("log",JSON.stringify(journal))}catch(e){}garder()};
function noter(texte,ok=true,duree=ok?4000:8000){consigner(texte,ok);clearTimeout(minuterie);const n=$("n");minuterie=setTimeout(()=>n.hidden=true,duree);{const i=new Image(),d=document.createElement("div"),t=document.createElement("b");i.src="/icone.png";i.alt="";i.onerror=()=>i.remove();t.textContent="Serena";d.append(t,String(texte).split("\\n")[0]);n.replaceChildren(i,d)}n.className=ok?"":"err";n.hidden=false;if(navigator.vibrate)navigator.vibrate(ok?200:[100,80,100])}
{const b=$("bnotif"),libelle=()=>b.textContent=notifActives()?T.notif_desactiver:T.notif_activer,
  choisir=oui=>{notifOui=oui;try{localStorage.setItem("notifs",oui?"1":"0")}catch(e){}libelle()};
 b.hidden=false;libelle();
 b.onclick=async()=>{if(notifActives()){choisir(false);await couperPush();return noter(T.notif_coupe)}
  if(!window.isSecureContext)return noter(T.notif_https,false);
  if(!("Notification" in window))return noter(T.notif_absent,false);
  if(await Notification.requestPermission()!="granted")return noter(T.notif_refus,false);
  swPret=null;avisFait=false;document.querySelector('a[href="/ac.crt"]')?.remove();
  if(!await preparerSW()&&/Android/i.test(navigator.userAgent)){choisir(false);return avisCertificat()}
  choisir(true);try{await abonnerPush();noter(T.notif_push)}catch(e){noter(T.notif_sans_push+" : "+e,false)}};
 if(notifActives()&&$("c").value.trim().length==$("c").maxLength)abonnerPush().catch(e=>{if(e!="Service Worker")consigner(String(e),false)})}
$("n").onclick=()=>{$("n").hidden=true;onglet(cartes.findIndex(c=>c.id=="lg"))};
for(const b of document.querySelectorAll(".dc"))b.onclick=async()=>{const d=b.dataset.s,t=[...document.querySelectorAll(d||"#intro,#docser h3,#docser pre")].map(p=>p.textContent).join("\\n\\n");
 const ok=await copier(t);noter(ok?T.fp_copie:T.echec,ok)};
for(const b of document.querySelectorAll(".dso"))b.onclick=()=>{for(const a of document.querySelectorAll(".dso")){a.setAttribute("aria-pressed",a===b);$(a.dataset.p).hidden=a!==b}};
// Documentation API : un titre du sommaire mène à sa section, sous la barre ; tout choix referme son pop-up
for(const m of document.querySelectorAll("#docs,#docc,#docsag,#doccag"))m.addEventListener("click",e=>{const b=e.target.closest("button");if(!b)return;m.hidePopover();
 if(b.dataset.t){const haut=$("tete")?.offsetHeight||0,h=$(b.dataset.t),barre=m.parentElement;barre.style.top=haut+"px";h.style.scrollMarginTop=haut+barre.offsetHeight+8+"px";h.scrollIntoView({block:"start"})}});
for(const id of ["docb","docbag"])if($(id))$(id).style.top=($("tete")?.offsetHeight||0)+"px";
const cartes=[...document.querySelectorAll("[data-onglet]")];
function deplier(bouton,menu,oui){menu.classList.toggle("ouvert",oui);bouton.setAttribute("aria-expanded",oui)}
function menu(bouton,boite){bouton.onclick=()=>deplier(bouton,boite,!boite.classList.contains("ouvert"));
 addEventListener("click",e=>{if(!bouton.contains(e.target))deplier(bouton,boite,false)});
 addEventListener("keydown",e=>{if(e.key=="Escape")deplier(bouton,boite,false)})}
menu($("om"),$("mo"));
function lateral(oui){if(!$("sb"))return;$("sb").classList.toggle("ouvert",oui);$("vo").hidden=!oui}
function volet(oui){if(!$("ma"))return;$("ma").classList.toggle("ouvert",oui);$("mv").hidden=!oui}
function onglet(i){volet(false);cartes.forEach((c,j)=>{c.hidden=i!=j;$("o").children[j].setAttribute("aria-selected",i==j)});$("ot").textContent=cartes[i].dataset.onglet;
 lateral(cartes[i].id=="fp"&&$("fz").hidden);try{sessionStorage.setItem("onglet",i)}catch(e){}}
// amène sur ce qui attend l'utilisateur : ouvre l'onglet et les blocs repliés, défile, place le curseur
function viser(n,saisie){if(!n)return;const i=cartes.findIndex(c=>c.contains(n));if(i>=0&&cartes[i].hidden)onglet(i);
 for(let d=n.closest("details");d;d=d.parentElement.closest("details"))d.open=true;
 setTimeout(()=>{n.scrollIntoView({block:"center",behavior:"smooth"});saisie?.focus({preventScroll:true})},150)}
// le log d'une exécution, ou directement son fichier s'il en a rendu un
function montrerLog(id){const x=journal.find(j=>j.id==id),p=x&&lignes.get(x);if(!p)return;
 lateral(false);onglet(cartes.findIndex(c=>c.id=="lg"));viser(x.fichiers?.length?p.lastChild.firstChild:p)}
cartes.forEach((c,i)=>{const b=document.createElement("button");b.type="button";b.textContent=c.dataset.onglet;b.onclick=()=>c.id=="lla"?location.assign("/discussion-ia"):onglet(i);$("o").append(b)});
// chaque champ de code (administrateur, comptes, jeton) a son bouton Afficher ; celui du haut a déjà le sien
for(const c of document.querySelectorAll("input[type=password]:not(#c)")){const b=document.createElement("button");b.type="button";b.textContent=$("cc").dataset.voir||$("cc").textContent;
 const voir=b.textContent;b.onclick=()=>{const v=c.type=="password";c.type=v?"text":"password";b.textContent=v?$("cc").dataset.masquer:voir};c.after(b)}
// place de cet appareil rendue volontairement : depuis la page du profil (à défaut, le menu), ou en ouvrant une autre adresse depuis le Log
async function liberer(vers){const r=await fetch("/liberer",{method:"POST",headers:{"X-Code":$("c").value.trim()}}).catch(()=>null);
 if(!r||!r.ok)return noter(T.echec,false);try{sessionStorage.clear()}catch(e){}if(vers)location.assign(vers);else location.reload()}
{const b=document.createElement("button");b.type="button";b.textContent=T.liberer;b.onclick=()=>liberer();($("pr")||$("o")).append(b)}
$("lj").addEventListener("click",async e=>{const a=e.target.closest("a[href]");if(!a||!journal.some(x=>x.texte.startsWith(T.autres_adresses)&&x.texte.split("\\n").includes(a.textContent)))return;
 e.preventDefault();await copier(a.textContent);liberer(a.href)},true);
// le profil s'ouvre par l'avatar, pas par le menu (le bouton reste en place, masqué : le menu suit l'ordre des cartes)
{const i=cartes.findIndex(c=>c.id=="pr"),a=$("av");if(i>=0){$("o").children[i].style.display="none";a.style.cursor="pointer";a.tabIndex=0;a.setAttribute("role","button");
 a.title=a.ariaLabel=cartes[i].dataset.onglet;a.onclick=()=>onglet(i);a.onkeydown=e=>{if(e.key=="Enter"||e.key==" "){e.preventDefault();onglet(i)}}}}
let depart=0;try{depart=+(sessionStorage.getItem("onglet")??cartes.findIndex(c=>c.id=="nbk"))||0}catch(e){}onglet(cartes[depart]&&cartes[depart].id!="lla"?depart:0);
// en bas à droite, sur tous les onglets : aller tout en haut ou tout en bas, seulement quand la page défile
{const d=creerEl("div",{id:"hautbas",hidden:true}),marge=creerEl("div",{hidden:true});marge.style.height="7em";
 d.style.cssText="position:fixed;right:calc(.6em + env(safe-area-inset-right,0px));bottom:calc(.6em + env(safe-area-inset-bottom,0px));z-index:4;display:flex;flex-direction:column;gap:.4em";
 for(const [signe,nom,cible] of [["⤒",T.fp_nb_haut,()=>0],["⤓",T.fp_nb_bas,()=>document.documentElement.scrollHeight]]){
  const b=creerEl("button",{type:"button",textContent:signe,title:nom,onclick:()=>scrollTo({top:cible(),behavior:"smooth"})});b.setAttribute("aria-label",nom);
  b.style.cssText="width:2.8em;height:2.8em;margin:0;padding:0;border-radius:50%;background:Canvas;color:CanvasText;border:1px solid #8886;box-shadow:0 2px 6px #0006";d.append(b)}
 // la marge laisse voir la fin de la page sous les boutons ; elle ne compte pas pour décider s'il faut les montrer
 let prevu=0;const ajuster=()=>{prevu=0;const e=document.documentElement,defile=e.scrollHeight-marge.offsetHeight>e.clientHeight+8;d.hidden=marge.hidden=!defile};
 const prevoir=()=>{prevu=prevu||requestAnimationFrame(ajuster)};
 // jamais par-dessus une fenêtre ouverte (documentation, page de garde…)
 document.body.append(marge,d,creerEl("style",{textContent:"body:has(dialog[open]:not(.integre)) #hautbas{display:none!important}"}));
 new ResizeObserver(prevoir).observe(document.body);addEventListener("resize",prevoir);prevoir()}
const taches=new Set();let tictac=0,executions=[];
// pop-up des processus : ce qui tourne, avec Arrêter, Tuer et Relancer
const bproc=creerEl("button",{type:"button",onclick:()=>processus()});bproc.style.cssText="flex:none;width:auto;margin:0 0 0 auto";bproc.setAttribute("aria-label",T.canal_processus);$("w").append(bproc);
function processus(){const d=boite(T.canal_processus),zone=creerEl("div"),vus=new Set();let signature="";d.append(zone,bouton(T.fermer,()=>d.close()));
 const agir=async(action,id)=>{try{const avant=new Set(executions.map(e=>e.id)),d=await canalAppel({action,id});if(action=="relancer"){vus.delete(id);for(const e of d.executions||[])if(!avant.has(e.id))SerenaVoix.attendre(e.id)}await window.suivreCanal?.()}catch(x){noter(String(x),false)}tracer()};
 const tracer=()=>{const exe=executions.filter(e=>e.etat=="cours"||e.ressources||vus.has(e.id)),autres=[...taches].filter(t=>!t.exe);
  const s=JSON.stringify([exe.map(e=>[e.id,e.etat,!!e.ressources,e.pause,e.relancable]),autres.map(t=>[t.texte,t.debut,!!t.stop])]);if(s==signature)return;signature=s;zone.replaceChildren();
  for(const e of exe){vus.add(e.id);const c=creerEl("p"),actif=e.etat=="cours"||!!e.ressources;c.append(creerEl("b",{textContent:e.projet+" / "+e.script}),creerEl("br"),creerEl("small",{textContent:T["canal_"+(e.pause?"en_pause":e.etat)]+" · "+e.debut}),creerEl("br"));
   if(actif)c.append(bouton(T.canal_arreter,()=>agir("terminer",e.id)),bouton(T.canal_tuer,()=>agir("arreter",e.id)));
   if(e.relancable)c.append(bouton(T.canal_relancer,()=>agir("relancer",e.id)));zone.append(c)}
  for(const t of autres){const c=creerEl("p");c.append(creerEl("b",{textContent:t.texte}),creerEl("br"));
   c.append(t.stop?bouton(T.canal_arreter,async()=>{await t.stop();tracer()}):creerEl("small",{textContent:T.canal_non_interruptible}));zone.append(c)}
  if(!zone.childNodes.length)zone.append(creerEl("p",{textContent:T.canal_aucun_processus}))};
 const h=setInterval(tracer,500);d.addEventListener("close",()=>clearInterval(h));tracer();d.showModal()}
function peindre(){const t=[...taches].pop();$("w").hidden=!t;if(!t){clearInterval(tictac);tictac=0;return}
 const s=Math.floor((Date.now()-t.debut)/1000),p=t.part;let x=t.texte;
 if(p!==null&&p<1){x+=" — "+Math.floor(p*100)+" %";if(s>=2&&p>0)x+=" — "+T.reste+" "+Math.ceil(s*(1-p)/p)+" s"}
 else{if(p!==null)x+=" — "+T.traitement;x+=" ("+s+" s)"}
 // barre et % : mesurés pendant un envoi, sinon estimés (≈) d'après la durée de la dernière attente semblable
 const mesure=p!==null&&p<1,v=mesure?p:Math.min(.95,1-Math.exp(-2*(Date.now()-t.debut)/1000/duree(t.texte))),b=document.createElement("progress");
 b.max=1;b.value=v;b.style.cssText="display:block;width:100%";
 if(!mesure)x+=" — ≈ "+Math.floor(v*100)+" %";
 bproc.textContent=taches.size>1?"+"+(taches.size-1):"☰";
 $("wt").textContent=x;$("wt").append(b)}
function duree(texte){try{return +localStorage.getItem("duree:"+texte)||10}catch(e){return 10}}
function attente(texte){const t={texte,debut:Date.now(),part:null};taches.add(t);tictac||=setInterval(peindre,500);peindre();
 return t.poignee={executer(){t.exe=true},arretable(f){t.stop=f},avance(p){t.part=p;peindre()},fin(){if(taches.delete(t))try{localStorage.setItem("duree:"+texte,Math.max(.5,(Date.now()-t.debut)/1000))}catch(e){}peindre()}}}
// un .txt reçoit son extension finale ; null : annulé
async function extension(nom){if(!/\\.txt$/i.test(nom))return "";const dans=nom.slice(0,-4).match(/\\.([A-Za-z0-9]{1,8})$/);
 const e=await demander(T.fp_ext_finale.replace("{0}",nom),dans?dans[1]:"");if(e===null)return null;const x=e.trim().replace(/^\\./,"");
 if(x&&x!="-"&&!/^[A-Za-z0-9][A-Za-z0-9._+-]{0,19}$/.test(x)){noter(T.fp_nom_invalide+" : "+x,false);return null}return x}
async function un(file){const ext=await extension(file.name);if(ext===null)return Promise.resolve(true);return new Promise(fin=>{
 const li=document.createElement("li"),p=document.createElement("progress"),s=document.createElement("span");
 s.textContent=file.name;li.append(s,p);$("l").prepend(li);p.max=1;p.value=0;
 const w=attente(file.name),r=new XMLHttpRequest();r.open("POST","/envoi?"+new URLSearchParams({nom:file.name,ext}));
 r.setRequestHeader("X-Code",$("c").value.trim());
 r.upload.onprogress=e=>{if(e.lengthComputable){p.value=e.loaded/e.total;w.avance(p.value)}};
 r.onload=()=>{w.fin();li.remove();noter(file.name+" : "+(r.status==200?T.recu:r.status==403?T.refus:T.echec),r.status==200);fin(r.status!=403)};
 r.onerror=()=>{w.fin();li.remove();noter(file.name+" : "+T.echec,false);fin(true)};
 r.onabort=()=>{w.fin();li.remove();noter(file.name+" : "+T.canal_arrete,false);fin(true)};w.arretable(()=>r.abort());
 r.send(file)})}
let zip,entrees,fin,tour=0;
function arbre(noms){
  const racine={d:new Map(),f:[]};
  for(const nom of noms){const t=nom.split("/"),f=t.pop();let n=racine,chemin="";
   for(const x of t){chemin+=x+"/";if(!n.d.has(x))n.d.set(x,{d:new Map(),f:[],chemin});n=n.d.get(x)}
   if(f)n.f.push([f,nom])}
  return racine}
function caseACocher(valeur){const b=document.createElement("input");b.type="checkbox";b.value=valeur;return b}
function branche(n,ouverte){
  const bloc=document.createDocumentFragment(),tri=(x,y)=>x[0].localeCompare(y[0]);
  for(const [nom,enfant] of [...n.d].sort(tri)){
   const d=document.createElement("details"),s=document.createElement("summary"),c=document.createElement("div");
   d.open=ouverte;s.append(caseACocher(enfant.chemin),""+nom);c.append(branche(enfant,false));d.append(s,c);bloc.append(d)}
  for(const [nom,chemin] of [...n.f].sort(tri)){const l=document.createElement("label");const o=document.createElement("button");o.type="button";o.className="oeil";o.textContent=T.voir_code;o.setAttribute("aria-label",nom);o.onclick=()=>voirZip(chemin);l.append(caseACocher(chemin),""+nom,o);bloc.append(l)}
  return bloc}
function cocher(e){
  const b=e.target;let d=b.parentElement.parentElement;
  if(b.parentElement.tagName=="SUMMARY"){for(const x of d.querySelectorAll("input")){x.checked=b.checked;x.indeterminate=false}d=d.parentElement.closest("details")}
  else d=b.parentElement.closest("details");
  for(;d&&$("a").contains(d);d=d.parentElement.closest("details")){
   const p=d.querySelector(":scope>summary>input"),e=[...d.querySelectorAll(":scope>div>label>input,:scope>div>details>summary>input")];
   p.checked=e.length>0&&e.every(x=>x.checked);p.indeterminate=!p.checked&&e.some(x=>x.checked||x.indeterminate)}}
if($("m")){
 const voir=()=>{$("d").hidden=!$("m").checked;$("x").multiple=!$("m").checked};
 const lire=async()=>{const moi=++tour,a=$("a"),f=$("x").files[0];a.replaceChildren();$("r").textContent="";zip=null;if(!$("m").checked||!f){volet(false);return}volet(true);
  a.textContent=T.maj_analyse;const w=attente(T.maj_analyse);
  try{const octets=/\\.zip$/i.test(f.name)?new Uint8Array(await f.arrayBuffer()):await emballer(f);await new Promise(ok=>setTimeout(ok,30));if(moi!=tour)return;
   const v=new DataView(octets.buffer);let e=octets.length-22;
   while(e>=0&&v.getUint32(e,true)!=0x06054b50)e--;
   if(e<0||v.getUint16(e+10,true)==65535)throw 0;
   let c=v.getUint32(e+16,true);const debutIndex=c,liste=[];
   for(let i=v.getUint16(e+10,true);i>0;i--){const l=v.getUint16(c+28,true),n=46+l+v.getUint16(c+30,true)+v.getUint16(c+32,true);
    liste.push({nom:new TextDecoder().decode(octets.subarray(c+46,c+46+l)),utf8:v.getUint16(c+8,true)&2048,crc:v.getUint32(c+16,true),taille:v.getUint32(c+24,true),cd:octets.slice(c,c+n),debut:v.getUint32(c+42,true)});c+=n}
   const racine=arbre(liste.map(x=>x.nom));
   const vue=branche(racine,racine.d.size==1&&!racine.f.length);
   zip=octets;entrees=liste;fin=debutIndex;a.replaceChildren(vue);a.prepend(filtreArbre(a,"label"));
  }catch(e){if(moi==tour){zip=null;a.textContent=T.maj_illisible;noter(T.maj_illisible,false)}}finally{w.fin()}};
 $("a").onchange=cocher;$("mb").onclick=()=>volet(true);$("mx").onclick=$("mv").onclick=()=>volet(false);
 addEventListener("keydown",e=>{if(e.key=="Escape")volet(false)});
 $("m").onchange=()=>{voir();lire()};$("x").onchange=lire;voir();
 const beta=()=>{const a=$("q").selectedOptions[0].dataset.auto;$("bl").hidden=a===undefined;$("bt").checked=a!=="1"};$("q").addEventListener("change",beta);beta()}
// fichier seul : mis dans un zip d'une entrée, le processus de mise à jour reste le même
async function emballer(f){
  const d=new Uint8Array(await f.arrayBuffer()),n=new TextEncoder().encode(f.name);let c=-1;
  for(const x of d){c^=x;for(let i=0;i<8;i++)c=c>>>1^(0xEDB88320&-(c&1))}c=~c>>>0;
  const bloc=(taille,champs)=>{const b=new Uint8Array(taille),v=new DataView(b.buffer);for(const[p,x,l]of champs)l==2?v.setUint16(p,x,true):v.setUint32(p,x,true);return b};
  const loc=bloc(30,[[0,0x04034b50],[4,20,2],[6,2048,2],[12,33,2],[14,c],[18,d.length],[22,d.length],[26,n.length,2]]);
  const cd=bloc(46,[[0,0x02014b50],[4,20,2],[6,20,2],[8,2048,2],[14,33,2],[16,c],[20,d.length],[24,d.length],[28,n.length,2]]);
  const debut=30+n.length+d.length,fin=bloc(22,[[0,0x06054b50],[8,1,2],[10,1,2],[12,46+n.length],[16,debut]]);
  return new Uint8Array(await new Blob([loc,n,d,cd,n,fin]).arrayBuffer())}
function numeroter(pre,html,titre,nom){
  const code=document.createElement("code");code.innerHTML=html;
  const n=code.textContent?code.textContent.replace(/\\r?\\n$/,"").split("\\n").length:0;
  const nums=document.createElement("span");nums.className="nl";nums.setAttribute("aria-hidden","true");nums.textContent=Array.from({length:n},(_,i)=>i+1).join("\\n");
  pre.replaceChildren(nums,code);titre.textContent=nom+" — "+T.fp_lignes+" : "+n}
async function voirZip(nom){const x=entrees.find(e=>e.nom==nom);if(!x||!zip)return;
 try{const v=new DataView(zip.buffer),d=x.debut+30+v.getUint16(x.debut+26,true)+v.getUint16(x.debut+28,true),c=new DataView(x.cd.buffer);
  let octets=new Blob([zip.subarray(d,d+c.getUint32(20,true))]);
  if(c.getUint16(10,true))octets=await new Response(octets.stream().pipeThrough(new DecompressionStream("deflate-raw"))).blob();
  const r=await fetch("/colorer?nom="+encodeURIComponent(nom.split("/").pop()),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:octets});
  if(!r.ok)throw r.status==403?T.refus:await r.text()||T.echec;
  numeroter($("ce"),(await r.json()).html,$("cn"),nom);$("cv").hidden=false;$("ce").scrollTo(0,0)
 }catch(e){noter(typeof e=="string"?e:T.echec,false)}}
let zoom=14;try{zoom=+localStorage.getItem("zoom")||14}catch(e){}
function zoomer(d){if(d)zoom=Math.max(.5,+(zoom*(d>0?1.2:1/1.2)).toFixed(2));document.documentElement.style.setProperty("--z",zoom+"px");try{localStorage.setItem("zoom",zoom)}catch(e){}}
// zoom propre à une carte : un facteur (--zi) qui se cumule avec le zoom global (--z)
const zooms=new Map();
function zoomCarte(carte,cle=carte,variable="--zi"){const poser=f=>{zooms.set(cle,f);carte.style.setProperty(variable,f)};poser(zooms.get(cle)||1);
 return [["A−",1/1.2],["A+",1.2]].map(([t,k])=>{const b=bouton(t,()=>poser(Math.min(4,Math.max(.4,+((zooms.get(cle)||1)*k).toFixed(3)))));b.style.cssText="width:auto;display:inline-block;margin:.15em";return b})}
zoomer(0);document.querySelectorAll(".zm").forEach(b=>b.onclick=()=>zoomer(+b.dataset.d));
$("cx").onclick=()=>$("cv").hidden=true;addEventListener("keydown",e=>{if(e.key=="Escape")$("cv").hidden=true});
function filtrer(exclus,deja=new Set()){
  const debuts=entrees.map(x=>x.debut).sort((x,y)=>x-y), corps=[], cds=[];let pos=0,taille=0;
  for(const x of entrees){ if(deja.has(x.nom)||exclus.some(n=>n.endsWith('/')?x.nom.startsWith(n):x.nom==n)) continue;
    const bloc=zip.subarray(x.debut,debuts[debuts.indexOf(x.debut)+1]??fin), cd=x.cd.slice(); new DataView(cd.buffer).setUint32(42,pos,true);
    corps.push(bloc);cds.push(cd);pos+=bloc.length;taille+=cd.length }
  if(!cds.length&&!deja.size) throw T.maj_vide;
  const f=new Uint8Array(22), v=new DataView(f.buffer);
  v.setUint32(0,0x06054b50,true);v.setUint16(8,cds.length,true);v.setUint16(10,cds.length,true);v.setUint32(12,taille,true);v.setUint32(16,pos,true);
  return new Blob([...corps,...cds,f]);
}
function valider(s,a){return new Promise(oui=>{
  const lignes=[[T.maj_nouveaux,a.nouveaux],[T.maj_modifies,a.modifies],[T.maj_supprimes,a.supprimes]].filter(x=>x[1].length).map(x=>x[0]+" : "+x[1].length+"\\n  "+x[1].join("\\n  "));
  const liste=document.createElement("div");liste.textContent=lignes.join("\\n")||T.maj_rien;liste.style.cssText="white-space:pre-wrap;max-height:40vh;overflow:auto;overflow-wrap:anywhere";
  s.replaceChildren(liste);s.scrollIntoView({block:"nearest"});
  for(const [texte,choix] of lignes.length?[[T.maj_valider,true],[T.maj_annuler,false]]:[]){const b=document.createElement("button");b.type="button";b.textContent=texte;b.onclick=()=>{s.textContent="";oui(choix)};s.append(b)}
  if(!lignes.length)oui(false)})}
async function appliquer(){
 const s=$("r");let w;
 try{if(!$("q").value)throw T.maj_choisir_cible;
  if(!zip)throw T.maj_choisir;
  const exclus=[...$("a").querySelectorAll(":checked")].map(b=>b.value),projet=encodeURIComponent($("q").value);
  filtrer(exclus);s.textContent="";w=attente(T.maj_examen);
  let jeton="",deja=new Set();
  try{const liste=entrees.filter(x=>!x.nom.endsWith("/")&&(x.utf8||/^[\\x00-\\x7f]*$/.test(x.nom))&&!exclus.some(n=>n.endsWith("/")?x.nom.startsWith(n):x.nom==n)).map(x=>[x.nom,x.crc,x.taille]);
   const c=await fetch("/comparer?projet="+projet,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(liste)});
   if(c.ok){const j=await c.json();jeton=j.jeton;deja=new Set(j.identiques)}}catch(e){}
  const corps=filtrer(exclus,deja);
  const envoi={method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps},url="/maj?projet="+projet+"&jeton="+jeton;
  const e=await fetch(url+"&examen=1",envoi);
  if(!e.ok)throw e.status==403?T.refus:await e.text()||T.echec;
  const plan=await e.json();w.fin();
  if(!await valider(s,plan))return;
  w=attente(T.maj_cours);
  const r=await fetch(url+($("bl").hidden?"":"&beta="+($("bt").checked?1:0)),envoi);
  if(!r.ok)throw r.status==403?T.refus:await r.text()||T.echec;
  const d=await r.json();
  if(!$("bl").hidden)$("q").selectedOptions[0].dataset.auto=$("bt").checked?"0":"1";
  noter(T.maj_ecrits+" : "+d.applied_files.length+", "+T.maj_supprimes+" : "+d.deleted_files.length+(d.committed?", "+T.maj_commit:"")+(deja.size?"\\n"+T.maj_identiques+" : "+deja.size:"")+(d.git_output?"\\n"+d.git_output:""))
 }catch(e){noter(typeof e=="string"?e:T.echec,false)}finally{w?.fin()}}
async function git(action){const q=$("gq"),projet=q.value;if(!projet)return noter(T.git_choisir,false,4000);
 $("n").hidden=true;q.disabled=$("gd").disabled=$("commit").disabled=$("push").disabled=$("fm_git").disabled=true;const w=attente(projet+" — "+action);
 try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:$("gm").value});
  const texte=await r.text();if(r.status==202)consigner(projet+" — "+action+" : "+T.hors_ligne+"\\n"+texte);else noter(projet+" — "+action+" : "+(r.status==403?T.refus:(r.ok?T.git_ok:T.echec)+"\\n"+texte),r.ok,r.ok?5000:12000)
 }catch(e){noter(projet+" — "+action+" : "+T.echec,false,12000)}w.fin();q.disabled=$("gd").disabled=$("commit").disabled=$("push").disabled=$("fm_git").disabled=false}
if($("zz")){const q=$("q"),voir=()=>{const o=q.selectedOptions[0];$("zz").hidden=!q.value;$("zg").hidden=!o.dataset.sansgit;$("zf").hidden=true;
  if($("zn"))$("zn").value=q.value.replace(/[^A-Za-z0-9._-]+/g,"-").replace(/^[-.]+|[-.]+$/g,"")};
 const demander=async(action,corps,bouton)=>{bouton.disabled=q.disabled=true;const w=attente(q.value),nom=q.value+" — "+action+" : ";let ok=false;
  try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(q.value),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
   ok=r.ok;noter(nom+(r.status==403?T.refus:await r.text()||T.echec),ok,ok?5000:12000)
  }catch(e){noter(nom+T.echec,false,12000)}w.fin();bouton.disabled=q.disabled=false;return ok};
 q.addEventListener("change",voir);voir();$("zo").onclick=()=>{$("zf").hidden=!$("zf").hidden};$("zy").onclick=()=>demander("deploy","",$("zy"));
 if($("zb"))$("zb").onclick=async()=>{const nom=$("zn").value.trim(),prive=$("zp").checked;if(!nom)return $("zn").focus();
  if(!await demander(T.depot_confirmer+"\\n"+$("zh").value+" / "+nom+(prive?"":" ("+T.depot_public+")")))return;
  if(await demander("creer_depot",JSON.stringify({nom,prive,hote:$("zh").value,description:$("ze").value.trim()}),$("zb"))){delete q.selectedOptions[0].dataset.sansgit;$("zg").hidden=true}}}
if($("gq")){$("gq").onchange=()=>{$("n").hidden=true};$("gd").onclick=()=>git("deploy");$("commit").onclick=()=>git("commit");$("push").onclick=()=>git("push");$("fm_git").onclick=()=>git("fetch_merge")}
async function branches(){const q=$("gq"),b=$("gb"),projet=q.value;b.replaceChildren();if(!projet||!$("c").value)return;
 try{const r=await fetch("/git?action=branches&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(!r.ok||q.value!=projet)return;const d=await r.json();
  b.replaceChildren(...d.branches.map(n=>new Option(n,n,n==d.courante,n==d.courante)))}catch(e){}}
async function brancher(action,nom){const projet=$("gq").value;if(!projet)return noter(T.git_choisir,false,4000);if(!nom)return $("gn").focus();
 $("gq").disabled=$("gb").disabled=$("gc").disabled=true;const w=attente(projet+" — "+nom);
 try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:nom});
  noter(projet+" — "+nom+" : "+(r.status==403?T.refus:await r.text()||(r.ok?T.git_ok:T.echec)),r.ok,r.ok?5000:12000);if(r.ok)$("gn").value=""
 }catch(e){noter(T.echec,false,12000)}w.fin();$("gq").disabled=$("gb").disabled=$("gc").disabled=false;branches()}
if($("gcf"))$("gcf").onsubmit=async ev=>{ev.preventDefault();const url=$("gcu").value.trim();
 $("gcb").disabled=true;const w=attente(url);let ok=false;
 try{const r=await fetch("/cloner",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify({copie:true,url,nom:$("gcn").value.trim()})});
  ok=r.ok;noter(r.status==403?T.refus:await r.text()||T.echec,ok,12000)
 }catch(e){noter(url+" : "+T.echec,false,12000)}w.fin();$("gcb").disabled=false;if(ok)setTimeout(()=>location.reload(),2000)};
if($("kf"))$("kf").onsubmit=async ev=>{ev.preventDefault();const url=$("ku").value.trim();
 $("kb").disabled=true;const w=attente(url);
 try{const r=await fetch("/cloner",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify({url,nom:$("kn").value.trim(),hote:$("kh").value,prive:$("kp").checked})});
  noter(url+" : "+(r.status==403?T.refus:await r.text()||T.echec),r.ok,12000)
 }catch(e){noter(url+" : "+T.echec,false,12000)}w.fin();$("kb").disabled=false};
if($("mga")){const zone=$("mgr"),boutons=()=>[$("gq"),$("mga"),$("mgm"),$("mgu"),$("mgb")].filter(Boolean);
 const creer=(n,t,p={})=>{const e=Object.assign(document.createElement(n),p);if(t)e.textContent=t;return e};
 const oublier=()=>{zone.replaceChildren();$("mgm").hidden=true};
 for(const id of ["gq","mgu","mgb"])$(id)?.addEventListener("change",oublier);
 const coches=nom=>[...zone.querySelectorAll("input[data-"+nom+"]:checked")].map(x=>x.entree);
 async function maj(action){const projet=$("gq")?.value,url=$("mgu").value.trim();
  if(!projet)return noter(T.git_choisir,false,4000);if(!url){noter(T.majg_url_vide,false,4000);return $("mgu").focus()}
  const demande={url,branche:$("mgb").value.trim(),reintegrer:!!$("mgi")?.checked};
  if(action=="maj_depot"){demande.supprimer=coches("sup").flatMap(x=>x.fichiers);demande.omettre=coches("om").map(x=>x.cle);
   if(!await demander(T.majg_confirmer+"\\n"+projet+(demande.supprimer.length?"\\n"+T.majg_supprimer+" : "+demande.supprimer.length:"")))return}
  boutons().forEach(b=>b.disabled=true);const w=attente(T.majg_cours),titre=projet+" — ";
  try{const r=await fetch("/git?action="+action+"&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(demande)});
   if(r.status==403)throw T.refus;const d=await r.json();
   if(r.status==202)consigner(titre+d.texte);else if(!r.ok)throw d.texte;
   else if(action=="maj_depot"){oublier();noter(titre+T.majg_fait+"\\n"+["nouveaux","modifies","supprimes"].map(k=>T["majg_"+k]+" : "+d[k].length).join(", "),true,8000);branches()}
   else montrer(d)
  }catch(e){oublier();noter(titre+(typeof e=="string"?e:T.echec),false,12000)}
  w.fin();boutons().forEach(b=>b.disabled=false)}
 function montrer(d){const reintegrer=!!$("mgi")?.checked;zone.replaceChildren();
  for(const k of ["nouveaux","modifies","supprimes"]){if(!d[k].length)continue;const bloc=creer("details");
   bloc.append(creer("summary",T["majg_"+k]+" : "+d[k].length),creer("pre",d[k].join("\\n")));zone.append(bloc)}
  const change=d.nouveaux.length+d.modifies.length+d.supprimes.length;
  if(!change)zone.append(creer("p",T.majg_rien));
  if(d.entrees.length){zone.append(creer("p",T.majg_absents));
   for(const x of d.entrees){const ligne=creer("p",x.cle+" ");
    for(const [nom,texte] of [["sup",T.majg_supprimer],["om",T.majg_omettre]]){const l=creer("label"),c=creer("input",0,{type:"checkbox",entree:x});
     c.style.cssText="display:inline;width:auto";c.dataset[nom]="1";l.append(c," "+texte+" ");ligne.append(l);
     c.onchange=()=>{if(c.checked)for(const a of ligne.querySelectorAll("input"))if(a!=c)a.checked=false}}
    zone.append(ligne)}}
  if(d.omis.length||reintegrer){const l=creer("label"),c=creer("input",0,{type:"checkbox",id:"mgi",checked:reintegrer});c.style.cssText="display:inline;width:auto";
   c.onchange=()=>maj("maj_examen");l.append(c," "+T.majg_reintegrer);
   if(d.omis.length)zone.append(creer("p",T.majg_omis+" : "+d.omis.join(", ")));zone.append(l)}
  $("mgm").hidden=!(change||d.entrees.length)}
 $("mga").onclick=()=>maj("maj_examen");$("mgm").onclick=()=>maj("maj_depot")}
if($("gb")){$("gq").addEventListener("change",branches);$("gb").onchange=()=>brancher("basculer",$("gb").value);$("gc").onclick=()=>brancher("nouvelle_branche",$("gn").value.trim())}
if($("rb")){const proposer=()=>{$("rn").value=$("gq").value.replace(/[^A-Za-z0-9._-]+/g,"-").replace(/^[-.]+|[-.]+$/g,"")};
 $("gq").addEventListener("change",proposer);proposer();
 $("rb").onclick=async()=>{const projet=$("gq").value,nom=$("rn").value.trim(),prive=$("rp").checked;
  if(!projet)return noter(T.git_choisir,false,4000);if(!nom)return $("rn").focus();
  if(!await demander(T.depot_confirmer+"\\n"+$("rh").value+" / "+nom+(prive?"":" ("+T.depot_public+")")))return;
  $("rb").disabled=true;const w=attente(nom);
  try{const r=await fetch("/git?action=creer_depot&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},
    body:JSON.stringify({nom,prive,hote:$("rh").value,description:$("re").value.trim()})});
   noter(nom+" : "+(r.status==403?T.refus:await r.text()||T.echec),r.ok,12000)
  }catch(e){noter(nom+" : "+T.echec,false,12000)}w.fin();$("rb").disabled=false}}
function installer(file){return new Promise(fin=>{
 const p=$("ip"),w=attente(T.installer_cours),dire=(t,ok)=>{w.fin();p.hidden=true;noter(t,ok);fin(ok)};
 const r=new XMLHttpRequest();r.open("POST","/installer?nom="+encodeURIComponent($("in").value.trim()||file.name.replace(/\\.zip$/i,""))+"&impose="+($("in").value.trim()?1:0));
 r.setRequestHeader("X-Code",$("c").value.trim());p.hidden=false;p.value=0;
 r.upload.onprogress=e=>{if(e.lengthComputable){p.value=e.loaded/e.total;w.avance(p.value)}};
 r.onload=()=>{if(r.status!=200)return dire(r.status==403?T.refus:r.responseText||T.echec,false);
  const d=JSON.parse(r.responseText);memoire($("c").value.trim());dire((d.expose?T.installer_ok:T.installer_non_expose)+" : "+d.nom,true);attente(T.attente);setTimeout(()=>location.reload(),4000)};
 r.onerror=()=>dire(T.echec,false);r.send(file)})}
if($("i")){const voir=()=>{const oui=$("i").checked;$("id").hidden=!oui;if(oui&&$("m")&&$("m").checked){$("m").checked=false;$("m").onchange()}$("x").multiple=!oui&&!($("m")&&$("m").checked)};
 $("i").onchange=voir;if($("m"))$("m").addEventListener("change",()=>{if($("m").checked){$("i").checked=false;$("id").hidden=true}})}
// troisième case : le fichier envoyé est un modèle ; les trois cases s'excluent
if($("k")){const voirk=()=>{const oui=$("k").checked;$("kd").hidden=!oui;if(oui)for(const i of ["m","i"])if($(i)&&$(i).checked){$(i).checked=false;$(i).onchange()}
  if(oui)$("x").multiple=true};$("k").onchange=voirk;
 for(const i of ["m","i"])if($(i))$(i).addEventListener("change",()=>{if($(i).checked){$("k").checked=false;$("kd").hidden=true}})}
function envoyerModele(file,dossier){return new Promise(fin=>{
 const a=$("cp_admin");if(a&&!a.value.trim()){noter(T.ia_srv_code_requis,false,8000);viser(a,a);return fin(false)}
 const li=document.createElement("li"),p=document.createElement("progress"),s=document.createElement("span");
 s.textContent=file.name;li.append(s,p);$("l").prepend(li);p.max=1;p.value=0;
 const w=attente(file.name),r=new XMLHttpRequest(),clore=(t,ok,suite)=>{w.fin();li.remove();noter(file.name+" : "+t,ok,12000);fin(suite)};
 r.open("POST","/modele?"+new URLSearchParams({nom:file.name,dossier}));
 r.setRequestHeader("X-Code",$("c").value.trim());r.setRequestHeader("X-Admin",encodeURIComponent(a?.value.trim()||""));
 r.upload.onprogress=e=>{if(e.lengthComputable){p.value=e.loaded/e.total;w.avance(p.value)}};
 r.onload=()=>(r.status==200&&dispatchEvent(new Event("modele-arrive")),clore(r.status==200?T.envm_ok+" "+r.responseText:r.status==403?T.refus:r.responseText||T.echec,r.status==200,r.status!=401&&r.status!=403));
 r.onerror=()=>clore(T.echec,false,true);r.onabort=()=>clore(T.canal_arrete,false,false);w.arretable(()=>r.abort());
 r.send(file)})}
if($("nt")){const champs=()=>{const c=$("nt").selectedOptions[0].dataset.champs;for(const [bloc,n] of [["nu","uuid"],["nd","desc"]])$(bloc).hidden=!c.includes(n);$("ni").required=c.includes("uuid");$("nl").hidden=$("nt").value!="django"};$("nt").onchange=champs;champs()}
if($("nf"))$("nf").onsubmit=async e=>{e.preventDefault();const w=attente(T.creer_cours);$("nb").disabled=true;
 try{const r=await fetch("/creer?"+new URLSearchParams({type:$("nt").value,nom:$("nn").value.trim(),uuid:$("ni").value.trim(),desc:$("ne").value.trim(),dans:$("nt").value=="django"?$("nq").value:""}),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(!r.ok)noter(r.status==403?T.refus:await r.text()||T.echec,false);
  else{const d=await r.json();memoire($("c").value.trim());noter((d.expose?T.creer_ok:T.creer_non_expose)+" : "+d.nom);setTimeout(()=>location.reload(),4000)}
 }catch(x){noter(T.echec,false)}w.fin();$("nb").disabled=false};
$("x").addEventListener("change",()=>{$("xn").textContent=[...$("x").files].map(f=>f.name).join("\\n")});
// envois en arrière-plan : le formulaire est libre aussitôt ; les fichiers partent un par un, les suivants attendent
let fileEnvoi=Promise.resolve(),aEnvoyer=0;
function enFond(fichiers,envoyer){
 const lot=fichiers.map(f=>{const li=document.createElement("li");li.textContent=f.name+" : "+T.envm_attente;$("l").prepend(li);return[f,li]});
 aEnvoyer+=lot.length;$("x").value="";$("xn").textContent="";
 fileEnvoi=fileEnvoi.then(async()=>{let suite=true;
  for(const [f,li] of lot){li.remove();try{if(suite)suite=await envoyer(f)}catch(e){noter(f.name+" : "+T.echec,false)}finally{aEnvoyer--}}})}
addEventListener("beforeunload",e=>{if(aEnvoyer){e.preventDefault();e.returnValue=""}});
$("f").onsubmit=async e=>{e.preventDefault();$("b").disabled=true;
 if($("k")&&$("k").checked){const d=$("kq").value;enFond([...$("x").files],f=>envoyerModele(f,d));$("b").disabled=false;return}
 if($("i")&&$("i").checked){await installer($("x").files[0]);$("b").disabled=false;return}
 if($("m")&&$("m").checked){await appliquer();$("b").disabled=false;return}
 enFond([...$("x").files],un);$("b").disabled=false};
function dire(texte){const p=document.createElement("p");p.textContent=texte;$("t").replaceChildren(p)}
function qui(u){if(!u)return;$("qui").dataset.compte=u.compte;      // avatar et nom ne disparaissent jamais une fois affichés
 $("qui").hidden=$("av").hidden=!u;const p=$("ph");p.hidden=true;p.onload=()=>p.hidden=false;p.onerror=()=>p.hidden=true;
 if(u.photo)p.src=u.photo;else p.removeAttribute("src");$("qn").textContent=u.prenom||u.nom||u.compte;$("qd").textContent=u.profession||""}
function poids(n){const u=["o","Ko","Mo","Go"];let i=0;while(n>=1024&&i<3){n/=1024;i++}return (i?n.toFixed(1):n)+" "+u[i]}
function carte(f){const el=(t,c,x)=>{const e=document.createElement(t);e.className=c;if(x)e.textContent=x;return e};
 const a=el("a","dl"),v=el("span","vg"),n=el("span","dn"),ext=f.nom.includes(".")?f.nom.split(".").pop().slice(0,4).toUpperCase():"—";
 a.href=f.url;a.target="_blank";a.rel="noopener";v.textContent=ext;if(f.type)a.classList.add("t-"+f.type);const g=GENRES.find(x=>x[1].test(f.nom));if(g)v.style.background=g[0];
 if(/\\.(png|jpe?g|gif|webp|bmp)$/i.test(f.nom)&&f.taille<8388608){const i=el("img","");i.alt="";i.loading="lazy";i.onerror=()=>i.remove();i.src=f.url;v.append(i)}
 if(f.export){let cours=false;a.onclick=async e=>{e.preventDefault();if(cours)return;cours=true;
  try{const r=await fetch(f.url+"&canal=1");if(r.status!=202)throw 0;const id=await r.text();window.attendrePage?.(id);sortie(id,T.canal_cours+" : "+f.nom);montrerLog(id);await window.suivreCanal?.()}
  catch(x){noter(f.nom+" : "+T.echec,false)}finally{cours=false}}}
 n.append(el("b","",f.nom),el("small","",[poids(f.taille),f.type,f.detail].filter(Boolean).join(" · ")));a.append(v,n,el("span","fl","↓"));return a}
function secondCode(){
 const el=(t,c,x)=>{const e=document.createElement(t);e.className=c;if(x)e.textContent=x;return e};
 const champ=el("input",""),bouton=el("button","",T.otp_valider);champ.inputMode="numeric";champ.maxLength=6;champ.autocomplete="one-time-code";champ.dataset.otp=1;
 bouton.type="button";$("t").replaceChildren(el("p","",T.otp_titre),champ,bouton);$("t").closest("details").open=true;
 const i=cartes.findIndex(c=>c.contains($("t")));if(i>=0)onglet(i);champ.focus();
 bouton.onclick=async()=>{bouton.disabled=true;
  const r=await fetch("/otp",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:champ.value}).catch(()=>null);
  if(r&&r.ok){memoire($("c").value.trim());location.reload()}else{bouton.disabled=false;noter(T.otp_faux,false)}}}
async function liste(){
 const w=attente(T.attente);
 try{const r=await fetch("/liste",{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(r.status==428){qui();return secondCode()}
  if(r.status==503){const m=await r.text();noter(m,false);return dire(m)}
  if(!r.ok){qui();const m=r.status==403?T.refus:r.status==423?T.occupe:T.echec;noter(m,false);return dire(m)}
  memoire($("c").value.trim());if($("gb"))branches();
  const d=await r.json();$("t").replaceChildren();qui(d.utilisateur);veiller(true);
  for(const z of ["projets","bac"]){if(!d[z].length)continue;
   const h=document.createElement("h3");h.textContent=T[z];$("t").append(h,...d[z].map(carte))}
  if(!$("t").children.length)dire(T.vide)
 }catch(e){noter(T.echec,false);dire(T.echec)}finally{w.fin()}}
let veille=false;
function signaler(texte){const i=cartes.indexOf($("s"));$("sl").hidden=!texte;$("sd").textContent=texte;if(!texte)$("sd").hidden=true;
 $("o").children[i].classList.toggle("alerte",!!texte);$("om").classList.toggle("alerte",!!texte)}
async function veiller(oui){if(oui!==undefined)veille=oui;if(!veille||!$("s")||document.hidden)return;
 try{const r=await fetch("/serena?action=etat",{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(!r.ok){veille=false;return}signaler((await r.json()).maj)}catch(e){}}
setInterval(veiller,60000);document.addEventListener("visibilitychange",()=>veiller());
if($("sl"))$("sl").onclick=()=>{$("sd").hidden=false;const a=$("cp_admin");
 if(a&&!a.value){noter(T.serena_admin_seul,true,8000);a.focus()}else serena("maj","")};
async function serena(action,source=$("ss")?$("ss").value:""){
 let corps,q="/serena?action="+action;
 if(source){const zip=source=="zip"?$("sz").files[0]:null,v=source=="zip"?zip:$({git:"su",projet:"sp",dossier:"smd"}[source]).value.trim();
  if(!v){noter(T.serena_source_vide,false);return}
  corps=zip||JSON.stringify({valeur:v,branche:source=="git"?$("smb").value.trim():""});q+="&source="+source}
 if(action=="maj"&&!await demander(T.serena_maj+" ?"))return;const b=[$("sv"),$("sm"),$("sl")];b.forEach(x=>x.disabled=true);const w=attente(T.git_cours);
 try{const r=await fetch(q,{method:"POST",body:corps,headers:{"X-Code":$("c").value.trim(),"X-Admin":$("cp_admin")?encodeURIComponent($("cp_admin").value.trim()):""}});
  if(r.status==403)throw T.refus;const d=await r.json();if(r.status==202)consigner(d.texte);else noter(d.texte,r.ok,12000);
  if(r.ok){memoire($("c").value.trim());
   if(source=="git"&&!$("su").value.includes("@"))try{localStorage.setItem("serena_maj_url",$("su").value.trim())}catch(e){}}
  if(d.redemarre){noter(T.serena_redemarre,true);attente(T.serena_redemarre);w.fin();await new Promise(ok=>setTimeout(ok,6000));
   for(;;){try{if((await fetch("/",{cache:"no-store"})).ok)break}catch(e){}await new Promise(ok=>setTimeout(ok,3000))}location.reload();return}
 }catch(e){noter(typeof e=="string"?e:T.echec,false)}w.fin();b.forEach(x=>x.disabled=false);veiller()}
if($("sg"))$("sg").onclick=async()=>{await serena("basculer","");setTimeout(()=>location.reload(),2000)};
if($("s")){$("sv").onclick=()=>serena("verifier");$("sm").onclick=()=>serena("maj");
 const montrer=()=>{for(const d of $("s").querySelectorAll("[data-src]"))d.hidden=d.dataset.src!=$("ss").value};
 try{$("su").value=localStorage.getItem("serena_maj_url")||""}catch(e){}
 $("ss").onchange=montrer;montrer()}
$("v").onclick=liste;if($("c").value)liste();
$("c").oninput=()=>{if($("c").value.length==$("c").maxLength)liste();else qui()};
// grille selon le nom le plus long : 5×5, 3×3, 2×2, sinon liste
const colonnes=noms=>{const long=Math.max(0,...noms.map(x=>x.length));return long<=12?5:long<=30?3:long<=60?2:1};
if($("fp")){let dossier="",ouvert=null,vise=null,lien=null;
 const q=$("fq"),dire=(t,ok=true)=>noter(t,ok,ok?4000:12000),joindre=n=>dossier?dossier+"/"+n:n;
 // les fichiers cachés (point devant) sont toujours affichés
 const avecCaches=()=>({caches:1});
 async function appel(route,params,corps){
  if(["/fichiers","/lire","/ecrire"].includes(route))params={...params,...avecCaches()};
  const w=attente(T.attente+" "+(params.chemin||q.value));
  const entetes={"X-Code":$("c").value.trim()};
  if(["@serena","@modeles"].includes(q.value)&&$("cp_admin"))entetes["X-Admin"]=encodeURIComponent($("cp_admin").value.trim());
  try{const r=await fetch(route+"?"+new URLSearchParams({projet:q.value,...params}),{method:"POST",headers:entetes,body:corps});
   if(!r.ok)throw r.status==403?T.refus:await r.text()||T.echec;memoire($("c").value.trim());return await r.json()}finally{w.fin()}}
 $("fo").onclick=()=>lateral(true);$("sx").onclick=$("vo").onclick=()=>lateral(false);menu($("fa"),$("fm"));
 addEventListener("keydown",e=>{if(e.key=="Escape")lateral(false)});
 const essayer=async f=>{try{await f()}catch(e){dire(typeof e=="string"?e:T.echec,false)}};
 const bouton=(texte,action)=>{const b=document.createElement("button");b.type="button";b.textContent=texte;b.onclick=action;return b};
 const fermer=()=>{ouvert=null;$("fz").hidden=true};
 const ouverts=new Set();
 const niveau=async(d,boite,prof)=>{const c=await appel("/fichiers",{chemin:d}),m=new Set(c.modifies||[]),pre=d?d+"/":"";boite.replaceChildren();
  const ligne=(texte,marque,action,choix)=>{const b=bouton(texte+(marque?"  "+marque:""),action);b.className="ln"+(marque?" mod":"");b.style.paddingLeft=(.4+prof)+"em";
   const r=document.createElement("div"),m=document.createElement("div"),p=bouton("⋮",()=>{m.hidden=!m.hidden;p.setAttribute("aria-expanded",!m.hidden)});
   r.className="rg";p.className="pp";p.setAttribute("aria-label",T.actions+" : "+texte);p.setAttribute("aria-expanded",false);m.className="sm";m.hidden=true;
   for(const [t,f] of choix)m.append(bouton(t,f));r.append(b,p);boite.append(r,m);return b};
  for(const n of c.dossiers){const chemin=pre+n,sous=document.createElement("div");
   const b=ligne("▸ "+n,[...m].some(x=>x.startsWith(n+"/"))?"●":"",()=>essayer(async()=>{
    if(ouverts.delete(chemin)){sous.replaceChildren()}else{ouverts.add(chemin);dossier=chemin;await niveau(chemin,sous,prof+1)}
    $("fd").textContent="/"+dossier;b.textContent=b.textContent.replace(/^./,ouverts.has(chemin)?"▾":"▸");garder()}),
    [...(window.rangerCompetence?[[T.bac_ranger,()=>window.rangerCompetence(q.value,chemin)]]:[]),[T.fp_renommer,()=>renommer(chemin)],[T.bac_deplacer,()=>deplacerVers(chemin)],[T.fp_supprimer,()=>supprimer(chemin,true)]]);
   boite.append(sous);if(ouverts.has(chemin)){b.textContent=b.textContent.replace("▸","▾");await niveau(chemin,sous,prof+1)}}
  const ouvrir=(n,url)=>{if(n.endsWith(".ipynb")&&window.ouvrirNotebook)return window.ouvrirNotebook(q.value,pre+n);fermer();vise=pre+n;lien=[url,n];editer(pre+n)};
  const actions=(n,url)=>[...(n.endsWith(".py")?[[T.bac_signer,()=>essayer(async()=>{await appel("/competences",{action:"signer",projet:q.value,nom:pre+n});noter(T.bac_signe+" : "+pre+n);await niveau(d,boite,prof)})]]:[]),...($("exe")&&n.endsWith(".py")?[[T.canal_executer,()=>executer(pre+n)]]:[]),...($("ia")?[[T.fp_ia,()=>modifierIA(pre+n)]]:[]),...(window.rangerCompetence?[[T.bac_ranger,()=>window.rangerCompetence(q.value,pre+n)]]:[]),...(window.convertirNotebook&&/\\.pyw?$/i.test(n)?[[T.fp_nb_ouvrir,()=>{fermer();window.convertirNotebook(q.value,pre+n)}]]:[]),[T.fp_renommer,()=>renommer(pre+n)],[T.bac_deplacer,()=>deplacerVers(pre+n)],[T.fp_remplacer,()=>{fermer();vise=pre+n;$("fr").value="";$("fr").click()}],
    [T.fp_telecharger,()=>{const a=document.createElement("a");a.href=url;a.target="_blank";a.rel="noopener";a.click()}],[T.fp_supprimer,()=>supprimer(pre+n)]];
  for(const [n,,url] of c.fichiers){
   ligne(""+n,m.has(n)?"M":"",()=>ouvrir(n,url),actions(n,url)).dataset.chemin=pre+n}
  if(!boite.children.length)boite.textContent=T.fp_vide};
 const recherche=rechercheProjet((texte,contenu)=>appel("/fichiers",{q:texte,...(contenu?{contenu:1}:{})}),(chemin,ligne,url)=>essayer(async()=>{
  const n=chemin.split("/").pop();if(n.endsWith(".ipynb")&&window.ouvrirNotebook)return window.ouvrirNotebook(q.value,chemin);
  fermer();vise=chemin;lien=[url,n];await editer(chemin);allerLigne($("fe"),ligne)}));
 $("fl").before(recherche);let projetCherche="";
 const montrer=(d="")=>essayer(async()=>{if(projetCherche!=q.value){projetCherche=q.value;recherche.vider()}if(!q.value){$("fn").hidden=true;return}dossier=d;await niveau("",$("fl"),0);$("fn").hidden=false;$("fd").textContent="/"+d;garder()});
 window.majArbre=()=>montrer(dossier);
 // édition à la main : le fichier entier, ou un seul bloc découpé par Serena. « Aperçu » enregistre et revient à la coloration
 const saisir=(z,texte)=>{z.value=texte;z.style.cssText="width:100%;box-sizing:border-box;white-space:pre;overflow:auto;font:calc(var(--z,14px)*var(--zi,1)) monospace"};
 const garderSaisie=(chemin,empreinte,texte,plus)=>appel("/ecrire",{chemin,mode:"editer",manuel:1,empreinte,...plus},texte);
 const vueEntiere=()=>{$("fs").hidden=$("fg").hidden=true;$("fg").replaceChildren();$("fe").hidden=false;$("fed").hidden=false;$("fed").textContent=T.fp_editer;$("fdb").textContent=T.fp_blocs};
 $("fed").onclick=()=>essayer(async()=>{const s=$("fs"),{chemin}=ouvert;
  if(s.hidden){const c=await appel("/lire",{chemin});ouvert.texte=c.texte;ouvert.empreinte=c.empreinte;saisir(s,c.texte);s.hidden=false;editeurCode(s,chemin,q.value);s.value=c.texte;$("fe").hidden=true;$("fed").textContent=T.fp_apercu;return}
  if(s.value!=ouvert.texte.replace(/\\r\\n/g,"\\n")){await garderSaisie(chemin,ouvert.empreinte,s.value);dire(T.ia_ecrit+" : "+chemin);await montrer(dossier)}
  await editer(chemin)});
 let vueB={c:0,e:[]},vueDe="";const vue=()=>JSON.stringify(vueB);
 const decouper=async chemin=>{if(chemin!=vueDe){vueDe=chemin;vueB={c:0,e:[]}}const c=await appel("/lire",{chemin,blocs:1,vue:vue()});
  // découpage changé : on relit, sans perdre une saisie en cours sans le demander
  const revoir=change=>essayer(async()=>{if($("fg").querySelector("textarea:not([hidden])")&&!await demander(T.fp_autres_saisies))return;change();await decouper(chemin)});$("fe").hidden=$("fs").hidden=$("fed").hidden=true;$("fg").hidden=false;$("fdb").textContent=T.fp_entier;
  let suivante=1;
  $("fg").replaceChildren(...c.blocs.map((b,i)=>{const debut=suivante;suivante+=b.texte.split("\\n").length-1;const d=document.createElement("div"),titre=document.createElement("b"),pre=document.createElement("pre"),code=document.createElement("code"),z=document.createElement("textarea");
   d.className="carte";d.dataset.num=b.num;titre.textContent=b.num+" · "+b.nom;if(!b.num)d.style.display="none";if(b.niveau){d.style.marginLeft=(b.niveau*20+10)+"px";d.style.borderLeft="2px solid #8888"}const info=document.createElement("small");info.textContent=" · "+(b.type||"other").toUpperCase()+" · "+b.lignes+" l."+(b.lignes>200?" (long)":"");code.innerHTML=b.html;const nums=document.createElement("span");nums.className="nl";nums.setAttribute("aria-hidden","true");nums.textContent=Array.from({length:code.textContent.replace(/\\r?\\n$/,"").split("\\n").length},(_,k)=>debut+k).join("\\n");pre.append(nums,code);pre.className="bn";pre.style.cssText="overflow:auto;font:calc(var(--z,14px)*var(--zi,1)) monospace";code.style.font="inherit";z.dataset.debut=debut;
   z.hidden=true;z.rows=Math.min(20,b.texte.split("\\n").length+1);z.wrap="off";z.spellcheck=false;z.autocapitalize="off";z.setAttribute("autocorrect","off");
   const e=bouton(T.fp_editer,()=>essayer(async()=>{
    if(z.hidden){saisir(z,b.texte);z.hidden=false;editeurCode(z,chemin,q.value);pre.hidden=true;e.textContent=T.fp_apercu;return}
    if(z.value==b.texte){z.hidden=true;pre.hidden=false;e.textContent=T.fp_editer;return}
    if([...$("fg").querySelectorAll("textarea:not([hidden])")].length>1&&!await demander(T.fp_autres_saisies))return;
    await garderSaisie(chemin,c.empreinte,z.value,{bloc:i,vue:vue()});dire(T.ia_ecrit+" : "+chemin);await montrer(dossier);await decouper(chemin)}));
   d.append(titre,info,pre,z,e,bouton(T.fp_fiche,()=>voirFiche(chemin,i,b.nom,vue())),...zoomCarte(d,chemin+"#"+i));
   if(b.nc)d.append(bouton(T.fp_nocode,()=>noCode(b,corps=>appel("/nocode",{chemin},corps),async(code,imports)=>{
    await garderSaisie(chemin,c.empreinte,code,{bloc:i,vue:vue()});
    if(imports.length){const f=await appel("/lire",{chemin}),r=await appel("/nocode",{chemin},JSON.stringify({imports,code:f.texte.replace(/\\r\\n/g,"\\n")}));await garderSaisie(chemin,f.empreinte,r.code,{})}dire(T.ia_ecrit+" : "+chemin);await montrer(dossier);await decouper(chemin)})));
   if($("ia")){const r=bouton(T.fp_regenerer,()=>modifierIA(chemin,{numero:i,nom:b.nom,empreinte:c.empreinte,vue:vue()}));r.className="dep-ia";d.append(r)}
   if(b.etendre)d.append(bouton(T.fp_etendre,()=>revoir(()=>vueB.e.push(b.etendre))));
   for(const [cle,nom] of b.replis)d.append(bouton("⤴ Replier "+nom,()=>revoir(()=>vueB.e=vueB.e.filter(x=>x!=cle))));
   const rang=document.createElement("div");rang.style.cssText="display:flex;flex-wrap:wrap;gap:.3em;align-items:center";rang.append(...d.querySelectorAll(":scope>button"));d.append(rang);
   return d}));
  if(!c.blocs.length)$("fg").textContent=T.fp_vide;
  const barre=document.createElement("div");barre.className="actions";
  barre.append(filtreBlocs($("fg")),bouton(vueB.c?T.fp_decoupage_normal:T.fp_decoupage_compact,()=>revoir(()=>vueB={c:vueB.c?0:1,e:[]})),bouton(T.fp_statistiques,()=>statistiques(chemin,c.blocs)));$("fg").prepend(barre)};
 // statistiques du fichier, comme sur le bureau : blocs, lignes, répartition par type
 const statistiques=window.statistiques=(chemin,blocs,cellules,detail,aller)=>{const d=boite(T.fp_statistiques),el=(n,css,texte)=>{const x=document.createElement(n);x.style.cssText=css;if(texte!==undefined)x.textContent=texte;return x};
  const total=blocs.reduce((n,b)=>n+b.lignes,0),types={};for(const b of blocs){const t=types[b.type||"other"]||={n:0,l:0};t.n++;t.l+=b.lignes}
  const tuiles=el("div","display:grid;grid-template-columns:1fr 1fr;gap:.6em;margin:.8em 0");
  for(const [valeur,nom] of [[blocs.length,cellules?T.fp_nb_cellules:T.fp_stats_blocs],[total+(total>1000?T.fp_eleve:""),T.fp_lignes]]){const t=el("div","border:1px solid #8886;border-radius:.8em;padding:.7em;text-align:center;background:#2a7de11a");
   t.append(el("div","font-size:1.8em;font-weight:bold",valeur),el("small","opacity:.7",nom));tuiles.append(t)}
  d.append(el("p","margin:.4em 0;opacity:.7;overflow-wrap:anywhere",chemin),tuiles);
  for(const [type,t] of Object.entries(types).sort((x,y)=>y[1].l-x[1].l)){const rang=el("div","margin:.6em 0"),tete=el("div","display:flex;justify-content:space-between;gap:.6em"),fond=el("div","height:.55em;border-radius:1em;background:#8883;overflow:hidden;margin-top:.25em");
   tete.append(el("b","min-width:0;overflow-wrap:anywhere",type.toUpperCase()),el("small","opacity:.7;white-space:nowrap",(cellules?T.fp_nb_stats:T.fp_stats).replace("{0}",t.n).replace("{1}",t.l)));
   fond.append(el("div","height:100%;background:#2a7de1;width:"+(total?100*t.l/total:0)+"%"));rang.append(tete,fond);d.append(rang)}
  if(detail)d.append(el("p","margin:.6em 0;opacity:.8",detail));
  if(cellules)blocs.forEach((b,i)=>{const part=total?100*b.lignes/total:0,r=el("div","border-top:1px solid #8883;padding:.45em 0;cursor:pointer"),tete=el("div","display:flex;justify-content:space-between;gap:.6em"),fond=el("div","height:.4em;border-radius:1em;background:#8883;overflow:hidden;margin-top:.25em");
   tete.append(el("span","",T.fp_nb_cellule+" "+(i+1)),el("small","white-space:nowrap",b.lignes+" l. · "+Math.round(part)+" %"));fond.append(el("div","height:100%;background:#2a7de1;width:"+part+"%"));r.append(tete,fond);
   r.tabIndex=0;r.setAttribute("role","button");r.onclick=()=>{d.close();aller?.(i)};r.onkeydown=e=>{if(e.key=="Enter"||e.key==" "){e.preventDefault();r.click()}};d.append(r)});
  d.append(bouton(T.fermer,()=>d.close()));d.showModal()};
 // fiche du fichier ou d'un bloc (celle de Serena) : lire, copier, télécharger
 const lireTexte=(titre,c,fichier)=>{const d=boite(titre),pre=document.createElement("pre");
  d.style.width="min(46em,94vw)";pre.textContent=c.texte;pre.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere;max-height:60vh;overflow:auto;font-size:var(--z,14px)";
  d.append(pre,bouton(T.fp_copier_fiche,async()=>{try{await navigator.clipboard.writeText(c.texte)}catch(e){getSelection().selectAllChildren(pre);if(!document.execCommand("copy"))return dire(T.echec,false)}dire(T.fp_copie)}),
   bouton(T.fp_telecharger,()=>{const a=document.createElement("a");a.href=URL.createObjectURL(new Blob([c.texte],{type:"text/markdown"}));a.download=fichier;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}),
   bouton(T.fermer,()=>d.close()));d.showModal()};
 const voirFiche=(chemin,bloc,nom,v)=>essayer(async()=>{const c=await appel("/lire",{chemin,fiche:1,...(bloc===undefined?{}:{bloc,vue:v||""})});
  lireTexte(T.fp_fiche+" : "+(nom?nom+" — ":"")+chemin,c,chemin.split("/").pop()+(bloc===undefined?"":"_bloc"+(bloc+1))+"_fiche.md")});
 $("ftb").onclick=()=>essayer(async()=>{const projet=q.value,c=await appel("/lire",{tableau:1});
  lireTexte(T.fp_tableau+" : "+projet,c,projet+"_tableau_de_bord.md")});
 $("ffi").onclick=()=>voirFiche(ouvert.chemin);
 if(!$("flv")){const b=bouton(T.fp_livre,()=>livreDocstrings(p=>appel("/lire",{livre:1,...p}),(chemin,ligne,parBloc)=>essayer(async()=>{
   vise=chemin;await editer(chemin);
   if(parBloc){vueDe="";await decouper(chemin);const c=await appel("/lire",{chemin,blocs:1});let fin=0;
    const k=c.blocs.findIndex(x=>(fin+=x.texte.split("\\n").length-1)>=ligne);$("fg").children[k+1]?.scrollIntoView({block:"start"})}
   else{const pre=$("fe"),h=parseFloat(getComputedStyle(pre).lineHeight)||17;pre.scrollTop=(ligne-1)*h;pre.scrollIntoView({block:"start"})}})));
  b.id="flv";$("ftb").after(b)}
 if(!$("fsd")){const b=bouton(T.fp_serena,()=>manuelSerena(p=>appel("/lire",p)));b.id="fsd";$("flv").after(b)}
 if(!$("fms")){const b=bouton(T.fp_manuel,()=>manuelSysteme(p=>appel("/lire",p)));b.id="fms";$("flv").after(b)}
 if(!$("fou")){const menu=creerEl("div",{popover:"auto",id:"foum"});menu.style.cssText="margin:4em auto auto;max-height:75vh;overflow:auto;width:min(22em,92vw);background:Canvas;color:CanvasText;border-radius:.8em";
  for(const [nom,texte,confirmer] of [["arbre",T.fp_outil_arbre],["hub",T.fp_outil_hub],["pycache",T.fp_outil_pycache,1],["bak",T.fp_outil_bak,1]])
   menu.append(bouton(texte,()=>essayer(async()=>{menu.hidePopover();if(confirmer&&!await demander(texte+" ?"))return;
    const r=await appel("/ecrire",{outil:nom});dire(texte+" : "+(r.faits.length?r.faits.length+" ✔":"0"));await montrer(dossier)})));
  const b=bouton(T.fp_outils,()=>menu.showPopover());b.id="fou";$("fsd").after(b,menu)}
 if(!$("fnc")){const b=bouton(T.fp_nocode,()=>essayer(async()=>{const {chemin}=ouvert,c=await appel("/lire",{chemin,blocs:1});
  noCodeFichier(chemin,c.blocs,corps=>appel("/nocode",{chemin},corps),async texte=>{
   await garderSaisie(chemin,c.empreinte,texte,{});dire(T.ia_ecrit+" : "+chemin);await montrer(dossier);await editer(chemin)})}));
  b.id="fnc";$("fdb").after(b)}
 if(!$("fnbk")){const b=bouton(T.fp_nb_ouvrir,()=>{const s=$("fs"),texte=s.hidden?undefined:s.value,{chemin}=ouvert;fermer();window.convertirNotebook(q.value,chemin,texte)});b.id="fnbk";b.hidden=true;$("fdb").after(b)}
 $("fdb").onclick=()=>essayer(async()=>{if($("fg").hidden)await decouper(ouvert.chemin);else await editer(ouvert.chemin)});
 const editer=chemin=>essayer(async()=>{const c=await appel("/lire",{chemin});vueEntiere();$("fe").scrollTo(0,0);
  ouvert={chemin,texte:c.texte};$("fex").hidden=!($("exe")&&chemin.endsWith(".py"));$("fia").hidden=!$("ia");if($("fnbk"))$("fnbk").hidden=!(window.convertirNotebook&&/\\.pyw?$/i.test(chemin));if($("fbc")){$("fbc").hidden=false;$("fbc").dataset.c=chemin}numeroter($("fe"),c.html,$("ft"),chemin);$("fz").hidden=false;lateral(false);$("fz").scrollIntoView();garder()});
  $("fx").onclick=fermer;
 $("fdl").onclick=()=>{const a=document.createElement("a");a.href=lien[0];a.target="_blank";a.rel="noopener";a.click()};
 $("frp").onclick=()=>{$("fr").value="";$("fr").click()};
 $("fcp").onclick=async()=>{const sel=getSelection(),choix=$("fe").contains(sel.anchorNode)?sel.toString():"";
  try{await navigator.clipboard.writeText(choix||ouvert.texte)}catch(e){if(!choix)sel.selectAllChildren($("fe"));if(!document.execCommand("copy"))return dire(T.echec,false)}dire(T.fp_copie)};
 $("fr").onchange=async()=>{const f=$("fr").files[0];if(f&&await demander(T.fp_confirmer+"\\n"+vise+"  <  "+f.name))essayer(async()=>{
  await appel("/ecrire",{chemin:vise,mode:"remplacer"},f);dire(T.fp_remplace+" : "+vise);ouvert=null;$("fz").hidden=true;await montrer(dossier)})};
 const parent=c=>c.split("/").slice(0,-1).join("/"),dedans=(x,c)=>x==c||x.startsWith(c+"/");
 const apres=async(chemin,neuf)=>{        // chemin renommé (neuf) ou supprimé (null) : dossiers ouverts et fichier affiché suivent
  for(const o of [...ouverts])if(dedans(o,chemin)){ouverts.delete(o);if(neuf!==null)ouverts.add(neuf+o.slice(chemin.length))}
  if(ouvert&&dedans(ouvert.chemin,chemin))fermer();
  await montrer(dedans(dossier,chemin)?(neuf===null?parent(chemin):neuf+dossier.slice(chemin.length)):dossier)};
 const renommer=async chemin=>{const ancien=chemin.split("/").pop(),nom=(await demander(T.fp_nouveau_nom,ancien)||"").trim();
  if(nom&&nom!=ancien)essayer(async()=>{const c=await appel("/ecrire",{chemin,mode:"renommer",nom});dire(T.fp_renomme+" : "+ancien+" → "+c.nom);
   await apres(chemin,(parent(chemin)?parent(chemin)+"/":"")+c.nom)})};
 // dossier de destination parcouru niveau par niveau, dossiers vides compris
 const deplacerVers=chemin=>{const projet=q.value,d=boite(T.bac_deplacer+" : "+chemin),titre=document.createElement("p"),liste=document.createElement("div");let vers="";
  const voir=c=>essayer(async()=>{const r=await appel("/fichiers",{chemin:c}),pre=c?c+"/":"";vers=c;titre.textContent=T.bac_dans+" : /"+c;
   liste.replaceChildren(...(c?[bouton("..",()=>voir(parent(c)))]:[]),...r.dossiers.filter(n=>!dedans(pre+n,chemin)).map(n=>bouton(n+"/",()=>voir(pre+n))));
   for(const b of liste.children){b.style.display="block";b.style.width="100%";b.style.textAlign="left"}});
  d.append(titre,liste,bouton(T.bac_valider,()=>{d.close();if(q.value!=projet||vers==parent(chemin))return;
    essayer(async()=>{const c=await appel("/ecrire",{chemin,mode:"deplacer",vers}),neuf=(vers?vers+"/":"")+c.nom;dire(T.bac_deplacer+" : "+chemin+" → "+neuf);await apres(chemin,neuf)})}),
   bouton(T.bac_annuler,()=>d.close()));d.showModal();voir("")};
 const supprimer=async(chemin,estDossier)=>{if(await demander((estDossier?T.fp_confirmer_suppr_dossier:T.fp_confirmer_suppr)+"\\n"+chemin))
  essayer(async()=>{await appel("/ecrire",{chemin,mode:"supprimer"});dire(T.fp_supprime+" : "+chemin);await apres(chemin,null)})};
 const executer=chemin=>essayer(()=>parametres(appel,{projet:q.value,chemin},chemin.split("/").pop(),
  async r=>{window.attendrePage?.(r.id);SerenaVoix.attendre(r.id);sortie(r.id,T.canal_cours+" : "+q.value+" / "+chemin);montrerLog(r.id);await window.suivreCanal()}).catch(x=>{noter(String(x),false);viser(lignes.get(journal.at(-1)))}));
 $("fex").onclick=()=>executer(ouvert.chemin);
 // modifier un fichier par l'IA, dans un pop-up : proposition relue et corrigeable, enregistrée seulement sur confirmation
 const modifierIA=(chemin,bloc)=>{const projet=q.value,d=boite((bloc?T.fp_regenerer+" : "+bloc.nom+" — ":T.fp_ia+" : ")+chemin),champ=(n,p)=>Object.assign(document.createElement(n),p),
   large="width:100%;box-sizing:border-box;font:inherit",consigne=champ("textarea",{rows:4}),resultat=champ("textarea",{rows:16,spellcheck:false,hidden:true}),etat=champ("p",{role:"status"});
  d.style.width="min(46em,94vw)";consigne.style.cssText=large;resultat.style.cssText=large+";font-family:monospace;white-space:pre";etat.style.whiteSpace="pre-wrap";let empreinte="";
  const envoyer=async(url,corps)=>{etat.textContent=T.ia_cours;
   try{const r=await fetch(url,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps}),t=await r.text();
    if(!r.ok||r.status==202){etat.textContent=r.status==403?T.refus:t||T.echec;return null}etat.textContent="";return JSON.parse(t)}catch(e){etat.textContent=T.echec;return null}};
  const generer=bouton(T.ia_generer,async()=>{generer.disabled=true;resultat.hidden=garde.hidden=true;
   const j=await envoyer("/ia",JSON.stringify({projet,chemin,nouveau:false,instruction:consigne.value,...(bloc?{bloc:bloc.numero,empreinte:bloc.empreinte,vue:bloc.vue}:{})}));generer.disabled=false;
   if(j){empreinte=j.empreinte;resultat.value=j.texte;resultat.hidden=garde.hidden=false;editeurCode(resultat,chemin,projet)}});
  const garde=bouton(T.ia_enregistrer,async()=>{if(!await demander(T.ia_enregistrer+" : "+chemin+" ?"))return;garde.disabled=true;
   const j=await envoyer("/ecrire?"+new URLSearchParams({projet,chemin,mode:"editer",empreinte,...avecCaches(),...(bloc?{manuel:1,bloc:bloc.numero}:{})}),resultat.value);garde.disabled=false;
   if(!j)return;d.close();dire(T.ia_ecrit+" : "+chemin);if(q.value==projet){if(ouvert&&ouvert.chemin==chemin)await(bloc?decouper(chemin):editer(chemin));await montrer(dossier)}});
  garde.hidden=true;generer.className="dep-ia";
  d.append(champ("label",{textContent:T.fp_ia_consigne}),consigne,boutonDictee(consigne),generer,etat,resultat,garde,bouton(T.fermer,()=>d.close()));d.showModal();consigne.focus()};
 $("fia").onclick=()=>modifierIA(ouvert.chemin);
 $("frn").onclick=()=>renommer(vise);$("fsu").onclick=()=>supprimer(vise);
 $("fb").onclick=()=>{$("fi").value="";$("fi").click()};
 // fichier vide créé dans le dossier ouvert : un import sans contenu, donc jamais d'écrasement (« nom (2) »)
 if(!$("fnf")){const b=bouton(T.fp_nouveau_fichier,()=>essayer(async()=>{const projet=q.value,dans=dossier,n=(await demander(T.fp_nom_fichier,"")||"").trim();if(!n||!projet)return;
  const c=await appel("/ecrire",{chemin:dans?dans+"/"+n:n,mode:"importer"},"");if(q.value!=projet)return;await montrer(dans);dire(T.fp_cree+" : "+(dans?dans+"/":"")+c.nom);vise=dans?dans+"/"+c.nom:c.nom;await editer(vise)}));
  b.id="fnf";$("fb").after(b)}
 // dossier créé dans le dossier ouvert
 if(!$("fnd")){const b=bouton(T.bac_dossier,()=>essayer(async()=>{const projet=q.value,dans=dossier,n=(await demander(T.bac_dossier,"")||"").trim();if(!n||!projet)return;
  const chemin=dans?dans+"/"+n:n;await appel("/ecrire",{chemin,mode:"dossier"});if(q.value!=projet)return;await montrer(dans);dire(T.bac_dossier+" : "+chemin)}));
  b.id="fnd";$("fnf").after(b)}
 $("fi").onchange=()=>essayer(async()=>{const noms=[];
  try{for(const f of [...$("fi").files]){const ext=await extension(f.name);if(ext===null)continue;const c=await appel("/ecrire",{chemin:joindre(f.name),mode:"importer",ext},f);noms.push(c.nom)}}
  finally{await montrer(dossier)}dire(T.fp_importe+" : "+noms.join(", "))});
 // un projet (.zip) extrait dans le dossier ouvert, jamais par-dessus : « nom (2) »
 if(!$("fbz")){const b=bouton(T.fp_importer_zip_ici,()=>{const i=document.createElement("input");i.type="file";i.accept=".zip";
  i.onchange=()=>essayer(async()=>{const f=i.files[0],projet=q.value,dans=dossier;if(!f)return;const w=attente(f.name);
   try{const r=await fetch("/installer?"+new URLSearchParams({projet,dans,nom:f.name.replace(/\\.zip$/i,"")}),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:f});
    if(!r.ok)return dire(await r.text()||T.echec,false);const d=await r.json();dire(T.fp_importe+" : "+(dans?dans+"/":"")+d.nom);if(q.value==projet)await montrer(dossier)}finally{w.fin()}});i.click()});
  b.id="fbz";$("fb").after(b)}
 const publiable=()=>{$("fu").hidden=!q.selectedOptions[0]?.dataset.git;const t=q.selectedOptions[0]?.dataset.t||"";$("sb").dataset.t=t;$("fp").dataset.t=t};publiable();
 $("fu").onclick=async()=>{const projet=q.value,titre=projet+" — "+$("fu").textContent+" : ";let w;$("fu").disabled=q.disabled=true;
  try{const {plan}=await appel("/fichiers",{chemin:"",plan:1});
   // rien à valider : on pousse quand même (commit resté local, hors ligne par exemple)
   if(plan.nouveaux.length+plan.modifies.length+plan.supprimes.length&&!await valider($("fur"),plan)){$("fu").disabled=q.disabled=false;return}
   w=attente(titre);
   const r=await fetch("/git?action=commit&projet="+encodeURIComponent(projet),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:T.fp_maj_message});
   const t=await r.text();if(r.status==202)consigner(titre+T.hors_ligne+"\\n"+t);else noter(titre+(r.status==403?T.refus:(r.ok?T.git_ok:T.echec)+"\\n"+t),r.ok,r.ok?5000:12000);if(r.ok)await montrer(dossier)
  }catch(e){noter(titre+(typeof e=="string"?e:T.echec),false,12000)}w?.fin();$("fu").disabled=q.disabled=false};
 q.onchange=()=>{$("fur").textContent="";fermer();ouverts.clear();publiable();if($("fbz"))$("fbz").hidden=["@serena","@modeles"].includes(q.value);montrer();choisi()};
 // boutons de l'onglet « Fichiers du projet » : la Serena qui tourne, ouverte dans « Fichiers du projet »
 for(const [bouton_,cle,nom] of [["so","@serena","serena_installee"],["smo","@modeles","modeles_dossier"]])if($(bouton_))$(bouton_).onclick=()=>{const a=$("cp_admin");if(a&&!a.value){noter(T.serena_admin_requis,false,8000);viser(a,a);return}
  if(![...q.options].some(o=>o.value==cle))q.add(new Option(T[nom],cle));
  q.value=cle;dossier="";onglet(cartes.indexOf($("fp")));q.onchange();lateral(true)};
 // ouvrir comme projet un dossier quelconque du serveur (code administrateur)
 if($("pjd")){const zone=$("pja"),parcourirFs=arbreServeur(async chemin=>{
   if(!await demander($("pjd").textContent+" : "+chemin+" ?"))return;const w=attente(chemin);
   try{const r=await fetch("/gestion?action=ouvrir_dossier",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent($("cp_admin")?$("cp_admin").value.trim():"")},body:JSON.stringify({chemin})});
    if(!r.ok)throw r.status==403?T.refus:await r.text()||T.echec;location.reload()}catch(e){noter(String(e),false)}finally{w.fin()}},{avecFichiers:false});
  $("pjd").onclick=async()=>{const a=$("cp_admin");if(a&&!a.value){noter(T.sys_admin,false,8000);viser(a,a);return}
   try{zone.replaceChildren(await parcourirFs())}catch(e){noter(String(e),false)}}}
 // ouvrir ou supprimer le projet du sélecteur
 let connus=[];const courant=()=>connus.find(p=>p.cle==q.value);
 function choisi(){if(!$("pj"))return;const p=courant();$("pj").hidden=!p;if(p){$("pje").hidden=!p.actif;$("pjg").hidden=p.actif}}
 if($("pj")){const t=$("pj").dataset;
  const agir=async(action,donnees)=>{try{const r=await fetch("/gestion?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent($("cp_admin")?$("cp_admin").value.trim():"")},body:JSON.stringify(donnees||{})});
    if(!r.ok)throw await r.text()||T.echec;return await r.json()}catch(e){noter(String(e),false)}};
  $("pjo").onclick=async()=>{const p=courant();if(p&&await agir("ouvrir",{chemin:p.chemin}))location.reload()};
  $("pjs").onclick=async()=>{const p=courant();if(!p)return;const nom=await demander(t.confirmer+" "+p.nom,"",p.nom);if(nom!==null&&await agir("supprimer",{chemin:p.chemin,nom}))location.reload()};
  agir("etat").then(d=>{if(d){connus=d.projets;choisi()}})}
 fpEtat={lire:()=>({projet:q.value,dossier,ouverts:[...ouverts],fichier:ouvert&&ouvert.chemin,lien}),
  restaurer:async e=>{if(e&&[...q.options].some(o=>o.value==e.projet)){q.value=e.projet;publiable();dossier=e.dossier||"";ouverts.clear();(e.ouverts||[]).forEach(o=>ouverts.add(o))}
   choisi();await montrer(dossier);if(e&&e.fichier&&q.value==e.projet){vise=e.fichier;lien=e.lien;await editer(e.fichier)}}};
 $("c").addEventListener("change",()=>{if(!ouvert)montrer(dossier)})}
if($("lgs"))$("lgs").onchange=async()=>{const s=$("lgs");s.disabled=true;
 try{const r=await fetch("/langue?code="+encodeURIComponent(s.value),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
  if(r.ok){location.reload();return}noter(r.status==403?T.refus:await r.text()||T.echec,false)}catch(e){noter(T.echec,false)}s.disabled=false};
if($("pr")){const champs=["prenom","nom","profession","raison","biographie"],options=["publier","ia"];
 const envoyer=async(action,corps)=>{if($("c").value.trim().length!=$("c").maxLength)return null;
  try{const r=await fetch("/profil?action="+action,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
   if(!r.ok){noter(r.status==403?T.refus:await r.text()||T.echec,false);return null}return await r.json()}catch(e){noter(T.echec,false);return null}};
 const montrerProfil=(p,textes=true)=>{if(!p)return false;if(textes){for(const c of champs)$("pr_"+c).value=p[c];for(const o of options)$("pr_"+o).checked=p[o]}
  const i=$("pri");i.hidden=!p.photo;if(p.photo)i.src=p.photo;$("pre").disabled=false;return true};
 const entete=p=>qui({prenom:p.prenom,nom:[p.prenom,p.nom].filter(Boolean).join(" "),compte:$("qui").dataset.compte,profession:p.profession,photo:p.photo});
 // chargé à la première ouverture seulement : une saisie en cours n'est jamais écrasée
 let charge=false;const charger=async()=>{if(!charge&&!$("pr").hidden)charge=montrerProfil(await envoyer("lire"))};
 new MutationObserver(charger).observe($("pr"),{attributes:true,attributeFilter:["hidden"]});$("c").addEventListener("change",charger);$("pr").addEventListener("pointerenter",charger);
 const fini=(p,textes)=>{if(!montrerProfil(p,textes))return;entete(p);noter(T.profil_ok)};
 $("pre").onclick=async()=>fini(await envoyer("enregistrer",JSON.stringify(Object.fromEntries([...champs.map(c=>[c,$("pr_"+c).value]),...options.map(o=>[o,$("pr_"+o).checked])]))));
 $("prr").onclick=async()=>fini(await envoyer("retirer_photo"),false);
 $("prp").onclick=()=>{$("prf").value="";$("prf").click()};
 // photo réduite à 1024 px avant l'envoi : celles d'un téléphone dépassent souvent la limite
 $("prf").onchange=async()=>{const f=$("prf").files[0];if(!f)return;
  try{const m=await createImageBitmap(f),k=Math.min(1,1024/Math.max(m.width,m.height)),t=document.createElement("canvas");t.width=m.width*k;t.height=m.height*k;
   const x=t.getContext("2d");x.fillStyle="#fff";x.fillRect(0,0,t.width,t.height);x.drawImage(m,0,0,t.width,t.height);
   fini(await envoyer("photo",await new Promise(ok=>t.toBlob(ok,"image/jpeg",.9))),false)}catch(e){noter(T.profil_refus,false)}};
 charger()}
if($("exe")){let minuteur=0,dernier="";
 const tournent=new Map();      // spinner tant qu'un script tourne : une attente par exécution en cours
 const spinner=liste=>{executions=liste;const cours=liste.filter(e=>e.etat=="cours");
  for(const e of cours)if(!tournent.has(e.id)){const w=attente(T.canal_cours+" : "+e.projet+" / "+e.script);w.executer();tournent.set(e.id,w)}
  for(const[id,w]of tournent)if(!cours.some(e=>e.id==id)){w.fin();tournent.delete(id)}};
 const titre=e=>T["canal_"+e.etat]+" : "+e.projet+" / "+e.script+" ("+e.debut+(e.code?", code "+e.code:"")+")";
 const versLog=e=>sortie(e.id,titre(e)+(e.journal?"\\n"+e.journal:""),!["echec","arrete"].includes(e.etat),e.fichiers);
 const suivre=async(action="liste",id="")=>{clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;let encours=false;
  try{const r=await fetch("/canal?"+new URLSearchParams({action,id}),{method:"POST",headers:{"X-Code":$("c").value.trim()}});
   if(!r.ok)return spinner([]);const d=await r.json(),brut=JSON.stringify(d);encours=d.executions.some(e=>e.etat=="cours"||e.ressources)||(d.voix||[]).some(e=>e.etat=="cours");spinner(d.executions);SerenaVoix.entendre([...d.executions,...(d.voix||[])]);
   if(brut!=dernier){dernier=brut;for(const e of d.executions)if(journal.some(x=>x.id==e.id))versLog(e);afficher(d.executions)}
   for(const e of d.executions)questionner(e,suivre)}
  catch(e){encours=true}
  if(encours)minuteur=setTimeout(suivre,2000)};
 const el=(nom,texte)=>{const x=document.createElement(nom);if(texte!==undefined)x.textContent=texte;return x};
 const action=(c,texte,f)=>{const b=el("button",texte);b.type="button";b.onclick=f;c.append(b)};
 const skill=(c,e)=>{const i=new Image();i.src="/icone.png";i.alt="";i.style.cssText="width:2.6em;float:right";c.prepend(i);
  if(e.pause)c.append(el("p",""+T.canal_en_pause));
  for(const s of e.etapes)c.append(el("div",({cours:"…",fait:"✓",pause:"‖",echec:"✕"}[s.etat]||"•")+" "+s.nom+(s.port?" — :"+s.port+(s.ouvert?" ●":" ○"):"")));
  const r=e.ressources;if(r){c.append(el("p","CPU "+r.cpu+" % · "+(r.memoire/1048576).toFixed(0)+" Mo"+(r.ports.length?" · ports "+r.ports.join(", "):"")));
   c.append(el("small",r.processus.map(p=>p[1]+" ("+p[0]+")").join(", ")));if(e.etat!="cours")c.append(el("p",""+T.canal_actif))}
  action(c,T.canal_journal,()=>{versLog(e);montrerLog(e.id)});      // la sortie s'affiche dans le Log, pas dans la carte
  if(r){action(c,e.pause?T.canal_reprendre:T.canal_pause,()=>suivre(e.pause?"reprendre":"pause",e.id));action(c,T.canal_arreter,()=>suivre("terminer",e.id));action(c,T.canal_tuer,()=>suivre("arreter",e.id))}
  action(c,T.canal_nettoyer,()=>{demander(T.canal_confirmer).then(oui=>{if(oui)suivre("supprimer",e.id)})});return c};
 const gardees=new Map(),choisies=new Set();
 const barre=el("div"),tout=el("input"),etiquette=el("label"),effacer=el("button");
 tout.type="checkbox";tout.style.cssText="display:inline;width:auto;margin-right:.6em";etiquette.append(tout,T.canal_tout);
 effacer.type="button";effacer.id="exs";barre.append(etiquette,effacer);barre.hidden=true;$("exel").before(barre);
 const compter=()=>{const n=choisies.size;effacer.disabled=!n;effacer.textContent=T.canal_suppr_selection+(n?" ("+n+")":"");
  tout.checked=!!n&&n==gardees.size;tout.indeterminate=!!n&&n<gardees.size};
 tout.onchange=()=>{for(const[id,g]of gardees){g.coche.checked=tout.checked;tout.checked?choisies.add(id):choisies.delete(id)}compter()};
 // tout coché : on supprime aussi les exécutions plus anciennes que la liste affichée
 effacer.onclick=async()=>{const complet=choisies.size==gardees.size,ids=complet?"*":[...choisies].join(",");
  if(await demander(complet?T.canal_confirmer_tout:T.canal_confirmer_selection.replace("{0}",choisies.size))){choisies.clear();await suivre("supprimer_plusieurs",ids);
   for(const g of gardees.values())g.coche.checked=false;compter()}};
 const afficher=liste=>{const zone=$("exel");
  ouvrirPage(liste);
  for(const[id,g]of gardees)if(!liste.some(e=>e.id==id)){g.noeud.remove();gardees.delete(id);choisies.delete(id)}
  barre.hidden=!liste.length;
  if(!liste.length){compter();return zone.textContent=T.canal_vide}
  if(!gardees.size)zone.textContent="";
  let avant=zone.firstChild;
  for(const e of liste){let g=gardees.get(e.id);if(!g){g={noeud:el("div"),corps:el("div"),media:el("div"),vus:""};g.noeud.className="carte";
    g.coche=el("input");g.coche.type="checkbox";g.coche.style.cssText="display:inline;width:auto";g.coche.setAttribute("aria-label",e.projet+" / "+e.script);
    g.coche.onchange=()=>{g.coche.checked?choisies.add(e.id):choisies.delete(e.id);compter()};g.noeud.append(g.coche,g.corps,g.media);gardees.set(e.id,g)}
   g.corps.replaceChildren(...carte(e).childNodes);const vus=JSON.stringify(e.fichiers);if(vus!=g.vus){g.vus=vus;g.media.replaceChildren(retours(e.fichiers))}
   if(g.noeud==avant)avant=avant.nextSibling;else zone.insertBefore(g.noeud,avant)}
  compter()};
 const attendues=()=>{try{return JSON.parse(sessionStorage.getItem("pages"))||[]}catch(x){return[]}},noterPages=l=>{try{sessionStorage.setItem("pages",JSON.stringify(l.slice(-50)))}catch(x){}};
 window.attendrePage=id=>noterPages([...attendues(),id]);
 const ouvrirPage=liste=>{for(const e of liste){if(e.etat=="cours"||!attendues().includes(e.id))continue;noterPages(attendues().filter(i=>i!=e.id));
   const f=(e.fichiers||[]).find(x=>x[0].endsWith(".page.html"));if(f){garder();return location.assign(f[2]+"&page=1")}
   if(!document.querySelector("dialog.saisie[open]"))montrerLog(e.id)}};
 const carte=e=>{const c=el("div");
  c.append(el("b",titre(e)));
  if(e.demande)action(c,T.canal_repondre,()=>questionner(e,suivre,true));
  if(e.skill)return skill(c,e);
  const v=el("button",T.canal_journal);v.type="button";v.onclick=()=>{versLog(e);onglet(cartes.findIndex(x=>x.id=="lg"))};c.append(v);
  const b=el("button",e.etat=="cours"?T.canal_arreter:T.canal_supprimer);b.type="button";
  b.onclick=()=>{if(e.etat=="cours")suivre("arreter",e.id);else demander(T.canal_confirmer).then(oui=>{if(oui)suivre("supprimer",e.id)})};c.append(b);return c};
 window.suivreCanal=()=>{dernier="";return suivre()};
 new MutationObserver(()=>{if(!$("exe").hidden)suivre()}).observe($("exe"),{attributes:true,attributeFilter:["hidden"]});
 $("c").addEventListener("change",()=>suivre());suivre()}
if($("inv")){
 let tour=0;
 const demander=async q=>{const r=await fetch("/inventaire?"+new URLSearchParams(q),{method:"POST",headers:{"X-Code":$("c").value.trim()}});if(!r.ok)throw await r.text()||T.echec;return r.json()};
 const ligne=(balise,texte)=>{const e=document.createElement(balise);e.textContent=texte;return e};
 const copierListe=(cle,l)=>bouton(T.inv_copier+" : "+T["inv_"+cle],async()=>{const r=await fetch(l.url).catch(()=>null);
  const ok=r&&r.ok&&await copier(T["inv_"+cle]+" ("+l.total+", "+l.date+") :\\n"+await r.text());noter(ok?T.fp_copie:T.echec,!!ok)});
 const listes=d=>{$("invf").replaceChildren(...Object.entries(d.listes).flatMap(([cle,l])=>[carte({nom:l.nom,url:l.url,taille:l.taille,detail:T["inv_"+cle]+" : "+l.total+" · "+l.date}),copierListe(cle,l)]),
   ...Object.entries(d.erreurs||{}).map(([cle,m])=>ligne("p",""+T["inv_"+cle]+" : "+m)))};
 let categorie="commandes";
 const GENRE_INV={commandes:["CMD","#2a7de1"],modules:["PY","#1e8e5a"],paquets:["RPM","#c0392b"]};
 // une ligne de résultat : « nom<tab>détails » ; le nom exact est coché
 const resultat=(cle,texte,voulu)=>{const [nom,...reste]=texte.split("\\t"),e=ligne("div",""),v=ligne("span",GENRE_INV[cle][0]),n=ligne("span",""),min=nom.toLowerCase();e.className="dl res";v.className="vg";v.style.background=GENRE_INV[cle][1];n.className="dn";
  const detail=cle=="modules"?({natif:T.inv_natif,"installé":T.inv_installe}[reste[0]]||""):reste.join(" · ");n.append(ligne("b",nom));if(detail)n.append(ligne("small",detail));e.append(v,n);
  if(min==voulu||cle=="paquets"&&min.slice(0,min.lastIndexOf("."))==voulu){const ok=ligne("span","✓");ok.className="fl";ok.style.background="#1e8e5a";e.append(ok)}return e};
 const chercher=async()=>{const q=$("invq").value.trim(),cle=categorie,n=++tour;if(!q)return $("invr").replaceChildren();
  try{const d=await demander({action:"chercher",q,liste:cle});if(n!=tour)return;const r=d.resultats[cle],voulu=cle=="modules"?q.toLowerCase().split(".")[0]:q.toLowerCase();
   const h=ligne("p",r?(r.present?""+T.inv_present:""+T.inv_absent):T.inv_non_genere);h.className="bilan";$("invr").replaceChildren(h,...(r?r.resultats.map(x=>resultat(cle,x,voulu)):[]))}
  catch(e){noter(String(e),false)}};
 for(const b of $("invc").children)b.onclick=()=>{categorie=b.dataset.c;for(const x of $("invc").children)x.setAttribute("aria-pressed",x==b);chercher()};
 let delai;$("invq").oninput=()=>{clearTimeout(delai);delai=setTimeout(chercher,300)};
 $("invg").onclick=async()=>{$("invg").disabled=true;try{listes(await demander({action:"generer",projet:$("fq")?.value||""}));chercher()}catch(e){noter(String(e),false)}$("invg").disabled=false};
 const charger=async()=>{if($("c").value.trim().length==$("c").maxLength)try{listes(await demander({action:"liste"}))}catch(e){noter(String(e),false)}};
 new MutationObserver(()=>{if(!$("inv").hidden)charger()}).observe($("inv"),{attributes:true,attributeFilter:["hidden"]})}
if($("bc")){
 // pop-up des compétences : le choix du projet y reflète celui de l'arborescence
 const pop=$("bd"),choixProjet=pop.querySelector(":scope>select");
 $("bo").onclick=()=>{choixProjet.replaceChildren(...[...$("fq").options].filter(o=>!o.value.startsWith("@")).map(o=>o.cloneNode(true)));choixProjet.value=$("fq").value;pop.show();charger()};
 $("bx").onclick=()=>pop.close();
 const gx=creerEl("button",{type:"button",id:"bgx",textContent:"⋯"});gx.setAttribute("aria-label",T.bac_gestion);gx.setAttribute("aria-pressed","false");pop.prepend(gx);
 gx.onclick=()=>{const oui=pop.classList.toggle("gestion");gx.setAttribute("aria-pressed",oui);const d=pop.querySelector("#bl>details");if(d)d.open=oui};
 // toucher hors du pop-up le ferme (sans actionner ce qui est derrière) ; les fenêtres ouvertes depuis lui n'en font pas partie
 addEventListener("click",e=>{if(e.isTrusted&&pop.open&&!e.target.closest("dialog,#bo")){e.preventDefault();e.stopPropagation();pop.close()}},true);
 pop.addEventListener("close",()=>pop.classList.remove("gestion"));
 choixProjet.onchange=()=>{$("fq").value=choixProjet.value;$("fq").dispatchEvent(new Event("change",{bubbles:true}))};
 const appel=async(route,q,corps)=>{const r=await fetch(route+"?"+new URLSearchParams(q),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
  if(!r.ok)throw await r.text()||T.echec;return r.json()};
 const essayer=async f=>{try{await f()}catch(e){noter(String(e),false)}};
 const bouton=(texte,action)=>{const b=document.createElement("button");b.type="button";b.textContent=texte;b.onclick=action;return b};
 const ouvertsBac=new Set(),base=n=>n.split("/").pop(),parentBac=n=>n.split("/").slice(0,-1).join("/");
 const agir=q=>essayer(async()=>maj(await appel("/competences",q)));
 const nouveauDossier=async dans=>{const n=(await demander(T.bac_dossier,"")||"").trim();if(!n)return;if(dans)ouvertsBac.add(dans);agir({action:"creer_dossier",nom:(dans?dans+"/":"")+n})};
 // destination choisie dans la liste exacte des dossiers, nom modifiable
 const deplacement=(boite,nom,dossiers)=>{boite.querySelector(":scope>.dep")?.remove();const f=document.createElement("div"),s=document.createElement("select"),i=document.createElement("input");f.className="dep";
  for(const x of [...(nom.endsWith(".py")?[]:[""]),...dossiers].filter(x=>x!=nom&&!x.startsWith(nom+"/"))){const o=new Option(x||T.bac_racine,x);s.add(o)}
  s.value=parentBac(nom);i.value=base(nom);s.setAttribute("aria-label",T.bac_dans);i.setAttribute("aria-label",T.bac_nom);
  f.append(s,i,bouton(T.bac_valider,()=>{const vers=(s.value?s.value+"/":"")+i.value.trim();if(vers==nom)return f.remove();if(s.value)ouvertsBac.add(s.value);agir({action:"deplacer",nom,vers})}),bouton(T.bac_annuler,()=>f.remove()));boite.append(f)};
 const retirer=nom=>bouton(T.fp_supprimer,async()=>{if(await demander(T.bac_confirmer+"\\n"+nom))agir({action:"supprimer",nom})});
 const court=n=>base(n).replace(/\\.py$/,"");
 const lancer=nom=>{const projet=$("fq").value;if(!projet)return noter(T.bac_sans_projet,false);
  essayer(()=>parametres(appel,{projet,competence:nom},court(nom),async r=>{$("bd").close();window.attendrePage?.(r.id);SerenaVoix.attendre(r.id);sortie(r.id,T.canal_cours+" : "+projet+" / "+nom);montrerLog(r.id);await window.suivreCanal()}).catch(x=>{noter(String(x),false);viser(lignes.get(journal.at(-1)))}))};
 const montrerTexte=(titre,texte)=>{const p=document.createElement("dialog"),h=document.createElement("h3"),t=document.createElement("p");p.className="pop";h.textContent=titre;t.textContent=texte;p.append(h,t,bouton(T.fermer,()=>p.close()));p.onclose=()=>p.remove();document.body.append(p);integrer(p)};
 const logoDe=(nom,d)=>{const i=new Image();i.src=d.fiches[nom]?.logo||"/icone.png";i.alt="";return i};
 // image réduite dans le navigateur : une photo du téléphone convient telle quelle
 const reduire=async f=>{const b=await createImageBitmap(f),c=document.createElement("canvas"),k=Math.min(1,200/Math.max(b.width,b.height));c.width=c.height=Math.round(Math.max(b.width,b.height)*k);
  c.getContext("2d").drawImage(b,(c.width-b.width*k)/2,(c.height-b.height*k)/2,b.width*k,b.height*k);return new Promise(ok=>c.toBlob(ok,"image/png"))};
 const importer=(nom,action,accept,preparer)=>{const i=document.createElement("input");i.type="file";i.accept=accept;i.onchange=()=>essayer(async()=>maj(await appel("/competences",{action,nom},await preparer(i.files[0]))));i.click()};
 const fiche=(nom,d)=>{const c=document.createElement("div"),t=document.createElement("b"),f=d.fiches[nom]||{},vide=action=>essayer(async()=>maj(await appel("/competences",{action,nom},"")));c.className="carte";t.textContent=court(nom);
  c.append(logoDe(nom,d),t,bouton(T.bac_logo,()=>importer(nom,"logo","image/*",reduire)),bouton(T.bac_texte,()=>importer(nom,"info",".txt,text/plain",x=>x.text())));
  if(f.logo)c.append(bouton(T.bac_sans_logo,()=>vide("logo")));if(f.info)c.append(bouton(T.bac_sans_texte,()=>vide("info")));
  if(nom[0]=="@"){const [projet,...reste]=nom.slice(1).split("/");c.append(bouton(T.bac_copier,()=>prendre(projet,reste.join("/"))))}
  c.append(versProjet(nom));
  if(nom[0]!="@")c.append(bouton(T.bac_deplacer,()=>deplacement(c,nom,d.dossiers)),retirer(nom));return c};
 const application=(nom,d)=>{const c=document.createElement("div"),go=bouton("",()=>lancer(nom)),t=document.createElement("span"),o=document.createElement("div"),n=court(nom),info=d.fiches[nom]?.info;
  c.className="app";go.className="logo";go.title=T.canal_executer;go.setAttribute("aria-label",T.canal_executer+" : "+n);go.append(logoDe(nom,d));t.className="nom";t.textContent=n.slice(0,150);
  const plus=bouton("⋯",()=>montrerTexte(T.bac_nom_complet,n));plus.className="plus";plus.title=T.bac_nom_complet;plus.hidden=true;o.append(plus);
  if(info){const b=bouton(".TXT",()=>montrerTexte(n,info));b.title=T.bac_info;o.append(b)}
  const envoi=bouton(T.bac_envoyer,()=>envoyerProjet(nom));envoi.className="envoi";envoi.title=T.bac_envoyer;envoi.setAttribute("aria-label",T.bac_envoyer+" : "+n);o.append(envoi);
  c.append(go,t,o);return c};
 let page=0,config=false,vue="",filtre="";
 const norme=t=>t.normalize("NFD").replace(/\\p{M}/gu,"").toLowerCase(),trouve=t=>norme(t).includes(norme(filtre.trim()));
 const trouvees=(liste,boite)=>liste.filter(x=>trouve((boite?x.slice(boite.length+1):x).replace(/\\.py$/,"")));
 // champ de recherche : seul le résultat est redessiné, la saisie garde le curseur
 const recherche=(libelle,rendre)=>{const i=document.createElement("input"),z=document.createElement("div");i.type="search";i.value=filtre;i.placeholder=libelle;i.setAttribute("aria-label",libelle);i.style.cssText="width:100%;box-sizing:border-box;margin:.4em 0";
  const voir=()=>{const r=rendre();z.replaceChildren(...(r.length?r:[T.bac_aucun]))};i.oninput=()=>{filtre=i.value;page=0;voir()};voir();return [i,z]};
 const grille=(d,liste)=>{const g=document.createElement("div"),nav=document.createElement("div"),cols=colonnes(d.competences.map(court)),par=cols>1?cols*cols:8,pages=Math.max(1,Math.ceil(liste.length/par));
  page=Math.min(page,pages-1);g.className="apps";g.style.setProperty("--c",cols);g.append(...liste.slice(page*par,(page+1)*par).map(x=>application(x,d)));
  if(pages>1){const a=bouton("‹",()=>{page--;montrer(d)}),b=bouton("›",()=>{page++;montrer(d)});a.disabled=!page;b.disabled=page==pages-1;a.title=T.bac_prec;b.title=T.bac_suiv;nav.append(a," "+(page+1)+" / "+pages+" ",b)}
  // « ⋯ » seulement si le nom ne tient pas
  requestAnimationFrame(()=>{for(const c of g.children){const t=c.querySelector(".nom");c.querySelector(".plus").hidden=!(t.scrollHeight>t.clientHeight+1||court(liste[page*par+[...g.children].indexOf(c)]).length>150)}});
  return liste.length?[g,nav]:[]};
 const branche=(dans,d)=>[...d.dossiers.filter(x=>parentBac(x)==dans).map(x=>{const p=document.createElement("details"),s=document.createElement("summary");p.className="carte";s.textContent=""+base(x);p.open=ouvertsBac.has(x);
   p.ontoggle=()=>p.open?ouvertsBac.add(x):ouvertsBac.delete(x);
   p.append(s,bouton(T.bac_ici,()=>{ouvertsBac.add(x);choisirFichiers(x)}),bouton(T.bac_dossier,()=>nouveauDossier(x)),versProjet(x),bouton(T.bac_deplacer,()=>deplacement(p,x,d.dossiers)),retirer(x),...branche(x,d));return p}),
  ...d.competences.filter(x=>parentBac(x)==dans).map(x=>fiche(x,d))];
 // accueil : une carte par dossier racine (2 colonnes jusqu'à 4 cartes, 3 au-delà), la page défile
 const cartesBoites=d=>{const g=document.createElement("div");g.className="apps";g.style.setProperty("--c",d.boites.length>4?3:2);
  for(const x of d.boites){const c=bouton("",()=>agir({action:"boite",nom:x})),i=document.createElement("span"),t=document.createElement("span"),k=document.createElement("small");
   c.className="app tuile";i.className="dossier";i.textContent=x[0]=="@"?"▤":"▣";t.className="nom";t.textContent=x;k.textContent=d.comptes[x];c.append(i,t,k);g.append(c)}
  return g};
 const nouvelleBoite=async()=>{const n=(await demander(T.bac_nouvelle_boite,"")||"").trim();if(!n||n.includes("/"))return;
  essayer(async()=>{await appel("/competences",{action:"creer_dossier",nom:n});maj(await appel("/competences",{action:"boite",nom:n}))})};
 // gestion de la boîte repliée par défaut, comme les cartes Git ; reste ouverte d'un rafraîchissement à l'autre
 let gestionOuverte=false;
 const montrer=d=>{boite=d.boite;if(vue!=boite){vue=boite;page=0;filtre=""}const tete=document.createElement("details"),titre=document.createElement("summary"),duProjet=boite[0]=="@",regler=bouton((config?T.bac_fini:T.bac_config),()=>{config=!config;montrer(d)});
  $("ba").hidden=!boite||duProjet||!config;
  tete.className="carte";titre.textContent=T.bac_gestion;tete.append(titre);tete.open=gestionOuverte;tete.ontoggle=()=>gestionOuverte=tete.open;
  if(!boite){tete.append(bouton("＋ "+T.bac_nouvelle_boite,nouvelleBoite),bouton(T.bac_lier,()=>{const q=$("fq");if(!q?.value)return noter(T.bac_sans_projet,false);agir({action:"lier",nom:q.value})}));
   $("bl").replaceChildren(tete,...recherche(T.bac_chercher_boite,()=>{const boites=d.boites.filter(trouve),libres=trouvees(d.competences,"");
    return [...(boites.length?[cartesBoites({...d,boites})]:[]),...(libres.length?[Object.assign(document.createElement("h3"),{textContent:T.bac_a_ranger}),...libres.map(x=>fiche(x,d))]:[])]}));return}
  tete.append(bouton("‹ "+T.bac_cartes,()=>agir({action:"boite",nom:""})),regler,...(duProjet?[]:[bouton("↓ "+T.bac_importer,()=>{const q=$("fq");if(!q?.value)return noter(T.bac_sans_projet,false);prendre(q.value,"")})]));
  if(d.lies.includes(boite))tete.append(bouton("✕ "+T.bac_delier,()=>agir({action:"delier",nom:boite})));
  if(config&&!duProjet)tete.append(bouton(T.bac_dossier,()=>nouveauDossier(boite)),versProjet(boite),bouton(T.bac_deplacer,()=>deplacement(tete,boite,d.dossiers)),retirer(boite));
  $("bl").replaceChildren(tete,Object.assign(document.createElement("h3"),{textContent:boite}),
   ...(!d.competences.length&&!d.dossiers.some(x=>x.startsWith(boite+"/"))?[T.bac_vide]:recherche(T.bac_chercher,()=>{const liste=trouvees(d.competences,boite);
    return !config?grille(d,liste):!duProjet&&!filtre.trim()?branche(boite,d):liste.map(x=>fiche(x,d))})))};
 const maj=d=>{montrer(d);window.majArbre?.()};
 const charger=()=>{if($("c").value.trim().length==$("c").maxLength)essayer(async()=>montrer(await appel("/competences",{action:"liste"})))};
 let ajoutDans="";const choisirFichiers=dossier=>{ajoutDans=dossier;$("bi").value="";$("bi").click()};
 let boite="";
 $("ba").onclick=()=>choisirFichiers(boite);
 $("bi").onchange=()=>essayer(async()=>{for(const f of $("bi").files)if(!/\\.(py|txt)$/i.test(f.name))noter(T.fp_nom_invalide+" (.py) : "+f.name,false);else maj(await appel("/competences",{action:"ajouter",nom:(ajoutDans?ajoutDans+"/":"")+f.name,ext:"py"},f))});
 // copie d'un projet vers le conteneur : fichiers et dossiers cochés, dépendances, dossier exact ; rien remplacé sans accord
 const prendre=(projet,depart)=>essayer(async()=>{const d=await appel("/competences",{action:"liste"}),p=document.createElement("dialog"),h=document.createElement("h3"),s=document.createElement("select"),n=document.createElement("input"),i=document.createElement("input"),arbre=document.createElement("div");
  const choisis=new Set(depart?[depart]:[]),dossiersSkills=new Set(),estDossier=new Set();
  p.className="pop";h.textContent=T.bac_copier;for(const x of ["",...d.dossiers])s.add(new Option(x||T.bac_racine,x));s.value=d.boite[0]=="@"?"":d.boite;
  n.placeholder=T.bac_sous;i.value=base(depart);for(const [e,l] of [[s,T.bac_dans],[n,T.bac_sous],[i,T.bac_nom]])e.setAttribute("aria-label",l);
  arbre.style.cssText="max-height:35vh;overflow:auto;text-align:left;overflow-wrap:anywhere";
  const coche=(texte,oui,action)=>{const l=document.createElement("label"),c=document.createElement("input");l.style.cssText="display:flex;align-items:center;gap:.5em;margin:.35em 0";c.type="checkbox";c.style.cssText="width:auto;margin:0;flex:none";c.checked=oui;c.onchange=()=>action(c.checked);l.append(c," "+texte);return l};
  // le nom ne se change que pour un fichier seul
  const nommer=()=>{const [un]=choisis;i.hidden=choisis.size!=1||estDossier.has(un);if(!i.hidden)i.value=base(un)};
  const choisir=(c,oui)=>{oui?choisis.add(c):choisis.delete(c);nommer()};
  const niveau=async(dossier,zone)=>{const j=await appel("/fichiers",{projet,chemin:dossier}),pre=dossier?dossier+"/":"";
   for(const x of j.dossiers){const c=pre+x,bloc=document.createElement("details"),titre=document.createElement("summary"),sous=document.createElement("div");estDossier.add(c);sous.style.marginLeft="1.2em";
    const skills=coche(T.bac_tous_skills,false,oui=>oui?dossiersSkills.add(c):dossiersSkills.delete(c));skills.hidden=!choisis.has(c);
    titre.append(coche(""+x,choisis.has(c),oui=>{skills.hidden=!oui;choisir(c,oui)}));titre.firstChild.style.cssText+=";display:inline-flex;width:auto;vertical-align:middle";
    let lu=false;const ouvrir=()=>{if(bloc.open&&!lu){lu=true;essayer(()=>niveau(c,sous))}};bloc.ontoggle=ouvrir;
    bloc.append(titre,sous);zone.append(bloc,skills);if(depart.startsWith(c+"/"))bloc.open=true}
   for(const [x] of j.fichiers){const c=pre+x;zone.append(coche(x,choisis.has(c),oui=>choisir(c,oui)))}};
  await niveau("",arbre);nommer();
  let deps=true,garder=true;
  const copier=async(remplacer,deplacer)=>{if(deplacer&&!remplacer&&!await demander(T.bac_confirmer_deplacement+"\\n"+[...choisis].join("\\n")))return;const dossier=[s.value,n.value.trim()].filter(Boolean).join("/");if(!choisis.size)return;
   const demande={projet,chemins:[...choisis],dossier,nom:i.hidden||i.value.trim()==base([...choisis][0])?"":i.value.trim(),deps,garder,skills_dossiers:[...dossiersSkills],remplacer,deplacer};
   let r;try{r=await appel("/competences",{action:"ranger"},JSON.stringify(demande))}
   catch(e){if(typeof e=="string"&&e.startsWith(T.bac_existe)){if(await demander(e))await copier(true,deplacer);return}throw e}
   p.close();noter(T.bac_range+" :\\n"+[...r.copie.skills.map(x=>"★ "+x),...r.copie.accompagnement.map(x=>"· "+x)].join("\\n"));charger();window.majArbre?.()};
  p.append(h,arbre,coche(T.bac_deps,true,v=>deps=v),coche(T.bac_garder,true,v=>garder=v),s,n,i,bouton(T.bac_faire_copie,()=>essayer(()=>copier(false,false))),bouton(T.bac_deplacer,()=>essayer(()=>copier(false,true))),bouton(T.bac_annuler,()=>p.close()));p.onclose=()=>p.remove();document.body.append(p);integrer(p)});
 window.rangerCompetence=prendre;
 // compétence ou dossier du conteneur → dossier d'un projet, parcouru niveau par niveau
 const envoyerProjet=nom=>essayer(async()=>{const source=$("fq");if(!source)return noter(T.bac_sans_projet,false);
  const p=document.createElement("dialog"),h=document.createElement("h3"),s=source.cloneNode(true),ici=document.createElement("b"),liste=document.createElement("div"),n=document.createElement("input");
  s.removeAttribute("id");s.value=source.value;p.className="pop";h.textContent=T.bac_envoyer+" : "+nom;n.placeholder=T.bac_sous;n.setAttribute("aria-label",T.bac_sous);
  liste.style.cssText="max-height:35vh;overflow:auto";let dossier="";
  const parcourir=()=>essayer(async()=>{liste.replaceChildren();ici.textContent="/"+dossier;if(!s.value)return;
   const j=await appel("/fichiers",{projet:s.value,chemin:dossier});
   if(dossier)liste.append(bouton("↑ ..",()=>{dossier=parentBac(dossier);parcourir()}));
   for(const x of j.dossiers)liste.append(bouton(""+x,()=>{dossier=(dossier?dossier+"/":"")+x;parcourir()}))});
  s.onchange=()=>{dossier="";parcourir()};
  const faire=async(deplacer,remplacer)=>{if(!s.value)return noter(T.bac_sans_projet,false);
   if(deplacer&&!remplacer&&!await demander(T.bac_confirmer_deplacement+"\\n"+nom))return;
   const demande={projet:s.value,dossier:[dossier,n.value.trim()].filter(Boolean).join("/"),deplacer,remplacer};
   let d;try{d=await appel("/competences",{action:"vers_projet",nom},JSON.stringify(demande))}
   catch(e){if(typeof e=="string"&&e.startsWith(T.bac_existe_projet)){if(await demander(e))await faire(deplacer,true);return}throw e}
   p.close();noter((deplacer?T.bac_deplace_projet:T.bac_copie_projet)+" : "+nom);maj(d)};
  p.append(h,s,ici,liste,n,bouton(T.bac_faire_copie,()=>essayer(()=>faire(false,false))));
  if(nom[0]!="@")p.append(bouton(T.bac_deplacer,()=>essayer(()=>faire(true,false))));
  p.append(bouton(T.bac_annuler,()=>p.close()));p.onclose=()=>p.remove();document.body.append(p);integrer(p);await parcourir()});
 const versProjet=nom=>bouton(T.bac_envoyer,()=>envoyerProjet(nom));
 $("fbc").onclick=()=>prendre($("fq").value,$("fbc").dataset.c);
 new MutationObserver(()=>{if(!$("fp").hidden)charger()}).observe($("fp"),{attributes:true,attributeFilter:["hidden"]});
 $("c").addEventListener("change",charger);charger()}
// état de la page gardé côté serveur : rendu à chaque rechargement
{let pret=false,enCours=false,minuteur,dernierEtat="",dernierJournal="";const avant=journal.length;
 const champs=()=>[...document.querySelectorAll("input[id],select[id]")].filter(x=>x.type!="file"&&!x.dataset.otp&&!["c","gb","lgs"].includes(x.id));   // lg : la langue est un réglage de Serena, la rejouer rechargerait la page en boucle
 const envoyer=(corps,plus)=>fetch("/memoire",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps,...plus});
 const etat=()=>JSON.stringify({onglet:cartes.find(c=>!c.hidden)?.dataset.onglet,zoom,defile:scrollY,fp:fpEtat&&fpEtat.lire(),
  champs:Object.fromEntries(champs().map(x=>[x.id,x.type=="checkbox"?x.checked:x.value]))});
 // rien ne part si rien n'a changé, et le journal (le plus lourd) seulement quand il change ; un seul envoi à la fois
 let envol=false;
 const ecrire=async plus=>{clearTimeout(minuteur);minuteur=0;if(!pret||!$("c").value)return;
  if(envol&&!plus)return garder();
  const base=etat(),j=JSON.stringify(rogner(journal,100).map(x=>({...x,texte:x.texte.slice(0,2000)}))),change=j!=dernierJournal;
  if(base==dernierEtat&&!change)return;
  envol=true;
  try{const r=await envoyer(change?base.slice(0,-1)+',"journal":'+j+"}":base,plus);if(r.ok){dernierEtat=base;dernierJournal=j}}catch(e){}
  envol=false};
 garder=()=>{if(pret){clearTimeout(minuteur);minuteur=setTimeout(ecrire,1500)}};
 async function restaurer(){
  if(pret||enCours||$("c").value.trim().length!=$("c").maxLength)return;enCours=true;
  let e=null;try{const r=await envoyer("");if(r.ok)e=await r.json()}catch(x){}
  if(!e){enCours=false;if(fpEtat)await fpEtat.restaurer();return}
  try{
   if(e.journal){journal=rogner([...e.journal,...journal.slice(avant)],200);$("lj").replaceChildren();journal.forEach(ligne)}
   if(e.zoom){zoom=e.zoom;zoomer(0)}
   const v=e.champs||{},existe=x=>[...x.options].some(o=>o.value==v[x.id]);
   for(const x of champs())if(x.id in v&&x.id!="fq"&&x.id!="nbf"){       // cases et listes d'abord : elles préremplissent des textes
    if(x.type=="checkbox"){if(x.checked!=v[x.id]){x.checked=v[x.id];x.dispatchEvent(new Event("change"))}}
    else if(x.tagName=="SELECT"&&existe(x)&&(v[x.id]||x.id!="q")){x.value=v[x.id];x.dispatchEvent(new Event("change"))}}
   for(const x of champs())if(x.id in v&&x.id!="nbf"&&x.tagName=="INPUT"&&x.type!="checkbox")x.value=v[x.id];
   if(fpEtat)await fpEtat.restaurer(e.fp);
   if(window.suivreCanal)await window.suivreCanal();
   const i=cartes.findIndex(c=>c.dataset.onglet==e.onglet);if(i>=0)onglet(i);
   setTimeout(()=>scrollTo(0,e.defile||0),100)
  }finally{pret=true;enCours=false}}
 for(const t of ["input","change","click"])addEventListener(t,()=>garder(),true);
 addEventListener("scroll",()=>garder(),{passive:true});
 addEventListener("pagehide",()=>{if(minuteur)ecrire({keepalive:true})});
 if($("q")&&$("q").value)$("q").dispatchEvent(new Event("change"));
 $("c").addEventListener("input",restaurer);restaurer()}
// adresses reçues à la connexion : versées au Log (après « avant », la mémoire du serveur les garde)
try{const a=sessionStorage.getItem("adr");if(a){sessionStorage.removeItem("adr");consigner(a,true,true)}}catch(e){}
</script><script>
// État du serveur : pourcentage de batterie sur le bouton, détail dans une fenêtre rafraîchie tant qu'elle est ouverte.
(()=>{const b=document.getElementById("sys"),c=document.getElementById("c");if(!b)return;
const lire=async action=>{if(c.value.trim().length!=c.maxLength)return null;
 try{const r=await fetch("/systeme?action="+action,{method:"POST",headers:{"X-Code":c.value.trim()}});b.hidden=r.status==409;return r.ok?await r.json():null}catch(e){return null}};
// sans serveur local ni jeton, tout ce qui dépend de l'IA est grisé
let sansIA=false;const griser=()=>{for(const x of document.querySelectorAll("button")){if(!(x.id=="fia"||x.id=="iag"||x.classList.contains("dep-ia")||x.textContent==T.fp_ia))continue;
 if(sansIA&&!x.disabled){x.disabled=true;x.dataset.sansIa=1;x.style.cssText+=";opacity:.4;filter:grayscale(1)"}
 else if(!sansIA&&x.dataset.sansIa){x.disabled=false;delete x.dataset.sansIa;x.style.opacity=x.style.filter=""}}};
new MutationObserver(griser).observe(document.body,{childList:true,subtree:true});
function libelle(j){if(j&&j.ia){sansIA=!j.ia.serveur&&!j.ia.jeton;griser()}libelleBatterie(j)}
const libelleBatterie=j=>{if(j)b.textContent=j.batterie===null?b.title:j.batterie+" %"};
const relever=async()=>libelle(await lire("batterie"));
c.addEventListener("input",relever);setTimeout(relever,500);setInterval(relever,15000);
b.onclick=async()=>{const p=document.createElement("dialog"),h=document.createElement("h3"),t=document.createElement("p"),f=document.createElement("button");
 p.className="pop";h.textContent=b.title;t.textContent="…";t.textContent="…";p.id="etat";f.type="button";f.textContent="✕";f.onclick=()=>p.close();
 p.onclose=()=>p.remove();const adm=document.createElement("input"),lad=document.createElement("label"),msg=document.createElement("p");adm.type="password";adm.autocomplete="off";msg.className="err";lad.hidden=true;p.append(h,lad,msg,t,f);document.body.append(p);p.showModal();
 if(window.panneauIA){const ia=document.createElement("div");p.insertBefore(ia,f);panneauIA(ia)}
 const n=(q,x)=>{const e=document.createElement(q);if(x!==undefined)e.textContent=x;return e};
 const carte=c=>{const s=n("section");s.append(n("h4",c.titre),...c.lignes.map(l=>{const d=n("div");d.append(n("b",l.nom),n("small",l.detail));if(l.action){const x=n("button",l.action.libelle);x.type="button";x.onclick=()=>agir(l.action);d.append(x)}if(l.plein!==null){const m=n("progress");m.max=100;m.value=l.plein;d.append(m)}return d}));return s};
 const agir=async a=>{if(!await demander(a.confirmer+(a.params.port?" "+a.params.port+"/"+a.params.proto:"")))return;
  const r=await fetch("/systeme?"+new URLSearchParams(a.params),{method:"POST",headers:{"X-Code":c.value.trim(),"X-Admin":encodeURIComponent((document.getElementById("cp_admin")?.value||"").trim())}});msg.textContent=await r.text()};
 while(p.open){const j=await lire("tout");if(j){libelle(j);t.replaceChildren(...j.cartes.map(carte))}await new Promise(ok=>setTimeout(ok,j?2000:5000))}}})();
// Toute URL affichée devient un lien : logs, retours, descriptions, code. Le texte lui-même ne change pas.
(()=>{const URL_=/(?:https?:\\/\\/|www\\.)[^\\s<>"'`]+/gi,HORS="a,button,textarea,input,select,option,script,style,[contenteditable]",LOCAL=["127.0.0.1","0.0.0.0","localhost","[::1]","[::]"];
const couper=u=>{for(;;){const f=u.slice(-1),o={")":"(","]":"[","}":"{"}[f];if(".,;:!?…»".includes(f)||o&&u.split(o).length<u.split(f).length)u=u.slice(0,-1);else return u}};
const lien=texte=>{const a=document.createElement("a");a.textContent=texte;a.target="_blank";a.rel="noopener noreferrer";a.style.overflowWrap="anywhere";
 let cible=/^www\\./i.test(texte)?"https://"+texte:texte;
 // « 127.0.0.1 » écrit par l'ordinateur : depuis un autre appareil, c'est l'adresse de l'ordinateur qu'il faut ouvrir
 try{const u=new URL(cible);if(LOCAL.includes(u.hostname)&&!LOCAL.includes(location.hostname)){u.hostname=location.hostname;cible=u.href;a.title=cible}}catch(e){}
 a.href=cible;a.onclick=e=>e.stopPropagation();return a};
const copiable=a=>{const b=document.createElement("button");b.type="button";b.textContent=T.fp_copier;b.style.margin="0 .3em";
 b.onclick=async e=>{e.stopPropagation();b.textContent=await copier(a.href)?T.fp_copie:T.echec;setTimeout(()=>b.textContent=T.fp_copier,1500)};return b};
const lier=noeud=>{const t=noeud.nodeValue,parent=noeud.parentElement;if(!parent||!/https?:\\/\\/|www\\./i.test(t)||parent.closest(HORS))return;
 const morceaux=document.createDocumentFragment();let fin=0;
 for(const m of t.matchAll(URL_)){const u=couper(m[0]);if(/^(https?:\\/\\/|www\\.)$/i.test(u))continue;const a=lien(u);morceaux.append(t.slice(fin,m.index),a);if(parent.closest("#lj"))morceaux.append(copiable(a));fin=m.index+u.length}
 if(!fin)return;morceaux.append(t.slice(fin));noeud.replaceWith(morceaux)};
const parcourir=n=>{if(n.nodeType==3)return lier(n);if(n.nodeType!=1||n.matches(HORS))return;const w=document.createTreeWalker(n,NodeFilter.SHOW_TEXT),textes=[];while(w.nextNode())textes.push(w.currentNode);textes.forEach(lier)};
new MutationObserver(ms=>{for(const m of ms)m.type=="characterData"?lier(m.target):m.addedNodes.forEach(parcourir)}).observe(document.body,{childList:true,subtree:true,characterData:true});
parcourir(document.body)})()
</script></body></html>"""


from .page_appareil import SCRIPT as _APPAREIL
from .page_attente import SCRIPT as _ATTENTE
from .page_dictee import SCRIPT as _DICTEE
from .page_discussion import SCRIPT as _DISCUSSION
from .bulle_chemins import SCRIPT as _BULLE
from .ramener import SCRIPT as _RAMENER
from .page_editeur import SCRIPT as _EDITEUR
from .page_menus import SCRIPT as _MENUS
from .page_nocode import SCRIPT as _NOCODE
from .page_blackops import SCRIPT as _BLACKOPS, SCRIPT_AGENTGY as _AGENTGY, SCRIPT_SERVEURS as _SERVEURS
from .page_recherche import SCRIPT as _RECHERCHE
from .page_superadmin import SCRIPT as _SUPERADMIN
from .page_services import SCRIPT as _SERVICES
from .page_ops import SCRIPT as _OPS
from .page_cluster import SCRIPT as _CLUSTER
from .page_taches import SCRIPT as _TACHES
_PAGE = _PAGE.replace("<script>", _ATTENTE + _RECHERCHE + _TACHES + "<script>", 1)
# gestes signalés au serveur (au plus un par minute) ; page rechargée sur la connexion quand la session est libérée
_ACTIVITE = """<script>(()=>{let dernier=0;
const dire=async geste=>{try{const r=await fetch("/actif"+(geste?"?geste=1":""),{method:"POST"});if(r.status==401)location.reload()}catch(e){}};
const geste=e=>{if(e.isTrusted&&Date.now()-dernier>60000){dernier=Date.now();dire(true)}};
for(const t of ["pointerdown","keydown","input","wheel","touchmove"])addEventListener(t,geste,{capture:true,passive:true});
setInterval(()=>dire(false),60000);document.addEventListener("visibilitychange",()=>{if(!document.hidden)dire(false)})})();</script>"""
_PAGE = _PAGE.replace("</script></body></html>", "</script>" + _ACTIVITE + _APPAREIL + _DICTEE + _RAMENER + _EDITEUR + _NOCODE + _DISCUSSION + _BLACKOPS + _AGENTGY + _SERVEURS + _MENUS + _SUPERADMIN + _SERVICES + _OPS + _CLUSTER + "</body></html>")
_PAGE = _PAGE.replace("</body></html>", _BULLE + "</body></html>")
