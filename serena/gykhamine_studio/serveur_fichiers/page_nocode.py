"""Vue no code de la page : arbre de nœuds d'un bloc (ajouter, modifier, déplacer, supprimer)."""

SCRIPT = r"""<script>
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
</script>"""

SCRIPT = SCRIPT[:-len("</script>")] + r"""
async function livreDocstrings(appel,ouvrir){
 const d=boite(T.fp_livre),tete=creerEl("div"),etat=creerEl("p"),corps=creerEl("div"),cherche=creerEl("input");
 d.style.width="min(46em,96vw)";d.style.overflowWrap="anywhere";let i=0,som=false,tour=0,L={},r;
 const btn=(t,f)=>{const b=creerEl("button",{type:"button",textContent:t,onclick:f});b.style.cssText="width:auto;margin:.15em;overflow-wrap:anywhere;max-width:100%";return b};
 const f=(c,...a)=>a.reduce((s,v,k)=>s.replace("{"+k+"}",v),L[c]||"");
 async function charger(relire){const n=++tour;etat.textContent=L.scanning||T.attente;
  try{const x=await appel({filtre:cherche.value,page:i,...(relire?{relire:1}:{})});if(n!=tour)return;r=x;L=r.textes;i=r.i;afficher()}
  catch(e){etat.textContent=typeof e=="string"?e:T.echec}}
 const aller=n=>{i=n;som=false;charger()};
 function afficher(){cherche.placeholder=L.search_ph;
  etat.textContent=f("summary",r.docstrings,r.sommaire.length)+(r.ignores?" · "+f("skipped",r.ignores):"");
  tete.replaceChildren(btn(L.btn_toc,()=>{som=!som;afficher()}),btn("‹ "+L.btn_prev,()=>aller(Math.max(0,i-1))),btn(L.btn_next+" ›",()=>aller(Math.min(r.n-1,i+1))),btn(L.btn_refresh,()=>charger(true)),creerEl("small",{textContent:r.n?f("page_fmt",i+1,r.n):""}));
  if(som){corps.replaceChildren(boutonCopie(()=>r.sommaire.map(([rel,p,n])=>rel+" — "+f("toc_count",n)+" — "+f("toc_page",p+1)).join("\n")),...r.sommaire.map(([rel,p,n])=>{const b=btn(rel+" — "+f("toc_count",n)+" — "+f("toc_page",p+1),()=>aller(p));b.style.display="block";return b}));return}
  const pg=r.page;if(!pg){corps.replaceChildren(creerEl("p",{textContent:cherche.value?L.no_match:L.empty}));return}
  const entree=e=>[e.name+e.sig+" ("+f("line_fmt",e.line)+")",e.doc].join("\n");
  corps.replaceChildren(creerEl("h3",{textContent:pg.rel}),boutonCopie(()=>[pg.rel,...pg.entrees.map(entree)].join("\n\n")));
  if(pg.parties>1)corps.append(creerEl("small",{textContent:f("part_fmt",pg.partie,pg.parties)}));
  for(const e of pg.entrees){const c=creerEl("div"),p=creerEl("p",{textContent:e.doc}),long=e.doc.length>600;
   c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.4em .6em;margin:.4em 0;min-width:0";p.style.whiteSpace="pre-wrap";
   c.append(creerEl("small",{textContent:L["kind_"+e.kind]+" · "+f("line_fmt",e.line)+" "}),creerEl("b",{textContent:e.name}),creerEl("code",{textContent:e.sig}),p);
   if(long){let tout=false;p.textContent=e.doc.slice(0,600)+"…";const b=btn(L.more,()=>{tout=!tout;p.textContent=tout?e.doc:e.doc.slice(0,600)+"…";b.textContent=tout?L.less:L.more});c.append(b)}
   c.append(boutonCopie(()=>entree(e)),btn(L.btn_open,()=>{d.close();ouvrir(pg.rel,e.line,false)}),btn(L.btn_open_block,()=>{d.close();ouvrir(pg.rel,e.line,true)}));corps.append(c)}
  d.scrollTop=0}
 let minuterie;cherche.oninput=()=>{clearTimeout(minuterie);minuterie=setTimeout(()=>{i=0;som=false;charger()},300)};
 d.append(cherche,tete,etat,corps,btn(T.fermer,()=>d.close()));d.showModal();await charger()}
</script>"""

SCRIPT = SCRIPT[:-len("</script>")] + r"""
async function manuelSerena(appel){
 const d=boite(T.fp_serena),etat=creerEl("p",{textContent:T.attente}),cherche=creerEl("input",{placeholder:T.fp_nc_chercher}),zone=creerEl("div");
 d.style.width="min(52em,96vw)";d.style.overflowWrap="anywhere";
 const pre=t=>{const p=creerEl("pre",{textContent:t});p.style.cssText="white-space:pre-wrap";return p};
 const env=async serena=>{try{const r=await appel({serena});etat.textContent="";return r}catch(e){etat.textContent=typeof e=="string"?e:T.echec}};
 const tout=creerEl("button",{type:"button",textContent:"↓ "+T.fp_serena_tout,onclick:async()=>{const r=await env("tout");if(!r)return;
  const a=creerEl("a",{href:URL.createObjectURL(new Blob([r.texte],{type:"text/markdown"})),download:"DOC_SERENA.md"});a.click();URL.revokeObjectURL(a.href)}});
 const copieTout=creerEl("button",{type:"button",textContent:T.fp_copier_tout,onclick:async()=>{const r=await env("tout");if(!r)return;
  copieTout.textContent=await copier(r.texte)?T.fp_copie:T.echec;setTimeout(()=>copieTout.textContent=T.fp_copier_tout,1500)}});
 d.append(etat,tout,copieTout,zone,creerEl("button",{type:"button",textContent:T.fermer,onclick:()=>d.close()}));d.showModal();
 const r=await env("accueil");if(!r)return;
 const liste=r.modules.map(m=>{const x=creerEl("details"),corps=creerEl("div");x.append(creerEl("summary",{textContent:"serena."+m}),corps);
  x.ontoggle=async()=>{if(!x.open||corps.firstChild)return;const f=await env(m);if(f&&!corps.firstChild)corps.append(boutonCopie(()=>f.texte),pre(f.texte))};return x});
 cherche.oninput=()=>liste.forEach((x,i)=>x.hidden=!r.modules[i].toLowerCase().includes(cherche.value.toLowerCase()));
 zone.append(boutonCopie(()=>r.texte),pre(r.texte),cherche,...liste)}
async function manuelSysteme(appel){
 const nav=popNav(T.fp_manuel),etat=creerEl("p"),racine=creerEl("div"),contenu=creerEl("div");let tour=0;
 const env=async(manuel,p)=>{etat.textContent=T.attente;try{const r=await appel({manuel,...p});etat.textContent="";return r}catch(e){etat.textContent=typeof e=="string"?e:T.echec}};
 const carte=(titre,corps)=>{const c=creerEl("div"),p=creerEl("pre",{textContent:corps});c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.4em .6em;margin:.4em 0;min-width:0";
  p.style.cssText="white-space:pre-wrap;margin:.2em 0";if(titre)c.append(creerEl("b",{textContent:titre}));c.append(p,boutonCopie(()=>[titre,corps].filter(Boolean).join("\n")));return c};
 function pages(cible,elements,rendre){let n=0;const zone=creerEl("div"),plus=rangee(T.fp_manuel_suite,()=>suite());
  function suite(){zone.append(...elements.slice(n,n+=60).map(rendre));plus.style.display=n<elements.length?"block":"none"}cible.replaceChildren(zone,plus);suite()}
 function filtrable(cible,elements,texte,rendre){const c=creerEl("input",{placeholder:T.fp_nc_chercher}),zone=creerEl("div"),filtres=()=>elements.filter(x=>texte(x).toLowerCase().includes(c.value.toLowerCase()));
  c.oninput=()=>pages(zone,filtres(),rendre);cible.replaceChildren(c,boutonCopie(()=>filtres().map(texte).join("\n"),T.fp_copier_liste),zone);c.oninput()}
 async function lire(o,cible,doc){const r=await env("lire",{id:o.id,...(doc?{doc}:{})});if(!r)return;
  const t=creerEl("div"),docs=r.docs?.length>1?choixPop(r.docs.map(x=>[x,x]),x=>lire(o,cible,x)):"";
  if(docs)[...docs.children].forEach(b=>{if(b.dataset.t==r.doc)b.textContent="● "+r.doc});
  cible.replaceChildren(docs,t);
  if(r.blocs.length){pages(t,r.blocs,([a,b])=>carte(a,b));cible.insertBefore(boutonCopie(()=>[o.nom,...r.blocs.map(x=>x.filter(Boolean).join("\n"))].join("\n\n"),T.fp_copier_tout),t)}else t.textContent=T.fp_manuel_vide}
 // un module : sa documentation repliée puis son contenu ; une fonction : sa documentation
 function element(o){return rangee((o.explorer?"▸ ":"• ")+o.nom,async()=>{const v=nav.aller(o.nom);
  if(!o.explorer)return lire(o,v);
  const doc=creerEl("details"),texte=creerEl("div"),membres=creerEl("div");doc.append(creerEl("summary",{textContent:T.fp_doc_nb}),texte);v.append(doc,membres);
  doc.ontoggle=()=>{if(doc.open&&!texte.firstChild)lire(o,texte)};
  const r=await env("ouvrir",{id:o.id});if(r)filtrable(membres,r.ops,x=>x.nom,element)})}
 async function source(s){const n=++tour;contenu.replaceChildren();const r=await env("liste",{source:s});if(r&&n==tour)filtrable(contenu,r.ops,x=>x.nom,element)}
 async function paquets(){const n=++tour;contenu.replaceChildren();const r=await env("paquets");if(!r||n!=tour)return;
  filtrable(contenu,r.paquets,x=>x.nom,p=>rangee(p.nom,async()=>{const v=nav.aller(p.nom),x=await env("paquet",{id:p.id});if(!x)return;
   const lignes=l=>Array.isArray(l)?l.map(y=>typeof y=="string"?y:Object.values(y).join("  ")).join("\n"):String(l);
   v.replaceChildren(carte("",lignes(x.info)),carte(T.fp_manuel_docs,lignes(x.docs)),carte(T.fp_manuel_fichiers,lignes(x.fichiers)))}))}
 function mots(langages){tour++;const liste=creerEl("div");
  const choix=choixPop(langages,async langage=>{const n=++tour,r=await env("mots",{langage});if(r&&n==tour)filtrable(liste,r.mots,x=>x.mot+" "+x.sens+" "+x.usage,x=>carte(x.mot,[x.sens,x.usage,...x.equivalents].join("\n")))});
  contenu.replaceChildren(choix,liste);choix.querySelector("button")?.click()}
 // Serena : tous ses modules, lus dans le code (même référence que le bouton Serena)
 async function serena(){const n=++tour;contenu.replaceChildren();etat.textContent=T.attente;
  try{const r=await appel({serena:"accueil"});etat.textContent="";if(n!=tour)return;
   filtrable(contenu,r.modules,m=>"serena."+m,m=>rangee("• serena."+m,async()=>{const v=nav.aller("serena."+m);
    try{const f=await appel({serena:m}),p=creerEl("pre",{textContent:f.texte});p.style.cssText="white-space:pre-wrap";v.replaceChildren(boutonCopie(()=>f.texte),p)}
    catch(e){etat.textContent=typeof e=="string"?e:T.echec}}))}
  catch(e){etat.textContent=typeof e=="string"?e:T.echec}}
 nav.corps.before(etat);nav.voir(T.fp_manuel,racine);
 const r=await env("accueil");if(!r)return;
 const onglets=choixPop([["py_installed","Python"],["serena","Serena"],["commands_path",T.fp_nc_src_commands_path],...(r.rpm?[["paquets",T.fp_manuel_paquets]]:[]),["mots",T.fp_manuel_mots]],
  v=>v=="serena"?serena():v=="paquets"?paquets():v=="mots"?mots(r.langages):source(v));
 racine.append(onglets,contenu);onglets.querySelector("button").click()}
</script>"""

SCRIPT = SCRIPT[:-len("</script>")] + r"""
(()=>{const zone=$("nbc");if(!zone)return;const projet=$("nbp"),nomf=$("nbf");let cellules=[],actif=null,empreinte="",garde=null,script="",scriptE="";
 const requete=async(route,params,corps)=>{const r=await fetch(route+"?"+new URLSearchParams({projet:projet.value,...params}),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});
  if(!r.ok)throw await r.text()||T.echec+" (HTTP "+r.status+")";return r.json()};
 const btn=(t,f,titre)=>{const b=creerEl("button",{type:"button",textContent:t,title:titre||t,onclick:f});b.style.cssText="width:auto;display:inline-block;margin:.15em";return b};
 const donnees=()=>cellules.map(c=>({type:c.type,code:c.code,sorties:c.brut,numero:c.numero,meta:c.meta,canal:c.canal,fichiers:c.fichiers,liens:c.liens}));
 // cellules ET retours gardés : ils reviennent au rechargement
 const garder=()=>{montrerScript();try{sessionStorage.setItem("carnet2f",JSON.stringify({projet:projet.value,fichier:nomf.value,empreinte,garde,script,scriptE}));sessionStorage.setItem("carnet2",JSON.stringify(donnees()))}catch(e){noter(T.fp_nb_trop,false)}};
 // HTML déjà nettoyé par le serveur (html_sure)
 const rendu=html=>{const d=creerEl("div",{innerHTML:html});d.style.cssText="overflow:auto;max-height:50vh;min-width:0";
  d.querySelectorAll("table").forEach(t=>t.style.borderCollapse="collapse");d.querySelectorAll("td,th").forEach(x=>x.style.cssText="border:1px solid #8886;padding:.15em .4em");
  d.querySelectorAll("img").forEach(i=>i.style.maxWidth="100%");return d};
 async function apercu(c){if(!c.apercu.hidden){c.apercu.hidden=true;c.champ.hidden=false;c.bascule.textContent=T.fp_apercu;return}
  try{const r=await requete("/nb",{},JSON.stringify({action:"markdown",code:c.code}));c.apercu.replaceChildren(rendu(r.html));c.apercu.hidden=false;c.champ.hidden=true;c.bascule.textContent=T.fp_editer}
  catch(e){noter(typeof e=="string"?e:T.echec,false)}}
 // fichier rendu : la même carte que « À télécharger » et le canal (type, nom, taille, ↓)
 const fichierRendu=(c,[n,url,taille])=>{const i=n.lastIndexOf("/"),a=carte({nom:n.slice(i+1),url,taille:taille||0,detail:i<0?"":n.slice(0,i)});
  if(taille==null)a.querySelector("small").textContent=i<0?"":n.slice(0,i);a.querySelector("b").style.overflowWrap="anywhere";
  // lu par la page puis enregistré : le gestionnaire du téléphone refuse parfois le lien direct (certificat local) ; au-delà de 100 Mo, lien direct
  if((taille||0)<104857600)a.onclick=async e=>{e.preventDefault();const w=attente(T.fp_telecharger+" : "+a.download);
   try{let r=await fetch(url);
    if(r.status==403){   // lien signé avant un redémarrage du serveur : on en redemande un
     const textes=c.brut.map(o=>({output_type:o.output_type,text:o.text,data:{"text/plain":o.data?.["text/plain"]}}));
     const neuf=await requete("/nb",{projet:new URL(url,location.href).searchParams.get("projet")||projet.value},JSON.stringify({action:"liens",sorties:textes,canal:c.canal}));
     c.liens=neuf.liens||[];c.fichiers=neuf.fichiers||[];garder();
     const f=[...c.liens,...c.fichiers].find(f=>f[0]==n);if(!f)throw 404;url=f[1];a.href=url;r=await fetch(url)}
    if(!r.ok)throw r.status;const u=URL.createObjectURL(await r.blob());creerEl("a",{href:u,download:a.download}).click();setTimeout(()=>URL.revokeObjectURL(u),60000)}
   catch(x){noter(T.echec+" ("+(typeof x=="number"?x:x.message||x)+")",false,12000)}finally{w.fin()}};
  return a};
 // zoom du retour seul (boutons ou pincement à deux doigts), gardé avec la cellule
 function zoomer(c,z){const n=Math.round(Math.min(4,Math.max(.5,z))*100)/100;c.meta={...(c.meta||{}),gs_zoom_retour:n};appliquerZoom(c)}
 function appliquerZoom(c){const n=c.meta?.gs_zoom_retour||1,s=c.sortie;s.style.setProperty("--zr",n);s.style.overflow=n>1?"auto":"";s.style.touchAction="pan-x pan-y";
  s.querySelectorAll(":scope>div:not(.nb-actions)>*").forEach(e=>e.style.zoom=n);
  s.querySelectorAll(":scope>img").forEach(i=>{const regler=()=>{if(n==1){i.style.width="auto";i.style.maxWidth="100%";return}
    if(!i.dataset.l)i.dataset.l=i.offsetWidth;i.style.maxWidth="none";i.style.width=i.dataset.l*n+"px"};i.complete?regler():i.onload=regler});
  const t=s.querySelector("[data-zoom]");if(t)t.textContent=Math.round(n*100)+" %"}
 function pincement(c){if(c.pince)return;c.pince=true;let d0=0,z0=1;const ecart=e=>Math.hypot(e.touches[0].clientX-e.touches[1].clientX,e.touches[0].clientY-e.touches[1].clientY);
  c.sortie.addEventListener("touchstart",e=>{if(e.touches.length==2){d0=ecart(e);z0=c.meta?.gs_zoom_retour||1}},{passive:true});
  c.sortie.addEventListener("touchmove",e=>{if(e.touches.length==2&&d0){e.preventDefault();zoomer(c,z0*ecart(e)/d0)}},{passive:false});
  c.sortie.addEventListener("touchend",e=>{if(e.touches.length<2&&d0){d0=0;garder()}})}
 function retours(c){const texte=v=>Array.isArray(v)?v.join(""):v||"",propre=t=>t.replace(/\x1b\[[0-9;]*[A-Za-z]/g,"").replace(/\r\n/g,"\n").replace(/[^\n]*\r(?!\n|$)/g,"");
  c.sortie.replaceChildren(...(c.numero?[creerEl("small",{textContent:"Out ["+c.numero+"]"})]:[]),...c.brut.map(o=>{const d=o.data||{};
   if(o.rendu)return rendu(o.rendu);
   if(d["image/jpeg"])return creerEl("img",{src:"data:image/jpeg;base64,"+texte(d["image/jpeg"]),style:"width:auto;height:auto;max-width:100%;display:block"});
   if(d["image/png"])return creerEl("img",{src:"data:image/png;base64,"+texte(d["image/png"]),style:"width:auto;height:auto;max-width:100%;display:block"});
   const err=o.output_type=="error",p=creerEl("pre",{textContent:propre(o.affiche||texte(o.text)||(o.traceback||[]).join("\n")||texte(d["text/plain"])),className:err?"err":""});
   p.style.cssText="white-space:pre;overflow:auto;max-height:50vh;margin:.5em 0;border:1px solid #8886;border-left:3px solid "+(err?"#d33":"#2a7de1")+";border-radius:.6em;padding:.4em .6em;font:calc(var(--z,14px)*var(--zi,1)*var(--zr,1))/1.5 monospace";return p}));
  c.sortie.querySelectorAll("img").forEach((img,i)=>{const type=/^data:image\/(png|jpe?g|gif|webp)/.exec(img.getAttribute("src")||"");if(!type)return;
   img.after(btn("↓ "+T.fp_telecharger,()=>creerEl("a",{href:img.src,download:"cellule-"+(c.numero||0)+"-image-"+(i+1)+"."+type[1]}).click()))});
  c.sortie.append(...(c.liens||[]).map(f=>fichierRendu(c,f)));
  // les boutons du retour sur une rangée, comme ceux de la cellule
  const actions=creerEl("div",{className:"nb-actions"});actions.style.cssText="display:flex;flex-wrap:wrap;align-items:center";
  if(c!=cellules[cellules.length-1]&&c.brut.length&&c.brut.some(o=>/NameError/.test(o.ename||texte(o.text)||(o.traceback||[]).join(""))||/NameError/.test(o.rendu||"")))
   actions.append(btn("▶▶ "+T.fp_nb_jusquici,()=>enchainer(cellules.slice(0,cellules.indexOf(c)+1))));
  if(c.brut.length||(c.liens||[]).length)actions.append(btn("✕ "+T.fp_nb_effacer_un,()=>{if(actif==c)return noter(T.occupe,false);c.brut=[];c.liens=[];c.fichiers=null;c.canal=null;c.numero=0;retours(c);garder()}));
  if(c.brut.length)actions.append(boutonCopie(()=>[...c.sortie.querySelectorAll("pre,table")].map(p=>p.textContent).join("\n")));
  if(c.brut.length){const pas=f=>{zoomer(c,(c.meta?.gs_zoom_retour||1)*f);garder()};
   const t=btn("100 %",()=>{zoomer(c,1);garder()});t.dataset.zoom=1;actions.append(btn("A−",()=>pas(.8)),t,btn("A+",()=>pas(1.25)))}
  api(c,actions);if(actions.children.length)c.sortie.append(actions);pincement(c);appliquerZoom(c)}
 let refuse="";      // nom que l'utilisateur n'a pas voulu remplacer : plus de question à chaque exécution
 async function sauver(dire){try{const r=await requete("/nb",{},JSON.stringify({action:"sauver",fichier:nomf.value,empreinte,cellules:donnees(),garde,script}));
   nomf.value=r.fichier;empreinte=r.empreinte;garder();noterPropre();listerNb();if(dire)noter(T.fp_enregistre+" : "+r.fichier+(/[.]pyw?$/i.test(r.fichier)?"":" · notebook_script/"));window.majArbre?.()}
  catch(e){const nom=nomf.value.trim();
   if(e!=T.fp_existe||!nom)return noter(typeof e=="string"?e:T.echec,false,12000);
   // le fichier existe mais la page a perdu son lien avec lui : on le met à jour, avec accord
   if(!dire&&refuse==nom)return;
   if(!await demander(nom+" : "+e+". "+T.fp_remplacer+" ?")){refuse=nom;return}
   try{empreinte=(await requete("/nb",{},JSON.stringify({action:"ouvrir",fichier:/[.](ipynb|pyw?)$/i.test(nom)?nom:nom+".ipynb"}))).empreinte}catch(x){return noter(typeof x=="string"?x:T.echec,false,12000)}
   await sauver(dire)}}
 // script du projet mis à jour directement, sans enregistrer les cellules dans le notebook
 const boutonsScript=[0,1].map(()=>{const b=btn("",()=>ecrireScript());b.style.cssText="display:block;width:100%";b.hidden=true;return b});
 const enScript=()=>/[.]pyw?$/i.test(nomf.value);
 function montrerScript(){const s=enScript()?nomf.value:script;for(const b of boutonsScript){b.hidden=!s;b.textContent=T.fp_nb_maj_script+" : "+s}}
 async function ecrireScript(remplacer,choisi){if(enScript())return sauver(true);
  let cible=choisi||script;
  if(!cible){cible=await demander(T.fp_nb_chemin_script,(nomf.value.trim().replace(/[.]ipynb$/i,"")||"script")+".py");if(!cible?.trim())return}
  try{const r=await requete("/nb",{},JSON.stringify({action:"script",cible,remplacer:!!remplacer,empreinte_script:cible==script?scriptE:"",fichier:nomf.value,empreinte,cellules:donnees()}));
   script=r.script;scriptE=r.empreinte_script;if(r.empreinte)empreinte=r.empreinte;garder();noterPropre();listerNb();noter(T.fp_enregistre+" : "+script);window.majArbre?.()}
  catch(e){if((e==T.fp_existe||e==T.fp_conflit)&&!remplacer){if(await demander(cible+" : "+e+". "+T.fp_remplacer+" ?"))await ecrireScript(true,cible)}
   else noter(typeof e=="string"?e:T.echec,false,12000)}}
 // retours de l'API : page, fichiers du canal, journal
 function api(c,actions){if(!c.canal)return;
  const page=(c.fichiers||[]).find(f=>f[0].endsWith(".page.html"));
  c.sortie.append(...(c.fichiers||[]).filter(f=>f!=page).map(f=>fichierRendu(c,f)));
  if(page)actions.append(btn(T.fp_nb_page,()=>{garder();location.assign(page[1]+"&page=1")}))}
 // input() de la cellule : texte, oui/non, ou fichier (arbre du projet, envoi depuis l'appareil, chemin) comme dans le canal
 function questionnerCellule(c,q){if(q.genre=="appareil"){c.demandeAppareil=q;return SerenaAppareil.ouvrir(q,{cle:"nb"+c.numero,
   lire:async()=>({fini:actif!==c,demande:c.demandeAppareil}),envoyer:async(nom,blob)=>(await canalAppel({action:"envoyer",projet:projet.value,nom},blob)).chemin,
   repondre:(n,valeur)=>requete("/nb",{},JSON.stringify({action:"repondre",n,valeur}))})}
  if(c.question?.n==q.n)return;c.question?.d.close();const d=boite(q.invite||T.canal_question);c.question={n:q.n,d};
  d.append(commandes());
  const repondre=async v=>{try{await requete("/nb",{},JSON.stringify({action:"repondre",n:q.n,valeur:v}));d.close()}catch(e){noter(typeof e=="string"?e:T.echec,false)}};
  if(q.genre=="oui_non")d.append(bouton(T.canal_oui,()=>repondre(q.oui)),bouton(T.canal_non,()=>repondre(q.non)));
  else if(q.genre=="chemin")d.append(zoneFichier(projet.value,repondre,q.invite||""));
  else{const f=creerEl("form"),s=creerEl("input",{type:q.secret?"password":"text",autocomplete:"off",autocapitalize:"none",spellcheck:false});f.append(s,creerEl("button",{textContent:T.canal_valider}));f.onsubmit=e=>{e.preventDefault();repondre(s.value)};d.append(f)}
  // téléphone : le panneau couvre les cellules, on le referme pour laisser voir la question
  if(matchMedia("(max-width:55.99em)").matches){$("nbk").classList.remove("nb-cote");$("nbvolet")?.setAttribute("aria-expanded",false)}
  d.classList.add("integre");c.vue.append(d);d.show();d.scrollIntoView({block:"nearest"})}
 // cellule en cours : laquelle, la voir, la sauter, ou tout arrêter
 let chaine=null;
 const interrompre=()=>requete("/nb",{},JSON.stringify({action:"interrompre"})).catch(()=>{});
 function sauter(){if(!actif)return;actif.saut=true;actif.question?.d.close();interrompre()}
 function toutArreter(){if(chaine)chaine.stop=true;sauter()}
 const commandes=()=>{const z=creerEl("div");z.style.cssText="display:flex;flex-wrap:wrap;gap:.4em";z.append(btn("⏭ "+T.fp_nb_sauter,sauter),btn("⏹ "+T.fp_nb_tout_arreter,toutArreter));return z};
 let suivi=null,suivie=null;
 function montrerSuivi(c){if(!suivi){suivi=creerEl("div",{id:"nbsuivi",hidden:true});
    suivi.style.cssText="position:fixed;top:var(--nbhaut,0px);left:.5em;right:.5em;margin:0 auto;max-width:34em;z-index:4;background:Canvas;color:CanvasText;border:1.5px solid rgb(88,128,184);border-radius:.8em;padding:.4em .6em;box-shadow:0 4px 14px #0006";
    const texte=creerEl("b"),z=commandes();z.prepend(btn(T.fp_nb_voir,()=>suivie?.vue.scrollIntoView({block:"center"})));suivi.append(texte,z);$("nbk").append(suivi)}
  if(suivie)suivie.vue.style.outline="";suivie=c;suivi.hidden=!c;
  if(c){suivi.firstChild.textContent=T.canal_cours+" : "+T.fp_nb_cellule+" "+(cellules.indexOf(c)+1)+" / "+cellules.length;c.vue.style.outline="2px solid rgb(88,128,184)"}}
 async function enchainer(liste){if(actif||chaine)return noter(T.occupe,false);const moi=chaine={stop:false};
  try{for(const x of liste){if(moi.stop||!await lancer(x))break}}finally{chaine=null}}
 async function lancer(c){c.liens=[];if(c.type=="markdown"&&c.code.trim()&&c.apercu.hidden)await apercu(c);if(!["code","commande"].includes(c.type)||!c.code.trim())return true;if(actif)return false;actif=c;c.canal=null;
   // même spinner et même barre que les autres traitements de la page
   const w=attente(T.canal_cours+" : "+(nomf.value||"Notebook")+" · "+(cellules.indexOf(c)+1));w.executer();w.arretable(toutArreter);
   c.saut=false;montrerSuivi(c);
  try{await sauver();if(c.saut){c.sortie.textContent=T.fp_nb_sautee;return !chaine?.stop}let r=await requete("/nb",{},JSON.stringify({action:"executer",type:c.type,code:c.code,fichier:nomf.value,
     imports:cellules.filter(x=>x!==c&&x.type=="code"&&x.code.trim()).map(x=>x.code)}));
   window.suivreCanal?.();      // la cellule apparaît dans le canal dès son départ
   for(;;){window.SerenaVoix?.attendre(r.canal);c.numero=r.numero;c.brut=r.brut;retours(c);if(!r.cours)break;if(c.saut)interrompre();else if(r.demande)questionnerCellule(c,r.demande);c.sortie.prepend(creerEl("small",{textContent:T.attente+" "}));
    await new Promise(f=>setTimeout(f,600));r=await requete("/nb",{},JSON.stringify({action:"etat"}))}
   window.SerenaVoix?.attendre(r.canal);c.canal=r.canal;c.fichiers=r.fichiers;c.liens=r.liens;retours(c);await sauver();
   if(c.saut){c.sortie.prepend(creerEl("small",{textContent:T.fp_nb_sautee}));return !chaine?.stop}      // sautée : la suite continue
   const page=(c.fichiers||[]).find(f=>f[0].endsWith(".page.html"));
   if(page){garder();location.assign(page[1]+"&page=1")}      // envoyer_page() : ouverte directement
   else if(c.canal)window.suivreCanal?.();      // pour parler()
   return !r.sorties.some(o=>o.erreur)}
  catch(e){c.sortie.textContent=typeof e=="string"?e:T.echec+" : "+(e?.message||e);return false}finally{w.fin();actif=null;c.question?.d.close();c.question=null;montrerSuivi(null)}}
 const dessiner=()=>{zone.replaceChildren(...cellules.map(c=>c.vue));cellules.forEach(c=>c.entete());cellules.forEach(c=>c.monter());cellules.forEach((c,i)=>c.debut.style.display=i==cellules.length-1?"inline-block":"none")};
 function ajouter(d={},rang=cellules.length){const c={type:d.type||"code",code:d.code||"",brut:d.sorties||[],numero:d.numero||0,meta:d.meta,canal:d.canal,fichiers:d.fichiers,liens:d.liens},
   v=c.vue=creerEl("div"),z=creerEl("textarea",{value:c.code,spellcheck:false,autocapitalize:"off",wrap:"off"});c.sortie=creerEl("div");
  v.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.4em;margin:.5em 0;min-width:0";z.style.cssText="width:100%;box-sizing:border-box;font:calc(var(--z,14px)*var(--zi,1)) monospace";
  // en-tête : numéro, type et nombre de lignes, tenu à jour pendant la saisie
  c.entete=()=>{const t=c.code.replace(/\n+$/,"");const de=c.type=="markdown"&&c.meta?.metadata?.serena_docstring?.dans;
   c.titre.textContent=(cellules.indexOf(c)+1)+" · "+(t?t.split("\n").length:0)+" l."+(de?" · docstring : "+de:"")};
  const taille=()=>{z.rows=Math.max(3,z.value.split("\n").length+1);c.entete()},poser=x=>{c.code=z.value=x;taille();garder()};z.oninput=()=>{c.code=z.value;taille();garder()};
  c.monter=()=>{if(c.type=="code"){editeurCode(z,"cellule.py",projet.value);
   z._avant=()=>cellules.slice(0,cellules.indexOf(c)).filter(x=>x.type=="code").map(x=>x.code.split("\n").filter(l=>!/^\s*[%!]/.test(l)).join("\n")+"\n").join("")}};
  z.onkeydown=async e=>{if(e.key=="Enter"&&(e.shiftKey||e.ctrlKey)){e.preventDefault();await lancer(c);if(c==cellules[cellules.length-1])ajouter().focus()}};
  const bouger=s=>{const i=cellules.indexOf(c),j=i+s;if(j<0||j>=cellules.length)return;[cellules[i],cellules[j]]=[cellules[j],cellules[i]];dessiner();garder()};
  function nocode(){const bloc={nom:"Python",type:"logic_block",texte:c.code,nc:true},imports=new Set(),appel=corps=>requete("/nocode",{chemin:"cellule.py"},corps);let code=c.code;
   fenetreNoCode("Notebook",arbreNoCode(bloc,appel,x=>code=x,imports),async()=>{if(imports.size)code=(await appel(JSON.stringify({imports:[...imports],code}))).code;poser(code)})}
  c.champ=z;c.apercu=creerEl("div",{hidden:true});c.apercu.style.fontSize="calc(var(--z,14px)*var(--zi,1))";c.bascule=btn(T.fp_apercu,()=>apercu(c));
  const outils=creerEl("div");outils.style.cssText="display:flex;flex-wrap:wrap;align-items:center";
  c.titre=creerEl("small");
  // type de la cellule : la cellule est reconstruite avec les boutons de ce type ; seul Python va dans le script
  const genre=creerEl("select",{title:T.fp_nb_type});genre.setAttribute("aria-label",T.fp_nb_type);genre.style.cssText="width:auto;margin:0 .5em .3em 0";
  genre.append(new Option(T.fp_nb_python,"code"),new Option(T.fp_nb_commande,"commande"),new Option("Markdown","markdown"),...(c.type=="raw"?[new Option("Raw","raw")]:[]));genre.value=c.type;
  genre.onchange=()=>{if(actif==c){genre.value=c.type;return noter(T.occupe,false)}const i=cellules.indexOf(c);cellules.splice(i,1);
   ajouter({type:genre.value,code:c.code,meta:c.meta},i);garder()};
  const entete=creerEl("div");entete.style.cssText="display:flex;flex-wrap:wrap;align-items:center";entete.append(genre,c.titre);
  const moi=creerEl("div",{className:"nb-moi"});v.className="nb-cel";c.sortie.className="nb-ret";moi.append(entete,z,c.apercu,outils);v.append(moi,c.sortie);
  outils.append(...(c.type=="markdown"?[c.bascule]:[]),...(c.type=="code"||c.type=="commande"?[btn("▶ "+T.fp_nb_executer,()=>lancer(c)),btn("■",()=>requete("/nb",{},JSON.stringify({action:"interrompre"})).catch(()=>{}),T.fp_nb_arreter)]:[]),
   ...(c.type=="code"?[btn(T.fp_nocode,nocode),btn("✂ "+T.fp_nb_decouper,async()=>{const ancien=c.code;try{const r=await requete("/nb",{},JSON.stringify({action:"decouper",code:ancien}));
     if(!cellules.includes(c)||c.code!=ancien)return noter(T.fp_conflit,false);if(r.codes.length<2)return noter(T.fp_nb_un_bloc,true);
     const rang=cellules.indexOf(c),sorties=c.brut,numero=c.numero,canal=c.canal,fichiers=c.fichiers,liens=c.liens;cellules.splice(rang,1);
     r.codes.forEach((code,i)=>ajouter(i==r.codes.length-1?{code,sorties,numero,canal,fichiers,liens,meta:c.meta}:{code},rang+i));garder()}catch(e){noter(typeof e=="string"?e:T.echec,false)}})]:[]),
   btn("▲",()=>bouger(-1),T.fp_nc_monter),btn("▼",()=>bouger(1),T.fp_nc_descendre),btn("+",()=>{ajouter({},cellules.indexOf(c)+1).focus()},T.fp_nc_ajouter),boutonCopie(()=>c.code),
   btn(T.fp_supprimer,()=>{cellules.splice(cellules.indexOf(c),1);dessiner();garder()},T.fp_supprimer),...zoomCarte(v));
  if(c.type=="code"&&document.getElementById("ia"))outils.prepend(btn("✨ "+T.ia_generer,()=>iaCellule(c,z,poser,outils)));
  c.debut=btn("▶▶ "+T.fp_nb_jusquici,()=>enchainer(cellules.slice(0,cellules.indexOf(c)+1)));outils.append(c.debut);
  cellules.splice(rang,0,c);dessiner();taille();retours(c);return z}
 // génération par l'IA : les cellules précédentes (commandes comprises) partent en contexte
 function iaCellule(c,z,poser,outils){const d=boite(T.ia_generer),q=creerEl("textarea",{rows:4}),etat=creerEl("p",{role:"status"});
  d.style.width="min(46em,94vw)";q.style.cssText="width:100%;box-sizing:border-box;font:inherit";etat.style.whiteSpace="pre-wrap";
  const go=bouton(T.ia_generer,async()=>{const ancien=c.code,avant=cellules.slice(0,cellules.indexOf(c)).filter(x=>x.type=="code").map(x=>x.code).join("\n\n");
   go.disabled=true;etat.textContent=T.ia_cours;const w=attente(T.ia_cours);
   try{const r=await fetch("/ia",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify({cellule:ancien,avant:avant.slice(-20000),instruction:q.value})}),t=await r.text();
    if(!r.ok||r.status==202){etat.textContent=t||T.echec;return}
    if(!cellules.includes(c)||c.code!=ancien){etat.textContent=T.fp_conflit;return}   // cellule modifiée entre-temps : rien n'est écrasé
    poser(JSON.parse(t).texte);d.close();
    if(ancien){const b=btn("↶ "+T.fp_annuler_ia,()=>{poser(ancien);b.remove()});outils.append(b)}}
   catch(e){etat.textContent=T.echec}finally{w.fin();go.disabled=false}});
  go.className="dep-ia";d.append(creerEl("label",{textContent:T.fp_ia_consigne}),q,boutonDictee(q),go,etat,bouton(T.fermer,()=>d.close()));d.showModal();q.focus()}
 // « Inclure le code » (PDF et Word) : décochée au départ ; les deux barres montrent le même choix, gardé par cet appareil
 let avecCode=false;try{avecCode=localStorage.getItem("nb_avec_code")=="1"}catch(e){}
 const casesCode=[],caseCode=()=>{const l=creerEl("label"),c=creerEl("input",{type:"checkbox",checked:avecCode});l.style.cssText="display:inline-flex;align-items:center;gap:.35em";c.style.cssText="width:auto;margin:0";casesCode.push(c);
   c.onchange=()=>{avecCode=c.checked;casesCode.forEach(x=>x.checked=avecCode);try{localStorage.setItem("nb_avec_code",avecCode?"1":"0")}catch(e){}};l.append(c,T.fp_nb_avec_code);return l};
 const exporter=async format=>{const w=attente(T.attente);try{const r=await requete("/nb",{},JSON.stringify({action:"exporter",format,cellules:donnees(),garde,avec_code:avecCode}));
   const octets=Uint8Array.from(atob(r.donnees),x=>x.charCodeAt(0));
   {const a=creerEl("a",{href:URL.createObjectURL(new Blob([octets])),download:r.nom});a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}}
  catch(e){noter(typeof e=="string"?e:T.echec,false,12000)}finally{w.fin()}};
 let projetVu;
 // choix d'un autre notebook (ou script) du projet, dans la barre latérale ; relu chaque fois que la liste redevient visible
 const choixNb=creerEl("select");choixNb.setAttribute("aria-label",T.fp_nb_ouvrir);let listeVue="";
 const contenu=()=>JSON.stringify(cellules.map(c=>[c.type,c.code]));
 const noterPropre=()=>{try{sessionStorage.setItem("carnet2p",contenu())}catch(e){}};
 const modifie=()=>{let p=null;try{p=sessionStorage.getItem("carnet2p")}catch(e){}return cellules.some(c=>c.code.trim())&&p!=contenu()};
 const montrerChoix=()=>{choixNb.value=nomf.value;if(choixNb.selectedIndex<0)choixNb.value=""};
 async function listerNb(){const nom=projet.value;let f=[];if(nom)try{f=(await canalAppel({action:"arbre",projet:nom})).fichiers}catch(e){}
  if(nom!=projet.value)return;const vue=JSON.stringify([nom,f.filter(x=>/[.](ipynb|pyw?)$/i.test(x))]);
  if(vue!=listeVue){listeVue=vue;const noms=JSON.parse(vue)[1];
   choixNb.replaceChildren(new Option(T.fp_nb_ouvrir+"…",""),...[[".ipynb",/[.]ipynb$/i],[".py",/[.]pyw?$/i]].flatMap(([titre,motif])=>{const l=noms.filter(x=>motif.test(x));
    if(!l.length)return [];const g=creerEl("optgroup",{label:titre});g.append(...l.map(x=>new Option(x,x)));return [g]}))}
  montrerChoix()}
 choixNb.onchange=async()=>{const nom=choixNb.value;montrerChoix();if(!nom||nom==nomf.value)return;
  if(!actif&&modifie()&&!await demander(T.fp_nb_abandon))return;
  await window.ouvrirNotebook(projet.value,nom);montrerChoix()};
 new IntersectionObserver(v=>{if(v.some(x=>x.isIntersecting))listerNb()}).observe(choixNb);
 projet.onchange=()=>{if(projet.value==projetVu)return;projetVu=projet.value;setTimeout(listerNb);empreinte="";nomf.value="";garde=null;script=scriptE="";montrerGarde();cellules.forEach(c=>{c.canal=null;retours(c)});dessiner();garder()};
 nomf.onchange=()=>{empreinte="";script=scriptE="";garder();montrerChoix()};
 // ouverture d'un .ipynb depuis les fichiers du projet
 window.ouvrirNotebook=async(nom,chemin,texte)=>{if(actif)return noter(T.occupe,false);try{projet.value=nom;const r=await requete("/nb",{},JSON.stringify({action:"ouvrir",fichier:chemin,texte}));
   cellules=[];nomf.value=r.fichier;empreinte=r.empreinte;garde=r.garde;script=r.script||"";scriptE=r.empreinte_script||"";montrerGarde();r.cellules.forEach(d=>ajouter(d));if(!cellules.length)ajouter();garder();noterPropre();listerNb();
   onglet(cartes.findIndex(x=>x.id=="nbk"));dessiner()}catch(e){noter(typeof e=="string"?e:T.echec,false,12000)}};
 window.convertirNotebook=async(nom,chemin,texte)=>{if(actif)return noter(T.occupe,false);try{projet.value=nom;const r=await requete("/nb",{},JSON.stringify({action:"convertir",fichier:chemin,texte}));
   await window.ouvrirNotebook(nom,r.fichier,texte);window.majArbre?.();noter(r.fichier)}catch(e){noter(typeof e=="string"?e:T.echec,false,12000)}};
 $("nbmenu").addEventListener("click",e=>{if(e.target.closest("button:not(.zm)"))$("nbmenu").hidePopover()});
 $("nba").onclick=()=>ajouter().focus();
 $("nbr").onclick=()=>requete("/nb",{},JSON.stringify({action:"redemarrer"})).then(()=>noter(T.fp_nb_redemarrer),e=>noter(String(e),false));
 $("nbe").textContent="↓ .ipynb";$("nbe").onclick=()=>exporter("ipynb");
 $("nbe").after(btn("+ Markdown",()=>ajouter({type:"markdown"}).focus()),btn("▶▶ "+T.fp_nb_tout,()=>enchainer([...cellules])),
  btn(T.fp_nb_effacer,()=>{cellules.forEach(c=>{c.brut=[];c.numero=0;retours(c)});garder()}),caseCode(),btn("↓ PDF",()=>exporter("pdf")),btn("↓ Word",()=>exporter("docx")),btn("↓ "+T.fp_nb_script,()=>exporter("py")),
  btn(T.fp_nb_script_projet,()=>ecrireScript()),btn(T.fp_nb_carnet_projet,()=>sauver(true)),
  btn(T.fp_nb_nouveau,()=>{cellules=[];nomf.value="";empreinte="";garde=null;script=scriptE="";montrerGarde();ajouter();garder()}));
 // tout le code des cellules, assemblé comme le contexte de la génération par l'IA, pour le passer ailleurs
 const copierContexte=async()=>{const code=cellules.filter(x=>x.type=="code"&&x.code.trim()).map(x=>x.code).join("\n\n");
  const ok=!!code&&await copier(code);noter(ok?T.fp_copie:T.echec,ok)};
 // mode d'emploi du Notebook, affiché dans une fenêtre et copiable (tout, ou section par section)
 const documentation=()=>{const d=boite(T.fp_doc_nb),sections=[],titres=[];d.style.width="min(46em,96vw)";d.style.paddingTop="0";
  for(let i=1;T["fp_doc_nb_t"+i];i++)sections.push([T["fp_doc_nb_t"+i],T["fp_doc_nb_p"+i]]);
  // en-tête toujours visible : le sommaire (navigation par titre) et les actions, chacun dans son pop-up
  const entete=creerEl("div");entete.style.cssText="position:sticky;top:0;z-index:1;background:Canvas;display:flex;gap:.4em;justify-content:flex-end;padding:.5em 0;border-bottom:1px solid #8886";
  const popup=(libelle,aria,boutons)=>{const t=creerEl("button",{type:"button",className:"gm-t",textContent:libelle}),m=creerEl("div",{className:"gm-p"});
   t.setAttribute("aria-label",aria);m.setAttribute("popover","auto");t.onclick=()=>m.togglePopover();
   m.addEventListener("click",e=>{if(e.target.closest("button"))m.hidePopover()});m.append(...boutons);entete.append(t,m)};
  const aller=h=>{d.scrollTop+=h.getBoundingClientRect().top-d.getBoundingClientRect().top-d.clientTop-entete.offsetHeight-8};
  const toutCopier=boutonCopie(()=>sections.map(([t,p])=>t+"\n\n"+p).join("\n\n"),T.fp_doc_nb_tout);toutCopier.style.cssText="";
  popup("☰ "+T.fp_doc_nb_sommaire,T.fp_doc_nb_sommaire,sections.map(([t],i)=>bouton(t,()=>requestAnimationFrame(()=>aller(titres[i])))));
  popup("⋯",T.fp_nc_actions,[toutCopier,bouton(T.fermer,()=>d.close())]);
  d.append(entete);
  for(const [t,p] of sections){const pre=creerEl("pre",{textContent:p});pre.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere";// titre et bouton dans leur propre rangée : un seul bouton par rangée, la page ne les regroupe pas sous « ⋯ »
   const tete=creerEl("div"),h=creerEl("h3",{textContent:t});tete.style.cssText="display:flex;gap:.5em;align-items:center;justify-content:space-between;margin-top:1em";h.style.cssText="margin:0;min-width:0";
   const copie=boutonCopie(()=>p);copie.style.flex="none";tete.append(h,copie);titres.push(tete);d.append(tete,pre)}
  d.showModal();d.scrollTop=0};
 $("nba").after(btn(T.fp_nb_contexte,copierContexte),btn(T.fp_doc_nb,documentation));
 let gardees=[];try{gardees=JSON.parse(sessionStorage.getItem("carnet2"))||[]}catch(e){}
 try{const f=JSON.parse(sessionStorage.getItem("carnet2f"));if(f){if([...projet.options].some(o=>o.value==f.projet))projet.value=f.projet;nomf.value=f.fichier||"";empreinte=f.empreinte||"";garde=f.garde||null;script=f.script||"";scriptE=f.scriptE||""}}catch(e){}
 projetVu=projet.value;
 // sous la dernière cellule : en ajouter une sans remonter au menu
 {const bas=creerEl("div");bas.id="nbbas";bas.append(btn("+ "+T.fp_nb_cellule,()=>ajouter().focus()),btn("+ Markdown",()=>ajouter({type:"markdown"}).focus()),btn(T.fp_enregistrer,()=>sauver(true)),btn(T.fp_nb_contexte,copierContexte),btn(T.fp_doc_nb,documentation),btn(T.fp_statistiques,()=>{const compte=[0,0,0,0,0];cellules.filter(c=>c.type=="code").forEach(c=>c.code.replace(/\n+$/,"").split("\n").forEach(x=>{const s=x.trim();compte[!s?2:s[0]=="#"?1:0]++;if(/^(async\s+)?def\s/.test(s))compte[3]++;if(/^class\s/.test(s))compte[4]++}));statistiques(nomf.value,cellules.map(c=>{const t=c.code.replace(/\n+$/,""),l=t?t.split("\n"):[];
    return {type:c.type,lignes:l.length,nom:""}}),true,T.fp_stats_detail.replace(/\{(\d)\}/g,(m,i)=>compte[i]),i=>cellules[i].vue.scrollIntoView({block:"start"}))}),caseCode(),btn("↓ PDF",()=>exporter("pdf")),btn("↓ Word",()=>exporter("docx")));zone.after(bas);nomf.after(boutonsScript[0]);bas.prepend(boutonsScript[1]);montrerScript()}
 (gardees.length?gardees:[{}]).forEach(d=>ajouter(d));montrerGarde();$("nbg").onclick=editerGarde;
 // recherche d'une cellule par son contenu (code et retours), comme dans les cours : ◀ ▶ ou Entrée
 {const barre=creerEl("div",{id:"nbrch"}),q=creerEl("input",{type:"search",placeholder:T.fp_chercher,autocomplete:"off",autocapitalize:"none"}),etat=creerEl("span",{role:"status"});
  barre.style.cssText="display:flex;flex-wrap:wrap;gap:.3em;align-items:center";q.setAttribute("aria-label",T.fp_chercher);q.style.cssText="flex:1 1 100%;min-width:0;margin:0";
  let ici=0,delai,marques=[];
  const effacer=()=>{marques.forEach(f=>f());marques=[];etat.textContent=""};
  // recalculés à chaque déplacement : les cellules ont pu changer entre-temps
  // « 12 » ou « #12 » : la cellule 12 d'abord, puis les textes qui contiennent le nombre
  const trouver=mot=>[...(/^#?[0-9]+$/.test(mot)&&cellules[mot.replace("#","")-1]?[{c:cellules[mot.replace("#","")-1],tete:true}]:[]),...cellules.flatMap(c=>[
   ...c.code.split("\n").flatMap((l,n)=>normer(l).includes(mot)?[{c,ligne:n,col:normer(l).indexOf(mot)}]:[]),
   ...[...c.sortie.querySelectorAll(":scope>pre,:scope>div:not(.nb-actions),:scope>a.dl")].filter(e=>normer(e.textContent).includes(mot)).map(e=>({c,retour:e}))])];
  const entourer=e=>{const avant=e.style.outline;e.style.outline="3px solid #f80";marques.push(()=>e.style.outline=avant)};
  const aller=pas=>{clearTimeout(delai);effacer();const mot=normer(q.value.trim());if(!mot)return;
   const t=trouver(mot);if(!t.length){etat.textContent="0";return}
   ici=((ici+pas)%t.length+t.length)%t.length;etat.textContent=(ici+1)+"/"+t.length;
   const {c,ligne,col,retour,tete}=t[ici];entourer(c.vue);
   if(tete){c.titre.scrollIntoView({block:"center"});return}
   if(retour){entourer(retour);retour.scrollIntoView({block:"center"});return}
   if(c.champ.hidden){c.apercu.scrollIntoView({block:"center"});return}   // Markdown affiché en aperçu
   // bande posée sur la ligne trouvée, sans prendre le focus (le clavier reste sur la recherche)
   const z=c.champ,cs=getComputedStyle(z),h=parseFloat(cs.lineHeight)||parseFloat(cs.fontSize)*1.2,bande=creerEl("div");
   c.vue.style.position="relative";const r=z.getBoundingClientRect(),v=c.vue.getBoundingClientRect();
   bande.style.cssText="position:absolute;pointer-events:none;background:#fd06;z-index:3";
   Object.assign(bande.style,{left:r.left-v.left-c.vue.clientLeft+"px",width:r.width+"px",height:h+"px",top:r.top-v.top-c.vue.clientTop+z.clientTop+parseFloat(cs.paddingTop)+ligne*h-z.scrollTop+"px"});
   c.vue.append(bande);marques.push(()=>bande.remove());
   z.scrollLeft=Math.max(0,(col-10)*parseFloat(cs.fontSize)*.6);z.dispatchEvent(new Event("scroll"));bande.scrollIntoView({block:"center"})};
  const relancer=()=>{ici=0;aller(0)};
  q.oninput=()=>{clearTimeout(delai);effacer();delai=setTimeout(relancer,300)};
  q.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();marques.length?aller(e.shiftKey?-1:1):relancer()}else if(e.key=="Escape"){e.stopPropagation();q.value="";effacer()}};
  zone.addEventListener("input",effacer);
  barre.append(q,etat,btn("◀",()=>aller(-1)),btn("▶",()=>aller(1)));
  // barre latérale : projet, nom du fichier, actions et recherche ; les cellules gardent toute la place quand elle est fermée
  const carte=$("nbk"),cote=creerEl("div",{id:"nbcote"}),volet=creerEl("button",{type:"button",id:"nbvolet",textContent:"☰ "+T.fp_nb_panneau});
  cote.append(projet,choixNb,nomf,boutonsScript[0],carte.querySelector('[popovertarget="nbmenu"]'),$("nbmenu"),barre);zone.before(cote,volet);
  const ouvrirCote=oui=>{carte.classList.toggle("nb-cote",oui);volet.setAttribute("aria-expanded",oui)};
  let choix=null;try{choix=localStorage.getItem("nb_cote")}catch(e){}
  ouvrirCote(choix?choix=="1":matchMedia("(min-width:56em)").matches);
  volet.onclick=()=>{const oui=!carte.classList.contains("nb-cote");ouvrirCote(oui);try{localStorage.setItem("nb_cote",oui?"1":"0")}catch(e){}};
  // un clic ou Échap hors de la barre la referme ; son menu, les fenêtres et les clics lancés par le code sont ignorés
  document.addEventListener("click",e=>{if(e.isTrusted&&carte.classList.contains("nb-cote")&&!e.target.closest("#nbcote,#nbvolet,dialog,[popover]"))ouvrirCote(false)},true);
  document.addEventListener("keydown",e=>{if(e.key=="Escape"&&carte.classList.contains("nb-cote")&&!document.querySelector("dialog[open],:popover-open"))ouvrirCote(false)});
  const tete=$("tete");if(tete)new ResizeObserver(()=>{carte.style.setProperty("--nbhaut",tete.offsetHeight+"px");carte.style.scrollMarginTop=tete.offsetHeight+"px"}).observe(tete)}
 // en-tête du notebook (page de garde) : résumé au-dessus des cellules, éditeur dans une fenêtre
 function montrerGarde(){const g=garde,z=$("nbgc"),auteurs=(g?.authors||[]).map(a=>[a.first,a.last].filter(Boolean).join(" ")).filter(Boolean).join(", ");
  const lignes=g&&g.enabled?[g.institution,g.department,g.formation,g.course,g.title,g.subtitle,auteurs,g.supervisor,[g.place,g.date].filter(Boolean).join(", ")].filter(Boolean):[];
  z.replaceChildren(...lignes.map(t=>creerEl(t==g.title?"b":"div",{textContent:t,style:"display:block"})));
  z.style.cssText=lignes.length?"border:1px solid #8886;border-radius:.6em;padding:.6em;margin:.5em 0;text-align:center;overflow-wrap:anywhere":""}
 // le logo est réduit dans le navigateur : la demande reste légère
 async function logoReduit(f){const img=await createImageBitmap(f),k=Math.min(1,500/Math.max(img.width,img.height)),c=creerEl("canvas",{width:Math.max(1,Math.round(img.width*k)),height:Math.max(1,Math.round(img.height*k))});
  c.getContext("2d").drawImage(img,0,0,c.width,c.height);return c.toDataURL("image/png").split(",")[1]}
 async function editerGarde(){let r;try{r=await requete("/nb",{},JSON.stringify({action:"garde"}))}catch(e){return noter(typeof e=="string"?e:T.echec,false)}
  const L=r.textes,g={...r.defaut,...(garde||{})},d=boite(L.title),champs={};d.style.width="min(40em,96vw)";
  const section=t=>d.append(creerEl("h4",{textContent:t}));
  const champ=(cle,libelle,aide)=>{const l=creerEl("label",{textContent:libelle}),z=creerEl("input",{value:g[cle]||"",placeholder:aide||""});l.append(z);d.append(l);champs[cle]=z;return l};
  const coche=(cle,libelle)=>{const l=creerEl("label"),z=creerEl("input",{type:"checkbox",checked:!!g[cle]});z.style.cssText="display:inline;width:auto";l.append(z," "+libelle);d.append(l);champs[cle]=z};
  coche("enabled",L.o_enabled);
  section(L.sec_school);for(const [c,n] of [["institution","f_institution"],["department","f_department"],["formation","f_formation"],["course","f_course"]])champ(c,L[n]);champ("academic_year",L.f_year,L.ph_year);
  section(L.sec_work);const genre=creerEl("select");genre.append(...r.types.map(([v,n])=>new Option(n,v)));genre.value=g.work_type;const lg=creerEl("label",{textContent:L.f_type});lg.append(genre);d.append(lg);
  const autre=champ("work_type_custom",L.f_type_custom);(genre.onchange=()=>autre.style.display=genre.value=="other"?"":"none")();
  champ("title",L.f_title);champ("subtitle",L.f_subtitle);
  let logo=g.logo,nomLogo=g.logo_name;const etatLogo=creerEl("small"),fichier=creerEl("input",{type:"file",accept:"image/png,image/jpeg"});
  const voirLogo=()=>etatLogo.textContent=nomLogo||L.logo_none;voirLogo();
  let lecture=Promise.resolve();fichier.onchange=()=>{const f=fichier.files[0];if(f)lecture=logoReduit(f).then(x=>{logo=x;nomLogo=f.name;voirLogo()},()=>noter(T.echec,false))};
  d.append(creerEl("label",{textContent:L.f_logo}),etatLogo,fichier,btn(L.logo_clear,()=>{logo=nomLogo="";fichier.value="";voirLogo()}));
  section(L.sec_authors);const auteurs=creerEl("div"),rangs=[];d.append(auteurs);
  const auteur=(a={})=>{const c=creerEl("div"),z=["first","last","id"].map((k,i)=>creerEl("input",{value:a[k]||"",placeholder:L[["a_first","a_last","a_id"][i]]}));
   c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.3em .5em;margin:.3em 0";const rang={z};rangs.push(rang);c.append(...z,btn(L.a_remove,()=>{c.remove();rangs.splice(rangs.indexOf(rang),1)}));auteurs.append(c)};
  (g.authors?.length?g.authors:[{}]).forEach(auteur);d.append(btn("+ "+L.a_add,()=>auteur()));
  section(L.sec_more);champ("supervisor",L.f_supervisor);champ("client",L.f_client);champ("place",L.f_place);champ("date",L.f_date,L.ph_date);champ("version",L.f_version,L.ph_version);
  section(L.sec_options);coche("toc",L.o_toc);coche("break_h1",L.o_break);
  d.append(btn(L.apply,async()=>{await lecture;const v={...g};for(const [k,z] of Object.entries(champs))v[k]=z.type=="checkbox"?z.checked:z.value.trim();
   v.work_type=genre.value;v.logo=logo;v.logo_name=nomLogo;v.authors=rangs.map(({z})=>({first:z[0].value.trim(),last:z[1].value.trim(),id:z[2].value.trim()})).filter(a=>a.first||a.last);
   garde=v;montrerGarde();garder();d.close();await sauver(true)}),btn(L.cancel,()=>d.close()));
  d.showModal();d.scrollTop=0}})();
</script>"""
