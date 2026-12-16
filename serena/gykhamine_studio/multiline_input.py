"""multiline_input — champ de saisie de texte LONG partagé (une seule implémentation) : saisie de commande du terminal
(widgets/terminal_panel.py::CommandInput) et saisie de tous les dialogues IA (ai_engine/chat_view.py::_ChatView.entry).
Aucune dépendance au reste du projet."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib, GObject, Pango


class MultilineInput(Gtk.Box):
    """Champ de texte à plusieurs lignes qui s'adapte au nombre de lignes affichées (retours automatiques compris) : 1 ligne au
    repos, puis il grandit jusqu'à `max_lines` lignes et défile au-delà ; il rétrécit quand on efface. Entrée = valider (signal
    « submit »), Maj+Entrée = nouvelle ligne. Invite de mot de passe : bascule sur un champ masqué. Mêmes méthodes qu'un
    Gtk.Entry (get_text, set_text, set_position, set_placeholder_text, set_visibility, get_visibility, grab_focus, set_sensitive)."""
    __gsignals__ = {"submit": (GObject.SignalFlags.RUN_LAST, None, ())}

    def __init__(self, max_lines=8):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        self.add_css_class("terminal-input"); self.add_css_class("terminal-input-multi"); self.set_hexpand(True); self._secret = False
        self.max_lines, self._h = max_lines, -1
        self.tv = Gtk.TextView(); self.tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR); self.tv.set_monospace(True); self.tv.set_accepts_tab(False)
        self._buf = self.tv.get_buffer()
        self.sc = Gtk.ScrolledWindow(); self.sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC); self.sc.set_child(self.tv)
        self.sc.set_propagate_natural_height(True); self.sc.set_max_content_height(max_lines * 18)
        self.ph = Gtk.Label(xalign=0); self.ph.add_css_class("terminal-input-placeholder"); self.ph.set_halign(Gtk.Align.START); self.ph.set_valign(Gtk.Align.START)
        self.ph.set_can_target(False); self.ph.set_ellipsize(Pango.EllipsizeMode.END)
        ov = Gtk.Overlay(); ov.set_child(self.sc); ov.add_overlay(self.ph)
        self.pw = Gtk.PasswordEntry(); self.pw.connect("activate", lambda *_: self.emit("submit"))
        self.stack = Gtk.Stack(); self.stack.set_vhomogeneous(False); self.stack.add_named(ov, "text"); self.stack.add_named(self.pw, "secret"); self.append(self.stack)
        # Le cadre peut être étiré par son conteneur (ex. barre d'envoi des dialogues IA dont les boutons font 40 px) : le champ remplit
        # TOUT le cadre, sinon la partie hors de la 1re ligne est une zone morte où le clic n'atteint jamais le TextView.
        # Le champ lui-même (self) ne réclame pas de hauteur en plus : vexpand explicite à False (sinon il se propagerait aux parents).
        for w in (self.tv, self.sc, ov, self.pw, self.stack): w.set_vexpand(True)
        self.set_vexpand(False)
        fc = Gtk.GestureClick(); fc.set_button(1); fc.connect("pressed", lambda *_: self.grab_focus()); self.add_controller(fc)   # clic dans le padding/bordure du cadre = focus dans le champ
        kc = Gtk.EventControllerKey(); kc.set_propagation_phase(Gtk.PropagationPhase.CAPTURE); kc.connect("key-pressed", self._on_key); self.tv.add_controller(kc)
        self._buf.connect("changed", self._on_changed)
        self.sc.get_hadjustment().connect("notify::page-size", self._refit)   # largeur changée (fenêtre redimensionnée) -> les retours automatiques changent
        self.connect("map", lambda *_: GLib.idle_add(self._refit))
        st = Gtk.Settings.get_default()   # GTK arrête le clignotement du curseur après 10 s d'inactivité : ici il clignote tant que le champ a le focus
        if st is not None: st.set_property("gtk-cursor-blink-timeout", 31536000)

    def _on_changed(self, buf):
        self.ph.set_visible(buf.get_char_count() == 0); self._refit()

    def _refit(self, *_):
        """Hauteur = lignes réellement affichées (mesure Pango, police et largeur réelles) entre 1 et max_lines : ne dépend pas de la
        négociation de taille du TextView, donc le champ suit toujours le texte (grandit ET rétrécit)."""
        w = self.tv.get_width()
        if self._secret or w <= 0: return
        lay = self.tv.create_pango_layout(self.get_text() or " "); lay.set_wrap(Pango.WrapMode.WORD_CHAR); lay.set_width(w * Pango.SCALE)
        lh = max(self.tv.create_pango_layout("M").get_pixel_size()[1], 12)
        h = min(max(lay.get_pixel_size()[1], lh) + 2, self.max_lines * lh)   # +2 : jamais de barre de défilement parasite à hauteur exacte
        # ANTI-BOUCLE (voir widgets/autosize_text.py) : à texte égal et largeur presque égale, jamais de rétrécissement.
        texte, (texte_vu, w_vu) = self.get_text(), getattr(self, "_mesure", (None, -1))
        if texte == texte_vu and abs(w - w_vu) <= 24 and h < self._h:
            return
        self._mesure = (texte, w)
        if h != self._h:
            self._h = h; self.sc.set_max_content_height(self.max_lines * lh); self.sc.set_min_content_height(h)
            self.tv.scroll_mark_onscreen(self._buf.get_insert())

    def _on_key(self, ctrl, keyval, keycode, state):
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_ISO_Enter) and not state & Gdk.ModifierType.SHIFT_MASK:
            self.emit("submit"); return True   # Maj+Entrée : le champ insère un saut de ligne
        return False

    def _insert_y(self, end=False):
        return self.tv.get_iter_location(self._buf.get_end_iter() if end else self._buf.get_iter_at_mark(self._buf.get_insert())).y

    def at_first_line(self): return self._secret or self._insert_y() <= 0                        # 1re ligne affichée (retours automatiques compris)
    def at_last_line(self): return self._secret or self._insert_y() >= self._insert_y(True)
    def has_selection(self): return not self._secret and self._buf.get_has_selection()
    def get_buffer(self): return self._buf                                                       # copie par Ctrl+Maj+C (attach_input)
    def cursor(self): return self._buf.get_iter_at_mark(self._buf.get_insert()).get_offset()
    def splice(self, a, b, new, cur):
        """Remplace les caractères a..b par `new` (une seule action d'annulation), puis place le curseur (édition façon readline)."""
        bf = self._buf; bf.begin_user_action()
        if b > a: bf.delete(bf.get_iter_at_offset(a), bf.get_iter_at_offset(b))
        if new: bf.insert(bf.get_iter_at_offset(a), new)
        bf.end_user_action(); bf.place_cursor(bf.get_iter_at_offset(cur)); self.tv.scroll_mark_onscreen(bf.get_insert())
    def paste(self): self._buf.paste_clipboard(self.tv.get_clipboard(), None, True)
    def get_text(self): return self.pw.get_text() if self._secret else self._buf.get_text(*self._buf.get_bounds(), False)
    def set_text(self, text):
        if self._secret: self.pw.set_text(text)
        else: self._buf.set_text(text)
    def set_position(self, pos):
        if self._secret: self.pw.set_position(pos)
        else: self._buf.place_cursor(self._buf.get_end_iter() if pos < 0 else self._buf.get_iter_at_offset(pos))
    def set_placeholder_text(self, text): self.ph.set_text(text or ""); self.pw.set_property("placeholder-text", text or "")
    def get_visibility(self): return not self._secret
    def set_visibility(self, visible):
        if visible != self.get_visibility(): self.pw.set_text(""); self._buf.set_text("")
        self._secret = not visible; self.stack.set_visible_child_name("text" if visible else "secret")
        if visible: self._refit()
    def do_grab_focus(self): return (self.pw if self._secret else self.tv).grab_focus()
