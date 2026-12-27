"""page_superadmin — page web : super administrateurs du projet choisi (route /superadmin, logique widgets/super_admin.py)."""

SCRIPT = r"""<script>(()=>{const ouvrir=$("sau");if(!ouvrir)return;
ouvrir.onclick=()=>{const projet=$("fq").value;if(!projet)return;
 const d=boite(T.sa_titre+" — "+projet),etat=creerEl("p",{role:"status"}),zone=creerEl("div"),fermer=bouton(T.fermer,()=>d.close());
 const admin=creerEl("input",{type:"password",autocomplete:"off",placeholder:T.sa_code_admin,value:$("pja")?$("pja").value:""});
 let base="default";
 const champ=(parent,texte,w)=>{const l=creerEl("label",{textContent:texte});l.style.display="block";if(w.type=="checkbox")l.prepend(w);else{w.style.cssText="display:block;width:100%;box-sizing:border-box";l.append(w)}parent.append(l);return w};
 const appel=async demande=>{etat.textContent=T.sa_patientez;zone.inert=true;
  try{const r=await fetch("/superadmin",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(admin.value.trim())},body:JSON.stringify({...demande,projet,base})});
   if(!r.ok)throw await r.text()||T.echec;const rep=await r.json();if(rep.erreur)throw["dernier","base_injoignable"].includes(rep.erreur)?T["sa_"+rep.erreur]:rep.erreur;etat.textContent="";return rep}
  catch(e){etat.textContent=/connection refused|could not connect|connection to server/i.test(String(e))?T.sa_serveur_arrete+"\n"+e:String(e)}finally{zone.inert=false}};
 const passe=parent=>{const a=champ(parent,T.sa_mdp,creerEl("input",{type:"password",autocomplete:"new-password"})),b=champ(parent,T.sa_confirmer,creerEl("input",{type:"password",autocomplete:"new-password"}));
  parent.append(bouton(T.sa_generer,()=>{const v=btoa(String.fromCharCode(...crypto.getRandomValues(new Uint8Array(18)))).replace(/[+]/g,"-").replace(/[/]/g,"_");a.value=b.value=v;a.type=b.type="text"}));
  const sans=champ(parent,T.sa_sans_validation,creerEl("input",{type:"checkbox"}));
  return()=>{if(!a.value||a.value!=b.value){etat.textContent=T.sa_differents;return null}return{mdp:a.value,sans_validation:sans.checked}}};
 const fini=async(demande,texte)=>{const r=await appel(demande);if(r){await charger();etat.textContent=texte+" : "+r.nom}};
 const creation=infos=>{const f=creerEl("fieldset"),saisies={};f.append(creerEl("legend",{textContent:T.sa_nouveau}));
  for(const c of infos.champs){let w;
   if(c.choix.length){w=creerEl("select");for(const[v,l]of c.choix)w.add(new Option(l,v))}else w=creerEl("input",{type:c.type=="BooleanField"?"checkbox":c.type=="EmailField"?"email":"text",autocapitalize:"off",autocomplete:"off"});
   saisies[c.nom]=champ(f,c.libelle+" ("+c.nom+")",w)}
  const lire=passe(f);if(infos.regles.length)f.append(creerEl("p",{textContent:infos.regles.join(" ")}));
  f.append(bouton(T.sa_creer,()=>{const m=lire();if(!m)return;const valeurs={};for(const[n,w]of Object.entries(saisies)){valeurs[n]=w.type=="checkbox"?(w.checked?"True":"False"):w.value.trim();if(!valeurs[n]){etat.textContent=T.sa_champs_requis;return}}
   fini({action:"creer",valeurs,...m},T.sa_cree)}));return f};
 const fiche=a=>{const x=creerEl("details");x.append(creerEl("summary",{textContent:a.nom+"  "+a.email+(a.actif?"":" ("+T.sa_inactif+")")}));
  const email=champ(x,"email",creerEl("input",{type:"email",value:a.email}));
  const cases=["actif","staff","superuser"].map(k=>champ(x,T["sa_"+k],creerEl("input",{type:"checkbox",checked:k=="superuser"||a[k]})));
  x.append(bouton(T.sa_enregistrer,()=>fini({action:"modifier",pk:a.pk,actif:cases[0].checked,staff:cases[1].checked,superuser:cases[2].checked,...(email.value.trim()!=a.email?{email:email.value.trim()}:{})},T.sa_modifie)));
  const lire=passe(x);x.append(bouton(T.sa_changer_mdp,()=>{const m=lire();if(m)fini({action:"mot_de_passe",pk:a.pk,...m},T.sa_mdp_change)}));
  let arme=false;const s=bouton(T.sa_supprimer,()=>{if(!arme){arme=true;s.textContent=T.sa_confirmer_suppression+" "+a.nom;return}fini({action:"supprimer",pk:a.pk},T.sa_supprime)});x.append(s);return x};
 async function charger(){const infos=await appel({action:"infos"});if(!infos)return;zone.replaceChildren(creerEl("p",{textContent:T.sa_modele+" : "+infos.modele}));
  if(infos.bases.length>1){const s=creerEl("select");for(const b of infos.bases)s.add(new Option(b,b,false,b==base));s.onchange=()=>{base=s.value;charger()};champ(zone,T.sa_base,s)}
  zone.append(creation(infos),creerEl("h4",{textContent:T.sa_existants}));
  if(!infos.admins.length)zone.append(creerEl("p",{textContent:T.sa_aucun}));
  zone.append(...infos.admins.map(fiche))}
 champ(d,T.sa_code_admin,admin);
 d.append(bouton(T.sa_actualiser,charger),bouton(T.sa_migrer,async()=>{if(await appel({action:"migrer"})){await charger();etat.textContent=T.sa_migre}}),etat,zone,fermer);
 d.showModal();charger()}})()</script>"""
