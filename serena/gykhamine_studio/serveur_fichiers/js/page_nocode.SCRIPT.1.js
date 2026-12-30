
function boutonCopie(texte,libelle){const b=creerEl("button",{type:"button",textContent:libelle||T.fp_copier});b.style.cssText="width:auto;margin:.15em";
 b.onclick=async()=>{b.textContent=await copier(texte())?T.fp_copie:T.echec;setTimeout(()=>b.textContent=libelle||T.fp_copier,1500)};return b}
// jumeau de widgets/logic_editor_widget.py : mêmes entrées de menu, mêmes formulaires
const PY_AJOUTS=[[T.fp_aj_if, "if"], [T.fp_aj_for, "for"], [T.fp_aj_while, "while"], [T.fp_aj_try, "try"], [T.fp_aj_match, "match"], [T.fp_aj_def, "def"], [T.fp_aj_async_def, "async_def"], [T.fp_aj_class, "class"], [T.fp_aj_with, "with"], [T.fp_aj_async_with, "async_with"], [T.fp_aj_assign, "assign"], [T.fp_aj_ann_assign, "ann_assign"], [T.fp_aj_aug_assign, "aug_assign"], [T.fp_aj_return, "return"], [T.fp_aj_raise, "raise"], [T.fp_aj_assert, "assert"], [T.fp_aj_delete, "delete"], [T.fp_aj_global, "global"], [T.fp_aj_nonlocal, "nonlocal"], [T.fp_aj_yield, "yield"], [T.fp_aj_yield_from, "yield_from"], [T.fp_aj_break_stmt, "break_stmt"], [T.fp_aj_continue_stmt, "continue_stmt"], [T.fp_aj_pass_stmt, "pass_stmt"], [T.fp_aj_leaf, "leaf"]];
// rangée de champs propre au genre ; null : le champ libre reste
function formulairePy(x,poser){const v=x.valeur,g=x.genre,l=creerEl("div");l.style.cssText="display:flex;flex-wrap:wrap;gap:.3em;align-items:center";let m,champs,modele;
 if(v.includes("\n"))return null;   // plusieurs lignes : montrées telles quelles
 if(g=="if"||g=="while")champs=[g=="if"?"SI":"TANT QUE",v],modele=a=>a;
 else if(g=="for"&&(m=v.match(/^(.*?) in ([\s\S]*)$/)))champs=["POUR",m[1],"DANS",m[2]],modele=(a,b)=>a+" in "+b;
 else if(g=="def"&&(m=v.match(/^([\w]+)\s*\(([\s\S]*)\)\s*(?:->\s*([\s\S]*?))?:?$/)))champs=["def",m[1],"(",m[2],") →",m[3]||""],modele=(n,p,r)=>n+"("+p+")"+(r?" -> "+r:"");
 else if(g=="class"&&(m=v.match(/^([\w]+)\s*(?:\(([\s\S]*)\))?:?$/)))champs=["class",m[1],"(",m[2]||"",")"],modele=(n,b)=>b?n+"("+b+")":n;
 else if(g=="with"&&(m=v.match(/^([\s\S]*?)(?: as (\w+))?$/))&&!m[1].includes(" as "))champs=["AVEC",m[1],"COMME",m[2]||""],modele=(a,b)=>b?a+" as "+b:a;
 else if(g=="leaf"&&(m=v.match(/^(return|raise)(?: ([^\n]+))?$/)))champs=[m[1]=="raise"?T.fp_nc_lever:T.fp_nc_retourner,m[2]||""],modele=a=>a?m[1]+" "+a:m[1];
 else if(g=="leaf"&&(m=v.match(/^([A-Za-z_][\w.]*) = ([^\n]+)$/)))champs=[T.fp_nc_affecter,m[1],"=",m[2]],modele=(a,b)=>a+" = "+b;
 else return null;
 const saisies=[];champs.forEach((c,i)=>{if(i%2==0){l.append(creerEl("b",{textContent:c}));return}
  const z=creerEl("textarea",{value:c,rows:1,spellcheck:false,autocapitalize:"off",wrap:"off",className:"nc-ligne"});z.style.cssText="font:calc(max(16px,var(--z,16px))*var(--zi,1)) monospace";
  z.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();z.blur()}};
  z.onchange=()=>poser(modele(...saisies.map(s=>s.value)));saisies.push(z);l.append(z)});
 return l}
// pastilles et calculatrice : la forme de NoCodeExpressionField (GTK)
function calculatrice(champ,info,utiliser){
 const d=boite(champ.libelle||T.fp_nc_calculer),rangs=creerEl("div"),termes=[],joins=[...champ.joins];d.style.width="min(40em,96vw)";d.className="nc-forme";d.append(...zoomCarte(d,"calculatrice"));
 const liste=(paires,v)=>{const s=creerEl("select");s.append(...paires.map(([a,b])=>new Option(b,a)));if(v!=null)s.value=v;return s};
 const operande=([genre,v]=["lit",""])=>{const c=creerEl("div"),noms=Object.entries(info.variables),sorte=liste([["lit",T.fp_nc_valeur],...(noms.length?[["var",T.fp_nc_variable]]:[])],genre),
   lit=creerEl("textarea",{value:genre=="lit"?v:"",rows:genre=="lit"?v.split("\n").length:1,spellcheck:false,wrap:"off"}),vari=liste(noms,genre=="var"?v:null);
  lit.style.cssText="width:100%;min-height:0;overflow-y:hidden;font-family:monospace";lit.oninput=()=>lit.rows=lit.value.split("\n").length;
  (sorte.onchange=()=>{lit.hidden=sorte.value!="lit";vari.hidden=!lit.hidden})();c.append(sorte,lit,vari);return {c,texte:()=>(sorte.value=="lit"?lit.value:vari.value).trim()}};
 const terme=([non,g,op,dr]=[false,undefined,null,null])=>{const c=creerEl("div"),ng=creerEl("input",{type:"checkbox",checked:non}),l=creerEl("label",{textContent:T.fp_nc_non}),
   a=operande(g||undefined),o=liste([["",T.fp_nc_aucun_op],...info.operateurs],op||""),b=operande(dr||undefined);
  if(termes.length){const j=liste([["and","ET"],["or","OU"]],joins[termes.length-1]||"and");c.append(j);termes[termes.length-1].suite=j}
  c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.4em;margin:.4em 0";l.prepend(ng);(o.onchange=()=>b.c.hidden=!o.value)();c.append(l,a.c,o,b.c);rangs.append(c);
  termes.push({texte:()=>(ng.checked?"not ":"")+a.texte()+(o.value?" "+o.value+" "+b.texte():"")})};
 (champ.termes.length?champ.termes:[undefined]).forEach(t=>terme(t));
 d.append(rangs,bouton("+ condition",()=>terme()),bouton(T.canal_valider,()=>{
  const v=termes.map((t,k)=>t.texte()+(k<termes.length-1?" "+t.suite.value+" ":"")).join("");d.close();utiliser(v)}),bouton(T.fermer,()=>d.close()));d.showModal()}
document.head.append(creerEl("style",{textContent:".nc-forme :is(b,span,input,textarea,select){font-size:calc((var(--z,14px) + 3px)*var(--zi,1)*var(--zn,1))!important}"}));
function formulaireGTK(x,info,poser){const l=creerEl("div",{className:"nc-forme"});l.style.cssText="display:flex;flex-wrap:wrap;gap:.3em;align-items:flex-start;min-width:0";
 if(x.titre)l.append(creerEl("b",{textContent:x.titre}));
 for(const c of x.champs){if(c.libelle)l.append(creerEl("b",{textContent:c.libelle}));
  if(c.type=="choix"){const s=creerEl("select");s.append(...c.choix.map(v=>new Option(v,v)));s.value=c.valeur;s.onchange=()=>poser(c.nom,s.value);l.append(s)}
  else if(c.type=="texte"){const n=c.valeur.split("\n").length,z=creerEl("textarea",{value:c.valeur,spellcheck:false,autocapitalize:"off"});
   z.rows=n;z.wrap="off";z.className="nc-ligne";z.style.cssText="width:100%;min-height:0;overflow-y:hidden";if(n==1&&c.nom!="bloc")z.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();z.blur()}};z.onchange=()=>poser(c.nom,z.value);l.append(z)}
  else{const v=creerEl("div"),p=creerEl("div");v.style.cssText="max-width:100%;min-width:0";p.style.cssText="display:flex;flex-wrap:wrap;gap:.25em";
   for(const [texte,genre] of c.puces){const s=creerEl("span",{textContent:texte});
    s.style.cssText="padding:.2em .6em;border-radius:1em;max-width:100%;overflow:auto;white-space:pre;background:"+({variable:"#2a7de140",operator:"#d9822b40",connector:"#8a4fd040",modifier:"#d3333340"}[genre]||"#8883");p.append(s)}
   v.append(p,bouton(T.fp_nc_calculer,()=>calculatrice(c,info,t=>poser(c.nom,t))));l.append(v)}}
 return l}
function arbreNoCode(bloc,appel,change,imports){
 const colorer=()=>{const ext={py:"py",js:"js",c:"c",sh:"sh",css:"css",html:"html"}[famille]||"py",onglet=$("nbk")&&!$("nbk").hidden?$("nbp"):$("q");window.extCode=ext;
  zone.querySelectorAll("textarea").forEach(z=>editeurCode(z,"bloc."+ext,onglet?.value||""))};
 const racine=creerEl("div"),zone=creerEl("div"),err=creerEl("p",{className:"err"});
 let code=bloc.texte,occupe=false;
 const btn=(t,titre,f)=>{const b=creerEl("button",{type:"button",textContent:t,title:titre,onclick:f});b.style.cssText="width:auto;margin:.15em";return b};
 async function faire(op){if(occupe)return;occupe=true;err.textContent="";
  try{const r=await appel(JSON.stringify({type:bloc.type,code,op}));code=r.code;famille=r.famille;info=r;change(code);zone.replaceChildren(niveau(r.arbre,[],r.ajouts));colorer();
   if(["py","js","c","sh"].includes(r.famille))zone.prepend(btn(T.fp_nc_explorer,"",()=>explorateur(r.famille,appel,(valeur,ajoutes)=>{
     ajoutes.forEach(i=>imports.add(i));faire({action:"inserer",liste:[],i:r.arbre.length,genre:"leaf",valeur})})))}
  catch(e){err.textContent=typeof e=="string"?e:T.echec}finally{occupe=false}}
 let famille="",info={};
 function ajout(liste,i,genres){if(famille=="py"){const s=creerEl("select",{className:"nc-plus",title:T.fp_nc_ajouter});s.setAttribute("aria-label",T.fp_nc_ajouter);
   s.append(new Option("+",""),...PY_AJOUTS.map((a,k)=>new Option(a[0],k)));
   s.onchange=()=>{faire({action:"inserer",liste,i,genre:PY_AJOUTS[s.value][1]})};return s}
  const s=creerEl("select",{className:"nc-plus",title:T.fp_nc_ajouter});s.setAttribute("aria-label",T.fp_nc_ajouter);
  s.append(new Option("+",""),...genres.map(g=>new Option(T["fp_nc_"+g],g)));
  s.onchange=()=>faire({action:"inserer",liste,i,genre:s.value});return s}
 const deplies=new Map();
 function carteBalise(x,i,liste,genres,agir){
  const cle=JSON.stringify([liste,i]),c=creerEl("details",{open:deplies.get(cle)??liste.length<2}),s=creerEl("summary");
  const id=x.attrs.find(a=>a[0]=="id"),cl=x.attrs.find(a=>a[0]=="class");
  s.textContent="<"+x.balise+(id&&id[1]?" #"+id[1]:"")+(cl&&cl[1]?" ."+cl[1].trim().split(/\s+/).join(" ."):"")+">";
  c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.3em .5em;margin:.3em 0;min-width:0;overflow-wrap:anywhere";
  c.ontoggle=()=>deplies.set(cle,c.open);
  const champ=(valeur,indice,propositions)=>{const z=creerEl("input",{value:valeur,placeholder:indice,spellcheck:false,autocapitalize:"off"});z.style.cssText="flex:1;min-width:0;width:auto;font-family:monospace";
    if(propositions){const l=creerEl("datalist",{id:"nc-l"+Math.random().toString(36).slice(2)});l.append(...propositions.map(v=>new Option(v,v)));z.setAttribute("list",l.id);c.append(l)}return z};
  const rang=(...e)=>{const r=creerEl("div");r.style.cssText="display:flex;gap:.3em;align-items:center;margin:.2em 0";r.append(...e);return r};
  const cat=info.catalogue||{balises:{},globaux:[]},nom=champ(x.balise,"balise",Object.keys(cat.balises)),paires=x.attrs.map(a=>[...a]);
  const poser=()=>agir("balise",{balise:nom.value,attrs:paires});
  nom.onchange=poser;c.append(s,rang("<",nom,">"),creerEl("small",{textContent:T.fp_nc_attributs}));
  const propositions=[...new Set([...(cat.balises[x.balise]||[]),...cat.globaux])],attributs=creerEl("div");
  const ligne=p=>{const a=champ(p[0],"nom",propositions),v=champ(p[1],"valeur");a.onchange=()=>{p[0]=a.value;poser()};v.onchange=()=>{p[1]=v.value;poser()};
    attributs.append(rang(a,"=",v,btn("✕",T.fp_supprimer,()=>{paires.splice(paires.indexOf(p),1);poser()})))};
  paires.forEach(ligne);
  c.append(attributs,btn("+ Attribut",T.fp_nc_ajouter,()=>{const p=["",""];paires.push(p);ligne(p)}));
  if(x.brut!==undefined){const z=creerEl("textarea",{value:x.brut,rows:Math.min(20,x.brut.split("\n").length+1),spellcheck:false,wrap:"off"});
    z.dataset.nom=x.balise=="style"?"bloc.css":"bloc.js";z.style.cssText="width:100%;box-sizing:border-box;font-family:monospace";z.onchange=()=>agir("balise",{brut:z.value});c.append(z)}
  else if(!x.vide){c.append(creerEl("small",{textContent:T.fp_nc_contenu,style:"display:block"}));
    for(const l of x.listes){const sous=creerEl("div");sous.style.cssText="margin-left:.3em;border-left:2px solid #2a7de1;padding-left:.4em";sous.append(niveau(l.noeuds,[...liste,[i,l.cle]],genres));c.append(sous)}}
  return c}
 function niveau(noeuds,liste,genres){const n=creerEl("div");
  noeuds.forEach((x,i)=>{const c=creerEl("div"),py=famille=="py",agir=(action,plus)=>faire({action,liste,i,...plus});
   const actions=creerEl("div");actions.style.cssText="display:flex;flex-wrap:wrap";actions.append(btn("▲",T.fp_nc_monter,()=>agir("deplacer",{sens:-1})),btn("▼",T.fp_nc_descendre,()=>agir("deplacer",{sens:1})),btn(T.fp_supprimer,T.fp_supprimer,()=>agir("supprimer")));
   // retours à la ligne entre deux balises : gardés dans le code, pas montrés
   if(famille=="html"&&x.genre=="text"&&!x.valeur.trim())return;
   if(x.balise!==undefined){const b=carteBalise(x,i,liste,genres,agir);actions.append(...zoomCarte(b,JSON.stringify([bloc.nom,liste,i]),"--zn"));b.append(actions);n.append(ajout(liste,i,genres),b);return}
   c.style.cssText="border-left:3px solid #2a7de1;padding:.2em .5em;margin:.2em 0;min-width:0";
   const form=py&&(x.champs?formulaireGTK(x,info,(champ,valeur)=>agir("champ",{champ,valeur})):formulairePy(x,valeur=>agir("modifier",{valeur})));
   const titre=creerEl("b",{textContent:(x.genre=="try"&&py?"ESSAYER":x.genre=="match"&&py?"SELON":form?"":T["fp_nc_"+x.genre]||x.genre)});
   c.append(titre);
   if(form)c.append(form);
   else if(x.genre=="decl"){// deux champs nommés, comme au bureau
    const css=true,k=x.valeur.indexOf(":"),saisies=(k<0?[x.valeur,""]:[x.valeur.slice(0,k),x.valeur.slice(k+1).trim()]).map((v,n)=>{
     const z=creerEl("textarea",{value:v,rows:1,spellcheck:false,autocapitalize:"off",wrap:"off",className:"nc-ligne"});
     z.style.cssText="width:100%;min-height:0;overflow-y:hidden";z.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();z.blur()}};
     z.onchange=()=>agir("modifier",{valeur:saisies[0].value+(css?": ":" ")+saisies[1].value});
     c.append(creerEl("small",{textContent:(css?[T.fp_nc_propriete,T.fp_nc_valeur]:[T.fp_nc_balise,T.fp_nc_attributs])[n],style:"display:block"}),z);return z})}
   else if(x.genre!="try"&&x.genre!="match"){const z=creerEl("textarea",{value:x.valeur,rows:x.valeur.split("\n").length+1,spellcheck:false});
    z.style.cssText="width:100%;box-sizing:border-box;overflow-y:hidden;font:calc(max(16px,var(--z,16px))*var(--zi,1)) monospace";z.onchange=()=>agir("modifier",{valeur:z.value});c.append(z)}
   actions.append(...zoomCarte(c,JSON.stringify([bloc.nom,liste,i]),"--zn"));
   c.append(actions);    // en ligne, sous l'élément
   for(const l of x.listes){const sous=creerEl("div");sous.style.marginLeft=".6em";
    if(l.cle)sous.append(creerEl("small",{textContent:l.nom}));sous.append(niveau(l.noeuds,[...liste,[i,l.cle]],genres));c.append(sous)}
   if(x.genre=="if"&&!x.listes.some(l=>l.cle=="else"||l.cle=="elif"))c.append(btn(T.fp_nc_sinon,T.fp_nc_sinon,()=>faire({action:"inserer",liste:[...liste,[i,"else"]],i:0,genre:"leaf"})));
   n.append(ajout(liste,i,genres),c)});
  n.append(ajout(liste,noeuds.length,genres));return n}
 const apercu=async()=>{const d=boite(""),titre=creerEl("b"),p=creerEl("pre",{className:"bn"}),outils=creerEl("div",{className:"actions"});d.style.width="min(46em,96vw)";
  p.style.cssText="overflow:auto;max-height:60vh;font:var(--z,14px) monospace";
  const ext={py:"py",js:"js",c:"c",sh:"sh",css:"css",html:"html"}[famille]||"py";let html;
  try{const r=await fetch("/colorer?nom=bloc."+ext,{method:"POST",headers:{"X-Code":$("c").value.trim()},body:code});if(!r.ok)throw 0;html=(await r.json()).html}
  catch(e){const x=creerEl("span",{textContent:code});html=x.innerHTML}      // sans coloration si le serveur ne répond pas
  numeroter(p,html,titre,T.fp_apercu);
  outils.append(bouton("A−",()=>zoomer(-2)),bouton("A+",()=>zoomer(2)),boutonCopie(()=>code),bouton(T.fermer,()=>d.close()));
  d.replaceChildren(titre,p,outils);d.showModal()};
 racine.append(zone,err,btn(T.fp_apercu,"",apercu));
 // un seul défilement vertical, celui de la fenêtre : un champ qui défile lui-même retient le doigt
 racine.addEventListener("input",e=>{const z=e.target;if(z.tagName=="TEXTAREA"&&!z.classList.contains("nc-ligne"))z.rows=z.value.split("\n").length+1});
 if(bloc.nc)faire(null);else{const z=creerEl("textarea",{value:code,rows:code.split("\n").length+1,spellcheck:false,wrap:"off"});
  z.style.cssText="width:100%;box-sizing:border-box;overflow-y:hidden;font:calc(max(16px,var(--z,16px))*var(--zi,1)) monospace";z.addEventListener("input",()=>{code=z.value;change(code)});zone.append(z);requestAnimationFrame(colorer)}
 return racine}
function fenetreNoCode(titre,corps,enregistrer){
 const d=boite(T.fp_nocode+" : "+titre),err=creerEl("p",{className:"err"});d.style.width="min(46em,96vw)";
 const btn=(t,f)=>creerEl("button",{type:"button",textContent:t,onclick:f});
 d.append(corps,err,btn(T.fp_nc_enregistrer,async e=>{e.target.disabled=true;
   try{await enregistrer();d.close()}catch(x){err.textContent=typeof x=="string"?x:T.echec;e.target.disabled=false}}),btn(T.fermer,()=>d.close()));
 d.showModal()}
function noCode(bloc,appel,enregistrer){let code=bloc.texte;const imports=new Set();
 fenetreNoCode(bloc.nom,arbreNoCode(bloc,appel,c=>code=c,imports),async()=>{if(code!=bloc.texte)await enregistrer(code,[...imports])})}
function noCodeFichier(nom,blocs,appel,enregistrer){
 // page HTML : un seul arbre de balises imbriquées, comme au bureau
 if(/\.(html?|xhtml)$/i.test(nom))return noCode({nom,texte:blocs.map(b=>b.texte).join(""),type:"html_file",nc:true},appel,enregistrer);
 const imports=new Set(),liste=creerEl("div"),depart=blocs.map(b=>b.texte).join(""),items=blocs.map(b=>({...b}));
 const btn=(t,titre,f)=>{const b=creerEl("button",{type:"button",textContent:t,title:titre,onclick:f});b.style.cssText="width:auto;margin:.15em";return b};
 function carte(b){const c=creerEl("details"),s=creerEl("summary",{textContent:b.nom||T.fp_nc_bloc}),outils=creerEl("div");outils.style.cssText="display:flex;flex-wrap:wrap";
  c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.3em .6em;margin:.3em 0;min-width:0;overflow-wrap:anywhere";b.vue=c;
  const bouger=sens=>{const i=items.indexOf(b),j=i+sens;if(j<0||j>=items.length)return;[items[i],items[j]]=[items[j],items[i]];dessiner()};
  outils.append(btn("↑",T.fp_nc_monter,()=>bouger(-1)),btn("↓",T.fp_nc_descendre,()=>bouger(1)),
   btn("✕",T.fp_supprimer,()=>{items.splice(items.indexOf(b),1);dessiner()}),...zoomCarte(c));
  c.append(s,outils);let lu=false;
  c.ontoggle=()=>{if(c.open&&!lu){lu=true;c.append(arbreNoCode(b,appel,x=>b.texte=x,imports))}};return c}
 function dessiner(){liste.replaceChildren(...items.map(b=>b.vue||carte(b)),
  btn("+ "+T.fp_nc_bloc,T.fp_nc_ajouter,()=>{items.push({nom:T.fp_nc_bloc,texte:"\n",type:"",nc:false});dessiner()}))}
 dessiner();
 fenetreNoCode(nom,liste,async()=>{const t=items.map((b,i)=>i<items.length-1&&b.texte&&!b.texte.endsWith("\n")?b.texte+"\n":b.texte).join("");
  if(t!=depart)await enregistrer(imports.size?(await appel(JSON.stringify({imports:[...imports],code:t}))).code:t)})}
// un seul pop-up à parcourir : chaque pas remplace le contenu, ← revient au précédent tel qu'on l'a laissé
function popNav(titre){const d=boite(titre),tete=creerEl("div"),nom=creerEl("b"),corps=creerEl("div"),pile=[];
 d.className="nav-pop";d.style.cssText+=";width:min(46em,96vw);height:85vh;padding-top:0;overflow-wrap:anywhere";
 tete.style.cssText="position:sticky;top:0;z-index:1;display:flex;gap:.4em;align-items:center;background:Canvas;padding:.5em 0;border-bottom:1px solid #8886";nom.style.cssText="flex:1;min-width:0";
 const petit=(t,label,f)=>{const b=bouton(t,f);b.title=label;b.setAttribute("aria-label",label);b.style.cssText="width:auto!important;flex:none;margin:0";return b};
 const n={d,corps,pas:0,titre:titre,
  // vue suivante : rend le bloc à remplir, même si on est revenu avant la réponse du serveur
  aller(t){pile.push({nodes:[...corps.childNodes],titre:n.titre,haut:d.scrollTop});const v=creerEl("div");n.voir(t,v);d.scrollTop=0;return v},
  voir(t,...nodes){n.pas++;n.titre=t;nom.textContent=t;corps.replaceChildren(...nodes);retour.disabled=!pile.length},
  retour(){const v=pile.pop();if(!v)return;n.voir(v.titre,...v.nodes);d.scrollTop=v.haut}};
 const retour=petit("←",T.fp_nc_retour,()=>n.retour());retour.disabled=true;nom.textContent=titre;
 tete.append(retour,nom,petit("✕",T.fermer,()=>d.close()));d.replaceChildren(tete,corps);
 // touche Échap ou retour du téléphone : d'abord la vue précédente
 d.addEventListener("cancel",e=>{if(pile.length){e.preventDefault();n.retour()}});d.showModal();return n}
const rangee=(t,f)=>{const b=bouton(t,f);b.style.cssText="display:block;width:100%;text-align:left;margin:.2em 0;overflow-wrap:anywhere";return b};
// rangée de choix (sources, langages) : le choix courant est marqué, sans liste déroulante à part
function choixPop(entrees,choisir){const r=creerEl("div");r.style.cssText="display:flex;flex-wrap:wrap;gap:.3em;margin:.4em 0";
 const boutons=entrees.map(([v,t])=>{const b=bouton(t,()=>{for(const x of boutons)x.textContent=x.dataset.t;b.textContent="● "+t;choisir(v)});b.dataset.t=t;b.style.cssText="width:auto;margin:0";return b});
 r.append(...boutons);return r}
function explorateur(famille,appel,inserer){
 const nav=popNav(T.fp_nc_explorer),d=nav.d,err=creerEl("p",{className:"err"}),sources=creerEl("div"),importes=creerEl("input",{type:"checkbox"}),racine=creerEl("div");
 let source="",tour=0;
 const lab=(t,w)=>{const l=creerEl("label",{textContent:t});l.append(w);return l};
 const env=async x=>{err.textContent=T.attente;try{const r=await appel(JSON.stringify({famille,explorer:x}));err.textContent="";return r}catch(e){err.textContent=typeof e=="string"?e:T.echec}};
 function liste(cible,ops){const cherche=creerEl("input",{placeholder:T.fp_nc_chercher}),zone=creerEl("div");
  const filtres=()=>ops.filter(o=>o.nom.toLowerCase().includes(cherche.value.toLowerCase()));
  cherche.oninput=()=>zone.replaceChildren(...filtres().slice(0,200).map(o=>rangee((o.explorer?"▸ ":"• ")+o.nom,()=>voir(o))));
  cible.replaceChildren(cherche,boutonCopie(()=>filtres().map(o=>o.nom).join("\n"),T.fp_copier_liste),zone);cherche.oninput()}
 async function charger(){const n=++tour,dans=creerEl("div");racine.replaceChildren(sources,lab(T.fp_nc_importes,importes),dans);
  const r=await env({action:"liste",source,importes:importes.checked});if(r&&n==tour)liste(dans,r.ops)}
 async function voir(o){const pas=nav.pas;
  if(o.explorer||o.commande){const r=await env({action:"ouvrir",id:o.id});if(!r||pas!=nav.pas)return;if(o.explorer)return liste(nav.aller(o.nom),r.ops);o=r.ops[0]}
  const detail=nav.aller(o.nom),valeurs={},opts={},champ=(cible,cle,t,type="text")=>{const w=creerEl(type=="area"?"textarea":"input");if(type!="area")w.type=type;
    w.oninput=w.onchange=()=>cible[cle]=type=="checkbox"?(w.checked?(cible==valeurs?"true":true):""):w.value;detail.append(lab(t,w));return w};
  detail.append(creerEl("code",{textContent:o.signature}));
  const doc=creerEl("pre",{textContent:o.doc});doc.style.cssText="white-space:pre-wrap";detail.append(doc);
  for(const p of o.params){const w=champ(valeurs,p.nom,p.nom+(p.requis?" *":"")+(p.type?" : "+p.type:""),p.type=="bool"?"checkbox":"text");w.placeholder=p.defaut;w.title=p.aide;
   if(p.aide)detail.append(creerEl("small",{textContent:p.aide}))}
  champ(opts,"assign_to",T.fp_nc_resultat);
  if(o.langage=="command"){if(famille=="py"){detail.append(choixPop([["subprocess","subprocess"],["os.system","os.system"]],v=>opts.backend=v));champ(opts,"stdin",T.fp_nc_entrees,"area");champ(opts,"capture",T.fp_nc_capturer,"checkbox")}}
  else{champ(opts,"reference",T.fp_nc_reference,"checkbox");champ(opts,"bound_object",T.fp_nc_objet);
   if(famille=="py"){champ(opts,"import_alias",T.fp_nc_alias);champ(opts,"import_as_symbol",T.fp_nc_direct,"checkbox")}}
  const poser=async methode=>{const r=await env({action:"appel",id:o.id,valeurs,options:opts,methode});if(r){d.close();inserer(r.code,r.imports)}};
  detail.append(rangee(T.fp_nc_inserer,()=>poser(false)));if(famille=="py")detail.append(rangee(T.fp_nc_methode,()=>poser(true)));
  detail.append(boutonCopie(()=>[o.nom,o.signature,o.doc,...o.params.map(p=>p.nom+(p.type?" : "+p.type:"")+(p.aide?" — "+p.aide:""))].filter(Boolean).join("\n")))}
 importes.onchange=charger;nav.corps.before(err);nav.voir(T.fp_nc_explorer,racine);
 env({action:"sources"}).then(r=>{if(!r)return;sources.append(choixPop(r.sources.map(v=>[v,T["fp_nc_src_"+v]]),v=>{source=v;charger()}));sources.querySelector("button")?.click()})}
