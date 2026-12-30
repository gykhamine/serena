
async function livreDocstrings(appel,ouvrir){
 const d=boite(T.fp_livre),tete=creerEl("div"),etat=creerEl("p"),corps=creerEl("div"),cherche=creerEl("input");
 d.style.width="min(46em,96vw)";d.style.overflowWrap="anywhere";let i=0,som=false,tour=0,L={},r;
 const btn=(t,f)=>{const b=creerEl("button",{type:"button",textContent:t,onclick:f});b.style.cssText="width:auto;margin:.15em;overflow-wrap:anywhere;max-width:100%";return b};
 const f=(c,...a)=>a.reduce((s,v,k)=>s.replace("{"+k+"}",v),L[c]||"");
 async function charger(relire){const n=++tour;etat.textContent=L.scanning||T.attente;
  try{const x=await appel({filtre:cherche.value,page:i,...(relire?{relire:1}:{})});if(n!=tour)return;r=x;L=r.textes;i=r.i;afficher()}
  catch(e){etat.textContent=typeof e=="string"?e:T.echec}}
 const aller=n=>{i=n;som=false;charger()};
 function afficher(){cherche.placeholder=L.search_ph;
  etat.textContent=f("summary",r.docstrings,r.sommaire.length)+(r.ignores?" · "+f("skipped",r.ignores):"");
  tete.replaceChildren(btn(L.btn_toc,()=>{som=!som;afficher()}),btn("‹ "+L.btn_prev,()=>aller(Math.max(0,i-1))),btn(L.btn_next+" ›",()=>aller(Math.min(r.n-1,i+1))),btn(L.btn_refresh,()=>charger(true)),creerEl("small",{textContent:r.n?f("page_fmt",i+1,r.n):""}));
  if(som){corps.replaceChildren(boutonCopie(()=>r.sommaire.map(([rel,p,n])=>rel+" — "+f("toc_count",n)+" — "+f("toc_page",p+1)).join("\n")),...r.sommaire.map(([rel,p,n])=>{const b=btn(rel+" — "+f("toc_count",n)+" — "+f("toc_page",p+1),()=>aller(p));b.style.display="block";return b}));return}
  const pg=r.page;if(!pg){corps.replaceChildren(creerEl("p",{textContent:cherche.value?L.no_match:L.empty}));return}
  const entree=e=>[e.name+e.sig+" ("+f("line_fmt",e.line)+")",e.doc].join("\n");
  corps.replaceChildren(creerEl("h3",{textContent:pg.rel}),boutonCopie(()=>[pg.rel,...pg.entrees.map(entree)].join("\n\n")));
  if(pg.parties>1)corps.append(creerEl("small",{textContent:f("part_fmt",pg.partie,pg.parties)}));
  for(const e of pg.entrees){const c=creerEl("div"),p=creerEl("p",{textContent:e.doc}),long=e.doc.length>600;
   c.style.cssText="border:1px solid #8886;border-radius:.6em;padding:.4em .6em;margin:.4em 0;min-width:0";p.style.whiteSpace="pre-wrap";
   c.append(creerEl("small",{textContent:L["kind_"+e.kind]+" · "+f("line_fmt",e.line)+" "}),creerEl("b",{textContent:e.name}),creerEl("code",{textContent:e.sig}),p);
   if(long){let tout=false;p.textContent=e.doc.slice(0,600)+"…";const b=btn(L.more,()=>{tout=!tout;p.textContent=tout?e.doc:e.doc.slice(0,600)+"…";b.textContent=tout?L.less:L.more});c.append(b)}
   c.append(boutonCopie(()=>entree(e)),btn(L.btn_open,()=>{d.close();ouvrir(pg.rel,e.line,false)}),btn(L.btn_open_block,()=>{d.close();ouvrir(pg.rel,e.line,true)}));corps.append(c)}
  d.scrollTop=0}
 let minuterie;cherche.oninput=()=>{clearTimeout(minuterie);minuterie=setTimeout(()=>{i=0;som=false;charger()},300)};
 d.append(cherche,tete,etat,corps,btn(T.fermer,()=>d.close()));d.showModal();await charger()}
