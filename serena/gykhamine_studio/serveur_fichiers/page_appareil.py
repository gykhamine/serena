"""Demandes faites à l'appareil du navigateur (micro, caméra, écran, localisation…) : panneaux flottants de la page.

Un script écrit `demander_appareil("micro")` ou `flux_appareil("camera")` (canal.FONCTION). La demande suit le même chemin que
`input()` : la réponse est un JSON sur une ligne, les médias passent par l'envoi de fichier du canal. Rien n'est ajouté côté serveur.
Ajouter un appareil = ajouter une entrée dans APPAREILS."""

SCRIPT = r"""<script>window.SerenaAppareil=(()=>{
const L=()=>window.APPAREIL_T||T, panneaux=new Map(), vues=new Set(), MAX=45e6;
const el=(n,p={})=>Object.assign(document.createElement(n),p);
const bt=(texte,f)=>el("button",{type:"button",textContent:texte,onclick:f});
const horodate=()=>new Date().toISOString().replace(/\D/g,"").slice(0,17);
const duree=ms=>{const s=Math.floor(ms/1000);return String(Math.floor(s/60)).padStart(2,"0")+":"+String(s%60).padStart(2,"0")};
const extension=type=>type.includes("mp4")?"mp4":type.includes("ogg")?"ogg":"webm";

// WAV 16 kHz mono : lisible tel quel par whisper-server et par le module wave de Python
async function wav(blob){const ac=new AudioContext();let son;try{son=await ac.decodeAudioData(await blob.arrayBuffer())}finally{ac.close()}
 const hors=new OfflineAudioContext(1,Math.max(1,Math.ceil(son.duration*16000)),16000),src=hors.createBufferSource();src.buffer=son;src.connect(hors.destination);src.start();
 const d=(await hors.startRendering()).getChannelData(0),v=new DataView(new ArrayBuffer(44+d.length*2)),mot=(p,s)=>[...s].forEach((c,i)=>v.setUint8(p+i,c.charCodeAt(0)));
 mot(0,"RIFF");v.setUint32(4,36+d.length*2,true);mot(8,"WAVE");mot(12,"fmt ");v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);
 v.setUint32(24,16000,true);v.setUint32(28,32000,true);v.setUint16(32,2,true);v.setUint16(34,16,true);mot(36,"data");v.setUint32(40,d.length*2,true);
 for(let i=0;i<d.length;i++)v.setInt16(44+i*2,Math.max(-1,Math.min(1,d[i]))*32767,true);
 return new Blob([v],{type:"audio/wav"})}

function chrono(p){const z=el("div",{textContent:"00:00"});z.style.cssText="font:600 1.4em monospace;text-align:center";let total=0,depuis=0;
 const lire=()=>total+(depuis?Date.now()-depuis:0),i=setInterval(()=>z.textContent=duree(lire()),200);p.auStop(()=>clearInterval(i));
 return {vue:z,partir(){depuis=Date.now()},figer(){total=lire();depuis=0},zero(){total=0;depuis=0}}}

function spectre(p,flux){const c=el("canvas",{width:280,height:60});c.style.width="100%";const ac=new AudioContext(),a=ac.createAnalyser();a.fftSize=128;
 ac.createMediaStreamSource(flux).connect(a);ac.resume();const d=new Uint8Array(a.frequencyBinCount),g=c.getContext("2d");let image;
 (function tracer(){image=requestAnimationFrame(tracer);a.getByteFrequencyData(d);g.clearRect(0,0,c.width,c.height);g.fillStyle="#5880b8";
  const l=c.width/d.length;d.forEach((v,i)=>g.fillRect(i*l,c.height-v/255*c.height,l-1,v/255*c.height))})();
 p.auStop(()=>{cancelAnimationFrame(image);ac.close()});return c}

// enregistrement avec démarrer / pause / arrêter, puis écoute ou aperçu avant l'envoi
function enregistreur(p,flux,genre){const z=el("div"),temps=chrono(p),boutons=el("div"),apercu=el("div");let r=null,poids=0,morceaux=[];
 const demarrer=()=>{morceaux=[];poids=0;apercu.replaceChildren();r=new MediaRecorder(flux);
  r.ondataavailable=e=>{morceaux.push(e.data);poids+=e.data.size;if(poids>MAX&&r.state!="inactive")r.stop()};
  r.onstop=async()=>{temps.figer();if(p.detruit)return;let blob=new Blob(morceaux,{type:r.mimeType}),nom=genre+"-"+horodate()+"."+extension(r.mimeType);
   if(genre=="micro"&&p.o.format!="original")try{blob=await wav(blob);nom=nom.replace(/\.\w+$/,".wav")}catch(e){}
   const m=el(genre=="micro"?"audio":"video",{controls:true,playsInline:true,src:URL.createObjectURL(blob)});m.style.cssText="width:100%;max-height:35vh";
   apercu.replaceChildren(m,bt(L().ap_envoyer,()=>p.livrer({nom,blob})));boutons.replaceChildren(bt(L().ap_recommencer,demarrer))};
  r.start(1000);temps.zero();temps.partir();
  const pause=bt(L().ap_pause,()=>{if(r.state=="recording"){r.pause();temps.figer();pause.textContent=L().ap_reprendre}else{r.resume();temps.partir();pause.textContent=L().ap_pause}});
  boutons.replaceChildren(pause,bt(L().ap_arreter,()=>r.stop()))};
 p.auStop(()=>{if(r&&r.state!="inactive")r.stop()});
 boutons.append(bt(L().ap_demarrer,demarrer));z.append(temps.vue,boutons,apercu);return z}

// micro en direct : des WAV autonomes et successifs, sans rien garder dans la page
function microDirect(p,flux){const z=el("div"),temps=chrono(p),boutons=el("div");let actif=false,r=null,minuteur;
 const tour=()=>{if(!actif)return;const bouts=[];r=new MediaRecorder(flux);r.ondataavailable=e=>bouts.push(e.data);
  r.onstop=async()=>{const blob=new Blob(bouts,{type:r.mimeType});tour();if(p.detruit||!blob.size)return;
   try{p.produire({nom:"micro-"+horodate()+".wav",blob:await wav(blob)})}catch(e){}};
  r.start();minuteur=setTimeout(()=>r.stop(),1000*(p.o.secondes||3))};
 const basculer=bt(L().ap_demarrer,()=>{actif=!actif;basculer.textContent=actif?L().ap_pause:L().ap_reprendre;
  if(actif){temps.partir();tour()}else{temps.figer();clearTimeout(minuteur);r.stop()}});
 p.auStop(()=>{actif=false;clearTimeout(minuteur);if(r&&r.state!="inactive")r.stop()});
 boutons.append(basculer,bt(L().ap_arreter,()=>p.fermer()));z.append(temps.vue,boutons);return z}

// caméra et écran : aperçu, photo, vidéo, ou images JPEG en direct (cv2.imread les lit directement)
function image(p,flux,genre){const z=el("div"),v=el("video",{autoplay:true,muted:true,playsInline:true,srcObject:flux});v.style.cssText="width:100%;max-height:45vh;background:#000";
 const prendre=()=>new Promise(ok=>{if(!v.videoWidth)return ok(null);const c=el("canvas",{width:v.videoWidth,height:v.videoHeight});c.getContext("2d").drawImage(v,0,0);c.toBlob(ok,"image/jpeg",p.o.qualite||.85)});
 z.append(v);
 if(p.direct){let actif=false,i;const basculer=bt(L().ap_demarrer,()=>{actif=!actif;basculer.textContent=actif?L().ap_pause:L().ap_reprendre;clearInterval(i);
   if(actif)i=setInterval(async()=>{const blob=await prendre();if(blob&&actif)p.produire({nom:genre+"-"+horodate()+".jpg",blob},true)},1000*(p.o.intervalle||.5))});
  p.auStop(()=>{actif=false;clearInterval(i)});z.append(basculer,bt(L().ap_arreter,()=>p.fermer()));return z}
 if(p.o.mode!="video")z.append(bt(L().ap_photo,async()=>{const blob=await prendre();if(blob)p.livrer({nom:genre+"-"+horodate()+".jpg",blob})}));
 if(p.o.mode!="photo")z.append(enregistreur(p,flux,genre));
 return z}

async function media(p,contraintes,ecran){const flux=await (ecran?navigator.mediaDevices.getDisplayMedia(contraintes):navigator.mediaDevices.getUserMedia(contraintes));
 const couper=()=>flux.getTracks().forEach(t=>t.stop());if(p.detruit){couper();return null}p.auStop(couper);return flux}

const position=g=>{const c=g.coords;return {latitude:c.latitude,longitude:c.longitude,precision:c.accuracy,altitude:c.altitude,vitesse:c.speed,cap:c.heading,horodatage:g.timestamp}};

// {securise : exige HTTPS ou localhost ; present : le navigateur le propose ; ouvrir(p) : appelé après le clic « Autoriser »}
const APPAREILS={
 micro:{securise:true,present:()=>!!navigator.mediaDevices&&!!window.MediaRecorder,async ouvrir(p){const flux=await media(p,{audio:true});if(!flux)return;
  p.corps.replaceChildren(spectre(p,flux),p.direct?microDirect(p,flux):enregistreur(p,flux,"micro"))}},
 camera:{securise:true,popup:true,present:()=>!!navigator.mediaDevices,async ouvrir(p){
  let choisi=null;const monter=async()=>{p.arreterTout();const flux=await media(p,{video:choisi?{deviceId:{exact:choisi}}:{facingMode:p.o.face||"environment"},audio:!p.direct&&(p.o.mode=="video"||!!p.o.son)});if(!flux)return;
   const cameras=(await navigator.mediaDevices.enumerateDevices()).filter(d=>d.kind=="videoinput");p.corps.replaceChildren(image(p,flux,"camera"));
   if(cameras.length>1){const s=el("select");cameras.forEach((d,i)=>s.append(new Option(d.label||String(i+1),d.deviceId)));
    s.value=flux.getVideoTracks()[0].getSettings().deviceId;s.onchange=()=>{choisi=s.value;monter().catch(e=>p.erreur(e))};p.corps.prepend(s)}};
  await monter()}},
 ecran:{securise:true,popup:true,present:()=>!!navigator.mediaDevices?.getDisplayMedia,async ouvrir(p){const flux=await media(p,{video:true},true);if(flux)p.corps.replaceChildren(image(p,flux,"ecran"))}},
 localisation:{securise:true,present:()=>!!navigator.geolocation,async ouvrir(p){const reglages={enableHighAccuracy:p.o.precision!==false,timeout:20000};
  if(!p.direct){navigator.geolocation.getCurrentPosition(g=>p.livrer({donnees:position(g)}),e=>p.erreur(e),reglages);return}
  const vue=el("div"),w=navigator.geolocation.watchPosition(g=>{const d=position(g);vue.textContent=d.latitude.toFixed(5)+", "+d.longitude.toFixed(5)+" (±"+Math.round(d.precision)+" m)";p.produire({donnees:d},true)},e=>p.erreur(e),reglages);
  p.auStop(()=>navigator.geolocation.clearWatch(w));p.corps.replaceChildren(vue,bt(L().ap_arreter,()=>p.fermer()))}},
 notification:{securise:true,present:()=>"Notification" in window,async ouvrir(p){const accord=await Notification.requestPermission();
  if(accord!="granted")throw new DOMException(accord,"NotAllowedError");
  if(p.o.texte)try{new Notification(p.titre,{body:p.o.texte})}catch(e){const s=await navigator.serviceWorker?.getRegistration();if(!s)throw e;s.showNotification(p.titre,{body:p.o.texte})}
  p.livrer({donnees:{accord}})}},
 presse_papiers:{securise:true,present:()=>!!navigator.clipboard?.readText,async ouvrir(p){p.livrer({donnees:{texte:await navigator.clipboard.readText()}})}},
 orientation:{securise:true,present:()=>"DeviceOrientationEvent" in window,async ouvrir(p){
  if(DeviceOrientationEvent.requestPermission&&await DeviceOrientationEvent.requestPermission()!="granted")throw new DOMException("","NotAllowedError");
  let recu=false;const lire=e=>{if(e.alpha===null)return;const d={alpha:e.alpha,beta:e.beta,gamma:e.gamma};
   if(p.direct)p.produire({donnees:d},true);else if(!recu){recu=true;p.livrer({donnees:d})}};
  addEventListener("deviceorientation",lire);p.auStop(()=>removeEventListener("deviceorientation",lire));
  const delai=setTimeout(()=>{if(!recu&&!p.direct)p.erreur(L().ap_indisponible)},5000);p.auStop(()=>clearTimeout(delai));
  p.corps.replaceChildren(bt(L().ap_arreter,()=>p.fermer()))}},
 contacts:{securise:true,present:()=>!!navigator.contacts?.select,async ouvrir(p){
  p.livrer({donnees:{contacts:await navigator.contacts.select(p.o.champs||["name","tel","email"],{multiple:p.o.multiple!==false})}})}},
 fichier:{present:()=>true,async ouvrir(p){const i=el("input",{type:"file",accept:p.o.accept||""});if(p.o.capture)i.capture=p.o.capture;
  i.onchange=()=>{const f=i.files[0];if(f)p.livrer({nom:f.name,blob:f})};p.corps.replaceChildren(i)}},
 infos:{present:()=>true,async ouvrir(p){const b=await navigator.getBattery?.().catch(()=>null);
  p.livrer({donnees:{navigateur:navigator.userAgent,langue:navigator.language,en_ligne:navigator.onLine,tactile:navigator.maxTouchPoints>0,
   ecran:[screen.width,screen.height,devicePixelRatio],fuseau:Intl.DateTimeFormat().resolvedOptions().timeZone,batterie:b&&{niveau:b.level,en_charge:b.charging}}})}},
};

function deplacable(d,poignee){poignee.style.cssText="cursor:move;touch-action:none;display:flex;justify-content:space-between;align-items:center;gap:.6em;font-weight:bold";
 poignee.onpointerdown=e=>{if(e.target.tagName=="BUTTON")return;const r=d.getBoundingClientRect(),dx=e.clientX-r.left,dy=e.clientY-r.top;poignee.setPointerCapture(e.pointerId);
  poignee.onpointermove=m=>Object.assign(d.style,{left:Math.max(0,m.clientX-dx)+"px",top:Math.max(0,m.clientY-dy)+"px",right:"auto",bottom:"auto",transform:"none"})};
 poignee.onpointerup=()=>poignee.onpointermove=null}

function ouvrir(q,ctx){const o=q.options||{},cle=ctx.cle+":"+(o.session||q.n),deja=panneaux.get(cle);
 if(deja)return deja.question(q);
 if(vues.has(q.n))return;vues.add(q.n);
 const a=APPAREILS[q.appareil],stops=[],file=[];let courant=q,dernier=q.n,envoi=false,fin=false,faute=null,minuteur;
 const d=el("div"),entete=el("div"),corps=el("div"),titre=q.titre||q.appareil;
 d.style.cssText="position:fixed;z-index:1000;width:min(22em,92vw);max-height:88vh;overflow:auto;box-sizing:border-box;padding:.7em;border:1px solid #8886;border-radius:.9em;background:Canvas;color:CanvasText;box-shadow:0 8px 30px #0006;"
  +(a?.popup?"left:50%;top:50%;transform:translate(-50%,-50%)":"right:1em;bottom:1em");
 const p={o,corps,titre,direct:!!o.direct,detruit:false,
  auStop:f=>stops.push(f),
  arreterTout(){stops.splice(0).forEach(f=>{try{f()}catch(e){}})},
  detruire(){p.detruit=true;clearTimeout(minuteur);p.arreterTout();d.remove();panneaux.delete(cle)},
  async repondre(valeur){if(!courant)return;const n=courant.n;courant=null;
   try{await ctx.repondre(n,valeur)}catch(e){window.noter?.(String(e),false);p.detruire();return}ctx.suite?.()},
  async emballer(x){if(x.blob)return JSON.stringify({chemin:await ctx.envoyer(x.nom,x.blob)});
   const texte=JSON.stringify({donnees:x.donnees});if(texte.length<3000)return texte;      // la réponse d'une question est limitée
   return JSON.stringify({fichier_donnees:await ctx.envoyer("donnees.json",new Blob([JSON.stringify(x.donnees)]))})},
  async livrer(x){if(envoi||p.detruit)return;envoi=true;p.arreterTout();corps.textContent=L().ap_envoi;
   try{await p.repondre(await p.emballer(x));p.detruire()}catch(e){envoi=false;p.erreur(e)}},
  produire(x,dernierSeul){if(fin||p.detruit)return;if(dernierSeul)file.length=0;file.push(x);if(file.length>20)file.shift();p.vider()},
  async vider(){if(envoi||!courant||!file.length||p.detruit)return;envoi=true;
   try{await p.repondre(await p.emballer(file.shift()))}catch(e){p.erreur(e)}envoi=false},
  question(q2){if(q2.n===dernier)return;dernier=q2.n;courant=q2;
   if(faute!==null)p.repondre(JSON.stringify({erreur:faute})).then(p.detruire);else if(fin)p.repondre("").then(p.detruire);else p.vider()},
  // fermer : "" met fin à la demande (None côté script) ; en direct, attend la question suivante pour le dire
  fermer(){fin=true;p.arreterTout();d.hidden=true;if(courant)p.repondre(faute!==null?JSON.stringify({erreur:faute}):"").then(p.detruire)},
  erreur(e){if(p.detruit)return;faute=String(e?.name?e.name+" "+(e.message||""):e?.message||e).trim();p.arreterTout();d.hidden=false;
   corps.replaceChildren(el("p",{textContent:L().ap_refus+" : "+faute}),bt(L().fermer,p.fermer))}};
 panneaux.set(cle,p);
 entete.append(el("span",{textContent:titre}),bt("✕",p.fermer));d.append(entete,corps);document.body.append(d);deplacable(d,entete);
 // surveille l'exécution : panneau (et micro, caméra) coupé dès qu'elle finit ; en direct, va chercher la question suivante
 const surveiller=async()=>{try{const e=await ctx.lire();if(p.detruit)return;if(e.fini)return p.detruire();
   const s=e.demande;if(s&&s.genre=="appareil"&&s.options?.session&&s.options.session===o.session)p.question(s)}catch(e){}
  if(!p.detruit)minuteur=setTimeout(surveiller,p.direct&&!courant?250:2000)};
 minuteur=setTimeout(surveiller,p.direct?250:2000);
 if(!a||!a.present())return p.erreur(!window.isSecureContext&&a?.securise?L().ap_non_securise:L().ap_indisponible);
 if(a.securise&&!window.isSecureContext)return p.erreur(L().ap_non_securise);
 corps.append(el("p",{textContent:o.texte||""}),bt(L().ap_autoriser,async()=>{corps.textContent=L().ap_attente;
  try{await a.ouvrir(p)}catch(e){p.erreur(e)}}))}

// adaptateur des exécutions du canal (page principale)
function canal(e,suite){ouvrir(e.demande,{cle:e.id,suite,
 lire:async()=>{const x=(await canalAppel({action:"liste"})).executions.find(y=>y.id===e.id);return {fini:!x||x.etat!="cours",demande:x?.demande}},
 envoyer:async(nom,blob)=>(await canalAppel({action:"envoyer",projet:e.projet,nom},blob)).chemin,
 repondre:(n,v)=>canalAppel({action:"repondre",id:e.id,n},v)})}

return {ouvrir,canal,APPAREILS}})()</script>"""
