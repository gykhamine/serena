
(()=>{const AGY=false,zone=$("bkops");if(!zone)return;const corps=$("boc");let minuteur=0,saisie=false;
 const appel=async d=>{const r=await fetch("/blackops",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(d)});if(!r.ok)throw await r.text()||T.echec+" (HTTP "+r.status+")";return r.json()};
 // copie sans les dates : runserver, Gunicorn, Daphne et journaux Django
 const sansDate=t=>t.replace(/^(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4} - \d\d:\d\d:\d\d\n?/gm,"")
  .replace(/^\[?\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:[.,]\d+)?(?: ?(?:Z|[+-]\d\d:?\d\d))?\]?[ \t]*/gm,"")
  .replace(/^\[\d{1,2}\/[A-Za-z]{3}\/\d{4}[ :]\d\d:\d\d:\d\d[^\]\n]*\][ \t]*/gm,"")
  .replace(/ \[\d\d\/[A-Za-z]{3}\/\d{4}:\d\d:\d\d:\d\d [+-]\d{4}\]/g,"");
 const ou=creerEl("input",{type:"checkbox"}),lo=creerEl("label"),ot=creerEl("span"),adr=creerEl("a",{target:"_self"});ou.style.cssText="width:auto;margin-right:.5em";adr.style.cssText="display:block;overflow-wrap:anywhere";lo.append(ou,ot);
 const ouvrir=creerEl("button",{type:"button",textContent:T.fp_app_ouvrir,disabled:true,onclick:()=>(window.partir||(u=>location.assign(u)))("/appli?nom=agentgy")});let aOuvrir=false;ouvrir.style.cssText="font-weight:bold";
 const etatp=creerEl("p"),url=creerEl("small"),actions=creerEl("div"),port=creerEl("input",{type:"number",min:1,max:65535}),auto=creerEl("input",{type:"checkbox"}),ia=creerEl("input",{type:"checkbox"}),
  lp=creerEl("label"),la=creerEl("label"),li=creerEl("label"),ok=creerEl("button",{type:"button"}),titre=creerEl("b"),journal=creerEl("div",{id:"boj"}),boutons={};
 auto.style.cssText=ia.style.cssText="width:auto;margin-right:.5em";journal.style.cssText="overflow:auto;max-height:55vh;font-family:monospace";let vu="",entreesJ=[];
 const lt=creerEl("span"),at=creerEl("span"),it=creerEl("span");lp.append(lt,port);la.append(auto,at);li.append(ia,it);
 for(const a of ["lancer","redemarrer","arreter"]){const b=boutons[a]=creerEl("button",{type:"button",onclick:()=>agir({action:a},b)});b.style.cssText="width:auto;margin:.15em";actions.append(b)}
 const projet=creerEl("select"),installer=creerEl("button",{type:"button",textContent:T.fp_bo_installer_projet}),detacher=creerEl("button",{type:"button",textContent:T.fp_bo_detacher}),suivi=creerEl("p"),lien=creerEl("div");
 suivi.style.overflowWrap="anywhere";
 const lister=()=>{const o=[...($("fq")?.options||[])].filter(x=>!x.value.startsWith("@")),v=projet.value;if(o.length!=projet.options.length){projet.replaceChildren(...o.map(x=>x.cloneNode(true)));if(v)projet.value=v}};
 projet.onfocus=projet.onpointerdown=lister;
 installer.onclick=()=>{if(projet.value)agir({action:"installer",projet:projet.value},installer)};
 detacher.onclick=()=>agir({action:"detacher"},detacher);
 const maj=creerEl("button",{type:"button",onclick:()=>agir({action:"maj"},maj)}),copie=boutonCopie(()=>sansDate([...entreesJ].reverse().map(x=>x[2]).join("\n")),"…"),vide=creerEl("button",{type:"button",onclick:async()=>{if(await demander(vide.textContent+" ?"))agir({action:"vider"},vide)}}),outils=creerEl("div");
 // sélection multiple, comme dans le Log ; les coches survivent à la relecture du journal
 const choisies=new Set(),barre=creerEl("div",{hidden:true}),tout=creerEl("input",{type:"checkbox"}),et=creerEl("label"),effacer=creerEl("button",{type:"button",id:"bosu"});
 const cleE=x=>x[0]+":"+x[1];tout.style.cssText="width:auto;margin-right:.5em";et.append(tout,T.canal_tout);effacer.style.cssText="width:auto;margin:.15em";barre.append(et,effacer);
 const compter=()=>{const n=choisies.size;barre.hidden=!entreesJ.length;effacer.disabled=!n;effacer.textContent=T.canal_suppr_selection+(n?" ("+n+")":"");
  tout.checked=!!n&&n==entreesJ.length;tout.indeterminate=!!n&&n<entreesJ.length};
 tout.onchange=()=>{for(const x of entreesJ)tout.checked?choisies.add(cleE(x)):choisies.delete(cleE(x));for(const c of journal.querySelectorAll("input"))c.checked=tout.checked;compter()};
 // tout coché : le journal entier est vidé, entrées plus anciennes comprises
 effacer.onclick=async()=>{const complet=choisies.size==entreesJ.length,liste=entreesJ.filter(x=>choisies.has(cleE(x))).map(x=>[x[0],x[1]]);
  if(!await demander(complet?vide.textContent+" ?":T.canal_log_confirmer.replace("{0}",liste.length)))return;
  choisies.clear();compter();agir(complet?{action:"vider"}:{action:"vider",liste},effacer)};
 etatp.style.fontWeight="700";outils.append(copie,vide);
 lien.append(creerEl("b",{textContent:T.fp_bo_code}),suivi,projet,installer,maj,detacher);
 // boutons de gestion Django, les mêmes que sous « Mise à jour »
 const dj=creerEl("div"),boutonsDj=[];
 for(const c of ["makemigrations","migrate","collectstatic"]){const b=creerEl("button",{type:"button",textContent:c,onclick:()=>agir({action:"django",commande:c},b)});b.style.cssText="width:auto;margin:.15em";boutonsDj.push(b);dj.append(b)}
 {const b=creerEl("button",{type:"button",textContent:T.sa_titre,onclick:()=>superAdmin(AGY?(typeof idx=="number"?"@django-"+idx:"@agentgy"):"@blackops",T.sa_titre)});b.style.cssText="width:auto;margin:.15em";boutonsDj.push(b);dj.append(b)}
 for(const s of["gunicorn","uvicorn"]){const b=creerEl("button",{type:"button",textContent:T["op_a_tor_"+s],onclick:async()=>{b.disabled=true;
  try{const r=await fetch("/ops",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent($("cp_admin")?.value.trim()||"")},body:JSON.stringify({action:"tor_onglet",serveur:s,onglet:AGY?(typeof idx=="number"?"@django-"+idx:"@agentgy"):"@blackops"})});
   if(!r.ok)throw await r.text()||T.echec+" (HTTP "+r.status+")";const d=await r.json();if(d.erreur)throw d.erreur;noter(T["op_a_tor_"+s],true,4000)}catch(e){noter(motifErreur(e),false,12000)}finally{b.disabled=false}}});
  b.style.cssText="width:auto;margin:.15em";dj.append(b)}
 corps.append(etatp,...(AGY?[ouvrir]:[]),url,actions,dj,lien,lp,la,li,...(AGY?[lo,adr]:[]),ok,titre,outils,barre,journal);
 port.oninput=auto.onchange=ia.onchange=ou.onchange=()=>saisie=true;
 if(AGY){url.hidden=la.hidden=li.hidden=maj.hidden=true;lien.firstChild.textContent=T.fp_agy_code;installer.textContent=T.fp_agy_choisir}
 ok.onclick=()=>agir({action:"regler",port:port.value,auto:auto.checked,ia:ia.checked,ouvert:ou.checked},ok);
 function peindre(r){const T_=r.textes;etatp.textContent=r.present?(r.marche?(r.pret?"● "+T_.tip_marche:"◐ "+T_.etat_demarrage):"○ "+T_.tip_arrete):r.absent;etatp.style.color=r.marche?(r.pret?"#2a9d55":"#c98a10"):"";url.textContent=(r.marche&&r.pret?T_.ia_active+" — ":"")+r.url+(r.derniere?" — "+T_.derniere_maj+" "+r.derniere:"");
  for(const a in boutons)boutons[a].textContent=T_[a];maj.textContent=T_.maj;copie.textContent=T_.copier_journal;vide.textContent=T_.vider_journal;vide.style.cssText="width:auto;margin:.15em";maj.disabled=!r.source;installer.disabled=AGY&&r.marche;lt.textContent=T_.port;at.textContent=T_.auto;it.textContent=T_.ia;ok.textContent=T_.enregistrer;titre.textContent=T_.journal;
  boutons.lancer.disabled=r.marche||!r.present;boutons.arreter.disabled=!r.marche;boutons.redemarrer.disabled=!r.marche||!r.present;
  ouvrir.disabled=!(r.marche&&r.pret);if(aOuvrir&&r.marche&&r.pret){aOuvrir=false;if(!zone.hidden)(window.partir||(u=>location.assign(u)))("/appli?nom=agentgy")}
  ot.textContent=T.fp_app_partage;adr.hidden=!r.ouvert;adr.textContent=adr.href=location.protocol+"//"+location.hostname+":"+((Number(location.port)||0)+2)+"/";
  if(!saisie){port.value=r.port;auto.checked=r.auto;ia.checked=r.ia;ou.checked=r.ouvert}
  lister();detacher.hidden=!r.source;for(const b of boutonsDj)b.disabled=!r.present;
  suivi.textContent=AGY?r.chemin:(r.source?T.fp_bo_suit+r.source:T.fp_bo_aucun)+T.fp_bo_installation+r.chemin+(r.erreur?T.fp_bo_refus+r.erreur:"");
  entreesJ=r.entrees;const cle=JSON.stringify(r.entrees);if(cle!=vu){vu=cle;const la_=new Set(r.entrees.map(cleE));for(const k of choisies)if(!la_.has(k))choisies.delete(k);journal.replaceChildren(...r.entrees.map(entree))}compter()}
 // une entrée, comme dans le Log : son texte, Copier et Supprimer
 function entree([repere,rang,texte]){const p=creerEl("p"),h=creerEl("small"),s=creerEl("span",{textContent:""}),m=creerEl("span",{textContent:texte}),
   d=creerEl("button",{type:"button",textContent:T.fp_supprimer,onclick:()=>agir({action:"vider",repere,rang},d)});
  if(/Traceback|Error|^✗|\n✗|" [45]\d\d /.test(texte))p.className="err";const coche=creerEl("input",{type:"checkbox",checked:choisies.has(repere+":"+rang)});coche.style.cssText="width:auto;margin-right:.5em";coche.setAttribute("aria-label",texte.slice(0,80));
  coche.onchange=()=>{coche.checked?choisies.add(repere+":"+rang):choisies.delete(repere+":"+rang);compter()};h.append(coche,s,boutonCopie(()=>sansDate(texte)),d);p.append(h,m);return p}
 async function agir(d,b){clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;if(b)b.disabled=true;
  try{const r=await appel(d);if(d.action=="regler"&&r.ok)saisie=false;if(b)b.disabled=false;if((d.action=="lancer"||d.action=="redemarrer")&&r.ok)aOuvrir=true;if(d.action=="arreter")aOuvrir=false;peindre(r);if(r.message)noter(r.message,r.ok)}
  catch(e){if(b){b.disabled=false;noter(texteEchec(e),false)}}
  if(!zone.hidden)minuteur=setTimeout(()=>agir({action:"etat"}),4000)}
 // relu seulement tant que l'onglet est affiché
 new MutationObserver(()=>{clearTimeout(minuteur);if(!zone.hidden)agir({action:"etat"})}).observe(zone,{attributes:true,attributeFilter:["hidden"]});
 if(!zone.hidden)agir({action:"etat"});$("c").addEventListener("input",()=>agir({action:"etat"}))})();
