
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
 const n=(q,x)=>{const e=document.createElement(q);if(x!==undefined)e.textContent=x;return e};
 // copie exactement ce qui est affiché : titre du bloc puis « nom : détail » ; `cartes` = le dernier relevé
 let cartes=[];const enTexte=l=>l.map(c=>[c.titre,...c.lignes.map(x=>x.detail?x.nom+" : "+x.detail:x.nom)].join("\n")).join("\n\n");
 const boutonCopier=lesquelles=>{const x=n("button",T.fp_copier);x.type="button";x.onclick=async()=>{x.textContent=await copier(enTexte(lesquelles()))?T.fp_copie:T.echec;setTimeout(()=>x.textContent=T.fp_copier,1500)};return x};
 p.insertBefore(boutonCopier(()=>cartes),f);
 const carte=c=>{const s=n("section");s.append(n("h4",c.titre),boutonCopier(()=>[cartes.find(x=>x.titre==c.titre)||c]),...c.lignes.map(l=>{const d=n("div");d.append(n("b",l.nom),n("small",l.detail));if(l.action){const x=n("button",l.action.libelle);x.type="button";x.onclick=()=>agir(l.action);d.append(x)}if(l.plein!==null){const m=n("progress");m.max=100;m.value=l.plein;d.append(m)}return d}));return s};
 const agir=async a=>{if(!await demander(a.confirmer+(a.params.port?" "+a.params.port+"/"+a.params.proto:"")))return;
  const r=await fetch("/systeme?"+new URLSearchParams(a.params),{method:"POST",headers:{"X-Code":c.value.trim(),"X-Admin":encodeURIComponent((document.getElementById("cp_admin")?.value||"").trim())}});msg.textContent=await r.text()};
 while(p.open){const j=await lire("tout");if(j){libelle(j);cartes=j.cartes;t.replaceChildren(...j.cartes.map(carte))}await new Promise(ok=>setTimeout(ok,j?2000:5000))}}})();
// Toute URL affichée devient un lien : logs, retours, descriptions, code. Le texte lui-même ne change pas.
(()=>{const URL_=/(?:https?:\/\/|www\.)[^\s<>"'`]+/gi,HORS="a,button,textarea,input,select,option,script,style,[contenteditable]",LOCAL=["127.0.0.1","0.0.0.0","localhost","[::1]","[::]"];
const couper=u=>{for(;;){const f=u.slice(-1),o={")":"(","]":"[","}":"{"}[f];if(".,;:!?…»".includes(f)||o&&u.split(o).length<u.split(f).length)u=u.slice(0,-1);else return u}};
const lien=texte=>{const a=document.createElement("a");a.textContent=texte;a.target="_blank";a.rel="noopener noreferrer";a.style.overflowWrap="anywhere";
 let cible=/^www\./i.test(texte)?"https://"+texte:texte;
 // « 127.0.0.1 » écrit par l'ordinateur : depuis un autre appareil, c'est l'adresse de l'ordinateur qu'il faut ouvrir
 try{const u=new URL(cible);if(LOCAL.includes(u.hostname)&&!LOCAL.includes(location.hostname)){u.hostname=location.hostname;cible=u.href;a.title=cible}}catch(e){}
 a.href=cible;a.onclick=e=>e.stopPropagation();return a};
const copiable=a=>{const b=document.createElement("button");b.type="button";b.textContent=T.fp_copier;b.style.margin="0 .3em";
 b.onclick=async e=>{e.stopPropagation();b.textContent=await copier(a.href)?T.fp_copie:T.echec;setTimeout(()=>b.textContent=T.fp_copier,1500)};return b};
const lier=noeud=>{const t=noeud.nodeValue,parent=noeud.parentElement;if(!parent||!/https?:\/\/|www\./i.test(t)||parent.closest(HORS))return;
 const morceaux=document.createDocumentFragment();let fin=0;
 for(const m of t.matchAll(URL_)){const u=couper(m[0]);if(/^(https?:\/\/|www\.)$/i.test(u))continue;const a=lien(u);morceaux.append(t.slice(fin,m.index),a);if(parent.closest("#lj"))morceaux.append(copiable(a));fin=m.index+u.length}
 if(!fin)return;morceaux.append(t.slice(fin));noeud.replaceWith(morceaux)};
const parcourir=n=>{if(n.nodeType==3)return lier(n);if(n.nodeType!=1||n.matches(HORS))return;const w=document.createTreeWalker(n,NodeFilter.SHOW_TEXT),textes=[];while(w.nextNode())textes.push(w.currentNode);textes.forEach(lier)};
new MutationObserver(ms=>{for(const m of ms)m.type=="characterData"?lier(m.target):m.addedNodes.forEach(parcourir)}).observe(document.body,{childList:true,subtree:true,characterData:true});
parcourir(document.body)})()
