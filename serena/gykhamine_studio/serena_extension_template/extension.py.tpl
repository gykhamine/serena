"""Point d'entrée de l'extension (contrat de extensions.py : activate(api) obligatoire, deactivate() facultatif).

Serena charge ce fichier comme un PAQUET (le dossier de l'extension) : les imports relatifs (`from .core import …`) fonctionnent.
Ici rien d'autre que du branchement ; la logique vit dans core/ (pur Python) et features/ (liaisons avec Serena). Voir README.md.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from .core import i18n, persist, summary
from .core.i18n import t
from .core.model import merge_settings
from .features import commands, events

_etat: dict = {}   # ce qu'il faut pour deactivate() ; recréé à chaque (re)chargement puisque le module est réimporté


def _manifeste(dossier: Path) -> dict:
    try:
        return json.loads((dossier / "extension.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _brancher_ui(api, journal):
    """(refresh, tick) du bouton ; sans GTK ou sans zone : des fonctions vides, l'extension continue."""
    try:
        from .features import ui
        return ui.attach(api, journal, t)
    except Exception as e:   # ImportError hors application, ou toute autre erreur d'interface
        api.log(t("log.ui_failed", e))
        return (lambda hot=False: None), (lambda: None)


def activate(api) -> None:
    i18n.set_language_provider(lambda: api.config.get("language"))
    reglages = merge_settings(_manifeste(api.path).get("settings"), api.storage.get("settings"))
    journal = persist.load(api.storage, reglages)

    # Une session d'un lancement précédent est archivée ; si un projet est déjà ouvert (extension chargée après lui), on repart dessus.
    racine = getattr(api.app, "project_root", None)
    if racine:
        journal.open_project(str(racine), Path(str(racine)).name)
    else:
        journal.close_project()

    refresh, ui_tick = _brancher_ui(api, journal)
    enregistrer = lambda: persist.save(api.storage, journal)

    events.subscribe(api, journal, lambda: refresh(hot=True))
    commands.register(api, journal, reglages, t, refresh, enregistrer)
    if reglages["demo_wrap"]:
        from .features import demo_wrap
        demo_wrap.attach(api, journal, t)

    secondes = [0]

    def tick():   # 1 Hz sur le thread GTK : éteint le bouton, sauvegarde périodiquement. Ne jamais renvoyer False (cela arrêterait la minuterie).
        ui_tick()
        secondes[0] += 1
        if secondes[0] % reglages["autosave_s"] == 0:
            enregistrer()
    api.timeout(1000, tick)

    refresh()
    _etat.update(journal=journal, enregistrer=enregistrer)
    api.log(t("log.ready", summary.short_text(journal, t)))


def deactivate() -> None:
    """Appelé à la désactivation / à la fermeture. Tout ce qui a été enregistré via `api` est retiré par l'hôte ; ici : sauvegarde + ménage."""
    enregistrer = _etat.pop("enregistrer", None)
    if enregistrer:
        enregistrer()
    # Rechargement à chaud : l'hôte actuel oublie aussi les sous-modules ; ce ménage est conservé pour les hôtes plus anciens (sans lui, une
    # modification de core/ ou features/ ne serait pas vue au rechargement).
    for nom in [n for n in sys.modules if n.startswith(__name__ + ".")]:
        sys.modules.pop(nom, None)
