"""Module généré automatiquement depuis gy.py"""
from .i18n import t, tf
from .erreurs import journaliser_erreur, journaliser_texte
import os, sys, re, shutil, subprocess, json, hashlib, time, sqlite3, requests, threading, io, tempfile
from collections import deque
from pathlib import Path
from datetime import datetime
from .docker_support import DEFAULTS as DOCKER_DEFAULTS
from .gy_machine import dossier_travail_defaut, lever_verrou

#  GLOBAL LOGGER SYSTEM (Centralisation des erreurs)
# ═══════════════════════════════════════════════════════════════════════
_global_log_callbacks = []

# Sortie pty -> texte affichable dans un Gtk.TextBuffer (partagé entre
# terminal_tty.py et widgets/eggs_produce_dialog.py — un pty se comporte
# comme un vrai terminal et émet des séquences ANSI/CSI/OSC (couleurs,
# style) et des \r de réécriture de ligne, qu'un TextBuffer n'interprète
# pas et affiche tels quels (charabia). Voir obligation_pour_les_ia_avant_
# de_commencer.txt : SORTIE PTY BRUTE DANS UN TEXTVIEW (2026-09-24).
_ANSI_ESCAPE_RE = re.compile(r"\x1b(?:\[[0-9;?]*[ -/]*[@-~]|\][^\x07]*(?:\x07|\x1b\\)|[@-Z\\-_])")
_PTY_CTRL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")  # garde \t et \n


def clean_pty_output(text: str) -> str:
    """Retire les séquences ANSI et les caractères de contrôle d'une sortie
    pty ; \\r (retour au début de ligne dans un vrai terminal) devient \\n
    pour que chaque mise à jour reste une ligne lisible dans un TextView
    qui ne réécrit pas sur place."""
    text = _ANSI_ESCAPE_RE.sub("", text)
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    return _PTY_CTRL_RE.sub("", text)


def register_logger(callback):
    """Permet au TerminalPanel de s'enregistrer pour recevoir les logs"""
    if callback not in _global_log_callbacks:
        _global_log_callbacks.append(callback)


# ═══════════════════════════════════════════════════════════════════════
#  COMPTEUR DE TOKENS IA — écouteurs (widget barre de navigation)
# ═══════════════════════════════════════════════════════════════════════
# Même principe que _global_log_callbacks ci-dessus : database.record_token_usage
# (source unique de vérité, persistée en SQLite) notifie ici à chaque appel IA
# comptabilisé, pour que le widget de la headerbar se mette à jour immédiatement
# sans avoir à interroger la base en boucle.
_token_usage_listeners = []

def register_token_listener(callback):
    """Le widget compteur de tokens (headerbar) s'enregistre ici pour recevoir
    en direct chaque mise à jour de consommation."""
    if callback not in _token_usage_listeners:
        _token_usage_listeners.append(callback)

def notify_token_listeners(data: dict):
    for cb in list(_token_usage_listeners):
        try:
            cb(data)
        except Exception as e:
            print(f"⚠️ Erreur dans notify_token_listeners: {type(e).__name__} - {e}", flush=True)

def global_log(message: str):
    """Écrit le message dans tous les loggers enregistrés ET dans la console"""
    print(message) # Fallback console
    for cb in _global_log_callbacks:
        try:
            cb(message)
        except Exception as e:
            print(f"⚠️ Erreur dans global_log: {type(e).__name__} - {e}", flush=True)


# ═══════════════════════════════════════════════════════════════════════
#  CONSOLE APPLICATIVE — capture RÉELLE de stdout/stderr du processus
# ═══════════════════════════════════════════════════════════════════════
# Différence avec global_log() ci-dessus : global_log() ne reçoit que les
# messages que le code de l'appli lui envoie explicitement. Beaucoup de
# sorties n'y passent jamais — print() isolés oubliés dans le code,
# tracebacks Python non interceptés, avertissements émis directement par
# GTK/PyGObject/les libs tierces ("Gtk-WARNING **", "Fontconfig error"...).
# Ces sorties ne vont que sur stdout/stderr : visibles dans un terminal,
# mais perdues (aveugles) quand l'appli est lancée depuis GNOME (icône /
# fichier .desktop), qui n'a aucun terminal attaché.
#
# On intercepte donc directement sys.stdout/sys.stderr eux-mêmes, le plus
# tôt possible au démarrage (voir install_console_capture, appelé depuis
# __init__.py avant même l'import de app.py), pour que la fenêtre "Console
# applicative" (bouton dédié dans le header) affiche vraiment TOUT ce que
# le logiciel écrit au système — sans rien retirer du terminal réel quand
# il existe : on duplique, on ne remplace pas.
_CONSOLE_MAXLEN = 5000          # lignes conservées en mémoire (buffer circulaire)
_console_buffer = deque(maxlen=_CONSOLE_MAXLEN)
_console_callbacks = []
_console_lock = threading.Lock()
_console_installed = False


def register_console_listener(callback):
    """La ConsoleLogDialog s'enregistre ici pour recevoir en direct chaque
    nouveau fragment écrit par l'application tant que sa fenêtre est ouverte."""
    if callback not in _console_callbacks:
        _console_callbacks.append(callback)


def unregister_console_listener(callback):
    """À appeler à la fermeture de la fenêtre pour ne pas continuer à
    pousser des mises à jour vers un widget détruit."""
    try:
        _console_callbacks.remove(callback)
    except ValueError:
        journaliser_erreur()


def get_console_buffer() -> str:
    """Tout l'historique conservé jusqu'ici (préremplit la fenêtre à son
    ouverture, y compris ce qui a été écrit avant qu'elle n'existe)."""
    with _console_lock:
        return "".join(_console_buffer)


def clear_console_buffer():
    with _console_lock:
        _console_buffer.clear()


class _ConsoleTee(io.TextIOBase):
    """Flux qui duplique tout ce qui y est écrit : vers le flux d'origine
    (le vrai terminal, s'il existe — rien n'est retiré du comportement
    normal) ET vers le buffer circulaire + les listeners live de la
    Console applicative. Il ne filtre ni ne modifie jamais les données."""

    def __init__(self, original):
        self._original = original

    def write(self, data):
        if not data:
            return 0
        try:
            if self._original:
                self._original.write(data)
                self._original.flush()
        except Exception:
            journaliser_erreur()
        with _console_lock:
            _console_buffer.append(data)
        for cb in list(_console_callbacks):
            try:
                cb(data)
            except Exception:
                journaliser_erreur()
        return len(data)

    def flush(self):
        try:
            if self._original:
                self._original.flush()
        except Exception:
            journaliser_erreur()

    def isatty(self):
        try:
            return bool(self._original and self._original.isatty())
        except Exception:
            return False


def install_console_capture():
    """À appeler UNE SEULE FOIS, le plus tôt possible au démarrage (avant
    tout print() ou tout import susceptible d'écrire sur stderr — GTK en
    particulier), pour que la Console applicative capture vraiment tout,
    y compris ce qui se produit avant que la fenêtre principale n'existe."""
    global _console_installed
    if _console_installed:
        return
    _console_installed = True
    sys.stdout = _ConsoleTee(sys.stdout)
    sys.stderr = _ConsoleTee(sys.stderr)

    def _excepthook(exc_type, exc_value, exc_tb):
        import traceback
        sys.stderr.write("".join(traceback.format_exception(exc_type, exc_value, exc_tb)))
    sys.excepthook = _excepthook

    def _thread_excepthook(args):
        import traceback
        header = f"[Exception non gérée dans le thread {args.thread.name!r}]\n"
        text = "".join(traceback.format_exception(args.exc_type, args.exc_value, args.exc_traceback))
        sys.stderr.write(header + text)
    threading.excepthook = _thread_excepthook




# ═══════════════════════════════════════════════════════════════════════
#  HELPER : LECTURE .ENV EXTERNE (Simple & Robuste)
# ═══════════════════════════════════════════════════════════════════════
def set_margins(widget, val):
    widget.set_margin_top(val)
    widget.set_margin_bottom(val)
    widget.set_margin_start(val)
    widget.set_margin_end(val)

def table_row(cells, groups, mono=False):
    """Ligne de tableau partagee (listes techniques : ls, services...) : une
    case par colonne (str -> Gtk.Label, ou widget), separees par un filet
    vertical (.tbl-cell, voir styles.py) ; `groups` (liste vide creee par
    l'appelant pour toute la liste) aligne les colonnes d'une ligne a l'autre."""
    from gi.repository import Gtk
    box = Gtk.Box()
    for i, c in enumerate(cells):
        if isinstance(c, str):
            c = Gtk.Label(label=c, xalign=0, css_classes=["monospace"] if mono else [])
        c.add_css_class("tbl-cell")
        while len(groups) <= i:
            groups.append(Gtk.SizeGroup(mode=Gtk.SizeGroupMode.HORIZONTAL))
        groups[i].add_widget(c)
        box.append(c)
    return box

def apply_dark_source_scheme(buffer):
    """Applique un thème de coloration syntaxique SOMBRE à un GtkSource.Buffer.

    Cause du "résidu blanc" dans les zones de code (compilateur C, éditeur
    MicroPython, aperçus de diff IA, logs...) : GtkSourceView peint le fond
    de son tampon lui-même via son StyleScheme (coloration syntaxique), et
    ce rendu prend le pas sur le CSS de l'appli (.code-editor, .log-view).
    Sans set_style_scheme() explicite, GtkSourceView utilise son schéma par
    défaut qui est clair ("classic"), d'où le fond blanc qui perce malgré
    tout le CSS forcé en noir. Tout GtkSource.Buffer créé dans l'app DOIT
    donc appeler ce helper pour rester cohérent avec le thème sombre."""
    try:
        from gi.repository import GtkSource
    except Exception:
        return
    try:
        from .styles_unifie import enregistrer_schema_gtksource, nom_schema
        enregistrer_schema_gtksource()
        mgr = GtkSource.StyleSchemeManager.get_default()
        scheme = (
            mgr.get_scheme(nom_schema())   # gy-dark ou gy-light selon le thème du système
            or mgr.get_scheme("gy-dark")
            or mgr.get_scheme("Adwaita-dark")
            or mgr.get_scheme("classic-dark")
            or mgr.get_scheme("cobalt")
            or mgr.get_scheme("oblivion")
            or mgr.get_scheme("kate")
            or mgr.get_scheme("solarized-dark")
            or mgr.get_scheme("tango")
        )
        if scheme:
            buffer.set_style_scheme(scheme)
    except Exception as e:
        global_log(f"⚠️ apply_dark_source_scheme : {type(e).__name__}: {e}")

def fix_stuck_hover(bar, buttons=None):
    """Corrige le bug « le survol reste fige sur plusieurs boutons a la
    fois » observe sur les barres d'outils compactes (beaucoup de petits
    boutons colles : Fichier, Compact, icones, Mono...).

    Cause : GTK4 calcule l'etat :hover (PRELIGHT) via des evenements de
    survol/sortie (pointer-crossing) envoyes a chaque widget. Quand le
    curseur traverse rapidement plusieurs petits boutons tres proches, le
    toolkit peut perdre certains evenements "leave" -- le bouton quitte
    garde alors son etat survole indefiniment, meme une fois le curseur
    loin. Comme ce n'est jamais reinitialise, l'effet s'accumule : au fil
    du temps, de plus en plus de boutons restent affiches en surbrillance
    simultanement (bordure orange/bleue...), peu importe ou est la souris.

    On ne peut pas empecher GTK de perdre ces evenements en interne, donc
    on reverifie nous-memes, a chaque mouvement, quel bouton est vraiment
    sous le curseur dans `bar`, et on force le nettoyage de PRELIGHT sur
    tous les autres. `buttons` : liste explicite de widgets a surveiller
    (par defaut, tous les enfants directs de `bar`)."""
    from gi.repository import Gtk, Graphene

    def _collect_descendants(widget):
        out = []
        child = widget.get_first_child()
        while child is not None:
            out.append(child)
            out.extend(_collect_descendants(child))
            child = child.get_next_sibling()
        return out

    motion = Gtk.EventControllerMotion.new()
    motion.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)

    def _sweep(_ctrl, x, y):
        kids = buttons if buttons is not None else _collect_descendants(bar)
        pt = Graphene.Point()
        pt.init(x, y)
        for child in kids:
            if not child.get_mapped():
                continue
            ok, res = bar.compute_point(child, pt)
            in_bounds = ok and 0 <= res.x <= child.get_width() and 0 <= res.y <= child.get_height()
            if in_bounds:
                continue
            if child.get_state_flags() & Gtk.StateFlags.PRELIGHT:
                child.unset_state_flags(Gtk.StateFlags.PRELIGHT)

    def _sweep_leave(_ctrl):
        kids = buttons if buttons is not None else _collect_descendants(bar)
        for child in kids:
            if child.get_state_flags() & Gtk.StateFlags.PRELIGHT:
                child.unset_state_flags(Gtk.StateFlags.PRELIGHT)

    motion.connect("motion", _sweep)
    motion.connect("leave", _sweep_leave)
    bar.add_controller(motion)
    return motion


def bind_window_close_controls(window, header=None):
    """Lie la fermeture de `window` à la touche Échap.
    Le bouton fermer visible, lui, est désormais géré à un seul endroit
    pour toute l'application : _install_failsafe_close_bar() ci-dessous
    (bouton « ✕ Fermer » posé dans le contenu même de la fenêtre, jamais
    dans la barre de titre). Avant ce correctif, cette fonction ajoutait
    EN PLUS un second bouton ✕ directement dans la barre de titre — et
    comme enable_window_controls() (et plusieurs fenêtres construisant
    leur propre barre de titre à la main) appellent aussi
    _install_failsafe_close_bar(), les deux boutons apparaissaient
    simultanément sur la même fenêtre (doublon rapporté). Le paramètre
    `header` est conservé pour compatibilité avec les appels existants
    mais n'est plus utilisé."""
    from gi.repository import Gtk, Gdk

    def _close_window(*_a):
        try:
            window.close()
        except Exception:
            try:
                window.destroy()
            except Exception:
                journaliser_erreur()

    key_ctrl = Gtk.EventControllerKey()

    def _on_key(_ctrl, keyval, _keycode, _state):
        if keyval == Gdk.KEY_Escape:
            _close_window()
            return True
        return False

    key_ctrl.connect("key-pressed", _on_key)
    window.add_controller(key_ctrl)
    return None


def _has_expanding_descendant(widget):
    """Parcourt récursivement `widget` pour savoir s'il contient un
    élément dont on a explicitement demandé qu'il occupe tout l'espace
    disponible (hexpand/vexpand — c'est déjà la convention utilisée dans
    tout ce fichier pour marquer une zone de texte/journal qui doit
    remplir l'écran, voir par ex. les ScrolledWindow des fenêtres de log).
    Utilisé par _install_failsafe_close_bar() ci-dessous pour décider si
    le contenu d'une fenêtre est un « vrai » outil plein écran (auquel cas
    on le laisse remplir l'écran tel quel) ou un simple petit formulaire
    (nom d'utilisateur, mot de passe...) qui, une fois plaqué en plein
    écran sans autre traitement, se retrouvait perdu en haut à gauche
    d'une immense zone vide — exactement le genre de fenêtre « mal
    organisée, en vrac » signalée par l'utilisateur.
    Remarque : on ne se base QUE sur hexpand/vexpand explicites, jamais
    sur le type du widget (un GtkScrolledWindow de 100px de haut sans
    vexpand, par ex. un petit aperçu de code dans un formulaire de
    création de fichier, ne doit pas empêcher ce formulaire d'être
    recentré comme les autres)."""
    try:
        if widget.get_vexpand() or widget.get_hexpand():
            return True
    except Exception:
        journaliser_erreur()
    child = widget.get_first_child()
    while child is not None:
        if _has_expanding_descendant(child):
            return True
        child = child.get_next_sibling()
    return False


def _uncenter_when_expanding(centered, content):
    """Le choix « petit formulaire centré » de _install_failsafe_close_bar()
    est fait au premier realize. Or plusieurs dialogues (Constructeur de
    Templates, etc.) construisent leur vrai contenu APRÈS ce moment (analyse
    projet en thread, onglets ajoutés à la demande) : au realize ils ne
    contiennent qu'un spinner/label sans hexpand/vexpand, donc étaient
    classés « compacts » à tort et restaient enfermés dans la carte centrée
    (widgets affichés mais tout petits). Ce contrôle léger rebascule le
    conteneur en plein remplissage dès qu'un descendant expansif apparaît."""
    from gi.repository import Gtk, GLib

    def _check():
        if centered.get_root() is None:
            return False
        if not _has_expanding_descendant(content):
            return True
        centered.remove_css_class("centered-form-dialog")
        centered.set_halign(Gtk.Align.FILL)
        centered.set_valign(Gtk.Align.FILL)
        centered.set_hexpand(True)
        centered.set_vexpand(True)
        return False
    GLib.timeout_add(250, _check)


def _scroll_guard(child):
    """Cage anti-débordement : enveloppe `child` dans un Gtk.ScrolledWindow
    (défilement AUTOMATIC sur les 2 axes, taille naturelle propagée). Un
    widget dont la taille MINIMALE dépasse l'écran (ligne d'options, label
    sans retour à la ligne, tableau...) impose sa taille minimale à la
    fenêtre : celle-ci ne peut plus rétrécir sous elle, même maximisée, et
    sort de l'écran à droite/en bas. Ici le minimum annoncé est 0 : la
    fenêtre reste dans les 4 coins de l'écran et le surplus défile
    (molette/pavé tactile ; les scrollbars sont visibles, cf. styles.py).
    Sans débordement, la cage est transparente : le contenu occupe toute la
    place comme avant."""
    from gi.repository import Gtk
    sw = Gtk.ScrolledWindow()
    sw.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
    sw.set_propagate_natural_width(True)
    sw.set_propagate_natural_height(True)
    sw.set_hexpand(True)
    sw.set_vexpand(True)
    sw.set_child(child)
    return sw


# ── Canal stack principal : tous les dialogues s'y affichent ─────────────────
# register_stack_host() est appelé une seule fois par l'app (app/shell.py) après
# la construction du _main_stack. Dès lors, tout Gtk.Window passant par
# enable_window_controls() / _install_failsafe_close_bar() est intercepté au
# "realize" et redirigé dans le stack au lieu de s'ouvrir en fenêtre séparée.
# Exempts : types listés dans exempt_types (notifications, confirmations,
# sélecteurs fichiers, fenêtres dont _gy_stack_exempt=True).
_STACK_HOST: dict = {}   # {"make_slot": callable(title)->Gtk.Box, "close_slot": callable, "exempt": tuple}


def register_stack_host(make_slot, close_slot, refocus_slot=None, exempt_types=(), park_slot=None):
    """Enregistre le canal stack principal.

    make_slot(title: str) -> Gtk.Box : crée une page dans le stack, bascule dessus,
        retourne la box où injecter le contenu du dialogue.
    close_slot() : ferme la vue courante et revient à la précédente.
    refocus_slot(box) -> bool : si `box` est toujours une page du stack, y
        rebascule et renvoie True ; sinon renvoie False (page déjà fermée/
        retirée — l'appelant doit alors recréer le dialogue normalement).
        Sert aux dialogues réutilisés en singleton (présentés plusieurs fois
        via .present() sans être reconstruits, ex. DeeperDialog).
    exempt_types : tuple de classes Python à ne pas intercepter (notifications…).
    park_slot(box) : Réduire — revient à la vue précédente SANS retirer la page (vue conservée ;
        la restauration passe par refocus_slot).
    """
    _STACK_HOST["make_slot"] = make_slot
    _STACK_HOST["close_slot"] = close_slot
    _STACK_HOST["refocus_slot"] = refocus_slot
    _STACK_HOST["exempt"] = exempt_types
    _STACK_HOST["park_slot"] = park_slot


def _log_swallowed(where: str, trace: bool = False):
    """Journalise (au lieu d'avaler en silence) une exception du canal stack : visible dans la console applicative,
    sans jamais interrompre l'ouverture/la fermeture du dialogue. `trace=True` ajoute la pile complète."""
    import sys
    import traceback
    e = sys.exc_info()[1]
    _STACK_HOST["derniere_erreur"] = f"{where} : {type(e).__name__}: {e}\n{traceback.format_exc()}"
    global_log(f"[canal stack] {where} : {type(e).__name__}: {e}")
    if trace:
        global_log(traceback.format_exc())


def bring_stack_dialog_to_front(window) -> bool:
    """Pour un dialogue routé dans le canal stack et réutilisé en singleton
    (ex. DeeperDialog, ré-affiché via .present() à chaque réouverture au lieu
    d'être reconstruit) : rebascule sur sa page existante dans le stack au
    lieu de laisser l'appelant faire .set_visible(True)/.present() sur une
    fenêtre native dont le contenu a déjà été transféré ailleurs (ce qui
    ferait réapparaître une fenêtre vide par-dessus le stack).

    Renvoie True si le dialogue a bien été retrouvé et refocalisé (rien
    d'autre à faire côté appelant) ; False si ce dialogue n'a jamais été
    routé dans le stack ou si sa page a été fermée depuis — l'appelant doit
    alors se rabattre sur son ouverture normale (set_visible(True)/present()).
    """
    slot = getattr(window, "_gy_stack_slot", None)
    refocus = _STACK_HOST.get("refocus_slot")
    if slot is None or refocus is None:
        return False
    try:
        return bool(refocus(slot))
    except Exception:
        _log_swallowed("refocus de la page impossible")
        return False


def _ask_unsaved(window, proceed) -> bool:
    """Un dialogue peut déclarer des modifications non enregistrées via `has_unsaved_changes()` (opt-in). Si oui : demande
    confirmation, appelle `proceed()` seulement sur « Fermer sans enregistrer » et renvoie True (fermeture différée)."""
    check = getattr(window, "has_unsaved_changes", None)
    try:
        if not (callable(check) and check()):
            return False
    except Exception:
        _log_swallowed("has_unsaved_changes")
        return False
    from gi.repository import Gtk, GLib
    from .i18n import t
    dlg = Gtk.AlertDialog(message=t("config.py:479:35"),
                          detail=t("config.py:g:501:33"))
    dlg.set_buttons([t("config.py:g:502:21"), t("config.py:g:502:32")])
    dlg.set_cancel_button(0)
    dlg.set_default_button(0)
    slot = getattr(window, "_gy_stack_slot", None)
    parent = (slot.get_root() if slot is not None else None) or (window if isinstance(window, Gtk.Window) else None)

    def _done(d, res):
        try:
            if d.choose_finish(res) == 1:
                proceed()
        except GLib.Error:
            journaliser_erreur()  # confirmation fermée sans choix : on ne ferme pas
    dlg.choose(parent, None, _done)
    return True


def _close_hidden_window(window, force=False):
    """Équivalent de window.close() qui marche aussi sur la fenêtre native masquée d'un dialogue routé
    dans le stack : Gtk.Window.close() est ignoré si la fenêtre n'est plus réalisée (bouton Fermer sans effet)."""
    if getattr(window, "_gy_closing", False):  # close() rappelé depuis un handler close-request : pas de récursion
        return
    if not force and _ask_unsaved(window, lambda: _close_hidden_window(window, force=True)):
        return
    window._gy_closing = True
    try:
        if not window.emit("close-request"):
            window.destroy()
    finally:
        window._gy_closing = False


def close_routed(dlg):
    """Fermeture réelle d'un dialogue (routé dans le stack ou non) : page du stack retirée ; destroy() seul la laissait affichée."""
    try:
        (getattr(dlg, "_gy_close", None) or _close_hidden_window)(dlg, True)
    except Exception:
        _log_swallowed("close_routed"); dlg.destroy()


def _hide_routed_window(window):
    """Cache la fenêtre native (déjà vidée) d'un dialogue routé dans le stack."""
    if window.get_visible():
        window.set_visible(False)
    return False


def _on_routed_visible(window, _pspec):
    """Un dialogue routé ne s'affiche jamais en fenêtre native (surface vide par-dessus le stack) : tout show/present()
    ultérieur (ex. réouverture de Deeper) la recache et rebascule sur sa page du stack."""
    if window.get_visible():
        _hide_routed_window(window)
        bring_stack_dialog_to_front(window)


def _close_adw_routed(dialog, force=False):
    """Ferme la page du stack d'un Adw.Dialog routé (équivalent de Adw.Dialog.close(), qui n'a rien à fermer ici)."""
    if not force and _ask_unsaved(dialog, lambda: _close_adw_routed(dialog, force=True)):
        return
    slot = getattr(dialog, "_gy_stack_slot", None)
    try:
        from .dialog_manager import forget_window
        forget_window(dialog)
    except Exception:
        _log_swallowed("forget_window (Adw.Dialog)")
    if slot is not None and _STACK_HOST.get("close_slot"):
        dialog._gy_stack_slot = None
        _STACK_HOST["close_slot"](slot)


def _route_adw_dialog(dialog):
    """Adw.Dialog opt-in (`_gy_stack_route = True`) : son contenu devient une page du stack (plus de panneau superposé avec
    voile sur la fenêtre principale), comme les Gtk.Window routées par _defer_native_show. present() suivant = page devant."""
    if getattr(dialog, "_gy_stack_slot", None) is not None:
        bring_stack_dialog_to_front(dialog)
        return
    child = dialog.get_child()
    if child is None:
        return
    dialog.set_child(None)
    slot = _STACK_HOST["make_slot"](dialog.get_title() or type(dialog).__name__)
    dialog._gy_stack_slot = slot
    slot._gy_stack_window = dialog  # bouton Accueil / barre des réduits
    child.set_hexpand(True)
    child.set_vexpand(True)
    slot.add_css_class("background")  # fond opaque explicite
    slot.append(child)
    dialog._gy_close = _close_adw_routed
    dialog.close = dialog.force_close = lambda *_a: _close_adw_routed(dialog)


def _defer_native_show(window, install):
    """Cause de la « nappe transparente » : la fenêtre native d'un dialogue routé (maximisée par le patch global) était
    réalisée puis cachée après coup — sa surface invisible restait à l'écran jusqu'au clic sur Fermer (destroy). Ici le
    premier present()/show()/set_visible(True) route le contenu dans le stack AVANT toute surface native : la fenêtre n'est
    plus jamais affichée (comme le navigateur / JS Code / Deeper, simples pages du stack). Ensuite present()/show()/
    set_visible(True) ramènent la page au premier plan et close() (ignoré par GTK sur fenêtre non réalisée) ferme la page."""
    if getattr(window, "_gy_native_show_deferred", False):
        return
    window._gy_native_show_deferred = True

    def _first_show(*_a):
        for n in ("present", "show", "set_visible"):
            vars(window).pop(n, None)  # méthodes natives rétablies
        if not _should_use_stack(window):
            window.present()  # exempté : chemin normal (realize → install)
            return
        install()  # routage dans le stack, avant toute surface native
        if getattr(window, "_gy_stack_slot", None) is None:
            window.present()  # routage impossible : ouverture native normale (mise en page failsafe déjà posée)
            return
        try:  # suivi /windows de plugin_api_server conservé (son present() natif n'est plus appelé)
            from . import plugin_api_server as _pas
            if _pas._window_tracking_installed:
                _pas._register_window(window)
        except Exception:
            _log_swallowed("suivi /windows du dialogue")
        front = lambda *_b: bring_stack_dialog_to_front(window)
        window.present = window.show = front
        window.set_visible = lambda v=True: front() if v else None
        window.close = lambda *_b: _close_hidden_window(window)

    window.present = window.show = _first_show
    window.set_visible = lambda v=True: _first_show() if v else None


def _on_stack_destroy(window, slot):
    """Dialogue détruit : retire son entrée de la barre des réduits et sa page du stack."""
    try:
        from .dialog_manager import forget_window
        forget_window(window)
    except Exception:
        _log_swallowed("forget_window (destroy)")
    _STACK_HOST["close_slot"](slot)


def _should_use_stack(window) -> bool:
    """Vrai si ce dialogue doit être redirigé vers le stack principal."""
    if not _STACK_HOST.get("make_slot"):
        return False
    if getattr(window, "_gy_stack_exempt", False):
        return False
    exempt = _STACK_HOST.get("exempt", ())
    if exempt and isinstance(window, exempt):
        return False
    return True


def retract_after(callback, retract):
    """Enveloppe le rappel d'un sélecteur natif (Gtk.FileDialog, hors stack) : `retract` est appelé (idle) après lui, même si le
    choix est annulé ou si le rappel échoue. `retract` porte lui-même la garde « aucun dialogue au premier plan »."""
    from gi.repository import GLib

    def _wrapped(*a, **k):
        try:
            return callback(*a, **k)
        finally:
            GLib.idle_add(lambda: retract() and False)
    return _wrapped


def add_close_button(bar, on_close):
    """Bouton « ✕ Fermer » ajouté à `bar` — uniquement pour les fenêtres NON routées dans le stack (exemptées / routage
    impossible), que le gestionnaire de contexte (barre des réduits) ne gère pas. Retourne le bouton."""
    from gi.repository import Gtk
    from .i18n import t
    btn = Gtk.Button()
    btn_content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
    btn_content.append(Gtk.Image.new_from_icon_name("window-close-symbolic"))
    btn_content.append(Gtk.Label(label=t("config.py:enable_window_controls:close_label")))
    btn.set_child(btn_content)
    btn.add_css_class("flat")
    btn.set_tooltip_text(t("config.py:enable_window_controls:close_tooltip"))
    btn.connect("clicked", on_close)
    bar.append(btn)
    return btn


def build_window_bar():
    """Barre (classe failsafe-close-bar) partagée par les dialogues et le panneau de contrôle : plus de bouton Fermer,
    seul Réduire y est posé (dialog_manager.install_minimize_button) ; la fermeture passe par le gestionnaire de
    contexte (barre des réduits, bouton de fermeture de chaque pastille). Retourne la barre."""
    from gi.repository import Gtk
    bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
    bar.set_halign(Gtk.Align.END)
    bar.add_css_class("failsafe-close-bar")
    return bar


def _install_failsafe_close_bar(window):
    """Ajoute, en plus de la barre de titre CSD posée par
    enable_window_controls(), un bouton « ✕ Fermer » explicite qui fait
    partie du contenu normal de la fenêtre (et pas de sa décoration) —
    donc toujours visible, quel que soit le rendu de la barre de titre
    une fois la fenêtre passée en plein écran (voir le commentaire de
    bind_window_close_controls plus haut : ce bouton-là s'est déjà révélé
    invisible/inatteignable sur certaines fenêtres de l'app dans certains
    environnements). Profite du même passage pour recentrer le contenu
    des petits formulaires (voir _has_expanding_descendant) au lieu de
    les laisser en vrac en haut à gauche de l'écran.

    Effectué une seule fois, au premier "realize" (contenu de la fenêtre
    entièrement construit à ce moment, quel que soit l'ordre d'appel de
    cette fonction par rapport à la construction du contenu par
    l'appelant)."""
    from gi.repository import Gtk
    from .i18n import t

    def _install(*_a):
        if getattr(window, "_gy_failsafe_close_installed", False):
            return
        window._gy_failsafe_close_installed = True

        def _close(*_b):
            try:
                window.close()
            except Exception:
                try:
                    window.destroy()
                except Exception:
                    journaliser_erreur()

        bar = build_window_bar()
        window._gy_close_bar = bar

        # Bouton « 🗕 Réduire » — copie exacte du bouton ✕ ci-dessus,
        # câblée sur dialog_manager.minimize() au lieu de window.close() :
        # cache la fenêtre sans détruire le dialogue ni interrompre une
        # tâche de fond en cours (inférence IA, scan, écriture...). Un
        # seul point de branchement ici suffit pour TOUS les dialogues de
        # l'app (§4 : ne jamais dupliquer un mécanisme dialogue par
        # dialogue) — voir dialog_manager.py pour le registre et la barre
        # des tâches (MinimizedDialogsBar, montée dans app.py).
        try:
            from .dialog_manager import install_minimize_button
            install_minimize_button(window, bar)
        except Exception:
            _log_swallowed("bouton Réduire non posé")  # non critique : n'empêche jamais l'ouverture d'un dialogue

        # ── Canal stack : injecter le contenu dans l'interface principale ──
        if _should_use_stack(window):
            try:
                _title = None
                try:
                    header = window.get_titlebar()
                    if header is not None and hasattr(header, "get_title_widget"):
                        tw = header.get_title_widget()
                        if isinstance(tw, Gtk.Label):
                            _title = tw.get_label()
                    if not _title:
                        _title = window.get_title() or type(window).__name__
                except Exception:
                    _title = type(window).__name__
                # Fenêtre native désormais invisible : plus modale ni rattachée au parent (un dialogue modal
                # attaché fait griser/rendre translucide la fenêtre principale tant qu'il existe).
                window.set_modal(False)
                window.set_transient_for(None)
                slot = _STACK_HOST["make_slot"](_title)
                slot._gy_stack_window = window  # retrouver le dialogue depuis sa page (bouton Accueil)
                window._gy_stack_slot = slot  # pour bring_stack_dialog_to_front() (dialogues singleton)
                # Conteneur de page : [barre d'outils propre au dialogue (si elle vivait dans le titre),
                # barre ✕/🗕, contenu]. La HeaderBar de la fenêtre (titre, réduire/agrandir) n'est PAS
                # intégrée : l'interface principale garde son propre en-tête.
                page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
                header = window.get_titlebar()
                tw = header.get_title_widget() if header is not None and hasattr(header, "get_title_widget") else None
                if tw is not None and not isinstance(tw, Gtk.Label):
                    # Barre d'outils propre au dialogue (Deeper) : même ligne « toolbar » que Deeper du stack
                    # principal, avec Réduire/Fermer à droite (comme dans l'ancien en-tête).
                    header.set_title_widget(None)
                    tw.set_hexpand(True)
                    bar.set_valign(Gtk.Align.CENTER)
                    row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                    row.add_css_class("toolbar")
                    row.append(tw)
                    row.append(bar)
                    page.append(row)
                else:
                    page.append(bar)
                # Transférer le child déjà posé (avant la mise en page failsafe)
                raw = window.get_child()
                if raw is not None:
                    window.set_child(None)
                    raw.set_vexpand(True)
                    raw.set_hexpand(True)
                    page.append(raw)
                page.set_vexpand(True)
                page.set_hexpand(True)
                page.add_css_class("background")  # fond opaque explicite (jamais de transparence sur la page)
                slot.append(page)
                from gi.repository import GLib
                # Recâbler le bouton Fermer : passer par window.close() (comme
                # _close ci-dessus), PAS window.destroy() direct — certains
                # dialogues (ex. DeeperDialog) font leur nettoyage critique
                # (fermeture des onglets WebKit, purge de fichiers de session,
                # dé-référencement du singleton _S["win"]/_S["gh"], appel à
                # dialog_manager.forget_window) dans un handler "close-request",
                # qui n'est JAMAIS émis par destroy(). Sauter ce nettoyage
                # laisserait une référence obsolète (fenêtre détruite mais
                # encore "vivante" dans un état global) — le prochain dialogue
                # qui la réutilise planterait, ce qui casserait le reste de
                # l'appli pour la fermeture d'un seul dialogue.
                #
                # Le retour à la vue précédente du stack (close_slot) est donc
                # branché sur le signal "destroy" plutôt qu'exécuté en même
                # temps que le clic : si un close-request personnalisé annule
                # ou diffère la fermeture (retourne True, ou fait un aller-
                # retour asynchrone), le stack ne bascule pas en avance sur un
                # slot dont le contenu est encore là.
                if not getattr(window, "_gy_stack_close_slot_wired", False):
                    window._gy_stack_close_slot_wired = True
                    window.connect("destroy", lambda *_: _on_stack_destroy(window, slot))
                # Ne pas afficher la fenêtre GTK native. set_visible(False) posé ici, dans "realize", était écrasé par
                # la fin du show GTK (present_toplevel) : la surface native restait affichée, vide/transparente. On
                # la rend donc invisible (opacité 0) et on la cache APRÈS le show (idle + notify::visible).
                window.connect("notify::visible", _on_routed_visible)
                GLib.idle_add(_hide_routed_window, window)
                window.set_opacity(0.0)
                return
            except Exception:
                _log_swallowed(f"routage de {type(window).__name__} dans le stack impossible (ouverture native)", trace=True)

        add_close_button(bar, _close)  # fenêtre non routée : le gestionnaire de contexte ne la gère pas
        if isinstance(window, Gtk.Dialog):
            body = window.get_content_area()
            existing = []
            c = body.get_first_child()
            while c is not None:
                nxt = c.get_next_sibling()
                existing.append(c)
                c = nxt
            for c in existing:
                body.remove(c)
            inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            for c in existing:
                inner.append(c)
            compact = not _has_expanding_descendant(inner)
            if compact:
                inner.set_valign(Gtk.Align.CENTER)
                inner.set_halign(Gtk.Align.CENTER)
                inner.add_css_class("centered-form-dialog")
                _uncenter_when_expanding(inner, inner)
            else:
                inner.set_vexpand(True)
            try:
                body.set_orientation(Gtk.Orientation.VERTICAL)
            except Exception:
                journaliser_erreur()
            body.append(bar)
            body.append(_scroll_guard(inner))
        else:
            old_child = window.get_child()
            if old_child is None:
                return
            compact = not _has_expanding_descendant(old_child)
            window.set_child(None)
            vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            vbox.append(bar)
            if compact:
                wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
                wrapper.set_valign(Gtk.Align.CENTER)
                wrapper.set_halign(Gtk.Align.CENTER)
                wrapper.set_vexpand(True)
                wrapper.add_css_class("centered-form-dialog")
                wrapper.append(old_child)
                vbox.append(_scroll_guard(wrapper))
                _uncenter_when_expanding(wrapper, old_child)
            else:
                old_child.set_vexpand(True)
                vbox.append(_scroll_guard(old_child))
            window.set_child(vbox)

    window.connect("realize", _install)
    if _STACK_HOST.get("make_slot") and isinstance(window, Gtk.Window):
        _defer_native_show(window, _install)  # routage avant toute surface native (realize reste le filet)


def enable_window_controls(window, title=None, keep_header=False):
    """Remplace la barre de titre par défaut d'une fenêtre (Gtk.Dialog ou Gtk.Window)
    par une Adw.HeaderBar affichant explicitement réduire/agrandir/fermer, et
    s'assure qu'elle reste redimensionnable.
    Par défaut GTK ne montre qu'un bouton fermer sur les fenêtres de type
    "dialogue" (comportement HIG) : sans ce correctif elles sont de fait à
    taille fixe, sans moyen de les agrandir autrement qu'en plein écran.
    Important : le ':' dans decoration_layout sépare gauche/droite. Sans lui,
    et avec show_start_title_buttons resté à sa valeur par défaut (True),
    un bouton fermer apparaissait EN PLUS à gauche -> 2 X visibles sur la
    même fenêtre. On désactive donc explicitement le côté gauche.

    Bouton fermer : voir _install_failsafe_close_bar() ci-dessus — LE
    seul bouton fermer visible de l'application, posé dans le contenu de
    la fenêtre (jamais dans la barre de titre, donc jamais tributaire de
    son rendu une fois la fenêtre passée en plein écran, contrairement à
    un bouton qui aurait été ajouté ici). C'est pourquoi decoration_layout
    ci-dessus ne demande QUE minimize/maximize (pas "close") et pourquoi
    bind_window_close_controls() ci-dessous ne fait plus que lier la
    touche Échap (ajouter en plus un bouton dans la barre de titre a fait
    apparaître 2 X visibles simultanément sur la même fenêtre — doublon
    corrigé). Les petits formulaires profitent au passage de
    _install_failsafe_close_bar() pour être recentrés au lieu de rester
    plaqués en haut à gauche de l'écran."""
    from gi.repository import Adw, Gtk
    window.set_resizable(True)
    if not keep_header:
        # Plus aucune barre d'en-tête : le titre reste connu de GTK (utilisé par le
        # routage stack et le bouton Réduire), le bouton ✕/🗕 vit dans le contenu
        # (_install_failsafe_close_bar) et Échap ferme la fenêtre.
        if title:
            window.set_title(title)
        window.set_decorated(False)
        bind_window_close_controls(window)
        _install_failsafe_close_bar(window)
        return None
    # keep_header=True : seul cas légitime = une fenêtre qui loge sa propre barre
    # d'outils dans l'en-tête (Deeper).
    header = Adw.HeaderBar()
    header.set_show_start_title_buttons(False)
    header.set_show_end_title_buttons(True)
    header.set_decoration_layout(":minimize,maximize")
    if title:
        header.set_title_widget(Gtk.Label(label=title))
    window.set_titlebar(header)

    bind_window_close_controls(window, header)
    _install_failsafe_close_bar(window)
    # Fenêtre maximisée par défaut : voir install_global_maximize_patch()
    # ci-dessous, branché une seule fois au démarrage (app.py,
    # gy_terms_screen.py) et qui couvre déjà TOUTES les fenêtres/dialogues
    # de l'app, y compris celles qui n'appellent pas enable_window_controls.
    # Rien à faire ici : le doublon (patcher aussi Gtk.Window.__init__ ET
    # ajouter un appel explicite à ce niveau) n'apporterait rien de plus.
    return header


def install_global_maximize_patch():
    """Force TOUTES les fenêtres et TOUS les dialogues GTK de l'application
    à s'ouvrir MAXIMISÉES par défaut (jamais en plein écran natif), sans
    exception — y compris les Gtk.MessageDialog / Gtk.FileChooserDialog /
    Gtk.AboutDialog instanciés directement (sans sous-classe dédiée) quelque
    part dans l'app, et toute nouvelle fenêtre ajoutée plus tard sans qu'il
    soit nécessaire d'y penser fichier par fichier.

    Maximisé plutôt que plein écran : le plein écran natif (fullscreen())
    fait passer la fenêtre au-dessus de la barre supérieure de GNOME Shell
    (horloge, indicateurs système, activités) et retire la barre de titre —
    l'appli ne s'aligne alors plus sur le comportement standard d'une
    fenêtre GNOME. Maximisé occupe tout l'espace utile de l'écran tout en
    laissant la barre supérieure de GNOME et la barre de titre de la
    fenêtre visibles et fonctionnelles, comme n'importe quelle autre
    application GNOME.

    Même principe que le patch de Gtk.ScrolledWindow.__init__ dans app.py
    (les scrollbars) ou que dialog_manager.py (bouton réduire) : UN SEUL
    point de branchement pour toute l'app plutôt que de modifier chacun des
    ~50 fichiers de fenêtres/dialogues un par un (§4 : ne jamais dupliquer
    un mécanisme). Avant ce correctif, quelques dialogues appelaient
    `self.fullscreen()` individuellement dans leur __init__ (ai_engine.py,
    project_dashboard.py...) tandis que la plupart n'y pensaient pas — d'où
    des fenêtres tantôt plein écran, tantôt pas, selon le fichier. Ce patch
    global rend ces appels ponctuels redondants une fois convertis en
    `maximize()` (donc sans danger : les laisser en place est inoffensif)
    et garantit le même comportement partout, y compris dans le code futur.

    En GTK4, Gtk.Dialog, Gtk.MessageDialog, Gtk.FileChooserDialog,
    Gtk.AboutDialog et Gtk.ApplicationWindow (donc Adw.ApplicationWindow)
    héritent tous de Gtk.Window : patcher uniquement Gtk.Window.__init__
    suffit à tous les couvrir, sans avoir à patcher chaque sous-classe.

    Adw.Dialog (ex. _DiskScanDialog, UniversalBuilderDialog) est un cas à
    part : ce n'est PAS une fenêtre au sens X11/Wayland (pas de surface
    propre) mais un widget présenté À L'INTÉRIEUR de la fenêtre parente —
    `maximize()` n'existe pas sur cette classe. On le fait à la place
    occuper tout l'espace disponible de la fenêtre parente (déjà maximisée
    grâce au patch ci-dessus) en poussant sa taille de contenu au maximum ;
    libadwaita la contraint de toute façon à la taille réelle disponible,
    donc aucun risque de dépassement visuel.

    Idempotent et sans risque à appeler plusieurs fois / depuis plusieurs
    points d'entrée (app.py ET gy_terms_screen.py)."""
    from gi.repository import Gtk, Adw

    def _est_accolee(fenetre) -> bool:
        """True si le gestionnaire de fenêtres a accolé la fenêtre à un bord (moitié d'écran, quart d'écran)."""
        try:
            from gi.repository import Gdk
            etat = fenetre.get_surface().get_state()
            return bool(etat & (Gdk.ToplevelState.TILED | Gdk.ToplevelState.LEFT_TILED | Gdk.ToplevelState.RIGHT_TILED
                                | Gdk.ToplevelState.TOP_TILED | Gdk.ToplevelState.BOTTOM_TILED))
        except Exception:  # noqa: BLE001 — surface absente ou version GTK sans ces drapeaux : comportement habituel
            return False

    if not getattr(Gtk.Window, "_gy_maximize_patched", False):
        Gtk.Window._gy_maximize_patched = True
        _orig_window_init = Gtk.Window.__init__

        def _maximize_window_init(self, *args, **kwargs):
            _orig_window_init(self, *args, **kwargs)

            # §correctif Popover : les fenêtres qui se gèrent elles-mêmes
            # (win.maximize() explicite + layout propre) sont marquées
            # _gy_self_managed_window_state = True — le patch global les
            # ignore pour ne pas interférer avec le positionnement des
            # Popover.
            if getattr(self, "_gy_self_managed_window_state", False):
                return

            def _reassert(*_a):
                try:
                    self.maximize()
                except Exception:
                    journaliser_erreur()

            try:
                self.maximize()
            except Exception:
                journaliser_erreur()
            # Filet de sécurité realize : surface pas encore matérialisée
            # au moment de __init__ sur certains environnements.
            try:
                self.connect("realize", _reassert)
            except Exception:
                journaliser_erreur()
            # Guard notify::maximized : si le WM sort la fenêtre de l'état
            # maximisé (raccourci WM, glisser la barre de titre, etc.), on
            # la remet immédiatement — étendu ici à TOUTES les Gtk.Window
            # de l'app (SettingsDialog, TermsScreen, toute future
            # fenêtre), remplaçant le guard ponctuel de self.win dans
            # app.py.
            try:
                # BUGFIX 18/09/2026 (glitch fenetre au passage souris) : ce
                # guard rappelait l'état voulu de facon SYNCHRONE des le
                # premier notify. Or le WM emet parfois un etat transitoire
                # (faux) au moment ou le focus change entre deux fenetres
                # (souris qui traverse) : la reassertion immediate
                # provoquait alors un vrai aller-retour de geometrie visible
                # (fenetre qui "bouge"). On laisse l'etat transitoire se
                # stabiliser (GLib.idle_add, prochain cycle de la boucle
                # d'evenements) avant de reverifier, pour ne reagir qu'aux
                # sorties d'etat maximisé reellement persistantes.
                def _on_maximized_notify(_win, _pspec):
                    from gi.repository import GLib
                    def _recheck():
                        if self.get_visible() and not self.is_maximized() and not _est_accolee(self):
                            self.maximize()   # fenêtre accolée à un côté de l'écran (comme Nautilus) : on la laisse
                        return False
                    GLib.idle_add(_recheck)
                self.connect("notify::maximized", _on_maximized_notify)
            except Exception:
                journaliser_erreur()

        Gtk.Window.__init__ = _maximize_window_init

    if not getattr(Adw.Dialog, "_gy_maximize_patched", False):
        Adw.Dialog._gy_maximize_patched = True
        _orig_adw_dialog_init = Adw.Dialog.__init__

        def _maximize_adw_dialog_init(self, *args, **kwargs):
            _orig_adw_dialog_init(self, *args, **kwargs)
            try:
                self.set_content_width(100000)
                self.set_content_height(100000)
            except Exception:
                journaliser_erreur()

        _orig_adw_set_child = Adw.Dialog.set_child

        def _guarded_adw_set_child(self, child):
            if child is not None and not isinstance(child, Gtk.ScrolledWindow):
                child = _scroll_guard(child)
            _orig_adw_set_child(self, child)
        Adw.Dialog.set_child = _guarded_adw_set_child

        Adw.Dialog.__init__ = _maximize_adw_dialog_init

        _orig_adw_present = Adw.Dialog.present

        def _routed_adw_present(self, *args, **kwargs):
            if getattr(self, "_gy_stack_route", False) and _STACK_HOST.get("make_slot"):
                return _route_adw_dialog(self)
            return _orig_adw_present(self, *args, **kwargs)
        Adw.Dialog.present = _routed_adw_present


def install_global_keyboard_nav():
    """Navigation clavier GENERIQUE de toute l'app (fenetres + dialogues),
    sans dependre de la souris : UN SEUL point de branchement (comme
    install_global_maximize_patch) au lieu d'un gestionnaire par panneau.

    - Clic dans une zone (ScrolledWindow, panneau d'un Paned, page de
      Notebook/Stack, Popover, HeaderBar...) sur un endroit non focusable :
      le bouton le plus proche du clic prend le focus -> la zone devient la
      « partie active » et le clavier y navigue.
    - Focus sur un bouton (Button/ToggleButton/MenuButton/CheckButton/Switch) :
      Haut/Gauche = precedent, Bas/Droite = suivant, Origine/Fin = premier/
      dernier bouton DE LA MEME ZONE (circulaire) ; Entree = clic sur le
      bouton (un MenuButton ouvre donc ses options). Tab entre toujours
      dans les enfants (natif GTK).
    Un bouton dont un ancetre est lui-meme focusable (en-tete de bloc, ligne
    de liste...) garde la navigation propre a cet ancetre."""
    from gi.repository import Gtk, Gdk

    if getattr(Gtk.Window, "_gy_kbnav_patched", False):
        return
    Gtk.Window._gy_kbnav_patched = True
    btn_t = (Gtk.Button, Gtk.CheckButton, Gtk.Switch)
    edge_t = (Gtk.ScrolledWindow, Gtk.Popover, Gtk.Window, Gtk.HeaderBar, Gtk.ActionBar)
    part_t = (Gtk.Paned, Gtk.Notebook, Gtk.Stack)

    def scope(w):
        while w is not None:
            if isinstance(w, edge_t) or isinstance(w.get_parent(), part_t) or w.get_parent() is None:
                return w
            w = w.get_parent()

    def walk(w):  # descendants dans l'ordre visuel de l'arbre
        c = w.get_first_child()
        while c is not None:
            yield c
            yield from walk(c)
            c = c.get_next_sibling()

    def buttons(sc):
        return [c for c in walk(sc) if isinstance(c, btn_t) and c.get_mapped()
                and c.get_sensitive() and c.get_focusable() and scope(c.get_parent()) is sc]

    def on_key(ctrl, keyval, keycode, state):
        f = ctrl.get_widget().get_root().get_focus()
        if not isinstance(f, btn_t) or state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK):
            return False
        sc, p = scope(f.get_parent()), f.get_parent()
        while p is not None and p is not sc:
            if p.get_focusable():
                return False  # ancetre focusable = navigation propre (en-tete de bloc...)
            p = p.get_parent()
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            f.activate()
            return True
        step = {Gdk.KEY_Down: 1, Gdk.KEY_Right: 1, Gdk.KEY_Up: -1, Gdk.KEY_Left: -1}
        if keyval not in step and keyval not in (Gdk.KEY_Home, Gdk.KEY_End):
            return False
        items = buttons(sc)
        if f not in items or len(items) < 2:
            return False
        i = items.index(f)
        items[0 if keyval == Gdk.KEY_Home else -1 if keyval == Gdk.KEY_End else (i + step[keyval]) % len(items)].grab_focus()
        return True

    def on_press(g, n, x, y):
        win = g.get_widget()
        w = win.pick(x, y, Gtk.PickFlags.DEFAULT)
        p = w
        while p is not None and not isinstance(p, edge_t):
            if p.get_focusable() or isinstance(p, Gtk.Scrollbar):
                return  # GTK donne deja le focus a ce widget
            p = p.get_parent()
        items = buttons(scope(w)) if w is not None else []
        def dist(c):
            ok, r = c.compute_bounds(win)
            return (r.get_center().x - x) ** 2 + (r.get_center().y - y) ** 2 if ok else 1e18
        if items:
            min(items, key=dist).grab_focus()

    orig_init = Gtk.Window.__init__

    def _kbnav_window_init(self, *args, **kwargs):
        orig_init(self, *args, **kwargs)
        key = Gtk.EventControllerKey()
        key.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        key.connect("key-pressed", on_key)
        self.add_controller(key)
        click = Gtk.GestureClick()
        click.set_button(1)
        click.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        click.connect("pressed", on_press)
        self.add_controller(click)

    Gtk.Window.__init__ = _kbnav_window_init


def install_global_containment():
    """Rien ne s'impose à son conteneur, dans TOUS les dialogues et panneaux (un seul point,
    comme install_global_keyboard_nav) : au premier affichage de tout Label, Bouton ou Champ
    créé en Python, sa taille MINIMALE tombe à ~0 (ellipse ; retour à la ligne si le texte est
    long ; champ rétrécissable) alors que sa taille NATURELLE reste demandée : il prend toute
    sa place quand il y en a, et s'adapte au lieu de pousser le conteneur quand il en manque."""
    from gi.repository import Gtk, Pango

    if getattr(Gtk.Label, "_gy_contain_patched", False):
        return
    Gtk.Label._gy_contain_patched = True
    E = Pango.EllipsizeMode

    def fit(w):
        try:
            btn = isinstance(w, Gtk.Button)
            w = w.get_child() if btn else w  # libellé interne du bouton
            if isinstance(w, Gtk.Label) and not w.get_wrap() and w.get_ellipsize() == E.NONE:
                if btn or (len(w.get_text()) <= 60 and "\n" not in w.get_text()):
                    w.set_ellipsize(E.END)
                else:
                    w.set_wrap(True); w.set_wrap_mode(Pango.WrapMode.WORD_CHAR)
            elif isinstance(w, Gtk.Editable) and not hasattr(w, "_gy_base") and (w.get_width_chars() > 0 or w.get_max_width_chars() < 0):
                # largeur de base = celle posée par l'appelant (18 si aucune) ; le champ s'allonge avec son texte (jamais coupé quand il y a de la place), reste rétrécissable
                w._gy_base = w.get_width_chars() if w.get_width_chars() > 0 else 18
                def _grow(e, *_):
                    e.set_width_chars(1); e.set_max_width_chars(min(max(e._gy_base, len(e.get_text()) + 2), 60))
                w.connect("changed", _grow); _grow(w)
        except Exception:
            journaliser_erreur()  # confort visuel : ne doit jamais empêcher l'ouverture d'un dialogue

    def patch(cls):
        orig = cls.__init__

        def _init(self, *args, **kwargs):
            orig(self, *args, **kwargs)
            self.connect("map", fit)
        cls.__init__ = _init

    for cls in (Gtk.Label, Gtk.Button, Gtk.Entry, Gtk.SearchEntry):
        patch(cls)


def install_global_popover_fit():
    """Aucun popover ne déborde de la fenêtre, quel que soit le panneau qui l'ouvre (un seul point, comme
    install_global_containment). À chaque affichage d'un Gtk.Popover créé en Python, sa taille est plafonnée à celle de la
    fenêtre : un contenu défilant (Gtk.ScrolledWindow) reçoit des plafonds de largeur/hauteur ; un contenu qui ne tient pas
    et n'est pas défilant est enveloppé dans un Gtk.ScrolledWindow. Un popover qui tient déjà n'est pas touché ; le plafond
    est recalculé à chaque ouverture, donc il suit le passage portrait/paysage."""
    from gi.repository import Gtk

    if getattr(Gtk.Popover, "_gy_fit_patched", False):
        return
    Gtk.Popover._gy_fit_patched = True
    HZ, VT = Gtk.Orientation.HORIZONTAL, Gtk.Orientation.VERTICAL

    def _wayland():  # Wayland natif : un popup est une surface xdg_popup dont la taille ne doit plus changer pendant son affichage
        try:
            from gi.repository import Gdk
            d = Gdk.Display.get_default()
            return bool(d is not None and "Wayland" in d.__gtype__.name)
        except Exception:
            return False
    MARGE = 24

    def fit(pop, *_):
        try:
            if isinstance(pop, Gtk.PopoverMenu) or _wayland():
                return  # menus modèles : GTK les fait déjà défiler ; Wayland : le compositeur borne lui-même le popup à l'écran
            root, child = pop.get_root(), pop.get_child()
            if root is None or child is None:
                return
            fen_w, fen_h = root.get_width(), root.get_height()
            if fen_w <= 0 or fen_h <= 0:
                return
            max_w, max_h = max(160, fen_w - MARGE), max(120, fen_h - MARGE)
            if not isinstance(child, Gtk.ScrolledWindow):
                if child.measure(HZ, -1)[1] <= max_w and child.measure(VT, -1)[1] <= max_h:
                    return  # tient déjà : rien à faire
                sc = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.AUTOMATIC, propagate_natural_width=True,
                                        propagate_natural_height=True)
                pop.set_child(None)
                sc.set_child(child)
                pop.set_child(sc)
                child = sc
            orig = getattr(child, "_gy_fit_orig", None)
            if orig is None:  # réglages d'origine, restitués à l'ouverture suivante si la fenêtre a grandi
                orig = child._gy_fit_orig = (child.get_min_content_width(), child.get_max_content_width(), child.get_max_content_height())
            mn_w, mx_w, mx_h = orig
            child.set_max_content_width(min(mx_w, max_w) if mx_w > 0 else max_w)
            child.set_max_content_height(min(mx_h, max_h) if mx_h > 0 else max_h)
            if mn_w > 0:
                child.set_min_content_width(min(mn_w, max_w))
        except Exception:
            journaliser_erreur()  # confort visuel : ne doit jamais empêcher l'ouverture d'un popover

    orig_init = Gtk.Popover.__init__

    def _init(self, *args, **kwargs):
        orig_init(self, *args, **kwargs)
        self.connect("show", fit)
        self.connect("map", fit)
    Gtk.Popover.__init__ = _init


def install_global_tooltips():
    """Infobulles gérées par l'application, partout (un seul point, comme install_global_popover_fit) : l'infobulle native de GTK dépend
    de la session (compositeur, pointeur, fenêtre active) et pouvait disparaître d'un coup pour TOUTE l'interface. Ici le texte déjà posé
    par set_tooltip_text() est lu au survol et affiché aussitôt dans un petit popover sous le widget ; l'infobulle native de ce widget est
    coupée dès l'entrée du pointeur sur le widget (set_has_tooltip(False), texte conservé) : une seule infobulle, celle de l'application.
    Seul filet : si l'affichage de la nôtre lève une exception, l'infobulle native est rendue à ce widget. Un échec est écrit dans logs/studio.log. Les infobulles dynamiques (signal query-tooltip, sans
    texte) restent natives. Disparaît à la sortie du pointeur, au clic, à la frappe et quand la fenêtre perd le focus ; ne prend jamais
    le pointeur (can_target=False)."""
    from gi.repository import Gtk, GLib, Gdk
    import weakref

    # Wayland natif : ces bulles sont des popups xdg_popup ; en ouvrir/fermer une au moment où un menu s'ouvre viole l'ordre
    # imposé par le compositeur (erreur de protocole : l'application est fermée d'office). On laisse alors GTK afficher ses
    # infobulles natives. GS_INFOBULLES_POPOVER=1 force l'ancien système.
    try:
        _d = Gdk.Display.get_default()
        # __gtype__.name : « GdkWaylandDisplay » même quand le typelib GdkWayland n'est pas chargé (type() renverrait alors Gdk.Display)
        _wl = (_d is not None and "Wayland" in _d.__gtype__.name) or os.environ.get("GDK_BACKEND", "").startswith("wayland")
        if _wl and not os.environ.get("GS_INFOBULLES_POPOVER"):
            return
    except Exception:
        journaliser_erreur()

    if getattr(Gtk.Window, "_gy_tips_patched", False):
        return
    Gtk.Window._gy_tips_patched = True
    st = {"target": None, "tid": 0, "pop": None, "ok": False, "ko": False}  # ok : une infobulle de l'appli s'est affichée ; ko : elle a échoué (l'infobulle native GTK reprend alors, seul filet de sécurité)
    vus = set()

    def trace(cle, msg):  # diagnostic : chaque étape n'est écrite qu'UNE fois dans logs/studio.log (cherche « infobulle »)
        if cle not in vus:
            vus.add(cle)
            journaliser_texte("infobulle : " + msg)

    trace("install", "système installé")

    try:
        from gi.repository import Adw
        _split = getattr(Adw, "SplitButton", None)
    except Exception:
        _split = None
    BOUTONS = tuple(c for c in (Gtk.Button, Gtk.MenuButton, _split) if c is not None)  # Gtk.ToggleButton et Gtk.LinkButton héritent de Gtk.Button

    def text_of(w):
        try:
            return (w.get_tooltip_text() or "") if w.get_tooltip_text() else (w.get_tooltip_markup() or "")
        except Exception:
            return ""

    def _textes(w):
        """Libellés (Gtk.Label) et icônes (Gtk.Image) du contenu d'un bouton, dans l'ordre ; les popovers rattachés (menu d'un MenuButton) sont ignorés."""
        k = w.get_first_child()
        while k is not None:
            if isinstance(k, Gtk.Label):
                yield "label", k.get_text(), k.get_use_underline()
            elif isinstance(k, Gtk.Image):
                yield "icone", k.get_icon_name() or "", False
            elif not isinstance(k, Gtk.Popover):
                yield from _textes(k)
            k = k.get_next_sibling()

    def auto_text(w):
        """Infobulle d'un bouton qui n'en a pas posé : tout est déjà dans le système i18n, rien n'est écrit à la main bouton par bouton.
        1) son libellé visible (déjà traduit par t() à la création) ; 2) pour un bouton « icône seule » ou « glyphe seul » : le texte i18n
        de son icône (clé « ui_icons.py:icon:<nom d'icône> », fr.json/en.json) ; 3) pour un bouton de la barre de statut : son texte complet."""
        if not isinstance(w, BOUTONS):
            return ""
        try:
            from .i18n import t_ou
            from .ui_icons import _icon_for_glyph
            full = getattr(w, "full_text", None)
            if full:
                return str(full).strip()
            items = [(w.get_label(), w.get_use_underline())] if w.get_label() else []  # (texte, accélérateur « _ » ?)
            icones = [w.get_icon_name()] if w.get_icon_name() else []
            for genre, val, ul in _textes(w):
                if genre == "label":
                    items.append((val, ul))
                else:
                    icones.append(val)
            for val, ul in items:
                txt = re.sub(r"^[\W_]+", "", val.replace("_", "") if ul else val).strip()  # glyphe/emoji de tête et accélérateur retirés
                if any(c.isalnum() for c in txt):
                    return txt
            for val, _ in items:  # libellé réduit à un glyphe (« 🔍 », « ⇄ ») : l'icône qui lui correspond
                nom = _icon_for_glyph(val)
                if nom:
                    icones.append(nom)
            for nom in icones:
                txt = t_ou("ui_icons.py:icon:" + (nom or ""), "")
                if txt:
                    return txt
        except Exception:
            if "auto_text" not in vus:  # une seule fois : le survol rappelle cette fonction à chaque mouvement
                vus.add("auto_text")
                journaliser_erreur()
        return ""

    def _classes(*noms):
        """Classes Gtk/Adw présentes dans cette version de la bibliothèque (une classe absente est simplement ignorée)."""
        out = []
        for nom in noms:
            mod, _, cls = nom.partition(".")
            try:
                if mod == "Adw":
                    from gi.repository import Adw
                    c = getattr(Adw, cls, None)
                else:
                    c = getattr(Gtk, cls, None)
            except Exception:
                c = None
            if c is not None:
                out.append(c)
        return tuple(out)

    # Widgets de saisie/réglage qui ne sont pas des boutons : même infobulle automatique, tirée du texte déjà traduit par t() à l'écran.
    AUTRES = _classes("CheckButton", "Switch", "DropDown", "ComboBox", "SpinButton", "Scale", "Expander", "ColorButton", "FontButton",
                      "ColorDialogButton", "FontDialogButton", "Entry", "SearchEntry", "PasswordEntry", "TextView",
                      "Adw.EntryRow", "Adw.PasswordEntryRow", "Adw.SwitchRow", "Adw.ComboRow", "Adw.SpinRow")

    def _propre(w):
        """Texte que le widget porte lui-même (libellé, titre, texte d'invite), sinon ''."""
        for getter in ("get_label", "get_title", "get_placeholder_text"):
            f = getattr(w, getter, None)
            if f is None:
                continue
            try:
                v = f()
            except Exception:
                continue
            if isinstance(v, str) and v.strip():
                return v
        d = getattr(w, "get_dialog", None)  # ColorDialogButton / FontDialogButton : le titre est celui de leur dialogue
        if d is not None:
            try:
                v = d().get_title()
                if v and v.strip():
                    return v
            except Exception:
                pass
        if isinstance(w, Gtk.CheckButton):  # CheckButton dont le libellé est un widget enfant
            for genre, val, _ul in _textes(w):
                if genre == "label" and val.strip():
                    return val
        return ""

    def _voisin(w):
        """Libellé de la rangée : le Gtk.Label qui précède le widget dans son conteneur (sinon celui qui le suit)."""
        for pas in ("get_prev_sibling", "get_next_sibling"):
            k = getattr(w, pas)()
            sauts = 0
            while k is not None and sauts < 3:
                if isinstance(k, Gtk.Label) and k.get_text().strip() and len(k.get_text()) <= 120:
                    return k.get_text()
                k = getattr(k, pas)()
                sauts += 1
        return ""

    def auto_autre(w):
        """Infobulle automatique d'un widget non-bouton (CheckButton, Switch, liste déroulante, champ…) : son propre libellé/titre/texte
        d'invite, sinon le libellé de sa rangée. Ces textes passent déjà par t() à la création de l'interface, et l'interface est
        reconstruite au changement de langue : l'infobulle suit donc le français/anglais sans aucune clé de plus. Un widget dont aucun
        texte n'est trouvé n'a pas d'infobulle (jamais de texte inventé, jamais la valeur sélectionnée répétée)."""
        if not AUTRES or not isinstance(w, AUTRES):
            return ""
        try:
            txt = _propre(w) or _voisin(w)
            txt = re.sub(r"^[\W_]+", "", txt.replace("_", "") if getattr(w, "get_use_underline", lambda: False)() else txt).strip()
            txt = txt.rstrip(" :：")
            return txt if any(c.isalnum() for c in txt) else ""
        except Exception:
            if "auto_autre" not in vus:
                vus.add("auto_autre")
                journaliser_erreur()
        return ""

    def tip_of(w):
        """(texte, est_markup) de l'infobulle de `w` : le texte posé par set_tooltip_text/markup, sinon (boutons seulement) auto_text()."""
        txt = w.get_tooltip_text() or ""
        if txt.strip():
            return txt, False
        mk = w.get_tooltip_markup() or ""
        if mk.strip():
            return mk, True
        return (auto_text(w) or auto_autre(w)), False

    def find(w):
        cand = None  # widget non-bouton à texte automatique : l'infobulle posée d'un ancêtre passe avant
        while w is not None:
            if text_of(w).strip():
                return w
            par = w.get_parent()
            if cand is None and not isinstance(par, (Gtk.DropDown, Gtk.ComboBox)) and auto_autre(w):
                cand = w
            # bouton sans infobulle posée : la sienne vient de son libellé/icône (le bouton survolé prime sur l'infobulle d'un conteneur) ;
            # le bouton INTERNE d'un MenuButton / d'une liste déroulante est laissé à son parent
            if isinstance(w, BOUTONS) and not isinstance(par, (Gtk.MenuButton, Gtk.DropDown, Gtk.ComboBox)) and auto_text(w):
                return w
            w = par
        return cand

    def hide(*_):
        """Le curseur est parti : la bulle est supprimée."""
        st["target"] = None; st["txt"] = ""
        pop, st["pop"] = st["pop"], None
        if pop is not None:
            try:
                pop.popdown()
                pop.unparent()
            except Exception:
                journaliser_erreur()

    def afficher(w, txt, markup):
        """Le texte du widget survolé, tout de suite, sous lui (au-dessus s'il est en bas de la fenêtre)."""
        from gi.repository import Gdk
        racine = w.get_root()
        if racine is None:
            return
        hide()   # (jamais deux bulles à la fois)
        lab = Gtk.Label(label=txt, use_markup=markup, wrap=True, max_width_chars=48, xalign=0)
        pop = Gtk.Popover(autohide=False, has_arrow=False, can_target=False, focusable=False, css_classes=["gs-tip"])
        pop.set_child(lab)
        pop.set_parent(racine)   # parentée à la FENÊTRE, pas au bouton : la créer ou la supprimer ne touche jamais au bouton survolé
        xy = w.translate_coordinates(racine, 0, 0) or (0, 0)
        zone = Gdk.Rectangle()
        zone.x, zone.y, zone.width, zone.height = int(xy[0]), int(xy[1]), w.get_width(), w.get_height()
        pos, decal = Gtk.PositionType.BOTTOM, 10   # un peu écartée : la bulle ne se pose jamais sous le pointeur
        if racine.get_height() - (zone.y + zone.height) < 90:
            pos, decal = Gtk.PositionType.TOP, -10
        pop.set_pointing_to(zone)
        pop.set_position(pos)
        pop.set_offset(0, decal)
        pop.popup()
        st["pop"] = pop
        if w.get_has_tooltip():
            w.set_has_tooltip(False)   # une seule infobulle : celle de l'application

    def montrer(tgt):
        """Le widget a un texte (posé, ou i18n automatique) : sa bulle s'affiche."""
        try:
            txt, markup = tip_of(tgt)
            if not txt.strip():
                hide()
                return
            st["target"] = weakref.ref(tgt)
            trace(f"w{id(tgt)}", f"bulle pour {type(tgt).__name__} texte={txt[:50]!r}")
            afficher(tgt, txt, markup)
        except Exception:
            journaliser_erreur()   # l'infobulle native de GTK reprend la main sur ce widget
            try: tgt.set_has_tooltip(True)
            except Exception: pass

    def sur_entree(ctrl, *_):
        """Le curseur entre sur le bouton : sa bulle s'affiche."""
        try:
            tgt = find(ctrl.get_widget())
            if tgt is None:
                hide()
            else:
                montrer(tgt)
        except Exception:
            journaliser_erreur()

    def attach_bouton(b):
        """Survol propre à chaque bouton (Button, ToggleButton, MenuButton…), posé à sa création : ne dépend ni de la fenêtre qui le contient,
        ni de pick(). Un bouton a TOUJOURS son infobulle, où qu'il soit (barre d'activité, terminal, navigateur, panneaux…)."""
        if getattr(b, "_gy_tip_btn", False):
            return
        b._gy_tip_btn = True
        m = Gtk.EventControllerMotion()
        m.connect("enter", sur_entree)   # entrée du curseur -> la bulle s'affiche
        m.connect("leave", hide)         # sortie du curseur -> elle disparaît ; le retour sur le bouton la fait réapparaître
        b.add_controller(m)
        g = Gtk.GestureClick()
        g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        g.connect("pressed", hide)
        b.add_controller(g)

    def attach(w):
        m = Gtk.EventControllerMotion()
        m.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        m.connect("leave", hide)
        w.add_controller(m)
        g = Gtk.GestureClick()
        g.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        g.connect("pressed", hide)
        w.add_controller(g)

    win_init, pop_init = Gtk.Window.__init__, Gtk.Popover.__init__

    def _win(self, *a, **k):
        win_init(self, *a, **k)
        attach(self)
        k2 = Gtk.EventControllerKey()
        k2.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        k2.connect("key-pressed", lambda *_: hide() or False)
        self.add_controller(k2)
        self.connect("notify::is-active", lambda w, *_: hide() if not w.is_active() else None)   # seulement quand la fenêtre PERD le focus

    def _pop(self, *a, **k):
        pop_init(self, *a, **k)
        if "gs-tip" not in (k.get("css_classes") or []):
            attach(self)
    Gtk.Window.__init__, Gtk.Popover.__init__ = _win, _pop

    def _patch_bouton(cls):
        orig = cls.__init__

        def _init(self, *a, **k):
            orig(self, *a, **k)
            try:
                attach_bouton(self)
            except Exception:
                journaliser_erreur()
        cls.__init__ = _init
    def _patch_constructeurs(cls):
        """Gtk.Button.new_with_label(), new_from_icon_name(), SpinButton.new_with_range()… ne passent PAS par __init__ : leur résultat reçoit
        lui aussi son enter/leave, sinon ces boutons n'auraient que le filet de la fenêtre."""
        for nom in dir(cls):
            if not (nom == "new" or nom.startswith("new_")):
                continue
            try:
                orig = getattr(cls, nom)
                if not callable(orig):
                    continue

                def _mk(orig):
                    def _n(*a, **k):
                        w = orig(*a, **k)
                        try:
                            if w is not None:
                                attach_bouton(w)
                        except Exception:
                            journaliser_erreur()
                        return w
                    return _n
                setattr(cls, nom, staticmethod(_mk(orig)))
            except Exception:
                journaliser_erreur()
    for cls in BOUTONS:  # ToggleButton et LinkButton héritent de Gtk.Button
        _patch_bouton(cls)
        _patch_constructeurs(cls)
    for cls in AUTRES:  # même survol propre qu'un bouton : un widget de saisie a lui aussi son infobulle, où qu'il soit
        if not issubclass(cls, BOUTONS):
            _patch_bouton(cls)
            _patch_constructeurs(cls)


def install_global_window_reflow():
    """Toute fenêtre/dialogue, pas seulement la fenêtre principale et les réglages, se réorganise en portrait ou en
    écran étroit : même Reflow que le contenu de la fenêtre principale (rangées empilées, libellés à la ligne, champs et
    colonnes bornés à la largeur), annulé au retour en large. Un seul point de branchement ; les fenêtres dont le contenu
    est déjà un ResponsiveRoot (fenêtre principale, réglages de démarrage) gèrent leur propre Reflow et sont ignorées.
    Aucun widget n'est déplacé : le Reflow lit le contenu de la fenêtre au moment voulu."""
    from gi.repository import Gtk

    if getattr(Gtk.Window, "_gy_reflow_patched", False):
        return
    Gtk.Window._gy_reflow_patched = True

    def brancher(win, *_):
        if getattr(win, "_gy_reflow_on", False):
            return
        win._gy_reflow_on = True
        try:
            from .widgets.responsive import Reflow, ResponsiveRoot, TABLET_MAX_WIDTH, suivre_taille
        except Exception:
            journaliser_erreur()
            return
        reflow = Reflow(lambda: [win.get_child()])

        def tick(w, _clock):
            try:
                child = w.get_child()
                if child is None or isinstance(child, ResponsiveRoot):
                    return True  # contenu déplacé ailleurs, ou déjà géré par son propre Reflow
                largeur, hauteur = w.get_width(), w.get_height()
                if largeur > 0 and hauteur > 0:
                    reflow.set_narrow(hauteur > largeur or largeur <= TABLET_MAX_WIDTH)
            except Exception:
                journaliser_erreur()
            return True
        suivre_taille(win, tick)

    orig_init = Gtk.Window.__init__

    def _init(self, *args, **kwargs):
        orig_init(self, *args, **kwargs)
        self.connect("map", brancher)
    Gtk.Window.__init__ = _init


def install_menu_list_style():
    """Boutons menu (Gtk.MenuButton) : leur popover reçoit le style de liste déjà défini pour
    les Gtk.ListBox (explorateur système...) — classe `.menu-list`, voir styles.py. Un seul
    point : à chaque affichage du popover, toute boîte verticale qui contient au moins 2
    boutons directs est marquée. Rien d'autre dans l'app n'est touché."""
    from gi.repository import Gtk

    if getattr(Gtk.MenuButton, "_gy_menulist_patched", False):
        return
    Gtk.MenuButton._gy_menulist_patched = True

    def tag(pop):
        todo = [pop]
        while todo:
            w, kids, c = todo.pop(), [], None
            c = w.get_first_child()
            while c is not None:
                kids.append(c)
                c = c.get_next_sibling()
            todo.extend(kids)
            if (isinstance(w, Gtk.Box) and w.get_orientation() == Gtk.Orientation.VERTICAL
                    and sum(isinstance(k, Gtk.Button) for k in kids) >= 2):
                w.add_css_class("menu-list")

    orig = Gtk.MenuButton.set_popover

    def set_popover(self, pop):
        orig(self, pop)
        if pop is not None:
            pop.connect("map", tag)
    Gtk.MenuButton.set_popover = set_popover


def widen_preference_clamps(root, max_size=100000):
    """AdwPreferencesGroup/Page bride en interne la largeur de son contenu
    à une colonne étroite (via un widget de type "Clamp" caché, pensé pour
    la lisibilité d'une page de préférences classique) — ce qui laisse de
    grandes bandes vides de chaque côté une fois la fenêtre en plein écran.

    BUG CORRIGÉ : la version précédente ne testait que `isinstance(root,
    Adw.Clamp)`. Or Adw.PreferencesPage ne bride PAS son contenu avec un
    Adw.Clamp mais avec un Adw.ClampScrollable — une classe distincte de
    libadwaita qui n'hérite PAS de Adw.Clamp (les deux widgets partagent
    juste le même comportement de mise en page, sans lien de classe). Le
    test isinstance ne matchait donc jamais le vrai widget responsable de
    la bande étroite, et la fonction ne faisait rien d'utile : elle
    parcourait tout l'arbre pour ne jamais trouver de correspondance. D'où
    l'espace vide qui persistait malgré cet appel.

    On teste maintenant Adw.Clamp ET Adw.ClampScrollable explicitement, et
    on ajoute un filet de sécurité par nom de classe ("Clamp" dans le nom
    du type) pour rester valable si libadwaita introduit encore un autre
    widget de ce genre à l'avenir (AdwClampLayout appliqué à un nouveau
    widget, par exemple) sans qu'on ait à modifier ce code à nouveau.

    Parcourt récursivement le sous-arbre de widgets à partir de `root` et
    repousse la largeur maximale de chaque widget de type Clamp rencontré
    pour qu'il s'étende sur toute la largeur disponible plutôt que de
    rester bridé à sa valeur par défaut (~400-600px). À appeler une fois
    le contenu (page/groupes/lignes) entièrement construit."""
    from gi.repository import Adw
    clamp_types = tuple(
        cls for cls in (getattr(Adw, "Clamp", None), getattr(Adw, "ClampScrollable", None))
        if cls is not None
    )
    is_clamp = (clamp_types and isinstance(root, clamp_types)) or "Clamp" in type(root).__name__
    if is_clamp:
        try:
            root.set_maximum_size(max_size)
            root.set_tightening_threshold(max_size)
        except Exception:
            journaliser_erreur()  # widget qui a "Clamp" dans son nom mais pas ces propriétés : on l'ignore sans planter
    child = root.get_first_child()
    while child is not None:
        widen_preference_clamps(child, max_size)
        child = child.get_next_sibling()


# ═══════════════════════════════════════════════════════════════════════
#  LANCEMENT D'APPLICATIONS GRAPHIQUES DEPUIS UN PROCESS ROOT
# ═══════════════════════════════════════════════════════════════════════
def get_graphical_session_user():
    """Retourne (uid, nom) de l'utilisateur de la session graphique réelle,
    même si ce process tourne en root (app lancée avec `sudo` pour d'autres
    fonctionnalités système du Panneau de contrôle)."""
    user = os.environ.get("SUDO_USER") or os.environ.get("PKEXEC_UID")
    if user:
        try:
            import pwd
            pw = pwd.getpwuid(int(user)) if user.isdigit() else pwd.getpwnam(user)
            return pw.pw_uid, pw.pw_name
        except Exception:
            journaliser_erreur()
    try:
        out = subprocess.run(["loginctl", "list-sessions", "--no-legend"],
                              capture_output=True, text=True, timeout=5).stdout
        for line in out.splitlines():
            parts = line.split()
            if len(parts) < 3:
                continue
            session_id, uid, uname = parts[0], parts[1], parts[2]
            info = subprocess.run(["loginctl", "show-session", session_id, "-p", "Type", "-p", "Active"],
                                   capture_output=True, text=True, timeout=5).stdout
            if "Active=yes" in info and "Type=wayland" in info:
                return int(uid), uname
    except Exception:
        journaliser_erreur()
    return None, None


def ensure_root_session_env():
    """Si l'app tourne en root, propage DBUS_SESSION_BUS_ADDRESS/XDG_RUNTIME_DIR/
    WAYLAND_DISPLAY vers la vraie session graphique AVANT toute init GTK/GIO (à
    appeler tout en tête de app.py, avant `import gi`). Sans ça, en root,
    GIO ne peut pas joindre le bus de session de l'utilisateur réel : le
    GVolumeMonitor ne voit plus les disques/volumes montés (« les disques
    disparaissent »), et les sélecteurs de fichiers (Gtk.FileDialog,
    portail/favoris/récents) se figent ou restent inutilisables. Mêmes
    variables que celles déjà utilisées pour gnome-extensions/dconf, mais
    appliquées ici au process entier (GTK/GIO tournent in-process, pas de
    sous-process à relancer comme pour ces derniers)."""
    if os.geteuid() != 0:
        return
    uid, uname = get_graphical_session_user()
    if not uname:
        return
    os.environ["XDG_RUNTIME_DIR"] = f"/run/user/{uid}"
    os.environ["DBUS_SESSION_BUS_ADDRESS"] = f"unix:path=/run/user/{uid}/bus"
    os.environ.setdefault("WAYLAND_DISPLAY", "wayland-0")


def force_software_renderer_workaround():
    """Contournement du glitch d'affichage GTK4 (contenu qui disparaît au
    survol de la souris, y compris dans les menus contextuels natifs
    Cut/Copy/Paste du terminal et des Gtk.Entry de la page de config) :
    le moteur de rendu par défaut GSK/OpenGL laisse passer un frame non
    initialisé lors des repaints déclenchés par les changements d'état
    "prelight" (hover), quelle que soit la règle CSS. Aucune CSS ne peut
    empêcher ce repaint (c'est un changement d'état interne du widget, pas
    juste une couleur), donc on bascule sur le renderer logiciel Cairo/NGL
    (pas de composition GL) — plus lent mais sans ce glitch. À appeler tout
    en tête de app.py, avant `import gi` (avant toute init GTK)."""
    os.environ.setdefault("GSK_RENDERER", "cairo")


def webkit_acceleration_voulue() -> bool:
    """True si l'accélération matérielle de WebKit est explicitement demandée (GSC_WEBKIT_ACCEL=1), pour comparer avec le réglage
    par défaut (rendu logiciel, sans gel). Un seul endroit lit cette variable."""
    return os.environ.get("GSC_WEBKIT_ACCEL", "") == "1"


def force_webkit_sans_gel():
    """Garde X11 (GDK_BACKEND=x11, voir force_wayland_backend) MAIS supprime la lenteur / le blocage du défilement DANS les pages WebKit
    (le reste de l'interface GTK n'est pas concerné).

    Cause : la machine n'a pas de GPU. WebKitGTK compose pourtant ses pages en accéléré (compositing GL + tampons DMABuf) ; sans GPU, ce GL
    est émulé par le processeur (llvmpipe) et chaque image du défilement coûte très cher, puis GTK (moteur GSK forcé sur Cairo, voir
    force_software_renderer_workaround) doit encore recopier le résultat. Le défilement « charge » donc à chaque mouvement. On coupe, côté
    WebKit seulement, tout ce qui suppose un GPU :
    - WEBKIT_DISABLE_DMABUF_RENDERER=1 : plus de tampons DMABuf entre le processus web et GTK (mémoire partagée à la place) ;
    - WEBKIT_DISABLE_COMPOSITING_MODE=1 : plus de compositing GL dans le processus web (rendu logiciel direct, le plus léger sans GPU).
    Ces variables sont héritées par les processus enfants de WebKit (WebProcess, NetworkProcess), donc valables pour TOUTES les WebViews de
    l'app, même celles que le constructeur ne règle pas (voir appliquer_rendu_webkit_sans_gel pour la couche « réglages »).
    setdefault : une valeur déjà posée en ligne de commande garde la main ; GSC_WEBKIT_ACCEL=1 laisse WebKit accélérer (pour comparer).
    À appeler tout en tête de app.py, avant `import gi`, comme force_wayland_backend."""
    if webkit_acceleration_voulue():
        return
    os.environ.setdefault("WEBKIT_DISABLE_DMABUF_RENDERER", "1")
    os.environ.setdefault("WEBKIT_DISABLE_COMPOSITING_MODE", "1")


def appliquer_rendu_webkit_sans_gel(webview, webkit=None) -> None:
    """Deuxième couche, par vue : politique d'accélération NEVER (rendu logiciel) et défilement fluide animé coupé (sans GPU, l'animation
    de défilement repeint la page des dizaines de fois par geste, à la main du processeur ; la molette avance alors directement).
    Posé sur les réglages de la WebView, au cas où les variables d'environnement de force_webkit_sans_gel() n'auraient pas été prises en
    compte par cette version de WebKitGTK. Sans effet si GSC_WEBKIT_ACCEL=1 ou si cette version n'expose pas un réglage. Ne lève jamais :
    une page doit toujours pouvoir s'ouvrir."""
    if webkit_acceleration_voulue():
        return
    try:
        if webkit is None:
            import sys
            webkit = sys.modules.get("gi.repository.WebKit") or sys.modules.get("gi.repository.WebKit2")
        if webkit is None:
            return
        st = webview.get_settings()
        st.set_hardware_acceleration_policy(webkit.HardwareAccelerationPolicy.NEVER)
        st.set_enable_smooth_scrolling(False)
    except Exception:  # noqa: BLE001
        journaliser_erreur()


def brancher_recuperation_webkit(webview) -> None:
    """Filet de sécurité : si le processus web d'une WebView s'arrête (plantage, mémoire, blocage tué par WebKit), la page est rechargée
    toute seule au lieu de rester vide/figée jusqu'à un rechargement manuel. Au plus 3 rechargements par minute et par vue : pas de boucle
    si la page replante aussitôt. Branché une seule fois par vue ; ne lève jamais."""
    try:
        if getattr(webview, "_gy_recup", False):
            return
        webview._gy_recup = True
        import time
        from gi.repository import GLib
        essais = []

        def _termine(wv, *_a):
            maintenant = time.monotonic()
            essais[:] = [x for x in essais if maintenant - x < 60]
            if len(essais) >= 3:
                return
            essais.append(maintenant)
            GLib.idle_add(lambda: (wv.reload(), False)[1])

        webview.connect("web-process-terminated", _termine)
    except Exception:  # noqa: BLE001
        journaliser_erreur()


def webkit_vue_sans_gel(webview, webkit=None) -> None:
    """Point d'entrée UNIQUE pour toute WebView : rendu sans gel au défilement + rechargement automatique si le processus web s'arrête.
    À appeler juste après la création d'une WebView (idempotent : sans danger si une vue passe par plusieurs chemins)."""
    appliquer_rendu_webkit_sans_gel(webview, webkit)
    brancher_recuperation_webkit(webview)


def force_no_vulkan():
    """Vulkan est INTERDIT dans toute l'appli : jamais utilisé, jamais initialisé, par aucune bibliothèque (GTK/GDK, WebKit et ses
    processus enfants, qui héritent de cet environnement). Sur les anciens GPU Intel (ex. Haswell) le pilote Vulkan « anv » est incomplet et
    son seul chargement peut faire planter le process (Segmentation fault). On coupe donc à la source :
    - GDK_DISABLE=vulkan (GTK ≥ 4.14) et GDK_DEBUG=vulkan-disable (GTK plus ancien) : GDK n'ouvre aucun contexte Vulkan ;
    - le chargeur Vulkan lui-même ne trouve plus aucun pilote (variables lues par TOUTE bibliothèque qui tenterait de le sonder).
    Affectation directe (pas setdefault) : une valeur héritée de l'environnement ne doit jamais ré-autoriser Vulkan.
    À appeler tout en tête de app.py, avant `import gi`, comme force_software_renderer_workaround."""
    def _ajoute(var, valeur):
        morceaux = [m for m in os.environ.get(var, "").replace(",", " ").split() if m]
        if valeur not in morceaux:
            morceaux.append(valeur)
        os.environ[var] = ",".join(morceaux)
    _ajoute("GDK_DISABLE", "vulkan")
    _ajoute("GDK_DEBUG", "vulkan-disable")
    os.environ["VK_LOADER_DRIVERS_DISABLE"] = "*"      # chargeur Vulkan récent : aucun pilote chargé
    os.environ["VK_DRIVER_FILES"] = "/nonexistent"     # chargeur récent (nom actuel de la variable)
    os.environ["VK_ICD_FILENAMES"] = "/nonexistent"    # ancien nom de la même variable


def env_graphique_sans_vulkan() -> list:
    """Variables « NOM=valeur » à transmettre à tout programme graphique lancé par sudo / pkexec / `sudo -u` : ces commandes EFFACENT l'environnement,
    donc le blocage de force_no_vulkan() (posé dans CE process) n'arrive pas jusqu'à l'outil lancé. Sans elles, l'outil sonde Vulkan tout seul
    (« MESA-INTEL: Haswell Vulkan support is incomplete ») et peut planter ; sans XDG_SESSION_TYPE il affiche
    « Unsupported or missing session type '' ». Même liste pour tous les lanceurs : un seul endroit."""
    return ["GDK_DISABLE=vulkan", "GDK_DEBUG=vulkan-disable", "VK_LOADER_DRIVERS_DISABLE=*",
            "VK_DRIVER_FILES=/nonexistent", "VK_ICD_FILENAMES=/nonexistent",
            "XDG_SESSION_TYPE=" + (os.environ.get("XDG_SESSION_TYPE") or "wayland")]


def force_wayland_backend():
    """Force GTK4 en Wayland natif, sans XWayland (plus aucun passage par X11).

    À appeler tout en tête de app.py, avant `import gi` : GDK choisit son backend à l'init.
    Aucune variable GTK_IM_MODULE n'est imposée : en Wayland natif, la saisie passe par le protocole
    text-input du bureau (ibus/fcitx compris)."""
    os.environ.setdefault("GDK_BACKEND", "x11")   # setdefault : GDK_BACKEND=wayland en ligne de commande permet de comparer
    os.environ.pop("GTK_IM_MODULE", None)


def force_in_process_dialogs():
    """Force les sélecteurs de fichiers (Gtk.FileDialog / Gtk.FileChooserDialog)
    à s'afficher DANS le processus de l'app, jamais via le portail XDG du
    bureau : un dialogue de portail est dessiné par le bureau, hors de
    portée du CSS de styles.py (coins arrondis, ombre, thème du système).
    En processus, il subit le reset global `*` (interface carrée). À appeler
    en tête de app.py, avant `import gi`, comme force_wayland_backend."""
    os.environ["GTK_USE_PORTAL"] = "0"


def disable_recent_files_tracking():
    """Empêche GTK4 d'enregistrer les dossiers/fichiers ouverts via
    Gtk.FileDialog (panneau « Emplacements récents »). Ce panneau est géré
    en interne par GtkRecentManager, qui lit/écrit
    ~/.local/share/recently-used.xbel — il n'existe aucune propriété
    publique sur Gtk.FileDialog pour le désactiver dialogue par dialogue.

    On neutralise donc la source : le fichier .xbel est remplacé par un
    lien symbolique vers /dev/null, ce qui rend toute écriture (ajout d'un
    nouvel emplacement) silencieusement sans effet, et vide au passage
    l'historique déjà présent. Cohérent avec le fait que Serena
    tourne en live-boot : aucune trace des projets ouverts ne doit
    persister sur la session.

    À appeler tout en tête de app.py, avant `import gi` (comme
    ensure_root_session_env), sinon GTK peut avoir déjà chargé/mis en cache
    le fichier .xbel existant en mémoire pour la durée du process.
    """
    try:
        data_home = Path(os.environ.get("XDG_DATA_HOME") or (Path.home() / ".local" / "share"))
        recent_file = data_home / "recently-used.xbel"
        data_home.mkdir(parents=True, exist_ok=True)
        if recent_file.is_symlink() and os.readlink(recent_file) == "/dev/null":
            return  # déjà neutralisé
        if recent_file.exists() or recent_file.is_symlink():
            recent_file.unlink()
        recent_file.symlink_to("/dev/null")
    except OSError:
        # Live-boot en lecture seule, permissions, etc. : on ne bloque
        # jamais le démarrage de l'app pour ça.
        journaliser_erreur()


def as_session_user(cmd: list) -> list:
    """Si ce process tourne en root, préfixe `cmd` pour l'exécuter dans la
    session de l'utilisateur graphique réel (bus D-Bus de session + DISPLAY
    inclus), au lieu de root qui n'a accès ni à l'un ni à l'autre. Sans effet
    si on n'est pas root.

    C'est la cause du bug « certaines applications ne s'ouvrent pas via
    Ouvrir avec… quand l'app tourne en root » : une appli graphique lancée
    directement en root échoue silencieusement (beaucoup refusent carrément
    de démarrer en root, ou plantent faute d'accès au bus D-Bus/affichage
    de la session utilisateur réelle) — il faut la relancer explicitement
    dans cette session, comme déjà fait pour dconf/gnome-extensions."""
    if os.geteuid() != 0:
        return cmd
    uid, uname = get_graphical_session_user()
    if not uname:
        return cmd
    return [
        "sudo", "-u", uname,
        "env",
        f"DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/{uid}/bus",
        f"XDG_RUNTIME_DIR=/run/user/{uid}",
        f"WAYLAND_DISPLAY={os.environ.get('WAYLAND_DISPLAY', 'wayland-0')}",
        *env_graphique_sans_vulkan(),   # sudo a effacé l'environnement : sans Vulkan + type de session transmis explicitement
    ] + cmd

# ═══════════════════════════════════════════════════════════════════════
#  GLOBAL CONFIGURATION
# ═══════════════════════════════════════════════════════════════════════
APP_ID   = "org.gykhamine.studio"
VERSION  = "3.3.1"
SCRIPT_DIR = Path(__file__).parent.resolve()
_LOGO_PAQUET = SCRIPT_DIR / "icon" / "serena_logo.png"   # livré avec le paquet ; à défaut, l'ancien emplacement système
LOGO_PATH  = _LOGO_PAQUET if _LOGO_PAQUET.exists() else Path("/usr/share/Gykhamine/icon/gykhamine_logo.png")

def _compute_gs_root_dir() -> Path:
    """Dossier racine des données de l'application (conf/, db/, logs/, plugins/, browser/...) = ~/Gykhamine par défaut
    (gy_machine.dossier_travail_defaut), TOUJOURS inscriptible, en live comme en persistant. Il ne dépend plus de l'emplacement
    du code ni du binaire (Nuitka --onefile, /usr/share/Gykhamine, média live : lecture seule ou éphémère), donc ne change
    jamais d'un lancement à l'autre. Le dossier choisi ensuite par l'utilisateur ou par GSC_WORK_DIR garde la main."""
    return dossier_travail_defaut()


# ═══════════════════════════════════════════════════════════════════════
#  CHEMINS FIXES — SYSTÈME PERSISTANT (installation définitive, plus de live-USB)
# ═══════════════════════════════════════════════════════════════════════
# Depuis la version installée en persistant, il n'y a plus de partition GY
# amovible à monter/sélectionner au premier lancement : le logiciel et ses
# données vivent à des emplacements fixes du système.
#   - llama-server : binaire système, dans /bin
#   - modèle GGUF  : dans <dossier de travail>/models (comme tout le reste ; seuls les chemins système restent fixes)
#   - PostgreSQL   : directement sous /var (pas de périphérique/partition à monter)
GY_DATA_DIR = Path("/home/gy/.local/GSCODE")

# Dossier racine du projet (celui qui contient GS.py, le point d'entrée) :
# config.py est dans gscode/gykhamine_studio/, donc son grand-parent est ce
# dossier racine. Les logs et la DB vivent par défaut ici (dossiers "logs/"
# et "db/" à côté de GS.py), et non plus sous ~/.local/GSCODE.
def _ensure_writable_root(root: Path) -> Path:
    """Vérifie que `root` accepte la création de sous-dossiers (conf/, db/,
    logs/, plugins/ en dépendent tous). Si `root` appartient à un autre
    utilisateur (cas typique : /usr/share/Gykhamine/gscode/ possédé par
    root, appli lancée par un utilisateur normal), un simple mkdir() sur
    un sous-dossier lève PermissionError — et comme CONF_DIR.mkdir() plus
    bas s'exécute À L'IMPORT du module, ça plante l'appli avant même
    l'affichage de la fenêtre.

    Repli : le dossier du code source lui-même, calculé via
    `Path(__file__).resolve().parent.parent` — c'est-à-dire EXACTEMENT la
    même valeur que `root` en usage normal (config.py vit dans
    gscode/gykhamine_studio/, son grand-parent est gscode/, voir
    commentaire au-dessus de GS_ROOT_DIR). Ce n'est donc pas un nouvel
    emplacement arbitraire : ça ne diffère de `root` qu'en mode Nuitka
    --onefile packagé (où _compute_gs_root_dir() priorise
    __compiled__.containing_dir pour la stabilité entre lancements — voir
    son docstring). Objectif de ce repli : que conf/db/logs/plugins
    restent TOUJOURS regroupés dans un seul et même dossier, jamais
    éclatés entre plusieurs emplacements selon lequel a échoué.
    """
    # Aucune création ici : ce dossier n'est que le défaut. Le créer à chaque import laissait un dossier ~/Gykhamine vide
    # même quand le dossier de travail réel est ailleurs (disque externe). On vérifie seulement qu'il serait inscriptible :
    # soit lui-même s'il existe, soit son plus proche parent existant. Il se crée à la première écriture réelle.
    try:
        cible = root
        while not cible.exists() and cible != cible.parent:
            cible = cible.parent
        if not os.access(cible, os.W_OK | os.X_OK):
            raise PermissionError(str(cible))
        return root
    except (PermissionError, OSError):
        fallback = Path(__file__).resolve().parent.parent
        if fallback != root:
            print(f"⚠️ {root} non inscriptible — repli sur {fallback} (conf/db/logs/plugins regroupés ici)")
        return fallback


GS_ROOT_DIR = _ensure_writable_root(_compute_gs_root_dir())   # ~/Gykhamine (repli sur le dossier du code seulement si le dossier personnel lui-même refuse l'écriture)

# ═══════════════════════════════════════════════════════════════════════
#  FICHIER DE BOOTSTRAP — dernier dossier de travail configuré
# ═══════════════════════════════════════════════════════════════════════
# Le dossier de travail n'est plus redemandé à chaque démarrage : une fois
# configuré une première fois (voir StartupPathsDialog, affiché uniquement
# tant qu'aucun choix n'a jamais été fait), il est mémorisé ici et réutilisé
# automatiquement à chaque lancement suivant — modifiable ensuite à tout
# moment depuis les Paramètres (widgets/settings_dialog.py, tout premier
# groupe). Ce choix ne peut pas être mémorisé dans la base SQLite elle-même
# puisque son emplacement est justement ce qu'on cherche à déterminer avant
# de pouvoir l'ouvrir : on le garde donc dans ce petit fichier JSON à part, rangé sous le dossier de travail de départ
# (GSC_WORK_DIR / .env, sinon le défaut : voir last_work_dir).
LEGACY_STARTUP_FILE = Path.home() / ".config" / "gykhamine-studio" / "last_startup_paths.json"  # ancien emplacement : lu en repli, plus jamais écrit


def startup_paths_file(wd) -> Path:
    """<dossier de travail>/conf/last_startup_paths.json : le choix mémorisé est rangé DANS un dossier de travail (voir last_work_dir)."""
    return Path(wd) / "conf" / "last_startup_paths.json"

def derive_work_dir_paths(work_dir: str) -> dict:
    """Calcule — SANS RIEN MUTER — les chemins par défaut (DB, logs, plugins,
    modèles) qui découlent d'un dossier de travail donné, avec exactement
    les mêmes règles que apply_work_dir() ci-dessous (y compris la détection
    d'une base déjà existante à plat, ancien layout).

    Objectif : le dossier de travail est LA priorité absolue — tant qu'il
    n'est pas connu, aucun de ces chemins (à commencer par la DB) ne peut
    être déterminé. Et dès qu'un dossier de travail est choisi ou seulement
    saisi/prévisualisé (même sans avoir encore cliqué sur Enregistrer), on
    suppose que TOUS ces enregistrements iront dedans : cette fonction pure
    permet un aperçu en direct de cette conséquence (voir
    widgets/settings_dialog.py, synchronisation live des champs DB/logs/
    plugins/modèles dès que le champ "dossier de travail" change) avant
    même que le nouveau dossier ne soit réellement appliqué/enregistré."""
    wd = Path(work_dir) if work_dir else Path(DEFAULT_CONFIG.get("work_dir", ""))
    nested_db = wd / "db" / "gykhamine_studio.db"
    legacy_db = wd / "gykhamine_studio.db"
    # Détection auto d'un dossier déjà utilisé : si une base existe déjà à
    # plat à la racine (ancien layout) et qu'aucune base n'existe encore au
    # nouvel emplacement imbriqué, on s'aligne dessus au lieu de créer une
    # base neuve vide qui masquerait la config/cache déjà présents.
    db_path = str(legacy_db) if (legacy_db.exists() and not nested_db.exists()) else str(nested_db)
    models_dir = wd / "models"
    return {
        "db_path": db_path,
        "log_file_path": str(wd / "logs" / "studio.log"),
        "plugins_dir": str(wd / "plugins"),
        "docker_files_dir": str(wd / "docker"),
        "docker_data_root": str(wd / "docker" / "data"),
        # Tout ce que produisent les services vit aussi dans le dossier de travail, un dossier par nature de sortie.
        "redis_data_dir": str(wd / "redis" / "data"),
        "redis_env_path": str(wd / "redis" / ".env"),
        "nfs_export_dir": str(wd / "nfs" / "export"),
        "nfs_client_mount_point": str(wd / "nfs" / "mount"),
        "nginx_static_path": str(wd / "nginx" / "statics"),
        "nginx_media_path": str(wd / "nginx" / "media"),
        "coturn_dir": str(wd / "coturn"),
        "pg_backup_dir": str(wd / "backups" / "postgres"),
        "llama_model_path": str(models_dir / "llama" / Path(DEFAULT_CONFIG["llama_model_path"]).name),
        "whisper_model_path": str(models_dir / "whisper" / Path(DEFAULT_CONFIG["whisper_model_path"]).name),
        "crispasr_model_path": str(models_dir / "crispasr" / Path(DEFAULT_CONFIG["crispasr_model_path"]).name),
    }


def get_projects_root(work_dir: str) -> Path:
    """Sous-dossier fixe du dossier de travail où vivent TOUS les projets
    (work_dir/projects/<nom>) — que ce soit un projet créé directement ici
    (🆕 Nouveau projet Django) ou une copie d'un projet ouvert depuis un
    autre emplacement du disque (📂 Ouvrir un projet). Un sous-dossier par
    projet, comme le comportement existant avant cette règle (chaque projet
    gardait déjà son propre chemin distinct dans "Récents"/last_project) —
    seule la racine change : tout est désormais confiné sous le dossier de
    travail, jamais dispersé ailleurs sur le disque. Voir app.py:
    _copy_project_into_work_dir / _open_new_project_dialog."""
    wd = Path(work_dir) if work_dir else Path(DEFAULT_CONFIG.get("work_dir", ""))
    return wd / "projects"


# Un dossier par nature de sortie sous le dossier de travail : TOUT ce que le logiciel produit y est rangé
# (voir work_subdir). Ajouter une nature de sortie = l'ajouter ici, jamais écrire ailleurs.
WORK_SUBDIRS = (
    "db", "logs", "models", "plugins", "projects", "docker", "automation", "local", "browser", "conf", "env",   # état, données et réglages du logiciel
    "exports", "captures", "archives", "gyboard", "downloads", "backups",                       # fichiers produits pour l'utilisateur
    "redis", "nfs", "nginx", "coturn", "cluster_dns", "cluster_ssh", "servers", "notebook",                                   # sorties des services
    "temp", "updates",                                                                           # fichiers temporaires (tempfile + TMPDIR) ; mises à jour de projet en attente
    "media",                                                                                     # dossier média (réservé)
    "blackops",                                                                                  # projet Django Black Ops (API du modèle de l'utilisateur)
)


def _work_root() -> Path:
    return Path(DEFAULT_CONFIG.get("work_dir") or GS_ROOT_DIR)


def work_subdir(name: str, *parts: str, create: bool = True) -> Path:
    """<dossier de travail>/<name>/<parts…> — point de passage UNIQUE de toute sortie du logiciel (exports, captures,
    téléchargements, sauvegardes…). Chemin recalculé à chaque appel : il suit le dossier de travail choisi.
    Le dossier est créé (sans erreur si impossible : volume pas encore monté, lecture seule)."""
    p = _work_root().joinpath(name, *parts)
    if create:
        try:
            p.mkdir(parents=True, exist_ok=True)
        except OSError:
            journaliser_erreur()
    return p


def start_in_work_dir(dialog, name: str, *parts: str):
    """Dossier de départ d'un Gtk.FileDialog = <dossier de travail>/<name>/… : la sortie se range dans SON dossier. Renvoie `dialog`."""
    from gi.repository import Gio
    dialog.set_initial_folder(Gio.File.new_for_path(str(work_subdir(name, *parts))))
    return dialog


def _prepare_work_tree(wd: Path):
    """Crée l'arborescence standard du dossier de travail et y redirige les fichiers temporaires : tempfile.tempdir
    (tout le code Python) et TMPDIR (sous-processus). Sans effet si le dossier n'est pas inscriptible (volume non monté)."""
    try:
        for name in WORK_SUBDIRS:
            (wd / name).mkdir(parents=True, exist_ok=True)
        tmp = wd / "temp"
        if not os.access(tmp, os.W_OK):
            return
        tempfile.tempdir = str(tmp)
        os.environ["TMPDIR"] = str(tmp)
    except (OSError, ValueError):
        journaliser_erreur()


def apply_work_dir(work_dir: str):
    """Applique le dossier de travail choisi (page de configuration
    SettingsDialog au démarrage, voir app.py: _on_activate, ou depuis les
    Paramètres ⚙ ensuite) à toutes les routes PAR DÉFAUT : base
    de données, logs, modèles (llama.cpp + whisper.cpp), rangés sous
    work_dir/db, work_dir/logs, work_dir/models. Les projets Django vivent
    aussi sous ce dossier (work_dir/projects/<nom>, voir get_projects_root)
    — toute création se fait directement là, et l'ouverture d'un projet
    situé ailleurs en copie le contenu là avant de l'ouvrir (app.py).
    Toute SORTIE du logiciel (exports, captures, téléchargements, sauvegardes,
    sorties des services, fichiers temporaires) va aussi sous ce dossier,
    chacune dans son sous-dossier (WORK_SUBDIRS, work_subdir).
    DEFAULT_CONFIG est mutable et relu par load_config()/_get_db_path() à
    chaque appel sans argument dans tout le reste de l'app : une seule
    mutation ici suffit pour toute la session. Toute valeur déjà personnalisée
    et sauvegardée dans la base de CE dossier reprendra le dessus au
    chargement (load_config), cette fonction ne fixe que les défauts."""
    wd = Path(work_dir)
    DEFAULT_CONFIG["work_dir"] = str(wd)
    DEFAULT_CONFIG.update(derive_work_dir_paths(work_dir))
    for serveur in ("llama", "whisper", "crispasr"):      # un dossier de modèles par serveur
        try:
            (Path(DEFAULT_CONFIG["llama_model_path"]).parent.parent / serveur).mkdir(parents=True, exist_ok=True)
        except OSError:
            journaliser_erreur()
    _prepare_work_tree(wd)
    adopt_legacy_conf()
    from .droits import veiller
    veiller(lambda: DEFAULT_CONFIG.get("work_dir"))   # tout appartient à un seul propriétaire
    try:   # réglages gardés en mémoire tant que le dossier de travail n'existait pas (zoom du texte de l'écran des conditions)
        from . import text_zoom
        text_zoom.persister()
    except Exception:
        journaliser_erreur()


def install_work_dir_dialogs():
    """Les sélecteurs de fichiers (Gtk.FileDialog, Gtk.FileChooserDialog) s'ouvrent par défaut DANS le dossier de travail
    (enregistrer → exports/), sauf si l'appelant a choisi lui-même un dossier de départ (set_initial_folder /
    set_current_folder appelés après coup l'emportent). Un seul branchement pour tous les dialogues, présents et futurs.
    Idempotent. À appeler au démarrage, avec les autres install_global_*."""
    from gi.repository import Gtk, Gio
    if getattr(Gtk.FileDialog, "_gy_work_dir_patched", False):
        return
    Gtk.FileDialog._gy_work_dir_patched = True

    def _wrap(name, sub):
        orig = getattr(Gtk.FileDialog, name)

        def _patched(self, *args, **kwargs):
            try:
                if self.get_initial_folder() is None and self.get_initial_file() is None:
                    self.set_initial_folder(Gio.File.new_for_path(str(work_subdir(sub) if sub else _work_root())))
            except Exception:
                journaliser_erreur()
            return orig(self, *args, **kwargs)
        setattr(Gtk.FileDialog, name, _patched)

    for _n in ("open", "open_multiple", "select_folder", "select_multiple_folders"):
        if hasattr(Gtk.FileDialog, _n):
            _wrap(_n, "")
    if hasattr(Gtk.FileDialog, "save"):
        _wrap("save", "exports")

    _orig_chooser_init = Gtk.FileChooserDialog.__init__

    def _chooser_init(self, *args, **kwargs):
        _orig_chooser_init(self, *args, **kwargs)
        try:
            self.set_current_folder(Gio.File.new_for_path(str(work_subdir("exports") if self.get_action() == Gtk.FileChooserAction.SAVE
                                                              else _work_root())))
        except Exception:
            journaliser_erreur()
    Gtk.FileChooserDialog.__init__ = _chooser_init


# ═══════════════════════════════════════════════════════════════════════
#  VOLUME GY — point de montage FIXE
# ═══════════════════════════════════════════════════════════════════════
# Gravé en dur (jamais dérivé dynamiquement) : toute la stratégie de dossier
# de travail — et les chemins par défaut des modèles llama.cpp/whisper.cpp/
# crispasr ci-dessous, déjà câblés dessus — en dépend directement. Si la
# partition qui doit héberger le dossier de travail n'est pas encore montée
# au moment de la configuration, mount_volume_at() permet de la monter ici
# avant de saisir/choisir le chemin du dossier de travail (voir
# widgets/startup_paths_dialog.py pour le premier lancement et
# widgets/volume_mount_row.py pour les Paramètres ensuite).
GY_VOLUME_MOUNT_POINT = "/run/media/gy/GY"


def _resoudre_dev(dev: str) -> str:
    """« UUID=… », « LABEL=… », « PARTUUID=… » -> chemin /dev réel (via /dev/disk/by-…) ; un chemin /dev/… reste tel quel."""
    m = re.match(r"(UUID|LABEL|PARTUUID)=(.+)", dev or "")
    if not m:
        return dev
    return os.path.realpath(f"/dev/disk/by-{m.group(1).lower()}/{m.group(2)}")


def mount_volume_at(device_path: str, mount_point: str = GY_VOLUME_MOUNT_POINT):
    """Monte `device_path` (ex: /dev/sdb1) avec les droits de l'UTILISATEUR, via udisksctl (sous /run/media/<utilisateur>/<nom>) :
    jamais de root (ni sudo ni pkexec). Si le disque se monte ailleurs que sur `mount_point`, son chemin réel y est relié quand
    l'utilisateur peut le faire. Ne fait rien si déjà monté. Ne lève jamais d'exception — retourne toujours
    (succès: bool, message: str), pour un usage direct dans un callback GTK sans try/except à chaque appel."""
    try:
        if subprocess.run(["mountpoint", "-q", mount_point], capture_output=True).returncode == 0:
            return True, f"Already mounted at {mount_point}"
        dev = _resoudre_dev(device_path)
        reel = _mounted_path(dev)
        if not reel:
            if not shutil.which("udisksctl"):
                return False, t("ui2.008")
            r = subprocess.run(as_session_user(["udisksctl", "mount", "-b", dev, "--no-user-interaction"]), capture_output=True, text=True, timeout=60)   # app relancée en root (live) : montage au nom de l'utilisateur réel
            if r.returncode != 0:
                return False, tf("ui2.009", dev, (r.stderr or r.stdout or 'unknown error').strip())
            reel = _mounted_path(dev)
        lie = not (reel and reel != mount_point and not _relier(reel, mount_point))
        ou = mount_point if lie else reel
        msg = f"{dev} mounted on {ou}"
        if ou and not os.access(ou, os.R_OK | os.W_OK | os.X_OK):   # système de fichiers POSIX (ext4…) dont la racine appartient à root : udisks ne peut pas le changer
            msg += (tf("ui2.006", reel or ou))
        return True, msg
    except Exception as e:
        return False, tf("ui2.007", type(e).__name__, e)


def mount_volume_at_async(device_path: str, mount_point: str = GY_VOLUME_MOUNT_POINT,
                           on_done=None, on_error=None):
    """Variante asynchrone de mount_volume_at() ci-dessus, construite sur
    async_utils.run_async (voir widgets/block_editor_view.py /
    widgets/file_panel.py pour le même patron).

    config.py est un module de logique pure (aucun widget GTK importé
    ici) : mount_volume_at() elle-même reste inchangée (signature ET
    comportement, y compris pour ses appelants existants, ex.
    widgets/volume_mount_row.py._on_device_selected, hors du périmètre de
    cette passe) — cette fonction lui sert seulement de variante non
    bloquante, prête pour tout appelant GTK qui veut éviter de geler
    l'interface le temps des `subprocess.run` enchaînés (dont
    potentiellement `sudo mkdir`/`sudo mount`, susceptibles de rester
    bloqués en attente d'un mot de passe ou d'un périphérique lent).

    `on_done(ok, msg)` est rappelé sur le thread GTK principal avec
    exactement le même tuple (succès, message) que mount_volume_at() ;
    `on_error` n'est là que par cohérence avec run_async (mount_volume_at
    ne lève jamais — elle attrape déjà toutes ses erreurs)."""
    from .async_utils import run_async

    def _work():
        return mount_volume_at(device_path, mount_point)

    def _on_done(result):
        if on_done is not None:
            ok, msg = result
            on_done(ok, msg)

    return run_async(_work, on_done=_on_done, on_error=on_error)


def _mounted_path(dev: str) -> str:
    """Chemin où le disque `dev` (UUID=…, LABEL=…, PARTUUID=…, /dev/…) est DÉJÀ monté (bureau, fstab, autre session) ; \"\" sinon."""
    try:
        return subprocess.run(["findmnt", "-n", "-o", "TARGET", "-S", dev], capture_output=True, text=True, timeout=5).stdout.strip().split("\n")[0]
    except Exception:
        return ""


def _relier(reel: str, point: str) -> bool:
    """Disque déjà monté en `reel` : pas de second montage, son chemin réel est relié au point attendu par un lien symbolique, avec les
    droits de l'utilisateur (le point de montage reste FIXE, jamais dérivé : tous les chemins déjà écrits dessus continuent de marcher).
    Faux si l'utilisateur ne peut pas créer le lien : le disque reste monté, utilisable à son chemin réel."""
    try:
        if os.path.islink(point):
            if os.readlink(point) == reel:
                return True
            os.unlink(point)
        elif os.path.isdir(point):
            if os.listdir(point):
                return False                                   # vrai dossier plein : on n'y touche pas
            os.rmdir(point)
        os.makedirs(os.path.dirname(point), exist_ok=True)
        os.symlink(reel, point)
        return True
    except OSError:
        return False


def mount_env_volumes(overrides: dict, attente: int = 15) -> list:
    """Monte, AVANT toute lecture de chemin, les disques configurés dans le .env : `volume_mounts` (liste d'« UUID=… », « LABEL=… »,
    « PARTUUID=… » ou /dev/… : seul = monté sur GY_VOLUME_MOUNT_POINT, ou {"id": …, "point": …}) et `pg_device` sur `pg_mount_point`.
    Montage avec les droits de l'utilisateur (udisksctl), jamais de root ; un disque DÉJÀ monté n'est jamais remonté (son chemin réel est relié au point) ;
    un disque pas encore apparu est attendu `attente` s. Jamais interactif. Renvoie les identifiants en échec."""
    todo = [(v, GY_VOLUME_MOUNT_POINT) if isinstance(v, str) else (v.get("id"), v.get("point") or GY_VOLUME_MOUNT_POINT)
            for v in overrides.get("volume_mounts") or [] if isinstance(v, (str, dict))]
    if overrides.get("pg_device"):
        todo.append((overrides["pg_device"], overrides.get("pg_mount_point") or DEFAULT_CONFIG["pg_mount_point"]))
    bad, fin = [], time.time() + attente
    for dev, point in [d for d in todo if d[0]]:
        while True:
            reel = _mounted_path(dev)          # déjà monté (même par le bureau pendant l'attente) : on récupère son chemin
            if reel and reel != point:
                _relier(reel, point)           # au mieux, avec les droits utilisateur : le disque monté reste utilisable à son chemin réel
            ok, msg = (True, f"{dev} already mounted on {reel}") if reel else mount_volume_at(dev, point)
            if ok or time.time() >= fin:
                break
            time.sleep(2)
        global_log(msg)
        if not ok:
            bad.append(dev)
    return bad


def rebaser_work_dir(overrides: dict) -> dict:
    """Dossier de travail du .env rapporté à la partition RÉELLEMENT montée : le disque peut être monté sous un autre nom que
    GY_VOLUME_MOUNT_POINT (bureau, autre session, lien impossible à créer). `work_dir` peut donc être (1) relatif : la suite en
    partant de la partition (1er disque de `volume_mounts`), ex. « GSCODE » ; (2) sous le point de montage attendu : ce préfixe est
    remplacé par le chemin réel, ex. /run/media/gy/GY/GSCODE ; (3) tout autre chemin absolu : inchangé. Sans `volume_mounts`, disque
    pas encore monté ou rien à rebaser : `overrides` revient tel quel. Ne lève jamais d'exception ; ne modifie pas `overrides`."""
    try:
        wd = overrides.get("work_dir")
        vols = [(v, GY_VOLUME_MOUNT_POINT) if isinstance(v, str) else (v.get("id"), v.get("point") or GY_VOLUME_MOUNT_POINT)
                for v in overrides.get("volume_mounts") or [] if isinstance(v, (str, dict))]
        vols = [v for v in vols if v[0]]
        if not wd or not vols:
            return overrides
        wd = str(wd)
        for rang, (dev, point) in enumerate(vols):
            pt = point.rstrip("/")
            if os.path.isabs(wd):
                if wd != pt and not wd.startswith(pt + "/"):
                    continue
                suite = wd[len(pt):].lstrip("/")
            elif rang == 0:
                suite = wd.lstrip("./") if wd.startswith("./") else wd
            else:
                continue
            reel = _mounted_path(dev)
            if not reel:                      # disque pas monté : chemin relatif repris sous le point attendu, chemin absolu tel que donné
                return overrides if os.path.isabs(wd) else {**overrides, "work_dir": os.path.join(pt, suite)}
            return {**overrides, "work_dir": os.path.join(reel, suite) if suite else reel}
    except Exception:
        journaliser_erreur()
    return overrides


# Deeper (widgets/deeper.py) : interfaces web officielles des fournisseurs d'IA listés
# dans settings_dialog._presets_ia (hors « Local »). Une entrée de plus = un bouton de plus.
WEB_AI_LINKS = {
    "OpenAI (ChatGPT)":   "https://chatgpt.com",
    "Anthropic (Claude)": "https://claude.ai",
    "DeepSeek":           "https://chat.deepseek.com",
    "Qwen":               "https://chat.qwen.ai",
    "GLM (Z.ai)":         "https://chat.z.ai",
    "Google (Gemini)":    "https://gemini.google.com",
    "Kimi":               "https://www.kimi.com",
    "MiniMax":            "https://chat.minimax.io",
}

# Deeper (widgets/deeper.py) : moteurs de recherche web classiques — retirés du
# navigateur principal (celui-ci est un banc de test avant production, voir
# experience/0006_2026-09-23_navigateur_test_avant_prod.txt), ils vivent
# désormais ici, à côté du menu des IA web (même mécanisme, _open_ai).
WEB_SEARCH_LINKS = {
    "DuckDuckGo": "https://duckduckgo.com",
    "Google":     "https://www.google.com",
    "Bing":       "https://www.bing.com",
}

# Deeper Mail (widgets/deeper.py, open_deeper_mail) : boîtes mail web proposées dans le menu. Une entrée de plus = un choix de plus ;
# la connexion se fait une fois dans la session web persistante, la dernière page de chaque boîte est reprise.
WEB_MAIL_LINKS = {
    "Gmail":       "https://mail.google.com",
    "Outlook":     "https://outlook.live.com/mail/",
    "Yahoo Mail":  "https://mail.yahoo.com",
    "Proton Mail": "https://mail.proton.me",
    "iCloud Mail": "https://www.icloud.com/mail",
    "Zoho Mail":   "https://mail.zoho.com",
    "GMX":         "https://www.gmx.com",
    "Orange":      "https://messagerie.orange.fr",
}

DEFAULT_CONFIG = {
    # Dossier de travail — PREMIER champ de la configuration : tant qu'il
    # n'a jamais été configuré (voir database.get_last_work_dir()),
    # l'application entière reste bloquée sur l'écran de configuration
    # initiale (StartupPathsDialog, voir app.py: _on_activate) au lieu de
    # démarrer. Une fois choisi, apply_work_dir() le maintient synchronisé
    # ici. Modifiable ensuite à tout moment depuis les Paramètres (premier
    # groupe, widgets/settings_dialog.py) — un redémarrage de l'application
    # est nécessaire pour que le changement s'applique partout.
    "work_dir": str(GS_ROOT_DIR),

    # LLaMA Server
    "llama_server_path": "/bin/llama-server",
    "llama_model_path": str(GS_ROOT_DIR / "models" / "llama" / "gysingner.gguf"),   # suit le dossier de travail (derive_work_dir_paths)
    "llama_host": "",
    "llama_port": "",
    # Rotation des modèles à chaud (model_rotation.py) : llama-server en mode routeur (--models-dir) pour changer de modèle sans redémarrer
    "llama_rotation": True,        # False = lancement classique (-m) : un changement de modèle relance alors le serveur
    "llama_models_max": 1,         # modèles Llama chargés en même temps par le routeur (1 = l'ancien est déchargé, RAM/VRAM d'un PC local)
    "llama_router_model_id": "",   # identifiant du modèle actif côté routeur (champ « model » des requêtes) ; vide en lancement classique
    "rotation_timeout": 300,       # secondes d'attente maximum d'un chargement de modèle (gros modèles)

    # Whisper.cpp Server (reconnaissance vocale, mode "whispercpp")
    "whisper_server_path": "/bin/whisper-server",
    "whisper_model_path": str(GS_ROOT_DIR / "models" / "whisper" / "ggml-base.bin"),   # suit le dossier de travail (derive_work_dir_paths)
    "whisper_host": "127.0.0.1",
    "whisper_port": "8081",
    "autocomplete_preload": True,  # autocomplétion : modules du projet et listes installées chargés en arrière-plan dès le premier éditeur
    "git_credential_storage": "auto",  # jeton Git : auto (live : fichier persistant sur le média ; sinon trousseau du bureau, à défaut fichier persistant) | libsecret | cache | store (fichier en clair)
    "git_clone_ask_credentials": True,  # clonage : identifiants demandés par une fenêtre (dépôt privé) au lieu d'échouer
    "whisper_auto_port": True,  # bascule automatiquement sur un port libre si celui-ci est occupé
    "whisper_port_range_start": "",  # vide = port préféré + 1 (pool dédié whisper, distinct de llama.cpp/Django)
    "whisper_port_range_end": "",    # vide = port préféré + 20

    # CrispASR Server (synthèse vocale / TTS, binaire "crispasr" — même
    # famille que llama.cpp/whisper.cpp : un seul binaire C++, ggml, mode
    # --server avec endpoint OpenAI-compatible POST /v1/audio/speech)
    "crispasr_server_path": "/bin/crispasr",
    "crispasr_model_path": str(GS_ROOT_DIR / "models" / "crispasr" / "kokoro-82m.gguf"),   # suit le dossier de travail (derive_work_dir_paths)
    "crispasr_codec_model_path": "",  # compagnon optionnel (codec/BERT) requis par certains backends (qwen3-tts, moss-tts, melotts…)
    "crispasr_voice_dir": "",         # dossier de voix (--voice-dir), optionnel
    "crispasr_backend": "kokoro",     # kokoro / qwen3-tts / chatterbox / piper / vibevoice-tts / etc.
    "crispasr_voice": "",             # voix/preset optionnel (--voice)
    "crispasr_host": "127.0.0.1",
    "crispasr_port": "8082",
    "crispasr_auto_port": True,  # bascule automatiquement sur un port libre si celui-ci est occupé
    "crispasr_port_range_start": "",  # vide = port préféré + 1
    "crispasr_port_range_end": "",    # vide = port préféré + 20
    "tts_auto_speak": False,  # si True, chaque réponse de l'IA (bulle "ai") est automatiquement lue à voix haute via crispasr
    
    # Gunicorn
    "gunicorn_bind": "",
    "gunicorn_ssl_enabled": False, # Gardé en dur car c'est un booléen simple
    "gunicorn_ssl_cert_path": "",
    "gunicorn_ssl_key_path": "",
    
    # Projets
    "last_project": "",
    "last_projects": [],
    "last_gyboard_path": "",
    "gyboard_install_dir": "",  # dossier d'installation persistante  # .gyboard SOURCE (pas le dossier temporaire d'extraction, qui ne survit pas au redémarrage) rouvert automatiquement au lancement
    
    # Mise à jour de Serena (widgets/serena_update_dialog.py)
    "serena_update_source": "",
    "serena_update_repo": "",
    "serena_update_branch": "",
    "serena_update_cible": "",   # dossier à mettre à jour ; vide = l'installation en cours (INSTALL_DIR)
    "update_omis": {},   # éléments omis volontairement des mises à jour (Serena et projet), par dossier mis à jour : {chemin: [clés]} (voir maj_choix.py)
    "serena_update_conserves": [],   # fichiers absents de la source que l'utilisateur a choisi de garder : plus proposés à la suppression
    "serena_veille_actif": True,   # veille GitHub : signale une mise à jour de Serena dès que le dépôt réglé diffère du code installé (serena_veille.py)
    "serena_veille_intervalle": 900,   # secondes entre deux regards sur le dépôt

    # Interface
    "theme": "dark",
    "language": "auto",  # "auto" = langue du système (anglais si absente) ; sinon code du fichier i18n_defaults/<code>.json (voir i18n.py)
    "i18n_show_keys": False,  # mode repérage : affiche les clés i18n à la place des textes
    "open_browser_on_run": False,

    # Compteur de tokens IA (headerbar) — fréquence de réinitialisation
    # automatique du compteur de période. Valeurs : hour/day/week/month/never.
    # Le cumul "à vie" (lifetime_total), lui, n'est jamais réinitialisé.
    "token_reset_period": "month",
    
    # Ports
    "auto_find_free_port": True,
    "default_port_range_start": "",
    "default_port_range_end": "",
    
    # Logs et Base de données — par défaut à la racine du projet, à côté de
    # GS.py (dossiers "logs/" et "db/"), plutôt que dans ~/.local/GSCODE.
    "log_file_path": str(GS_ROOT_DIR / "logs" / "studio.log"),
    "db_path": str(GS_ROOT_DIR / "db" / "gykhamine_studio.db"),

    # Plugins du Panneau de contrôle — fichiers .py de dialogues, installés/
    # désinstallés depuis la section « 🔌 Plugins » (voir widgets/plugin_loader.py).
    "plugins_dir": str(GS_ROOT_DIR / "plugins"),

    # API HTTP des plugins (voir plugin_api_server.py). "plugin_api_enabled"
    # commande le serveur lui-même (toggle dans la PluginActivityBar, bord
    # droit) — désactivé, aucun serveur n'écoute, quel que soit le mode
    # ci-dessous. "plugin_api_mode" ne choisit que le TYPE D'EXPOSITION une
    # fois activé (modale « Configurer l'API plugins », même barre) :
    # "local" (127.0.0.1 uniquement), "network" (LAN, TLS via le certificat
    # Gunicorn gunicorn_ssl_cert_path/key_path ci-dessus), "onion" (service
    # caché Tor indépendant, voir widgets/tor_hidden_service_dialog.
    # expose_service_on_tor).
    "plugin_api_enabled": False,
    "plugin_api_mode": "local",
    # Jeton (X-GY-Plugin-Token) exigé dès que le mode sort de "local" — généré
    # automatiquement à la première exposition, réutilisé ensuite.
    "plugin_api_token": "",
    # Identifiants (IP) bannis définitivement du moniteur de connexions
    # (widgets/plugin_connections_dialog.py) — persiste au-delà du redémarrage,
    # contrairement au bannissement de session (RAM, voir plugin_api_server.py).
    "plugin_api_blocked_ips": [],

    # Canal de mise à jour de projet (voir project_update_server.py) — serveur
    # INDÉPENDANT de l'API plugins ci-dessus : port, jeton et mode d'exposition
    # propres. Permet à un autre poste de récupérer/mettre à jour le projet
    # ouvert (ZIP), de suivre son système de fichiers et l'édition d'un
    # fichier en temps réel, avec commit automatique. Désactivé par défaut
    # (fonctionnalité nouvelle, contrairement à l'API plugins ci-dessus).
    "project_update_enabled": False,
    "project_update_mode": "local",
    "project_update_token": "",
    
    # PostgreSQL (entièrement configurable depuis le panneau Settings) — plus de
    # périphérique/partition à monter : /var est déjà le dossier de données local.
    "pg_device": "",
    "volume_mounts": [],   # disques à monter au démarrage (.env : GSC_VOLUME_MOUNTS), voir mount_env_volumes
    # Automatisation sans personne (automation.py) : tout se règle ICI / dans le .env, jamais dans le script généré.
    "auto_wifi_ssid": "",         # Wi-Fi que l'étape connecter_wifi rejoint (.env : GSC_AUTO_WIFI_SSID) ; vide = étape inutile
    "auto_wifi_password": "",     # mot de passe de ce Wi-Fi (GSC_AUTO_WIFI_PASSWORD) : lu à chaque passage, jamais écrit dans le script ; vide = profil déjà connu de NetworkManager
    "auto_wifi_hidden": False,    # réseau caché (GSC_AUTO_WIFI_HIDDEN)
    "auto_wifi_secours_ssid": "",       # Wi-Fi de secours, essayé si le principal échoue (GSC_AUTO_WIFI_SECOURS_SSID)
    "auto_wifi_secours_password": "",   # GSC_AUTO_WIFI_SECOURS_PASSWORD
    "auto_wifi_secours_hidden": False,  # GSC_AUTO_WIFI_SECOURS_HIDDEN
    "auto_wifi_oublier_mdp": False,     # une fois connecté (profil gardé par NetworkManager), vide le mot de passe du .env (GSC_AUTO_WIFI_OUBLIER_MDP) ; jamais pour un réseau caché
    "auto_etape_max": 21600,            # plafond (s) d'une étape sans délai propre (timeout 0) : la chaîne ne reste jamais bloquée à vie ; 0 = sans limite (GSC_AUTO_ETAPE_MAX)
    "auto_absence": False,        # mode absence : au démarrage, sans chaîne enregistrée, génère la chaîne recommandée (GSC_AUTO_ABSENCE)
    "auto_intervalle": 5,         # minutes entre deux passages de la chaîne du mode absence (GSC_AUTO_INTERVALLE)
    "auto_tor": False,            # le mode absence démarre/surveille Tor (GSC_AUTO_TOR)
    "auto_dev_server": False,     # le mode absence relance le Dev Server s'il ne répond plus (GSC_AUTO_DEV_SERVER)
    "pg_mount_point": "/var/lib/pgsql/data",
    "pg_db_name": "",
    "pg_auto_backup_enabled": False,
    "pg_auto_backup_interval_min": 60,
    "pg_backup_dir": str(GS_ROOT_DIR / "backups" / "postgres"),   # suit le dossier de travail (derive_work_dir_paths)
    "pg_db_user": "",
    "pg_db_password": "",
    "pg_bind_ip": "",

    # Réplication continue PostgreSQL (streaming) — pg_repl_slot/pg_repl_user
    # sont partagés entre le serveur principal (qui les crée) et les serveurs
    # redondants (qui s'y connectent) ; pg_primary_host/port ne servent qu'aux
    # standbys pour retrouver le serveur principal via pg_basebackup.
    "pg_wal_archive_dir": "/var/lib/pgsql/wal_archive",
    "pg_repl_user": "replicator",
    "pg_repl_password": "",
    "pg_repl_slot": "gscode_slot",
    "pg_primary_host": "",
    "pg_primary_port": "5432",

    # Redis
    "redis_mode": "auto",     # auto = suit l'adresse IP disponible (local / network = réglage manuel)
    "redis_ip": "",
    "redis_port": "",
    "redis_data_dir": str(GS_ROOT_DIR / "redis" / "data"),   # suit le dossier de travail (derive_work_dir_paths)
    "redis_use_persistence": True,
    "redis_env_path": str(GS_ROOT_DIR / "redis" / ".env"),
    "redis_update_env": False,
    "coturn_dir": str(GS_ROOT_DIR / "coturn"),   # configuration, PID et journaux de coturn
    "redis_repl_password": "",
    "redis_primary_host": "",
    "redis_primary_port": "6379",
    
    # Appels audio/vidéo d'Agentgy (coturn) : lus par Django en lecture seule ; facultatif (STUN public par défaut)
    "stun_urls": "",
    "turn_urls": "",
    "turn_secret": "",

    # DNS + DHCP du cluster (dnsmasq dédié, voir cluster_reseau.py) : réglages et nœuds
    "cluster_dns": {},
    "cluster_noeuds": [],

    # NFS
    "nfs_server_mode": "auto",   # auto = suit l'adresse IP disponible
    "nfs_export_dir": str(GS_ROOT_DIR / "nfs" / "export"),
    "nfs_lan_network": "",
    "nfs_client_server_ip": "",
    "nfs_client_export_dir": "/srv/nfs",
    "nfs_client_mount_point": str(GS_ROOT_DIR / "nfs" / "mount"),

    # Réplication continue NFS (socket Python, sans SSH ni rsync externe) —
    # même principe que pour PostgreSQL (streaming) et Redis (REPLICAOF) :
    # nfs_primary_host sert au serveur redondant pour retrouver le serveur
    # principal ; nfs_repl_port est le port du petit serveur de fichiers
    # (socket Python) que « Serveur principal » démarre pour servir son
    # dossier d'export aux serveurs redondants.
    "nfs_primary_host": "",
    "nfs_repl_port": "9099",
    "nfs_repl_interval_sec": "3",
    
    # Nginx
    "nginx_conf_path": "/etc/nginx/nginx.conf",
    "nginx_mode": "reverse_proxy",
    "nginx_server_name": "",
    "nginx_listen_port": "",
    "nginx_upstream_name": "gunicorn",
    "nginx_upstream_servers": "",
    "nginx_proxy_pass": "",
    "nginx_force_https": True,
    "nginx_ssl_cert": "/etc/pki/nginx/server.crt",
    "nginx_ssl_key": "/etc/pki/nginx/private/server.key",
    "nginx_static_url": "/static/",
    "nginx_static_path": str(GS_ROOT_DIR / "nginx" / "statics"),
    "nginx_media_url": "/media/",
    "nginx_media_path": str(GS_ROOT_DIR / "nginx" / "media"),
    "nginx_max_body": "20M",
    "nginx_read_timeout": "60s",
    "nginx_connect_timeout": "60s",
    "nginx_proxy_buffering": True,
    "nginx_security_headers": True,
    "nginx_custom_redirects": "/ancien -> /nouveau\n",
    
    # Docker : chemins de départ (remplacés par ceux détectés s'ils n'existent pas, voir docker_support.py)
    **DOCKER_DEFAULTS,
    "docker_data_root": str(GS_ROOT_DIR / "docker" / "data"),  # images/conteneurs téléchargés : jamais dans /var/lib/docker (système live)
    "docker_files_dir": str(GS_ROOT_DIR / "docker"),  # fichiers Docker : dans le dossier de travail (<work_dir>/docker, voir apply_work_dir)

    # SSH
    "ssh_server_mode": "local",
    "ssh_server_port": "",
    "ssh_client_host": "",
    "ssh_client_port": "",
    "ssh_client_user": "",
    "ssh_client_key": os.path.expanduser("~/.ssh/id_rsa"),
    "ssh_client_auth_mode": "key",
    
    # Virtual Environment
    "venv_name": "venv",
    # Black Ops : serveur Django de l'API du modèle de l'utilisateur (blackops.py)
    "blackops_dossier": "",
    "blackops_port": 8800,
    "blackops_demarrage_auto": True,
    "blackops_ia_serena": False,
    "venv_path": "",

    # Dialog IP/QR — derniers paramètres saisis
    "qr_last_scheme": "https://",
    "qr_last_port": "443",
    "qr_last_custom_ip": "",
    "qr_last_wifi_ssid": "",
    "qr_last_wifi_password": "",
    "qr_last_wifi_security": 0,   # index ComboBoxText (0=WPA, 1=WEP, 2=ouvert)

    # Diaporama de fond d'écran GNOME — configuré une fois, relancé au clic
    "wallpaper_dir": "",              # dossier contenant les images
    "wallpaper_interval_sec": 300,    # délai entre deux images (secondes)
    "wallpaper_shuffle": False,       # ordre aléatoire au lieu de alphabétique
    "wallpaper_mode": "zoom",         # picture-options GNOME : none/wallpaper/centered/scaled/stretched/zoom/spanned
    "wallpaper_apply_dark": True,     # applique aussi picture-uri-dark (thème sombre GNOME)
}# ═══════════════════════════════════════════════════════════════════════


# ═══════════════════════════════════════════════════════════════════════
#  RACINE DE L'APPLICATION : .conf (défauts éditables)
# ═══════════════════════════════════════════════════════════════════════
# .conf = DEFAULT_CONFIG + WEB_AI_LINKS au format INI ([config] / [web_ai_links]), chargé À L'IMPORT : il devient les
# défauts ; il vit dans <dossier de travail>/conf/ (lecture et écriture) ; absent, il est créé avec les défauts du code. Éditable depuis le bouton
# « config » de la barre de statut (widgets/conf_dialog.py). Valeurs typées d'après le défaut du code : texte tel quel,
# tout le reste (bool/nombre/liste) en JSON.
from . import env_file
from .env_file import ENV_DIR, ENV_PATH   # ENV_PATH : .env livré avec le logiciel, LU à cet emplacement (voir env_write_path pour l'écriture)

CONF_DIR = GS_ROOT_DIR / "conf"     # ANCIEN emplacement (livré avec le logiciel) : repris une fois dans le dossier de travail (adopt_legacy_conf), plus jamais écrit

# Dossier de travail de départ : GSC_WORK_DIR / .env (lus dans le logiciel), sinon le défaut du code. Le dernier choix de
# l'utilisateur (last_startup_paths.json) est rangé sous ce dossier de départ et le remplace s'il existe (hors live : en live, le média déverrouillé l'emporte).
_ENV_OVERRIDES = env_file.read_overrides(DEFAULT_CONFIG, GS_ROOT_DIR)
mount_env_volumes(_ENV_OVERRIDES)   # le dossier de travail peut vivre sur un disque pas encore monté : d'abord monter, ensuite chercher
_ENV_OVERRIDES = rebaser_work_dir(_ENV_OVERRIDES)   # le chemin suit la partition réellement montée, quel que soit son nom
_ENV_WORK_DIR = _ENV_OVERRIDES.get("work_dir")
BOOT_WORK_DIR = Path(_ENV_WORK_DIR or DEFAULT_CONFIG["work_dir"])
from .block_devices import remonter_disques_memorises
_bad_cache = remonter_disques_memorises(BOOT_WORK_DIR)   # disques montés avec le monteur : remontés d'après le cache du dossier de travail, avant l'interface
for _d in _bad_cache:
    global_log(f"disk cache: {_d} not mounted")


def last_work_dir() -> str:
    """Dernier dossier de travail choisi (lu sous le dossier de départ, repli : ancien fichier de ~/.config) ; "" si aucun."""
    for p in (startup_paths_file(BOOT_WORK_DIR), LEGACY_STARTUP_FILE):
        try:
            wd = json.loads(p.read_text(encoding="utf-8")).get("work_dir", "")
        except Exception:
            continue
        if wd:
            return wd
    return ""


# Dossier de départ : GSC_WORK_DIR, sinon le dernier choix mémorisé s'il existe ET reste inscriptible (un ancien choix en lecture
# seule est ignoré : on retombe sur ~/Gykhamine, le défaut), sinon le défaut.
_start_wd = _ENV_WORK_DIR or last_work_dir()
VERROU_DEMARRAGE = None   # (clé i18n, argument) du verrou levé au démarrage, journalisé par app/core.py
if _start_wd and not _ENV_WORK_DIR and Path(_start_wd).is_dir():
    _, VERROU_DEMARRAGE = lever_verrou(_start_wd)   # disque remis en lecture seule depuis le dernier lancement : verrou relevé tout seul
if _start_wd and Path(_start_wd).is_dir() and (_ENV_WORK_DIR or os.access(_start_wd, os.W_OK)):
    DEFAULT_CONFIG["work_dir"] = str(_start_wd)   # .conf, .nav et listes sont lus ET écrits sous le dossier de travail
    # Logs, base, plugins, Docker… suivent le dossier de travail DÈS L'IMPORT (fonction pure, rien n'est créé). Avant : seul work_dir changeait,
    # le reste restait sous ~/Gykhamine (mémoire vive en live) jusqu'à apply_work_dir : le premier journal y fabriquait le dossier.
    DEFAULT_CONFIG.update(derive_work_dir_paths(str(_start_wd)))


def conf_dir(create: bool = True) -> Path:
    """<dossier de travail>/conf : .conf, .nav, listes *.txt, last_startup_paths.json. Suit le dossier de travail courant."""
    return work_subdir("conf", create=create)


def conf_path() -> Path:
    return conf_dir(False) / ".conf"


def nav_path() -> Path:      # même format ; "false" = navigation automatique vers l'ouvreur coupée (absent = actif, voir nav_router.py)
    return conf_dir(False) / ".nav"


def adopt_legacy_conf() -> None:
    """Reprend une fois (copie) .conf, .nav et les listes *.txt de l'ancien conf/ du logiciel dans <dossier de travail>/conf/ s'ils n'y sont pas encore."""
    if not Path(DEFAULT_CONFIG["work_dir"]).is_dir() or conf_dir(False) == CONF_DIR or not CONF_DIR.is_dir():
        return
    import shutil
    for old in CONF_DIR.glob("*"):
        new = conf_dir() / old.name
        if old.is_file() and old.name != "last_startup_paths.json" and not new.exists():
            try:
                shutil.copy2(old, new)
            except OSError:
                journaliser_erreur()


NAV_APPLY_CLASS = "gy-nav-apply"  # classe CSS d'un bouton « modification enregistrée » : déclenche le renvoi vers l'ouvreur


def conf_text(v) -> str:
    return v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def conf_value(default, raw: str):
    return raw if isinstance(default, str) else json.loads(raw)


def _conf_parser():
    import configparser
    cp = configparser.ConfigParser(interpolation=None)
    cp.optionxform = str  # garde la casse des clés (noms des IA web)
    return cp


def read_conf_file() -> tuple[dict, dict]:
    """(réglages, liens IA web) écrits dans .conf, typés ; ({}, {}) si absent. Une valeur illisible est ignorée."""
    cp = _conf_parser()
    cp.read(conf_path(), encoding="utf-8")
    cfg = {}
    for k, raw in (cp["config"].items() if cp.has_section("config") else ()):
        try:
            cfg[k] = conf_value(DEFAULT_CONFIG[k], raw)
        except (KeyError, ValueError):
            journaliser_erreur()
    return cfg, (dict(cp["web_ai_links"]) if cp.has_section("web_ai_links") else {})


def save_conf_file(cfg: dict, links: dict):
    """Écrit .conf dans <dossier de travail>/conf/ (lève OSError si le dossier n'est pas inscriptible)."""
    cp = _conf_parser()
    cp["config"] = {k: conf_text(v) for k, v in cfg.items()}
    cp["web_ai_links"] = dict(links)
    conf_dir().mkdir(parents=True, exist_ok=True)
    with open(conf_path(), "w", encoding="utf-8") as f:
        cp.write(f)


def load_conf_file():
    """Applique .conf aux défauts (DEFAULT_CONFIG, WEB_AI_LINKS en place) ; le crée s'il n'existe pas encore."""
    if not conf_path().exists():
        if Path(DEFAULT_CONFIG["work_dir"]).is_dir():
            try:
                save_conf_file(DEFAULT_CONFIG, WEB_AI_LINKS)
            except OSError:
                journaliser_erreur()  # dossier de travail en lecture seule (live) : les défauts du code restent valables
        return
    cfg, links = read_conf_file()
    cfg.pop("work_dir", None)   # le dossier de travail est celui qui contient ce .conf (GSC_WORK_DIR / dernier choix), jamais une valeur figée
    DEFAULT_CONFIG.update(cfg)
    WEB_AI_LINKS.update(links)


adopt_legacy_conf()
load_conf_file()


# ═══════════════════════════════════════════════════════════════════════
#  .env — configurations lues au démarrage, par-dessus .conf et la base (voir env_file.py)
# ═══════════════════════════════════════════════════════════════════════
# <paquet>/env/.env (dossier frère de legal/). Absent : rien ne change, les défauts du code/.conf/base restent seuls.
# Présent : chaque ligne active (GSC_<RÉGLAGE>=valeur) devient le défaut ET l'emporte sur la base (database.load_config).
ENV_HEADER = (
    "# Serena — configuration au démarrage (.env)\n"
    "# Fichier absent : le logiciel prend ses configurations par défaut. Fichier présent : chaque ligne active ci-dessous\n"
    "# l'emporte sur les défauts et sur la base. Une ligne commentée (#) est ignorée : chemins dérivés du dossier de travail,\n"
    "# valeurs vides, mots de passe/jetons et état courant (décommenter pour les forcer). Texte tel quel ; booléens, nombres, listes en JSON ;\n"
    "# ${GS_ROOT_DIR} = dossier racine de l'application, ${HOME} = dossier personnel.\n"
    "# Une variable d'environnement du même nom (GSC_...) passe avant ce fichier. Modifiable depuis la page de configuration."
)


def read_env_overrides() -> dict:
    """Réglages définis dans le .env (typés d'après DEFAULT_CONFIG) ; {} si le fichier est absent."""
    return rebaser_work_dir(env_file.read_overrides(DEFAULT_CONFIG, GS_ROOT_DIR))


def env_default_text() -> str:
    """Texte d'un .env complet avec les valeurs par défaut courantes."""
    return env_file.default_text(DEFAULT_CONFIG, GS_ROOT_DIR, ENV_HEADER)


def validate_env_text(text: str) -> list:
    return env_file.validate_text(text, DEFAULT_CONFIG, GS_ROOT_DIR)


def sync_env_file(new_cfg: dict, only=None) -> bool:
    """Reporte dans le .env les réglages enregistrés depuis la page de configuration ; écrit dans <dossier de travail>/env/.env
    (amorcé par une copie du .env livré, resté en lecture seule). Lève OSError si écriture impossible."""
    dst = env_write_path()
    if not dst.exists() and ENV_PATH.exists():
        env_file.write_text(dst, ENV_PATH.read_text(encoding="utf-8"))
    return env_file.write_updates(dst, new_cfg, DEFAULT_CONFIG, GS_ROOT_DIR, only)


def env_write_path() -> Path:
    """.env ÉCRIT sous le dossier de travail ; la lecture au démarrage reste celle du .env livré avec le logiciel (ENV_PATH)."""
    return work_subdir("env", create=False) / ".env"


def env_edit_path() -> Path:
    """.env montré dans l'éditeur : la copie du dossier de travail si elle existe, sinon le .env livré."""
    return env_write_path() if env_write_path().exists() else ENV_PATH


def device_ident(dev: str) -> str:
    """/dev/sdb1 -> « UUID=… » (stable d'un démarrage à l'autre) ; sans UUID lisible, le chemin tel quel."""
    try:
        u = subprocess.run(["lsblk", "-no", "UUID", dev], capture_output=True, text=True, timeout=5).stdout.strip().split("\n")[0]
    except Exception:
        u = ""
    return f"UUID={u}" if u else dev


def env_volume_id(vols) -> str:
    """Identifiant du 1er disque d'une liste volume_mounts (texte ou {\"id\": …}) ; \"\" si aucun."""
    v = (vols or [None])[0]
    return (v.get("id") or "") if isinstance(v, dict) else (v or "")


def env_startup_read() -> tuple:
    """(dossier de travail, volume_mounts) des lignes ACTIVES du .env lu au démarrage (ENV_PATH) ; (\"\", []) si absentes."""
    try:
        vals = env_file.parse_text(ENV_PATH.read_text(encoding="utf-8"))
    except OSError:
        vals = {}
    out = []
    for key, vide in (("work_dir", ""), ("volume_mounts", [])):
        raw = vals.get(env_file.env_name(key))
        try:
            out.append(vide if raw is None else env_file.typed(vide, raw, GS_ROOT_DIR))
        except ValueError:
            out.append(vide)
    return out[0], out[1] if isinstance(out[1], list) else []


def env_startup_save(work_dir: str, device: str, vols=None) -> tuple:
    """Pose dossier de travail et 1re partition dans le .env lu au démarrage. D'abord la partition qui le porte est remontée en
    lecture-écriture (déjà inscriptible : rien n'est touché ; ISO/squashfs ou remontage refusé : rien n'est écrit), puis le fichier
    est écrit (atomique) ; la partition reste en lecture-écriture. Vide : ligne désactivée. Les autres disques de `vols` sont gardés.
    Renvoie (ok, (clé i18n, argument) ou None). Ne lève jamais."""
    try:
        ok, info = lever_verrou(ENV_PATH.parent)
        if not ok:
            return False, info
        rest = list(vols or [])[1:]
        first = (vols or [None])[0]
        if device:
            rest.insert(0, {**first, "id": device} if isinstance(first, dict) else device)
        text = ENV_PATH.read_text(encoding="utf-8") if ENV_PATH.exists() else ENV_HEADER + "\n"
        new = env_file.set_lines(text, {
            env_file.env_name("work_dir"): env_file.format_value("", work_dir, GS_ROOT_DIR) if work_dir else None,
            env_file.env_name("volume_mounts"): json.dumps(rest, ensure_ascii=False) if rest else None})
        env_file.write_text(ENV_PATH, new)
        return True, info
    except OSError as e:
        return False, ("widgets/env_mount_dialog.py:write_error", str(e))
    except Exception as e:
        journaliser_erreur()
        return False, ("widgets/env_mount_dialog.py:write_error", f"{type(e).__name__} - {e}")


def env_startup_write() -> tuple:
    """Copie simplement le .env du dossier de travail (déjà enregistré) vers le .env LU au démarrage (ENV_PATH) : le démarrage ne lit
    pas la copie du dossier de travail, sans cette copie la modification n'avait aucun effet. Remonte d'abord la partition en
    lecture-écriture si besoin (lever_verrou). Renvoie (ok, (clé i18n, argument) ou None). Ne lève jamais."""
    try:
        src = env_write_path()
        if src.resolve() == ENV_PATH.resolve():
            return True, None
        ok, info = lever_verrou(ENV_PATH.parent)
        if not ok:
            return False, info
        shutil.copyfile(src, ENV_PATH)
        return True, info
    except OSError as e:
        return False, ("widgets/env_dialog.py:write_error", str(e))
    except Exception as e:
        journaliser_erreur()
        return False, ("widgets/env_dialog.py:write_error", f"{type(e).__name__} - {e}")


DEFAULT_CONFIG.update(read_env_overrides())


def read_flag(path, default: bool) -> bool:
    """Fichier interrupteur d'une ligne "true"/"false" ; absent, illisible ou autre contenu = `default`."""
    try:
        return {"true": True, "false": False}.get(path.read_text(encoding="utf-8").strip().lower(), default)
    except Exception:
        return default


def write_flag(path, active: bool) -> None:
    path.write_text(("true" if active else "false") + "\n", encoding="utf-8")









