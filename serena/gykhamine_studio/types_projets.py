"""types_projets — type d'un projet et sa couleur, communs au Serena Hub et au serveur de fichiers. Bibliothèque standard uniquement."""
from __future__ import annotations

import json
from pathlib import Path

TYPES = ("serena", "plugin", "extension", "mobile", "gtk", "django", "blackops", "api", "projet")
COULEURS = {"serena": "#e0b030", "plugin": "#a67bd1", "extension": "#e69138", "mobile": "#e0679f", "gtk": "#5b9dd9",    # mêmes teintes que les cartes (styles.py)
            "django": "#57b36a", "api": "#d9625b", "blackops": "#2ecc9a", "projet": "#8a929a"}


def type_projet(racine) -> str:
    """Type de carte deviné d'après le contenu du projet ; « projet » si rien ne le désigne."""
    r = Path(racine)
    if (r / "plugin.json").is_file():
        return "plugin"
    if (r / "extension.json").is_file() or (r / "extension.py").is_file():
        return "extension"
    if (r / "mobile.json").is_file():
        return "mobile"
    if (r / "manage.py").is_file():
        return "django"
    if (r / ".gscode_gtk.json").is_file():
        return "gtk"
    return "projet"


def type_carte(racine) -> str:
    """Type affiché : celui de deploy/hub.json (ce que le Serena Hub montre), sinon deviné d'après le contenu."""
    try:
        type_ = json.loads((Path(racine) / "deploy" / "hub.json").read_text(encoding="utf-8"))["type"]
        if type_ in TYPES:
            return type_
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return type_projet(racine)
