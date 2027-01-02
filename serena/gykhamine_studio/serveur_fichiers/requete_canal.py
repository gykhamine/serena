"""Requêtes HTTP : méthodes _canal à _canal."""
from __future__ import annotations

import json
import os
import shlex
from urllib.parse import quote
try:
    from ..parametres_script import analyser
except ImportError:
    from parametres_script import analyser
try:
    from ..parametres_script import construire
except ImportError:
    from parametres_script import construire
from .fichiers import (avec_extension)
from .projets import (dans_projet)
try:
    from ..canal import signer
except ImportError:
    from canal import signer


PARCOURS_MAX = 1000      # entrées rendues au plus par niveau


def parcourir(chemin: str) -> dict:
    """Un seul niveau du disque du serveur, à partir de « / », pour choisir un chemin. Lève OSError (absent, droits)."""
    chemin = "/" + os.path.normpath("/" + chemin).lstrip("/")
    dossiers, fichiers = [], []
    with os.scandir(chemin) as entrees:
        for e in entrees:
            (dossiers if e.is_dir() else fichiers).append(e.name)
    dossiers.sort(key=str.lower)
    fichiers.sort(key=str.lower)
    reste = max(0, PARCOURS_MAX - len(dossiers))
    return {"chemin": chemin, "dossiers": dossiers[:PARCOURS_MAX], "fichiers": fichiers[:reste],
            "plus": len(dossiers) + len(fichiers) > PARCOURS_MAX}


class _Canal:
    def _canal(self, route: str, taille: int, q: dict):
        """Exécute un script Python d'un projet exposé, ou gère les exécutions du canal. Jamais en accès public."""
        depot = self.server.depot

        def refuser():
            self._repondre(409, depot.textes["fp_refuse"].encode())

        envoi = route == "/canal" and q.get("action") == "envoyer"
        long = envoi or route == "/canal" and q.get("action") == "repondre"      # fichier, ou texte libre
        if self._restreint() or not depot.canal or taille > (50_000_000 if long else 1_000_000 if route == "/competences" or route == "/executer" and q.get("donnees") else 10_000):
            self._vider(taille)
            return refuser()
        try:
            brut = self.rfile.read(taille)
            if envoi or route == "/competences" and q.get("action") == "logo":
                corps = ""
            else:
                corps = brut.decode()
            if route == "/competences":
                action, nom = q.get("action", ""), q.get("nom", "")
                if action == "ajouter":
                    depot.canal.ranger(avec_extension(nom, q.get("ext", "")), corps.encode())
                elif action == "supprimer":
                    depot.canal.retirer(nom)
                elif action in ("logo", "info"):
                    depot.canal.definir_fiche(nom, action, brut)
                elif action == "boite":
                    depot.canal.choisir_boite(nom)
                elif action == "lier":
                    racine = depot.cibles().get(nom)
                    if racine is None:
                        return refuser()
                    depot.canal.lier(nom, racine)
                elif action == "delier":
                    depot.canal.delier(nom)
                elif action == "signer":
                    racine = depot.cibles().get(q.get("projet", ""))
                    if racine is None:
                        return refuser()
                    signer(dans_projet(racine, nom))     # mêmes exclusions que l'éditeur de la page
                elif action == "creer_dossier":
                    depot.canal.creer_dossier(nom)
                elif action == "deplacer":
                    depot.canal.deplacer(nom, q.get("vers", ""))
                elif action == "vers_projet":   # du conteneur vers le dossier d'un projet
                    d = json.loads(corps)
                    racine = depot.cibles().get(str(d.get("projet", "")))
                    if racine is None:
                        return refuser()

                    def permis(relatif, racine=racine):
                        try:
                            dans_projet(racine, relatif)
                            return True
                        except ValueError:
                            return False
                    try:
                        depot.canal.sortir(nom, racine, str(d.get("dossier", "")), bool(d.get("deplacer")), bool(d.get("remplacer")), permis)
                    except FileExistsError as exc:
                        return self._repondre(409, f'{depot.textes["bac_existe_projet"]}\n{exc}'.encode())
                elif action == "ranger":        # depuis les fichiers d'un projet
                    d = json.loads(corps)
                    racine = depot.cibles().get(str(d.get("projet", "")))
                    if racine is None:
                        return refuser()

                    def permis(relatif, racine=racine):      # mêmes exclusions que l'éditeur de la page
                        try:
                            dans_projet(racine, relatif)
                            return True
                        except ValueError:
                            return False
                    try:
                        copie = depot.canal.prendre(racine, [str(x) for x in d.get("chemins", [])], str(d.get("dossier", "")),
                                                    str(d.get("nom", "")), bool(d.get("deps")), bool(d.get("garder")),
                                                    [str(x) for x in d.get("skills_dossiers", [])], bool(d.get("remplacer")), permis, bool(d.get("deplacer")))
                    except FileExistsError as exc:
                        return self._repondre(409, f'{depot.textes["bac_existe"]}\n{exc}'.encode())
                donnees = {"competences": depot.canal.chargees(), "dossiers": depot.canal.dossiers_bac(),
                           "boite": depot.canal.boite(), "boites": depot.canal.boites(),
                           "comptes": depot.canal.comptes(),
                           "lies": ["@" + n for n in depot.canal.lies()]}
                donnees["fiches"] = {}
                for n in donnees["competences"]:
                    f = depot.canal.fiche(n)
                    logo = f["logo"] and f"/l?nom={quote(n, safe='')}&j={depot.jeton('l', n)}&v={f['logo'].stat().st_mtime_ns}"
                    donnees["fiches"][n] = {"logo": logo, "info": f["info"]}
                if action == "ranger":
                    donnees["copie"] = copie
            elif route == "/executer":
                projet = q.get("projet", "")
                racine = depot.cibles().get(projet)
                if racine is None:
                    return refuser()
                if q.get("competence"):
                    cible = depot.canal.competence(q["competence"])
                else:
                    cible = dans_projet(racine, q.get("chemin", ""))
                    if cible is None or cible.suffix != ".py" or not cible.is_file():
                        return refuser()
                etape = q.get("formulaire")
                envoi_page = None
                if q.get("donnees"):      # le corps est le JSON de la page, pas une ligne d'arguments
                    json.loads(corps)
                    envoi_page, corps, etape = corps.encode(), "", None
                if etape == "champs":       # même analyse que le formulaire GTK ; None : rien à demander
                    infos = analyser(cible)
                    for c in infos["champs"] if infos else ():
                        c["defaut"] = None if c["defaut"] in (None, "", []) else str(c["defaut"])
                    donnees = {"formulaire": infos}
                else:
                    if etape == "valeurs":
                        infos, saisie = analyser(cible), json.loads(corps)
                        try:
                            corps = shlex.join(construire(infos["champs"] if infos else [], saisie["valeurs"],
                                                          saisie.get("commande"), saisie.get("extra", "")))
                        except ValueError as exc:
                            code, nom = exc.args[0]
                            return self._repondre(422, depot.textes["param_" + code].replace("{0}", nom).encode())
                    donnees = {"id": depot.canal.lancer(projet, racine.resolve(), cible, corps, envoi_page)}
            else:
                action = q.get("action", "")
                if action == "parcourir":
                    try:
                        d = parcourir(q.get("chemin", ""))
                    except (OSError, ValueError) as exc:
                        return self._repondre(422, (getattr(exc, "strerror", None) or str(exc)).encode())
                    return self._repondre(200, json.dumps(d).encode(), "application/json")
                if action in ("arbre", "envoyer"):
                    racine = depot.cibles().get(q.get("projet", ""))
                    if racine is None:
                        return refuser()
                    d = ({"fichiers": depot.canal.arbre(racine)} if action == "arbre"
                         else {"chemin": depot.canal.recevoir(q.get("nom", ""), brut)})
                    return self._repondre(200, json.dumps(d).encode(), "application/json")
                if action == "repondre":
                    depot.canal.repondre(q.get("id", ""), q.get("n", ""), corps)
                    action = "liste"
                if action == "relancer":
                    lancement = depot.canal.lancement(q.get("id", ""))
                    racine = depot.cibles().get(lancement[0]) if lancement else None
                    if racine is None:      # projet retiré des projets exposés, ou Serena redémarré
                        return refuser()
                    depot.canal.relancer(q.get("id", ""), racine.resolve())
                    action = "liste"
                if action == "supprimer_plusieurs":
                    depot.canal.supprimer_plusieurs(q.get("id", ""))
                if action in ("terminer", "pause", "reprendre", "arreter", "supprimer"):
                    getattr(depot.canal, action)(q.get("id", ""))
                donnees = {"executions": depot.canal.liste()}
                for e in donnees["executions"]:
                    e["paroles"] = [(n, f"/c?id={e['id']}&nom={n}&j={depot.jeton('c:' + e['id'], n)}") for n, _ in e["fichiers"] if n.endswith(".voix.txt")]
                    e["fichiers"] = [x for x in e["fichiers"] if not x[0].endswith(".voix.txt")]
                    e["fichiers"] = [(n, t, f"/c?id={e['id']}&nom={quote(n, safe='', errors='surrogateescape')}"
                                           f"&j={depot.jeton('c:' + e['id'], n)}") for n, t in e["fichiers"]]
                # les cellules du Notebook restent dans le Notebook : le canal ne les montre pas, la page reçoit seulement leur voix
                donnees["voix"] = [{k: e[k] for k in ("id", "etat", "paroles")} for e in donnees["executions"] if e.get("notebook")]
                donnees["executions"] = [e for e in donnees["executions"] if not e.get("notebook")]
        except ValueError:
            return refuser()
        except OSError as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode())
        self._repondre(200, json.dumps(donnees).encode(), "application/json")
