"""Barres chargées de la page : les boutons passent dans un pop-up « ⋯ », pour alléger l'écran."""

SCRIPT = r"""<style>.gm-t{width:auto!important;display:inline-block;margin:.15em;min-width:2.8em}
.gm-t:not(:has(+.gm-p>button:not([hidden]))){display:none}
.gm-p{margin:auto;max-height:75vh;overflow:auto;width:min(20em,92vw);background:Canvas;color:CanvasText;border-radius:.8em}
.gm-p>button:not([hidden]){display:block;width:100%!important;margin:.3em 0!important}</style>
<script>(()=>{
// restent en place : onglets, barre du haut, menus déjà repliés, suggestions, listes de choix
const HORS=".arbre-fs,.choix,#o,#barre,#invc,nav,summary,label,[popover],.svc-liste,dialog.svc,.nav-pop,.menu,.sm,.cc-sug",SEUIL=4;
const directs=p=>[...p.children].filter(b=>b.tagName=="BUTTON"&&!b.classList.contains("gm-t")&&!b.classList.contains("dc")&&!b.hasAttribute("aria-pressed")
  &&b.style.display!="block"&&!/^\s*[▶■]/.test(b.textContent));// exécuter et arrêter restent à portée de doigt
function replier(p){if(p.closest(HORS))return;
 let menu=p.querySelector(":scope>.gm-p");const libres=directs(p),zoom=p.classList.contains("cc-zoom");
 // un libellé répété (« Afficher », « Enregistrer » sous chaque champ) reste à côté de son champ : dans le pop-up, on ne saurait plus lequel est lequel
 const noms=[...(menu?menu.children:[]),...libres].map(b=>b.textContent.trim()),boutons=libres.filter(b=>noms.indexOf(b.textContent.trim())==noms.lastIndexOf(b.textContent.trim()));
 if(!boutons.length||(!menu&&boutons.length<(zoom?2:SEUIL)))return;
 if(!menu){const t=document.createElement("button");t.type="button";t.className="gm-t";t.textContent=zoom?"Aa":"⋯";t.setAttribute("aria-label","Actions");
  menu=document.createElement("div");menu.className="gm-p";menu.setAttribute("popover","auto");
  t.onclick=e=>{e.preventDefault();e.stopPropagation();menu.togglePopover()};
  menu.addEventListener("click",e=>{const b=e.target.closest("button");if(b&&!/^A[−+]$/.test(b.textContent))menu.hidePopover()});
  p.insertBefore(t,boutons[0]);t.after(menu)}
 menu.append(...boutons)}
if(!HTMLElement.prototype.togglePopover)return;// navigateur ancien : boutons laissés visibles
const tout=n=>{if(n.nodeType!=1)return;const parents=new Set([...(n.matches("button")?[n]:[]),...n.querySelectorAll("button")].map(b=>b.parentElement));
 parents.forEach(p=>p&&replier(p))};
new MutationObserver(l=>l.forEach(m=>m.addedNodes.forEach(n=>{tout(n);if(n.tagName=="BUTTON"&&n.parentElement)replier(n.parentElement)}))).observe(document.body,{childList:true,subtree:true});
tout(document.body)})();</script>
<style>dialog.choix{box-sizing:border-box;border:1px solid #8886;padding:.6em}dialog.choix::backdrop{background:#0008}
.choix>b,.choix>small{display:block;margin:.3em 0;overflow-wrap:anywhere}.choix>input{width:100%;box-sizing:border-box}
.choix>button{display:block;width:100%!important;margin:.3em 0!important;overflow-wrap:anywhere}.choix>button[aria-current]{border-width:2.5px!important;font-weight:700}</style>
<script>
// toute liste déroulante s'ouvre dans un pop-up au design des onglets (au lieu du sélecteur du téléphone)
(()=>{if(!window.HTMLDialogElement)return;
const cible=e=>{const s=e.target.closest?.("select");return s&&!s.multiple&&s.size<2&&!s.disabled?s:null};
function ouvrir(s){if(document.querySelector("dialog.choix")||!s.options.length)return;
 const el=(n,p)=>Object.assign(document.createElement(n),p),d=el("dialog",{className:"gm-p choix"}),lignes=[];
 const titre=s.labels?.[0]?.textContent.trim()||s.title||s.getAttribute("aria-label")||"";if(titre)d.append(el("b",{textContent:titre}));
 let groupe="";
 for(const o of s.options){const g=o.parentElement.tagName=="OPTGROUP"?o.parentElement.label:"";
  if(g&&g!=groupe)d.append(el("small",{textContent:g}));groupe=g;
  const b=el("button",{type:"button",textContent:o.textContent||"—",disabled:o.disabled,onclick:()=>{d.close();
   if(s.selectedIndex!=o.index){s.selectedIndex=o.index;for(const t of["input","change"])s.dispatchEvent(new Event(t,{bubbles:true}))}}});
  if(o.selected)b.setAttribute("aria-current","true");lignes.push(b);d.append(b)}
 if(lignes.length>12){const i=champ(T.fp_chercher);i.oninput=()=>{const q=normer(i.value);for(const b of lignes)b.hidden=!normer(b.textContent).includes(q)};lignes[0].before(i)}
 d.append(el("button",{type:"button",textContent:T.fermer,onclick:()=>d.close()}));
 d.onclick=e=>{if(e.target==d){const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()}};
 d.onclose=()=>d.remove();document.body.append(d);d.showModal();d.querySelector("[aria-current]")?.scrollIntoView({block:"center"})}
let depart=null;
addEventListener("touchstart",e=>{depart=cible(e)&&[e.touches[0].clientX,e.touches[0].clientY]},{capture:true,passive:true});
// toucher sans glisser : on empêche le sélecteur natif ; un glissement fait défiler la page comme avant
addEventListener("touchend",e=>{const s=cible(e),t=e.changedTouches[0];if(s&&depart&&Math.hypot(t.clientX-depart[0],t.clientY-depart[1])<10){e.preventDefault();ouvrir(s)}depart=null},{capture:true,passive:false});
addEventListener("mousedown",e=>{const s=cible(e);if(s&&e.button==0){e.preventDefault();ouvrir(s)}},true);
addEventListener("click",e=>{if(cible(e))e.preventDefault()},true);
addEventListener("keydown",e=>{const s=cible(e);if(s&&["Enter"," ","ArrowDown","ArrowUp"].includes(e.key)){e.preventDefault();ouvrir(s)}},true);
})();
</script>"""
