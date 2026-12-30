"""Bulle flottante des 6 chemins (Notebook, File Project, Discussion IA, Agent GY, Logs, Canal) et reprise de la dernière place.

En haut à droite : elle apparaît quand on défile, disparaît quand tout est immobile. La page principale garde l'onglet
et la hauteur de défilement ; la page de discussion rouvre la dernière conversation au lieu d'une page neuve.
Agent GY : sa page s'ouvre si son serveur est prêt, sinon son onglet, pour le lancer."""

SCRIPT = r"""<script>(()=>{const $=i=>document.getElementById(i),ids=["nbk","fp","lla","agy","lg","exe"],app=$("app");
const lire=(s,k)=>{try{return window[s].getItem(k)}catch(e){return null}},ecrire=(s,k,v)=>{try{window[s].setItem(k,v)}catch(e){}};
const cartes=()=>[...document.querySelectorAll("[data-onglet]")],ici=()=>app?"lla":cartes().find(c=>!c.hidden)?.id;
let chemins=ids.map(i=>[i,$(i)?.dataset.onglet]).filter(x=>x[1]);
if(!app)ecrire("localStorage","chemins",JSON.stringify(chemins));
else{try{chemins=JSON.parse(lire("localStorage","chemins"))}catch(e){chemins=null}
 chemins=chemins||[["nbk","Notebook"],["fp","File Project"],["lla","IA"],["agy","Agent GY"],["lg","Log"],["exe","Canal"]]}
if(!chemins.length)return;
const boite=document.createElement("div"),tete=document.createElement("button"),liste=document.createElement("div");
boite.id="bch";boite.style.cssText="position:fixed;right:calc(.6em + env(safe-area-inset-right,0px));z-index:8;display:flex;flex-direction:column;align-items:flex-end;gap:.35em;transition:opacity .25s,visibility .25s;opacity:0;visibility:hidden";
liste.style.cssText="flex-direction:column;align-items:flex-end;gap:.35em;display:none;max-height:calc(100vh - 14em);overflow-y:auto";
const habiller=b=>{b.type="button";b.style.cssText="width:auto;min-width:2.8em;height:2.8em;margin:0;padding:0 .9em;border-radius:1.4em;border:1px solid #8886;background:Canvas;color:CanvasText;box-shadow:0 2px 6px #0006;cursor:pointer"};
habiller(tete);tete.textContent="⇄";tete.setAttribute("aria-label",chemins.map(x=>x[1]).join(", "));
let m=0,ouverte=false;
const cacher=()=>{ouvrir(false);boite.style.opacity=0;boite.style.visibility="hidden"};
const montrer=()=>{if(document.querySelector("dialog[open]:not(.integre)"))return cacher();
 const h=$("tete")?.getBoundingClientRect(),visible=h&&h.height&&!$("haut")?.hidden;
 boite.style.top="calc("+Math.max(0,visible?h.bottom:0)+"px + .6em + env(safe-area-inset-top,0px))";
 boite.style.opacity=1;boite.style.visibility="visible";clearTimeout(m);m=setTimeout(cacher,ouverte?5000:2000)};
function ouvrir(oui){ouverte=oui;liste.style.display=oui?"flex":"none";tete.setAttribute("aria-expanded",oui);
 for(const b of liste.children){const la=b.dataset.id==ici();b.style.fontWeight=la?"700":"";b.style.borderColor=la?"#5880b8":"#8886"}}
tete.onclick=()=>{ouvrir(!ouverte);montrer()};
// Agent GY : son onglet est déjà affiché ; serveur prêt, on passe à sa page
const agent=()=>fetch("/agentgy",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:'{"action":"etat"}'}).then(r=>r.ok?r.json():0)
 .then(r=>{if(r&&r.marche&&r.pret&&ici()=="agy")location.assign("/appli?nom=agentgy")}).catch(()=>{});
const aller=id=>{if(id==ici()&&id!="agy")return cacher();
 if(id=="lla")return location.assign("/discussion-ia");
 if(app){ecrire("sessionStorage","aller",id);for(const n of document.cookie.match(/serena_page_\d+/g)||[])document.cookie=n+"=; Path=/; Max-Age=0";return location.assign("/")}
 const i=cartes().indexOf($(id));if(i>=0){$("o").children[i].click();reprendre();if(id=="agy")agent()}cacher()};
for(const [id,nom] of chemins){const b=document.createElement("button");habiller(b);b.textContent=nom;b.dataset.id=id;b.onclick=()=>aller(id);liste.append(b)}
boite.append(tete,liste);document.body.append(boite);
addEventListener("scroll",montrer,{capture:true,passive:true});
boite.onpointerenter=()=>clearTimeout(m);boite.onpointerleave=montrer;
// reprise : remet la hauteur gardée de l'onglet, dès que son contenu est assez grand ; un geste de l'utilisateur l'annule
let essai=0;
function reprendre(){clearInterval(essai);const y=+lire("sessionStorage","defile:"+ici())||0;if(!y)return;let n=30;
 essai=setInterval(()=>{if(document.documentElement.scrollHeight-innerHeight>=y||!--n){clearInterval(essai);scrollTo(0,y)}},100)}
if(!app){for(const e of ["pointerdown","wheel","keydown"])addEventListener(e,()=>clearInterval(essai),{passive:true});
 let t=0;addEventListener("scroll",()=>{clearTimeout(t);const id=ici();t=setTimeout(()=>{if(id==ici())ecrire("sessionStorage","defile:"+id,Math.round(scrollY))},200)},{passive:true});
 const voulu=lire("sessionStorage","aller");try{sessionStorage.removeItem("aller")}catch(e){}
 const i=voulu?cartes().indexOf($(voulu)):-1;if(i>=0)$("o").children[i].click();
 reprendre();if(i>=0&&voulu=="agy")agent();return}
// discussion : la dernière adresse de la conversation est gardée et rouverte
const base=app.dataset.src,garde=lire("localStorage","discussion");
if(garde&&garde.startsWith(base))app.dataset.src=garde;
const noter=()=>{try{const l=app.contentWindow.location,u=l.pathname+l.search+l.hash;if(u.startsWith(base))ecrire("localStorage","discussion",u)}catch(e){}};
setInterval(noter,700);addEventListener("pagehide",noter);
app.addEventListener("load",()=>{try{for(const e of ["scroll","wheel","touchmove"])app.contentDocument.addEventListener(e,montrer,{capture:true,passive:true})}catch(e){}montrer()});
})()</script>"""
