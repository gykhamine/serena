"""canal — exécute un script Python d'un projet et rend ses fichiers par le « canal de retour » du serveur de fichiers.

Protocole : le script reçoit SERENA_CANAL (dossier de retour de CETTE exécution) et SERENA_PROJET (racine du projet) ;
tout fichier posé dans SERENA_CANAL est proposé au téléchargement.
SERENA_API_URL et SERENA_API_TOKEN donnent l'API interne (plugin_api_server.acces_interne). Aucun bac à sable : le script a les droits de Serena.
Tests : tests/test_canal.py"""
from __future__ import annotations

import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

# La fonction à copier dans un script (ou à donner à une IA) : autonome, rien à importer de Serena.
FONCTION = '''def envoyer_au_canal(source, nom=None):
    """Place un fichier (ou un dossier, compressé en ZIP) sur le canal de retour de Serena."""
    import os, shutil
    canal = os.environ.get("SERENA_CANAL") or os.path.abspath("canal_serena")
    os.makedirs(canal, exist_ok=True)
    source = os.path.abspath(source)
    nom = os.path.basename(nom or source).lstrip(".")
    temp = os.path.join(canal, "." + nom + ".part")
    if os.path.isdir(source):
        temp = shutil.make_archive(temp, "zip", source)
        nom = nom if nom.endswith(".zip") else nom + ".zip"
    else:
        shutil.copyfile(source, temp)
    cible = os.path.join(canal, nom)
    os.replace(temp, cible)    # apparaît d'un coup, jamais à moitié écrit
    return cible


def api(route, corps=None):
    """API interne de Serena (Control Panel, fichiers, terminal...). Sans corps : GET ; avec un dict : POST."""
    import json, os, urllib.error, urllib.request
    requete = urllib.request.Request(os.environ["SERENA_API_URL"] + route,
                                     None if corps is None else json.dumps(corps).encode(),
                                     {"X-GY-Plugin-Token": os.environ["SERENA_API_TOKEN"], "Content-Type": "application/json"})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(requete) as reponse:
            resultat = json.load(reponse)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(json.load(exc).get("error", str(exc))) from None
    return resultat.get("data")
'''

_PROCESSUS: dict[str, subprocess.Popen] = {}     # au niveau du module : survit à l'arrêt / redémarrage du serveur
_VERROU = threading.Lock()


class Canal:
    def __init__(self, dossier, python=lambda racine: sys.executable, sur_erreur=lambda e: None, env=lambda: {}):
        self.dossier, self.python, self.sur_erreur, self.env = Path(dossier), python, sur_erreur, env

    # Bac de compétences : des scripts rangés une fois, exécutables sur n'importe quel projet (rien n'y est copié).
    @property
    def bac(self) -> Path:
        return self.dossier.with_name("competences")

    def competences(self) -> list[str]:
        return sorted(f.name for f in self.bac.glob("*.py") if f.is_file()) if self.bac.is_dir() else []

    def competence(self, nom: str) -> Path:
        chemin = self.bac / nom
        if nom != os.path.basename(nom) or nom.startswith(".") or chemin.suffix != ".py" or not chemin.is_file():
            raise ValueError(nom)
        return chemin.resolve()

    def ranger(self, nom: str, donnees: bytes):
        """Ajoute ou remplace une compétence."""
        if nom != os.path.basename(nom) or nom.startswith(".") or not nom.endswith(".py"):
            raise ValueError(nom)
        self.bac.mkdir(parents=True, exist_ok=True)
        (self.bac / nom).write_bytes(donnees)

    def _exec(self, ident: str) -> Path:
        if not ident.replace("-", "").isdigit() or not (self.dossier / ident / "etat.json").is_file():
            raise ValueError(ident)
        return self.dossier / ident

    @staticmethod
    def _ecrire(dossier: Path, etat: dict):
        temp = dossier / "etat.tmp"
        temp.write_text(json.dumps(etat), encoding="utf-8")
        os.replace(temp, dossier / "etat.json")

    def lancer(self, projet: str, racine: Path, script: Path, arguments: str = "") -> str:
        args = shlex.split(arguments)      # ValueError si guillemet non fermé : rien n'est créé
        with _VERROU:
            ident = str(time.time_ns())
            dossier = self.dossier / ident
            (dossier / "fichiers").mkdir(parents=True)
        env = dict(os.environ, SERENA_CANAL=str((dossier / "fichiers").resolve()), SERENA_PROJET=str(racine),
                   PYTHONUNBUFFERED="1", PYTHONPATH=os.pathsep.join(filter(None, [str(racine), os.environ.get("PYTHONPATH")])))
        try:
            env.update(self.env())      # accès à l'API interne ; en cas d'échec le script tourne quand même
        except Exception as exc:
            self.sur_erreur(exc)
        etat = {"id": ident, "projet": projet, "script": (script.relative_to(Path(racine).resolve()).as_posix() if script.is_relative_to(Path(racine).resolve())
                          else "🧰 " + script.name),
                "etat": "cours", "code": None, "debut": time.strftime("%Y-%m-%d %H:%M:%S")}
        self._ecrire(dossier, etat)
        try:
            with open(dossier / "journal.txt", "wb") as journal:
                p = subprocess.Popen([self.python(racine), str(script), *args], cwd=str(racine), env=env, stdin=subprocess.DEVNULL,
                                     stdout=journal, stderr=subprocess.STDOUT, start_new_session=True)
        except Exception:
            shutil.rmtree(dossier, ignore_errors=True)
            raise
        _PROCESSUS[ident] = p

        def attendre():
            code = p.wait()
            try:
                if dossier.is_dir():
                    self._ecrire(dossier, {**etat, "etat": "arrete" if code < 0 else "reussi" if code == 0 else "echec", "code": code})
            except OSError as exc:
                self.sur_erreur(exc)
            finally:
                _PROCESSUS.pop(ident, None)
        threading.Thread(target=attendre, daemon=True).start()
        return ident

    def liste(self, limite: int = 30) -> list[dict]:
        trouves = []
        dossiers = sorted(self.dossier.iterdir(), reverse=True) if self.dossier.is_dir() else []
        for dossier in dossiers[:limite]:
            vivant = dossier.name in _PROCESSUS
            try:
                etat = json.loads((dossier / "etat.json").read_text(encoding="utf-8"))
                with open(dossier / "journal.txt", "rb") as f:
                    etat["journal"] = f.read().decode(errors="replace")
                etat["fichiers"] = sorted((f.name, f.stat().st_size) for f in (dossier / "fichiers").iterdir()
                                          if f.is_file() and not f.is_symlink() and not f.name.startswith("."))
            except (OSError, ValueError):
                continue
            if etat["etat"] == "cours" and not vivant:      # Serena a redémarré pendant l'exécution
                etat["etat"] = "arrete"
            trouves.append(etat)
        return trouves

    def fichier(self, ident: str, nom: str) -> Path:
        chemin = self._exec(ident) / "fichiers" / nom
        if nom != os.path.basename(nom) or nom.startswith(".") or chemin.is_symlink() or not chemin.is_file():
            raise ValueError(nom)
        return chemin

    def arreter(self, ident: str):
        p = _PROCESSUS.get(ident)
        if p and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)     # le script et ce qu'il a lancé
            except ProcessLookupError:
                pass

    def supprimer(self, ident: str):
        dossier = self._exec(ident)
        self.arreter(ident)
        shutil.rmtree(dossier)
