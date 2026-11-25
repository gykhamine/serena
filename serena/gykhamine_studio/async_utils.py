"""Utilitaires asynchrones communs — Serena
===========================================================
Un seul point d'entrée pour lancer un travail bloquant (lecture disque,
parsing, scan récursif de répertoire, appel réseau...) sur un thread
d'arrière-plan sans jamais geler la boucle GTK principale, puis faire
revenir son résultat sur le thread principal via GLib.idle_add — c'est
EXACTEMENT le patron déjà utilisé ponctuellement ailleurs dans l'app
(ex. widgets/block_editor_view.py, fonction interne ``_bg_parse`` +
``GLib.idle_add``), généralisé ici pour être réutilisé partout plutôt
que réinventé à chaque fois (§4 du cahier : ne jamais dupliquer un
mécanisme).

Règle d'usage : `work()` ne doit JAMAIS toucher un widget GTK (il tourne
sur un thread qui n'est pas celui de l'interface — GTK n'est pas
thread-safe). Il ne doit faire que de l'I/O et/ou du calcul pur
(lecture de fichier, parsing, scan de répertoire...) et renvoyer un
résultat simple (str, list, dict...). Toute mise à jour de widgets se
fait ensuite dans `on_done`/`on_error`, rappelés automatiquement sur le
thread principal.
"""
from __future__ import annotations
import threading

from gi.repository import GLib
from .i18n import tf


def run_async(work, on_done=None, on_error=None, log=None):
    """Exécute `work()` (sans argument) sur un thread daemon dédié.

    - `on_done(result)` est rappelé sur le thread GTK principal si
      `work()` s'est terminé sans exception — c'est là, et seulement
      là, que du code peut toucher des widgets GTK.
    - `on_error(exc)` est rappelé sur le thread GTK principal si
      `work()` a levé une exception ; à défaut, l'erreur est journalisée
      via `log` (ou affichée sur stderr) — jamais silencieusement
      perdue.

    Retourne le `threading.Thread` déjà démarré (l'appelant peut le
    garder en référence, par ex. pour ignorer un résultat devenu
    obsolète si une nouvelle opération a été relancée entre-temps)."""

    def _runner():
        try:
            result = work()
        except Exception as exc:  # noqa: BLE001 — toute erreur doit remonter, jamais avalée
            def _fail(exc=exc):  # `exc` est supprimé à la sortie du except : le lier ici, sinon NameError
                if on_error is not None:
                    on_error(exc)
                elif log is not None:
                    log(tf("async_utils.py:r:50:24", type(exc).__name__, exc))
                else:
                    print(f"❌ Erreur tâche asynchrone : {type(exc).__name__} — {exc}")
                return False
            GLib.idle_add(_fail)
            return

        def _ok():
            if on_done is not None:
                on_done(result)
            return False
        GLib.idle_add(_ok)

    t = threading.Thread(target=_runner, daemon=True)
    t.start()
    return t


def run_async_with_progress(work, on_progress=None, on_done=None, on_error=None, log=None):
    """Variante de `run_async` pour un travail qui rapporte sa PROGRESSION
    en cours de route (ex. updater.py: `progress_cb`) plutôt qu'un unique résultat
    final — jusqu'ici recopié à la main à chaque appelant sous la forme
    `log_cb=lambda m: GLib.idle_add(self._label.set_text, m)` (avant ce module) : centralisé ici pour ne pas
    dupliquer ce petit mécanisme une fois de plus (§4).

    `work(report)` reçoit une fonction `report(*args, **kwargs)` qu'il peut
    appeler autant de fois qu'il veut PENDANT l'exécution sur le thread
    d'arrière-plan ; chaque appel est automatiquement remis sur le thread
    GTK principal comme `on_progress(*args, **kwargs)` (jamais un appel
    direct depuis le thread d'arrière-plan). `on_done`/`on_error`/`log` se
    comportent exactement comme dans `run_async` (rappelés une seule fois,
    à la toute fin, avec le résultat final ou l'exception).

    Retourne le `threading.Thread` déjà démarré, comme `run_async`."""

    def _report(*args, **kwargs):
        def _emit():
            if on_progress is not None:
                on_progress(*args, **kwargs)
            return False
        GLib.idle_add(_emit)

    def _work():
        return work(_report)

    return run_async(_work, on_done=on_done, on_error=on_error, log=log)


class StaleGuard:
    """Jeton de fraîcheur simple : évite qu'une tâche async lancée puis
    « dépassée » (l'utilisateur a rouvert un autre fichier / rafraîchi
    l'arbre entre-temps) vienne écraser un état plus récent quand elle
    se termine enfin. Usage :

        guard = self._scan_guard = StaleGuard()
        def _work():
            return scan(...)
        def _done(result, _g=guard):
            if _g.stale:
                return  # une opération plus récente a déjà pris le relais
            ...applique result aux widgets...
        run_async(_work, on_done=_done)

    ATTENTION : remplacer `self._scan_guard` par un nouveau `StaleGuard()`
    n'invalide PAS implicitement l'ancien objet — l'ancien guard, s'il est
    encore référencé par un `on_done`/`on_error` en vol (via `_g=guard`),
    reste avec `stale=False` pour toujours si personne n'appelle
    explicitement `prev_guard.invalidate()` avant de le remplacer. Tout
    appelant DOIT donc faire :

        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = self._scan_guard = StaleGuard()

    Oublier cet appel explicite recrée exactement la race condition que
    `StaleGuard` est censé éviter (deux scans qui se chevauchent
    peuvent alors tous les deux appliquer leur résultat aux widgets,
    dans un ordre non déterministe, si le thread le plus récent est très
    rapide et se termine avant qu'on ait pu invalider l'ancien)."""
    __slots__ = ("stale",)

    def __init__(self):
        self.stale = False

    def invalidate(self):
        self.stale = True


# ── Construction d'interface par tranches (listes longues) ─────────────────
def chunked(budget_ms: float = 8.0):
    """Décorateur : la méthode devient un GÉNÉRATEUR dont chaque `yield` marque un point où l'on peut
    rendre la main à GTK. Le corps s'exécute par tranches d'au plus `budget_ms` (la première tout de
    suite, les suivantes à chaque passage de la boucle GTK) : une liste de centaines de boutons ne gèle
    plus l'interface, et les premiers éléments apparaissent immédiatement.

    Un nouvel appel de la même méthode sur le même objet annule le précédent (générateur fermé) — la
    méthode doit donc commencer par vider ce qu'elle remplit, comme le font déjà les `_rebuild_*`.
    Doit être appelée sur le thread GTK ; ne rien attendre de COMPLET au retour de l'appel."""
    import functools
    import time

    def deco(fn):
        attr = f"_chunk_job_{fn.__name__}"

        @functools.wraps(fn)
        def wrapper(self, *args, **kwargs):
            prev = getattr(self, attr, None)
            if prev is not None:
                prev["gen"].close()  # tranche en attente : abandonnée
            job = {"gen": fn(self, *args, **kwargs)}
            setattr(self, attr, job)

            def _slice():
                if getattr(self, attr, None) is not job:
                    return False
                deadline = time.monotonic() + budget_ms / 1000.0
                gen = job["gen"]
                try:
                    while time.monotonic() < deadline:
                        next(gen)
                except StopIteration:
                    return False
                return True  # reste du travail : repasser à la prochaine boucle libre

            if _slice():
                GLib.idle_add(_slice, priority=GLib.PRIORITY_DEFAULT_IDLE)
        return wrapper
    return deco
