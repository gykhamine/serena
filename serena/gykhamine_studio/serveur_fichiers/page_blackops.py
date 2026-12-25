"""Serveur Black Ops depuis la page : mêmes fonctions que le bouton du bureau (blackops.py). Jamais en accès public."""
from __future__ import annotations

from .edition import _serena

SCRIPT = r"""<script>
(()=>{const zone=$("bo");if(!zone)return;const corps=$("boc");let minuteur=0,saisie=false;
 const appel=async d=>{const r=await fetch("/blackops",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(d)});if(!r.ok)throw await r.text()||T.echec;return r.json()};
 const etatp=creerEl("p"),url=creerEl("small"),actions=creerEl("div"),port=creerEl("input",{type:"number",min:1,max:65535}),auto=creerEl("input",{type:"checkbox"}),ia=creerEl("input",{type:"checkbox"}),
  lp=creerEl("label"),la=creerEl("label"),li=creerEl("label"),ok=creerEl("button",{type:"button"}),titre=creerEl("b"),journal=creerEl("pre"),boutons={};
 auto.style.cssText=ia.style.cssText="width:auto;margin-right:.5em";journal.style.cssText="white-space:pre;overflow:auto;max-height:45vh;font:var(--z,14px) monospace";
 const lt=creerEl("span"),at=creerEl("span"),it=creerEl("span");lp.append(lt,port);la.append(auto,at);li.append(ia,it);
 for(const a of ["lancer","redemarrer","arreter"]){const b=boutons[a]=creerEl("button",{type:"button",onclick:()=>agir({action:a},b)});b.style.cssText="width:auto;margin:.15em";actions.append(b)}
 corps.append(etatp,url,actions,lp,la,li,ok,titre,journal);
 port.oninput=auto.onchange=ia.onchange=()=>saisie=true;
 ok.onclick=()=>agir({action:"regler",port:port.value,auto:auto.checked,ia:ia.checked},ok);
 function peindre(r){const T_=r.textes;etatp.textContent=(r.marche?"● ":"○ ")+(r.present?T_[r.marche?"tip_marche":"tip_arrete"]:r.absent);url.textContent=r.url;
  for(const a in boutons)boutons[a].textContent=T_[a];lt.textContent=T_.port;at.textContent=T_.auto;it.textContent=T_.ia;ok.textContent=T_.enregistrer;titre.textContent=T_.journal;
  boutons.lancer.disabled=r.marche||!r.present;boutons.arreter.disabled=!r.marche;boutons.redemarrer.disabled=!r.present;
  if(!saisie){port.value=r.port;auto.checked=r.auto;ia.checked=r.ia}
  if(journal.textContent!=r.journal){journal.textContent=r.journal;journal.scrollTop=journal.scrollHeight}}
 async function agir(d,b){clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;if(b)b.disabled=true;
  try{const r=await appel(d);if(d.action=="regler"&&r.ok)saisie=false;if(b)b.disabled=false;peindre(r);if(r.message)noter(r.message,r.ok)}
  catch(e){if(b){b.disabled=false;noter(typeof e=="string"?e:T.echec,false)}}
  if(!zone.hidden)minuteur=setTimeout(()=>agir({action:"etat"}),4000)}
 // relu seulement tant que l'onglet est affiché
 new MutationObserver(()=>{clearTimeout(minuteur);if(!zone.hidden)agir({action:"etat"})}).observe(zone,{attributes:true,attributeFilter:["hidden"]});
 if(!zone.hidden)agir({action:"etat"});$("c").addEventListener("input",()=>agir({action:"etat"}))})();
</script>"""

CARTE = '<details class="carte" open id="bo" data-onglet="Black Ops"><summary>Black Ops</summary><div id="boc"></div></details>'
CLES = ("lancer", "redemarrer", "arreter", "port", "auto", "ia", "enregistrer", "tip_marche", "tip_arrete", "journal")


class PageBlackOps:
    def __init__(self, app):
        self.app = app

    def agir(self, d: dict) -> dict:
        """action : etat, lancer, redemarrer, arreter ou regler (port, auto, ia)."""
        bo, i18n = _serena("blackops"), _serena("i18n")
        cfg, action, res = self.app.config, d.get("action", "etat"), None
        if action == "lancer":
            res = bo.lancer(cfg)
        elif action == "redemarrer":
            res = bo.redemarrer(cfg)
        elif action == "arreter":
            res = bo.arreter()
        elif action == "regler":
            res = bo.regler(cfg, d.get("port"), bool(d.get("auto")), bool(d.get("ia")))
            if res[0]:
                _serena("database").save_config(cfg)
        elif action != "etat":
            raise ValueError(action)
        dossier, port = bo.dossier(cfg), bo.port(cfg)
        try:
            with open(_serena("config").work_subdir("logs") / "blackops.log", "rb") as f:
                f.seek(max(0, f.seek(0, 2) - 8000))
                journal = f.read().decode("utf-8", "replace")
        except OSError:
            journal = ""
        reponse = {"marche": bo.en_marche(), "present": bo.trouver_manage(dossier) is not None, "port": port, "url": bo.url_api(port),
                   "auto": bool(cfg.get(bo.CLE_AUTO, True)), "ia": bool(cfg.get(bo.CLE_IA, False)), "journal": journal,
                   "absent": i18n.tf(bo.P + "manage_introuvable", str(dossier)), "textes": {c: i18n.t(bo.P + c) for c in CLES}}
        if res:
            ok, cle, args = res
            reponse.update(ok=ok, message=i18n.tf(cle, *args) if args else i18n.t(cle))
        return reponse
