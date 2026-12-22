"""deploy_hub — ajoute le dossier `deploy/` (fiche Serena Hub) à un projet, AVANT son commit sur GitHub, GitLab, Gitea ou un serveur Git (module pur, sans GTK ni réseau).

Le Serena Hub (serena_hub.py) lit, sur le dépôt GitHub, ce dossier OPTIONNEL à la racine :
    deploy/
      hub.json          {"nom", "version", "date", "type", "developpeur", "compte", "logo": "logo.png", "captures": []}
      description.txt   la description affichée sur la carte
      logo.png          (à déposer par l'utilisateur) l'image principale de la carte
      <captures>        (à déposer) les images de démonstration, citées dans « captures » de hub.json

`creer()` pose seulement ce qui peut être écrit sans images : hub.json (pré-rempli d'après le projet) et description.txt. Les images se déposent
ensuite dans deploy/ à la main. Rien d'existant n'est JAMAIS écrasé : un second appel ne complète que ce qui manque.
Tests : tests/test_deploy_hub.py
"""
from __future__ import annotations

import json
import os
import re
import tempfile
from datetime import date
from pathlib import Path

from . import github_source
from .i18n import t
from .serena_hub import TYPES

K = "deploy_hub.py:"
DOSSIER = "deploy"
FICHIERS = ("hub.json", "description.txt", "LISEZMOI.md")   # LISEZMOI.md : le contrat, à côté du gabarit
_IGNORE = {"deploy", "deploy/", "/deploy", "/deploy/", "deploy/*", "/deploy/*", "**/deploy", "**/deploy/"}


def type_projet(racine) -> str:
    """Type de carte deviné d'après le contenu du projet (voir serena_hub.TYPES) ; « projet » si rien ne le désigne."""
    r = Path(racine)
    if (r / "plugin.json").is_file():
        return "plugin"
    if (r / "extension.json").is_file() or (r / "extension.py").is_file():
        return "extension"
    if (r / "manage.py").is_file():
        return "django"
    if (r / ".gscode_gtk.json").is_file():
        return "gtk"
    return "projet"


def compte_origine(racine) -> str:
    """Compte du dépôt distant « origin » du projet (d'après .git/config), sinon « »."""
    try:
        texte = (Path(racine) / ".git" / "config").read_text(encoding="utf-8", errors="replace")
        m = re.search(r'\[remote "origin"\][^\[]*?\burl\s*=\s*(\S+)', texte)
        return github_source.parse(m.group(1)).owner if m else ""
    except (OSError, ValueError):
        return ""


def contenu_hub(racine, developpeur: str = "") -> dict:
    """hub.json initial : le nom du dossier du projet, version 0.1.0, la date du jour, le type deviné."""
    type_ = type_projet(racine)
    return {"nom": Path(racine).resolve().name, "version": "0.1.0", "date": date.today().isoformat(),
            "type": type_ if type_ in TYPES else "projet", "developpeur": developpeur, "compte": compte_origine(racine),
            "logo": "logo.png", "captures": []}


def ignore_par_gitignore(racine) -> bool:
    """Vrai si le .gitignore de la racine écarte le dossier deploy/ : le hub ne le verrait jamais sur GitHub."""
    try:
        lignes = (Path(racine) / ".gitignore").read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return False
    return any(l.strip() in _IGNORE for l in lignes)


def _ecrire(chemin: Path, texte: str) -> None:
    """Écriture atomique : jamais de fichier tronqué."""
    fd, tmp = tempfile.mkstemp(dir=chemin.parent, prefix=".deploy_", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(texte)
        os.replace(tmp, chemin)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def creer(racine, developpeur: str = "") -> dict:
    """Crée <racine>/deploy/ avec hub.json et description.txt, SANS rien écraser.
    Retourne {"dossier": Path, "crees": [noms créés], "presents": [noms déjà là], "ignore": bool (deploy/ écarté par .gitignore)}.
    Lève NotADirectoryError (racine invalide) ou FileExistsError (un FICHIER nommé deploy bloque le dossier)."""
    base = Path(racine)
    if not base.is_dir():
        raise NotADirectoryError(str(base))
    d = base / DOSSIER
    if d.exists() and not d.is_dir():
        raise FileExistsError(t(K + "fichier_bloque"))
    d.mkdir(exist_ok=True)
    contenus = {"hub.json": json.dumps(contenu_hub(base, developpeur), ensure_ascii=False, indent=2) + "\n",
                "description.txt": t(K + "description").format(base.resolve().name) + "\n",
                "LISEZMOI.md": t(K + "contrat").format(", ".join(TYPES)) + "\n"}
    crees, presents = [], []
    for nom in FICHIERS:
        f = d / nom
        if f.exists():
            presents.append(nom)
        else:
            _ecrire(f, contenus[nom])
            crees.append(nom)
    return {"dossier": d, "crees": crees, "presents": presents, "ignore": ignore_par_gitignore(base)}
