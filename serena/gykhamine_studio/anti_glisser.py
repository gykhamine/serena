"""Empêche le glisser-déposer d'un texte sélectionné (vignette blanche qui restait collée à l'écran).

GTK : un appui simple DANS une sélection la retire avant que le widget ne le voie ; le mouvement
resélectionne au lieu de déplacer le texte. Web : un « dragstart » non voulu par la page est annulé.
Copier (Ctrl+C, menu) n'est pas touché. Les éléments web draggable="true" continuent de glisser.
"""
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk

from .erreurs import signaler_erreur

SCRIPT_WEB = """document.addEventListener('dragstart', function (e) {
  var n = e.target && e.target.nodeType === 1 ? e.target : e.target && e.target.parentElement;
  if (!n || !n.closest('[draggable="true"]')) e.preventDefault();
}, true);"""

_installe = False


def _appui(geste, n_press, x, y):
    try:
        if n_press != 1 or geste.get_current_event_state() & Gdk.ModifierType.SHIFT_MASK:
            return
        fenetre = geste.get_widget()
        w = fenetre.pick(x, y, Gtk.PickFlags.DEFAULT)
        while w is not None and not isinstance(w, (Gtk.TextView, Gtk.Text, Gtk.Label)):
            w = w.get_parent()
        if isinstance(w, Gtk.TextView):
            tampon = w.get_buffer()
            bornes = tampon.get_selection_bounds()
            coord = fenetre.translate_coordinates(w, x, y)
            if not bornes or coord is None:
                return
            bx, by = w.window_to_buffer_coords(Gtk.TextWindowType.WIDGET, int(coord[-2]), int(coord[-1]))
            _, ici = w.get_iter_at_location(bx, by)
            if ici.in_range(bornes[0], bornes[1]):
                tampon.place_cursor(ici)
        elif isinstance(w, Gtk.Text):
            if w.get_selection_bounds():
                w.select_region(w.get_position(), w.get_position())
        elif isinstance(w, Gtk.Label) and w.get_selectable():
            if w.get_selection_bounds()[0]:
                w.select_region(0, 0)
    except Exception:  # noqa: BLE001 — ne jamais gêner un clic
        signaler_erreur()


def _equiper(fenetre):
    if getattr(fenetre, "_gy_anti_glisser", False):
        return
    fenetre._gy_anti_glisser = True
    geste = Gtk.GestureClick(button=1)   # ne réclame jamais le clic (souris et tactile)
    geste.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    geste.connect("pressed", _appui)
    fenetre.add_controller(geste)


def installer():
    """Équipe les fenêtres existantes et toutes celles créées ensuite."""
    global _installe
    if _installe:
        return
    fenetres = Gtk.Window.get_toplevels()

    def balayer(*_a):
        for i in range(fenetres.get_n_items()):
            f = fenetres.get_item(i)
            if isinstance(f, Gtk.Window):
                _equiper(f)

    fenetres.connect("items-changed", balayer)
    balayer()
    _installe = True
