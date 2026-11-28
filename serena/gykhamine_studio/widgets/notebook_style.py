"""Éditeur de l'aspect d'un notebook : polices (celles réellement installées sur le système), taille, couleurs, aspects prédéfinis, texte justifié,
code dans les exports. Le résultat est un dictionnaire notebook_core.new_style() que l'appelant range dans les métadonnées du .ipynb ; l'écran,
le PDF et le DOCX le lisent par notebook_core.get_style (une seule source). Le Markdown des cellules accepte en plus le HTML, comme Jupyter."""
from __future__ import annotations
import copy
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
from gi.repository import Gtk, Gdk, GLib
from .. import notebook_core as nbc
from ..config import enable_window_controls, set_margins
from ..i18n import t

K = "widgets/notebook_style.py:"
_FONTS = (("body_font", "f_body"), ("heading_font", "f_heading"), ("mono_font", "f_mono"))
_COLORS = (("body_color", "c_body"), ("heading_color", "c_heading"), ("accent_color", "c_accent"), ("table_head_bg", "c_table"), ("quote_color", "c_quote"))


class StyleDialog(Gtk.Window):
    """`on_apply(style)` est appelé avec l'aspect saisi quand l'utilisateur clique sur Appliquer."""

    def __init__(self, parent, style, on_apply):
        super().__init__(modal=True, default_width=640, default_height=740)
        if parent: self.set_transient_for(parent)
        enable_window_controls(self, t(K + "title"))
        self.st, self._apply, self._dd, self._chk, self._btn = copy.deepcopy(style), on_apply, {}, {}, {}
        # familles installées + celles déjà choisies dans le fichier (absentes de cette machine : conservées tant qu'on ne les change pas)
        self._fonts = [""] + sorted({*nbc.system_fonts(), *(self.st[k] for k, _ in _FONTS if self.st[k])}, key=str.casefold)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12); set_margins(page, 12)
        self.preset = Gtk.DropDown.new_from_strings([t(K + "p_" + p) for p in nbc.STYLE_PRESETS])
        self.preset.set_selected(nbc.STYLE_PRESETS.index(self.st["preset"]) if self.st.get("preset") in nbc.STYLE_PRESETS else 0)
        self.preset.connect("notify::selected", self._preset_changed)
        page.append(self._section("sec_preset", self.preset))
        g = Gtk.Grid(row_spacing=6, column_spacing=10)
        for i, (key, lab) in enumerate(_FONTS):
            dd = Gtk.DropDown.new_from_strings([t(K + "font_default")] + self._fonts[1:]); dd.set_enable_search(True)
            dd.set_expression(Gtk.PropertyExpression.new(Gtk.StringObject, None, "string")); dd.set_hexpand(True); dd.connect("notify::selected", self._preview)
            g.attach(Gtk.Label(label=t(K + lab), xalign=0), 0, i, 1, 1); g.attach(dd, 1, i, 1, 1); self._dd[key] = dd
        self.size = Gtk.SpinButton.new_with_range(7, 16, 0.5); self.size.connect("value-changed", self._preview)
        g.attach(Gtk.Label(label=t(K + "f_size"), xalign=0), 0, len(_FONTS), 1, 1); g.attach(self.size, 1, len(_FONTS), 1, 1)
        page.append(self._section("sec_fonts", g))
        c = Gtk.Grid(row_spacing=6, column_spacing=10)
        for i, (key, lab) in enumerate(_COLORS):
            chk = Gtk.CheckButton(label=t(K + lab), hexpand=True); btn = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog())
            chk.connect("toggled", lambda ch, b=btn: (b.set_sensitive(ch.get_active()), self._preview())); btn.connect("notify::rgba", self._preview)
            c.attach(chk, 0, i, 1, 1); c.attach(btn, 1, i, 1, 1); self._chk[key], self._btn[key] = chk, btn
        page.append(self._section("sec_colors", c))
        self.justify = Gtk.CheckButton(label=t(K + "o_justify")); self.code = Gtk.CheckButton(label=t(K + "o_code"))
        for w in (self.justify, self.code): w.connect("toggled", self._preview)
        o = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); o.append(self.justify); o.append(self.code)
        page.append(self._section("sec_export", o))
        self.pv = Gtk.Label(use_markup=True, xalign=0, wrap=True, selectable=False, margin_top=8, margin_bottom=8, margin_start=10, margin_end=10)
        fr = Gtk.Frame(child=self.pv); page.append(self._section("sec_preview", fr))
        page.append(Gtk.Label(label=t(K + "hint"), xalign=0, wrap=True, selectable=True, css_classes=["dim-label"]))
        bar = Gtk.Box(spacing=8, halign=Gtk.Align.END); set_margins(bar, 10)
        cancel = Gtk.Button(label=t(K + "cancel")); cancel.connect("clicked", lambda *_: self.close())
        ok = Gtk.Button(label=t(K + "apply"), css_classes=["suggested-action"]); ok.connect("clicked", self._ok)
        bar.append(cancel); bar.append(ok)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        root.append(Gtk.ScrolledWindow(child=page, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)); root.append(bar)
        self.set_child(root); self._load(self.st)

    @staticmethod
    def _section(key, child):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        h = Gtk.Label(label=t(K + key), xalign=0); h.add_css_class("heading"); box.append(h); box.append(child); return box

    # lecture / écriture des champs ---------------------------------------------------------------------------------------
    def _load(self, st):
        for k, _ in _FONTS: self._dd[k].set_selected(self._fonts.index(st[k]) if st[k] in self._fonts else 0)
        self.size.set_value(float(st["body_size"]))
        d = nbc.new_style()
        for k, _ in _COLORS:
            on = bool(st[k]) and st[k] != d[k]; rgba = Gdk.RGBA()
            if not rgba.parse(st[k] or d[k] or "#000000"): rgba.parse("#000000")
            self._btn[k].set_rgba(rgba); self._chk[k].set_active(on); self._btn[k].set_sensitive(on)
        self.justify.set_active(bool(st["justify"])); self.code.set_active(bool(st["include_code"])); self._preview()

    def _read(self):
        st, d = dict(self.st), nbc.new_style()
        st["preset"] = nbc.STYLE_PRESETS[self.preset.get_selected()]
        for k, _ in _FONTS: st[k] = self._fonts[self._dd[k].get_selected()]
        st["body_size"] = self.size.get_value()
        for k, _ in _COLORS:
            r = self._btn[k].get_rgba()
            st[k] = "#%02x%02x%02x" % tuple(round(x * 255) for x in (r.red, r.green, r.blue)) if self._chk[k].get_active() else d[k]
        st["justify"], st["include_code"] = self.justify.get_active(), self.code.get_active()
        return st

    def _preset_changed(self, *_):
        self._load(nbc.apply_preset(self._read(), nbc.STYLE_PRESETS[self.preset.get_selected()]))

    def _preview(self, *_):
        """Aperçu vivant : titre, texte, citation et code avec les polices et couleurs choisies."""
        if not self._dd or len(self._btn) < len(_COLORS): return
        st, e = self._read(), GLib.markup_escape_text
        fam = lambda k: f' font_family="{e(st[k])}"' if st[k] else ""
        col = lambda *ks: next((f' foreground="{st[k]}"' for k in ks if st[k]), "")
        pt = lambda n: f' size="{int(st["body_size"] * n * 1024)}"'
        self.pv.set_markup(
            f'<span{fam("heading_font")}{col("heading_color", "body_color")}{pt(1.8)} weight="bold">{e(t(K + "pv_title"))}</span>\n'
            f'<span{fam("body_font")}{col("body_color")}{pt(1)}>{e(t(K + "pv_body"))} <span foreground="{st["accent_color"]}" underline="single">{e(t(K + "pv_link"))}</span></span>\n'
            f'<span{fam("body_font")}{col("quote_color")}{pt(1)}><i>{e(t(K + "pv_quote"))}</i></span>\n'
            f'<span{fam("mono_font")}{pt(0.85)}>{e(t(K + "pv_mono"))}</span>')

    def _ok(self, *_):
        self._apply(self._read()); self.close()
