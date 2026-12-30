addEventListener("DOMContentLoaded",()=>{const IA=__IA__,
 // « choix » : même allure que les listes de la page, et les boutons ne sont pas repliés dans « ⋯ »
 ouvrir=()=>{const d=creerEl("dialog",{className:"gm-p choix"});d.id="dpd";d.append(creerEl("b",{textContent:"Deeper"}));
  for(const [nom,url] of IA)d.append(bouton(nom,()=>{d.close();open(url,"_blank","noopener,noreferrer")}));
  d.append(bouton(__FERMER__,()=>d.close()));d.onclose=()=>d.remove();document.body.append(d);d.showModal()};
 // ajouté après les onglets : ce n'est pas un onglet, la page affichée ne change pas
 $("o").append(bouton("Deeper",ouvrir))})