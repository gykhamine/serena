(()=>{
// restent en place : onglets, barre du haut, menus déjà repliés, suggestions, listes de choix
const HORS=".arbre-fs,.choix,#o,#barre,#invc,nav,summary,label,[popover],.svc-liste,dialog.svc,.nav-pop,.menu,.sm,.cc-sug,#bch",SEUIL=4;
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
tout(document.body)})();