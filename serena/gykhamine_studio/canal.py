"""canal — exécute un script Python d'un projet et rend ses fichiers par le « canal de retour » du serveur de fichiers.

Protocole : le script reçoit SERENA_CANAL (dossier de retour de CETTE exécution) et SERENA_PROJET (racine du projet) ;
tout fichier posé dans SERENA_CANAL est proposé au téléchargement.
SERENA_API_URL et SERENA_API_TOKEN donnent l'API interne (plugin_api_server.acces_interne). Aucun bac à sable : le script a les droits de Serena.
Tests : tests/test_canal.py"""
from __future__ import annotations

import ast
import fnmatch
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

try:
    from . import suivi
except ImportError:      # importé hors du paquet (tests)
    import suivi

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


def envoyer_page(source, titre="page"):
    """Renvoie une page HTML : le serveur de fichiers l'affiche à sa propre adresse (même URL, même port),
    avec un bouton de retour vers Serena.
    source : chemin d'un fichier .html, ou le HTML lui-même. La page doit tenir en un seul fichier (CSS, JS, images intégrés)."""
    import os
    if not str(source).lstrip().startswith("<"):
        with open(source, encoding="utf-8") as f:
            source = f.read()
    canal = os.environ.get("SERENA_CANAL") or os.path.abspath("canal_serena")
    os.makedirs(canal, exist_ok=True)
    nom = "".join(c if c.isalnum() or c in " -_" else "_" for c in titre).strip() or "page"
    cible = os.path.join(canal, nom + ".page.html")
    with open(cible + ".part", "w", encoding="utf-8") as f:
        f.write(str(source))
    os.replace(cible + ".part", cible)
    return cible


def donnees(defaut=None):
    """Ce que la page a envoyé avec serena({serena: "lancer", script, donnees}) ; `defaut` sans données."""
    import json, os
    chemin = os.environ.get("SERENA_DONNEES")
    if not chemin or not os.path.isfile(chemin):
        return defaut
    with open(chemin, encoding="utf-8") as f:
        return json.load(f)


def repondre_page(valeur):
    """Envoie une valeur JSON (dict, liste, texte, nombre) à la page, qui la reçoit dans message.resultat."""
    import json, os
    canal = os.environ.get("SERENA_CANAL") or os.path.abspath("canal_serena")
    os.makedirs(canal, exist_ok=True)
    cible = os.path.join(canal, ".resultat.json")
    with open(cible + ".part", "w", encoding="utf-8") as f:
        json.dump(valeur, f, ensure_ascii=False, allow_nan=False)
    os.replace(cible + ".part", cible)


def parler(texte, voix=""):
    """Serena dit ce texte à voix haute sur l'appareil de la personne qui a lancé le script (voix CrispASR du serveur).
    Aucun fichier à télécharger : la page reçoit le son et le joue."""
    import json, os, time
    canal = os.environ.get("SERENA_CANAL") or os.path.abspath("canal_serena")
    os.makedirs(canal, exist_ok=True)
    nom = str(time.time_ns()) + ".voix.txt"
    temp = os.path.join(canal, "." + nom + ".part")
    with open(temp, "w", encoding="utf-8") as f:
        json.dump({"texte": str(texte), "voix": voix}, f)
    os.replace(temp, os.path.join(canal, nom))


def etape(nom, etat="cours", port=None):
    """Signale une étape sur la carte de la compétence. etat : cours, fait, pause ou echec ; port : port du serveur lancé."""
    import json, os
    if chemin := os.environ.get("SERENA_ETAPES"):
        with open(chemin, "a", encoding="utf-8") as f:
            f.write(json.dumps({"nom": nom, "etat": etat, "port": port}) + "\\n")
    print(f"[{etat}] {nom}", flush=True)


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


class ProjetOuvert:
    """Le dossier de travail ouvert dans Serena (pas forcément SERENA_PROJET). Chemins relatifs à sa racine."""
    def __init__(self, racine):
        from pathlib import Path
        self.racine = Path(racine).resolve()
        self.nom = self.racine.name

    def chemin(self, relatif="."):
        cible = (self.racine / relatif).resolve()
        if not cible.is_relative_to(self.racine):
            raise ValueError(f"Hors du projet : {relatif}")
        return cible

    def lire(self, relatif):
        return api("/files/read", {"path": str(self.chemin(relatif))})["content"]

    def ecrire(self, relatif, texte):
        cible = self.chemin(relatif)
        if not cible.exists():
            api("/files/create", {"path": str(cible)})     # crée aussi les dossiers parents
        api("/files/write", {"path": str(cible), "content": texte})


def projet_ouvert():
    """L'objet projet du dossier de travail ouvert en ce moment."""
    chemin = (api("/project") or {}).get("path")
    if not chemin:
        raise RuntimeError("Aucun projet ouvert dans Serena")
    return ProjetOuvert(chemin)


def demander_appareil(appareil, titre="", **options):
    """Demande à l'appareil de la personne : micro, camera, ecran, localisation, notification, presse_papiers,
    orientation, contacts, fichier ou infos. Rend le chemin du fichier reçu, ou un dict de données ; None si elle ferme."""
    import json
    reponse = input("[appareil] " + json.dumps({"appareil": appareil, "titre": titre, "options": options}))
    if not reponse:
        return None
    r = json.loads(reponse)
    if "erreur" in r:
        raise RuntimeError(r["erreur"])
    if "fichier_donnees" in r:
        with open(r["fichier_donnees"], encoding="utf-8") as f:
            return json.load(f)
    return r["chemin"] if "chemin" in r else r["donnees"]


def flux_appareil(appareil, titre="", **options):
    """Comme demander_appareil, en direct : rend les morceaux l'un après l'autre jusqu'à « Arrêter ».
    micro : fichiers WAV de « secondes » ; camera et ecran : images JPEG toutes les « intervalle » secondes ;
    localisation et orientation : dicts. Le fichier d'un morceau est effacé quand on passe au suivant."""
    import os, uuid
    session = uuid.uuid4().hex
    while True:
        morceau = demander_appareil(appareil, titre, direct=True, session=session, **options)
        if morceau is None:
            return
        try:
            yield morceau
        finally:
            if isinstance(morceau, str):
                dossier = os.path.dirname(morceau)
                if os.path.basename(os.path.dirname(dossier)) == "entrees":     # seulement ce qu'a reçu le canal
                    os.remove(morceau)
                    os.rmdir(dossier)
'''

_PROCESSUS: dict[str, subprocess.Popen] = {}     # au niveau du module : survit à l'arrêt / redémarrage du serveur
_LANCEMENTS: dict = {}      # {identifiant: (projet, racine, script, arguments)} pour « Relancer »
_RELANCES: dict = {}        # {identifiant: fonction} : « Relancer » une cellule du notebook
_VERROU = threading.Lock()


class _Externe:
    """Noyau du notebook, suivi comme un script (pid = chef de sa session) pour la pause et l'arrêt."""
    def __init__(self, pid):
        self.pid, self.stdin = pid, None

    def poll(self):
        return None


# Un projet qui contient le dossier « skill » est une boîte de compétences, nommée « @projet ».
# skill/skill.json (facultatif) : {"scripts": ["outils/*.py"]} ; sans lui, tous les .py du projet.
DOSSIER_SKILL = "skill"
LOGOS = (".png", ".jpg", ".webp")
_IGNORES = {"__pycache__", "node_modules", "venv", "env"}


# Compétence = signature en première ligne (« # nom.py — COMPÉTENCE ») ; à défaut, un script qui se sert de l'API Serena.
_USAGE_API = re.compile(r"""\bSERENA_(API_URL|API_TOKEN|CANAL|PROJET|ETAPES|DEMANDE|DONNEES)\b|^\s*(import serena\b|from serena\b|from commun import)"""
                        r"""|\b(envoyer_au_canal|envoyer_page|projet_ouvert)\s*\(|\bapi\(\s*f?["']/""", re.M)


def _signe(texte: str, nom: str) -> bool:
    lignes = texte.lower().split("\n", 2)
    ligne = lignes[1] if len(lignes) > 1 and lignes[0].startswith("#!") else lignes[0]     # le « #! » reste en tête
    return ligne.startswith("#") and nom.lower() in ligne and ("compétence" in ligne or "skill" in ligne)


def signer(chemin):
    """Ajoute la signature en tête d'un script (sans effet s'il l'a déjà) ; BOM, « #! » et fins de ligne gardés."""
    chemin = Path(chemin)
    if chemin.suffix != ".py" or not chemin.is_file():
        raise ValueError(chemin.name)
    brut = chemin.read_bytes()
    bom = brut[:3] if brut.startswith(b"\xef\xbb\xbf") else b""
    reste = brut[len(bom):]
    if _signe(reste.decode("utf-8", "replace"), chemin.name):
        return
    fin = b"\r\n" if b"\r\n" in reste else b"\n"
    tete = b""
    if reste.startswith(b"#!"):
        tete, _, reste = reste.partition(b"\n")
        tete += b"\n"
    chemin.write_bytes(bom + tete + f"# {chemin.name} — COMPÉTENCE".encode() + fin + reste)


def est_competence(chemin) -> bool:
    chemin = Path(chemin)
    try:
        texte = chemin.read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        return False
    if _signe(texte, chemin.name):
        return True
    if not _USAGE_API.search(texte):
        return False
    try:                # un module d'aide (imports, définitions, constantes) n'est pas une compétence
        corps = ast.parse(texte).body
    except (SyntaxError, ValueError):
        return False
    return any(not isinstance(n, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
               and not (isinstance(n, (ast.Assign, ast.AnnAssign, ast.Expr)) and isinstance(n.value, ast.Constant)) for n in corps)


def scripts_projet(racine, lie: bool = False) -> list[str]:
    """Chemins relatifs des compétences d'un projet ; [] s'il n'a ni dossier « skill » ni rattachement (`lie`)."""
    racine = Path(racine)
    if not (lie or (racine / DOSSIER_SKILL).is_dir()):
        return []
    motifs = None
    try:
        motifs = json.loads((racine / DOSSIER_SKILL / "skill.json").read_text(encoding="utf-8"))["scripts"]
    except FileNotFoundError:
        pass
    except KeyError:
        pass
    except (OSError, ValueError, TypeError):
        return []          # métadonnées illisibles : rien n'est exposé plutôt que tout
    if motifs is not None and not (isinstance(motifs, list) and all(isinstance(m, str) for m in motifs)):
        return []
    trouves, reelle = [], racine.resolve()
    for courant, dossiers, fichiers in os.walk(racine):
        dossiers[:] = [d for d in dossiers if not d.startswith(".") and d not in _IGNORES
                       and not os.path.exists(os.path.join(courant, d, "pyvenv.cfg"))]
        for nom in fichiers:
            chemin = Path(courant) / nom
            relatif = chemin.relative_to(racine).as_posix()
            if (nom.endswith(".py") and not nom.startswith(".") and chemin.resolve().is_relative_to(reelle)
                    and (motifs is None or any(fnmatch.fnmatchcase(relatif, m) for m in motifs))
                    and est_competence(chemin)):
                trouves.append(relatif)
    return sorted(trouves)


# Dans un dossier du conteneur, « .dependances » liste les fichiers copiés pour accompagner des skills : ils ne sont pas
# présentés comme des compétences, et ce dossier est ajouté au chemin des imports.
DEPENDANCES = ".dependances"
MAX_LOT, MAX_LOT_OCTETS = 500, 20_000_000


def _marque(dossier: Path) -> set[str]:
    try:
        liste = json.loads((dossier / DEPENDANCES).read_text(encoding="utf-8"))
        return {x for x in liste if isinstance(x, str)}
    except (OSError, ValueError, TypeError):
        return set()


def _fichiers_de(dossier: Path):
    for courant, dossiers, fichiers in os.walk(dossier):      # liens vers des dossiers non suivis
        dossiers[:] = [d for d in dossiers if not d.startswith(".") and d not in _IGNORES
                       and not os.path.exists(os.path.join(courant, d, "pyvenv.cfg"))]
        yield from (Path(courant) / n for n in fichiers if not n.startswith("."))


def _retirer_vides(dossier: Path):
    """Après un déplacement : supprime les dossiers devenus vides (la liste des accompagnements ne compte pas)."""
    if not dossier.is_dir():
        return
    for courant, _, _ in os.walk(dossier, topdown=False):
        d = Path(courant)
        if [x.name for x in d.iterdir()] == [DEPENDANCES]:
            (d / DEPENDANCES).unlink()
        if not any(d.iterdir()):
            d.rmdir()


def dependances(racine, script: Path) -> list[str]:
    """Modules du projet qu'un script importe, directement ou non (chemins relatifs). Seuls les « import » sont lus :
    un fichier ouvert par son nom ou un import construit à l'exécution reste à cocher à la main."""
    racine = Path(racine).resolve()
    vus, a_lire = {script}, [script]
    while a_lire:
        courant = a_lire.pop()
        try:
            arbre = ast.parse(courant.read_bytes())
        except (OSError, SyntaxError, ValueError):
            continue
        demandes = []      # (dossiers où chercher, parties du module)
        for n in ast.walk(arbre):
            if isinstance(n, ast.Import):
                demandes += [((courant.parent, racine), a.name.split(".")) for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                bases = (courant.parents[n.level - 1],) if n.level else (courant.parent, racine)
                module = n.module.split(".") if n.module else []
                demandes += [(bases, module)] + [(bases, module + [a.name]) for a in n.names if a.name != "*"]
        for bases, parties in demandes:
            for base in bases:
                trouves = []
                for i in range(1, len(parties) + 1):
                    dossier = base.joinpath(*parties[:i])
                    trouves += [c for c in (dossier / "__init__.py", dossier.with_name(dossier.name + ".py")) if c.is_file()]
                if not parties:      # « from . import x » : le paquet lui-même
                    trouves = [c for c in (base / "__init__.py",) if c.is_file()]
                trouves = [c for c in trouves if c.resolve().is_relative_to(racine)
                           and not set(c.relative_to(racine).parts) & _IGNORES]
                if trouves:
                    for c in trouves:
                        if c not in vus:
                            vus.add(c)
                            a_lire.append(c)
                    break
    return sorted(c.relative_to(racine).as_posix() for c in vus - {script})


class Canal:
    def __init__(self, dossier, python=lambda racine: sys.executable, sur_erreur=lambda e: None, env=lambda: {}):
        self.dossier, self.python, self.sur_erreur, self.env = Path(dossier), python, sur_erreur, env
        self.fin = lambda etat, journal: None      # appelé quand un script se termine
        self.projets = lambda: {}      # {nom: racine} des projets exposés (fourni par le serveur de fichiers)

    # Bac de compétences : des scripts rangés une fois, exécutables sur n'importe quel projet (rien n'y est copié).
    @property
    def bac(self) -> Path:
        return self.dossier.with_name("competences")

    # Les noms sont des chemins relatifs au bac (« web/django/lancer.py ») : dossiers et sous-dossiers libres.
    def _dans_bac(self, nom: str) -> Path:
        parties = nom.split("/")
        if nom.startswith("@") or any(not x or x.startswith(".") or "\\" in x or "\0" in x for x in parties):
            raise ValueError(nom)
        chemin = self.bac.joinpath(*parties)
        if not chemin.resolve().is_relative_to(self.bac.resolve()):      # lien symbolique qui sort du bac
            raise ValueError(nom)
        return chemin

    def _contenu(self):
        if not self.bac.is_dir():
            return []
        tous = [(f, f.relative_to(self.bac)) for f in self.bac.rglob("*")]
        return [(f, r.as_posix()) for f, r in tous if not any(x.startswith(".") for x in r.parts)]

    def competences(self) -> list[str]:
        return sorted(r for f, r in self._contenu() if f.suffix == ".py" and f.is_file() and not self._accompagne(f))

    def _paquets(self, chemin: Path):
        """Dossiers du conteneur, au-dessus de `chemin`, qui ont une liste de dépendances."""
        for dossier in chemin.parents:
            if not dossier.is_relative_to(self.bac):
                return
            if (dossier / DEPENDANCES).is_file():
                yield dossier

    def _accompagne(self, chemin: Path) -> bool:
        return any(chemin.relative_to(d).as_posix() in _marque(d) for d in self._paquets(chemin))

    def dossiers_bac(self) -> list[str]:
        return sorted(r for f, r in self._contenu() if f.is_dir() and not f.is_symlink())

    # Projets rattachés aux boîtes à outils : seul leur chemin est gardé (rien n'est copié, les mises à jour sont
    # immédiates), et la boîte reste quand on change de projet.
    def lies(self) -> dict[str, Path]:
        try:
            liste = json.loads((self.bac / ".projets.json").read_text(encoding="utf-8"))
            return {n: Path(r) for n, r in liste.items() if os.path.isdir(r)}
        except (OSError, ValueError, TypeError, AttributeError):
            return {}

    def _ecrire_lies(self, liste: dict):
        self.bac.mkdir(parents=True, exist_ok=True)
        (self.bac / ".projets.json").write_text(json.dumps({n: str(r) for n, r in liste.items()}, ensure_ascii=False), encoding="utf-8")

    def lier(self, nom: str, racine):
        self._ecrire_lies({**self.lies(), nom: Path(racine).resolve()})
        self.choisir_boite("@" + nom)

    def delier(self, nom: str):
        liste = self.lies()
        if liste.pop(nom.removeprefix("@"), None) is None:
            raise ValueError(nom)
        self._ecrire_lies(liste)

    def projets_boites(self) -> dict:
        """Projets vus comme boîtes : ceux exposés qui ont un dossier « skill », et les rattachés."""
        return {**{n: r for n, r in self.projets().items() if (Path(r) / DOSSIER_SKILL).is_dir()}, **self.lies()}

    def scripts_boite(self, nom: str) -> list[str]:
        racine = self.projets_boites().get(nom)
        return [] if racine is None else scripts_projet(racine, nom in self.lies())

    # Boîtes : chaque dossier à la racine du bac. Une seule est chargée à la fois ; "" = les scripts posés à la racine.
    def boites(self) -> list[str]:
        rangees = sorted(f.name for f in self.bac.iterdir() if f.is_dir() and not f.is_symlink() and not f.name.startswith((".", "@"))) if self.bac.is_dir() else []
        return rangees + sorted("@" + n for n in self.projets_boites())

    def boite(self) -> str:
        try:
            nom = (self.bac / ".boite").read_text(encoding="utf-8")
        except OSError:
            return ""
        return nom if nom in self.boites() else ""

    def choisir_boite(self, nom: str):
        if nom and nom not in self.boites():
            raise ValueError(nom)
        self.bac.mkdir(parents=True, exist_ok=True)
        (self.bac / ".boite").write_text(nom, encoding="utf-8")

    def comptes(self) -> dict:
        """Nombre de compétences de chaque boîte, sans la charger."""
        tous = self.competences()
        return {b: len(self.scripts_boite(b[1:])) if b.startswith("@")
                else sum(r.startswith(b + "/") for r in tous) for b in self.boites()}

    def chargees(self) -> list[str]:
        """Compétences de la boîte chargée : les autres boîtes ne sont pas parcourues."""
        boite = self.boite()
        if boite.startswith("@"):
            return [f"{boite}/{r}" for r in self.scripts_boite(boite[1:])]
        dossier = self.bac / boite
        if not dossier.is_dir():
            return []
        fichiers = dossier.rglob("*.py") if boite else dossier.glob("*.py")
        return sorted(f.relative_to(self.bac).as_posix() for f in fichiers
                      if f.is_file() and not any(x.startswith(".") for x in f.relative_to(self.bac).parts)
                      and not self._accompagne(f))

    def competence(self, nom: str) -> Path:
        if nom.startswith("@"):
            projet, _, relatif = nom[1:].partition("/")
            racine = self.projets_boites().get(projet)
            if racine is None or relatif not in self.scripts_boite(projet):
                raise ValueError(nom)
            return (Path(racine) / relatif).resolve()
        chemin = self._dans_bac(nom)
        if chemin.suffix != ".py" or not chemin.is_file():
            raise ValueError(nom)
        return chemin.resolve()

    def ranger(self, nom: str, donnees: bytes):
        """Ajoute ou remplace une compétence."""
        chemin = self._dans_bac(nom)
        if chemin.suffix != ".py" or "/" not in nom:      # jamais de fichier à la racine
            raise ValueError(nom)
        chemin.parent.mkdir(parents=True, exist_ok=True)
        chemin.write_bytes(donnees)

    def prendre(self, racine, chemins: list[str], dossier: str = "", nom: str = "", deps: bool = True,
                garder: bool = True, skills_dossiers=(), remplacer: bool = False, permis=lambda relatif: True, deplacer: bool = False) -> dict:
        """Copie des fichiers et dossiers d'un projet dans le conteneur, au dossier choisi (créé au besoin).

        Un .py coché devient un skill ; le contenu d'un dossier coché et les modules importés (`deps`) l'accompagnent,
        sauf les dossiers de `skills_dossiers`. `garder` : l'arborescence du projet est conservée. `nom` renomme un
        fichier seul. Tout est vérifié avant d'écrire : FileExistsError liste ce qui serait remplacé.
        {"skills": [...], "accompagnement": [...]} en chemins relatifs au conteneur."""
        racine = Path(racine).resolve()
        dossier = dossier.strip().strip("/")
        base = self._dans_bac(dossier) if dossier else self.bac
        choisis = []
        for c in chemins:
            c = c.strip("/")
            source = (racine / c).resolve()
            if not c or source != racine / c or not permis(c) or not source.exists():
                raise ValueError(c)
            choisis.append((c, source))
        if not choisis:
            raise ValueError("vide")
        lot = {}      # {destination relative à `base`: (source, est un skill)}

        def ajouter(source: Path, cible: str, skill: bool):
            ancien = lot.get(cible)
            if ancien and ancien[0] != source:
                raise ValueError(cible)      # deux sources pour un même fichier
            lot[cible] = (source, skill or bool(ancien and ancien[1]))
            if len(lot) > MAX_LOT:
                raise ValueError("trop de fichiers")

        nom = nom.strip()
        seul = len(choisis) == 1 and choisis[0][1].is_file()
        if nom and (not seul or "/" in nom or nom.startswith(".")):
            raise ValueError(nom)
        for c, source in choisis:
            if source.is_file():
                modules = dependances(racine, source) if deps and source.suffix == ".py" else []
                modules = [m for m in modules if permis(m)]
                if garder and (len(choisis) > 1 or modules):
                    cible = c
                else:
                    cible = source.name
                if nom:
                    cible = "/".join(filter(None, [cible.rpartition("/")[0], nom if nom.endswith(source.suffix) else nom + source.suffix]))
                ajouter(source, cible, source.suffix == ".py")
                for m in modules:
                    # sans l'arborescence, seuls les modules voisins ou plus bas gardent leur place
                    relatif = m if garder else Path(os.path.relpath(racine / m, source.parent)).as_posix()
                    if relatif.startswith(".."):
                        raise ValueError(m)
                    ajouter(racine / m, relatif, False)
            else:
                prefixe = c if garder else source.name
                for fichier in _fichiers_de(source):
                    relatif = fichier.relative_to(racine).as_posix()
                    if fichier.is_file() and fichier.resolve().is_relative_to(racine) and permis(relatif):
                        ajouter(fichier, f"{prefixe}/{fichier.relative_to(source).as_posix()}",
                                c in skills_dossiers and fichier.suffix == ".py" and fichier.name != "__init__.py")
        if not lot:
            raise ValueError("vide")
        # fiches des skills : dans skill/ (boîte de projet), sinon à côté du script
        for cible, (source, skill) in list(lot.items()):
            if not skill:
                continue
            for ext in (*LOGOS, ".txt"):
                for annexe in (racine / DOSSIER_SKILL / source.relative_to(racine).with_suffix(ext), source.with_suffix(ext)):
                    if annexe.is_file() and annexe.resolve().is_relative_to(racine):
                        ajouter(annexe, Path(cible).with_suffix(ext).as_posix(), False)
                        break
        if sum(s.stat().st_size for s, _ in lot.values()) > MAX_LOT_OCTETS:
            raise ValueError("trop gros")
        prefixe = dossier + "/" if dossier else ""
        cibles = {c: self._dans_bac(prefixe + c) for c in lot}
        if any(p.parent == self.bac for p in cibles.values()):      # jamais de fichier à la racine
            raise ValueError("racine")
        differents = sorted(prefixe + c for c, p in cibles.items()
                            if os.path.lexists(p) and not (p.is_file() and p.read_bytes() == lot[c][0].read_bytes()))
        if any(p.is_dir() or any(x.is_file() for x in p.parents if x.is_relative_to(self.bac)) for p in cibles.values()):
            raise ValueError("dossier et fichier de même nom")
        if differents and not remplacer:
            raise FileExistsError("\n".join(differents[:20]))
        deja = {c for c, p in cibles.items() if p.is_file() and not self._accompagne(p)}      # skills en place : pas masqués
        for c, (source, _) in lot.items():
            cibles[c].parent.mkdir(parents=True, exist_ok=True)
            cibles[c].write_bytes(source.read_bytes())
        for c, (source, skill) in lot.items():
            if skill:      # jamais la fiche de l'ancien script
                for ext in (*LOGOS, ".txt"):
                    fiche = Path(c).with_suffix(ext).as_posix()
                    if fiche not in lot:
                        cibles[c].with_suffix(ext).unlink(missing_ok=True)
        skills = {c for c, (_, skill) in lot.items() if skill}
        caches = {c for c, (s, skill) in lot.items() if not skill and s.suffix == ".py" and c not in deja}
        base.mkdir(parents=True, exist_ok=True)
        marque = (_marque(base) - skills) | caches
        if marque or len(lot) > 1:
            (base / DEPENDANCES).write_text(json.dumps(sorted(marque)), encoding="utf-8")
        # un skill recopié là où une liste au-dessus le masquait redevient visible
        for c in skills:
            for d in self._paquets(cibles[c]):
                liste, relatif = _marque(d), cibles[c].relative_to(d).as_posix()
                if relatif in liste:
                    (d / DEPENDANCES).write_text(json.dumps(sorted(liste - {relatif})), encoding="utf-8")
        if deplacer:
            self._apres_deplacement(racine, choisis, lot)
        return {"skills": sorted(prefixe + c for c in skills), "accompagnement": sorted(prefixe + c for c in set(lot) - skills)}

    def _apres_deplacement(self, racine: Path, choisis: list, lot: dict):
        """Retire les originaux de ce qui a été coché (et la fiche des scripts retirés). Les modules importés
        qui n'étaient pas cochés restent : le reste du projet peut s'en servir."""
        sources = {s for s, _ in lot.values()}
        partis = {s for s in sources if any(s == src or (src.is_dir() and s.is_relative_to(src)) for _, src in choisis)}
        for s in list(partis):
            if s.suffix == ".py":
                for ext in (*LOGOS, ".txt"):
                    partis |= sources & {s.with_suffix(ext), racine / DOSSIER_SKILL / s.relative_to(racine).with_suffix(ext)}
        for s in partis:
            s.unlink(missing_ok=True)
        for _, source in choisis:
            _retirer_vides(source)

    def sortir(self, nom: str, racine, dossier: str = "", deplacer: bool = False, remplacer: bool = False,
               permis=lambda relatif: True) -> list[str]:
        """Copie ou déplace une compétence (avec sa fiche et les modules qu'elle importe) ou un dossier du conteneur
        dans un dossier d'un projet. Une compétence de projet (« @… ») est seulement copiée. Rien n'est remplacé sans
        accord (FileExistsError). Rend les chemins écrits, relatifs au projet."""
        racine = Path(racine).resolve()
        du_projet = nom.startswith("@")
        if du_projet and deplacer:
            raise ValueError(nom)
        source = self.competence(nom) if du_projet else self._dans_bac(nom).resolve()
        if not source.exists() or source == self.bac.resolve():
            raise ValueError(nom)
        lot, partis = {}, []      # {destination : fichier} ; originaux à retirer si déplacement
        if source.is_dir():
            for f in _fichiers_de(source):
                if not f.is_symlink():
                    lot[f"{source.name}/{f.relative_to(source).as_posix()}"] = f
                    partis.append(f)
        else:
            lot[source.name] = source
            partis.append(source)
            if source.suffix == ".py":
                for ext in (*LOGOS, ".txt"):
                    annexe = self._annexe(nom, ext)
                    if annexe.is_file():
                        lot[source.stem + ext] = annexe
                        partis.append(annexe)
                base = Path(self.projets_boites()[nom[1:].partition("/")[0]]).resolve() if du_projet else self.bac.resolve()
                for module in dependances(base, source):
                    relatif = Path(os.path.relpath(base / module, source.parent)).as_posix()
                    if not relatif.startswith(".."):
                        lot.setdefault(relatif, base / module)
        if not lot or len(lot) > MAX_LOT or sum(f.stat().st_size for f in lot.values()) > MAX_LOT_OCTETS:
            raise ValueError("vide ou trop gros")
        prefixe = dossier.strip().strip("/")
        cibles = {}
        for relatif, fichier in lot.items():
            c = f"{prefixe}/{relatif}" if prefixe else relatif
            cible = racine / c
            if not permis(c) or not cible.resolve().is_relative_to(racine):
                raise ValueError(c)
            cibles[c] = (cible, fichier)
        if any(p.is_dir() or any(x.is_file() for x in p.parents if x.is_relative_to(racine)) for p, _ in cibles.values()):
            raise ValueError("dossier et fichier de même nom")
        differents = sorted(c for c, (p, f) in cibles.items() if os.path.lexists(p) and not (p.is_file() and p.read_bytes() == f.read_bytes()))
        if differents and not remplacer:
            raise FileExistsError("\n".join(differents[:20]))
        for cible, fichier in cibles.values():
            if cible.resolve() != fichier.resolve():
                cible.parent.mkdir(parents=True, exist_ok=True)
                cible.write_bytes(fichier.read_bytes())
        if deplacer:
            ecrits = {p.resolve() for p, _ in cibles.values()}
            for fichier in partis:
                if fichier.resolve() not in ecrits:
                    fichier.unlink(missing_ok=True)
            _retirer_vides(source)
        return sorted(cibles)

    # Fiche d'une compétence : logo et texte « info », à côté du script (bac) ou dans skill/ (projet).
    def _annexe(self, nom: str, ext: str) -> Path:
        script = self.competence(nom)
        if nom.startswith("@"):
            projet, _, relatif = nom[1:].partition("/")
            racine = Path(self.projets_boites()[projet]).resolve()
            script = racine / DOSSIER_SKILL / relatif
        else:
            racine = self.bac.resolve()
        chemin = script.parent / (script.stem + ext)
        if not chemin.resolve().is_relative_to(racine):     # lien symbolique qui sort
            raise ValueError(nom)
        return chemin

    def fiche(self, nom: str) -> dict:
        logo = next((c for e in LOGOS if (c := self._annexe(nom, e)).is_file()), None)
        try:
            info = self._annexe(nom, ".txt").read_text(encoding="utf-8", errors="replace")[:20_000]
        except OSError:
            info = ""
        return {"logo": logo, "info": info}

    def definir_fiche(self, nom: str, genre: str, donnees: bytes):
        """genre : « logo » ou « info » ; sans données, l'élément est retiré."""
        ext = ".txt"
        if genre == "logo" and donnees:
            ext = (".png" if donnees.startswith(b"\x89PNG") else ".jpg" if donnees.startswith(b"\xff\xd8\xff")
                   else ".webp" if donnees[:4] == b"RIFF" and donnees[8:12] == b"WEBP" else "")
            if not ext:
                raise ValueError("image")
        elif genre not in ("logo", "info"):
            raise ValueError(genre)
        for ancien in (LOGOS if genre == "logo" else (".txt",)):
            self._annexe(nom, ancien).unlink(missing_ok=True)
        if donnees:
            cible = self._annexe(nom, ext)
            cible.parent.mkdir(parents=True, exist_ok=True)
            cible.write_bytes(donnees)

    def creer_dossier(self, nom: str):
        self._dans_bac(nom).mkdir(parents=True, exist_ok=True)

    def deplacer(self, nom: str, vers: str):
        """Déplace ou renomme une compétence ou un dossier. Rien n'est jamais écrasé."""
        source, cible = self._dans_bac(nom), self._dans_bac(vers)
        if (not source.exists() or cible.exists() or cible.is_relative_to(source) or not cible.parent.is_dir()
                or (source.is_file() and (cible.suffix != ".py" or "/" not in vers))):
            raise ValueError(vers)
        script = source.is_file()
        os.rename(source, cible)
        if script:                  # la fiche suit son script
            for ext in (*LOGOS, ".txt"):
                annexe = source.parent / (source.stem + ext)
                if annexe.is_file():
                    os.replace(annexe, cible.parent / (cible.stem + ext))

    def retirer(self, nom: str):
        """Retire une compétence, ou un dossier vide."""
        chemin = self._dans_bac(nom)
        if chemin.is_dir() and not any(chemin.iterdir()):
            chemin.rmdir()
        elif (chemin.is_dir() and not chemin.is_symlink() and any(chemin.rglob(DEPENDANCES))
              and not any(c == nom or c.startswith(nom + "/") for c in self.competences())):
            shutil.rmtree(chemin)      # il ne reste que l'accompagnement de skills déjà retirés
        elif chemin.is_file():
            chemin.unlink()
            for ext in (*LOGOS, ".txt"):
                (chemin.parent / (chemin.stem + ext)).unlink(missing_ok=True)
        else:
            raise ValueError(nom)

    def _exec(self, ident: str) -> Path:
        if not ident.replace("-", "").isdigit() or not (self.dossier / ident / "etat.json").is_file():
            raise ValueError(ident)
        return self.dossier / ident

    @staticmethod
    def _ecrire(dossier: Path, etat: dict):
        temp = dossier / "etat.tmp"
        temp.write_text(json.dumps(etat), encoding="utf-8")
        os.replace(temp, dossier / "etat.json")

    def lancer(self, projet: str, racine: Path, script: Path, arguments: str = "", donnees: bytes | None = None) -> str:
        args = shlex.split(arguments)      # ValueError si guillemet non fermé : rien n'est créé
        with _VERROU:
            ident = str(time.time_ns())
            dossier = self.dossier / ident
            (dossier / "fichiers").mkdir(parents=True)
        # La boîte d'où vient le script, s'il est une compétence d'un projet : (nom, racine, chemin relatif).
        origine = next(((n, Path(r).resolve(), script.relative_to(Path(r).resolve()).as_posix()) for n, r in self.projets_boites().items()
                        if script.is_relative_to(Path(r).resolve()) and script.relative_to(Path(r).resolve()).as_posix() in self.scripts_boite(n)), None)
        paquets = [str(d) for d in self._paquets(script)] if script.is_relative_to(self.bac.resolve()) else []
        env = dict(os.environ, SERENA_CANAL=str((dossier / "fichiers").resolve()), SERENA_PROJET=str(racine),
                   SERENA_ETAPES=str((dossier / "etapes.jsonl").resolve()),
                   SERENA_DEMANDE=str((dossier / "demande.json").resolve()), PYTHONIOENCODING="utf-8",
                   PYTHONUNBUFFERED="1", PYTHONPATH=os.pathsep.join(filter(None, [str(Path(__file__).resolve().parent / "pont_saisie"), str(Path(__file__).resolve().parent / "pont"), *paquets, str(racine), origine and str(origine[1]), os.environ.get("PYTHONPATH")])))
        env.pop("SERENA_DONNEES", None)
        if donnees is not None:      # envoyées par la page : un fichier, sans limite de ligne de commande
            (dossier / "donnees.json").write_bytes(donnees)
            env["SERENA_DONNEES"] = str((dossier / "donnees.json").resolve())
        try:
            env.update(self.env())      # accès à l'API interne ; en cas d'échec le script tourne quand même
        except Exception as exc:
            self.sur_erreur(exc)
        etat = {"id": ident, "projet": projet, "boite": origine[0] if origine else None, "script": (script.relative_to(Path(racine).resolve()).as_posix() if script.is_relative_to(Path(racine).resolve())
                          else f"🧰 @{origine[0]}/{origine[2]}" if origine else "🧰 " + (script.relative_to(self.bac.resolve()).as_posix() if script.is_relative_to(self.bac.resolve()) else script.name)),
                "etat": "cours", "code": None, "skill": bool(origine) or script.is_relative_to(self.bac.resolve()) or script.name in {os.path.basename(n) for n in self.competences()}, "debut": time.strftime("%Y-%m-%d %H:%M:%S")}
        self._ecrire(dossier, etat)
        try:
            with open(dossier / "journal.txt", "wb") as journal:
                p = subprocess.Popen([self.python(racine), str(script), *args], cwd=str(racine), env=env, stdin=subprocess.PIPE,
                                     stdout=journal, stderr=subprocess.STDOUT, start_new_session=True)
        except Exception:
            shutil.rmtree(dossier, ignore_errors=True)
            raise
        _PROCESSUS[ident] = p
        _LANCEMENTS[ident] = (projet, Path(racine), script, arguments)      # en mémoire seulement : les arguments peuvent être secrets

        def attendre():
            code = p.wait()
            try:
                if dossier.is_dir():
                    final = {**etat, "etat": "arrete" if code < 0 else "reussi" if code == 0 else "echec", "code": code}
                    self._ecrire(dossier, final)
                    self.fin(final, (dossier / "journal.txt").read_bytes()[-600:].decode(errors="replace"))
            except OSError as exc:
                self.sur_erreur(exc)
            finally:
                _PROCESSUS.pop(ident, None)
                try:
                    p.stdin.close()
                except OSError:
                    pass
        threading.Thread(target=attendre, daemon=True).start()
        return ident

    def ouvrir_execution(self, dossier: Path, etat: dict, racine, pid, relancer):
        ident = dossier.name
        (dossier / "journal.txt").write_bytes(b"")
        self._ecrire(dossier, etat)
        _PROCESSUS[ident] = _Externe(pid)
        _LANCEMENTS[ident] = (etat["projet"], Path(racine), None, "")
        _RELANCES[ident] = relancer

    def fermer_execution(self, dossier: Path, final: dict, journal: str) -> bool:
        """False : l'exécution a été supprimée pendant qu'elle tournait."""
        _PROCESSUS.pop(dossier.name, None)
        if not dossier.is_dir():
            return False
        (dossier / "journal.txt").write_text(journal, encoding="utf-8", errors="replace")
        self._ecrire(dossier, final)
        try:
            self.fin(final, journal[-600:])
        except Exception as exc:
            self.sur_erreur(exc)
        return True

    def lancement(self, ident: str) -> tuple | None:
        """(projet, racine, script, arguments) d'une exécution lancée depuis le démarrage de Serena."""
        self._exec(ident)
        return _LANCEMENTS.get(ident)

    def relancer(self, ident: str, racine: Path) -> str:
        """Tue l'exécution si elle tourne encore, puis relance le même script avec les mêmes arguments."""
        lancement = self.lancement(ident)
        if lancement is not None and ident in _RELANCES:
            if ident in _PROCESSUS:
                self.arreter(ident)
            _RELANCES[ident]()
            return ident
        if lancement is None or not lancement[2].is_file():
            raise ValueError(ident)
        projet, _, script, arguments = lancement
        envoi = self._exec(ident) / "donnees.json"
        donnees = envoi.read_bytes() if envoi.is_file() else None
        p = _PROCESSUS.get(ident)
        try:
            self.arreter(ident)
        except (ValueError, KeyError, ProcessLookupError):      # déjà terminée
            pass
        if p:
            p.wait(timeout=5)       # ports et fichiers libérés avant de repartir
        return self.lancer(projet, racine, script, arguments, donnees)

    def liste(self, limite: int | None = None) -> list[dict]:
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
            if etat["etat"] == "cours" and not etat.get("notebook"):      # la question d'une cellule : dans le notebook
                try:
                    etat["demande"] = json.loads((dossier / "demande.json").read_text(encoding="utf-8"))
                except (OSError, ValueError):
                    pass
            try:
                etat["resultat"] = json.loads((dossier / "fichiers" / ".resultat.json").read_text(encoding="utf-8"))
            except (OSError, ValueError):
                pass
            etat["relancable"] = dossier.name in _LANCEMENTS
            trouves.append(etat)
        self._suivre(trouves)
        return trouves

    def boutons(self, ident: str) -> tuple[str, str, list[str]] | None:
        """(projet visé, boîte, scripts) que la page rendue par cette exécution peut lancer : uniquement les compétences
        du projet d'où vient son script. None : la page n'a pas de boutons."""
        try:
            etat = json.loads((self._exec(ident) / "etat.json").read_text(encoding="utf-8"))
            boite = etat["boite"]
            scripts = self.scripts_boite(boite)
        except (OSError, ValueError, KeyError, TypeError):
            return None
        return (etat["projet"], boite, scripts) if scripts else None

    def repondre(self, ident: str, numero: str, valeur: str):
        """Envoie la réponse à la question en attente ; ValueError si elle n'est plus d'actualité."""
        fichier = self._exec(ident) / "demande.json"
        with _VERROU:
            p = _PROCESSUS.get(ident)
            try:
                if not p or json.loads(fichier.read_text(encoding="utf-8"))["n"] != numero:
                    raise ValueError(numero)
                fichier.unlink()
                valeur = valeur.replace("\r\n", "\n")
                if "\n" in valeur or valeur.startswith("\0"):      # une seule ligne sur le tube : voir pont_saisie
                    valeur = "\0" + json.dumps(valeur)
                p.stdin.write((valeur + "\n").encode())
                p.stdin.flush()
            except OSError as exc:
                raise ValueError(numero) from exc

    def arbre(self, racine) -> list[str]:
        racine = Path(racine).resolve()
        return sorted(f.relative_to(racine).as_posix() for f in _fichiers_de(racine))[:3000]

    def recevoir(self, nom: str, donnees: bytes) -> str:
        """Garde un fichier envoyé depuis l'appareil et rend son chemin sur le serveur."""
        nom = os.path.basename(nom).lstrip(".")
        if not nom:
            raise ValueError(nom)
        dossier = self.dossier.with_name("entrees") / str(time.time_ns())
        dossier.mkdir(parents=True)
        (dossier / nom).write_bytes(donnees)
        return str((dossier / nom).resolve())

    def _processus(self, idents: list[str]) -> dict[str, list[dict]]:
        return suivi.processus({i: (str((self.dossier / i / "fichiers").resolve()), p.pid if (p := _PROCESSUS.get(i)) else None) for i in idents})

    def _suivre(self, executions: list[dict]):
        """Ajoute aux compétences leurs étapes et ce qu'elles occupent, y compris les serveurs restés actifs après le script."""
        skills = [e for e in executions if e.get("skill")]
        if not skills:
            return
        procs, ecoutes = self._processus([e["id"] for e in skills]), suivi.ports_ecoutes()
        for e in skills:
            etapes = {}
            try:
                lignes = (self.dossier / e["id"] / "etapes.jsonl").read_text(encoding="utf-8").splitlines()
            except OSError:
                lignes = []
            for ligne in lignes:
                try:
                    x = json.loads(ligne)
                    etapes[str(x["nom"])] = {"nom": str(x["nom"]), "etat": str(x["etat"]), "port": x.get("port"),
                                             "ouvert": x.get("port") in ecoutes.values()}
                except (ValueError, KeyError, TypeError):
                    continue
            vivants = procs[e["id"]]
            e["etapes"] = list(etapes.values())
            e["ressources"] = suivi.ressources(e["id"], vivants, ecoutes) if vivants else None
            e["pause"] = bool(vivants) and all(p["pause"] for p in vivants)

    def fichier(self, ident: str, nom: str) -> Path:
        chemin = self._exec(ident) / "fichiers" / nom
        if nom != os.path.basename(nom) or nom.startswith(".") or chemin.is_symlink() or not chemin.is_file():
            raise ValueError(nom)
        return chemin

    def signal(self, ident: str, sig: signal.Signals):
        self._exec(ident)
        suivi.signaler(self._processus([ident])[ident], sig)

    def terminer(self, ident: str):
        self.signal(ident, signal.SIGTERM)

    def pause(self, ident: str):
        self.signal(ident, signal.SIGSTOP)

    def reprendre(self, ident: str):
        self.signal(ident, signal.SIGCONT)

    def arreter(self, ident: str):
        self.signal(ident, signal.SIGKILL)       # y compris les serveurs détachés
        p = _PROCESSUS.get(ident)
        if p and p.pid and p.poll() is None:
            try:
                os.killpg(p.pid, signal.SIGKILL)     # le script et ce qu'il a lancé
            except ProcessLookupError:
                pass

    def supprimer_plusieurs(self, idents: str):
        """`idents` : identifiants séparés par des virgules, ou "*" pour toutes les exécutions."""
        if idents == "*":
            idents = [d.name for d in self.dossier.iterdir() if d.is_dir()] if self.dossier.is_dir() else []
        else:
            idents = idents.split(",")
        for ident in idents:
            try:
                self.supprimer(ident)
            except ValueError:      # déjà supprimée (autre appareil) : les autres le sont quand même
                pass

    def supprimer(self, ident: str):
        dossier = self._exec(ident)
        self.arreter(ident)
        shutil.rmtree(dossier)
