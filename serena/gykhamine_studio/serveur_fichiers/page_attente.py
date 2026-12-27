"""Spinner des petites actions (coller, copier, ouvrir, enregistrer…) quand elles prennent du temps."""

SCRIPT = r"""<script>
(()=>{
 const DELAI=350,APRES_GESTE=800,GROS=20000;      // ms avant de l'afficher ; lettres à partir desquelles un collage est lent
 let n=0,minuteur=0,geste=0,rond=null;
 function creer(){const s=document.createElement("style");
  s.textContent="#tourne{position:fixed;inset:0;margin:auto;width:3.2em;height:3.2em;padding:0;box-sizing:border-box;border:.35em solid #8884;border-top-color:#2a7de1;border-radius:50%;background:none;overflow:hidden;pointer-events:none;z-index:2147483647;animation:tourne .8s linear infinite}#tourne[hidden]{display:none}#tourne::backdrop{background:none}@keyframes tourne{to{transform:rotate(360deg)}}";
  rond=document.createElement("div");rond.id="tourne";rond.setAttribute("role","progressbar");rond.hidden=true;rond.popover="manual";document.head.append(s);document.body.append(rond)}
 function montrer(){const w=document.getElementById("w");if(w&&!w.hidden)return;      // le bandeau de progression est déjà là
  if(!rond)creer();rond.hidden=false;try{rond.hidePopover();rond.showPopover()}catch(e){}}      // au-dessus des fenêtres ouvertes
 function debut(delai=DELAI){if(!n++){if(delai)minuteur=setTimeout(montrer,delai);else montrer()}}
 function fin(){if(--n>0)return;n=0;clearTimeout(minuteur);if(rond){try{rond.hidePopover()}catch(e){}rond.hidden=true}}
 const suivre=p=>{debut();return p.finally(fin)};
 const image=()=>new Promise(f=>requestAnimationFrame(()=>setTimeout(f)));
 // travail qui bloque la page : le rond doit être dessiné avant de commencer
 window.avecSpinner=async(taille,action)=>{if(taille<GROS)return action();debut(0);await image();try{action()}finally{await image();fin()}};
 for(const t of ["pointerdown","click","change","paste","copy","cut","drop"])addEventListener(t,e=>{if(e.isTrusted)geste=Date.now()},true);
 addEventListener("keydown",e=>{if(e.key=="Enter"||e.ctrlKey||e.metaKey)geste=Date.now()},true);
 // requêtes parties juste après un geste ; pas les relevés de fond ni la saisie assistée
 const requete=window.fetch.bind(window);
 window.fetch=(url,o)=>{const p=requete(url,o);return Date.now()-geste<APRES_GESTE&&!/^\/(actif|completer)|action=etat/.test(String(url))?suivre(p):p};
 const pp=navigator.clipboard;
 for(const nom of ["readText","writeText"]){const f=pp?.[nom]?.bind(pp);if(f)try{pp[nom]=(...a)=>suivre(f(...a))}catch(e){}}
 // collage au clavier ou au doigt d'un gros texte : inséré après l'affichage du rond (« Annuler » reste possible)
 addEventListener("paste",e=>{const z=e.target,t=e.clipboardData?.getData("text/plain")||"";
  if(e.defaultPrevented||t.length<GROS||!(z.matches?.("textarea,input")||z.isContentEditable)||z.readOnly||z.disabled)return;
  e.preventDefault();window.avecSpinner(t.length,()=>{z.focus();if(!document.execCommand("insertText",false,t)&&z.setRangeText){z.setRangeText(t,z.selectionStart,z.selectionEnd,"end");z.dispatchEvent(new Event("input",{bubbles:true}))}})});
})();
</script>"""
