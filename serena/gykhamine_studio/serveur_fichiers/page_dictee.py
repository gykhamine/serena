"""Bouton « Dicter » à côté de chaque champ de consigne destiné à l'IA. La page capture seulement le son ;
la reconnaissance est faite par Serena (transcription.py)."""

SCRIPT = r"""<script>
(()=>{
 let enCours=null;      // une seule dictée à la fois
 // WAV 16 kHz mono, lisible par whisper-server et par le module wave de Python
 async function wav(blob){const ac=new AudioContext();let son;try{son=await ac.decodeAudioData(await blob.arrayBuffer())}finally{ac.close()}
  const hors=new OfflineAudioContext(1,Math.max(1,Math.ceil(son.duration*16000)),16000),src=hors.createBufferSource();src.buffer=son;src.connect(hors.destination);src.start();
  const d=(await hors.startRendering()).getChannelData(0),v=new DataView(new ArrayBuffer(44+d.length*2)),mot=(p,s)=>[...s].forEach((c,i)=>v.setUint8(p+i,c.charCodeAt(0)));
  mot(0,"RIFF");v.setUint32(4,36+d.length*2,true);mot(8,"WAVE");mot(12,"fmt ");v.setUint32(16,16,true);v.setUint16(20,1,true);v.setUint16(22,1,true);
  v.setUint32(24,16000,true);v.setUint32(28,32000,true);v.setUint16(32,2,true);v.setUint16(34,16,true);mot(36,"data");v.setUint32(40,d.length*2,true);
  for(let i=0;i<d.length;i++)v.setInt16(44+i*2,Math.max(-1,Math.min(1,d[i]))*32767,true);
  return new Blob([v],{type:"audio/wav"})}
 function inserer(champ,texte){const a=champ.selectionStart??champ.value.length,f=champ.selectionEnd??a,avant=champ.value.slice(0,a);
  champ.setRangeText((avant&&!/\s$/.test(avant)?" ":"")+texte,a,f,"end");champ.dispatchEvent(new Event("input",{bubbles:true}));champ.focus()}
 // même aspect que le GTK (MicContextButton + SpectrogramWidget)
 const style=document.createElement("style");style.textContent=`
  .dictee{display:flex;flex-direction:column;gap:6px;margin:.4em 0;min-width:0}
  .dictee [hidden]{display:none!important}
  .dictee canvas{display:block;width:100%;height:48px;box-sizing:border-box;border:1px solid #33373c}
  .dictee .rec{font-variant-numeric:tabular-nums;text-align:center}
  .dictee .rec b{color:#e74c3c}
  .dictee .ctl{display:flex;gap:6px;justify-content:center;align-items:center}
  .dictee .ctl button{width:2.6em!important;height:2.6em;padding:0!important;margin:0!important;display:grid;place-items:center;flex:none}
  .dictee .ctl button.actif{background:#c0392b!important;color:#fff!important}
  .dictee svg{width:1.3em;height:1.3em;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}`;
 document.head.append(style);
 const svg=d=>'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+d+'"/></svg>';
 const ICO={micro:svg("M9 6a3 3 0 0 1 6 0v5a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3M8 21h8"),pause:svg("M8 5v14M16 5v14"),
  lecture:svg("M7 5l12 7-12 7z"),ok:svg("M4 12l5 5L20 6"),non:svg("M6 6l12 12M18 6L6 18")};
 function spectre(canvas,flux){const ac=new AudioContext(),an=ac.createAnalyser(),N=32;an.fftSize=1024;an.smoothingTimeConstant=0;
  ac.createMediaStreamSource(flux).connect(an);ac.resume();
  const d=new Float32Array(an.frequencyBinCount),niv=Array(N).fill(0),cretes=Array(N).fill(0),max=d.length-1;
  const bords=Array.from({length:N+1},(_,i)=>Math.min(max,Math.floor(Math.pow(d.length,i/N))));
  const t=setInterval(()=>{an.getFloatFrequencyData(d);const w=canvas.width=canvas.clientWidth||280,h=canvas.height=48,g=canvas.getContext("2d");
   g.fillStyle="#000";g.fillRect(0,0,w,h);const l=Math.max(1,(w-2*(N-1))/N);
   for(let i=0;i<N;i++){const bas=bords[i],haut=Math.max(bords[i+1],bas+1);let m=0;for(let k=bas;k<haut;k++)m+=Math.pow(10,d[k]/20);
    // +60 dB : l'analyseur divise par la taille de la FFT, pas le calcul du GTK
    const v=Math.max(0,Math.min(1,(20*Math.log10(m/(haut-bas)+1e-12)+120)/60));
    niv[i]=v>niv[i]?v:niv[i]*.72+v*.28;cretes[i]=v>=cretes[i]?v:Math.max(0,cretes[i]-.02);const x=i*(l+2);
    g.fillStyle="#4aa3df";g.fillRect(x,h-niv[i]*h,l,niv[i]*h);
    if(cretes[i]>.01){g.fillStyle="#6bcfff";g.fillRect(x,Math.max(0,h-cretes[i]*h-1),l,2)}}},64);
  return()=>{clearInterval(t);ac.close()}}
 window.boutonDictee=champ=>{const el=(n,c)=>{const e=document.createElement(n);if(c)e.className=c;return e};
  const bloc=el("div","dictee"),rec=el("div","rec"),point=el("b"),temps=el("span"),toile=el("canvas"),ctl=el("div","ctl"),etat=el("span");
  const btn=(ico,titre)=>{const b=el("button");b.type="button";poser(b,ico,titre);return b};
  const poser=(b,ico,titre)=>{b.innerHTML=ICO[ico];b.title=titre;b.setAttribute("aria-label",titre)};
  const micro=btn("micro",T.fp_dicter),ok=btn("ok",T.fp_dictee_terminer),non=btn("non",T.fp_dictee_annuler);
  point.textContent="● ";rec.append(point,temps);ctl.append(micro,ok,non,etat);bloc.append(rec,toile,ctl);
  const repos=()=>{rec.hidden=toile.hidden=ok.hidden=non.hidden=true;micro.disabled=false;micro.classList.remove("actif");poser(micro,"micro",T.fp_dicter);etat.textContent=""};
  repos();let commande=null;
  ok.onclick=()=>commande?.finir();non.onclick=()=>commande?.annuler();
  micro.onclick=async()=>{if(commande)return commande.pause();if(enCours)return noter(T.occupe,false);
   if(!navigator.mediaDevices||!window.MediaRecorder)return noter(T.fp_dictee_micro,false,12000);
   const moi=enCours={};micro.disabled=true;let flux,veille,chrono,arreter;const morceaux=[];
   try{flux=await navigator.mediaDevices.getUserMedia({audio:true});
    if(!champ.isConnected)return;
    const r=new MediaRecorder(flux),dialogue=champ.closest("dialog");let abandon=false,ms=0,dernier=Date.now(),clignote=false;
    const fini=new Promise(f=>r.onstop=f);r.ondataavailable=e=>morceaux.push(e.data);
    const finir=()=>{if(r.state!="inactive")r.stop()},annuler=()=>{abandon=true;finir()};
    const afficher=()=>{const s=Math.floor(ms/1000);temps.textContent=Math.floor(s/60)+":"+String(s%60).padStart(2,"0")+(r.state=="paused"?" ⏸":"")};
    const compter=()=>{const t=Date.now();if(r.state=="recording")ms+=t-dernier;dernier=t};
    commande={finir,annuler,pause:()=>{compter();const p=r.state=="recording";p?r.pause():r.resume();
     poser(micro,p?"lecture":"pause",p?T.fp_dictee_reprendre:T.fp_dictee_pause);point.style.opacity=p?.4:1;afficher()}};
    dialogue?.addEventListener("close",annuler,{once:true});
    r.start();rec.hidden=toile.hidden=ok.hidden=non.hidden=false;micro.disabled=false;micro.classList.add("actif");poser(micro,"pause",T.fp_dictee_pause);point.style.opacity=1;afficher();
    arreter=spectre(toile,flux);
    chrono=setInterval(()=>{compter();afficher();if(r.state=="recording"){clignote=!clignote;point.style.opacity=clignote?.25:1}},500);
    veille=setInterval(()=>{if(!champ.isConnected)annuler()},500);
    await fini;dialogue?.removeEventListener("close",annuler);
    commande=null;clearInterval(chrono);clearInterval(veille);arreter();arreter=null;flux.getTracks().forEach(t=>t.stop());repos();
    if(abandon||!morceaux.length)return;
    micro.disabled=true;etat.textContent=T.fp_dictee_cours;
    const rep=await fetch("/transcrire",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:await wav(new Blob(morceaux,{type:r.mimeType}))});
    if(!rep.ok)throw await rep.text()||T.echec+" (HTTP "+rep.status+")";
    const{texte}=await rep.json();if(champ.isConnected)inserer(champ,texte)}
   catch(e){noter(typeof e=="string"?e:e?.name=="NotAllowedError"||e?.name=="SecurityError"?T.fp_dictee_micro:T.echec+" : "+(e?.message||e),false,12000)}
   finally{commande=null;clearInterval(chrono);clearInterval(veille);arreter?.();flux?.getTracks().forEach(t=>t.stop());if(enCours===moi)enCours=null;repos()}};
  return bloc};
 // consigne de l'onglet « IA Serena », déjà dans la page
 addEventListener("load",()=>{const c=document.getElementById("iaq");if(c)c.after(boutonDictee(c))});
})();
</script>"""
