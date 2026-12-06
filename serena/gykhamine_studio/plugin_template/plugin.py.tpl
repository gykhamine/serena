"""Point d'entrée du plugin (contrat de widgets/plugin_loader.py).

Le Panneau de contrôle importe ce fichier, lit PLUGIN_NAME / PLUGIN_DIALOG puis instancie la classe avec :
    PluginWindow(parent=<fenêtre principale>, log_callback=<journal du terminal>, on_open_in_editor=<ouvre un fichier dans l'éditeur>)

Ici rien d'autre qu'un branchement : toute la logique vit dans le paquet @PKG@/ (import absolu : le dossier du plugin est
ajouté à sys.path par le chargeur, et son nom est unique pour ne jamais entrer en collision avec un autre plugin).
Voir README.md.
"""
from __future__ import annotations

from @PKG@ import i18n as _i18n

try:   # ce fichier est chargé « dans » le paquet de l'application : l'import relatif donne la langue réellement active
    from ..i18n import current_language as _langue_hote
except Exception:   # lancé hors de l'application (tests, script) : la langue du système sert
    _langue_hote = None
_i18n.set_language_provider(_langue_hote)

from @PKG@.window import SimWindow as PluginWindow   # noqa: E402  (après le réglage de la langue)

PLUGIN_NAME = "🏎 " + _i18n.t("plugin_name")
PLUGIN_DIALOG = PluginWindow
