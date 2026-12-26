"""« Deeper » dans le menu de la page : un pop-up qui liste les IA ; un clic ouvre son adresse dans un nouvel onglet."""
import html
import json

try:
    from ..config import WEB_AI_LINKS
except ImportError:   # module chargé hors du paquet (tests) : pas de liste
    WEB_AI_LINKS = {}

_SCRIPT = r"""<script>addEventListener("DOMContentLoaded",()=>{const IA=__IA__,
 // « choix » : même allure que les listes de la page, et les boutons ne sont pas repliés dans « ⋯ »
 ouvrir=()=>{const d=creerEl("dialog",{className:"gm-p choix"});d.id="dpd";d.append(creerEl("b",{textContent:"Deeper"}));
  for(const [nom,url] of IA)d.append(bouton(nom,()=>{d.close();open(url,"_blank","noopener,noreferrer")}));
  d.append(bouton(__FERMER__,()=>d.close()));d.onclose=()=>d.remove();document.body.append(d);d.showModal()};
 // ajouté après les onglets : ce n'est pas un onglet, la page affichée ne change pas
 $("o").append(bouton("Deeper",ouvrir))})</script>"""


def pop_up(textes: dict) -> str:
    js = lambda v: json.dumps(v, ensure_ascii=False).replace("<", "\\u003c")
    return _SCRIPT.replace("__IA__", js(list(WEB_AI_LINKS.items()))).replace("__FERMER__", js(textes["fermer"]))
