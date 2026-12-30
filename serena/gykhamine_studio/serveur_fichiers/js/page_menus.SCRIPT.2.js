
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
