"""Requêtes HTTP : méthodes _admin à _vider."""
from __future__ import annotations

import json
import os
import secrets
from pathlib import Path
from urllib.parse import unquote
from .reglages import (BLOC, ESSAIS_MAX)
from .fichiers import (code_valide, nom_sur)
from .projets import (dans_projet, empreinte)
from .rendu import (decoder)
from .depot_git import (hors_ligne)


class _Admin:
    def _admin(self) -> bool:
        """Installer une mise à jour demande le code administrateur ; trop d'erreurs le bloquent jusqu'à sa réinitialisation."""
        depot = self.server.depot
        if not depot.code_admin:
            return True
        if depot.essais_admin >= ESSAIS_MAX:
            return False
        bon = secrets.compare_digest(unquote(self.headers.get("X-Admin", "")).encode(), depot.code_admin.encode())
        depot.essais_admin += 0 if bon else 1
        return bon

    def _comptes(self, taille: int, action: str):
        """Identifiants réglés depuis la page. Jamais en accès public ; tout changement demande le code administrateur."""
        depot = self.server.depot
        if self._restreint() or not depot.comptes or taille > 10_000 or action not in ("etat", "git", "retirer", "identite", "api", "code", "admin"):
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if action != "etat" and not self._admin():
            return self._repondre(403, depot.textes["refus"].encode())
        try:
            d = json.loads(brut or b"{}")
            d = {str(k): str(v).strip() for k, v in d.items()}
            if action in ("code", "admin"):
                neuf = d.get("valeur", "")
                if not code_valide(neuf):
                    raise ValueError(action)
            reponse = depot.comptes(action, d)
            if action == "code":      # cet appareil reste connecté avec le nouveau code
                depot.code = neuf
                self.cookie_connexion = (f"serena_auth_{depot.port}={depot.jeton('connexion', neuf)}; Path=/; Max-Age=2592000; HttpOnly; SameSite=Lax"
                                         + ("; Secure" if depot.https else ""))
            elif action == "admin":
                depot.code_admin, depot.essais_admin = neuf, 0
            self._repondre(200, json.dumps(reponse).encode(), "application/json")
        except (ValueError, AttributeError):
            self._repondre(422, depot.textes["cp_invalide"].encode())
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, depot.textes["echec"].encode())

    def _gestion(self, taille: int, action: str):
        """Changer de projet ou en supprimer un (code administrateur). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.gestion or taille > 10_000 or action not in ("etat", "ouvrir", "supprimer"):
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if action == "supprimer" and not self._admin():
            return self._repondre(403, depot.textes["refus"].encode())
        try:
            reponse = depot.gestion(action, json.loads(brut or b"{}"))
            if action == "etat":      # « cle » : nom du projet dans le sélecteur de « Fichiers du projet »
                noms = {d.resolve(): n for n, d in depot.cibles().items()}
                for p in reponse["projets"]:
                    p["cle"] = noms.get(Path(p["chemin"]).resolve(), "")
            self._repondre(200, json.dumps(reponse).encode(), "application/json")
        except ValueError as exc:      # la raison est une clé de texte
            self._repondre(422, depot.textes.get(f"pj_{exc}", depot.textes["echec"]).encode())
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, str(exc).encode())

    def _serena(self, action: str):
        """Vérifie ou met à jour Serena. Jamais en accès public ; une seule opération à la fois."""
        depot = self.server.depot
        statut, reponse = 409, {"texte": depot.textes["serena_occupe"]}
        if self._restreint() or not depot.serena or action not in ("etat", "verifier", "maj", "basculer"):
            reponse = {"texte": depot.textes["git_refuse"]}
        elif action == "etat":      # lecture seule : sans verrou
            statut, reponse = 200, {"maj": depot.serena_etat()}
        elif action != "verifier" and not self._admin():
            statut, reponse = 401, {"texte": depot.textes["serena_admin_refus"]}
        elif not (depot.serena_depot() if action == "basculer" else depot.serena_git()):
            reponse = {"texte": depot.textes["serena_sans_git"]}
        elif depot.serena_verrou.acquire(blocking=False):
            try:
                statut, reponse = 200, depot.serena(action)
            except Exception as exc:
                if hors_ligne(exc):
                    statut, reponse = 202, {"texte": depot.textes["hors_ligne"]}
                else:
                    depot.sur_erreur(exc)
                    statut, reponse = 500, {"texte": str(exc)}
            finally:
                depot.serena_verrou.release()
        self._repondre(statut, json.dumps(reponse).encode(), "application/json")

    def _hub(self, taille: int, action: str):
        """Onglet Serena Hub (page_hub.py). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.hub or taille > 8192:
            self._vider(taille)
            return self._repondre(409, json.dumps({"texte": depot.textes["git_refuse"]}).encode(), "application/json")
        statut = 200
        try:
            demande = json.loads(self.rfile.read(taille) or b"{}")
            reponse = depot.hub.action(action, demande, depot.textes)
            if reponse.get("installe") and action == "installer":
                depot.exposer_projets(attente=5)     # le nouveau projet apparaît dans les listes
        except ValueError as exc:
            statut, reponse = 400, {"texte": str(exc)}
        except Exception as exc:
            if hors_ligne(exc):
                statut, reponse = 202, {"texte": depot.textes["hors_ligne"]}
            else:
                depot.sur_erreur(exc)
                statut, reponse = 500, {"texte": str(exc)}
        self._repondre(statut, json.dumps(reponse).encode(), "application/json")

    def _systeme(self, batterie_seule: bool):
        """Batterie, durée de fonctionnement, volumes, débits (etat_systeme.py). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint():
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            try:
                from ..etat_systeme import rapport
            except ImportError:      # importé hors du paquet (tests)
                from etat_systeme import rapport
            donnees = rapport(depot.textes, 0 if batterie_seule else 1.0)
            t, ia = depot.textes, depot.ia.etat() if depot.ia else {"serveur": False, "jeton": False}
            donnees["ia"] = ia
            if not batterie_seule:
                donnees["cartes"].insert(0, {"titre": t["sys_ia"], "lignes": [
                    {"nom": t["sys_ia_" + k], "detail": t["sys_actif" if v else "sys_inactif"], "plein": None} for k, v in ia.items()]})
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, json.dumps(donnees).encode(errors="replace"), "application/json")

    def _ia(self, taille: int):
        """Propose le texte d'un fichier d'un projet exposé (page_ia.py), sans rien écrire. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.ia or taille > 100_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            d = json.loads(self.rfile.read(taille))
            racine = depot.cibles().get(str(d.get("projet")))
            if racine is None:
                return self._repondre(409, depot.textes["fp_refuse"].encode())
            try:
                cible = dans_projet(racine, str(d.get("chemin")))      # mêmes exclusions que l'éditeur de la page
            except ValueError:
                return self._repondre(409, depot.textes["fp_refuse"].encode())
            contenu, marque = None, ""
            if d.get("nouveau"):
                if os.path.lexists(cible):
                    return self._repondre(409, depot.textes["ia_existe"].encode())
                if not cible.parent.is_dir() or cible.name != nom_sur(cible.name):
                    return self._repondre(409, depot.textes["fp_refuse"].encode())
            else:
                if not cible.is_file():
                    return self._repondre(409, depot.textes["fp_refuse"].encode())
                if cible.stat().st_size > 1_000_000:
                    return self._repondre(413, depot.textes["ia_trop_gros"].encode())
                donnees = cible.read_bytes()
                try:
                    contenu, marque = decoder(donnees)[0], empreinte(donnees)
                except ValueError:
                    return self._repondre(415, depot.textes["fp_non_texte"].encode())
            texte = depot.ia.generer(cible.name, contenu, str(d.get("instruction", "")), depot.textes)
        except ValueError as exc:
            return self._repondre(400, str(exc).encode(errors="replace"))
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, json.dumps({"texte": texte, "empreinte": marque}).encode(errors="replace"), "application/json")

    def _vider(self, taille: int):
        """Lit (sans garder) un envoi refusé, pour que le navigateur reçoive la réponse au lieu d'une coupure."""
        reste = min(taille, 32 * 1024 * 1024)
        while reste > 0:
            bloc = self.rfile.read(min(BLOC, reste))
            if not bloc:
                break
            reste -= len(bloc)
