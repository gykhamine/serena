"""Recherche de la page : par nom et par contenu (projet), filtre des arbres et des blocs."""

SCRIPT = r"""<style>.rch input[type=search]{width:100%;box-sizing:border-box}.rch-res{max-height:45vh;overflow:auto}
.rch-res button{display:block;width:100%;text-align:left;overflow-wrap:anywhere}.rch-res small{display:block;opacity:.7}</style>
<script>
const normer=s=>s.normalize("NFKD").replace(/\p{M}/gu,"").toLowerCase();
const champ=texte=>Object.assign(document.createElement("input"),{type:"search",placeholder:texte,autocomplete:"off",autocapitalize:"none"});
function rechercheProjet(chercher,ouvrir){
 const z=document.createElement("div"),i=champ(T.fp_chercher),l=document.createElement("label"),c=document.createElement("input"),res=document.createElement("div");
 z.className="rch";res.className="rch-res";c.type="checkbox";l.append(c," "+T.fp_contenu);z.append(i,l,res);
 let tour=0,delai,premier=null;
 const lancer=async()=>{const n=++tour,q=i.value.trim();premier=null;if(!q)return res.replaceChildren();
  res.textContent=T.attente;
  try{const d=await chercher(q,c.checked);if(n!=tour)return;
   res.replaceChildren(...d.resultats.map(([chemin,ligne,texte,url])=>{const b=document.createElement("button"),s=document.createElement("small");
    b.type="button";b.textContent=chemin;s.textContent=ligne?ligne+" : "+texte:"";b.append(s);b.onclick=()=>ouvrir(chemin,ligne,url);premier=premier||b;return b}));
   if(!d.resultats.length)res.textContent=T.fp_aucun;if(d.plus)res.append(T.fp_limite)}
  catch(e){if(n==tour)res.textContent=typeof e=="string"?e:T.echec}};
 i.oninput=()=>{clearTimeout(delai);delai=setTimeout(lancer,300)};
 i.onkeydown=e=>{if(e.key=="Enter"){e.preventDefault();if(premier)premier.click()}else if(e.key=="Escape"){e.stopPropagation();i.value="";lancer()}};
 c.onchange=()=>{i.placeholder=c.checked?T.fp_chercher_contenu:T.fp_chercher;lancer()};
 z.vider=()=>{i.value="";lancer()};return z}
// filtre par nom d'un arbre déjà affiché (zip de la mise à jour, choix d'un fichier du canal)
function filtreArbre(racine,fichiers){const i=champ(T.fp_chercher);
 i.oninput=()=>{const q=normer(i.value.trim());
  for(const f of racine.querySelectorAll(fichiers))f.hidden=!!q&&!normer(f.getAttribute("aria-label")||f.querySelector("button")?.getAttribute("aria-label")||f.textContent).includes(q);
  for(const d of [...racine.querySelectorAll("details")].reverse()){const garde=!q||[...d.querySelectorAll(fichiers)].some(f=>!f.hidden);d.hidden=!garde;if(q&&garde)d.open=true}};
 return i}
// recherche par texte ou nom parmi les blocs découpés d'un fichier
function filtreBlocs(zone){const i=champ(T.fp_chercher_bloc);
 i.oninput=()=>{const q=normer(i.value.trim());const cartes=[...zone.querySelectorAll(":scope>.carte")],n=/^#?[0-9]+([.][0-9]+)*$/.test(q)&&cartes.find(d=>d.dataset.num==q.replace("#",""));// « 12 » ou « #12 » : ce bloc seul
  for(const d of cartes)d.hidden=n?d!=n:!!q&&!normer(d.textContent).includes(q)};
 return i}
// ligne trouvée : amenée au milieu de l'écran et surlignée dans la marge
function allerLigne(pre,n){const nums=pre.querySelector(".nl");if(!nums||!n)return;
 const l=nums.textContent.split("\n"),m=document.createElement("mark");m.textContent=l[n-1]||n;
 nums.replaceChildren(l.slice(0,n-1).map(x=>x+"\n").join(""),m,l.slice(n).map(x=>"\n"+x).join(""));m.scrollIntoView({block:"center"})}
</script>"""
