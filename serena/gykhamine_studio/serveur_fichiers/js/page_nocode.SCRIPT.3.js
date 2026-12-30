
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
