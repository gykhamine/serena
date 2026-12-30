"""Éditeur de code de la page : couche colorée superposée au textarea (reprise de coloration_code.js d'Agentgy).
Les couleurs viennent de Serena (/colorer), les suggestions de son autocomplétion (/completer)."""

SCRIPT = r"""<style>.cc-wrap{position:relative;min-width:0}.cc-calque{position:absolute;overflow:hidden;pointer-events:none}
.cc-pre{margin:0;border:0;background:none;white-space:pre;min-width:100%;box-sizing:border-box;font-variant-ligatures:none}
.cc-ta{color:transparent!important;white-space:pre!important;line-height:1.5!important;font-variant-ligatures:none}.cc-ta::selection{color:transparent;background:#3e5c7a80}
.cc-calque .cc-pre span{font-size:inherit!important}.cc-wrap:has(>textarea[hidden]){display:none}
.cc-pp{margin-right:auto}.cc-zoom{flex-wrap:wrap;display:flex;justify-content:flex-end;gap:.3em}.cc-zoom button{width:auto;display:inline-block;margin:.1em 0;min-width:2.8em}
textarea.cc-z.cc-z{font-size:calc(var(--cb)*var(--ze))!important}
.cc-sug{max-height:11em;overflow:auto}dialog .cc-sug{position:absolute;left:0;right:0;z-index:5;background:Canvas;box-shadow:0 6px 16px #0006;border-radius:.5em}.cc-sug:empty{display:none}.cc-sug button{display:block;width:100%;text-align:left;margin:.1em 0;overflow-wrap:anywhere}</style>
<script>
const zoomsChamps=new Map();
// unité d'indentation du fichier (tabulation ou n espaces), comme _detecter_unite sur le bureau ; 4 espaces par défaut
function uniteDe(v){let p=null,tabs=0;const d={};
 for(const l of v.slice(0,30000).split("\n")){if(!l.trim())continue;const i=l.match(/^[ \t]*/)[0];if(i[0]=="\t")tabs++;
  const n=p&&i.length-p[0].length;if(p&&/[:{]\s*$/.test(p[1])&&n>0&&n<=8&&!i.includes("\t"))d[n]=(d[n]||0)+1;p=[i,l]}
 const n=Object.keys(d).sort((a,b)=>d[b]-d[a])[0];return n?" ".repeat(n):tabs?"\t":"    "}
// la ligne validée ouvre-t-elle un bloc ? Les chaînes et le commentaire de fin de ligne sont ignorés.
function ouvreBloc(nom,l){const x=(nom||"").split(".").pop().toLowerCase(),py=/^(py|pyw|pyi)$/.test(x),yml=/^(yml|yaml)$/.test(x),sh=/^(sh|bash|zsh)$/.test(x);
 const s=l.replace(/(["'`])(?:\\.|(?!\1)[^\\])*\1/g,'""').replace(py?/#.*$/:yml||sh?/(^|\s)#.*$/:/\/\/.*$/,"").trimEnd();
 return /[([{]$/.test(s)||(py||yml)&&s.endsWith(":")||sh&&/(^|[\s;])(then|do|else)$/.test(s)
  ||/^(js|jsx|ts|tsx|c|h|cpp|hpp|cc|java|cs|php|go)$/.test(x)&&/^\s*(case\b.*|default):$/.test(s)
  ||/\{%-?\s*(for|if|elif|else|empty|with|block)\b[^%]*%\}$/.test(s)}
// fermeture automatique des paires, comme autoclose.py sur le bureau. Sur « input » : les claviers de téléphone n'envoient pas les touches.
function fermerPaires(ta){const O={"(":")","[":"]","{":"}"},F=")]}",Q="\"'`";let avant=ta.value,sel="";
 ta.addEventListener("focus",()=>avant=ta.value);
 ta.addEventListener("beforeinput",e=>{avant=ta.value;sel=avant.slice(ta.selectionStart,ta.selectionEnd)});
 ta.addEventListener("input",e=>{if(!e.inputType)return;if(ta._colle){avant=ta.value;return}const v=ta.value,p=ta.selectionStart,c=v[p-1],n=v[p]||"",entoure=sel;sel="";
  const g=v.slice(v.lastIndexOf("\n",p-2)+1,p-1),nb=(t,x)=>t.split(x).length-1;
  const ecrire=(texte,debut,fin,a,b)=>{ta.setRangeText(texte,debut,fin);ta.setSelectionRange(a,b??a);avant=ta.value;ta.dispatchEvent(new Event("input"))};
  if(e.inputType=="deleteContentBackward"){const o=avant[p];if(v.length==avant.length-1&&(O[o]&&O[o]==n||Q.includes(o)&&o==n))ecrire("",p,p+1,p)}
  else if(e.inputType=="insertLineBreak"||e.inputType=="insertParagraph"){if(c=="\n"){// Entrée : même retrait que la ligne validée, un niveau de plus si elle ouvre un bloc
    const o=v[p-2],l=v.slice(v.lastIndexOf("\n",p-2)+1,p-1),i=l.match(/^[ \t]*/)[0],paire=O[o]&&O[o]==n;
    const m=i+(paire||ouvreBloc(ta.dataset.nom,l)?uniteDe(v):""),reste=v.slice(p).match(/^[ \t]*/)[0].length;
    if(paire)ecrire(m+"\n"+i,p,p,p+m.length);else if(m||reste)ecrire(m,p,p+reste,p+m.length)}}
  else if(e.inputType.startsWith("insert")&&entoure&&(O[c]||Q.includes(c))&&v.length==avant.length-entoure.length+1)ecrire(entoure+(O[c]||c),p,p,p,p+entoure.length);
  else if(e.inputType.startsWith("insert")&&v.length==avant.length+1){
   if(F.includes(c)){if(n==c&&nb(v,c)>nb(v,Object.keys(O)[F.indexOf(c)]))ecrire("",p-1,p,p)}
   else if(O[c]){if(/^[\s)\]}:;,.]?$/.test(n))ecrire(O[c],p,p,p)}
   else if(Q.includes(c)){const impair=nb(g.replace(/\\./g,""),c)%2;
    if(g.endsWith("\\"))return;
    if(g.endsWith(c+c)&&!g.endsWith(c+c+c)&&n!=c)ecrire(c+c+c,p,p,p);
    else if(n==c&&impair)ecrire("",p-1,p,p);
    else if(!impair&&!/\w/.test(n)&&(!/\w$/.test(g)||/(^|\W)(f|r|b|u|rb|br|fr|rf)$/i.test(g)))ecrire(c,p,p,p)}}
  avant=ta.value})}
function editeurCode(ta,nom,projet){
 ta.dataset.nom=nom;ta.dataset.projet=projet;
 if(!ta.parentNode)return;
 if(ta._cc){// champ replacé ailleurs par la page : son habillage le suit
  if(ta.parentNode!==ta._wrap){ta.parentNode.insertBefore(ta._wrap,ta);ta._wrap.insertBefore(ta,ta._wrap.children[1])}return}
 const actif=document.activeElement===ta,cadre=ta.closest("dialog,details")||document,cle=nom+":"+[...cadre.querySelectorAll("textarea")].indexOf(ta);
 const wrap=creerEl("div",{className:"cc-wrap"}),calque=creerEl("div",{className:"cc-calque"}),pre=creerEl("pre",{className:"cc-pre"}),sug=creerEl("div",{className:"cc-sug",translate:false});
 ta._cc=true;calque.setAttribute("aria-hidden","true");calque.append(pre);
 const couleur=getComputedStyle(ta).color;pre.style.color=ta.style.caretColor=couleur;
 ta.classList.add("cc-ta");ta.wrap="off";ta.spellcheck=false;ta.setAttribute("autocapitalize","off");ta.setAttribute("autocorrect","off");
 const barre=creerEl("div",{className:"cc-zoom"});ta._wrap=wrap;
 ta.parentNode.insertBefore(wrap,ta);wrap.append(barre,ta,calque,sug);if(actif)ta.focus();
 const vols={},envoyer=async(route,params,corps)=>{vols[route]?.abort();const stop=vols[route]=new AbortController();const r=await fetch(route+"?"+new URLSearchParams(params),{method:"POST",signal:stop.signal,headers:{"X-Code":$("c").value.trim()},body:corps});if(!r.ok)throw 0;return r.json()};
 function geometrie(){const cs=getComputedStyle(ta),p=pre.style,c=calque.style;
  for(const k of ["fontFamily","fontSize","fontWeight","lineHeight","letterSpacing","tabSize","paddingTop","paddingRight","paddingBottom","paddingLeft"])p[k]=cs[k];
  c.clipPath="inset(0 0 0 "+cs.paddingLeft+")";
  c.left=ta.offsetLeft+ta.clientLeft+"px";c.top=ta.offsetTop+ta.clientTop+"px";c.width=ta.clientWidth+"px";c.height=ta.clientHeight+"px";
  p.transform="translate("+-ta.scrollLeft+"px,"+-ta.scrollTop+"px)"}
 let peinture,tour=0;
 function rendre(){const v=ta.value,n=++tour;pre.textContent=v+" ";geometrie();clearTimeout(peinture);
  peinture=setTimeout(()=>envoyer("/colorer",{nom:ta.dataset.nom.split("/").pop()},v).then(r=>{if(n==tour){pre.innerHTML=r.html+" ";geometrie()}},()=>{}),150)}
 let attente,demande=0,choix=null;
 const fermer=()=>{demande++;clearTimeout(attente);choix=null;sug.replaceChildren()};
 function poser(it,prefixe){const fin=ta.selectionStart,debut=fin-prefixe.length;fermer();ta.setRangeText(it[1],debut,fin,"end");ta.focus();ta.setSelectionRange(debut+it[2],debut+it[2]+it[3]);ta.dispatchEvent(new Event("input"));fermer()}
 let memoire=null;
 // le pop-up se place sous la ligne du curseur, même au milieu d'un long fichier
 function placer(){const cs=getComputedStyle(ta),h=parseFloat(cs.lineHeight)||parseFloat(cs.fontSize)*1.5,n=ta.value.slice(0,ta.selectionStart).split("\n").length;
  sug.style.top=ta.offsetTop+ta.clientTop+parseFloat(cs.paddingTop)+n*h-ta.scrollTop+4+"px"}
 function montrer(items,pre_){choix=items.length?()=>poser(items[0],pre_):null;
  sug.replaceChildren(...items.map(it=>{const b=creerEl("button",{type:"button",textContent:it[0]+(it[4]?"  —  "+it[4]:"")});b.onpointerdown=e=>e.preventDefault();b.onclick=()=>poser(it,pre_);return b}));if(items.length)placer()}
 // réponse immédiate, sans réseau : dernière liste reçue filtrée, sinon les mots du fichier
 function sansReseau(avantCurseur){const mot=(avantCurseur.match(/[\p{L}_][\p{L}\p{N}_]*$/u)||[""])[0],bas=mot.toLowerCase();
  if(memoire&&mot.startsWith(memoire.pre)&&avantCurseur.slice(0,avantCurseur.length-mot.length)==memoire.base){
   const l=memoire.items.filter(it=>it[0].toLowerCase().startsWith(bas)&&it[0]!=mot);if(l.length)return montrer(l,mot)}
  if(mot.length<2)return;
  const mots=[...new Set(ta.value.match(/[\p{L}_][\p{L}\p{N}_]{2,}/gu)||[])].filter(x=>x!=mot&&x.toLowerCase().startsWith(bas)).slice(0,6);
  montrer(mots.map(x=>[x,x,x.length,0,""]),mot)}
 // liste des modules : demandée une fois par projet, gardée par la page, partagée par tous les éditeurs
 function modules(){if(!/[.]pyw?$/i.test(ta.dataset.nom))return;const tous=window.serenaModules||={},cle=ta.dataset.projet||"";
  if(!(cle in tous)){tous[cle]=null;fetch("/completer?"+new URLSearchParams(ta.dataset),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify({modules:1,avant:"",texte:""})})
    .then(r=>{if(!r.ok)throw 0;return r.json()}).then(r=>tous[cle]=r.items).catch(()=>delete tous[cle])}
  return tous[cle]}
 function nomDeModule(avantCurseur){const m=avantCurseur.slice(avantCurseur.lastIndexOf("\n")+1).match(/^\s*(?:import|from)\s+(?:[\w.]+(?:\s+as\s+\w+)?\s*,\s*)*(\w*)$/),l=m&&modules();
  if(!l)return false;const mot=m[1],bas=mot.toLowerCase();
  montrer(l.filter(it=>it[0].toLowerCase().startsWith(bas)&&it[0]!=mot&&(mot.startsWith("_")||!it[0].startsWith("_"))).slice(0,40),mot);return true}
 modules();
 function proposer(){fermer();vols["/completer"]?.abort();if(nomDeModule(ta.value.slice(0,ta.selectionStart)))return;
  const n=demande;sansReseau(ta.value.slice(0,ta.selectionStart));
  attente=setTimeout(async()=>{
   const pos=ta.selectionStart,ici=ta.value.slice(0,pos),fil=ta._avant?ta._avant():"",tout=fil+ta.value,p=fil.length+pos;
   // envoi léger : le début (imports) et les alentours du curseur, pas tout le fichier à chaque frappe
   const texte=tout.length<20000?tout:tout.slice(0,4000)+"\n"+tout.slice(Math.max(4000,p-12000),p+4000);
   try{const r=await envoyer("/completer",ta.dataset,JSON.stringify({avant:(fil+ici).slice(-4000),texte}));
    if(n!=demande||pos!=ta.selectionStart||ta.value.slice(0,pos)!=ici)return;
    memoire={pre:r.pre,base:ici.slice(0,ici.length-r.pre.length),items:r.items};montrer(r.items,r.pre)}catch(e){}},80)}
 fermerPaires(ta);
 ta._geo=geometrie;
 ta._zoomer=()=>{const f=zoomsChamps.get(cle)||1;ta.classList.remove("cc-z");
  if(f!=1){ta.style.setProperty("--cb",getComputedStyle(ta).fontSize);ta.style.setProperty("--ze",f);ta.classList.add("cc-z")}};
 for(const [t,k] of [["A−",1/1.2],["A+",1.2]]){const b=creerEl("button",{type:"button",textContent:t});
  b.onpointerdown=e=>e.preventDefault();// le clavier du téléphone reste ouvert
  b.onclick=()=>{zoomsChamps.set(cle,Math.min(4,Math.max(.4,(zoomsChamps.get(cle)||1)*k)));ta._zoomer();numeroterChamp(ta);geometrie()};barre.append(b)}
 ta._zoomer();
 // « Tout sélectionner » et « Coller » sur chaque éditeur (pas sur les champs d'une ligne du no code)
 if(!ta.classList.contains("nc-ligne")){const groupe=creerEl("span",{className:"cc-pp"});
  const inserer=t=>window.avecSpinner(t?.length||0,()=>{if(!t||ta.readOnly||ta.disabled)return;ta.focus();
   // execCommand garde « Annuler » (Ctrl+Z) ; l'indentation est collée telle quelle
   ta._colle=true;const fait=document.execCommand("insertText",false,t);ta._colle=false;// un collage n'est pas réindenté
   if(!fait){ta.setRangeText(t,ta.selectionStart,ta.selectionEnd,"end");ta.dispatchEvent(new Event("input",{bubbles:true}))}fermer()});
  // lecture refusée (page en http, réglage du navigateur) : on colle à la main dans un pop-up, puis c'est inséré
  const aLaMain=()=>{const a=ta.selectionStart,f=ta.selectionEnd,d=boite(T.fp_coller),z=creerEl("textarea",{rows:6});z.style.width="100%";
   d.append(creerEl("p",{textContent:T.fp_coller_aide}),z,bouton(T.fp_coller,()=>{const t=z.value;d.close();ta.focus();ta.setSelectionRange(a,f);inserer(t)}),bouton(T.fermer,()=>d.close()));d.showModal();z.focus()};
  for(const [t,f] of [[T.fp_tout_selectionner,()=>{ta.focus();ta.select()}],
    [T.fp_coller,async()=>{if(ta.readOnly||ta.disabled)return;let t;try{t=await navigator.clipboard.readText()}catch(e){return aLaMain()}inserer(t)}]]){
   const b=creerEl("button",{type:"button",textContent:t});b.onpointerdown=e=>e.preventDefault();b.onclick=e=>{e.preventDefault();f()};groupe.append(b)}
  window.boutonsRamener?.(ta,groupe,inserer);
  barre.prepend(groupe)}
 const desc=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,"value");
 Object.defineProperty(ta,"value",{configurable:true,get(){return desc.get.call(this)},set(v){desc.set.call(this,v);rendre()}});
 ta.addEventListener("input",()=>{rendre();proposer()});ta.addEventListener("scroll",geometrie,{passive:true});ta.addEventListener("click",fermer);
 ta.addEventListener("blur",()=>setTimeout(()=>{if(!wrap.contains(document.activeElement))fermer()},200));
 ta.addEventListener("keydown",e=>{if(!choix)return;if(e.key=="Tab"){e.preventDefault();choix()}else if(e.key=="Escape"){e.preventDefault();fermer()}});
 new ResizeObserver(geometrie).observe(ta);rendre()}
// numéros de ligne sur tous les champs de code, sans déplacer le champ : une image de fond qui suit le défilement
function numeroterChamp(ta){const n=ta.value.split("\n").length,cs=getComputedStyle(ta),coul=ta.classList.contains("cc-ta")?ta.style.caretColor:cs.color,d=+ta.dataset.debut||1,cle=n+cs.fontSize+coul+d;
 if(ta._num!=cle){ta._num=cle;const t=parseFloat(cs.fontSize),h=t*1.5,l=String(n+d-1).length*t*.62+10;
  ta.style.lineHeight=h+"px";ta.style.paddingLeft=l+6+"px";ta.wrap="off";const haut=parseFloat(cs.paddingTop);
  let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+l+'" height="'+(haut+n*h)+'" font-family="monospace" font-size="'+t+'" fill="'+coul+'" opacity=".45" text-anchor="end">';
  for(let i=0;i<n;i++)svg+='<text x="'+(l-4)+'" y="'+(haut+i*h+h*.72)+'">'+(i+d)+'</text>';
  ta.style.backgroundImage='url("data:image/svg+xml,'+encodeURIComponent(svg+"</svg>")+'")';ta.style.backgroundRepeat="no-repeat"}
 ta.style.backgroundPosition="0 "+-ta.scrollTop+"px"}
// tout champ de code visible (spellcheck coupé) est un éditeur : couleurs et zoom, où qu'il soit
const numeroterTout=()=>document.querySelectorAll("textarea").forEach(t=>{if(t.spellcheck||!t.getClientRects().length)return;
 editeurCode(t,t.dataset.nom||"code."+(window.extCode||"py"),t.dataset.projet||"");t._zoomer();
 if(!t.classList.contains("nc-ligne"))numeroterChamp(t);t._geo()});
setInterval(numeroterTout,400);document.addEventListener("scroll",e=>{if(e.target._num)numeroterChamp(e.target)},true);document.addEventListener("input",e=>{if(e.target._num)numeroterChamp(e.target)},true);
// toucher à côté ferme : fenêtres, menus « ⋮ » et notification. Tout se décide à l'appui (le contenu peut changer avant le clic).
(()=>{let appui=null;
 const dehors=(d,e)=>{const r=d.getBoundingClientRect();return e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom};
 addEventListener("pointerdown",e=>{const ouverts=[...document.querySelectorAll("dialog[open]")],modale=ouverts.filter(d=>d.matches(":modal")).pop(),n=document.getElementById("n");
  if(n)n.hidden=true;
  appui={cible:e.target,fermer:[],menus:[...document.querySelectorAll(".sm:not([hidden])")].filter(m=>!m.parentNode.contains(e.target))};
  if(modale){if(e.target===modale&&dehors(modale,e))appui.fermer=[modale]}// fenêtre modale : seulement la plus haute, sur son fond
  else if(!e.target.closest("dialog,[popover],#n"))appui.fermer=ouverts},true);
 addEventListener("click",e=>{const a=appui;appui=null;if(!a||!e.isTrusted||e.target!==a.cible)return;// glissement ou défilement : rien
  a.fermer.forEach(d=>d.open&&d.close());
  a.menus.forEach(m=>{m.hidden=true;m.parentNode.querySelector("[aria-expanded]")?.setAttribute("aria-expanded",false)})},true)})();
</script>"""
