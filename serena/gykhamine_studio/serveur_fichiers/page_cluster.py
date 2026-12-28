"""page_cluster — page web : DNS + DHCP et cluster (route /ops, actions « cl_ », logique widgets/control_panel/web_cluster.py)."""

SCRIPT = r"""<script>(()=>{const carte=$("msc"),racine=$("clz");if(!racine)return;
const tete=creerEl("details"),etat=creerEl("p",{role:"status"}),voyant=creerEl("p"),corps=creerEl("div"),journal=creerEl("pre"),vivant=creerEl("div");
journal.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere;max-height:20em;overflow:auto";
tete.append(creerEl("summary",{textContent:T.cl_titre}),voyant,corps,vivant,etat,journal);racine.append(tete);
let minuteur=0,restant=0,saisies={},lignes=[],services={},modifie=false;
corps.addEventListener("input",()=>modifie=true);
const appel=async(action,plus={})=>{if($("c").value.trim().length!=$("c").maxLength)return;
 try{const r=await fetch("/ops",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(($("cp_admin")?.value.trim()||""))},body:JSON.stringify({...plus,action})});
  if(!r.ok)throw await r.text()||T.echec;const d=await r.json();
  if(d.erreur=="dhcp"){if(await confirmer(T.cl_alerte_dhcp,"DHCP"))return appel(action,{...plus,confirme:true});return}
  if(d.erreur){etat.textContent=(T["cl_err_"+d.erreur]||d.erreur)+(d.champ?" : "+d.champ:"");return}
  etat.textContent="";return d}catch(e){etat.textContent=String(e)}};
const confirmer=(texte,attendu)=>new Promise(ok=>{const d=boite(texte),w=creerEl("input",{type:"text",autocapitalize:"off",placeholder:attendu});let oui=false;
 w.style.cssText="display:block;width:100%;box-sizing:border-box";d.append(creerEl("p",{textContent:T.op_retaper+" « "+attendu+" »"}),w,bouton(T.op_confirmer,()=>{if(w.value.trim()==attendu){oui=true;d.close()}}),bouton(T.fermer,()=>d.close()));
 d.addEventListener("close",()=>ok(oui));d.showModal()});
const suivre=()=>{clearTimeout(minuteur);if(restant-->0&&!carte.hidden&&tete.open)minuteur=setTimeout(async()=>{const d=await appel("cl_etat");if(d)rafraichir(d);suivre()},3000)};
const lancer=async(action,plus,redessiner)=>{const d=await appel(action,plus);if(!d)return;if(redessiner){modifie=false;dessiner(d)}else rafraichir(d);restant=300;suivre()};
const bloc=titre=>{const d=creerEl("details");d.append(creerEl("summary",{textContent:titre}));corps.append(d);return d};
const champ=(parent,texte,w)=>{const l=creerEl("label",{textContent:texte});l.style.display="block";if(w.type=="checkbox")l.prepend(w);else{w.style.cssText="display:block;width:100%;box-sizing:border-box";l.append(w)}parent.append(l);return w};
const liste=(valeurs,v)=>{const s=creerEl("select");for(const x of valeurs)s.add(new Option(x,x,false,x==v));return s};
const saisie=(c,v,choix)=>choix?liste(choix,v):typeof v=="boolean"?creerEl("input",{type:"checkbox",checked:v}):creerEl("input",{type:"text",value:v,autocapitalize:"off",autocomplete:"off"});
const lire=w=>w.type=="checkbox"?w.checked:w.value.trim();
const enregistrer=()=>lancer("cl_enregistrer",{reglages:Object.fromEntries(Object.entries(saisies).map(([c,w])=>[c,lire(w)])),noeuds:lignes.map(l=>Object.fromEntries(Object.entries(l).map(([c,w])=>[c,w.value.trim()])))},true);
const rafraichir=d=>{voyant.textContent=!d.installe?T.cl_dnsmasq_absent:"DNS / DHCP : "+(d.actif?T.ms_actif:T.ms_arrete);journal.textContent=d.journal;journal.scrollTop=journal.scrollHeight;
 const morceaux=[];for(const s of d.sante)morceaux.push(creerEl("p",{textContent:(s.ok===true?"OK":s.ok===false?"--":"?")+"  "+s.nom+"  "+s.role+"  "+Object.entries(s.ports).map(([p,v])=>p+(v?" ok":" --")).join("  ")}));
 morceaux.push(creerEl("b",{textContent:T.cl_baux}));if(!d.baux.length)morceaux.push(creerEl("p",{textContent:T.cl_aucun_bail}));
 for(const b of d.baux){const p=creerEl("p",{textContent:b.ip+"  "+b.mac+"  "+(b.nom||"—")+" "});if(b.inconnu)p.append(bouton(T.cl_ajouter,()=>{ajouter(b.propose,d.roles);modifie=true}));morceaux.push(p)}vivant.replaceChildren(...morceaux)};
let boiteNoeuds;const ajouter=(n,roles)=>{const f=creerEl("fieldset"),l={};for(const[c,t]of[["nom",T.cl_nom],["ip","IP"],["mac","MAC"]])l[c]=champ(f,t,creerEl("input",{type:"text",value:n[c]||"",autocapitalize:"off"}));
 l.role=champ(f,T.cl_role,liste(roles,n.role||roles[roles.length-1]));lignes.push(l);
 const nom=()=>l.nom.value.trim().toLowerCase();
 f.append(bouton(T.cl_tester,()=>lancer("cl_tester",{noeud:nom()})),bouton(T.cl_installer,async()=>{if(await confirmer(T.cl_installer+" "+l.role.value,nom()))lancer("cl_installer",{noeud:nom()})}),
  bouton(T.cl_promouvoir,async()=>{if(await confirmer(T.cl_alerte_promo,nom()))lancer("cl_promouvoir",{noeud:nom()},true)}),bouton(T.cl_retirer_noeud,()=>{lignes.splice(lignes.indexOf(l),1);f.remove();modifie=true}));boiteNoeuds.append(f)};
const dessiner=d=>{corps.replaceChildren();saisies={};lignes=[];services={};
 const r=bloc(T.cl_reglages);for(const c of d.champs)saisies[c.cle]=champ(r,c.libelle,saisie(c.cle,c.valeur,c.cle=="interface"?[...new Set([...d.interfaces,c.valeur])]:null));
 r.append(bouton(T.op_enregistrer,enregistrer),bouton(T.ms_demarrer,()=>lancer("cl_demarrer")),bouton(T.ms_arreter,()=>lancer("cl_arreter")));
 boiteNoeuds=bloc(T.cl_noeuds);for(const n of d.noeuds)ajouter(n,d.roles);
 boiteNoeuds.append(bouton(T.cl_ajouter,()=>{ajouter({},d.roles);modifie=true}),bouton(T.op_enregistrer,enregistrer));
 const c=bloc(T.cl_cluster),mdp=champ(c,T.cl_mdp,creerEl("input",{type:"password",autocomplete:"off"}));
 c.append(bouton(T.cl_cle,()=>lancer("cl_cle")),bouton(T.cl_distribuer,()=>{lancer("cl_distribuer",{mdp:mdp.value});mdp.value=""}),bouton(T.cl_sonder,()=>lancer("cl_sonder")),
  bouton(T.cl_retirer_tombes,()=>lancer("cl_retirer")),bouton(T.cl_replication,()=>lancer("cl_replication")));
 const s=bloc(T.cl_services);for(const sec of d.services){const f=creerEl("fieldset");f.append(creerEl("legend",{textContent:sec.libelle}));services[sec.section]={};
  for(const x of sec.champs)services[sec.section][x.cle]=champ(f,x.libelle,saisie(x.cle,x.valeur,x.choix.length?x.choix:null));s.append(f)}
 s.append(bouton(T.op_enregistrer,()=>lancer("cl_services",{services:Object.fromEntries(Object.entries(services).map(([k,v])=>[k,Object.fromEntries(Object.entries(v).map(([c,w])=>[c,lire(w)]))]))})));
 rafraichir(d)};
const charger=async()=>{if(carte.hidden||!tete.open)return;const d=await appel("cl_etat");if(!d)return;if(modifie)rafraichir(d);else dessiner(d)};
tete.addEventListener("toggle",charger);$("msr").addEventListener("click",charger)})()</script>"""
