"""Gestionnaire de réduction des dialogues — Serena
===========================================================
Constat (cahier des charges) : fermer un dialogue (✕) DÉTRUIT sa
fenêtre GTK — si une tâche de fond dépend de ses widgets (ex. mise à
jour d'un label une fois une inférence IA terminée), la fermer en
cours de route casse cette tâche. Or l'utilisateur doit pouvoir
lancer une inférence longue puis retourner travailler ailleurs sans
être bloqué par une fenêtre modale/toujours-au-premier-plan.

Solution appliquée ici, UN SEUL module, branché à UN SEUL endroit
(config._install_failsafe_close_bar — la fabrique déjà utilisée par
TOUS les dialogues de l'app pour poser leur bouton « ✕ Fermer »,
directement ou via enable_window_controls) plutôt que de modifier
chacun des dialogues un par un (§4 : ne jamais dupliquer un
mécanisme) :

- Un bouton « 🗕 Réduire » est copié à côté du bouton « ✕ Fermer »
  existant sur CHAQUE dialogue de l'app, automatiquement.
- Réduire une fenêtre ne la détruit pas : `set_visible(False)`
  seulement — le code Python (threads, callbacks GLib.idle_add en
  attente, état interne du widget...) continue de tourner à
  l'identique, exactement comme s'il était resté ouvert mais caché.
- La fenêtre réduite est ajoutée à un registre global, affiché comme
  une petite barre des tâches (MinimizedDialogsBar, montée dans la
  barre de statut de app.py) : un clic la restaure pile où elle en
  était (aucun état perdu, aucune tâche interrompue).

NOTE (async_utils) : ce module ne fait AUCUNE E/S disque, appel réseau ou
sous-processus — uniquement de la manipulation de widgets GTK en mémoire
(set_visible/present/close/destroy) et un registre Python (liste
_minimized). Rien ici ne peut geler la boucle GTK ; aucune conversion
run_async n'est donc pertinente. Ce module est d'ailleurs précisément
celui qui permet à l'utilisateur de mettre de côté un dialogue dont le
travail de fond (inférence IA, écriture, scan...) continue ailleurs SANS
être interrompu par la fermeture de sa fenêtre — un rôle complémentaire à
async_utils.run_async, pas concurrent.
"""
from __future__ import annotations
from .erreurs import signaler_erreur
from .i18n import t

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .ui_icons import set_icon_label


_minimized: list[dict] = []   # [{"window":, "title":, "icon":}, ...]
_listeners: list = []         # callables notifiés à chaque changement


def _notify():
    for cb in list(_listeners):
        try:
            cb()
        except Exception:
            from .config import _log_swallowed
            _log_swallowed("écouteur de la barre des réduits")


def add_listener(cb):
    """S'abonne aux changements de la liste des dialogues réduits —
    utilisé par MinimizedDialogsBar pour se reconstruire automatiquement
    à chaque réduction/restauration/fermeture définitive."""
    _listeners.append(cb)


def remove_listener(cb):
    try:
        _listeners.remove(cb)
    except ValueError:
        signaler_erreur()


def _infer_title(window) -> str:
    """Devine un intitulé lisible pour `window` sans exiger que chaque
    dialogue en fournisse un explicitement (ils sont ~40 dans l'app) :
    reprend le titre déjà posé par enable_window_controls() dans la
    barre d'en-tête (Adw.HeaderBar → titre widget), sinon le titre GTK
    natif, sinon le nom de la classe en dernier recours."""
    try:
        header = window.get_titlebar()
        if header is not None and hasattr(header, "get_title_widget"):
            tw = header.get_title_widget()
            if isinstance(tw, Gtk.Label):
                label = tw.get_label()
                if label:
                    return label
    except Exception:
        signaler_erreur()
    try:
        t = window.get_title()
        if t:
            return t
    except Exception:
        signaler_erreur()
    return type(window).__name__


def minimize(window, title=None, icon="🗕"):
    """Réduit `window` : cache l'interface GTK sans la détruire. Le
    travail en arrière-plan (inférence IA, scan, écriture fichier...)
    déjà lancé par ce dialogue continue normalement."""
    entry = {"window": window, "title": title or _infer_title(window), "icon": icon}
    _minimized.append(entry)
    from . import config as _cfg
    slot, park = getattr(window, "_gy_stack_slot", None), _cfg._STACK_HOST.get("park_slot")
    if slot is not None and park is not None:
        park(slot)  # dialogue routé dans le stack : retour à l'interface principale, page conservée
    else:
        window.set_visible(False)
    _notify()


def restore(entry: dict):
    """Réaffiche une fenêtre précédemment réduite, exactement dans
    l'état où elle avait été laissée."""
    try:
        _minimized.remove(entry)
    except ValueError:
        signaler_erreur()
    window = entry["window"]
    from .config import bring_stack_dialog_to_front
    if not bring_stack_dialog_to_front(window):  # page du stack retrouvée → réaffichée dans l'interface principale
        window.set_visible(True)
        window.present()
    _notify()


def discard(entry: dict):
    """Ferme réellement (détruit) un dialogue réduit depuis la barre des
    tâches — seul endroit où une réduction se termine par une vraie
    fermeture, à la demande explicite de l'utilisateur."""
    try:
        _minimized.remove(entry)
    except ValueError:
        signaler_erreur()
    window = entry["window"]
    window._gy_force_close = True   # fermeture demandée explicitement : un terminal « keep_on_close » doit vraiment s'arrêter
    from .config import _close_hidden_window
    try:
        (getattr(window, "_gy_close", None) or _close_hidden_window)(window)
    except Exception:
        try:
            window.destroy()
        except Exception:
            from .config import _log_swallowed
            _log_swallowed("fermeture d'un dialogue réduit")
    _notify()


def list_minimized() -> list[dict]:
    return list(_minimized)


def discard_all():
    """Ferme réellement (détruit) TOUS les dialogues actuellement réduits
    d'un coup — branché sur le bouton « Tout fermer » de la barre des
    réduits. Réutilise discard() entrée par entrée (même chemin de
    fermeture que le ✕ individuel, y compris le filet de sécurité
    _close_hidden_window), sur une copie de la liste pour ne pas la
    modifier pendant qu'on la parcourt."""
    for entry in list_minimized():
        discard(entry)


def forget_window(window):
    """Retire `window` du registre sans la toucher — à appeler si une
    fenêtre réduite est détruite par un autre chemin que discard()
    (ex. fermeture programmatique), pour ne pas laisser une entrée morte
    dans la barre des tâches."""
    global _minimized
    before = len(_minimized)
    _minimized = [e for e in _minimized if e["window"] is not window]
    if len(_minimized) != before:
        _notify()


def install_minimize_button(window, bar: Gtk.Box, title=None):
    """Copie le bouton « ✕ Fermer » déjà posé par
    config._install_failsafe_close_bar() dans la même barre `bar`, sous
    la forme d'un bouton « 🗕 Réduire » câblé sur minimize() ci-dessus
    plutôt que sur window.close()/destroy(). Même style (icône + label,
    classe CSS "flat") pour rester visuellement cohérent."""
    btn = Gtk.Button(icon_name="go-down-symbolic")
    btn.add_css_class("flat")
    btn.set_tooltip_text(
        t("dialog_manager.py:180:8"))
    btn.connect("clicked", lambda *_: minimize(window, title))
    bar.prepend(btn)
    return btn


class MinimizedDialogsBar(Gtk.Box):
    """Bande façon barre des tâches : liste les dialogues actuellement
    réduits, pour les récupérer d'un clic pile où ils avaient été
    laissés. Montée une seule fois dans app.py (barre de statut), se
    reconstruit automatiquement à chaque changement via add_listener()
    — jamais besoin d'être rafraîchie manuellement par l'appelant."""

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.add_css_class("minimized-dialogs-bar")
        self.set_visible(False)
        add_listener(self._rebuild)
        self._rebuild()

    def _rebuild(self):
        child = self.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self.remove(child)
            child = nxt

        entries = list_minimized()
        self.set_visible(bool(entries))

        if entries:
            btn_close_all = Gtk.Button(icon_name="edit-clear-all-symbolic")
            btn_close_all.add_css_class("flat")
            btn_close_all.set_tooltip_text(t("dialog_manager.py:207:12"))
            btn_close_all.connect("clicked", lambda *_: discard_all())
            self.append(btn_close_all)

        for entry in entries:
            chip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
            chip.add_css_class("minimized-dialog-chip")

            btn_restore = Gtk.Button()
            set_icon_label(btn_restore, entry["icon"], entry["title"], spacing=4)
            btn_restore.add_css_class("flat")
            btn_restore.set_tooltip_text(t("dialog_manager.py:217:42"))
            btn_restore.connect("clicked", lambda _b, e=entry: restore(e))
            chip.append(btn_restore)

            btn_close = Gtk.Button(icon_name="window-close-symbolic")
            btn_close.add_css_class("flat")
            btn_close.set_tooltip_text(t("dialog_manager.py:223:40"))
            btn_close.connect("clicked", lambda _b, e=entry: discard(e))
            chip.append(btn_close)

            self.append(chip)
