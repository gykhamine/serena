"""« Ramener » de Deeper, dans l'interface web : un texte sélectionné (réponse de la discussion IA, retour du Notebook, log…)
est gardé sur l'appareil, puis inséré au curseur depuis n'importe quel éditeur. « → IA » fait le chemin inverse (contexte).

Les IA web ouvertes par Deeper sont sur un autre site, la page ne peut pas les lire : pour elles, « Coller » de l'éditeur."""

SCRIPT = r"""<script>(()=>{const app=document.getElementById("app");
const lire=()=>{try{return JSON.parse(localStorage.getItem("ramene"))||[]}catch(e){return[]}};
const ecrire=(k,v)=>{try{localStorage.setItem(k,v);return true}catch(e){return false}};
const garder=l=>ecrire("ramene",JSON.stringify(l.slice(0,20)));
const creer=(n,texte,clic)=>{const e=document.createElement(n);e.textContent=texte;if(clic){e.type="button";e.onclick=clic}return e};
const avis=t=>{if(window.noter)return noter(t);const p=creer("p",t);
 p.style.cssText="position:fixed;left:50%;bottom:4em;transform:translateX(-50%);z-index:9;background:Canvas;color:CanvasText;border:1px solid #8886;border-radius:.6em;padding:.5em .8em";
 document.body.append(p);setTimeout(()=>p.remove(),2500)};
// bouton proposé dès qu'un texte est sélectionné, dans la page ou dans la discussion
let choix="";const b=creer("button","⤓ Ramener",()=>{
 if(garder([choix,...lire().filter(x=>x!==choix)]))avis("Ramené : touche « Ramener » dans un éditeur.");else avis("Texte trop grand pour être gardé.");b.remove()});
b.onpointerdown=e=>e.preventDefault();
b.style.cssText="position:fixed;left:50%;bottom:calc(1em + env(safe-area-inset-bottom,0px));transform:translateX(-50%);z-index:9;width:auto;margin:0;padding:.6em 1.2em;border-radius:2em;border:1px solid #5880b8;background:Canvas;color:CanvasText;box-shadow:0 2px 8px #0006";
function suivre(doc){doc.addEventListener("selectionchange",()=>{const t=String(doc.getSelection()||""),a=doc.activeElement;
 if(!t.trim()||a&&/^(TEXTAREA|INPUT)$/.test(a.tagName))return b.remove();
 choix=t;([...document.querySelectorAll("dialog:modal")].pop()||document.body).append(b)})}
suivre(document);
if(app){// discussion : suit la sélection du cadre et remplit le champ avec le contexte envoyé par un éditeur
 app.addEventListener("load",()=>{let d;try{d=app.contentDocument;suivre(d)}catch(e){return}
  let n=40;const h=setInterval(()=>{let t;try{t=localStorage.getItem("contexte")}catch(e){}
   const z=d.querySelector("textarea");if(!t||!--n)return clearInterval(h);if(!z)return;
   Object.getOwnPropertyDescriptor(app.contentWindow.HTMLTextAreaElement.prototype,"value").set.call(z,z.value+t);
   z.dispatchEvent(new app.contentWindow.Event("input",{bubbles:true}));z.focus();localStorage.removeItem("contexte");clearInterval(h)},250)});return}
// boutons ajoutés à la barre de chaque éditeur (appelé par editeurCode)
window.boutonsRamener=(ta,groupe,inserer)=>{
 const ramener=()=>{const a=ta.selectionStart,f=ta.selectionEnd,d=boite("Ramener"),zone=creer("div","");
  const peindre=()=>{const l=lire();zone.replaceChildren(...l.map((t,i)=>{const p=creer("p","");
    const poser=creer("button",t.trim().slice(0,160),()=>{d.close();ta.focus();ta.setSelectionRange(a,f);inserer(t)});
    poser.style.cssText="text-align:left;white-space:pre-wrap;overflow-wrap:anywhere";
    p.append(poser,creer("button","✕",()=>{garder(l.filter((_,j)=>j!=i));peindre()}));return p}));
   if(!l.length)zone.append(creer("p","Sélectionne un texte (réponse de l'IA, résultat, log) puis touche « Ramener »."))};
  peindre();d.append(zone,creer("button","Fermer",()=>d.close()));d.showModal()};
 const versIA=()=>{const t=ta.value.slice(ta.selectionStart,ta.selectionEnd)||ta.value;
  if(t.trim())avis(ecrire("contexte",t)?"Contexte prêt : ouvre la discussion IA (bulle ⇄).":"Texte trop grand pour être gardé.")};
 for(const [t,f] of [["Ramener",ramener],...(document.getElementById("lla")?[["→ IA",versIA]]:[])]){
  const x=creer("button",t,e=>{e.preventDefault();f()});x.onpointerdown=e=>e.preventDefault();groupe.append(x)}};
})()</script>"""
