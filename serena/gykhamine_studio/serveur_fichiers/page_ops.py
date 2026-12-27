"""page_ops — page web : réplication PostgreSQL / Redis / NFS et venv du projet ouvert (route /ops, logique widgets/control_panel/web_ops.py)."""

SCRIPT = r"""<script>(()=>{const carte=$("msc"),racine=$("opz");if(!racine)return;
const etat=creerEl("p",{role:"status"}),journal=creerEl("pre"),saisies={},boutons=[];
journal.style.cssText="white-space:pre-wrap;overflow-wrap:anywhere;max-height:20em;overflow:auto";
let dernier={},minuteur=0,restant=0;
const appel=async(action,plus={})=>{if($("c").value.trim().length!=$("c").maxLength)return;
 try{const r=await fetch("/ops",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent($("msa").value.trim())},body:JSON.stringify({...plus,action})});
  if(!r.ok)throw await r.text()||T.echec;const d=await r.json();
  if(d.erreur){etat.textContent=(T["op_err_"+d.erreur]||d.erreur)+(d.champ?" : "+d.champ:"");return}
  etat.textContent="";montrer(d,action=="etat"&&!plus.remplir);return d}catch(e){etat.textContent=String(e)}};
const suivre=()=>{clearTimeout(minuteur);if(restant-->0&&!carte.hidden)minuteur=setTimeout(async()=>{await appel("etat");suivre()},2000)};
const lancer=async(action,plus)=>{if(await appel(action,plus)){restant=150;suivre()}};
const montrer=(d,garder)=>{dernier=d;journal.textContent=d.journal;journal.scrollTop=journal.scrollHeight;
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
const v=bloc(T.op_venv),vt=creerEl("p"),paquets=creerEl("input",{type:"text",autocapitalize:"off",placeholder:T.op_paquets});paquets.style.cssText="display:block;width:100%;box-sizing:border-box";
v.append(vt,bouton(T.op_venv_creer,()=>lancer("venv_creer")),paquets,bouton(T.op_venv_installer,()=>lancer("venv_installer",{paquets:paquets.value})),
 bouton(T.op_venv_exigences,()=>lancer("venv_exigences")),bouton(T.op_venv_liste,()=>lancer("venv_liste")),
 bouton(T.op_venv_supprimer,async()=>{if(dernier.venv&&await confirmer(T.op_venv_supprimer,dernier.venv))lancer("venv_supprimer")}));
racine.append(etat,journal);
const charger=()=>{if(!carte.hidden)appel("etat",{remplir:1})};
new MutationObserver(charger).observe(carte,{attributes:true,attributeFilter:["hidden"]});$("msr").addEventListener("click",charger);charger()})()</script>"""
