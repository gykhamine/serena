"""creation_projets — les types de projets que Serena sait créer, pour la page du serveur de fichiers.

Aucun gabarit ici : chaque type appelle le créateur déjà utilisé par les dialogues de Serena. Les imports de widgets/ sont
faits à la demande (le paquet widgets charge GTK).
Tests : tests/test_creation_projets.py
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

# type -> champs demandés en plus du nom
TYPES = {"dossier": (), "django": (), "agentgy": (), "plugin": ("desc",), "extension": ("desc",), "mobile": ("desc",), "gnome": ("uuid", "desc")}
_BASE_AGENTGY = Path(__file__).resolve().parent / "base_projects" / "agentgy"


class UuidInvalide(ValueError):
    pass


def types_disponibles() -> dict:
    """La plateforme agentgy n'est proposée que si son projet de base est présent dans l'installation."""
    return {cle: champs for cle, champs in TYPES.items() if cle != "agentgy" or _BASE_AGENTGY.is_dir()}


def _neuf(dest: Path, remplir) -> Path:
    """Crée `dest` (FileExistsError s'il existe) puis le remplit ; en cas d'échec, rien ne reste."""
    dest.mkdir()
    try:
        remplir(dest)
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    return dest


def creer(genre: str, projets: Path, nom: str, uuid: str = "", description: str = "", journal=lambda *a: None, message=lambda m: None, dans: Path | None = None) -> Path:
    """Crée le projet dans `projets`. ValueError : saisie refusée ; FileExistsError : déjà là ; RuntimeError : le créateur a échoué.
    `dans` (Django seulement) : dossier d'un projet existant où créer, au lieu d'un nouveau dossier.
    `journal(cle, *args)` : journal de l'assistance Django ; `message(texte)` : journal simple."""
    projets = Path(projets)
    if genre not in types_disponibles() or not nom:
        raise ValueError(genre)
    if dans and genre != "django":
        raise ValueError(genre)
    if genre == "dossier":
        return _neuf(projets / nom, lambda d: None)
    if genre == "django":
        if not (nom.isascii() and nom.isidentifier()):
            raise ValueError(nom)

        def django(dest):
            from .widgets import django_assistance as da
            sortie = []
            if da.lancer([sys.executable, "-m", "django", "startproject", nom, "."], dest, journal, sortie) != 0:
                raise RuntimeError("".join(sortie)[-600:].strip() or "django-admin startproject")
            da.completer_projet(dest / "manage.py", journal)

        if not dans:
            return _neuf(projets / nom, django)
        dans = Path(dans)
        if (dans / "manage.py").exists() or (dans / nom).exists():
            raise FileExistsError(str(dans / nom))
        django(dans)   # dossier de la personne : rien n'y est effacé, même en cas d'échec
        return dans
    if genre == "agentgy":
        def agentgy(dest):
            from .widgets.django_project_generator import copy_base_project
            if not copy_base_project(dest, message, message):
                raise RuntimeError("agentgy")

        return _neuf(projets / nom, agentgy)
    if genre == "plugin":
        from .widgets import plugin_creator
        return plugin_creator.creer(projets, nom, description=description)
    if genre == "mobile":
        from .widgets import mobile_creator
        return mobile_creator.creer(projets, nom, description=description)
    if genre == "extension":
        from .widgets import extension_creator
        return extension_creator.creer(projets, nom, description=description)
    from .widgets import gnome_extension_creator as gec
    if not gec.uuid_valide(uuid):
        raise UuidInvalide(uuid)
    return gec.creer(projets, uuid, nom, description)
