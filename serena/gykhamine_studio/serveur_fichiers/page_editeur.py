"""Éditeur de code de la page : couche colorée superposée au textarea (reprise de coloration_code.js d'Agentgy).
Les couleurs viennent de Serena (/colorer), les suggestions de son autocomplétion (/completer)."""

SCRIPT = r"""<style>.cc-wrap{position:relative;min-width:0}.cc-calque{position:absolute;overflow:hidden;pointer-events:none}
.cc-pre{margin:0;border:0;background:none;white-space:pre;min-width:100%;box-sizing:border-box;font-variant-ligatures:none}
.cc-ta{color:transparent!important;white-space:pre!important;line-height:1.5!important;font-variant-ligatures:none}.cc-ta::selection{color:transparent;background:#3e5c7a80}
.cc-sug{max-height:11em;overflow:auto}.cc-sug button{display:block;width:100%;text-align:left;margin:.1em 0;overflow-wrap:anywhere}</style>
<script>
function editeurCode(ta,nom,projet){
 ta.dataset.nom=nom;ta.dataset.projet=projet;
 if(ta._cc||!ta.parentNode)return;
 const wrap=creerEl("div",{className:"cc-wrap"}),calque=creerEl("div",{className:"cc-calque"}),pre=creerEl("pre",{className:"cc-pre"}),sug=creerEl("div",{className:"cc-sug",translate:false});
 ta._cc=true;calque.setAttribute("aria-hidden","true");calque.append(pre);
 const couleur=getComputedStyle(ta).color;pre.style.color=ta.style.caretColor=couleur;
 ta.classList.add("cc-ta");ta.wrap="off";ta.spellcheck=false;ta.setAttribute("autocapitalize","off");ta.setAttribute("autocorrect","off");
 ta.parentNode.insertBefore(wrap,ta);wrap.append(ta,calque,sug);
 const envoyer=async(route,params,corps)=>{const r=await fetch(route+"?"+new URLSearchParams(params),{method:"POST",headers:{"X-Code":$("c").value.trim()},body:corps});if(!r.ok)throw 0;return r.json()};
 function geometrie(){const cs=getComputedStyle(ta),p=pre.style,c=calque.style;
  for(const k of ["fontFamily","fontSize","fontWeight","lineHeight","letterSpacing","tabSize","paddingTop","paddingRight","paddingBottom","paddingLeft"])p[k]=cs[k];
  c.clipPath="inset(0 0 0 "+cs.paddingLeft+")";
  c.left=ta.offsetLeft+ta.clientLeft+"px";c.top=ta.offsetTop+ta.clientTop+"px";c.width=ta.clientWidth+"px";c.height=ta.clientHeight+"px";
  p.transform="translate("+-ta.scrollLeft+"px,"+-ta.scrollTop+"px)"}
 let peinture,tour=0;
 function rendre(){const v=ta.value,n=++tour;pre.textContent=v+" ";geometrie();clearTimeout(peinture);
  peinture=setTimeout(()=>envoyer("/colorer",{nom:ta.dataset.nom.split("/").pop()},v).then(r=>{if(n==tour){pre.innerHTML=r.html+" ";geometrie()}},()=>{}),150)}
 let attente,demande=0,choix=null;
 const fermer=()=>{demande++;clearTimeout(attente);choix=null;sug.replaceChildren()};
 function poser(it,prefixe){const fin=ta.selectionStart,debut=fin-prefixe.length;fermer();ta.setRangeText(it[1],debut,fin,"end");ta.focus();ta.setSelectionRange(debut+it[2],debut+it[2]+it[3]);ta.dispatchEvent(new Event("input"));fermer()}
 function proposer(){fermer();const n=demande;attente=setTimeout(async()=>{
   const pos=ta.selectionStart,fil=ta._avant?ta._avant():"",avant=fil+ta.value.slice(0,pos);
   try{const r=await envoyer("/completer",ta.dataset,JSON.stringify({avant,texte:fil+ta.value}));
    if(n!=demande||pos!=ta.selectionStart)return;if(r.items.length)choix=()=>poser(r.items[0],r.pre);
    sug.replaceChildren(...r.items.map(it=>{const b=creerEl("button",{type:"button",textContent:it[0]+(it[4]?"  —  "+it[4]:"")});b.onpointerdown=e=>e.preventDefault();b.onclick=()=>poser(it,r.pre);return b}))}catch(e){}},250)}
 const desc=Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,"value");
 Object.defineProperty(ta,"value",{configurable:true,get(){return desc.get.call(this)},set(v){desc.set.call(this,v);rendre()}});
 ta.addEventListener("input",()=>{rendre();proposer()});ta.addEventListener("scroll",geometrie,{passive:true});ta.addEventListener("click",fermer);
 ta.addEventListener("blur",()=>setTimeout(()=>{if(!wrap.contains(document.activeElement))fermer()},200));
 ta.addEventListener("keydown",e=>{if(!choix)return;if(e.key=="Tab"){e.preventDefault();choix()}else if(e.key=="Escape"){e.preventDefault();fermer()}});
 new ResizeObserver(geometrie).observe(ta);rendre()}
// numéros de ligne sur tous les champs de code, sans déplacer le champ : une image de fond qui suit le défilement
function numeroterChamp(ta){const n=ta.value.split("\n").length,cs=getComputedStyle(ta),coul=ta.classList.contains("cc-ta")?ta.style.caretColor:cs.color,cle=n+cs.fontSize+coul;
 if(ta._num!=cle){ta._num=cle;const t=parseFloat(cs.fontSize),h=t*1.5,l=String(n).length*t*.62+10;
  ta.style.lineHeight=h+"px";ta.style.paddingLeft=l+6+"px";ta.wrap="off";const haut=parseFloat(cs.paddingTop);
  let svg='<svg xmlns="http://www.w3.org/2000/svg" width="'+l+'" height="'+(haut+n*h)+'" font-family="monospace" font-size="'+t+'" fill="'+coul+'" opacity=".45" text-anchor="end">';
  for(let i=0;i<n;i++)svg+='<text x="'+(l-4)+'" y="'+(haut+i*h+h*.72)+'">'+(i+1)+'</text>';
  ta.style.backgroundImage='url("data:image/svg+xml,'+encodeURIComponent(svg+"</svg>")+'")';ta.style.backgroundRepeat="no-repeat"}
 ta.style.backgroundPosition="0 "+-ta.scrollTop+"px"}
const numeroterTout=()=>document.querySelectorAll("textarea").forEach(t=>{if(!t.spellcheck&&t.offsetParent)numeroterChamp(t)});
setInterval(numeroterTout,400);document.addEventListener("scroll",e=>{if(e.target._num)numeroterChamp(e.target)},true);document.addEventListener("input",e=>{if(e.target._num)numeroterChamp(e.target)},true);
</script>"""
