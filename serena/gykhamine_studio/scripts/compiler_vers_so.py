#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
compiler_vers_so.py
====================

Script générique et réutilisable pour cacher le code source Python d'un
projet (Django ou autre) au déploiement, en convertissant chaque fichier
.py en bibliothèque partagée compilée (.so sous Linux/macOS, .pyd sous
Windows) via Nuitka.

LE DOSSIER SOURCE D'ORIGINE N'EST JAMAIS MODIFIÉ NI SUPPRIMÉ.
---------------------------------------------------------------
Le script :
  1. COPIE tout le projet (hors .git, venv, caches, etc.) dans un
     dossier de sortie séparé (par défaut : un dossier frère de la
     racine, nommé "<nom_du_projet>_so").
  2. Compile les .py de cette COPIE en .so, puis supprime les .py
     compilés *dans la copie uniquement*.
  3. Le dossier source original reste intact, inchangé, à sa place.

Le dossier de sortie peut être livré tel quel au déploiement : il
contient le projet complet, fonctionnel, avec le code cachéen .so, sauf
les points d'entrée qui restent en .py pour ne rien casser.

PRINCIPE
--------
- Le script explore récursivement sa propre racine (le dossier où il
  se trouve) : il s'adapte à n'importe quelle structure de projet,
  une seule application ou plusieurs.
- Chaque fichier .py "normal" est compilé en module natif (.so) par
  Nuitka (mode --module, un fichier = un module), avec le même nom et
  au même endroit relatif dans la copie, pour que les imports Python
  existants continuent de fonctionner sans aucune modification de code.
- Les points d'entrée importants ne sont PAS compilés et restent en
  .py dans la copie : manage.py, wsgi.py, asgi.py (plus --entry). Un bloc
  `if __name__ == "__main__":` n'est PAS un point d'entrée : aucune détection.
- __init__.py reste en .py par défaut (fichiers généralement vides ou
  très courts, nécessaires à la résolution des paquets ; compilable
  avec --compiler-init mais déconseillé pour rester sûr sur n'importe
  quel projet).
- La synchronisation (copie) ET la compilation sont incrémentales :
  relancer le script ne retraite que ce qui a changé depuis le dernier
  run, pour minimiser la latence.
- La compilation se fait EN PARALLÈLE (plusieurs fichiers à la fois).

DURCISSEMENT CONTRE LE REVERSE ENGINEERING (activé par défaut)
----------------------------------------------------------------
Au-delà de la simple compilation, trois mesures compliquent l'analyse
du binaire livré :
  - LTO activé (--lto=yes) : le code est optimisé/fusionné à la
    liaison, ce qui rend le flot de contrôle moins lisible une fois
    désassemblé (désactivable avec --no-lto, compile plus vite).
  - Docstrings supprimées (--python-flag=no_docstrings) : les
    docstrings contiennent souvent des explications en clair utiles à
    un reverse engineer ; elles ne sont plus incluses dans le binaire
    (désactivable avec --keep-docstrings ; conséquence : help() et
    __doc__ ne renverront plus rien sur ces modules).
  - Symboles de debug retirés (`strip --strip-all` sur chaque .so) :
    supprime les noms de fonctions/symboles encore présents après la
    compilation (désactivable avec --no-strip).
Ces mesures compliquent nettement le reverse engineering mais ne le
rendent pas impossible : un attaquant motivé peut toujours désassembler
le binaire (objdump/Ghidra/IDA), et les chaînes de caractères littérales
du code (messages, noms de champs, URLs...) restent généralement
lisibles en clair dans le binaire, Nuitka ne les chiffrant pas.

PRÉREQUIS (sur la machine qui compile — pas forcément celle qui
déploie, si vous livrez directement le dossier de sortie déjà
compilé) :
    pip install nuitka
    un compilateur C (gcc/clang sous Linux/macOS, ou MSVC/MinGW sous
    Windows).

IMPORTANT : les .so produits sont liés à la version de Python et à
l'OS/architecture utilisés pour compiler (ex: cpython-311-x86_64-linux
-gnu). Compilez donc sur une machine (ou un conteneur) dont la version
de Python et l'architecture correspondent exactement à celles du
serveur de déploiement.

UTILISATION
-----------
    # Simulation : voir ce qui serait fait, sans rien copier/compiler
    python3 compiler_vers_so.py --dry-run

    # Compilation réelle -> produit ../agentgy_so/ (si le projet
    # s'appelle "agentgy"), le dossier "agentgy" d'origine est intact
    python3 compiler_vers_so.py

    # Choisir le dossier de sortie explicitement
    python3 compiler_vers_so.py --output-dir /chemin/vers/livraison

    # Nombre de compilations simultanées
    python3 compiler_vers_so.py --jobs 8

    # Exclure en plus des motifs (migrations Django, par exemple)
    python3 compiler_vers_so.py --exclude "*/migrations/*"

    # Garder aussi les .py dans la copie de sortie (pour vérifier
    # avant de livrer réellement sans le code source)
    python3 compiler_vers_so.py --keep-source

    # Forcer la recompilation complète même si rien n'a changé
    python3 compiler_vers_so.py --force

CACHE DE DÉPLOIEMENT ET MISE À JOUR INCRÉMENTALE (--zip-out)
-------------------------------------------------------------
    # Premier passage : compilation complète, zip livré + cache `.gy_deploy_cache.json` à la racine du projet
    python3 compiler_vers_so.py --output-dir /tmp/sortie --zip-out /livraison/projet_deploy.zip

    # Passages suivants : le zip est rouvert, seuls les fichiers dont la signature a changé sont recompilés, puis le zip est réécrit
    python3 compiler_vers_so.py --output-dir /tmp/sortie2 --zip-out /livraison/projet_deploy.zip

    # Ne mettre à jour que certains fichiers (même inchangés) : les autres sont repris du zip tels quels
    python3 compiler_vers_so.py --output-dir /tmp/sortie3 --zip-out ... --only app/views.py --only app/models.py

    # Partir d'un zip déjà compilé avant l'existence du cache (il fait foi ; le cache est créé automatiquement)
    python3 compiler_vers_so.py --output-dir /tmp/sortie4 --zip-out ... --base-zip /ancien/projet_deploy.zip --only app/views.py

    # Ce qui a changé depuis le dernier déploiement (JSON, rien n'est écrit)
    python3 compiler_vers_so.py --etat-json
Cas gérés : fichier modifié / ajouté / supprimé / renommé, `touch` sans changement de contenu (ignoré : signature par contenu),
fichier devenu (ou ayant cessé d'être) un point d'entrée, compilation échouée (retentée au passage suivant), zip absent ou modifié
(compilation complète), réglages ou version de Python changés (compilation complète), cache illisible (compilation complète),
zip fait depuis le dossier du projet (préfixe retiré), droits d'exécution conservés. Avec GY_EVT=1, les messages nouveaux sont émis
sous forme « @@GY code<TAB>args » pour être traduits par l'interface (widgets/deploy_compile_dialog.py).

Les .so/.pyd déjà présents dans le projet (projet déjà compilé, bibliothèque native) sont copiés tels quels et livrés dans le zip,
avec ceux compilés ; seul le .so compilé d'un .py disparu du projet est retiré. Avec un zip de base, le projet fait foi : un .so du zip
dont le .py a disparu du projet est retiré, un .py modifié ou nouveau remplace son ancien .so par le nouveau (le zip ne garde jamais de .py).

Le script ne touche à AUCUN fichier non-.py autrement qu'en le
copiant tel quel dans le dossier de sortie (templates, static,
migrations non-py, données, etc. sont copiés à l'identique).
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import importlib.util
import json
import os
import platform
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

SCRIPT_PATH = Path(__file__).resolve()
SCRIPT_NAME = SCRIPT_PATH.name

# Dossiers jamais copiés/explorés (environnements virtuels, VCS, caches...)
DOSSIERS_IGNORES = {
    ".git", ".hg", ".svn", "__pycache__", ".mypy_cache", ".pytest_cache",
    ".tox", ".idea", ".vscode", "node_modules", "venv", ".venv", "env",
    "ENV", "dist", "build", ".eggs",
}

# Points d'entrée connus qu'on ne compile jamais, pour ne rien casser
# (fichiers que le serveur/l'OS appelle ou importe par chemin précis).
POINTS_ENTREE_PAR_DEFAUT = {"manage.py", "wsgi.py", "asgi.py"}

# Fichiers de configuration du projet Django, laissés en .py pour rester ÉDITABLES après déploiement (domaine, base, URLs…).
# Seuls ceux du paquet de configuration du projet (le dossier qui contient wsgi.py ou asgi.py) sont concernés : le
# urls.py / settings.py d'une application métier reste compilé.
CONFIG_PROJET_PAR_DEFAUT = {"settings.py", "urls.py"}

SUFFIXES_SO_EXISTANTS = (".so", ".pyd")


def doit_ignorer_dossier(nom: str) -> bool:
    return nom in DOSSIERS_IGNORES or nom.endswith(".egg-info")


# --------------------------------------------------------------------------
# Étape 1 : synchronisation (copie incrémentale) source -> dossier de sortie
# --------------------------------------------------------------------------

def synchroniser_arbre(source: Path, sortie: Path, dry_run: bool) -> tuple[int, int, int]:
    """Copie `source` vers `sortie` de façon incrémentale (ne recopie que
    les fichiers nouveaux/modifiés) et retire de `sortie` ce qui a
    disparu côté source. Ne modifie jamais `source`. Retourne
    (copiés, inchangés, supprimés)."""
    copies = identiques = supprimes = 0
    fichiers_source: set[Path] = set()

    for dirpath, dirnames, filenames in os.walk(source):
        dirnames[:] = [d for d in dirnames if not doit_ignorer_dossier(d)]
        rel_dir = Path(dirpath).relative_to(source)
        for nom in filenames:
            src_f = Path(dirpath) / nom
            if src_f == SCRIPT_PATH or nom == NOM_CACHE or src_f in FICHIERS_EXCLUS:
                continue
            rel_f = rel_dir / nom
            fichiers_source.add(rel_f)
            dst_f = sortie / rel_f
            a_jour = False
            if dst_f.exists():
                try:
                    sstat, dstat = src_f.stat(), dst_f.stat()
                    a_jour = dstat.st_mtime >= sstat.st_mtime and dstat.st_size == sstat.st_size
                except OSError:
                    a_jour = False
            if a_jour:
                identiques += 1
                continue
            copies += 1
            if not dry_run:
                dst_f.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src_f, dst_f)

    # Nettoyage : retire de la sortie ce qui n'existe plus côté source
    # (fichiers non-py disparus, .py disparus, et .so/.pyd dont le .py
    # source d'origine a disparu ou a été renommé).
    if sortie.exists():
        for dirpath, dirnames, filenames in os.walk(sortie):
            dirnames[:] = [d for d in dirnames if not doit_ignorer_dossier(d)]
            rel_dir = Path(dirpath).relative_to(sortie)
            for nom in filenames:
                rel_f = rel_dir / nom
                if nom.endswith(SUFFIXES_SO_EXISTANTS):
                    base = nom.split(".", 1)[0]
                    rel_py_associe = rel_dir / f"{base}.py"
                    # Orphelin = ni un .so déjà présent dans le projet source (projet déjà compilé, bibliothèque native),
                    # ni le .so compilé d'un .py encore présent dans le projet.
                    orphelin = rel_f not in fichiers_source and rel_py_associe not in fichiers_source
                else:
                    orphelin = rel_f not in fichiers_source
                if orphelin:
                    supprimes += 1
                    if not dry_run:
                        try:
                            (sortie / rel_f).unlink()
                        except OSError:
                            pass

    return copies, identiques, supprimes


# --------------------------------------------------------------------------
# Étape 2 : classification des .py (points d'entrée vs à compiler)
# --------------------------------------------------------------------------

def est_point_entree(
    chemin: Path,
    racine: Path,
    points_entree: set[str],
    exclusions: list[str],
) -> str | None:
    """Retourne une raison (str) si le fichier doit rester en .py,
    sinon None si le fichier doit être compilé."""
    nom = chemin.name
    rel = chemin.relative_to(racine).as_posix()

    if nom == "__init__.py":
        return "@init"
    if nom in points_entree:
        return "@entree"
    if nom in CONFIG_PROJET_PAR_DEFAUT and any((chemin.parent / f).exists() for f in ("wsgi.py", "asgi.py")):
        return "@entree"
    for motif in exclusions:
        if fnmatch.fnmatch(rel, motif) or fnmatch.fnmatch(nom, motif):
            return f"@motif:{motif}"
    return None


def decouvrir_fichiers_py(racine: Path, **kwargs) -> tuple[list[Path], dict[Path, str]]:
    a_compiler: list[Path] = []
    ignores: dict[Path, str] = {}
    for dirpath, dirnames, filenames in os.walk(racine):
        dirnames[:] = [d for d in dirnames if not doit_ignorer_dossier(d)]
        for nomfichier in filenames:
            if not nomfichier.endswith(".py"):
                continue
            chemin = Path(dirpath) / nomfichier
            raison = est_point_entree(chemin, racine, **kwargs)
            if raison:
                ignores[chemin] = raison
            else:
                a_compiler.append(chemin)
    return sorted(a_compiler), ignores


# --------------------------------------------------------------------------
# Étape 3 : compilation Nuitka (dans le dossier de sortie uniquement)
# --------------------------------------------------------------------------

def so_a_jour(py_path: Path) -> Path | None:
    dossier = py_path.parent
    base = py_path.stem
    if not dossier.exists():
        return None
    for f in dossier.iterdir():
        if f.suffix in SUFFIXES_SO_EXISTANTS and f.name.startswith(base + "."):
            try:
                if f.stat().st_mtime >= py_path.stat().st_mtime:
                    return f
            except OSError:
                continue
    return None


def supprimer_artefacts_nuitka(dossier: Path, base: str) -> None:
    for suffixe in (".build", ".dist", ".onefile-build"):
        p = dossier / f"{base}{suffixe}"
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)
    pyi = dossier / f"{base}.pyi"
    if pyi.exists():
        try:
            pyi.unlink()
        except OSError:
            pass


def strip_disponible() -> str | None:
    return shutil.which("strip")


def durcir_binaire(so_path: Path, chemin_strip: str | None) -> None:
    """Retire du binaire compilé les symboles de debug/table des symboles,
    pour compliquer le reverse engineering (désassemblage moins confortable,
    pas de noms de fonctions/symboles en clair)."""
    if not chemin_strip:
        return
    try:
        subprocess.run([chemin_strip, "--strip-all", str(so_path)],
                        capture_output=True, text=True)  # aucun timeout
    except (OSError, subprocess.TimeoutExpired):
        pass  # le strip est un bonus de durcissement, jamais bloquant


def compiler_un_fichier(
    py_path: Path,
    python_exe: str,
    jobs_internes: int,
    args_nuitka_extra: list[str],
    garder_source: bool,
    chemin_strip: str | None,
    exe: bool = False,
) -> tuple[Path, bool, str]:
    dossier = py_path.parent
    base = py_path.stem
    cmd = [
        python_exe, "-m", "nuitka",
        "--onefile" if exe else "--module",
        "--remove-output",
        "--no-pyi-file",
        f"--jobs={jobs_internes}",
        f"--output-dir={dossier}",
        *args_nuitka_extra,
        str(py_path),
    ]
    # Retire d'anciens .so au nom versionné (base.cpython-…-linux-gnu.so) :
    # ils fausseraient la détection du .so fraîchement produit.
    for ancien in dossier.glob(f"{base}.*"):
        if ancien.suffix in SUFFIXES_SO_EXISTANTS and ancien.name != f"{base}.so":
            try:
                ancien.unlink()
            except OSError:
                pass
    resultat = subprocess.run(cmd, capture_output=True, text=True)
    supprimer_artefacts_nuitka(dossier, base)

    if resultat.returncode != 0:
        sortie = (resultat.stdout or "") + (resultat.stderr or "")
        return py_path, False, sortie.strip()[-4000:]

    if exe:
        return py_path, True, str(dossier / f"{base}.bin")
    so_produit = so_a_jour(py_path)
    if so_produit is None:
        return py_path, False, "@aucun_so"

    final = py_path.with_suffix(".so")  # nom simple « base.so » : ni version Python ni plateforme dans le nom
    if so_produit != final:
        so_produit.replace(final); so_produit = final
    durcir_binaire(so_produit, chemin_strip)

    if not garder_source:
        try:
            py_path.unlink()  # supprime uniquement dans la COPIE (dossier de sortie)
        except OSError:
            pass

    return py_path, True, str(so_produit)


# --------------------------------------------------------------------------
# Binaire complet : tout le projet en UN exécutable (Nuitka --onefile) ou en dossier autonome (--standalone)
# --------------------------------------------------------------------------
ENTREES_BINAIRE = ("manage.py", "main.py", "__main__.py", "app.py", "run.py")   # points d'entrée cherchés à la racine, dans cet ordre
DONNEES_PAR_DEFAUT = {"templates", "static", "staticfiles", "locale", "fixtures", "assets", "data"}   # dossiers de données de 1er niveau embarqués


def args_nuitka_communs(args) -> list[str]:
    """Durcissement (LTO, docstrings) + arguments Nuitka libres : le même pour les .so et pour le binaire complet."""
    a = [] if args.no_lto else ["--lto=yes"]
    if not args.keep_docstrings:
        a.append("--python-flag=no_docstrings")
    return a + args.nuitka_arg


def entree_binaire(racine: Path, choisie: str = "") -> Path | None:
    """Point d'entrée du binaire : celui choisi (à l'intérieur du projet), sinon le premier connu à la racine."""
    if choisie:
        p = (racine / choisie).resolve()
        return p if p.is_file() and racine in p.parents else None
    return next((racine / n for n in ENTREES_BINAIRE if (racine / n).is_file()), None)


def paquets_projet(racine: Path) -> list[str]:
    """Paquets Python de 1er niveau du projet (dossier avec __init__.py) : tous embarqués, importés ou non."""
    return sorted(d.name for d in racine.iterdir()
                  if d.is_dir() and not doit_ignorer_dossier(d.name) and d.name.isidentifier() and (d / "__init__.py").is_file())


def modules_dynamiques_django(racine: Path, entree: Path) -> set[str]:
    """Django importe applications, intergiciels et classes par leur NOM (chaîne de caractères) : Nuitka ne les voit pas.
    On lit le fichier de réglages (DJANGO_SETTINGS_MODULE de manage.py) et on rend les paquets installés qu'il nomme."""
    m = re.search(r"DJANGO_SETTINGS_MODULE['\"],\s*['\"]([\w.]+)['\"]", entree.read_text(encoding="utf-8", errors="replace"))
    if not m:
        return set()
    base = racine / m.group(1).replace(".", "/")
    fichier = base.with_suffix(".py") if base.with_suffix(".py").is_file() else base / "__init__.py"
    if not fichier.is_file():
        return set()
    noms = {x.split(".")[0] for x in re.findall(r"['\"]([A-Za-z_]\w*(?:\.\w+)+)['\"]", fichier.read_text(encoding="utf-8", errors="replace"))}
    trouves = set()
    for n in noms - set(sys.stdlib_module_names) - {"django"}:
        try:
            if importlib.util.find_spec(n):
                trouves.add(n)
        except (ImportError, ValueError):   # nom qui n'est pas un module (adresse, extension…) : ignoré
            continue
    return trouves


def commande_binaire(racine: Path, entree: Path, tmp: Path, nom: str, args) -> list[str]:
    """Ligne de commande Nuitka du binaire complet. Un projet Django (entrée manage.py) embarque Django en entier et les paquets de ses réglages."""
    cmd = [args.python, "-m", "nuitka", "--standalone" if args.binaire_dossier else "--onefile", "--remove-output",
           f"--jobs={args.jobs}", f"--output-dir={tmp}", f"--output-filename={nom}"]
    paquets = set(paquets_projet(racine))
    if entree.name == "manage.py":
        paquets |= {"django"} | modules_dynamiques_django(racine, entree)
    for p in sorted(paquets):
        cmd += [f"--include-package={p}", f"--include-package-data={p}"]
    cmd += [f"--include-module={f.stem}" for f in sorted(racine.glob("*.py"))
            if f != entree and f.stem.isidentifier() and not f.stem.startswith("test") and f.stem not in ("setup", "conftest")]
    cmd += [f"--include-data-dir={racine / d.name}={d.name}" for d in sorted(racine.iterdir()) if d.is_dir() and d.name in DONNEES_PAR_DEFAUT]
    return cmd + args_nuitka_communs(args) + [str(entree)]


def construire_binaire_complet(racine: Path, sortie: Path, args) -> int:
    """Compile TOUT le projet à partir de son point d'entrée et livre l'exécutable (ou le dossier autonome) dans `sortie`.
    Le projet source n'est jamais modifié : Nuitka travaille dans un dossier temporaire (TMPDIR = dossier de travail)."""
    entree = entree_binaire(racine, args.binaire_entree)
    if entree is None:
        evt("err_bin_entree")
        return 2
    if subprocess.run([args.python, "-m", "nuitka", "--version"], capture_output=True, text=True).returncode != 0:
        evt("err_nuitka")
        return 3
    nom = args.binaire_nom or racine.name
    evt("bin_debut", entree.relative_to(racine), "v_dossier" if args.binaire_dossier else "v_unique")
    tmp = Path(tempfile.mkdtemp(prefix="gy_bin_"))
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))   # annulation : le « finally » ci-dessous nettoie
    try:
        cmd = commande_binaire(racine, entree, tmp, nom, args)
        inclus = [c.split("=", 1)[1] for c in cmd if c.startswith("--include-package=")]
        evt("bin_inclus", len(inclus), ", ".join(inclus) or "-", sum(c.startswith("--include-data-dir=") for c in cmd))
        code = subprocess.run(cmd, cwd=str(racine)).returncode   # sortie de Nuitka lue en direct par l'appelant
        produit = tmp / f"{entree.stem}.dist" if args.binaire_dossier else tmp / nom
        if code != 0:
            evt("err_bin_echec", code)
            return 2
        if not ((produit / nom).is_file() if args.binaire_dossier else produit.is_file()):   # vérification finale : le binaire existe
            evt("err_bin_absent")
            return 2
        sortie.mkdir(parents=True, exist_ok=True)
        final, n = sortie / nom, 0
        while final.exists():   # jamais d'écrasement d'un binaire déjà livré
            n += 1
            final = sortie / f"{nom}_{n}"
        shutil.move(str(produit), str(final))
        evt("bin_pret", final / nom if args.binaire_dossier else final)
        return 0
    finally:
        try:
            shutil.rmtree(tmp)
        except OSError as exc:
            print(exc, file=sys.stderr)


# --------------------------------------------------------------------------
# Cache de déploiement : signature + état de chaque fichier, synchronisé avec le .zip livré
# --------------------------------------------------------------------------
# Fichier `.gy_deploy_cache.json` à la racine du projet. Le .zip livré fait office de stock des fichiers déjà compilés : au clic
# suivant, il est rouvert, seuls les fichiers dont la signature a changé (ou choisis à la main) sont recompilés, puis le .zip est
# réécrit. Nuitka compile chaque module isolément (--module) : un fichier modifié n'invalide jamais les autres .so.

NOM_CACHE = ".gy_deploy_cache.json"
FICHIERS_EXCLUS: set[Path] = set()   # zips (livré / de départ) jamais copiés ni signés, même s'ils sont dans le projet

_MSG_EVT = {   # texte français (usage en ligne de commande) ; le dialogue GTK reçoit le code et le traduit (i18n)
    "bin_debut": "Binaire complet : point d'entrée « {0} », mode {1}.",
    "v_unique": "un seul fichier",
    "v_dossier": "dossier avec ses dépendances",
    "bin_inclus": "Inclus : {0} paquet(s) ({1}), {2} dossier(s) de données.",
    "bin_pret": "Binaire livré : {0}",
    "err_bin_entree": "Erreur : aucun point d'entrée (manage.py, main.py, __main__.py, app.py, run.py) ou point d'entrée choisi introuvable dans le projet.",
    "err_bin_echec": "Erreur : la compilation du binaire a échoué (code {0}).",
    "err_bin_absent": "Erreur : Nuitka a terminé mais le binaire est introuvable.",
    "base_cache": "Base : zip précédent « {0} » — seuls les fichiers modifiés sont recompilés.",
    "base_zip": "Base : zip choisi « {0} » — seuls les fichiers choisis et les nouveaux sont compilés, le reste du zip est repris tel quel.",
    "complet_aucun_cache": "Compilation complète : aucun cache de déploiement pour ce projet.",
    "complet_reglages": "Compilation complète : réglages ou version de Python changés depuis le dernier déploiement.",
    "complet_zip_absent": "Compilation complète : le zip du dernier déploiement est introuvable.",
    "complet_zip_modifie": "Compilation complète : le zip du dernier déploiement a été modifié ou remplacé.",
    "complet_force": "Compilation complète : demandée (--force).",
    "delta": "{0} fichier(s) traité(s), {1} repris tel quel du zip.",
    "ignore": "Fichier ignoré (absent du projet et du zip) : {0}",
    "zip_pret": "Zip livré : {0}",
    "cache_ko": "Cache de déploiement non écrit : {0}",
    "projet_source": "Projet source (jamais modifié) : {0}",
    "dossier_sortie": "Dossier de sortie (livrable)   : {0}\n",
    "dry_delta": "--dry-run : {0} fichier(s) seraient traités : {1}",
    "synchro": "Synchronisation : {0} fichier(s) copié(s)/mis à jour, {1} inchangé(s), {2} supprimé(s) dans la sortie (car disparus côté source).",
    "a_compiler": "\nFichiers .py à compiler : {0}",
    "laisses_py": "Fichiers laissés en .py (points d'entrée / exclusions) : {0}",
    "laisse_py": "  - laissé en .py : {0}  ({1})",
    "raison_init": "__init__.py (conservé par défaut)",
    "raison_entree": "point d'entrée connu",
    "raison_motif": "exclu par motif « {0} »",
    "dry_fin": "\n--dry-run : aucune copie ni compilation effectuée.",
    "dry_fichier": "  - {0}  [serait compilé]",
    "nuitka_absent": "Erreur : Nuitka n'est pas disponible pour cet interpréteur Python.\nInstallez-le avec : pip install nuitka  (et un compilateur C : gcc/clang/MSVC)",
    "durcissement": "Durcissement : LTO={0}, docstrings supprimées={1}, strip des symboles={2}",
    "v_on": "on",
    "v_off": "off",
    "v_oui": "oui",
    "v_non": "non",
    "v_indispo": "indisponible (outil strip absent)",
    "a_traiter": "\nÀ compiler maintenant : {0} (déjà à jour, sautés : {1})",
    "parallelisme": "Parallélisme : {0} fichier(s) à la fois\n",
    "ok": "[{0}/{1}] OK    {2}",
    "echec": "[{0}/{1}] ECHEC {2}",
    "aucun_so": "Nuitka a réussi mais aucun .so n'a été trouvé en sortie.",
    "verif_passe": "\nVérification : {0}/{1} en .so — {2} manquant(s), recompilation (passe {3}/{4}) : {5}",
    "verif_ok": "\nVérification finale : {0}/{1} fichiers transformés en .so — tout est transformé.",
    "verif_ko": "\nVérification finale : {0}/{1} fichiers transformés en .so — manquants : {2}",
    "termine": "\nTerminé en {0}s — {1} compilé(s), {2} déjà à jour, {3} échec(s).",
    "livrable": "\nLivrable prêt dans : {0}",
    "source_intact": "Projet source original (intact) : {0}",
    "echecs_titre": "\nFichiers en échec (laissés en .py dans la sortie) :",
    "echec_item": "  - {0}",
    "err_racine": "Erreur : racine introuvable : {0}",
    "err_sortie_identique": "Erreur : --output-dir ne peut pas être identique à --root (le projet source ne doit jamais être modifié).",
    "err_sortie_non_vide": "Erreur : en mise à jour à partir d'un zip, --output-dir doit être vide.",
    "err_generique": "Erreur : {0}",
    "err_echecs_titre": "\nFichiers en échec (laissés en .py dans la sortie) :",
    "err_echec_item": "  - {0}",
    "err_nuitka": "Erreur : Nuitka n'est pas disponible pour cet interpréteur Python.\nInstallez-le avec : pip install nuitka  (et un compilateur C : gcc/clang/MSVC)",
}


def _raison_txt(raison: str) -> str:
    """Raison d'exclusion (code « @… ») -> texte français, ou code pour le dialogue GTK."""
    if os.environ.get("GY_EVT"):
        return raison
    if raison == "@init":
        return _MSG_EVT["raison_init"]
    if raison == "@entree":
        return _MSG_EVT["raison_entree"]
    if raison.startswith("@motif:"):
        return _MSG_EVT["raison_motif"].format(raison[7:])
    return raison


def evt(code: str, *a) -> None:
    flux = sys.stderr if code.startswith("err_") else sys.stdout
    if os.environ.get("GY_EVT"):
        print("@@GY " + "\t".join([code, *(str(x).replace("\n", " ").replace("\t", " ") for x in a)]), file=flux, flush=True)
    else:
        print(_MSG_EVT[code].format(*[_MSG_EVT.get(x, x) if str(x).startswith("v_") else x for x in a]), file=flux, flush=True)


def _sha(chemin: Path) -> str:
    h = hashlib.sha256()
    with open(chemin, "rb") as f:
        for bloc in iter(lambda: f.read(1 << 20), b""):
            h.update(bloc)
    return h.hexdigest()


def lire_cache(chemin: Path) -> dict:
    try:
        c = json.loads(chemin.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return c if isinstance(c, dict) and c.get("version") == 1 and isinstance(c.get("fichiers"), dict) else {}


def signatures_projet(racine: Path, precedentes: dict) -> dict:
    """rel (posix) -> {sig, m}. La signature en cache est réutilisée si (mtime, taille) n'ont pas bougé : un simple `touch` ne
    déclenche rien, et le projet n'est pas relu en entier à chaque clic."""
    res = {}
    for dirpath, dirnames, filenames in os.walk(racine):
        dirnames[:] = [d for d in dirnames if not doit_ignorer_dossier(d)]
        for nom in filenames:
            p = Path(dirpath) / nom
            if nom == NOM_CACHE or p == SCRIPT_PATH or p in FICHIERS_EXCLUS:
                continue
            try:
                st = p.stat()
                rel, m = p.relative_to(racine).as_posix(), [st.st_mtime_ns, st.st_size]
                ancien = precedentes.get(rel, {})
                res[rel] = {"sig": ancien["sig"] if ancien.get("m") == m and ancien.get("sig") else _sha(p), "m": m}
            except OSError:
                continue
    return res


def empreinte_reglages(args) -> dict:
    """Tout ce qui change la nature des .so produits : si l'un bouge, le zip précédent n'est plus réutilisable."""
    return {"py": list(sys.version_info[:2]), "machine": platform.machine(), "python": args.python, "lto": not args.no_lto,
            "docstrings": not args.keep_docstrings, "strip": not args.no_strip, "source": args.keep_source,
            "exclude": sorted(args.exclude), "entry": sorted(args.entry),
            "init": args.compiler_init, "nuitka": args.nuitka_arg,
            "config_py": sorted(CONFIG_PROJET_PAR_DEFAUT)}   # change la règle -> une compilation complète repart (plus de settings.so/urls.so)


def _zip_inchange(zp: Path, cz: dict) -> bool:
    st = zp.stat()
    m = cz.get("m") or [None, None]
    return m == [st.st_mtime_ns, st.st_size] or (m[1] == st.st_size and _sha(zp) == cz.get("sha"))


def noms_zip(zp: Path, signatures: dict) -> tuple[set[str], str]:
    """Noms de fichiers du zip + préfixe commun à retirer (zip fait depuis le dossier du projet plutôt que depuis son contenu)."""
    with zipfile.ZipFile(zp) as z:
        noms = {n for n in z.namelist() if not n.endswith("/")}
    def vus(pref):
        return sum(1 for n in noms if n.startswith(pref) and (n[len(pref):] in signatures or n[len(pref):-3] + ".py" in signatures))
    tetes = {n.split("/", 1)[0] + "/" for n in noms if "/" in n}
    pref = max(tetes, key=vus) if len(tetes) == 1 and vus(next(iter(tetes))) > vus("") else ""
    return {n[len(pref):] for n in noms if n.startswith(pref)}, pref


def _source_de(nom: str, signatures: dict) -> str:
    """Source du projet dont vient un fichier du zip : x.so / x.cpython-…so / x.pyd -> x.py ; un .so sans .py dans le projet n'est gardé
    que si le projet le contient lui-même (natif), sinon il est périmé et rattaché à x.py (compté « supprimé », donc retiré)."""
    if not nom.endswith(SUFFIXES_SO_EXISTANTS):
        return nom
    dossier, _, fichier = nom.rpartition("/")
    py = (dossier + "/" if dossier else "") + fichier.split(".", 1)[0] + ".py"
    return nom if nom in signatures and py not in signatures else py


def _etat_zip(noms: set[str], rel: str) -> str | None:
    if rel.endswith(".py"):
        base = rel[:-3]
        return "so" if any(n.endswith(SUFFIXES_SO_EXISTANTS) and n.rpartition("/")[0] == rel.rpartition("/")[0]
                           and n.rpartition("/")[2].split(".", 1)[0] == base.rpartition("/")[2] for n in noms) else ("py" if rel in noms else None)
    return "copie" if rel in noms else None


def _etat_sortie(sortie: Path, rel: str, ign: set[str]) -> str | None:
    p = sortie / rel
    if rel.endswith(".py"):
        if p.with_suffix(".so").exists():
            return "so"
        return ("py" if rel in ign else "echec") if p.exists() else None
    return "copie" if p.exists() else None


def analyser(racine: Path, args, cache_path: Path) -> dict:
    """Compare le projet au dernier déploiement (cache + zip) ou au zip choisi. Ne modifie rien."""
    FICHIERS_EXCLUS.update(Path(p).resolve() for p in (args.zip_out, args.base_zip) if p)
    cache = {} if args.force else lire_cache(cache_path)
    cz = cache.get("zip") or {}
    if cz.get("chemin"):
        FICHIERS_EXCLUS.add(Path(cz["chemin"]))
    sigs = signatures_projet(racine, cache.get("fichiers", {}))
    r = {"cache": cache, "sigs": sigs, "reglages": empreinte_reglages(args), "base": None, "pref": "", "etats": {},
         "modifies": [], "nouveaux": [], "supprimes": [], "appliques": set(), "mode": "complet", "raison": "aucun_cache"}
    if args.base_zip:   # zip déjà compilé, choisi par l'utilisateur : il fait foi, seuls les fichiers choisis sont recompilés
        base = Path(args.base_zip).resolve()
        if not zipfile.is_zipfile(base):
            raise ValueError("zip_invalide")
        noms, pref = noms_zip(base, sigs)
        r.update(mode="zip_externe", raison="", base=base, pref=pref, etats={rel: _etat_zip(noms, rel) for rel in sigs})
        r["nouveaux"] = [rel for rel, e in r["etats"].items() if e is None]
        r["supprimes"] = sorted({_source_de(n, sigs) for n in noms} - set(sigs))
    elif args.force:
        r["raison"] = "force"
    elif cz:
        base = Path(cz.get("chemin", ""))
        if cache.get("reglages") != r["reglages"]:
            r["raison"] = "reglages"
        elif not base.is_file():
            r["raison"] = "zip_absent"
        elif not _zip_inchange(base, cz):
            r["raison"] = "zip_modifie"
        else:
            cf = cache["fichiers"]
            r.update(mode="cache", raison="", base=base, etats={k: v.get("etat") for k, v in cf.items()})
            r["nouveaux"] = [rel for rel in sigs if rel not in cf]
            r["supprimes"] = [rel for rel in cf if rel not in sigs]
            r["modifies"] = [rel for rel in sigs if rel in cf and (cf[rel].get("sig") != sigs[rel]["sig"] or cf[rel].get("etat") == "echec")]
    if r["base"]:
        tout = set(r["modifies"]) | set(r["nouveaux"]) | set(r["supprimes"])
        choisis = {c.replace("\\", "/").removeprefix("./") for c in args.only}
        r["appliques"] = (choisis if args.only else tout)
        for inconnu in sorted(r["appliques"] - set(sigs) - set(r["supprimes"])):
            evt("ignore", inconnu)
        r["appliques"] &= (set(sigs) | set(r["supprimes"]))
    r["resume"] = {"mode": r["mode"], "raison": r["raison"], "zip": str(r["base"]) if r["base"] else None,
                   "modifies": sorted(r["modifies"]), "nouveaux": sorted(r["nouveaux"]), "supprimes": sorted(r["supprimes"]),
                   "total": len(sigs)}
    return r


def extraire_zip(zp: Path, dest: Path, pref: str = "") -> None:
    """Extrait le zip en conservant les droits d'exécution (zipfile.extractall ne les restaure pas) ; refuse tout chemin hors `dest`."""
    dest.mkdir(parents=True, exist_ok=True)
    base = dest.resolve()
    with zipfile.ZipFile(zp) as z:
        for info in z.infolist():
            nom = info.filename[len(pref):] if info.filename.startswith(pref) else ""
            if not nom:
                continue
            cible = (base / nom).resolve()
            if cible != base and base not in cible.parents:
                continue
            if info.is_dir():
                cible.mkdir(parents=True, exist_ok=True)
                continue
            cible.parent.mkdir(parents=True, exist_ok=True)
            with z.open(info) as src, open(cible, "wb") as dst:
                shutil.copyfileobj(src, dst)
            if (info.external_attr >> 16) & 0o7777:
                os.chmod(cible, (info.external_attr >> 16) & 0o7777)


def preparer_delta(racine: Path, sortie: Path, r: dict) -> None:
    """Sortie = contenu du zip de base ; seuls les fichiers à traiter sont remplacés par leur version source (puis compilés)."""
    extraire_zip(r["base"], sortie, r["pref"])
    for rel in sorted(r["appliques"]):
        dst = sortie / rel
        if rel.endswith(".py"):
            for ancien in dst.parent.glob(dst.stem + ".*"):
                if ancien.suffix in SUFFIXES_SO_EXISTANTS and ancien.name.split(".", 1)[0] == dst.stem:
                    ancien.unlink(missing_ok=True)
        dst.unlink(missing_ok=True)
        if rel in r["sigs"]:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(racine / rel, dst)
    evt("base_cache" if r["mode"] == "cache" else "base_zip", r["base"])
    evt("delta", len(r["appliques"]), len(r["sigs"]) - len(r["appliques"] & set(r["sigs"])))


def ecrire_zip(sortie: Path, cible: Path) -> None:
    cible.parent.mkdir(parents=True, exist_ok=True)
    tmp = cible.with_name(cible.name + ".tmp")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for dirpath, dirnames, filenames in os.walk(sortie):
            dirnames.sort()
            for nom in dirnames + sorted(filenames):
                p = Path(dirpath) / nom
                z.write(p, p.relative_to(sortie).as_posix() + ("/" if p.is_dir() else ""))
    os.replace(tmp, cible)


def finaliser(racine: Path, sortie: Path, r: dict, args, cache_path: Path, ignores) -> None:
    """Réécrit le zip livré puis le cache (signatures + états), de sorte qu'ils restent synchronisés."""
    zp = Path(args.zip_out).resolve()
    ecrire_zip(sortie, zp)
    ign = {c.relative_to(sortie).as_posix() for c in ignores}
    prec = r["cache"].get("fichiers", {})
    fichiers = {}
    for rel, s in r["sigs"].items():
        if r["mode"] == "complet" or rel in r["appliques"]:
            etat = _etat_sortie(sortie, rel, ign)
        elif r["mode"] == "cache":   # fichier non traité : on garde l'ancienne signature, il reste « modifié » au clic suivant
            if rel in prec:
                fichiers[rel] = prec[rel]
            continue
        else:
            etat = r["etats"].get(rel)
        if etat:
            fichiers[rel] = {"sig": s["sig"], "m": s["m"], "etat": etat}
    st = zp.stat()
    try:
        cache_path.write_text(json.dumps({"version": 1, "reglages": r["reglages"], "fichiers": fichiers,
                                          "zip": {"chemin": str(zp), "m": [st.st_mtime_ns, st.st_size], "sha": _sha(zp)}},
                                         ensure_ascii=False, indent=1), encoding="utf-8")
    except OSError as exc:
        evt("cache_ko", exc)
    evt("zip_pret", zp)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main() -> int:
    parser = argparse.ArgumentParser(
        description="Copie le projet dans un dossier de sortie puis y compile "
                    "tous les .py en .so (Nuitka), sauf les points d'entrée. "
                    "Le dossier source d'origine n'est jamais modifié."
    )
    parser.add_argument("--root", default=str(SCRIPT_PATH.parent),
                         help="Racine du projet SOURCE (par défaut : dossier du script). "
                              "Jamais modifiée.")
    parser.add_argument("--output-dir", default=None,
                         help="Dossier de sortie (le projet compilé, prêt à livrer). "
                              "Par défaut : dossier frère nommé <nom_projet>_so.")
    parser.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 2) - 1),
                         help="Nombre de fichiers compilés en parallèle (défaut : nb coeurs - 1).")
    parser.add_argument("--jobs-internes", type=int, default=1,
                         help="Jobs de compilation C internes à Nuitka par fichier (défaut : 1).")
    parser.add_argument("--python", default=sys.executable,
                         help="Interpréteur Python à utiliser pour lancer Nuitka.")
    parser.add_argument("--exclude", action="append", default=[],
                         help="Motif glob à exclure (chemin relatif ou nom de fichier). "
                              "Répétable, ex: --exclude \"*/migrations/*\"")
    parser.add_argument("--entry", action="append", default=[],
                         help="Nom de fichier supplémentaire à traiter comme point d'entrée. "
                              "Répétable.")
    parser.add_argument("--compiler-init", action="store_true",
                         help="Compile aussi les __init__.py (déconseillé par défaut).")
    parser.add_argument("--keep-source", action="store_true",
                         help="Garde les .py dans le dossier de sortie à côté des .so "
                              "(pour vérifier avant de livrer réellement sans le code source).")
    parser.add_argument("--force", action="store_true",
                         help="Recompile même les fichiers déjà à jour.")
    parser.add_argument("--dry-run", action="store_true",
                         help="N'écrit rien nulle part, affiche seulement ce qui serait fait.")
    parser.add_argument("--nuitka-arg", action="append", default=[],
                         help="Argument supplémentaire passé tel quel à Nuitka. Répétable.")
    parser.add_argument("--no-lto", action="store_true",
                         help="Désactive l'optimisation LTO (activée par défaut : complique "
                              "l'analyse du binaire mais allonge la compilation).")
    parser.add_argument("--keep-docstrings", action="store_true",
                         help="Conserve les docstrings dans les modules compilés (supprimées "
                              "par défaut : elles contiennent souvent des explications utiles "
                              "à un reverse engineer).")
    parser.add_argument("--tentatives", type=int, default=3,
                         help="Nombre de passes de recompilation automatique des fichiers "
                              "restés sans .so après la compilation (défaut : 3).")
    parser.add_argument("--no-strip", action="store_true",
                         help="Ne retire pas les symboles de debug des .so produits avec "
                              "`strip` (fait par défaut si l'outil est disponible).")
    parser.add_argument("--zip-out", default=None,
                         help="Écrit le .zip livrable à ce chemin et tient à jour le cache de déploiement (.gy_deploy_cache.json "
                              "à la racine) : au lancement suivant, seuls les fichiers modifiés sont recompilés.")
    parser.add_argument("--base-zip", default=None,
                         help="Zip déjà compilé à reprendre comme base (cache créé/synchronisé automatiquement).")
    parser.add_argument("--only", action="append", default=[],
                         help="Fichier (chemin relatif à la racine) à traiter, même inchangé ; répétable. Les autres sont repris du zip.")
    parser.add_argument("--cache", default=None, help="Chemin du cache de déploiement (défaut : <racine>/.gy_deploy_cache.json).")
    parser.add_argument("--binaire-complet", action="store_true",
                         help="Compile TOUT le projet en un exécutable avec ses dépendances (Nuitka --onefile) à partir de son point d'entrée, "
                              "livré dans --output-dir. Django (manage.py) : Django et les paquets de ses réglages sont embarqués.")
    parser.add_argument("--binaire-dossier", action="store_true",
                         help="Avec --binaire-complet : dossier autonome (Nuitka --standalone) au lieu d'un seul fichier.")
    parser.add_argument("--binaire-entree", default="",
                         help="Avec --binaire-complet : point d'entrée relatif à la racine (défaut : manage.py, main.py, __main__.py, app.py ou run.py).")
    parser.add_argument("--binaire-nom", default="",
                         help="Avec --binaire-complet : nom du binaire (défaut : nom du projet).")
    parser.add_argument("--etat-json", action="store_true",
                         help="Affiche en JSON ce qui a changé depuis le dernier déploiement (ou depuis --base-zip), sans rien écrire.")
    args = parser.parse_args()

    racine = Path(args.root).resolve()
    if not racine.is_dir():
        evt("err_racine", racine)
        return 2

    sortie = (Path(args.output_dir).resolve() if args.output_dir
              else racine.parent / f"{racine.name}_so")
    if sortie == racine:
        evt("err_sortie_identique")
        return 2
    if args.binaire_complet:
        return construire_binaire_complet(racine, sortie, args)

    delta = None
    if args.zip_out or args.base_zip or args.etat_json:
        cache_path = Path(args.cache).resolve() if args.cache else racine / NOM_CACHE
        try:
            delta = analyser(racine, args, cache_path)
        except ValueError as exc:
            if args.etat_json:
                print(json.dumps({"erreur": str(exc)}))
                return 0
            evt("err_generique", exc)
            return 2
        if args.etat_json:
            print(json.dumps(delta["resume"], ensure_ascii=False))
            return 0
        if delta["base"] and sortie.exists() and any(sortie.iterdir()):
            evt("err_sortie_non_vide")
            return 2
        if not delta["base"]:
            evt("complet_" + delta["raison"])

    t0 = time.time()
    evt("projet_source", racine)
    evt("dossier_sortie", sortie)

    if delta and delta["base"] and not args.dry_run:
        preparer_delta(racine, sortie, delta)   # zip de base extrait, seuls les fichiers à traiter recopiés depuis la source
    elif delta and delta["base"]:
        evt("dry_delta", len(delta["appliques"]), ", ".join(sorted(delta["appliques"])))
        return 0
    else:
        copies, identiques, supprimes = synchroniser_arbre(racine, sortie, args.dry_run)
        evt("synchro", copies, identiques, supprimes)

    if args.dry_run and not sortie.exists():
        # Rien n'a été réellement copié : on simule la classification sur la
        # source elle-même pour informer l'utilisateur de ce qui serait fait.
        base_classification = racine
    else:
        base_classification = sortie

    points_entree = set(POINTS_ENTREE_PAR_DEFAUT) | set(args.entry)
    a_compiler, ignores = decouvrir_fichiers_py(
        base_classification,
        points_entree=points_entree,
        exclusions=args.exclude,
    )
    if args.compiler_init:
        reintegres = [c for c, r in ignores.items() if r.startswith("__init__.py")]
        ignores = {c: r for c, r in ignores.items() if not r.startswith("__init__.py")}
        a_compiler = sorted(a_compiler + reintegres)

    if delta and delta["base"]:   # mise à jour : seuls les fichiers à traiter (le reste du zip est déjà compilé ou volontairement laissé)
        a_compiler = [c for c in a_compiler if c.relative_to(sortie).as_posix() in delta["appliques"]]

    evt("a_compiler", len(a_compiler))
    evt("laisses_py", len(ignores))
    for chemin, raison in sorted(ignores.items()):
        evt("laisse_py", chemin.relative_to(base_classification), _raison_txt(raison))

    if args.dry_run:
        evt("dry_fin")
        for chemin in a_compiler:
            evt("dry_fichier", chemin.relative_to(base_classification))
        return 0

    verif = subprocess.run([args.python, "-m", "nuitka", "--version"],
                            capture_output=True, text=True)
    if a_compiler and verif.returncode != 0:
        evt("err_nuitka")
        return 3

    args_nuitka_combines = args_nuitka_communs(args)

    chemin_strip = None if args.no_strip else strip_disponible()
    evt("durcissement", "v_off" if args.no_lto else "v_on", "v_non" if args.keep_docstrings else "v_oui",
        "v_non" if args.no_strip else ("v_oui" if chemin_strip else "v_indispo"))

    a_traiter, sautes_a_jour = [], 0
    for chemin in a_compiler:
        if not args.force and so_a_jour(chemin):
            sautes_a_jour += 1
            if not args.keep_source: chemin.unlink(missing_ok=True)  # déjà compilé : la source ne reste pas dans le livrable
            continue
        a_traiter.append(chemin)

    evt("a_traiter", len(a_traiter), sautes_a_jour)
    evt("parallelisme", args.jobs)

    reussites, echecs = [], []

    def lancer_lot(fichiers: list[Path], titre: str) -> None:
        """Compile `fichiers` en parallèle ; alimente `reussites` / `echecs`."""
        if not fichiers:
            return
        if titre:
            print(titre)
        with ThreadPoolExecutor(max_workers=max(1, args.jobs)) as executor:
            futures = {
                executor.submit(
                    compiler_un_fichier, chemin, args.python,
                    args.jobs_internes, args_nuitka_combines, args.keep_source,
                    chemin_strip,
                ): chemin
                for chemin in fichiers
            }
            fait = 0
            for future in as_completed(futures):
                chemin, ok, info = future.result()
                fait += 1
                rel = chemin.relative_to(sortie)
                if ok:
                    reussites.append((chemin, info))
                    evt("ok", fait, len(fichiers), rel)
                else:
                    echecs.append((chemin, info))
                    evt("echec", fait, len(fichiers), rel)
                    if info == "@aucun_so":
                        evt("aucun_so")
                    else:
                        print(f"{info}\n", flush=True)   # sortie brute de Nuitka : technique, non traduite

    lancer_lot(a_traiter, "")

    def manquants() -> list[Path]:
        return [c for c in a_compiler if not c.with_suffix(".so").exists()]

    # Vérification : chaque .py à compiler doit avoir son .so. Tout manque
    # détecté est RECOMPILÉ (jusqu'à --tentatives passes), pas seulement signalé.
    ko = manquants()
    passe = 0
    while ko and passe < max(0, args.tentatives):
        passe += 1
        evt("verif_passe", len(a_compiler) - len(ko), len(a_compiler), len(ko), passe, args.tentatives, ", ".join(c.name for c in ko))
        echecs = [e for e in echecs if e[0] not in ko]  # on ne garde que l'échec de la dernière passe
        lancer_lot(ko, "")
        ko = manquants()

    # Un manque qui n'a pas d'échec enregistré (aucun .so, aucune erreur Nuitka) est quand même un échec.
    deja = {e[0] for e in echecs}
    echecs += [(c, "") for c in ko if c not in deja]
    # Un fichier finalement transformé n'est plus un échec.
    echecs = [e for e in echecs if e[0] in ko]
    if ko:
        evt("verif_ko", len(a_compiler) - len(ko), len(a_compiler), ", ".join(c.name for c in ko))
    else:
        evt("verif_ok", len(a_compiler) - len(ko), len(a_compiler))
    duree = time.time() - t0
    evt("termine", f"{duree:.1f}", len(reussites), sautes_a_jour, len(echecs))
    evt("livrable", sortie)
    evt("source_intact", racine)

    # manage.py du livrable = modèle (tolérant au rechargement Nuitka), seul le module de réglages (« <projet>.settings ») est adapté.
    modele, mp = SCRIPT_PATH.with_name("manage.py.tpl"), sortie / "manage.py"
    if modele.is_file() and mp.is_file():
        m = re.search(r"DJANGO_SETTINGS_MODULE['\"],\s*['\"]([\w.]+)['\"]", mp.read_text(encoding="utf-8", errors="replace"))
        mp.write_text(modele.read_text(encoding="utf-8").replace("gyplatform.settings", m.group(1) if m else racine.name + ".settings"), encoding="utf-8")

    if delta and args.zip_out:
        finaliser(racine, sortie, delta, args, cache_path, ignores)   # zip livré + cache synchronisés (aussi si quelques échecs)

    if echecs:
        evt("err_echecs_titre")
        for chemin, _ in echecs:
            evt("err_echec_item", chemin.relative_to(sortie))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
