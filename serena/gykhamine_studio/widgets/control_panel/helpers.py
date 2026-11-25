"""helpers — icones de types, defilement et taille des dialogues.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk


#  WIDGETS
# ═══════════════════════════════════════════════════════════════════════
TYPE_ICONS = {"import": "📦", "class": "🏛", "function": "⚡", "separator": "─", "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐", "django_block": "🧩", "style": "🎨", "style_rule": "🎨", "script": "⚙️", "script_block": "⚡", "c_block": "⚙️"}


def _wrap_scroll(widget):
    """Enveloppe un widget dans un ScrolledWindow pour permettre le défilement
    lorsque le contenu dépasse la hauteur disponible de la fenêtre."""
    sw = Gtk.ScrolledWindow()
    sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    sw.set_vexpand(True)
    sw.set_child(widget)
    return sw


def _auto_size_dialog(dialog, max_ratio=0.70):
    """Laisse le dialogue se dimensionner à son contenu naturel,
    avec un garde-fou à max_ratio de l'écran (largeur ET hauteur)."""
    dialog.set_resizable(False)
    dialog.set_default_size(-1, -1)
    dialog.set_size_request(-1, -1)
    def _clamp(*_):
        display = Gdk.Display.get_default()
        mon = display and display.get_monitors() and display.get_monitors()[0]
        if not mon:
            return
        geo = mon.get_geometry()
        mw, mh = int(geo.width * max_ratio), int(geo.height * max_ratio)
        w, h = dialog.get_width(), dialog.get_height()
        if w > mw or h > mh:
            dialog.set_default_size(min(w, mw), min(h, mh))
    dialog.connect("realize", _clamp)
