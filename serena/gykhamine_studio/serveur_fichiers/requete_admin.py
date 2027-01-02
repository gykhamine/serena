"""Requêtes HTTP : méthodes _admin à _vider."""
from __future__ import annotations
try:
    from ..i18n import tf
except ImportError:
    from i18n import tf

import contextlib
import hashlib
import time
import signal
import json
import os
import re
import secrets
import shutil
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import unquote
from .reglages import (BLOC, ESSAIS_MAX, MARGE_DISQUE, SOURCE_ZIP_MAX)
from .fichiers import (code_valide, nom_sur, rendre_au_proprietaire)
from .projets import (dans_projet, empreinte)
from .rendu import (decoder)
from .depot_git import (hors_ligne)
from .veille import (commande_veille, endormir)
from .edition import _serena
from .transcription import transcrire


def _identifiant(jeton: str) -> str:
    return hashlib.sha256(jeton.encode()).hexdigest()[:16]


def _appareil(agent: str) -> str:
    """« Android · Chrome » d'après l'en-tête User-Agent (déclaré par l'appareil : indicatif)."""
    def premier(table):
        return next((nom for motif, nom in table if motif in agent), "")
    systeme = premier((("iPhone", "iPhone"), ("iPad", "iPad"), ("Android", "Android"), ("Windows", "Windows"),
                       ("Mac OS", "Mac"), ("CrOS", "ChromeOS"), ("Linux", "Linux")))
    navigateur = premier((("Edg", "Edge"), ("OPR/", "Opera"), ("SamsungBrowser", "Samsung Internet"), ("Firefox", "Firefox"),
                          ("FxiOS", "Firefox"), ("CriOS", "Chrome"), ("Chrome", "Chrome"), ("Safari", "Safari")))
    return " · ".join(x for x in (systeme, navigateur) if x)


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

    def _cause(self, exc: Exception) -> bytes:
        """« Échec : cause », dans la langue de la page."""
        detail = str(exc).strip()
        if not isinstance(exc, (ValueError, OSError, RuntimeError)) or not detail:
            detail = f"{type(exc).__name__} : {detail}" if detail else type(exc).__name__
        return f"{self.server.depot.textes['echec']} : {detail}".encode()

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
            self._repondre(500, f"{depot.textes['echec']} : {type(exc).__name__}".encode())

    def _gestion(self, taille: int, action: str):
        """Changer de projet ; en supprimer un ou ouvrir un dossier du serveur (code administrateur). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.gestion or taille > 10_000 or action not in ("etat", "ouvrir", "retour", "installer_ajout", "reglage_gtk", "lancer_gtk", "lancer_gtk_separe", "ouvrir_dossier", "supprimer"):
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if action in ("installer_ajout", "ouvrir_dossier", "supprimer") and not self._admin():
            return self._repondre(403, depot.textes["refus"].encode())
        try:
            reponse = depot.gestion(action, json.loads(brut or b"{}"))
            if action == "etat":      # « cle » : nom du projet dans le sélecteur de « Fichiers du projet »
                noms = {d.resolve(): n for n, d in depot.cibles().items()}
                for p in reponse["projets"]:
                    p["cle"] = noms.get(Path(p["chemin"]).resolve(), "")
            if action == "installer_ajout":
                reponse = {"texte": depot.textes[reponse["cle"]]}
            self._repondre(200, json.dumps(reponse).encode(), "application/json")
        except ValueError as exc:      # la raison est une clé de texte
            cle = f"pj_{exc}"
            self._repondre(422, depot.textes[cle].encode() if cle in depot.textes else self._cause(exc))
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, str(exc).encode())

    def _services(self, taille: int):
        """PostgreSQL, Redis, NFS. Jamais en accès public ; depuis la machine elle-même ou avec le code administrateur."""
        depot = self.server.depot
        if self._restreint() or not depot.services or taille > 1_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if not self._proprietaire():
            return self._repondre(403, depot.textes["sys_refus"].encode())
        try:
            d = json.loads(brut or b"{}")
            self._repondre(200, json.dumps(depot.services(str(d.get("action", "")), str(d.get("service", "")))).encode(), "application/json")
        except (ValueError, AttributeError) as exc:
            self._repondre(422, self._cause(exc))
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, self._cause(exc))

    def _ops(self, taille: int):
        """Réplication et venv. Jamais en accès public ; depuis la machine elle-même ou avec le code administrateur."""
        depot = self.server.depot
        if self._restreint() or not depot.ops or taille > 100_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if not self._proprietaire():
            return self._repondre(403, depot.textes["sys_refus"].encode())
        try:
            d = json.loads(brut or b"{}")
            d.pop("racine", None)      # jamais un chemin venu de la page
            if d.get("action") == "tor_onglet":
                d["racine"] = str(depot.racine_django(str(d.get("onglet", ""))))
            self._repondre(200, json.dumps(depot.ops(str(d.get("action", "")), d)).encode(), "application/json")
        except (ValueError, KeyError, AttributeError, TypeError) as exc:
            self._repondre(422, self._cause(exc))
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, self._cause(exc))

    def _superadmin(self, taille: int):
        """Super administrateurs d'un projet. Jamais en accès public ; depuis la machine elle-même ou avec le code administrateur."""
        depot = self.server.depot
        if self._restreint() or not depot.superadmin or taille > 10_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        brut = self.rfile.read(taille)
        if not self._proprietaire():
            return self._repondre(403, depot.textes["sys_refus"].encode())
        try:
            d = json.loads(brut or b"{}")
            racine = depot.racine_django(str(d.pop("projet", "")))      # projet exposé ou onglet serveur : jamais un chemin libre
            if d.get("action") not in ("infos", "creer", "modifier", "mot_de_passe", "supprimer", "migrer"):
                raise ValueError("action")
            self._repondre(200, json.dumps(depot.superadmin(racine, d)).encode(), "application/json")
        except (ValueError, KeyError, AttributeError) as exc:
            self._repondre(422, self._cause(exc))
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, self._cause(exc))

    def _serena(self, action: str, source: str = "", taille: int = 0):
        """Vérifie ou met à jour Serena. Jamais en accès public ; une seule opération à la fois.
        `source` vide : dépôt réglé dans Serena ; "git", "zip" ou "dossier" : choisie sur la page. Elle apporte le code que
        Serena exécutera : depuis la machine elle-même, ou code administrateur obligatoire."""
        depot = self.server.depot
        statut, reponse = 409, {"texte": depot.textes["serena_occupe"]}
        if (self._restreint() or not depot.serena or action not in ("etat", "verifier", "maj", "basculer")
                or source not in ("", "projet", "git", "zip", "dossier") or (source and action not in ("verifier", "maj"))):
            reponse = {"texte": depot.textes["git_refuse"]}
        elif action == "etat":      # lecture seule : sans verrou
            statut, reponse = 200, {"maj": depot.serena_etat()}
        elif source and not self._proprietaire():
            statut, reponse = 401, {"texte": depot.textes["serena_admin_requis"]}
        elif not source and action != "verifier" and not self._admin():
            statut, reponse = 401, {"texte": depot.textes["serena_admin_refus"]}
        elif not source and not (depot.serena_depot() if action == "basculer" else depot.serena_git()):
            reponse = {"texte": depot.textes["serena_sans_git"]}
        elif taille > (SOURCE_ZIP_MAX if source == "zip" else 8192 if source else 0):
            statut, reponse = 413, {"texte": depot.textes["serena_trop_gros"]}
        elif depot.serena_verrou.acquire(blocking=False):
            try:
                if source:
                    envoi, taille = taille, 0      # le corps est lu par _source_recue, même s'il est refusé ensuite
                    with self._source_recue(source, envoi) as (valeur, branche):
                        # un projet est un dossier pour le moteur de mise à jour
                        statut, reponse = 200, depot.serena(action, "dossier" if source == "projet" else source, valeur, branche)
                else:
                    statut, reponse = 200, depot.serena(action)
            except ValueError as exc:      # source refusée : adresse, archive ou contenu
                statut, reponse = 422, {"texte": str(exc)}
            except zipfile.BadZipFile:
                statut, reponse = 422, {"texte": depot.textes["serena_zip_invalide"]}
            except Exception as exc:
                if hors_ligne(exc):
                    statut, reponse = 202, {"texte": depot.textes["hors_ligne"]}
                else:
                    depot.sur_erreur(exc)
                    statut, reponse = 500, {"texte": str(exc)}
            finally:
                depot.serena_verrou.release()
        self._vider(taille)      # envoi refusé : lu quand même, pour que la page reçoive la réponse
        self._repondre(statut, json.dumps(reponse).encode(), "application/json")

    @contextlib.contextmanager
    def _source_recue(self, source: str, taille: int):
        """(valeur, branche) pour serena_update.analyser. Le zip reçu est effacé à la sortie."""
        depot = self.server.depot
        if source == "zip":
            with tempfile.NamedTemporaryFile(prefix="serena-envoi-", suffix=".zip") as recu:
                reste = taille
                while reste:
                    bloc = self.rfile.read(min(BLOC, reste))
                    if not bloc:
                        raise ConnectionError(tf("serveur_fichiers:page_srv_envoi_coupe"))
                    recu.write(bloc)
                    reste -= len(bloc)
                recu.flush()
                yield recu.name, ""
            return
        brut = self.rfile.read(taille)
        try:
            d = json.loads(brut)
            valeur, branche = str(d.get("valeur", "")).strip(), str(d.get("branche", "")).strip()
        except (ValueError, AttributeError):
            valeur = branche = ""
        if source == "projet":      # la page envoie un nom : le chemin reste côté serveur
            racine = depot.versions_serena().get(valeur)
            if racine is None:
                raise ValueError(depot.textes["serena_projet_invalide"])
            valeur, branche = str(racine), ""
        if source == "git" and not re.fullmatch(r"(https?://|ssh://|git@)[^\s]+", valeur):
            raise ValueError(depot.textes["serena_url_invalide"])
        if source == "dossier" and not Path(valeur).expanduser().is_absolute():
            raise ValueError(depot.textes["serena_dossier_invalide"])
        yield valeur, branche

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

    def _proprietaire(self) -> bool:
        """Fermer un port ou des sessions : depuis la machine elle-même, ou avec le code administrateur."""
        if self._du_serveur():
            return True
        return bool(self.server.depot.code_admin and self.headers.get("X-Admin")) and self._admin()

    def _agir_systeme(self, q: dict):
        depot = self.server.depot
        if self._restreint() or not self._proprietaire():
            return self._repondre(403, depot.textes["sys_refus"].encode())
        if q.get("action") == "veille":
            commande = commande_veille()
            if commande is None:
                return self._repondre(409, depot.textes["sys_veille_refus"].encode())
            self._repondre(200, depot.textes["sys_veille_ok"].encode())
            return endormir(commande, depot.sur_erreur)
        if q.get("action") == "fermer_sessions":
            with depot.verrou_session:
                autres = depot.sessions - set(self._jetons_session())
                depot.sessions -= autres
                depot.rendues |= autres
                depot.fermees |= autres
            return self._repondre(200)
        if q.get("action") == "fermer_session":
            with depot.verrou_session:
                # jamais la session qui demande : elle se libère depuis son profil
                cibles = {j for j in depot.sessions - set(self._jetons_session()) if _identifiant(j) == q.get("id")}
                depot.sessions -= cibles
                depot.rendues |= cibles
                depot.fermees |= cibles
            return self._repondre(200 if cibles else 409, b"" if cibles else depot.textes["sys_session_absente"].encode())
        try:
            from ..etat_systeme import ports_ouverts
            from ..suivi import signaler
        except ImportError:      # importé hors du paquet (tests)
            from etat_systeme import ports_ouverts
            from suivi import signaler
        cible = (q.get("port"), q.get("proto"))
        procs = [{"pid": pid} for p in ports_ouverts() if (str(p["port"]), p["proto"]) == cible
                 for pid, _nom in p["processus"] if pid not in (1, os.getpid())]
        if not procs or cible == (str(depot.port), "tcp"):
            return self._repondre(409, depot.textes["sys_port_inaccessible"].encode())
        signaler(procs, signal.SIGTERM)
        self._repondre(200)

    def _cartes_acces(self) -> list[dict]:
        """Ports ouverts et sessions actives, ajoutés à l'état du serveur."""
        try:
            from ..etat_systeme import ports_ouverts
        except ImportError:
            from etat_systeme import ports_ouverts
        depot, t = self.server.depot, self.server.depot.textes
        lignes = []
        for p in ports_ouverts():
            procs = ", ".join(f"{nom} ({pid})" for pid, nom in p["processus"])
            fermable = any(pid not in (1, os.getpid()) for pid, _ in p["processus"]) and (p["port"], p["proto"]) != (depot.port, "tcp")
            lignes.append({"nom": f"{p['port']}/{p['proto']} — {p['service'] or t['sys_proto_inconnu']}",
                           "detail": procs or t["sys_port_inaccessible"], "plein": None,
                           **({"action": {"libelle": t["sys_port_fermer"], "confirmer": t["sys_port_confirmer"],
                                          "params": {"action": "fermer_port", "port": p["port"], "proto": p["proto"]}}} if fermable else {})})
        autres = len(depot.sessions - set(self._jetons_session()))
        session = {"nom": t["sys_sessions_actives"], "detail": str(len(depot.sessions)), "plein": None}
        if autres:
            session["action"] = {"libelle": t["sys_sessions_fermer"], "confirmer": t["sys_sessions_confirmer"],
                                 "params": {"action": "fermer_sessions"}}
        veille = {"nom": t["sys_veille"], "detail": t["sys_veille_detail"], "plein": None,
                  "action": {"libelle": t["sys_veille"], "confirmer": t["sys_veille_confirmer"], "params": {"action": "veille"}}}
        return [{"titre": t["sys_alim"], "lignes": [veille]},
                {"titre": t["sys_sessions"], "lignes": [session, *self._lignes_sessions()]}, {"titre": t["sys_ports"], "lignes": lignes}]

    def _lignes_sessions(self) -> list[dict]:
        """Une ligne par appareil connecté, la sienne en tête ; les autres ont leur bouton « Fermer ».
        Le jeton de session ne sort jamais : la page ne reçoit que son empreinte."""
        depot, t = self.server.depot, self.server.depot.textes
        miens = set(self._jetons_session())
        heure = lambda s: time.strftime("%d/%m %H:%M", time.localtime(s))
        lignes = []
        for jeton in sorted(depot.sessions.copy(), key=lambda j: (j not in miens, depot.appareils.get(j, {}).get("debut", 0))):
            a = depot.appareils.get(jeton, {})
            if a.get("tor"):
                adresse = "Tor"
            else:
                adresse = a.get("ip") or t["sys_session_inconnue"]
                if a.get("relayee"):
                    adresse = f"{a['relayee']} (proxy {adresse})"
            detail = [f"IP : {adresse}"]
            if a:
                detail += [f"{t['sys_session_debut']} {heure(a['debut'])}", f"{t['sys_session_vu']} {heure(a['vu'])}",
                           a["navigateur"]]
            nom = _appareil(a.get("navigateur", "")) or t["sys_session_inconnue"]
            ligne = {"nom": nom + (f" — {t['sys_session_ici']}" if jeton in miens else ""),
                     "detail": " · ".join(x for x in detail if x), "plein": None}
            if jeton not in miens:
                ligne["action"] = {"libelle": t["sys_session_fermer"], "confirmer": f"{t['sys_session_confirmer']} {nom} ({adresse})",
                                   "params": {"action": "fermer_session", "id": _identifiant(jeton)}}
            lignes.append(ligne)
        return lignes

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
                donnees["cartes"] += self._cartes_acces()
                donnees["admin"] = t["sys_admin"] if depot.code_admin and not self._du_serveur() else ""
            if not batterie_seule:
                donnees["cartes"].insert(0, {"titre": t["sys_ia"], "lignes": [
                    {"nom": t["sys_ia_" + k], "detail": t["sys_actif" if v else "sys_inactif"], "plein": None} for k, v in ia.items()]})
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, json.dumps(donnees).encode(errors="replace"), "application/json")

    def _blackops(self, taille: int, nom: str = "blackops"):
        """Lancer, régler, arrêter et gérer (Django) les serveurs Black Ops et Agent GY (page_blackops.py). Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not getattr(depot, nom) or taille > 10_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            d = json.loads(self.rfile.read(taille))
            d.pop("racine", None)      # le chemin vient du serveur, jamais de la page
            if d.get("action") in ("installer", "ajouter"):
                d["racine"] = depot.cibles().get(str(d.get("projet")))
                if d["racine"] is None:
                    return self._repondre(409, depot.textes["fp_refuse"].encode())
            res = getattr(depot, nom).agir(d)
        except (ValueError, TypeError, AttributeError) as exc:
            return self._repondre(422, str(exc).encode())
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, json.dumps(res).encode(), "application/json")

    def _transcrire(self, taille: int):
        """Dictée d'une consigne : reconnaissance vocale réglée dans Serena. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint():
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            wav = self.rfile.read(taille)
            cfg = (depot.ia.app.config if depot.ia else None) or _serena("database").load_config()
            texte = transcrire(cfg, wav, depot.textes)
        except ValueError as exc:
            return self._repondre(422, str(exc).encode(errors="replace"))
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, json.dumps({"texte": texte}).encode(errors="replace"), "application/json")

    def _modele(self, taille: int, nom: str, dossier: str, q: dict | None = None):
        """Modèle envoyé depuis l'onglet « Envoyer » : rangé dans « models/<destination> ». Code administrateur, jamais en accès public.
        Avec « total » : envoi reprenable (« etat » rend les octets déjà reçus, « debut » envoie la suite)."""
        depot = self.server.depot
        if self._restreint() or not depot.ia:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        if not self._admin():
            self._vider(taille)
            return self._repondre(401, depot.textes["serena_admin_refus"].encode())
        try:
            try:
                from ..page_modeles import destination, dossier_modeles, partiel, recevoir, reprendre
            except ImportError:
                from page_modeles import destination, dossier_modeles, partiel, recevoir, reprendre
            racine = dossier_modeles()
            q = q or {}
            total, marque = int(q["total"]) if "total" in q else None, q.get("marque", "")
            # tout était parti et la réponse s'est perdue : le modèle est déjà en place
            if q.get("fini") and q.get("etat") and total is not None and nom == Path(nom).name:
                deja = Path(racine) / Path(dossier).name / nom
                if deja.is_file() and deja.stat().st_size == total:
                    self._vider(taille)
                    return self._repondre(200, b"fini")
            fin = destination(racine, dossier, nom)
            fin.parent.mkdir(parents=True, exist_ok=True)
            temp = partiel(fin, total, marque) if total is not None else None
            recu = temp.stat().st_size if temp and temp.exists() else 0
            if q.get("annuler"):
                self._vider(taille)
                if temp:
                    temp.unlink(missing_ok=True)
                return self._repondre(200)
            if shutil.disk_usage(fin.parent).free < (taille if total is None else total - recu) + MARGE_DISQUE:
                self._vider(taille)
                return self._repondre(507, depot.textes["envm_place"].encode())
        except ValueError as exc:
            self._vider(taille)
            return self._repondre(409, str(exc).encode(errors="replace"))
        except OSError as exc:
            depot.sur_erreur(exc)
            self._vider(taille)
            return self._repondre(500, str(exc).encode(errors="replace"))
        try:
            if total is None:
                recevoir(self.rfile, taille, fin, BLOC)
            elif q.get("etat"):
                self._vider(taille)
                return self._repondre(200, str(recu).encode())
            else:
                # l'envoi en cours compte comme une activité : la session n'expire pas au milieu
                jetons = depot.sessions.intersection(self._jetons_session())
                def actif():
                    for jeton in jetons:
                        depot.appareils.setdefault(jeton, {"debut": time.time()})["actif"] = time.time()
                reprendre(self.rfile, taille, fin, total, marque, int(q.get("debut", 0)), BLOC, actif)
            rendre_au_proprietaire(fin.parent, racine)
            rendre_au_proprietaire(fin, racine)
            try:
                try:
                    from ..page_modeles import adopter
                except ImportError:
                    from page_modeles import adopter
                adopter(depot.ia.app.config, fin, dossier)
            except Exception as exc:      # le modèle est reçu : seul le choix automatique a échoué
                depot.sur_erreur(exc)
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200, f"{dossier}/{fin.name}".encode())

    def _ia(self, taille: int):
        """Propose le texte d'un fichier d'un projet exposé (page_ia.py), sans rien écrire. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or not depot.ia or taille > 300_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            d = json.loads(self.rfile.read(taille))
            if "serveur" in d:      # démarrer / arrêter un serveur de modèle : code administrateur exigé
                if d["serveur"] not in ("etat", "hf_suivi") and not self._admin():
                    return self._repondre(401, depot.textes["serena_admin_refus"].encode())
                try:
                    from ..page_modeles import traiter
                except ImportError:
                    from page_modeles import traiter
                return self._repondre(200, json.dumps(traiter(depot.ia.app, d)).encode(), "application/json")
            if "cellule" in d or "formation" in d:     # notebook, formateur : rien n'est écrit
                if "cellule" in d:
                    texte = depot.ia.cellule(str(d["cellule"]), str(d.get("avant", "")), str(d.get("instruction", "")), depot.textes)
                else:
                    from .page_formation import formation
                    texte = depot.ia.formateur(formation(str(d["formation"]))["texte"], str(d.get("question", "")), depot.textes)
                return self._repondre(200, json.dumps({"texte": texte}).encode(errors="replace"), "application/json")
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
            bloc = d.get("bloc")
            if bloc is not None and (contenu is None or d.get("empreinte") != marque):
                return self._repondre(409, depot.textes["fp_conflit"].encode())
            texte = depot.ia.generer(cible.name, contenu, str(d.get("instruction", "")), depot.textes,
                                     **({} if bloc is None else {"bloc": int(bloc), "vue": str(d.get("vue", ""))}))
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
