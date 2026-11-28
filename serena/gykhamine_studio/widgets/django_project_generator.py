"""Bouton « Assistance de création de projet ».

Ancien comportement (supprimé) : un assistant improvisait un projet Django
à partir de rien (django-admin startproject + apps au choix + câblage +
fichiers de déploiement générés à la volée).

Nouveau comportement, volontairement simple : un seul projet de base
(« agentgy ») est embarqué tel quel dans le code source de gscode, sous
base_projects/agentgy/. Cliquer sur le bouton ne fait qu'une chose : cet
exemplaire est copié vers un dossier de destination CHOISI PAR
L'UTILISATEUR (jamais le dossier du projet actuellement ouvert — copier
là fusionnerait les deux projets), puis ce dossier est ouvert pour que
l'utilisateur retrouve immédiatement le projet copié. Rien n'est généré,
rien n'est improvisé — c'est un point de départ concret, à modifier
ensuite depuis le control panel comme n'importe quel projet Django
existant.

§correctif « fusion involontaire + suppression silencieuse » :
- La destination n'est plus jamais le dossier du projet déjà ouvert
  (voir widgets/control_panel.py::_open_full_project_generator, qui
  demande maintenant un dossier via un sélecteur) — évite de fusionner
  deux projets sans que l'utilisateur l'ait demandé.
- Si un projet Django existe déjà dans le dossier de destination
  (``manage.py`` présent), plus aucune suppression automatique :
  ``copy_base_project`` refuse la copie (retourne False, rien n'est
  touché) tant que l'appelant ne rappelle pas explicitement avec
  ``force=True`` — c'est à l'appelant de demander confirmation avant ça
  (voir ``project_already_exists`` ci-dessous), pour ne jamais écraser
  silencieusement une mise à jour déjà faite sur ce projet.
"""
from __future__ import annotations
from ..i18n import t

import shutil
from pathlib import Path

from ..async_utils import run_async
from ..i18n import tf

# base_projects/ est un frère de widgets/ à la racine du paquet gscode.
BASE_PROJECT_DIR = Path(__file__).resolve().parent.parent / "base_projects" / "agentgy"


def project_already_exists(project_root: Path) -> bool:
    """True si un projet Django (``manage.py``) est déjà présent dans ce
    dossier — à appeler AVANT ``copy_base_project`` pour décider s'il
    faut demander confirmation à l'utilisateur avant de forcer un
    remplacement (jamais décidé silencieusement par cette fonction)."""
    return (Path(project_root) / "manage.py").exists()


def copy_base_project(project_root: Path, log_fn, show_toast, force: bool = False, update: bool = False) -> bool:
    """Copie le projet de base embarqué vers project_root.

    Si un projet existe déjà dans ``project_root`` (``manage.py``
    présent) et que ``force`` n'est pas True : la copie est REFUSÉE sans
    rien supprimer ni modifier — retourne False, un message explicite
    est loggé/affiché pour indiquer qu'une confirmation est nécessaire.
    C'est à l'appelant de demander cette confirmation (dialogue
    « forcer le remplacement ? ») puis de rappeler cette fonction avec
    ``force=True`` s'il veut vraiment écraser le projet existant — cette
    fonction elle-même ne décide jamais de supprimer quoi que ce soit
    sans qu'on le lui ait explicitement demandé.

    Retourne True si la copie a eu lieu, False sinon (projet existant
    sans confirmation, annulée, ou erreur — dans tous les cas un message
    explicite a déjà été loggé/affiché).
    """
    project_root = Path(project_root)

    if not BASE_PROJECT_DIR.is_dir():
        msg = tf("widgets/django_project_generator.py:r:71:14", BASE_PROJECT_DIR)
        log_fn(msg)
        show_toast(msg)
        return False

    exists = project_already_exists(project_root)

    if exists and not force and not update:   # update = « Mettre à jour » confirmé : fusion sans suppression
        msg = (tf("widgets/django_project_generator.py:v:80:15", project_root))
        log_fn(msg)
        show_toast(t("widgets/django_project_generator.py:82:20"))
        return False

    if exists and force:
        # Suppression UNIQUEMENT des fichiers/dossiers qui proviennent du
        # projet de base (ceux présents dans BASE_PROJECT_DIR), pas tout
        # le dossier de destination — et seulement parce que l'appelant a
        # explicitement confirmé le remplacement (force=True).
        log_fn(t("widgets/django_project_generator.py:r:91:15"))
        try:
            for item in BASE_PROJECT_DIR.iterdir():
                target = project_root / item.name
                if target.exists():
                    if target.is_dir():
                        shutil.rmtree(target)
                    else:
                        target.unlink()
        except Exception as e:
            msg = tf("widgets/django_project_generator.py:r:101:18", e)
            log_fn(msg)
            show_toast(msg)
            return False

    log_fn(tf("widgets/django_project_generator.py:r:106:11", project_root))
    try:
        project_root.mkdir(parents=True, exist_ok=True)
        shutil.copytree(
            BASE_PROJECT_DIR,
            project_root,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.bak"),
        )
    except Exception as e:
        msg = tf("widgets/django_project_generator.py:r:116:14", e)
        log_fn(msg)
        show_toast(msg)
        return False

    log_fn(t("widgets/django_project_generator.py:r:121:11"))
    show_toast(t("widgets/django_project_generator.py:121:16"))
    return True


def copy_base_project_async(project_root: Path, log_fn, show_toast, on_done=None, force: bool = False, update: bool = False) -> None:
    """Version non bloquante de ``copy_base_project`` : la suppression
    (remplacement forcé) et la copie (``shutil.rmtree``/``shutil.copytree``)
    peuvent être coûteuses sur un gros projet — exécutées ici sur un thread
    d'arrière-plan (voir async_utils.run_async) pour ne jamais geler
    l'interface pendant l'opération.

    ``log_fn``/``show_toast`` restent appelés tels quels : ce sont déjà des
    callbacks GTK fournis par l'appelant (ex. TerminalPanel._log, qui
    utilise déjà GLib.idle_add en interne) — ``copy_base_project`` les
    invoque uniquement pour journaliser, jamais pour lire un widget, donc
    ils peuvent continuer à être appelés directement à l'intérieur de
    ``_work`` sans risque supplémentaire par rapport au comportement
    synchrone existant.

    ``on_done(ok: bool)`` est rappelé sur le thread GTK principal une fois
    la copie terminée (succès ou échec déjà loggé/affiché par
    ``copy_base_project`` lui-même) — ``copy_base_project`` elle-même
    reste inchangée (signature et comportement) pour ne rien casser côté
    appelant synchrone existant (widgets/control_panel.py)."""

    def _work():
        return copy_base_project(project_root, log_fn, show_toast, force=force, update=update)

    def _on_done(ok):
        if on_done is not None:
            on_done(ok)

    def _on_error(exc):
        msg = tf("widgets/django_project_generator.py:r:155:14", exc)
        log_fn(msg)
        show_toast(msg)
        if on_done is not None:
            on_done(False)

    run_async(_work, on_done=_on_done, on_error=_on_error)

