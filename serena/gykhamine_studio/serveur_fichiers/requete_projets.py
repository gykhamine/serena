"""Requêtes HTTP : méthodes _memoriser à _maj_depot."""
from __future__ import annotations

import json
import os
import secrets
import shutil
import stat
import tempfile
import zipfile
from pathlib import Path
from urllib.parse import quote
try:
    from .. import serveurs_projet
except ImportError:
    import serveurs_projet
try:
    from ..canal import scripts_projet
except ImportError:
    from canal import scripts_projet
from .reglages import (BLOC, MARGE_DISQUE, MEMOIRE_MAJ, MEMOIRE_MAX)
from .depot_git import (HORS_LIGNE, hors_ligne)
from .rendu import (_colorer, decoder)
from .fichiers import (_reserver, avec_extension, nom_sur, preparer_partage, rendre_au_proprietaire)
from .projets import (completer_zip, contenu_dossier, contient_protege, dans_projet, empreinte,
    exporter_projet, fichiers_identiques, installer_projet, modifies_git)


class _Projets:
    def _memoriser(self, taille: int):
        """Corps vide : rend l'état de la page ; sinon le garde. L'accès public et le serveur lui-même ont leur propre état."""
        depot = self.server.depot
        cle = "serveur" if self._du_serveur() else "public" if self._restreint() else "prive"
        if taille > MEMOIRE_MAX:
            self._vider(taille)
            return self._repondre(413)
        try:
            if taille:
                etat = json.loads(self.rfile.read(taille))
                if not isinstance(etat, dict):
                    raise ValueError
                if "journal" not in etat:      # journal inchangé : la page ne le renvoie pas
                    ancien = depot.lire_memoire(cle)
                    if "journal" in ancien:
                        etat["journal"] = ancien["journal"]
                depot.garder_memoire(cle, etat)
                return self._repondre(200)
            self._repondre(200, json.dumps(depot.lire_memoire(cle)).encode(), "application/json")
        except ValueError:
            self._repondre(400)
        except OSError as exc:
            depot.sur_erreur(exc)
            self._repondre(500)

    def _fichier_projet(self, route: str, taille: int, q: dict):
        """Liste, lit ou écrit un fichier d'un projet exposé. Jamais en accès public."""
        depot = self.server.depot
        racine = depot.cibles().get(q.get("projet", ""))
        chemin, mode, temp = q.get("chemin", ""), q.get("mode", ""), None

        def refuser(statut, motif):
            self._vider(taille)
            self._repondre(statut, depot.textes["fp_" + motif].encode())

        def json_(donnees):
            self._repondre(200, json.dumps(donnees, ensure_ascii=False).encode(errors="replace"), "application/json")

        try:
            if self._restreint() or racine is None:
                return refuser(409, "refuse")
            if route == "/fichiers":
                self._vider(taille)
                contenu = contenu_dossier(racine, chemin)
                projet, base = q.get("projet", ""), "".join(x + "/" for x in chemin.split("/") if x not in ("", "."))
                contenu["fichiers"] = [
                    (n, t, f"/p?projet={quote(projet, safe='')}&chemin={quote(base + n, safe='', errors='surrogateescape')}"
                           f"&j={depot.jeton('p:' + projet, base + n)}") for n, t in contenu["fichiers"]]
                contenu["modifies"] = modifies_git(racine, base)
                rangees = {os.path.basename(n) for n in depot.canal.chargees()} if depot.canal else set()
                propres = set(scripts_projet(racine)) if depot.canal else set()
                contenu["competences"] = [n for n, *_ in contenu["fichiers"] if n in rangees or base + n in propres]
                return self._repondre(200, json.dumps(contenu).encode(), "application/json")
            cible = dans_projet(racine, chemin)
            if route == "/lire":
                self._vider(taille)
                if not cible.is_file():
                    return refuser(409, "refuse")
                donnees = cible.read_bytes()
                try:
                    texte = decoder(donnees)[0]
                except ValueError:
                    return refuser(415, "non_texte")
                return json_({"texte": texte, "html": _colorer(texte, cible.name), "empreinte": empreinte(donnees)})
            if mode in ("renommer", "supprimer"):      # fichier ou dossier, jamais le projet lui-même
                self._vider(taille)
                taille = 0
                base = racine.resolve()
                if cible == base or not (cible.is_file() or cible.is_dir()):
                    return refuser(409, "refuse")
                dossier = cible.is_dir()
                # renommer un dossier déplacerait un chemin exclu hors de son exclusion ; supprimer emporterait l'invisible
                if dossier and contient_protege(base, cible, caches=mode == "supprimer"):
                    return refuser(409, "protege")
                anciens = [f.relative_to(base).as_posix() for f in (cible.rglob("*") if dossier else [cible]) if f.is_file()]
                nouveaux, nom = [], cible.name
                if mode == "renommer":      # même dossier parent, jamais d'écrasement
                    nom = q.get("nom", "")
                    if nom != nom_sur(nom):
                        return refuser(400, "nom_invalide")
                    nouveau = dans_projet(racine, f"{chemin.rstrip('/').rpartition('/')[0]}/{nom}")
                    with depot.ecriture:
                        # samefile : changer seulement la casse sur une clé FAT
                        if os.path.lexists(nouveau) and not (nom.lower() == cible.name.lower() and nouveau.samefile(cible)):
                            return refuser(409, "existe")
                        os.rename(cible, nouveau)
                    ancien, neuf = cible.relative_to(base).as_posix(), nouveau.relative_to(base).as_posix()
                    nouveaux = [neuf + a[len(ancien):] for a in anciens]
                else:
                    with depot.ecriture:
                        shutil.rmtree(cible) if dossier else cible.unlink()
                try:
                    depot.sur_deplace(racine, nouveaux, anciens)
                except Exception as exc:
                    depot.sur_erreur(exc)
                return json_({"nom": nom})
            if mode == "importer":      # le nom reçu est nettoyé ; le dossier doit exister
                cible = dans_projet(racine, chemin.rpartition("/")[0])
                if not cible.is_dir():
                    return refuser(409, "refuse")
                try:
                    dossier, nom = cible, nom_sur(avec_extension(nom_sur(chemin), q.get("ext", "")))
                except ValueError:
                    return refuser(400, "nom_invalide")
                dans_projet(racine, f"{chemin.rpartition('/')[0]}/{nom}")
            elif mode in ("remplacer", "editer") and cible.is_file():
                dossier, nom = cible.parent, cible.name
            else:
                return refuser(409, "refuse")
            if shutil.disk_usage(dossier).free < taille + MARGE_DISQUE:
                self._vider(taille)
                return self._repondre(507)
            fd, temp = tempfile.mkstemp(prefix=".envoi-", suffix=".part", dir=dossier)
            with os.fdopen(fd, "wb") as sortie:
                reste = taille
                while reste:
                    bloc = self.rfile.read(min(BLOC, reste))
                    if not bloc:
                        raise ConnectionError("envoi interrompu")
                    sortie.write(bloc)
                    reste -= len(bloc)
            taille = 0      # corps lu : un refus n'a plus rien à vider
            with depot.ecriture:
                if mode == "editer":
                    ancien = cible.read_bytes()
                    if empreinte(ancien) != q.get("empreinte"):
                        return refuser(409, "conflit")
                    try:
                        ancien_texte, codec, bom = decoder(ancien)
                    except ValueError:
                        return refuser(415, "non_texte")
                    texte = Path(temp).read_bytes().decode("utf-8").replace("\r\n", "\n")
                    if "\r\n" in ancien_texte:      # le navigateur rend des fins de ligne Unix
                        texte = texte.replace("\n", "\r\n")
                    try:
                        donnees = bom + texte.encode(codec)
                    except UnicodeEncodeError:
                        return refuser(422, "encodage")
                    if cible.suffix == ".py":
                        try:
                            compile(donnees if codec == "utf-8" else texte, nom, "exec")
                        except (SyntaxError, ValueError) as exc:
                            detail = f" (ligne {exc.lineno})" if getattr(exc, "lineno", None) else ""
                            return self._repondre(422, (depot.textes["fp_python"] + detail).encode())
                    Path(temp).write_bytes(donnees)
                if mode == "importer":
                    cible = _reserver(dossier, nom)
                    os.chmod(temp, 0o644)
                    rendre_au_proprietaire(temp, dossier)
                else:           # droits et propriétaire du fichier remplacé
                    os.chmod(temp, stat.S_IMODE(cible.stat().st_mode))
                    rendre_au_proprietaire(temp, cible)
                nouvelle = empreinte(Path(temp).read_bytes()) if mode == "editer" else ""
                os.replace(temp, cible)
            try:
                depot.sur_modifie(racine, cible.relative_to(racine.resolve()).as_posix())
            except Exception as exc:        # le fichier est écrit : la page doit le savoir
                depot.sur_erreur(exc)
            json_({"nom": cible.name, "empreinte": nouvelle})
        except ValueError:
            refuser(409, "refuse")
        except Exception as exc:
            depot.sur_erreur(exc)
            try:
                self._repondre(500, str(exc).encode())
            except OSError:
                pass
        finally:
            if temp and os.path.exists(temp):
                os.unlink(temp)

    def _apercu(self, taille: int, nom: str):
        """Colore le code d'un fichier du zip de mise à jour, sans rien écrire. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or taille > 1_000_000:
            self._vider(taille)
            return self._repondre(409, depot.textes["fp_refuse"].encode())
        try:
            texte = decoder(self.rfile.read(taille))[0]
        except ValueError:
            return self._repondre(415, depot.textes["fp_non_texte"].encode())
        self._repondre(200, json.dumps({"html": _colorer(texte, nom)}).encode(), "application/json")

    def _creer(self, q: dict):
        """Nouveau projet du type choisi dans le dossier des projets, exposé aussitôt. Jamais en accès public."""
        depot = self.server.depot
        genre, nom = q.get("type") or "dossier", q.get("nom", "")

        def refuser(statut, motif, detail=""):
            self._repondre(statut, (depot.textes["creer_" + motif] + (" : " + detail if detail else "")).encode(errors="replace"))

        if self._restreint() or depot.projets is None:
            return refuser(409, "refuse")
        if genre not in depot.types or not nom or (genre in ("dossier", "django", "agentgy") and nom != nom_sur(nom)):
            return refuser(400, "invalide")
        dans = None
        if genre == "django" and q.get("dans"):
            dans = depot.emplacements().get(q["dans"])
            if dans is None:
                return refuser(400, "invalide")
        try:
            projets = preparer_partage(depot.projets).resolve()
            if depot.createur:
                cible = depot.createur(genre, projets, nom, q.get("uuid", ""), q.get("desc", ""), **({"dans": dans} if dans else {}))
            else:
                cible = projets / nom
                cible.mkdir()
            for chemin in (cible, *cible.rglob("*")):
                rendre_au_proprietaire(chemin, cible if dans else projets)
        except FileExistsError:
            return refuser(409, "existe")
        except ValueError as exc:
            return refuser(400, "uuid_invalide" if type(exc).__name__ == "UuidInvalide" else "invalide")
        except Exception as exc:
            depot.sur_erreur(exc)
            return refuser(500, "echec", str(exc))
        self._exposer(cible)

    def _cloner(self, taille: int):
        """Dépôt d'un autre cloné dans les projets et envoyé sur mon compte. Jamais en accès public."""
        depot = self.server.depot
        if self._restreint() or depot.projets is None or not depot.cloner or taille > 8192:
            self._vider(taille)
            return self._repondre(409, depot.textes["creer_refuse"].encode())
        try:
            demande = json.loads(self.rfile.read(taille) or b"{}")
            projets = preparer_partage(depot.projets).resolve()
            cle, cible, texte = depot.cloner(projets, demande)
            if cible and cle in ("ok", "sans_envoi"):
                cible = Path(cible)
                for chemin in (cible, *cible.rglob("*")):
                    rendre_au_proprietaire(chemin, projets)
                if "projets" in depot.partages:
                    exporter_projet(cible, depot.partages["projets"])
                depot.sur_installe(cible)
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode(errors="replace"))
        self._repondre(200 if cle == "ok" else 409, texte.encode(errors="replace"))

    def _exposer(self, cible: Path):
        """Expose un projet tout juste ajouté et répond à la page."""
        depot = self.server.depot
        expose = False
        try:
            if "projets" in depot.partages:
                exporter_projet(cible, depot.partages["projets"])
                expose = True
        except Exception as exc:
            depot.sur_erreur(exc)
        depot.sur_installe(cible)
        self._repondre(200, json.dumps({"nom": cible.name, "expose": expose}).encode(), "application/json")

    def _installer(self, taille: int, nom: str, impose: bool):
        """Nouveau projet dans le dossier des projets, exposé aussitôt. Jamais en accès public."""
        depot = self.server.depot
        refus = depot.textes["installer_refuse"].encode()
        if self._restreint() or depot.projets is None:
            self._vider(taille)
            return self._repondre(409, refus)
        try:
            projets = preparer_partage(depot.projets)
            if shutil.disk_usage(projets).free < taille + MARGE_DISQUE:
                self._vider(taille)
                return self._repondre(507)
            with tempfile.TemporaryFile(prefix=".envoi-", dir=projets) as recu:
                reste = taille
                while reste:
                    bloc = self.rfile.read(min(BLOC, reste))
                    if not bloc:
                        raise ConnectionError("envoi interrompu")
                    recu.write(bloc)
                    reste -= len(bloc)
                recu.seek(0)
                # nom saisi : gardé ; sinon le dossier qui enveloppe le zip, à défaut le nom du fichier
                cible = installer_projet(recu, projets, nom if impose else "", nom)
        except (zipfile.BadZipFile, ValueError, RuntimeError, NotImplementedError) as exc:
            depot.sur_erreur(exc)
            return self._repondre(400, refus)
        except Exception as exc:
            depot.sur_erreur(exc)
            return self._repondre(500, str(exc).encode())
        self._exposer(cible)

    def _comparer(self, taille: int, nom: str):
        """Dit à la page quels fichiers du zip sont déjà identiques dans le projet : elle ne les envoie pas."""
        depot = self.server.depot
        projet = depot.cibles().get(nom)
        if self._restreint() or not depot.appliquer or projet is None or taille > 10 * 1024 * 1024:
            self._vider(taille)
            return self._repondre(409, depot.textes["maj_refusee"].encode())
        try:
            entrees = [(str(n), int(c), int(t)) for n, c, t in json.loads(self.rfile.read(taille))]
            identiques = fichiers_identiques(projet, entrees)
        except (OSError, ValueError, TypeError) as exc:
            return self._repondre(400, str(exc).encode())
        jeton = secrets.token_hex(16)
        depot.comparaisons[nom] = (jeton, identiques)
        self._repondre(200, json.dumps({"jeton": jeton, "identiques": list(identiques)}).encode(), "application/json")

    def _mettre_a_jour(self, taille: int, nom: str, jeton: str = "", examen: bool = False):
        """Passe le zip filtré par la page au moteur de mise à jour. Jamais en accès public."""
        depot = self.server.depot
        projet = depot.cibles().get(nom)      # seuls les projets exposés peuvent être visés
        if self._restreint() or not (depot.examiner if examen else depot.appliquer) or projet is None or taille > 200 * 1024 * 1024:
            self._vider(taille)
            return self._repondre(409, depot.textes["maj_refusee"].encode())
        try:
            donnees = self.rfile.read(taille)
            if jeton:
                attendu, identiques = (depot.comparaisons.get if examen else depot.comparaisons.pop)(nom, ("", {}))
                if jeton != attendu:
                    raise ValueError("Comparaison périmée, recommencez")
                donnees = completer_zip(donnees, identiques)
            resultat = (depot.examiner if examen else depot.appliquer)(projet, donnees)
            if not examen:      # présélectionné aux prochains chargements, sur tous les appareils
                try:
                    depot.garder_memoire("maj", {"projet": nom})
                except OSError as exc:
                    depot.sur_erreur(exc)
            self._repondre(200, json.dumps(resultat).encode(), "application/json")
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, str(exc).encode())

    def _git(self, taille: int, action: str, nom: str):
        """Commit, push ou fetch + merge du projet exposé choisi sur la page ; renvoie la sortie de git. Jamais en accès public."""
        depot = self.server.depot
        projet = depot.cibles().get(nom)      # même règle que la mise à jour : seuls les projets exposés
        if action in ("maj_examen", "maj_depot"):
            return self._maj_depot(taille, projet, action == "maj_depot")
        if self._restreint() or not depot.git or projet is None or action not in ("commit", "push", "fetch_merge", "creer_depot", "branches", "basculer", "nouvelle_branche", "deploy", "restart", *serveurs_projet.COMMANDES_DJANGO) or taille > 10000:
            self._vider(taille)
            return self._repondre(409, depot.textes["git_refuse"].encode())
        try:
            code, sortie = depot.git(projet, action, self.rfile.read(taille).decode(errors="replace").strip())
            self._repondre({0: 200, HORS_LIGNE: 202}.get(code, 500), sortie.encode(errors="replace"))
        except Exception as exc:
            depot.sur_erreur(exc)
            self._repondre(500, str(exc).encode())

    def _maj_depot(self, taille: int, projet, appliquer: bool):
        """Analyse ou applique la mise à jour d'un projet exposé depuis un dépôt Git (maj_depot.py). Jamais en accès public."""
        depot = self.server.depot

        def repondre(statut, donnees):
            self._repondre(statut, json.dumps(donnees).encode(errors="replace"), "application/json")

        if self._restreint() or not depot.git or projet is None or taille > MEMOIRE_MAJ:
            self._vider(taille)
            return repondre(409, {"texte": depot.textes["git_refuse"]})
        brut = self.rfile.read(taille)
        if not depot.maj_verrou.acquire(blocking=False):
            return repondre(409, {"texte": depot.textes["majg_occupe"]})
        try:
            try:
                from ..maj_depot import executer
            except ImportError:      # importé hors du paquet (tests)
                from maj_depot import executer
            resultat = executer(projet, json.loads(brut or b"{}"), appliquer)
            if appliquer:
                try:
                    depot.sur_deplace(projet, resultat["nouveaux"] + resultat["modifies"], resultat["supprimes"])
                except Exception as exc:
                    depot.sur_erreur(exc)
            repondre(200, resultat)
        except ValueError:
            repondre(422, {"texte": depot.textes["majg_url_vide"]})
        except Exception as exc:
            if hors_ligne(exc):
                repondre(202, {"texte": depot.textes["hors_ligne"]})
            else:
                depot.sur_erreur(exc)
                repondre(500, {"texte": str(exc)})
        finally:
            depot.maj_verrou.release()
