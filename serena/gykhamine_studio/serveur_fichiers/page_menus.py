"""Barres chargées de la page : les boutons passent dans un pop-up « ⋯ », pour alléger l'écran."""

SCRIPT = r"""<style>.gm-t{width:auto!important;display:inline-block;margin:.15em;min-width:2.8em}
.gm-t:not(:has(+.gm-p>button:not([hidden]))){display:none}
.gm-p{margin:auto;max-height:75vh;overflow:auto;width:min(20em,92vw);background:Canvas;color:CanvasText;border-radius:.8em}
.gm-p>button:not([hidden]){display:block;width:100%!important;margin:.3em 0!important}</style>
<script>(()=>{
// restent en place : onglets, barre du haut, menus déjà repliés, suggestions, listes de choix
const HORS="#o,#barre,#invc,nav,summary,label,[popover],.menu,.sm,.cc-sug",SEUIL=4;
const directs=p=>[...p.children].filter(b=>b.tagName=="BUTTON"&&!b.classList.contains("gm-t")&&!b.hasAttribute("aria-pressed")
  &&b.style.display!="block"&&!/^\s*[▶■]/.test(b.textContent));// exécuter et arrêter restent à portée de doigt
function replier(p){if(p.closest(HORS))return;
 let menu=p.querySelector(":scope>.gm-p");const boutons=directs(p),zoom=p.classList.contains("cc-zoom");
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
tout(document.body)})();</script>"""
