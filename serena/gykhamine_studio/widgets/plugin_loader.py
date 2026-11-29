"""Chargeur de plugins — widgets/plugin_loader.py

Un « plugin » du Panneau de contrôle est un simple fichier .py placé dans le
dossier plugins/ (config "plugins_dir", par défaut sous le dossier de travail
choisi au démarrage — voir config.apply_work_dir). Il suit EXACTEMENT le même
contrat que les dialogues déjà intégrés au Panneau de contrôle (Wireshark,
NMap, Polkit, Dconf, SELinux, Sudoers…) :

    class MonDialog(Gtk.Window):
        def __init__(self, parent=None, log_callback=None, on_open_in_editor=None):
            ...

N'importe lequel des fichiers widgets/*_dialog.py existants peut donc être
copié TEL QUEL dans le dossier plugins/ : aucune modification n'est requise
pour qu'il apparaisse comme un bouton et s'ouvre normalement.

Deux attributs de module, optionnels, affinent le rendu du bouton :

    PLUGIN_NAME   = "🦈 Mon Outil"   # libellé du bouton (sinon : nom du fichier)
    PLUGIN_DIALOG = MonDialog        # classe à instancier (sinon : auto-détectée
                                      # — la première classe du fichier héritant
                                      # de Gtk.Window)
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
import importlib.util
import inspect
import sys
import time
from pathlib import Path

import gi
from ..i18n import t
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from ..async_utils import run_async
from .plugin_install import list_entries, manifest_name, plugin_id, plugin_root

_PLUGIN_MODULE_PREFIX = "gscode_plugin_"
_counter = 0

# Package réel de l'app (ex: "gykhamine_studio.widgets") duquel proviennent
# les fichiers *_dialog.py utilisables tel quel comme plugins. Calculé
# dynamiquement à partir du propre __package__ de ce module (qui, lui, EST
# importé normalement dans la hiérarchie du paquet) plutôt que codé en dur,
# pour rester correct même si le paquet est un jour renommé.
_PARENT_PACKAGE = __package__ or "gykhamine_studio.widgets"


def get_plugins_dir(cfg: dict) -> Path:
    """Retourne le dossier plugins courant (créé au besoin). `cfg` est le
    dictionnaire renvoyé par get_config() du Panneau de contrôle."""
    from .. import config as _config  # import tardif : évite un cycle avec config.py
    default = str(_config.work_subdir("plugins", create=False))
    plugins_dir = Path((cfg or {}).get("plugins_dir") or default)
    try:
        plugins_dir.mkdir(parents=True, exist_ok=True)
    except Exception:
        signaler_erreur()
    return plugins_dir


def list_plugin_files(plugins_dir: Path):
    """Points d'entrée triés des plugins installés : un par dossier-plugin (plugin.json à sa racine) et un par ancien
    fichier .py posé à la racine ; fichiers privés (préfixés par _) ignorés."""
    return list_entries(plugins_dir)   # dossiers marqués plugin.json (point d'entrée) + anciens .py à la racine (plugin_install.py)


def default_display_name(path: Path) -> str:
    """Nom de bouton par défaut dérivé du nom de fichier (le nom du plugin),
    utilisé quand le fichier ne définit pas PLUGIN_NAME."""
    return plugin_id(path).replace("_", " ").replace("-", " ").strip().title()


def _prepare_root(root: Path) -> None:
    """Plugin-dossier : son dossier devient importable (import absolu entre ses modules) et ses modules déjà chargés sont
    oubliés, pour que la modification d'un de ses fichiers soit prise en compte sans redémarrer (comme pour le point d'entrée)."""
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None)
        try:
            if f and Path(f).resolve().is_relative_to(root.resolve()):
                sys.modules.pop(name, None)
        except (OSError, ValueError):
            signaler_erreur()


def load_plugin(path: Path):
    """Importe dynamiquement le fichier plugin.

    Retourne (classe_dialogue, nom_affiché, erreur). En cas d'échec (import
    cassé, aucune classe Gtk.Window trouvée…), classe_dialogue et nom_affiché
    valent None et erreur contient un message lisible : le bouton correspondant
    est alors affiché désactivé plutôt que de faire planter toute l'application.

    Le module est ré-importé à chaque appel (nom de module unique) afin que
    les modifications faites au fichier plugin soient prises en compte sans
    avoir à redémarrer l'application.
    """
    global _counter
    _counter += 1
    if plugin_root(path) != path:
        _prepare_root(plugin_root(path))
    mod_name = f"{_PLUGIN_MODULE_PREFIX}{_counter}_{int(time.time() * 1000)}"

    try:
        # Nom qualifié sous _PARENT_PACKAGE + module.__package__ ci-dessous :
        # sans ça, spec_from_file_location() charge le fichier comme un
        # module isolé, sans __package__ résoluble, et tout import relatif
        # du style « from ..config import ... » — utilisé par TOUS les
        # dialogues existants (Wireshark, NMap, Polkit…) que la docstring
        # de ce module invite pourtant à copier tel quel — lève alors
        # ImportError et le plugin est déclaré invalide, d'où un bouton
        # désactivé sans que la vraie cause soit visible pour l'utilisateur.
        spec = importlib.util.spec_from_file_location(
            f"{_PARENT_PACKAGE}.{mod_name}", path,
        )
        if spec is None or spec.loader is None:
            return None, None, t("widgets/plugin_loader.py:v:107:31")
        module = importlib.util.module_from_spec(spec)
        module.__package__ = _PARENT_PACKAGE
        sys.modules[spec.name] = module
        try:
            spec.loader.exec_module(module)
        finally:
            sys.modules.pop(spec.name, None)
    except Exception as e:
        sys.modules.pop(f"{_PARENT_PACKAGE}.{mod_name}", None)
        return None, None, f"{type(e).__name__}: {e}"

    dialog_cls = getattr(module, "PLUGIN_DIALOG", None)
    if dialog_cls is None:
        for _, obj in vars(module).items():
            if inspect.isclass(obj) and obj.__module__ == module.__name__ and issubclass(obj, Gtk.Window):
                dialog_cls = obj
                break

    if dialog_cls is None:
        return None, None, t("widgets/plugin_loader.py:v:127:27")

    display_name = getattr(module, "PLUGIN_NAME", None) or manifest_name(path) or default_display_name(path)
    return dialog_cls, display_name, None


def load_plugin_async(path: Path, on_done=None, on_error=None):
    """Variante asynchrone de `load_plugin` — le fichier plugin est un .py
    arbitraire fourni par l'utilisateur : son `exec_module` peut importer des
    bibliothèques lourdes ou exécuter du code de démarrage coûteux au niveau
    module, donc jamais sur le thread GTK. `on_done((dialog_cls, display_name,
    erreur))` est rappelé sur le thread principal avec exactement le triplet
    que retourne `load_plugin`."""
    return run_async(lambda: load_plugin(path), on_done=on_done, on_error=on_error)


def list_plugin_files_async(plugins_dir: Path, on_done=None, on_error=None):
    """Variante asynchrone de `list_plugin_files` (glob de répertoire) —
    utile quand `plugins_dir` peut être un dossier partagé volumineux."""
    return run_async(lambda: list_plugin_files(plugins_dir), on_done=on_done, on_error=on_error)
