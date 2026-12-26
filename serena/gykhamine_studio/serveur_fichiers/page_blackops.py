"""Serveur Black Ops depuis la page : mêmes fonctions que le bouton du bureau (blackops.py). Jamais en accès public."""
from __future__ import annotations

import hashlib
import socket
import time

from .edition import _serena

SCRIPT = r"""<script>
(()=>{const zone=$("bkops");if(!zone)return;const corps=$("boc");let minuteur=0,saisie=false;
 const appel=async d=>{const r=await fetch("/blackops",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(d)});if(!r.ok)throw await r.text()||T.echec;return r.json()};
 const etatp=creerEl("p"),url=creerEl("small"),actions=creerEl("div"),port=creerEl("input",{type:"number",min:1,max:65535}),auto=creerEl("input",{type:"checkbox"}),ia=creerEl("input",{type:"checkbox"}),
  lp=creerEl("label"),la=creerEl("label"),li=creerEl("label"),ok=creerEl("button",{type:"button"}),titre=creerEl("b"),journal=creerEl("div",{id:"boj"}),boutons={};
 auto.style.cssText=ia.style.cssText="width:auto;margin-right:.5em";journal.style.cssText="overflow:auto;max-height:55vh;font-family:monospace";let vu="",entreesJ=[];
 const lt=creerEl("span"),at=creerEl("span"),it=creerEl("span");lp.append(lt,port);la.append(auto,at);li.append(ia,it);
 for(const a of ["lancer","redemarrer","arreter"]){const b=boutons[a]=creerEl("button",{type:"button",onclick:()=>agir({action:a},b)});b.style.cssText="width:auto;margin:.15em";actions.append(b)}
 const projet=creerEl("select"),installer=creerEl("button",{type:"button",textContent:"Installer depuis ce projet"}),detacher=creerEl("button",{type:"button",textContent:"Ne plus suivre"}),suivi=creerEl("p"),lien=creerEl("div");
 suivi.style.overflowWrap="anywhere";
 const lister=()=>{const o=[...($("fq")?.options||[])],v=projet.value;if(o.length!=projet.options.length){projet.replaceChildren(...o.map(x=>x.cloneNode(true)));if(v)projet.value=v}};
 projet.onfocus=projet.onpointerdown=lister;
 installer.onclick=()=>{if(projet.value)agir({action:"installer",projet:projet.value},installer)};
 detacher.onclick=()=>agir({action:"detacher"},detacher);
 const maj=creerEl("button",{type:"button",onclick:()=>agir({action:"maj"},maj)}),copie=boutonCopie(()=>[...entreesJ].reverse().map(x=>x[2]).join("\n"),"…"),vide=creerEl("button",{type:"button",onclick:async()=>{if(await demander(vide.textContent+" ?"))agir({action:"vider"},vide)}}),outils=creerEl("div");
 // sélection multiple, comme dans le Log ; les coches survivent à la relecture du journal
 const choisies=new Set(),barre=creerEl("div",{hidden:true}),tout=creerEl("input",{type:"checkbox"}),et=creerEl("label"),effacer=creerEl("button",{type:"button",id:"bosu"});
 const cleE=x=>x[0]+":"+x[1];tout.style.cssText="width:auto;margin-right:.5em";et.append(tout,T.canal_tout);effacer.style.cssText="width:auto;margin:.15em";barre.append(et,effacer);
 const compter=()=>{const n=choisies.size;barre.hidden=!entreesJ.length;effacer.disabled=!n;effacer.textContent=T.canal_suppr_selection+(n?" ("+n+")":"");
  tout.checked=!!n&&n==entreesJ.length;tout.indeterminate=!!n&&n<entreesJ.length};
 tout.onchange=()=>{for(const x of entreesJ)tout.checked?choisies.add(cleE(x)):choisies.delete(cleE(x));for(const c of journal.querySelectorAll("input"))c.checked=tout.checked;compter()};
 // tout coché : le journal entier est vidé, entrées plus anciennes comprises
 effacer.onclick=async()=>{const complet=choisies.size==entreesJ.length,liste=entreesJ.filter(x=>choisies.has(cleE(x))).map(x=>[x[0],x[1]]);
  if(!await demander(complet?vide.textContent+" ?":T.canal_log_confirmer.replace("{0}",liste.length)))return;
  choisies.clear();compter();agir(complet?{action:"vider"}:{action:"vider",liste},effacer)};
 etatp.style.fontWeight="700";outils.append(copie,vide);
 lien.append(creerEl("b",{textContent:"Code de Black Ops"}),suivi,projet,installer,maj,detacher);
 corps.append(etatp,url,actions,lien,lp,la,li,ok,titre,outils,barre,journal);
 port.oninput=auto.onchange=ia.onchange=()=>saisie=true;
 ok.onclick=()=>agir({action:"regler",port:port.value,auto:auto.checked,ia:ia.checked},ok);
 function peindre(r){const T_=r.textes;etatp.textContent=r.present?(r.marche?(r.pret?"● "+T_.tip_marche:"◐ "+T_.etat_demarrage):"○ "+T_.tip_arrete):r.absent;etatp.style.color=r.marche?(r.pret?"#2a9d55":"#c98a10"):"";url.textContent=(r.marche&&r.pret?T_.ia_active+" — ":"")+r.url+(r.derniere?" — "+T_.derniere_maj+" "+r.derniere:"");
  for(const a in boutons)boutons[a].textContent=T_[a];maj.textContent=T_.maj;copie.textContent=T_.copier_journal;vide.textContent=T_.vider_journal;vide.style.cssText="width:auto;margin:.15em";maj.disabled=!r.source;lt.textContent=T_.port;at.textContent=T_.auto;it.textContent=T_.ia;ok.textContent=T_.enregistrer;titre.textContent=T_.journal;
  boutons.lancer.disabled=r.marche||!r.present;boutons.arreter.disabled=!r.marche;boutons.redemarrer.disabled=!r.marche||!r.present;
  if(!saisie){port.value=r.port;auto.checked=r.auto;ia.checked=r.ia}
  lister();detacher.hidden=!r.source;
  suivi.textContent=(r.source?"Suit le projet : "+r.source:"Aucun projet suivi.")+" — Installation : "+r.chemin+(r.erreur?" — Mise à jour refusée : "+r.erreur:"");
  entreesJ=r.entrees;const cle=JSON.stringify(r.entrees);if(cle!=vu){vu=cle;const la_=new Set(r.entrees.map(cleE));for(const k of choisies)if(!la_.has(k))choisies.delete(k);journal.replaceChildren(...r.entrees.map(entree))}compter()}
 // une entrée, comme dans le Log : son texte, Copier et Supprimer
 function entree([repere,rang,texte]){const p=creerEl("p"),h=creerEl("small"),s=creerEl("span",{textContent:""}),m=creerEl("span",{textContent:texte}),
   d=creerEl("button",{type:"button",textContent:T.fp_supprimer,onclick:()=>agir({action:"vider",repere,rang},d)});
  if(/Traceback|Error|" [45]\d\d /.test(texte))p.className="err";const coche=creerEl("input",{type:"checkbox",checked:choisies.has(repere+":"+rang)});coche.style.cssText="width:auto;margin-right:.5em";coche.setAttribute("aria-label",texte.slice(0,80));
  coche.onchange=()=>{coche.checked?choisies.add(repere+":"+rang):choisies.delete(repere+":"+rang);compter()};h.append(coche,s,boutonCopie(()=>texte),d);p.append(h,m);return p}
 async function agir(d,b){clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;if(b)b.disabled=true;
  try{const r=await appel(d);if(d.action=="regler"&&r.ok)saisie=false;if(b)b.disabled=false;peindre(r);if(r.message)noter(r.message,r.ok)}
  catch(e){if(b){b.disabled=false;noter(typeof e=="string"?e:T.echec,false)}}
  if(!zone.hidden)minuteur=setTimeout(()=>agir({action:"etat"}),4000)}
 // relu seulement tant que l'onglet est affiché
 new MutationObserver(()=>{clearTimeout(minuteur);if(!zone.hidden)agir({action:"etat"})}).observe(zone,{attributes:true,attributeFilter:["hidden"]});
 if(!zone.hidden)agir({action:"etat"});$("c").addEventListener("input",()=>agir({action:"etat"}))})();
</script>"""

CARTE = '<details class="carte" open id="bkops" data-onglet="Black Ops"><summary>Black Ops</summary><div id="boc"></div></details>'
CLES = ("lancer", "redemarrer", "arreter", "port", "auto", "ia", "enregistrer", "tip_marche", "tip_arrete", "journal", "maj", "copier_journal", "etat_demarrage", "ia_active", "derniere_maj", "vider_journal")


def entrees(texte: str) -> list[str]:
    """Journal découpé en entrées, comme le Log : une ligne par entrée, une trace Python restant d'un seul tenant."""
    res, trace = [], False
    for ligne in texte.splitlines(keepends=True):
        suite = bool(res) and (ligne[:1] in " \t" or trace)
        if suite:
            res[-1] += ligne
            if trace and ligne[:1] not in " \t\r\n":
                trace = False           # la ligne de l'exception termine la trace
        else:
            res.append(ligne)
        if ligne.startswith("Traceback ("):
            trace = True
    return res


def _lisible(e: str) -> str:
    return e.encode("utf-8", "surrogateescape").decode("utf-8", "replace").rstrip()


def _repere(e: str) -> str:
    return hashlib.md5(_lisible(e).encode()).hexdigest()


def vider(chemin, repere: str = "", rang: int = 0, liste=None) -> None:
    """Sans repère ni liste : tout le journal. Sinon les entrées (repère, rang : la `rang`-ième identique en partant de la fin).
    Réécrit sur place : Black Ops garde le même fichier ouvert et continue d'y écrire à la suite."""
    with open(chemin, "r+b") as f:
        if not repere and liste is None:
            f.truncate(0)
            return
        voulues = {(str(r), int(n)) for r, n in (liste if liste is not None else [(repere, rang)])}
        toutes = entrees(f.read().decode("utf-8", "surrogateescape"))
        vus: dict = {}
        retirees = set()
        for i in range(len(toutes) - 1, -1, -1):      # rangs comptés sur le journal d'origine
            if toutes[i].strip():
                r = _repere(toutes[i])
                if (r, vus.get(r, 0)) in voulues:
                    retirees.add(i)
                vus[r] = vus.get(r, 0) + 1
        if retirees:
            f.seek(0)
            f.write("".join(e for i, e in enumerate(toutes) if i not in retirees).encode("utf-8", "surrogateescape"))
            f.truncate()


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
        elif action == "maj":      # lancer la mise à jour depuis le projet suivi, ou constater qu'elle est déjà faite
            src = _serena("blackops_source")
            try:
                if not src.lire(bo.dossier(cfg)).get("projet"):
                    message, reussi = i18n.t(bo.P + "maj_sans_source"), False
                else:
                    n = src.synchroniser(bo.dossier(cfg), bo.trouver_manage)
                    if n and bo.en_marche():
                        bo.redemarrer(cfg)
                    message, reussi = (i18n.tf(bo.P + "maj_faite", n) if n else i18n.t(bo.P + "maj_ajour")), True
            except (OSError, ValueError) as e:
                message, reussi = str(e), False
        elif action in ("installer", "detacher"):
            src = _serena("blackops_source")
            bo.suivre_source(cfg)
            if action == "detacher":
                src.detacher(bo.dossier(cfg))
                message = "Mise à jour automatique arrêtée. Le code installé reste en place."
            else:
                try:
                    n = src.synchroniser(bo.dossier(cfg), bo.trouver_manage, d["racine"])
                    if n and bo.en_marche():
                        bo.redemarrer(cfg)
                    message, reussi = f"Code installé ({n} fichiers). Il suivra ce projet.", True
                except (OSError, ValueError) as e:
                    message, reussi = str(e), False
        elif action == "vider":
            try:
                vider(_serena("config").work_subdir("logs") / "blackops.log", str(d.get("repere", "")), int(d.get("rang", 0)), d.get("liste"))
            except FileNotFoundError:
                pass
        elif action != "etat":
            raise ValueError(action)
        dossier, port = bo.dossier(cfg), bo.port(cfg)
        try:
            with open(_serena("config").work_subdir("logs") / "blackops.log", "rb") as f:
                f.seek(max(0, f.seek(0, 2) - 8000))
                journal = f.read().decode("utf-8", "replace")
        except OSError:
            journal = ""
        liste = []
        vus: dict = {}
        for e in reversed(entrees(journal)):      # la plus récente d'abord, comme le Log
            if e.strip():
                r = _repere(e)
                liste.append([r, vus.get(r, 0), _lisible(e)])
                vus[r] = vus.get(r, 0) + 1
        reponse = {"entrees": liste[:150], "marche": bo.en_marche(), "present": bo.trouver_manage(dossier) is not None, "port": port, "url": bo.url_api(port),
                   "auto": bool(cfg.get(bo.CLE_AUTO, True)), "ia": bool(cfg.get(bo.CLE_IA, False)), "journal": journal,
                   "absent": i18n.tf(bo.P + "manage_introuvable", str(dossier)), "textes": {c: i18n.t(bo.P + c) for c in CLES}}
        src = _serena("blackops_source")
        lie = src.lire(dossier).get("projet", "")
        reponse.update(source=lie, erreur=src.erreur, chemin=str(dossier))
        marche, pret = reponse["marche"], False
        if marche:
            try:
                with socket.create_connection(("127.0.0.1", port), 0.5):
                    pret = True
            except OSError:
                pass
        try:
            derniere = time.strftime("%d/%m %H:%M", time.localtime(src._etat(dossier).stat().st_mtime))
        except OSError:
            derniere = ""
        reponse.update(pret=pret, derniere=derniere)
        if action in ("installer", "maj"):
            reponse.update(ok=reussi, message=message)
        elif action == "detacher":
            reponse.update(ok=True, message=message)
        if res:
            ok, cle, args = res
            reponse.update(ok=ok, message=i18n.tf(cle, *args) if args else i18n.t(cle))
        return reponse
