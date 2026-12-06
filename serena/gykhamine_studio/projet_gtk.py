"""Interface GTK d'un projet, intégrée à la fenêtre principale — projet_gtk.py

Un projet (ex. interface d'une voiture) peut avoir sa propre interface GTK : un fichier .py (le « point d'entrée »)
qui définit une classe Gtk.Window (même contrat que les plugins, widgets/plugin_loader.py). GTK ne peut pas
afficher la fenêtre d'un autre processus dans la nôtre : le point d'entrée est donc seulement IMPORTÉ et sa fenêtre
est construite dans le stack principal (page routée comme tout dialogue), avec sa propre boucle d'événements GTK
inchangée (celle de gscode : jamais de seconde boucle).

Deux façons de la lancer : INTÉGRÉE (import, ci-dessus) ou À PART (`commande_separee` : le point d'entrée est exécuté
comme un programme normal, dans son propre processus, comme depuis un terminal — un plantage du projet n'arrête pas gscode).

Réglage PERMANENT, par projet, dans `<projet>/.gscode_gtk.json` :
    {"entree": "interface/main.py", "auto": true, "plein_ecran": true}
    entree       chemin relatif au projet (jamais hors du projet) ; vide = aucune interface GTK
    auto         lancée automatiquement à l'ouverture du projet
    plein_ecran  affichée en plein écran (comme le navigateur : en-tête et barre de statut masqués)

Ce module est de la logique pure (aucune importation GTK au chargement) : voir tests/test_projet_gtk.py.
"""
from __future__ import annotations

import ast
import inspect
import json
import os
import sys
from pathlib import Path

from .erreurs import signaler_erreur

_PAQUET = Path(__file__).resolve().parent   # dossier du code de gscode lui-même
FICHIER = ".gscode_gtk.json"
_DEFAUT = {"entree": "", "auto": False, "plein_ecran": True}
_IGNORES = {".git", "__pycache__", "venv", ".venv", "env", "node_modules", "tests", "test", "migrations", "build", "dist"}
_BASES_FENETRE = {"Window", "ApplicationWindow", "Dialog", "Gtk.Window", "Gtk.ApplicationWindow", "Gtk.Dialog",
                  "Adw.Window", "Adw.ApplicationWindow"}


def lire(racine) -> dict:
    """Réglage du projet (valeurs par défaut si absent ou illisible : le fichier cassé n'empêche jamais d'ouvrir le projet)."""
    conf = dict(_DEFAUT)
    try:
        brut = json.loads((Path(racine) / FICHIER).read_text(encoding="utf-8"))
        if isinstance(brut, dict):
            conf["entree"] = str(brut.get("entree") or "").strip()
            conf["auto"] = bool(brut.get("auto", False))
            conf["plein_ecran"] = bool(brut.get("plein_ecran", True))
    except FileNotFoundError:
        pass
    except Exception:
        signaler_erreur()
    return conf


def contient_gscode(racine) -> bool:
    """Vrai si le dossier est celui de gscode, en contient le code, ou est une copie de gscode (gscode ouvert comme projet). L'intégrer à sa propre
    fenêtre est interdit : second jeu de modules et d'application dans le même processus, et `oublier` viderait les
    modules de gscode en cours d'exécution. Le lancement à part reste possible."""
    base = Path(racine).resolve()
    if base == _PAQUET or base in _PAQUET.parents:
        return True
    # Une COPIE de gscode ailleurs sur le disque (autre version, autre dossier) est reconnue à ses fichiers, pas à son chemin :
    # à la racine du projet ou dans l'un de ses sous-dossiers directs (le projet peut être le dossier qui contient la copie).
    try:
        return _est_gscode(base) or any(_est_gscode(d) for d in base.iterdir() if d.is_dir() and not d.name.startswith("."))
    except OSError:
        return False


def _est_gscode(dossier) -> bool:
    d = Path(dossier)
    return (d / "projet_gtk.py").is_file() and (d / "app" / "core.py").is_file()


def entree_valide(racine, rel):
    """Chemin absolu du point d'entrée s'il existe ET reste à l'intérieur du projet (sinon None)."""
    rel = str(rel or "").strip()
    if not rel or os.path.isabs(rel):
        return None
    base = Path(racine).resolve()
    chemin = (base / rel).resolve()
    if chemin.suffix != ".py" or not chemin.is_file():
        return None
    try:
        chemin.relative_to(base)
    except ValueError:
        return None
    return chemin


def commande_separee(racine, rel):
    """(argv, dossier) pour exécuter le point d'entrée comme programme normal, ou None s'il est invalide.
    Python du projet (.venv/ puis venv/) s'il existe, sinon celui de gscode ; dossier de départ = racine du projet."""
    chemin = entree_valide(racine, rel)
    if chemin is None:
        return None
    base = Path(racine).resolve()
    python = next((str(p) for p in (base / ".venv" / "bin" / "python", base / "venv" / "bin" / "python") if p.is_file()), sys.executable)
    return [python, str(chemin)], str(base)


def ecrire(racine, entree, auto=False, plein_ecran=True):
    """Enregistre le réglage permanent. Renvoie None si réussi, sinon la clé d'erreur ('entree_invalide' ou 'ecriture')."""
    entree = str(entree or "").strip()
    if entree and entree_valide(racine, entree) is None:
        return "entree_invalide"
    conf = {"entree": entree, "auto": bool(auto), "plein_ecran": bool(plein_ecran)}   # la case reste telle que choisie ; le lancement exige de toute façon un point d'entrée
    cible = Path(racine) / FICHIER
    tmp = cible.with_name(FICHIER + ".tmp")
    try:
        tmp.write_text(json.dumps(conf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        os.replace(tmp, cible)
    except Exception:
        signaler_erreur()
        return "ecriture"
    return None


def _nom_base(noeud) -> str:
    if isinstance(noeud, ast.Name):
        return noeud.id
    if isinstance(noeud, ast.Attribute):
        parent = _nom_base(noeud.value)
        return f"{parent}.{noeud.attr}" if parent else noeud.attr
    return ""


def definit_fenetre(chemin) -> bool:
    """Vrai si le fichier définit une classe fenêtre GTK (Window, ApplicationWindow, Dialog...) ou PLUGIN_DIALOG.
    Analyse `ast` seulement : le fichier n'est jamais exécuté."""
    try:
        arbre = ast.parse(Path(chemin).read_text(encoding="utf-8", errors="replace"))
    except Exception:
        return False
    for n in ast.walk(arbre):
        if isinstance(n, ast.ClassDef) and any(_nom_base(b) in _BASES_FENETRE for b in n.bases):
            return True
        if isinstance(n, ast.Assign) and any(isinstance(c, ast.Name) and c.id == "PLUGIN_DIALOG" for c in n.targets):
            return True
    return False


def detecter(racine, profondeur=3) -> list[str]:
    """Chemins relatifs (triés) des fichiers .py du projet (jusqu'à `profondeur` niveaux de dossiers) qui définissent une fenêtre GTK :
    propositions du dialogue. Dossiers techniques (.git, venv, tests, migrations...) et fichiers privés (_*.py) ignorés."""
    base = Path(racine)
    trouves = []
    for dossier, sous, fichiers in os.walk(base):
        rel = Path(dossier).relative_to(base)
        sous[:] = [d for d in sous if d not in _IGNORES and not d.startswith(".")]
        if len(rel.parts) >= profondeur:
            sous[:] = []
        for f in fichiers:
            if f.endswith(".py") and not f.startswith("_"):
                p = Path(dossier) / f
                if definit_fenetre(p):
                    trouves.append(str(p.relative_to(base)))
    return sorted(trouves)


def arguments(classe, parent=None, journal=None, ouvrir_editeur=None, application=None) -> dict:
    """Seuls les paramètres que le constructeur de la classe accepte (contrat des plugins : parent, log_callback,
    on_open_in_editor, plus `application` pour une Gtk.ApplicationWindow ; une classe sans paramètre reste valide)."""
    voulu = {"parent": parent, "log_callback": journal, "on_open_in_editor": ouvrir_editeur, "application": application}
    try:
        params = inspect.signature(classe.__init__).parameters
    except (TypeError, ValueError):
        return {}
    if any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return voulu
    return {k: v for k, v in voulu.items() if k in params}


def charger(racine, rel):
    """Importe le point d'entrée (sans le lancer). Renvoie (classe, nom affiché, erreur) comme widgets.plugin_loader.load_plugin.
    La racine du projet est ajoutée à sys.path pour que ses propres modules s'importent normalement."""
    chemin = entree_valide(racine, rel)
    if chemin is None:
        return None, None, "entree_invalide"
    if contient_gscode(racine):
        return None, None, "gscode_lui_meme"
    racine_txt = str(Path(racine).resolve())
    if racine_txt not in sys.path:
        sys.path.insert(0, racine_txt)
    from .widgets.plugin_loader import load_plugin  # import tardif : GTK seulement ici
    return load_plugin(chemin)


def oublier(racine) -> None:
    """Projet quitté : sa racine sort de sys.path et ses modules de sys.modules, pour qu'un autre projet qui a un module
    du même nom (utils, config...) ne reçoive jamais celui-ci."""
    if contient_gscode(racine):   # jamais importé (voir `charger`) : rien à oublier ; y toucher viderait des modules de gscode ou de ses dépendances
        return
    base, propre = str(Path(racine).resolve()), str(_PAQUET) + os.sep
    sys.path[:] = [p for p in sys.path if p != base]
    for nom, mod in list(sys.modules.items()):
        fichier = getattr(mod, "__file__", None)
        if fichier:
            f = str(Path(fichier).resolve())
            if f.startswith(base + os.sep) and not f.startswith(propre):   # jamais un module de gscode lui-même
                sys.modules.pop(nom, None)
