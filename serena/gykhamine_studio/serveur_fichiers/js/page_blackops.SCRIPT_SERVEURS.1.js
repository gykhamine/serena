(()=>{const zone=$("srv");if(!zone)return;const corps=$("srvc"),montes=new Map();let minuteur=0,propose="";
 const source=creerEl("select"),port=creerEl("input",{type:"number",min:1,max:65535}),ajouter=creerEl("button",{type:"button",textContent:T.fp_sd_ajouter}),
  ls=creerEl("label",{textContent:T.fp_sd_source}),lp=creerEl("label",{textContent:T.fp_sd_port}),vide=creerEl("p",{textContent:T.fp_sd_vide}),boite=creerEl("div");
 ls.append(source);lp.append(port);corps.append(ls,lp,ajouter,vide,boite);
 const lister=()=>{const o=[...($("fq")?.options||[])].filter(x=>!x.value.startsWith("@")),v=source.value;if(o.length!=source.options.length){source.replaceChildren(...o.map(x=>x.cloneNode(true)));if(v)source.value=v}};
 source.onfocus=source.onpointerdown=lister;
 ajouter.onclick=()=>{if(source.value)agir({action:"ajouter",projet:source.value,port:port.value},ajouter)};
 function peindre(r){lister();vide.hidden=!!r.serveurs.length;if(port.value===""||port.value===propose)port.value=propose=String(r.libre);
  const vus=new Set();
  for(const s of r.serveurs){const cle=s.id+":"+s.nom;vus.add(cle);let m=montes.get(cle);
   if(!m){const d=creerEl("details",{open:!montes.size}),titre=creerEl("summary"),dedans=creerEl("div"),retirer=creerEl("button",{type:"button",textContent:T.fp_sd_retirer});
    retirer.onclick=async()=>{if(await demander(T.fp_sd_confirmer))agir({action:"retirer",id:s.id},retirer)};
    d.append(titre,dedans,retirer);boite.append(d);montes.set(cle,m={d,titre});monterServeur(zone,dedans,s.id)}
   m.titre.textContent=(s.marche?"● ":"○ ")+s.nom+" — "+s.port}
  for(const [cle,m] of montes)if(!vus.has(cle)){m.d.remove();montes.delete(cle)}}
 async function agir(d,b){clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;if(b)b.disabled=true;
  try{const x=await fetch("/serveurs",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(d)});if(!x.ok)throw await x.text()||T.echec+" (HTTP "+x.status+")";const r=await x.json();peindre(r);if(r.message)noter(r.message,r.ok)}
  catch(e){if(d.action!="liste")noter(texteEchec(e),false)}
  if(b)b.disabled=false;if(!zone.hidden)minuteur=setTimeout(()=>agir({action:"liste"}),4000)}
 new MutationObserver(()=>{clearTimeout(minuteur);if(!zone.hidden)agir({action:"liste"})}).observe(zone,{attributes:true,attributeFilter:["hidden"]});
 if(!zone.hidden)agir({action:"liste"});$("c").addEventListener("input",()=>agir({action:"liste"}))})();
