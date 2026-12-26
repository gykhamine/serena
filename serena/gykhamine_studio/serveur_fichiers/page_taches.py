"""Côté page : les opérations longues partent en arrière-plan ; leur résultat est repris même après un rechargement."""

SCRIPT = r"""<script>
(()=>{const brut=window.fetch.bind(window),CLE="taches";
const longue=u=>/^\/(maj|installer|cloner)\b/.test(u)||/^\/(serena\?action=(verifier|maj|basculer)|git\?action=(?!branches))/.test(u);
const lire=()=>{try{return JSON.parse(sessionStorage.getItem(CLE))||{}}catch(e){return {}}};
const noterTache=(id,v)=>{const t=lire();if(v)t[id]=v;else delete t[id];try{sessionStorage.setItem(CLE,JSON.stringify(t))}catch(e){}};
// « Arrêter » dans le pop-up des processus
const arretable=(w,id,entetes)=>w?.arretable(async()=>{const r=await brut("/tache?annuler=1&id="+id,{method:"POST",headers:entetes}).catch(()=>null);
 noter(r?.ok?T.canal_arret_demande:T.canal_pas_arretable,!!r?.ok)});
async function suivre(id,entetes){
 for(;;){await new Promise(ok=>setTimeout(ok,1000));let r;
  try{r=await brut("/tache?id="+id,{method:"POST",headers:entetes})}catch(e){continue}   // réseau coupé, écran verrouillé : on reprend
  if(r.headers.get("X-Tache"))continue;
  noterTache(id);return r.status==404?new Response(T.tache_perdue,{status:502}):r}}
window.fetch=async(u,o={})=>{
 if(typeof u!="string"||!(longue(u)||u=="/ia"&&/"(instruction|question)"/.test(o.body)))return brut(u,o);
 const tache=[...taches].pop(),r=await brut(u,{...o,headers:{...o.headers,"X-Fond":"1"}}),id=r.headers.get("X-Tache");
 if(!id)return r;
 const code={"X-Code":o.headers["X-Code"]};noterTache(id,{nom:u.split("?")[0].slice(1),code});
 if(u!="/ia"&&tache&&!tache.exe)arretable(tache.poignee,id,code);return suivre(id,code)};
// page rechargée pendant une opération : son résultat est quand même annoncé
addEventListener("load",()=>{for(const[id,t]of Object.entries(lire())){const w=attente(t.nom);
 if(t.nom!="ia")arretable(w,id,t.code);
 suivre(id,t.code).then(async r=>{const x=await r.text();noter(t.nom+" : "+(r.ok?T.git_ok:T.echec+"\n"+x),r.ok,12000)}).finally(()=>w.fin())}});
})();
</script>"""
