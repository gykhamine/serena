"""Signalement d'une exception qui était avalée (`except ...: pass`) : plus aucune erreur ne disparaît en silence.

Deux fonctions, à appeler dans un `except` ; le lieu (fichier:ligne fonction) est déduit de l'appelant, aucun argument à fournir.
- `signaler_erreur()` : erreur inattendue. Traceback complet au terminal et à la Console applicative (global_log écrit sur stdout, dupliqué par
  la console), même texte dans logs/studio.log (global_log), et une notification courte (notifier).
- `journaliser_erreur()` : cas conservés silencieux (essai d'import facultatif, erreur attendue, chemin de signalement lui-même). Écrit
  seulement dans logs/studio.log, en arrière-plan : ni notification, ni terminal, ni Console.
Une même erreur au même endroit n'est écrite qu'une fois par _PAUSE secondes (boucles, callbacks de dessin) ; les répétitions sont comptées.
Ce module n'importe rien du projet au chargement (aucun cycle possible) et ne lève jamais : un échec va sur stderr."""
import os, sys, threading, time, traceback
from datetime import datetime

_PAUSE = 30.0
_vus: dict = {}                 # (fichier, ligne, type) -> [heure du dernier envoi, répétitions tues]
_garde = threading.local()      # réentrance : un signalement qui échoue ne doit pas se signaler lui-même


def signaler_erreur():
    _traiter(sys._getframe(1), True)


def journaliser_erreur():
    _traiter(sys._getframe(1), False)


def _traiter(f, bruyant):
    exc = sys.exc_info()[1]
    if exc is None or getattr(_garde, "actif", False):
        return
    _garde.actif = True
    try:
        lieu = f"{os.path.basename(f.f_code.co_filename)}:{f.f_lineno} {f.f_code.co_name}"
        vu = _vus.setdefault((f.f_code.co_filename, f.f_lineno, type(exc).__name__), [0.0, 0])
        if time.monotonic() - vu[0] < _PAUSE:
            vu[1] += 1
            return
        reps, vu[0], vu[1] = vu[1], time.monotonic(), 0
        suite = f" (+{reps} répétitions)" if reps else ""
        texte = f"[Exception ignorée{'' if bruyant else ', journal seul'}] {lieu}{suite}\n{traceback.format_exc()}"
        if bruyant:
            from .config import global_log
            from .i18n import tf
            global_log(texte)
            _notifier(tf("erreurs.py:notif", lieu, type(exc).__name__, str(exc)[:120]))
        else:
            _ecrire(texte)
    except Exception:  # le signalement ne doit jamais casser l'appelant : dernier recours, stderr
        sys.stderr.write("[erreurs.py] signalement impossible :\n" + traceback.format_exc())
    finally:
        _garde.actif = False


def journaliser_texte(texte):
    """Écrit un message (pas une exception) dans logs/studio.log, sans jamais lever."""
    try:
        _ecrire(texte)
    except Exception:
        sys.stderr.write("[erreurs.py] journal impossible :\n" + traceback.format_exc())


def _ecrire(texte):
    """Ajoute `texte` à logs/studio.log (même fichier et même format que database.log_to_file)."""
    from .config import DEFAULT_CONFIG
    chemin = DEFAULT_CONFIG["log_file_path"]
    try:
        os.mkdir(os.path.dirname(chemin))   # NON récursif : ne fabrique jamais la racine du dossier de travail
    except FileExistsError:
        pass
    except OSError:
        return   # dossier de travail absent (disque pas monté…) : pas de journal sur disque, et surtout pas de dossier ~/Gykhamine en mémoire vive
    from .journal_fichier import ouvrir
    with ouvrir(chemin) as fichier:
        fichier.write(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {texte}\n")


def _notifier(msg):
    """Notification système ; hors du fil principal, le toast de repli GTK doit passer par la boucle principale."""
    from gi.repository import GLib
    from .notifications import notifier
    if threading.current_thread() is threading.main_thread():
        notifier(msg)
    else:
        GLib.idle_add(lambda: (notifier(msg), False)[1])
