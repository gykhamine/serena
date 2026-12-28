"""page_ops — page web : réplication PostgreSQL / Redis / NFS et venv du projet ouvert (route /ops, logique widgets/control_panel/web_ops.py)."""

SCRIPT = r"""<script>(()=>{const carte=$("msc"),racine=$("opz");if(!racine)return;
const etat=creerEl("p",{role:"status"}),journal=creerEl("pre"),saisies={},boutons=[];
journal.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere;max-height:20em;overflow:auto";
let dernier={},minuteur=0,restant=0;
const appel=async(action,plus={})=>{if($("c").value.trim().length!=$("c").maxLength)return;
 try{const r=await fetch("/ops",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent(($("cp_admin")?.value.trim()||""))},body:JSON.stringify({...plus,action})});
  if(!r.ok)throw await r.text()||T.echec;const d=await r.json();
  if(d.erreur){etat.textContent=(T["op_err_"+d.erreur]||d.erreur)+(d.champ?" : "+d.champ:"");return}
  etat.textContent="";montrer(d,action=="etat"&&!plus.remplir);return d}catch(e){etat.textContent=String(e)}};
const suivre=()=>{clearTimeout(minuteur);if(restant-->0&&!carte.hidden)minuteur=setTimeout(async()=>{await appel("etat");suivre()},2000)};
const lancer=async(action,plus)=>{if(await appel(action,plus)){restant=150;suivre()}};
let auto,archives;
const options=(s,l)=>{const v=s.value;s.replaceChildren(...l.map(([v,t])=>new Option(t,v)));if(l.some(x=>x[0]==v))s.value=v};
const montrer=(d,garder)=>{dernier=d;
 if(d.disques){const cur=d.reglages.pg_device,l=[["",T.op_pg_sans_disque],...d.disques.map(x=>[x.path,x.path+" — "+(x.label||x.model||"")+" "+(x.size_bytes/1e9).toFixed(1)+" GB"+(x.mounted?" ✔ "+x.mountpoint:"")])];
  if(cur&&!l.some(x=>x[0]==cur))l.push([cur,cur]);options(saisies.pg_device,l)}auto.checked=d.auto;options(archives,d.sauvegardes.map(n=>[n,n]));
 autres(d.autres);
 if(d.disques){options(disques,d.disques.map(x=>[x.path,x.path+" "+(x.label||x.model)+" "+(x.size_bytes/1e9).toFixed(1)+" GB"+(x.mounted?" ✔ "+x.mountpoint:"")]))}journal.textContent=d.journal;journal.scrollTop=journal.scrollHeight;
 for(const[c,w]of Object.entries(saisies)){if(c.endsWith("password"))w.placeholder=d.definis.includes(c)?T.op_defini:"";else if(!garder&&document.activeElement!=w)w.value=d.reglages[c]}
 vt.textContent=!d.projet?T.op_err_projet:d.projet+" — "+d.venv+" : "+(d.venv_pret?T.op_venv_pret:T.op_venv_absent)};
const champ=(parent,c,texte)=>{const l=creerEl("label",{textContent:texte}),w=creerEl("input",{type:c.endsWith("password")?"password":"text",autocomplete:"off",autocapitalize:"off"});
 l.style.display="block";w.style.cssText="display:block;width:100%;box-sizing:border-box";l.append(w);parent.append(l);saisies[c]=w};
const bloc=titre=>{const d=creerEl("details");d.append(creerEl("summary",{textContent:titre}));racine.append(d);return d};
const confirmer=async(texte,attendu)=>{const d=boite(texte),w=creerEl("input",{type:"text",autocapitalize:"off",placeholder:attendu});w.style.cssText="display:block;width:100%;box-sizing:border-box";
 return new Promise(ok=>{let oui=false;d.append(creerEl("p",{textContent:T.op_retaper+" « "+attendu+" »"}),w,bouton(T.op_confirmer,()=>{if(w.value.trim()==attendu){oui=true;d.close()}}),bouton(T.fermer,()=>d.close()));d.addEventListener("close",()=>ok(oui));d.showModal()})};
for(const[s,nom,champs]of[["pg","PostgreSQL",["primary_host","primary_port","repl_user","repl_slot","repl_password"]],["redis","Redis",["primary_host","primary_port","repl_password"]],["nfs","NFS",["primary_host","repl_port","repl_password"]]]){
 const b=bloc(T.op_replication+" "+nom),cles=champs.map(c=>s+"_"+c);
 for(const[i,c]of champs.entries())champ(b,cles[i],T["op_"+c]);
 const enregistrer=()=>appel("regler",{reglages:Object.fromEntries(cles.map(c=>[c,saisies[c].value.trim()]))});
 b.append(bouton(T.op_enregistrer,enregistrer),bouton(T.op_statut,()=>lancer(s+"_statut")),
  bouton(T.op_primaire,async()=>{if(await enregistrer()&&await confirmer(nom+" : "+T.op_primaire,nom))lancer(s+"_primaire")}),
  bouton(T.op_secours,async()=>{const h=saisies[s+"_primary_host"].value.trim();if(!h){etat.textContent=T.op_err_hote;return}
   if(await enregistrer()&&await confirmer(T["op_"+s+"_alerte"],h))lancer(s+"_secours")}),
  bouton(T.op_promouvoir,async()=>{if(await confirmer(nom+" : "+T.op_promouvoir,nom))lancer(s+"_promouvoir")}))}
const liste=(parent,texte)=>{const s=creerEl("select");s.setAttribute("aria-label",texte);s.style.cssText="display:block;width:100%;box-sizing:border-box";parent.append(s);return s};
for(const[s,nom,champs,actions]of[
 ["pg","PostgreSQL",["device","mount_point","bind_ip","db_name","db_user","db_password","backup_dir","auto_backup_interval_min"],["initialiser","creer_base","demarrer","arreter","sauvegarder","infos"]],
 ["redis","Redis",["ip","port","data_dir","env_path","mode","use_persistence","update_env"],["demarrer","arreter","infos"]],
 ["nfs","NFS",["export_dir","server_mode","lan_network","client_server_ip","client_export_dir","client_mount_point","repl_interval_sec","checksum_interval_sec"],["demarrer","arreter","monter","demonter","integrite","infos"]]]){
 const b=bloc(nom),cles=champs.map(c=>s+"_"+c);
 for(const c of cles)champ(b,c,T["op_"+c]);
 const enregistrer=()=>appel("regler",{reglages:Object.fromEntries(cles.map(c=>[c,saisies[c].value.trim()]))});
 b.append(bouton(T.op_enregistrer,enregistrer),...actions.map(a=>bouton(T["op_"+s+"_"+a],async()=>{if(await enregistrer())lancer(s+"_"+a)})));
 if(s=="pg"){const choix=creerEl("select");choix.style.cssText=saisies.pg_device.style.cssText;saisies.pg_device.replaceWith(choix);saisies.pg_device=choix;
  const base=()=>saisies.pg_db_name.value.trim();
  auto=creerEl("input",{type:"checkbox"});const l=creerEl("label",{textContent:" "+T.op_pg_auto});l.style.display="block";l.prepend(auto);auto.onchange=()=>appel("pg_auto",{actif:auto.checked});
  archives=liste(b,T.op_pg_restaurer);
  b.append(l,archives,bouton(T.op_pg_restaurer,async()=>{if(archives.value&&await enregistrer()&&await confirmer(T.op_pg_restaurer+" : "+archives.value,base()))lancer("pg_restaurer",{archive:archives.value})}),
   bouton(T.op_pg_reinitialiser,async()=>{if(await enregistrer()&&await confirmer(T.op_pg_reinitialiser,base()))lancer("pg_reinitialiser")}))}}
const bd=bloc(T.op_disques),disques=liste(bd,T.op_disques);
bd.append(bouton(T.op_disques_lister,()=>appel("disques")),bouton(T.op_disques_monter,async()=>{if(disques.value&&await appel("disque",{chemin:disques.value})){restant=5;suivre()}}));
const autresZone=creerEl("div"),autresChamps={};racine.append(autresZone);
const autres=l=>{if(autresZone.childElementCount)return;for(const g of l){const b=creerEl("details"),w={};b.append(creerEl("summary",{textContent:g.titre}));autresZone.append(b);
 for(const[c,v]of Object.entries(g.reglages)){const e=creerEl("label",{textContent:c}),i=creerEl("input",{type:/password|secret/.test(c)?"password":"text",value:v,autocomplete:"off",autocapitalize:"off"});e.style.display="block";i.style.cssText="display:block;width:100%;box-sizing:border-box";e.append(i);b.append(e);w[c]=i}
 for(const n of g.actions){const texte=T["op_a_"+n]||n.replaceAll("_"," ");b.append(bouton(texte,async()=>{if(/arreter|desactiver|disable|enable|dns_|stop|reset|restaurer/.test(n)&&!await confirmer(texte,g.titre))return;
  lancer("autre",{titre:g.titre,nom:n,reglages:Object.fromEntries(Object.entries(w).map(([c,i])=>[c,i.value.trim()]))})}))}}};
const v=bloc(T.op_venv),vt=creerEl("p"),paquets=creerEl("input",{type:"text",autocapitalize:"off",placeholder:T.op_paquets});paquets.style.cssText="display:block;width:100%;box-sizing:border-box";
v.append(vt,bouton(T.op_venv_creer,()=>lancer("venv_creer")),paquets,bouton(T.op_venv_installer,()=>lancer("venv_installer",{paquets:paquets.value})),
 bouton(T.op_venv_exigences,()=>lancer("venv_exigences")),bouton(T.op_venv_liste,()=>lancer("venv_liste")),
 bouton(T.op_venv_dossier,()=>lancer("venv_dossier",{paquets:paquets.value})),
 bouton(T.op_venv_supprimer,async()=>{if(dernier.venv&&await confirmer(T.op_venv_supprimer,dernier.venv))lancer("venv_supprimer")}));
racine.append(etat,journal);
const charger=()=>{if(!carte.hidden)appel("etat",{remplir:1})};
new MutationObserver(charger).observe(carte,{attributes:true,attributeFilter:["hidden"]});$("msr").addEventListener("click",charger);charger()})()</script>"""
