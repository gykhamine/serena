"""Rétractation de l'explorateur de fichiers en fin d'interaction — UN SEUL endroit.

Règle : tout ce qui s'ouvre depuis l'explorateur (dialogue, sélecteur natif, fiche, livre, « ouvrir avec », build, déploiement…)
le replie dès que l'interaction est finie, annulation comprise. Deux pièces :

1. `origine(fn)` : marque « le File Panel est l'origine » (horodatage lu par app/shell.py::_stack_make_slot) AVANT l'ouverture. Le
   repérage par le focus ne suffisait pas : après un sélecteur natif, un menu contextuel ou un import lent, le focus n'est plus dans
   la colonne et la page du dialogue n'était pas rattachée à l'explorateur -> rien ne le repliait à la fermeture.
2. `retracter_a_la_fermeture(fenetre)` : à la destruction de la fenêtre (fermeture réelle d'un dialogue routé comprise), le panneau se replie
   — filet indépendant du marquage ci-dessus. Planifié (idle), avec la garde de _retract_origin : jamais si un dialogue ou une autre
   vue est au premier plan."""
import functools
import time

from gi.repository import GLib

from ...erreurs import signaler_erreur

FENETRE_ORIGINE = 6.0  # s : un dialogue créé moins de 6 s après une action de l'explorateur lui est rattaché (voir shell.py)


def marquer_origine():
    """Horodate la dernière action de l'explorateur (lu par _stack_make_slot)."""
    try:
        from ...config import _STACK_HOST
        app = _STACK_HOST.get("app")
        if app is not None:
            app._fp_stamp = time.monotonic()
    except Exception:
        signaler_erreur()


def origine(fn):
    """Décorateur : la méthode ouvre quelque chose depuis l'explorateur -> il en devient l'origine."""
    @functools.wraps(fn)
    def _w(self, *a, **k):
        marquer_origine()
        return fn(self, *a, **k)
    return _w


def retracter():
    """Replie l'explorateur (garde de _retract_origin : jamais si un dialogue/une autre vue est affichée)."""
    try:
        from ...config import _STACK_HOST
        app = _STACK_HOST.get("app")
        if app is not None:
            GLib.idle_add(lambda: app._retract_origin("filepanel") and False)
    except Exception:
        signaler_erreur()


def retracter_a_la_fermeture(fenetre):
    """Replie l'explorateur quand `fenetre` est détruite (fermeture réelle) ; retourne `fenetre`."""
    fenetre.connect("destroy", lambda *_: retracter())
    return fenetre
