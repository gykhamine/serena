"""text_zoom — taille du texte réglable PARTOUT (utilisateur malvoyant) : une seule mécanique, un seul réglage mémorisé.

- Police par défaut de l'interface (gtk-font-name) et tailles écrites dans les feuilles CSS de l'application (font-size en px/pt) :
  toutes passent par Gtk.CssProvider.load_from_data, patché ici (comme les autres install_global_*) — chaque feuille est gardée
  telle qu'écrite et rechargée mise à l'échelle à chaque changement, donc rien à modifier feuille par feuille.
- Commandes : zoom_control() (boutons A−/100 %/A+ : en-tête principal et écran des conditions d'utilisation), Ctrl + molette dans toute zone de texte
  ou de code (Gtk.TextView, GtkSource.View), Ctrl + « + » / « − » / « 0 » (sauf dans le terminal et le navigateur, qui les gardent).
- Aperçus WebKit (Markdown) : bind_webview(). Réglage mémorisé dans <dossier de travail>/conf/text_scale (valable dès l'écran des conditions d'utilisation).
Aucune dépendance au reste du projet (l'icône vient de ui_icons à la création des boutons)."""
from .erreurs import signaler_erreur
import os, re
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GLib

STEPS = (0.8, 0.9, 1.0, 1.15, 1.3, 1.5, 1.75, 2.0, 2.5, 3.0)   # sous 100 % aussi : « texte plus petit » doit agir même à taille normale
_S = {"scale": 1.0, "font": None, "css": [], "listeners": [], "done": False, "orig_load": None}
_SIZE = re.compile(r"(font-size\s*:\s*)(\d+(?:\.\d+)?)(px|pt)", re.I)
_ANCIEN = os.path.join(GLib.get_user_config_dir(), "gykhamine_studio", "text_scale")   # ancien emplacement (~/.config) : lu en repli, plus jamais écrit


def _fichier():
    """<dossier de travail>/conf/text_scale — comme toute écriture du logiciel. None tant que le dossier de travail n'existe pas
    (1er lancement, disque non monté) : le réglage reste alors en mémoire (persister() l'écrit dès que le dossier existe)."""
    try:
        from .config import DEFAULT_CONFIG
        wd = DEFAULT_CONFIG.get("work_dir")
    except Exception:
        signaler_erreur(); return None
    return os.path.join(wd, "conf", "text_scale") if wd and os.path.isdir(wd) else None


def _lire():
    for p in (_fichier(), _ANCIEN):
        if p and os.path.isfile(p):
            return min(max(float(open(p, encoding="utf-8").read()), STEPS[0]), STEPS[-1])
    return None


def persister():
    """Écrit le réglage courant dans le dossier de travail (appelé aussi quand le dossier de travail vient d'être appliqué)."""
    p = _fichier()
    if p is None or (abs(_S["scale"] - 1.0) < 1e-6 and not os.path.isfile(p)): return
    try: os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w", encoding="utf-8").write(f"{_S['scale']:.2f}")
    except OSError: signaler_erreur()   # réglage non mémorisé, jamais bloquant


def scale(): return _S["scale"]


def _scaled(css, f):
    return css if f == 1.0 else _SIZE.sub(lambda m: f"{m[1]}{float(m[2]) * f:.2f}{m[3]}", css)


def _apply_font(f):
    st = Gtk.Settings.get_default()
    if st is not None and _S["font"]:
        fam, size = _S["font"]; st.set_property("gtk-font-name", f"{fam} {size * f:.2f}")


def set_scale(f, save=True):
    f = min(max(float(f), STEPS[0]), STEPS[-1])
    if abs(f - _S["scale"]) < 1e-6: return
    _S["scale"] = f; _apply_font(f)
    for p, css in list(_S["css"]):   # chaque feuille rechargée à la nouvelle échelle ; une feuille en échec n'arrête pas les autres
        try: _S["orig_load"](p, _scaled(css, f).encode())
        except Exception: signaler_erreur()
    if save:
        persister()
    for cb in list(_S["listeners"]):
        try: cb(f)
        except Exception: signaler_erreur()   # un écouteur détruit (aperçu fermé...) ne bloque pas les autres


def step(direction):
    """Cran suivant (+1) ou précédent (-1) ; 0 = taille normale."""
    s = _S["scale"]
    if direction == 0: return set_scale(1.0)
    c = [x for x in STEPS if (x > s + 1e-6 if direction > 0 else x < s - 1e-6)]
    if c: set_scale(c[0] if direction > 0 else c[-1])


def _inside(w):   # le terminal et le navigateur gardent leurs propres raccourcis / zoom
    while w is not None:
        if "WebView" in type(w).__name__ or w.has_css_class("terminal-panel"): return True
        w = w.get_parent()
    return False


def install():
    """À appeler avant toute fenêtre et avant le chargement du thème (voir app/__init__.py et gy_terms_screen.py)."""
    if _S["done"]: return
    _S["done"] = True
    try: _S["scale"] = _lire() or 1.0
    except (OSError, ValueError): signaler_erreur()
    st = Gtk.Settings.get_default()
    m = re.match(r"^(.*?)\s+(\d+(?:\.\d+)?)$", (st.get_property("gtk-font-name") or "") if st is not None else "")
    if m: _S["font"] = (m[1], float(m[2])); _apply_font(_S["scale"])

    orig = _S["orig_load"] = Gtk.CssProvider.load_from_data
    def load(self, data, *_):
        css = data.decode("utf-8", "replace") if isinstance(data, (bytes, bytearray)) else str(data)
        _S["css"] = [(p, c) for p, c in _S["css"] if p is not self] + [(self, css)]
        return orig(self, _scaled(css, _S["scale"]).encode())
    Gtk.CssProvider.load_from_data = load

    def on_key(ctrl, keyval, keycode, state):
        M = Gdk.ModifierType
        if not state & M.CONTROL_MASK or state & M.ALT_MASK: return False
        d = {Gdk.KEY_plus: 1, Gdk.KEY_equal: 1, Gdk.KEY_KP_Add: 1, Gdk.KEY_minus: -1, Gdk.KEY_KP_Subtract: -1, Gdk.KEY_0: 0, Gdk.KEY_KP_0: 0}.get(keyval)
        if d is None or _inside(ctrl.get_widget().get_focus()): return False
        step(d); return True

    def on_scroll(ctrl, dx, dy):   # Ctrl + molette dans une zone de texte / de code
        if ctrl.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK: step(-1 if dy > 0 else 1); return True
        return False

    win_init, tv_init = Gtk.Window.__init__, Gtk.TextView.__init__
    def _win(self, *a, **k):
        win_init(self, *a, **k)
        kc = Gtk.EventControllerKey(); kc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); kc.connect("key-pressed", on_key); self.add_controller(kc)
    def _tv(self, *a, **k):
        tv_init(self, *a, **k)
        sc = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL); sc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        sc.connect("scroll", on_scroll); self.add_controller(sc)
    Gtk.Window.__init__, Gtk.TextView.__init__ = _win, _tv


def bind_webview(webview):
    """Aperçu WebKit : suit l'échelle du texte (niveau de zoom de la page)."""
    cb = lambda f: webview.set_zoom_level(f)
    webview.set_zoom_level(_S["scale"]); _S["listeners"].append(cb)
    webview.connect("destroy", lambda *_: _S["listeners"].remove(cb) if cb in _S["listeners"] else None)


def zoom_control():
    """Boutons « texte plus petit / taille normale / texte plus grand » (infobulle de la taille normale = échelle actuelle)."""
    from .ui_icons import icon_button
    from .i18n import tf
    box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0); box.add_css_class("linked")
    out, rst, big = (icon_button(k, css_classes=["flat"]) for k in ("zoom_out", "zoom_reset", "zoom_in"))
    out.connect("clicked", lambda *_: step(-1)); rst.connect("clicked", lambda *_: step(0)); big.connect("clicked", lambda *_: step(1))
    for b in (out, rst, big): box.append(b)
    def refresh(f=None): rst.set_tooltip_text(tf("ui_icons.py:zoom_reset", round(_S["scale"] * 100)))
    refresh(); _S["listeners"].append(refresh)
    box.connect("destroy", lambda *_: _S["listeners"].remove(refresh) if refresh in _S["listeners"] else None)
    return box
