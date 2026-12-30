"""Serveur Black Ops depuis la page : mêmes fonctions que le bouton du bureau (blackops.py). Jamais en accès public."""
from __future__ import annotations

import hashlib
import os
import socket
import subprocess
import time
from pathlib import Path

from .edition import _serena

SCRIPT = r"""<script>
(()=>{const AGY=false,zone=$("bkops");if(!zone)return;const corps=$("boc");let minuteur=0,saisie=false;
 const appel=async d=>{const r=await fetch("/blackops",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(d)});if(!r.ok)throw await r.text()||T.echec;return r.json()};
 // copie sans les dates : runserver, Gunicorn, Daphne et journaux Django
 const sansDate=t=>t.replace(/^(January|February|March|April|May|June|July|August|September|October|November|December) \d{1,2}, \d{4} - \d\d:\d\d:\d\d\n?/gm,"")
  .replace(/^\[?\d{4}-\d\d-\d\d[ T]\d\d:\d\d:\d\d(?:[.,]\d+)?(?: ?(?:Z|[+-]\d\d:?\d\d))?\]?[ \t]*/gm,"")
  .replace(/^\[\d{1,2}\/[A-Za-z]{3}\/\d{4}[ :]\d\d:\d\d:\d\d[^\]\n]*\][ \t]*/gm,"")
  .replace(/ \[\d\d\/[A-Za-z]{3}\/\d{4}:\d\d:\d\d:\d\d [+-]\d{4}\]/g,"");
 const ou=creerEl("input",{type:"checkbox"}),lo=creerEl("label"),ot=creerEl("span"),adr=creerEl("a",{target:"_self"});ou.style.cssText="width:auto;margin-right:.5em";adr.style.cssText="display:block;overflow-wrap:anywhere";lo.append(ou,ot);
 const ouvrir=creerEl("button",{type:"button",textContent:T.fp_app_ouvrir,disabled:true,onclick:()=>location.href="/appli?nom=agentgy"});let aOuvrir=false;ouvrir.style.cssText="font-weight:bold";
 const etatp=creerEl("p"),url=creerEl("small"),actions=creerEl("div"),port=creerEl("input",{type:"number",min:1,max:65535}),auto=creerEl("input",{type:"checkbox"}),ia=creerEl("input",{type:"checkbox"}),
  lp=creerEl("label"),la=creerEl("label"),li=creerEl("label"),ok=creerEl("button",{type:"button"}),titre=creerEl("b"),journal=creerEl("div",{id:"boj"}),boutons={};
 auto.style.cssText=ia.style.cssText="width:auto;margin-right:.5em";journal.style.cssText="overflow:auto;max-height:55vh;font-family:monospace";let vu="",entreesJ=[];
 const lt=creerEl("span"),at=creerEl("span"),it=creerEl("span");lp.append(lt,port);la.append(auto,at);li.append(ia,it);
 for(const a of ["lancer","redemarrer","arreter"]){const b=boutons[a]=creerEl("button",{type:"button",onclick:()=>agir({action:a},b)});b.style.cssText="width:auto;margin:.15em";actions.append(b)}
 const projet=creerEl("select"),installer=creerEl("button",{type:"button",textContent:T.fp_bo_installer_projet}),detacher=creerEl("button",{type:"button",textContent:T.fp_bo_detacher}),suivi=creerEl("p"),lien=creerEl("div");
 suivi.style.overflowWrap="anywhere";
 const lister=()=>{const o=[...($("fq")?.options||[])].filter(x=>!x.value.startsWith("@")),v=projet.value;if(o.length!=projet.options.length){projet.replaceChildren(...o.map(x=>x.cloneNode(true)));if(v)projet.value=v}};
 projet.onfocus=projet.onpointerdown=lister;
 installer.onclick=()=>{if(projet.value)agir({action:"installer",projet:projet.value},installer)};
 detacher.onclick=()=>agir({action:"detacher"},detacher);
 const maj=creerEl("button",{type:"button",onclick:()=>agir({action:"maj"},maj)}),copie=boutonCopie(()=>sansDate([...entreesJ].reverse().map(x=>x[2]).join("\n")),"…"),vide=creerEl("button",{type:"button",onclick:async()=>{if(await demander(vide.textContent+" ?"))agir({action:"vider"},vide)}}),outils=creerEl("div");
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
 lien.append(creerEl("b",{textContent:T.fp_bo_code}),suivi,projet,installer,maj,detacher);
 // boutons de gestion Django, les mêmes que sous « Mise à jour »
 const dj=creerEl("div"),boutonsDj=[];
 for(const c of ["makemigrations","migrate","collectstatic"]){const b=creerEl("button",{type:"button",textContent:c,onclick:()=>agir({action:"django",commande:c},b)});b.style.cssText="width:auto;margin:.15em";boutonsDj.push(b);dj.append(b)}
 {const b=creerEl("button",{type:"button",textContent:T.sa_titre,onclick:()=>superAdmin(AGY?(typeof idx=="number"?"@django-"+idx:"@agentgy"):"@blackops",T.sa_titre)});b.style.cssText="width:auto;margin:.15em";boutonsDj.push(b);dj.append(b)}
 for(const s of["gunicorn","uvicorn"]){const b=creerEl("button",{type:"button",textContent:T["op_a_tor_"+s],onclick:async()=>{b.disabled=true;
  try{const r=await fetch("/ops",{method:"POST",headers:{"X-Code":$("c").value.trim(),"X-Admin":encodeURIComponent($("cp_admin")?.value.trim()||"")},body:JSON.stringify({action:"tor_onglet",serveur:s,onglet:AGY?(typeof idx=="number"?"@django-"+idx:"@agentgy"):"@blackops"})});
   if(!r.ok)throw await r.text()||T.echec;const d=await r.json();if(d.erreur)throw d.erreur;noter(T["op_a_tor_"+s],true,4000)}catch(e){noter(String(e),false,12000)}finally{b.disabled=false}}});
  b.style.cssText="width:auto;margin:.15em";dj.append(b)}
 corps.append(etatp,...(AGY?[ouvrir]:[]),url,actions,dj,lien,lp,la,li,...(AGY?[lo,adr]:[]),ok,titre,outils,barre,journal);
 port.oninput=auto.onchange=ia.onchange=ou.onchange=()=>saisie=true;
 if(AGY){url.hidden=la.hidden=li.hidden=maj.hidden=true;lien.firstChild.textContent=T.fp_agy_code;installer.textContent=T.fp_agy_choisir}
 ok.onclick=()=>agir({action:"regler",port:port.value,auto:auto.checked,ia:ia.checked,ouvert:ou.checked},ok);
 function peindre(r){const T_=r.textes;etatp.textContent=r.present?(r.marche?(r.pret?"● "+T_.tip_marche:"◐ "+T_.etat_demarrage):"○ "+T_.tip_arrete):r.absent;etatp.style.color=r.marche?(r.pret?"#2a9d55":"#c98a10"):"";url.textContent=(r.marche&&r.pret?T_.ia_active+" — ":"")+r.url+(r.derniere?" — "+T_.derniere_maj+" "+r.derniere:"");
  for(const a in boutons)boutons[a].textContent=T_[a];maj.textContent=T_.maj;copie.textContent=T_.copier_journal;vide.textContent=T_.vider_journal;vide.style.cssText="width:auto;margin:.15em";maj.disabled=!r.source;installer.disabled=AGY&&r.marche;lt.textContent=T_.port;at.textContent=T_.auto;it.textContent=T_.ia;ok.textContent=T_.enregistrer;titre.textContent=T_.journal;
  boutons.lancer.disabled=r.marche||!r.present;boutons.arreter.disabled=!r.marche;boutons.redemarrer.disabled=!r.marche||!r.present;
  ouvrir.disabled=!(r.marche&&r.pret);if(aOuvrir&&r.marche&&r.pret){aOuvrir=false;if(!zone.hidden)location.href="/appli?nom=agentgy"}
  ot.textContent=T.fp_app_partage;adr.hidden=!r.ouvert;adr.textContent=adr.href=location.protocol+"//"+location.hostname+":"+((Number(location.port)||0)+2)+"/";
  if(!saisie){port.value=r.port;auto.checked=r.auto;ia.checked=r.ia;ou.checked=r.ouvert}
  lister();detacher.hidden=!r.source;for(const b of boutonsDj)b.disabled=!r.present;
  suivi.textContent=AGY?r.chemin:(r.source?T.fp_bo_suit+r.source:T.fp_bo_aucun)+T.fp_bo_installation+r.chemin+(r.erreur?T.fp_bo_refus+r.erreur:"");
  entreesJ=r.entrees;const cle=JSON.stringify(r.entrees);if(cle!=vu){vu=cle;const la_=new Set(r.entrees.map(cleE));for(const k of choisies)if(!la_.has(k))choisies.delete(k);journal.replaceChildren(...r.entrees.map(entree))}compter()}
 // une entrée, comme dans le Log : son texte, Copier et Supprimer
 function entree([repere,rang,texte]){const p=creerEl("p"),h=creerEl("small"),s=creerEl("span",{textContent:""}),m=creerEl("span",{textContent:texte}),
   d=creerEl("button",{type:"button",textContent:T.fp_supprimer,onclick:()=>agir({action:"vider",repere,rang},d)});
  if(/Traceback|Error|^✗|\n✗|" [45]\d\d /.test(texte))p.className="err";const coche=creerEl("input",{type:"checkbox",checked:choisies.has(repere+":"+rang)});coche.style.cssText="width:auto;margin-right:.5em";coche.setAttribute("aria-label",texte.slice(0,80));
  coche.onchange=()=>{coche.checked?choisies.add(repere+":"+rang):choisies.delete(repere+":"+rang);compter()};h.append(coche,s,boutonCopie(()=>sansDate(texte)),d);p.append(h,m);return p}
 async function agir(d,b){clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;if(b)b.disabled=true;
  try{const r=await appel(d);if(d.action=="regler"&&r.ok)saisie=false;if(b)b.disabled=false;if((d.action=="lancer"||d.action=="redemarrer")&&r.ok)aOuvrir=true;if(d.action=="arreter")aOuvrir=false;peindre(r);if(r.message)noter(r.message,r.ok)}
  catch(e){if(b){b.disabled=false;noter(typeof e=="string"?e:T.echec,false)}}
  if(!zone.hidden)minuteur=setTimeout(()=>agir({action:"etat"}),4000)}
 // relu seulement tant que l'onglet est affiché
 new MutationObserver(()=>{clearTimeout(minuteur);if(!zone.hidden)agir({action:"etat"})}).observe(zone,{attributes:true,attributeFilter:["hidden"]});
 if(!zone.hidden)agir({action:"etat"});$("c").addEventListener("input",()=>agir({action:"etat"}))})();
</script>"""

SCRIPT_AGENTGY = (SCRIPT.replace("const AGY=false", "const AGY=true").replace('$("bkops")', '$("agy")').replace('$("boc")', '$("agc")')
                  .replace('id:"boj"', 'id:"agj"').replace('id:"bosu"', 'id:"agsu"').replace('"/blackops"', '"/agentgy"'))
CARTE_AGENTGY = '<details class="carte" open id="agy" data-onglet="Agent GY"><summary>Agent GY</summary><div id="agc"></div></details>'
CARTE = '<details class="carte" open id="bkops" data-onglet="Black Ops"><summary>Black Ops</summary><div id="boc"></div></details>'
CLES = ("lancer", "redemarrer", "arreter", "port", "auto", "ia", "enregistrer", "tip_marche", "tip_arrete", "journal", "maj", "copier_journal", "etat_demarrage", "ia_active", "derniere_maj", "vider_journal")


def entrees(texte: str) -> list[str]:
    """Journal découpé en entrées, comme le Log : une ligne par entrée, une trace Python restant d'un seul tenant."""
    res, trace, commande = [], False, False
    for ligne in texte.splitlines(keepends=True):
        if commande:                    # sortie d'une commande manage.py : une seule entrée, jusqu'à son bilan
            res[-1] += ligne
            commande = not ligne.startswith(("✓ manage.py ", "✗ manage.py "))
            continue
        if ligne.startswith("▶ manage.py "):
            res.append(ligne)
            commande, trace = True, False
            continue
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
    MODULE = "blackops"

    def __init__(self, app):
        self.app = app

    def bo(self):
        """Ce qui lance et arrête le serveur de cette page."""
        return _serena(self.MODULE)

    def port_local(self) -> int:
        return self.bo().port(self.app.config)

    def regler(self, bo, cfg, d: dict):
        res = bo.regler(cfg, d.get("port"), bool(d.get("auto")), bool(d.get("ia")))
        if res[0] and self.MODULE == "agentgy":
            cfg["agentgy_ouvert"] = bool(d.get("ouvert"))
        return res

    def ouvert(self) -> bool:
        """Case « autres appareils » : Agent GY seulement, décochée par défaut."""
        return self.MODULE == "agentgy" and bool(self.app.config.get("agentgy_ouvert", False))

    def django(self, bo, cfg, commande: str) -> tuple[bool, str]:
        """makemigrations / migrate / collectstatic sur le projet du serveur, avec le Python du projet."""
        if commande not in _serena("serveurs_projet").COMMANDES_DJANGO:
            raise ValueError(commande)
        dossier = bo.dossier(cfg)
        manage = bo.trouver_manage(dossier)
        if manage is None:
            return False, self.consigner(_serena("i18n").tf(bo.P + "manage_introuvable", str(dossier)))
        python = _serena("venv_projet").python_projet(manage.parent, cfg)
        try:
            r = subprocess.run([python, str(manage), commande, "--noinput"], cwd=manage.parent, stdin=subprocess.DEVNULL,
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", timeout=600,
                               env={**os.environ, "DJANGO_COLORS": "nocolor", "PYTHONDONTWRITEBYTECODE": "1"})
        except (OSError, subprocess.TimeoutExpired) as e:
            return False, self.consigner(f"▶ manage.py {commande}\n{e}\n✗ manage.py {commande}").splitlines()[-1]
        fin = f"{'✓' if r.returncode == 0 else '✗'} manage.py {commande} ({r.returncode})"
        return r.returncode == 0, self.consigner("\n".join([f"▶ manage.py {commande}", *r.stdout.splitlines()[-200:], fin]))

    def consigner(self, texte: str) -> str:
        """Ajoute le texte au journal de CE serveur et le renvoie ; un journal inaccessible n'empêche pas l'action."""
        try:
            with _serena("journal_fichier").ouvrir(_serena("config").work_subdir("logs") / f"{self.MODULE}.log", "a") as f:
                f.write(texte + "\n")
        except OSError:
            pass
        return texte

    def agir(self, d: dict) -> dict:
        """action : etat, lancer, redemarrer, arreter, regler (port, auto, ia), django (commande) ou vider."""
        bo, i18n = self.bo(), _serena("i18n")
        cfg, action, res = self.app.config, d.get("action", "etat"), None
        suivi, execution = self.MODULE == "blackops", None
        journal_nom = f"{self.MODULE}.log"
        bo.dossier(cfg)
        # collecte des fichiers statiques avant chaque (re)lancement, pour Agent GY comme pour Black Ops
        if (action == "redemarrer" or (action == "lancer" and not bo.en_marche())) and bo.trouver_manage(bo.dossier(cfg)) is not None:
            execution = self.django(bo, cfg, "collectstatic")
        if action == "lancer":
            res = bo.lancer(cfg)
        elif action == "redemarrer":
            res = bo.redemarrer(cfg)
        elif action == "arreter":
            res = bo.arreter()
        elif action == "regler":
            res = self.regler(bo, cfg, d)
            if res[0]:
                _serena("database").save_config(cfg)
        elif action == "django":
            execution = self.django(bo, cfg, str(d.get("commande", "")))
        elif action == "installer" and not suivi:      # Agent GY : le serveur tourne directement depuis le projet choisi
            if bo.en_marche():
                message, reussi = i18n.t(bo.P + "deja"), False
            elif bo.trouver_manage(Path(d["racine"])) is None:
                message, reussi = i18n.tf(bo.P + "manage_introuvable", str(d["racine"])), False
            else:
                cfg[bo.CLE_DOSSIER] = str(d["racine"])
                _serena("database").save_config(cfg)
                bo.dossier(cfg)
                message, reussi = i18n.t(bo.P + "enregistre"), True
        elif action == "maj" and suivi:      # lancer la mise à jour depuis le projet suivi, ou constater qu'elle est déjà faite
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
        elif action in ("installer", "detacher") and suivi:
            src = _serena("blackops_source")
            bo.suivre_source(cfg)
            if action == "detacher":
                src.detacher(bo.dossier(cfg))
                message = i18n.t("serveur_fichiers:page_fp_bo_arretee")
            else:
                try:
                    n = src.synchroniser(bo.dossier(cfg), bo.trouver_manage, d["racine"])
                    if n and bo.en_marche():
                        bo.redemarrer(cfg)
                    message, reussi = i18n.tf("serveur_fichiers:page_fp_bo_installe", n), True
                except (OSError, ValueError) as e:
                    message, reussi = str(e), False
        elif action == "vider":
            try:
                vider(_serena("config").work_subdir("logs") / journal_nom, str(d.get("repere", "")), int(d.get("rang", 0)), d.get("liste"))
            except FileNotFoundError:
                pass
        elif action != "etat":
            raise ValueError(action)
        dossier, port = bo.dossier(cfg), bo.port(cfg)
        try:
            with open(_serena("config").work_subdir("logs") / journal_nom, "rb") as f:
                f.seek(max(0, f.seek(0, 2) - 32000))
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
        src = _serena("blackops_source") if suivi else None
        lie = src.lire(dossier).get("projet", "") if src else ""
        reponse.update(ouvert=self.ouvert())
        reponse.update(source=lie, erreur=src.erreur if src else "", chemin=str(dossier))
        marche, pret = reponse["marche"], False
        if marche:
            try:
                with socket.create_connection(("127.0.0.1", port), 0.5):
                    pret = True
            except OSError:
                pass
        try:
            derniere = time.strftime("%d/%m %H:%M", time.localtime(src._etat(dossier).stat().st_mtime)) if src else ""
        except OSError:
            derniere = ""
        reponse.update(pret=pret, derniere=derniere)
        if execution:
            reponse.update(ok=execution[0], message=execution[1].splitlines()[-1])
        if action == "installer" or (action == "maj" and suivi):
            reponse.update(ok=reussi, message=message)
        elif action == "detacher":
            reponse.update(ok=True, message=message)
        if res:
            ok, cle, args = res
            message_serveur = i18n.tf(cle, *args) if args else i18n.t(cle)
            if execution and not execution[0]:      # le serveur part quand même, mais l'échec reste visible
                message_serveur += " — " + execution[1].splitlines()[-1]
            reponse.update(ok=ok and (not execution or execution[0]), message=message_serveur)
        return reponse


class PageAgentGy(PageBlackOps):
    MODULE = "agentgy"


class PageServeur(PageBlackOps):
    """Un des serveurs de l'onglet « Serveurs Django » : même page qu'Agent GY, la source étant fixée à l'ajout."""

    def __init__(self, app, place: int):
        super().__init__(app)
        self.place, self.MODULE = place, f"django-{place}"

    def bo(self):
        return _serena("serveurs_django").Instance(self.place, self.app.config)

    def _entree(self) -> dict:
        return _serena("serveurs_django").entree(self.app.config, self.place) or {}

    def ouvert(self) -> bool:
        return bool(self._entree().get("ouvert"))

    def titre(self) -> str:
        return Path(self._entree().get("dossier") or "Django").name

    def regler(self, bo, cfg, d: dict):
        return bo.regler(cfg, d.get("port"), ouvert=bool(d.get("ouvert")))

    def agir(self, d: dict) -> dict:
        if not self._entree() or d.get("action") in ("installer", "maj", "detacher"):
            raise ValueError(d.get("action"))
        return super().agir(d)


class PageServeursDjango:
    """La liste des serveurs ; action : liste, ajouter, retirer, ou celles d'un serveur (avec `id`)."""

    def __init__(self, app):
        self.app = app

    def porte(self, place: int) -> PageServeur:
        return PageServeur(self.app, place)

    def agir(self, d: dict) -> dict:
        sd, i18n, cfg = _serena("serveurs_django"), _serena("i18n"), self.app.config
        action, res = d.get("action", "liste"), None
        if action == "ajouter":
            res = sd.ajouter(cfg, d["racine"], d.get("port"))
        elif action == "retirer":
            res = sd.retirer(cfg, int(d["id"]))
        elif action != "liste":
            return self.porte(int(d["id"])).agir(d)
        reponse = {"serveurs": [{"id": e["place"], "nom": Path(e["dossier"]).name, "port": e["port"],
                                 "marche": sd.Instance(e["place"], cfg).en_marche()} for e in sd.liste(cfg)],
                   "libre": sd.port_libre(cfg)}
        if res:
            ok, cle, args = res
            reponse.update(ok=ok, message=i18n.tf(cle, *args) if args else i18n.t(cle))
        return reponse


def _adapter(script: str, remplacements) -> str:
    for ancien, nouveau in remplacements:
        if ancien not in script:
            raise ValueError(ancien)      # le script commun a changé : à reprendre ici
        script = script.replace(ancien, nouveau)
    return script


# le panneau d'Agent GY devenu une fonction, montée une fois par serveur de la liste
_PANNEAU = _adapter(SCRIPT, (
    ('(()=>{const AGY=false,zone=$("bkops");if(!zone)return;const corps=$("boc");', 'function monterServeur(zone,corps,idx){const AGY=true;'),
    ("})();\n</script>", "}\n"),
    ('"/blackops"', '"/serveurs"'),
    ("JSON.stringify(d)})", "JSON.stringify({...d,id:idx})})"),
    ('"/appli?nom=agentgy"', '"/appli?nom=django"+idx'),
    ('id:"boj"', 'id:"sdj"+idx'), ('id:"bosu"', 'id:"sdu"+idx'),
    ("(Number(location.port)||0)+2)", "(Number(location.port)||0)+20+idx)"),
    ("T.fp_app_ouvrir", "T.fp_sd_ouvrir"),
    ("&&r.ok)aOuvrir=true;", "&&r.ok)aOuvrir=false;"),      # pas de plein écran automatique : on administre plusieurs serveurs
    ("lien.firstChild.textContent=T.fp_agy_code;installer.textContent=T.fp_agy_choisir", "projet.hidden=installer.hidden=true;lien.firstChild.textContent=T.fp_sd_source"),
    ("if(!zone.hidden)minuteur=", "if(!zone.hidden&&corps.isConnected)minuteur="),
    ('clearTimeout(minuteur);if(!zone.hidden)agir', 'clearTimeout(minuteur);if(!zone.hidden&&corps.isConnected)agir'),
))

SCRIPT_SERVEURS = _PANNEAU + r"""(()=>{const zone=$("srv");if(!zone)return;const corps=$("srvc"),montes=new Map();let minuteur=0,propose="";
 const source=creerEl("select"),port=creerEl("input",{type:"number",min:1,max:65535}),ajouter=creerEl("button",{type:"button",textContent:T.fp_sd_ajouter}),
  ls=creerEl("label",{textContent:T.fp_sd_source}),lp=creerEl("label",{textContent:T.fp_sd_port}),vide=creerEl("p",{textContent:T.fp_sd_vide}),boite=creerEl("div");
 ls.append(source);lp.append(port);corps.append(ls,lp,ajouter,vide,boite);
 const lister=()=>{const o=[...($("fq")?.options||[])].filter(x=>!x.value.startsWith("@")),v=source.value;if(o.length!=source.options.length){source.replaceChildren(...o.map(x=>x.cloneNode(true)));if(v)source.value=v}};
 source.onfocus=source.onpointerdown=lister;
 ajouter.onclick=()=>{if(source.value)agir({action:"ajouter",projet:source.value,port:port.value},ajouter)};
 function peindre(r){lister();vide.hidden=!!r.serveurs.length;if(port.value===""||port.value===propose)port.value=propose=String(r.libre);
  const vus=new Set();
  for(const s of r.serveurs){const cle=s.id+":"+s.nom;vus.add(cle);let m=montes.get(cle);
   if(!m){const d=creerEl("details",{open:!montes.size}),titre=creerEl("summary"),dedans=creerEl("div"),retirer=creerEl("button",{type:"button",textContent:T.fp_sd_retirer});
    retirer.onclick=async()=>{if(await demander(T.fp_sd_confirmer))agir({action:"retirer",id:s.id},retirer)};
    d.append(titre,dedans,retirer);boite.append(d);montes.set(cle,m={d,titre});monterServeur(zone,dedans,s.id)}
   m.titre.textContent=(s.marche?"● ":"○ ")+s.nom+" — "+s.port}
  for(const [cle,m] of montes)if(!vus.has(cle)){m.d.remove();montes.delete(cle)}}
 async function agir(d,b){clearTimeout(minuteur);if($("c").value.trim().length!=$("c").maxLength)return;if(b)b.disabled=true;
  try{const x=await fetch("/serveurs",{method:"POST",headers:{"X-Code":$("c").value.trim()},body:JSON.stringify(d)});if(!x.ok)throw await x.text()||T.echec;const r=await x.json();peindre(r);if(r.message)noter(r.message,r.ok)}
  catch(e){if(d.action!="liste")noter(typeof e=="string"?e:T.echec,false)}
  if(b)b.disabled=false;if(!zone.hidden)minuteur=setTimeout(()=>agir({action:"liste"}),4000)}
 new MutationObserver(()=>{clearTimeout(minuteur);if(!zone.hidden)agir({action:"liste"})}).observe(zone,{attributes:true,attributeFilter:["hidden"]});
 if(!zone.hidden)agir({action:"liste"});$("c").addEventListener("input",()=>agir({action:"liste"}))})();
</script>"""
CARTE_SERVEURS = '<details class="carte" open id="srv" data-onglet="{0}"><summary>{0}</summary><div id="srvc"></div></details>'
