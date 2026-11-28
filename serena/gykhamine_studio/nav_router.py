"""Routeur de navigation interne : un dialogue du canal stack renvoie vers l'interface (et l'élément) qui l'a ouvert quand
une modification y est enregistrée — géré par l'application, plus besoin de réduire, chercher, revenir.

- note_opener(slot, vue, focus) : appelé par app/shell.py::_stack_make_slot pour TOUTE page du stack (dialogues, constructeurs,
  Deeper...) : retient la vue d'origine + l'élément qui avait le focus (= celui qui a ouvert) et surveille les clics de la page ;
  un clic sur un bouton marqué `config.NAV_APPLY_CLASS` (posée d'office par icon_button("save_to_file")) ou portant l'icône
  document-save-symbolic (_is_apply) déclenche go_back().
- request(widget, cible, auto) : API explicite ; n'importe quel widget d'un dialogue demande « renvoie-moi à l'ouvreur, sur `cible` ».
- reuse(cle, fabrique) : navigation croisée « ouvrir le modèle/la vue/l'app/les migrations » (open_and_select_*) = une seule page par cible.
  (Deeper n'y passe plus : il vit dans le navigateur principal, son « retour à la source » = quitter le plein écran, voir widgets/deeper.py::_go_to_source.)
- Garde-fous (l'interface ne doit jamais devenir inutilisable) : interrupteur <dossier de travail>/conf/.nav (absent = actif) ; jamais si le dialogue
  porte `_gy_nav_stay` ; jamais si une erreur est affichée dans la page, si la page n'est pas celle affichée, si l'ouvreur n'existe
  plus ou si le dialogue est déjà réduit ; au plus un renvoi par MIN_GAP et par page, MAX_JUMPS par WINDOW au total (anti ping-pong) ;
  le dialogue est RÉDUIT (dialog_manager.minimize : page conservée, barre des réduits), jamais fermé ni détruit.
"""
import time
import weakref

from gi.repository import Gtk, GLib

from . import config as _cfg, dialog_manager

MIN_GAP, MAX_JUMPS, WINDOW = 10.0, 3, 30.0  # s entre 2 renvois d'une même page ; renvois max sur la fenêtre glissante (s)
_jumps: list[float] = []
_open = weakref.WeakValueDictionary()  # cible (ex. ("models", projet)) -> dialogue déjà ouvert


def note_opener(slot, view, focus):
    slot._gy_opener = (view, weakref.ref(focus) if focus is not None else None)
    slot._gy_nav_t = -MIN_GAP
    click = Gtk.GestureClick()
    click.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)  # observe sans jamais consommer le clic
    click.connect("released", lambda _g, _n, x, y: _on_click(slot, x, y))
    slot.add_controller(click)


def _is_apply(w):
    """Bouton « modification enregistrée » : classe NAV_APPLY_CLASS (icon_button(\"save_to_file\")) OU simple Gtk.Button à icône
    document-save-symbolic (~60 boutons Enregistrer des dialogues, créés sans passer par icon_button)."""
    return w.has_css_class(_cfg.NAV_APPLY_CLASS) or w.get_icon_name() == "document-save-symbolic"


def _on_click(slot, x, y):
    w = slot.pick(x, y, Gtk.PickFlags.DEFAULT)
    while w is not None and not isinstance(w, Gtk.Button):
        w = w.get_parent()
    if w is not None and w.get_sensitive() and _is_apply(w):
        GLib.timeout_add(300, lambda: go_back(slot) and False)  # après le traitement du clic par le bouton lui-même (False = one-shot)


def _has_error(w):
    if w.has_css_class("error") and w.get_mapped() and (not isinstance(w, Gtk.Label) or w.get_text()):
        return True
    c = w.get_first_child()
    while c is not None:
        if _has_error(c):
            return True
        c = c.get_next_sibling()
    return False


def go_back(slot, target=None, auto=True):
    """Renvoie vers l'ouvreur de la page `slot` (dialogue réduit, `target` ou l'élément d'origine focalisé). False = refusé.
    auto=True : renvoi déclenché par l'application (conséquence d'une action) -> tous les garde-fous ; auto=False : bouton
    de navigation cliqué par l'utilisateur (ex. « retour à la source ») -> jamais bloqué par la cadence, l'interrupteur ou une erreur."""
    win, op, stack, now = getattr(slot, "_gy_stack_window", None), getattr(slot, "_gy_opener", None), slot.get_parent(), time.monotonic()
    _jumps[:] = [t for t in _jumps if now - t < WINDOW]
    if (win is None or op is None or stack is None or stack.get_visible_child() is not slot
            or stack.get_child_by_name(op[0]) is None or any(e["window"] is win for e in dialog_manager.list_minimized())):
        return False
    if auto and (getattr(win, "_gy_nav_stay", False) or not _cfg.read_flag(_cfg.nav_path(), True)
                 or now - slot._gy_nav_t < MIN_GAP or len(_jumps) >= MAX_JUMPS or _has_error(slot)):
        return False
    _jumps.append(now)
    slot._gy_nav_t = now
    dialog_manager.minimize(win)  # retour à la vue précédente = l'ouvreur, page du dialogue conservée
    app, panel = _cfg._STACK_HOST.get("app"), getattr(slot, "_gy_panel", None)
    if auto and app is not None and panel:  # page réduite (donc jamais fermée) : l'interaction est finie, le panneau d'origine se rétracte
        GLib.idle_add(lambda: app._retract_origin(panel) and False)
    GLib.idle_add(_focus, target or (op[1]() if op[1] else None))
    return True


def _focus(w):
    if w is not None and w.get_root() is not None:
        w.grab_focus()
    return False


def reuse(key, factory):
    """Un seul dialogue par cible : rouvrir ramène la page existante (même réduite) au lieu d'en empiler une autre.
    Retourne (dialogue, neuf) ; le dialogue réduit est restauré (entrée de la barre des réduits retirée)."""
    dlg = _open.get(key)
    slot = getattr(dlg, "_gy_stack_slot", None)
    if slot is None or slot.get_parent() is None:
        dlg = _open[key] = factory()
        return dlg, True
    for e in dialog_manager.list_minimized():
        if e["window"] is dlg:
            dialog_manager.restore(e)
    return dlg, False


def request(widget, target=None, auto=True):
    """API explicite : n'importe quel widget (ou dialogue) d'une page du stack demande le renvoi vers l'ouvreur."""
    while widget is not None and not hasattr(widget, "_gy_opener"):
        widget = getattr(widget, "_gy_stack_slot", None) or widget.get_parent()
    return widget is not None and go_back(widget, target, auto)
