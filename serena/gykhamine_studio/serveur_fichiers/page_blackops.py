"""Serveur Black Ops depuis la page : mêmes fonctions que le bouton du bureau (blackops.py). Jamais en accès public."""
from __future__ import annotations
from .charger_js import js as _js

import hashlib
import os
import socket
import subprocess
import time
from pathlib import Path

from .edition import _serena

SCRIPT = ('<script>' + _js("page_blackops.SCRIPT.1.js") + '</script>')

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

SCRIPT_SERVEURS = _PANNEAU + (_js("page_blackops.SCRIPT_SERVEURS.1.js") + '</script>')
CARTE_SERVEURS = '<details class="carte" open id="srv" data-onglet="{0}"><summary>{0}</summary><div id="srvc"></div></details>'
