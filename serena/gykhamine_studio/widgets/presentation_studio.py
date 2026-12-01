"""Studio de présentations et de motion design : même esprit que le notebook natif, sur des fichiers .gspres. On construit des diapositives
(texte riche, image, forme, tableau, graphique), on les manipule à la souris comme dans PowerPoint, on cale les animations sur la frise, sans écrire de code, puis on exporte en
PowerPoint (animé), en images PNG ou en MP4 — au format ordinateur (16:9) ou mobile portrait (9:16, vidéos type TikTok). Tout le fond
(modèle, rendu, exports) est dans presentation_core.py ; cette fenêtre ne fait qu'appeler ces fonctions."""
from __future__ import annotations
import copy, math, shutil, threading, time
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, Adw
from .. import presentation_core as pc
from .. import presentation_edit as pe
from .presentation_canvas import Canvas, Timeline
from .presentation_show import SlideShow
from . import presentation_voice as pv
from ..config import enable_window_controls, work_subdir, GS_ROOT_DIR, journaliser_erreur
from ..database import load_config
from ..i18n import t, tf
from ..ui_icons import icon_button, icon_toggle_button

P = "widgets/presentation_studio.py:"
_PREVIEW = 0.4   # échelle de l'aperçu central
_THUMB = 0.08    # échelle des vignettes
_AUDIO = ("mp3", "wav", "ogg", "opus", "flac", "m4a", "aac")
_IMAGES = ("png", "jpg", "jpeg", "webp", "gif", "bmp")
_CLIP: list = ["", []]   # presse-papiers commun aux fenêtres : ["els" | "slide", contenu]
_TOOLS = (("pres_undo", "undo"), ("pres_redo", "redo"), None, ("pres_cut", "cut"), ("pres_copy", "copy"), ("pres_paste", "paste"), ("pres_dup_el", "duplicate"), None,
          ("pres_group", "group"), ("pres_ungroup", "ungroup"), ("pres_front", "front"), ("pres_back", "back"), None,
          ("pres_al_left", "left"), ("pres_al_hcenter", "hcenter"), ("pres_al_right", "right"), ("pres_al_top", "top"), ("pres_al_vcenter", "vcenter"),
          ("pres_al_bottom", "bottom"), ("pres_dist_h", "dist_h"), ("pres_dist_v", "dist_v"))
_ARROWS = {Gdk.KEY_Left: (-1, 0), Gdk.KEY_Right: (1, 0), Gdk.KEY_Up: (0, -1), Gdk.KEY_Down: (0, 1)}


def _texture(img):
    w, h = img.size
    return Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.R8G8B8, GLib.Bytes.new(img.tobytes()), w * 3)


def _clear(box):
    while (c := box.get_first_child()) is not None:
        box.remove(c)


def _margins(w, n=6):
    w.set_margin_start(n); w.set_margin_end(n); w.set_margin_top(n); w.set_margin_bottom(n)


def _hex(rgba):
    return "#%02x%02x%02x" % tuple(round(x * 255) for x in (rgba.red, rgba.green, rgba.blue))


def _color_button(value, cb):
    w = Gtk.ColorDialogButton(dialog=Gtk.ColorDialog()); c = Gdk.RGBA(); c.parse(value); w.set_rgba(c)
    w.connect("notify::rgba", lambda b, _p: cb(_hex(b.get_rgba())))
    return w


def _move(lst, i, d):
    j = i + d
    if 0 <= i < len(lst) and 0 <= j < len(lst):
        lst[i], lst[j] = lst[j], lst[i]
        return j
    return i


class PresentationStudio(Gtk.Window):
    """Fenêtre du studio : diapositives à gauche, aperçu au centre, réglages à droite, exports dans la barre du haut."""

    def __init__(self, parent, path=None, toast_cb=None, get_start_dir=None):
        super().__init__()
        self.set_default_size(1280, 800)
        if parent: self.set_transient_for(parent)
        self._toast = toast_cb or (lambda m: None); self._start = get_start_dir or (lambda: None)
        self.deck = pc.new_deck(); self.path = None; self.modified = False
        self.si = 0; self.sel = []; self._lock = False; self._play = 0; self._idle = False; self._editor = None; self._hist = pe.History(self.deck); self._tg = 0.0; self._tlast = 0.0; self._closing = False; self._warned = False; self._thumbs = []; self._vm = None; self._vsi = -1; self._hold = None; self._seek = None; self._rs = _PREVIEW
        enable_window_controls(self, t(P + "untitled"))
        self._build()
        if not (path and self._load(path)):
            self._starter()
        self._reload_all()
        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE); keys.connect("key-pressed", self._on_key); self.add_controller(keys)
        self.connect("close-request", self._on_close)

    # ── construction de la fenêtre ───────────────────────────────────────────────────────────────────────────────────────────
    def _build(self):
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); self.set_child(root)
        bar = Gtk.Box(spacing=6); _margins(bar); root.append(bar)
        for key, cb in (("pres_new", self._new), ("pres_open", self._open), ("pres_save", lambda *_: self._save())):
            b = icon_button(key); b.connect("clicked", cb); bar.append(b)
        self._fmt = Gtk.DropDown.new_from_strings([t(P + "fmt_desktop"), t(P + "fmt_mobile")]); self._fmt.connect("notify::selected", self._on_format); bar.append(self._fmt)
        bar.append(Gtk.Label(label=t(P + "fps")))
        self._fps = Gtk.SpinButton.new_with_range(10, 60, 1); self._fps.connect("value-changed", self._on_fps); bar.append(self._fps)
        self._audio = icon_button("pres_audio", label=""); self._audio_lbl = self._audio.get_child().get_last_child(); self._audio.connect("clicked", self._pick_audio); bar.append(self._audio)
        b = icon_button("delete"); b.connect("clicked", lambda *_: self._set_audio("")); bar.append(b)
        bar.append(Gtk.Box(hexpand=True))
        self._panel_bar = Gtk.Box(spacing=2); bar.append(self._panel_bar)   # boutons masquer/afficher de chaque panneau (remplis en fin de _build)
        b = icon_button("pres_show", label=t(P + "show"), suggested=True); b.connect("clicked", lambda *_: self._start_show()); bar.append(b)
        b = icon_button("pres_presenter", label=t(P + "presenter")); b.connect("clicked", lambda *_: self._start_show(presenter=True)); bar.append(b)
        for key, kind in (("pres_pptx", "pptx"), ("pres_pdf", "pdf"), ("pres_images", "images"), ("pres_mp4", "mp4")):
            b = icon_button(key, label=t(P + "export_" + kind)); b.connect("clicked", lambda _b, k=kind: self._export(k)); bar.append(b)
        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, vexpand=True, position=210); root.append(paned)
        # gauche : diapositives
        left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); paned.set_start_child(left); self._p_slides = left
        self._slides = Gtk.ListBox(); self._slides.connect("row-selected", self._on_slide_sel)
        sc = Gtk.ScrolledWindow(vexpand=True, child=self._slides); left.append(sc)
        row = Gtk.Box(spacing=4, halign=Gtk.Align.CENTER); _margins(row, 4); left.append(row)
        for key, cb in (("pres_add", self._slide_add), ("pres_dup", self._slide_dup), ("pres_up", lambda *_: self._slide_move(-1)),
                        ("pres_down", lambda *_: self._slide_move(1)), ("delete", self._slide_del)):
            b = icon_button(key); b.connect("clicked", cb); row.append(b)
        # centre : aperçu et lecture
        inner = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, position=700); paned.set_end_child(inner)
        mid = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); inner.set_start_child(mid)
        tools = Gtk.Box(spacing=2); _margins(tools, 4)
        for item in _TOOLS:
            if item is None:
                tools.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)); continue
            key, action = item
            b = icon_button(key); b.connect("clicked", lambda _b, a=action: self.do(a)); tools.append(b)
        self._p_tools = Gtk.ScrolledWindow(child=tools, vscrollbar_policy=Gtk.PolicyType.NEVER); mid.append(self._p_tools)
        self._canvas = Canvas(self); _margins(self._canvas, 8); mid.append(self._canvas); self._pic = self._canvas.picture
        ctl = Gtk.Box(spacing=6); _margins(ctl); mid.append(ctl)
        self._btn_play = Gtk.Button(icon_name="media-playback-start-symbolic", tooltip_text=t(P + "play")); self._btn_play.connect("clicked", self._toggle_play); ctl.append(self._btn_play)
        self._scrub = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 4, 0.05); self._scrub.set_hexpand(True); self._scrub.connect("value-changed", self._on_scrub); ctl.append(self._scrub)
        for key, cb in (("pres_zoom_out", lambda *_: self._canvas.zoom_by(1 / 1.25)), ("pres_zoom_in", lambda *_: self._canvas.zoom_by(1.25))):
            b = icon_button(key, css_classes=["flat"]); b.connect("clicked", cb); ctl.append(b)
        self._zoom_lbl = Gtk.Label(label="100 %", width_chars=5); ctl.append(self._zoom_lbl)
        b = icon_button("pres_zoom_fit", css_classes=["flat"]); b.connect("clicked", lambda *_: self._canvas.fit()); ctl.append(b)
        self._timeline = Timeline(self); self._p_timeline = Gtk.ScrolledWindow(child=self._timeline, min_content_height=110, hscrollbar_policy=Gtk.PolicyType.NEVER); mid.append(self._p_timeline)
        # droite : réglages
        right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6); _margins(right, 8)
        self._p_settings = Gtk.ScrolledWindow(child=right, hscrollbar_policy=Gtk.PolicyType.NEVER, width_request=300); inner.set_end_child(self._p_settings)
        right.append(Gtk.Label(label=t(P + "slide"), xalign=0, css_classes=["heading"]))
        self._slide_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); right.append(self._slide_box)
        right.append(Gtk.Label(label=t(P + "elements"), xalign=0, css_classes=["heading"]))
        self._els = Gtk.ListBox(selection_mode=Gtk.SelectionMode.MULTIPLE); self._els.connect("selected-rows-changed", self._on_el_sel); right.append(self._els)
        row = Gtk.Box(spacing=4); right.append(row)
        for key, kind in (("pres_text", "text"), ("pres_image", "image"), ("pres_shape", "shape"), ("pres_table", "table"), ("pres_chart", "chart")):
            b = icon_button(key); b.connect("clicked", lambda _b, k=kind: self._el_add(k)); row.append(b)
        row = Gtk.Box(spacing=4); right.append(row)
        for key, cb in (("pres_up", lambda *_: self._el_move(-1)), ("pres_down", lambda *_: self._el_move(1)), ("delete", self._el_del)):
            b = icon_button(key); b.connect("clicked", cb); row.append(b)
        self._el_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); right.append(self._el_box)
        self._build_panel_toggles()

    def _build_panel_toggles(self):
        """Un bouton masquer/afficher par panneau (diapositives, réglages, frise, outils) + un pour tous, comme les panneaux de l'interface principale."""
        panels = (("pres_panel_slides", self._p_slides), ("pres_panel_settings", self._p_settings),
                  ("pres_panel_timeline", self._p_timeline), ("pres_panel_tools", self._p_tools))
        self._panel_btns = []; self._panel_sync = False
        def sync_all():
            self._btn_panels_all.set_tooltip_text(t(P + ("panels_hide_all" if any(w.get_visible() for _b, w in self._panel_btns) else "panels_show_all")))
        for key, widget in panels:
            b = icon_toggle_button(key, css_classes=["flat"]); b.set_active(widget.get_visible())
            def toggled(btn, w=widget):
                if self._panel_sync: return
                w.set_visible(btn.get_active()); sync_all()
            b.connect("toggled", toggled); self._panel_bar.append(b); self._panel_btns.append((b, widget))
        self._btn_panels_all = icon_button("pres_panel_all", css_classes=["flat"])
        def all_clicked(*_):
            show = not any(w.get_visible() for _b, w in self._panel_btns)   # au moins un visible -> tout masquer ; sinon tout afficher
            self._panel_sync = True
            for b, w in self._panel_btns: w.set_visible(show); b.set_active(show)
            self._panel_sync = False; sync_all()
        self._btn_panels_all.connect("clicked", all_clicked); self._panel_bar.append(self._btn_panels_all); sync_all()

    def _starter(self):
        """Première ouverture : un titre animé, pour ne pas partir d'une page vide."""
        e = pc.new_element("text", t(P + "default_title")); e.update(y=38, h=24, size=9, align="center", bold=True, anim="slide_up"); self.deck["slides"][0]["elements"].append(e)

    # ── état et rafraîchissements ────────────────────────────────────────────────────────────────────────────────────────────
    @property
    def sl(self):
        return self.deck["slides"][self.si]

    @property
    def els(self):
        return self.sl["elements"]

    @property
    def playing(self):
        return bool(self._play)

    def slide_size(self):
        return pc.size(self.deck)

    # La barre de lecture couvre TOUT le diaporama (0 → durée totale) : sa position dit où l'on est (quelle diapositive, quel instant).
    # time() / set_time() restent l'instant LOCAL dans la diapositive courante (utilisé par la frise et l'aperçu).
    def _t0(self):
        """Instant, dans le diaporama, où commence la diapositive courante."""
        return sum(s["duration"] for s in self.deck["slides"][:self.si])

    def _scrub_sync(self, local=None):
        """Recale la barre : plage = durée totale, position = début de la diapositive courante + `local` (fin de diapositive si None)."""
        prev, self._lock = self._lock, True
        d = self.sl["duration"]
        self._scrub.set_range(0, max(pc.duration(self.deck), 0.05))
        self._scrub.set_value(self._t0() + (d if local is None else max(0.0, min(local, d))))
        self._lock = prev

    def time(self):
        return max(0.0, min(self._scrub.get_value() - self._t0(), self.sl["duration"]))

    def set_time(self, v):
        self._scrub.set_value(self._t0() + max(0.0, min(v, self.sl["duration"])))

    def _on_scrub(self, *_):
        if self._lock: return
        v = self._scrub.get_value()
        if self._play:   # lecture en cours : tirer la barre = sauter à cet instant du diaporama
            self._tg = v; self._vsi = -1; return
        t0 = self._t0()
        if t0 <= v <= t0 + self.sl["duration"] + 1e-9:
            self._redraw(); self._timeline.queue_draw(); return
        slides = self.deck["slides"]; acc = 0.0; idx = len(slides) - 1   # hors de la diapositive courante : on passe à celle qui contient cet instant
        for i, sl in enumerate(slides):
            if v < acc + sl["duration"] or i == idx: idx = i; break
            acc += sl["duration"]
        self._seek = v - acc
        self._slides.select_row(self._slides.get_row_at_index(idx))

    def _title(self):
        self.set_title(("• " if self.modified else "") + (self.path.name if self.path else t(P + "untitled")))

    def _dirty(self, tag=None):
        """Après tout changement : fichier marqué modifié et instantané pour annuler."""
        self.modified = True; self._hist.record(self.deck, tag); self._title()

    def commit(self, fields=False, tag=None, rows=False):
        """Fin d'une modification des éléments : historique, aperçu, vignette, frise ; fields/rows = reconstruire réglages ou liste."""
        self._dirty(tag)
        if rows: self._refresh_elements()
        elif fields: self._el_fields()
        self._redraw(); self._thumb(self.si); self._timeline.refresh()

    def zoom_changed(self):
        """Le zoom de l'établi a changé : pourcentage affiché, aperçu re-rendu à la bonne définition."""
        self._zoom_lbl.set_label(f"{round(self._canvas.zoom * 100)} %"); self.redraw_soon()

    def canvas_resized(self):
        if abs(self._canvas.render_scale() - self._rs) > 0.1: self.redraw_soon()

    def _start_show(self, current=False, presenter=False):
        """Diaporama plein écran (F5 depuis le début, Maj+F5 depuis la diapositive courante)."""
        if self._play: GLib.source_remove(self._play); self._stop_play(pause=True)
        miss = pc.missing()
        if miss: return self._toast(tf(P + "missing", ", ".join(miss)))
        back = lambda i: self._slides.select_row(self._slides.get_row_at_index(i))
        keep = [i for i, s in enumerate(self.deck["slides"]) if not s.get("hidden")] or list(range(len(self.deck["slides"])))   # les diapositives masquées ne sont pas jouées
        deck = pc.visible(self.deck); first = next((n for n, i in enumerate(keep) if i >= (self.si if current else 0)), 0)
        SlideShow(self, deck, first, lambda n: back(keep[min(n, len(keep) - 1)]), presenter=presenter).present()

    def redraw_soon(self):
        """Pendant un glisser : un seul rendu par passage de la boucle GTK."""
        if not self._idle:
            self._idle = True
            def run():
                self._idle = False; self._redraw()
                return False
            GLib.idle_add(run)
        self._canvas.area.queue_draw()

    def _history(self, step):
        if self._play: GLib.source_remove(self._play); self._stop_play(pause=True)   # pas d'annulation pendant une lecture : le diaporama change sous ses pieds
        deck = self._hist.undo() if step < 0 else self._hist.redo()
        if deck is None: return
        old = self.deck["slides"]; self.deck = deck
        changed = next((i for i, s in enumerate(deck["slides"]) if i >= len(old) or s != old[i]), self.si)
        self.si = min(changed, len(deck["slides"]) - 1); self.modified = True; self._title(); self._sync_all()

    def _sync_all(self):
        self._lock = True
        self._fmt.set_selected(list(pc.FORMATS).index(self.deck["format"]) if self.deck["format"] in pc.FORMATS else 0)
        self._fps.set_value(self.deck.get("fps", 30)); self._audio_label(); self._lock = False
        self._refresh_slides(); self._slide_changed()

    def _reload_all(self):
        self.si = 0; self._hist.reset(self.deck); self._title(); self._sync_all()

    def _audio_label(self):
        self._audio_lbl.set_label(Path(self.deck["audio"]).name if self.deck.get("audio") else t(P + "audio_none"))  # le libellé change, l'icône reste

    def _refresh_slides(self):
        self._lock = True; _clear(self._slides); self._thumbs = []
        for i in range(len(self.deck["slides"])):
            row = Gtk.Box(spacing=6); _margins(row, 4); w, h = pc.size(self.deck, _THUMB)
            pic = Gtk.Picture(width_request=w, height_request=h, can_shrink=False); self._thumbs.append(pic)
            sd = self.deck["slides"][i]; row.append(Gtk.Label(label=str(i + 1), width_chars=2)); row.append(pic)
            if sd.get("section"): row.append(Gtk.Label(label=sd["section"], css_classes=["caption-heading"], ellipsize=Pango.EllipsizeMode.END, max_width_chars=10))
            if sd.get("hidden"): row.set_opacity(0.45)
            self._slides.append(row)
            self._thumb(i)
        self._slides.select_row(self._slides.get_row_at_index(self.si)); self._lock = False

    def _thumb(self, i):
        try:
            self._thumbs[i].set_paintable(_texture(pc.render_frame(self.deck, i, 1e9, _THUMB)))
        except ImportError:
            self._missing_warn()

    def _missing_warn(self):
        if not self._warned:
            self._warned = True; self._toast(tf(P + "missing", ", ".join(pc.missing()) or "pillow, numpy"))

    def _slide_changed(self):
        """Changement de diapositive : réglages de la diapositive, liste des éléments, aperçu en état final."""
        self._lock = True; self.sel = []; _clear(self._slide_box)
        self._field(self._slide_box, self.sl, "duration", "num", t(P + "slide_duration"), (0.5, 600, 0.5))
        self._field(self._slide_box, self.sl, "transition", "choice", t(P + "transition"), (pc.TRANSITIONS, "tr_"))
        self._field(self._slide_box, self.sl, "bg", "color", t(P + "slide_bg"))
        self._field(self._slide_box, self.sl, "hidden", "bool", t(P + "slide_hidden"))
        self._field(self._slide_box, self.sl, "section", "entry", t(P + "section"))
        lay = Gtk.DropDown.new_from_strings([t(P + "lay_none")] + [t(P + "lay_" + x) for x in pc.LAYOUTS]); lay.connect("notify::selected", self._on_layout)
        row = Gtk.Box(spacing=8); row.append(Gtk.Label(label=t(P + "layout"), xalign=0, hexpand=True)); row.append(lay); self._slide_box.append(row)
        self._slide_box.append(Gtk.Label(label=t(P + "footer"), xalign=0, css_classes=["dim-label"]))
        for key, kind in (("number", "bool"), ("text", "entry"), ("date", "bool"), ("skip_first", "bool")): self._field(self._slide_box, self.deck["footer"], key, kind, t(P + "footer_" + key))
        self._voice_row(self._slide_box)
        notes = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=4, left_margin=4); buf = notes.get_buffer(); buf.set_text(self.sl.get("notes", ""))
        slide = self.sl
        def noted(b):
            slide["notes"] = b.get_text(b.get_start_iter(), b.get_end_iter(), False); self._dirty((id(slide), "notes"))
        buf.connect("changed", noted)
        self._slide_box.append(Gtk.Label(label=t(P + "notes"), xalign=0)); self._slide_box.append(Gtk.ScrolledWindow(child=notes, min_content_height=70, css_classes=["pres-text-input"]))
        local, self._seek = self._seek, None
        self._scrub_sync(local)   # aperçu en état final (fin de la diapositive) sauf si l'on arrive depuis un saut de la barre
        self._lock = False; self._refresh_elements(); self._redraw()

    def _on_layout(self, dd, _p):
        """Applique une disposition à la diapositive courante (ajoute ses zones), puis revient à l'invite."""
        i = dd.get_selected()
        if self._lock or i == 0: return
        pc.apply_layout(self.sl, pc.LAYOUTS[i - 1], {"title": t(P + "lay_title_ph"), "body": t(P + "lay_body_ph")})
        self.commit(rows=True); GLib.idle_add(self._slide_changed)

    def el_label(self, e):
        s = e["text"].split("\n")[0][:22] if e["kind"] == "text" else Path(e.get("path", "")).name
        return t(P + "el_" + e["kind"]) + (": " + s if s else "") + (" [" + t(P + "grouped") + "]" if e.get("group") else "") + (" [" + t(P + "everywhere_tag") + "]" if e.get("everywhere") else "")

    def _refresh_elements(self):
        self._lock = True; _clear(self._els)
        for e in self.els:
            self._els.append(Gtk.Label(label=self.el_label(e), xalign=0, ellipsize=Pango.EllipsizeMode.END))
        self._lock = False; self.select(self.sel, exact=True); self._timeline.refresh()

    def select(self, indices, exact=False):
        """Nouvelle sélection (groupes complétés sauf exact) : liste, réglages, canevas et frise suivent."""
        indices = sorted(i for i in set(indices) if 0 <= i < len(self.els))
        self.sel = indices if exact else pe.expand(self.els, indices)
        self._lock = True; self._els.unselect_all()
        for i in self.sel:
            self._els.select_row(self._els.get_row_at_index(i))
        self._lock = False; self._el_fields(); self._canvas.area.queue_draw(); self._timeline.queue_draw()

    def focus_editor(self):
        if self._editor is not None: self._editor.grab_focus()

    def _el_fields(self):
        self._lock = True; _clear(self._el_box); self._editor = None
        if len(self.sel) == 1:
            e = self.els[self.sel[0]]; b = self._el_box; k = e["kind"]
            if k == "text": self._text_editor(b, e)
            if k == "image": self._field(b, e, "path", "file", t(P + "image_file"))
            if k == "chart": self._field(b, e, "chart", "choice", t(P + "chart_type"), (pc.CHARTS, "ch_"))
            if k in ("table", "chart"): self._grid_editor(b, e)
            for key in "xywh": self._field(b, e, key, "num", t(P + "pos_" + key), (-100, 200, 0.5))
            if k in pe.ROTATABLE: self._field(b, e, "rot", "num", t(P + "rotation"), (-360, 360, 1))
            if k in ("text", "table", "chart"):
                self._field(b, e, "size", "num", t(P + "size"), (1, 40, 0.5)); self._field(b, e, "color", "color", t(P + "color"))
            if k == "text":
                for key in ("bold", "italic", "underline"): self._field(b, e, key, "bool", t(P + key))
                self._field(b, e, "align", "choice", t(P + "align"), (("left", "center", "right", "justify"), "al_"))
                self._field(b, e, "spacing", "num", t(P + "spacing"), (0.8, 3, 0.05))
                self._field(b, e, "font", "font", t(P + "font"))
            if k == "table": self._field(b, e, "head", "color", t(P + "head_color")); self._field(b, e, "fill", "color", t(P + "fill_color"))
            if k == "shape":
                sk = e.get("shape", "rect"); self._field(b, e, "shape", "choice", t(P + "shape"), (pc.SHAPES, "shp_")); self._field(b, e, "color", "color", t(P + "color"))
                if sk == "rect": self._field(b, e, "radius", "num", t(P + "radius"), (0, 50, 1))
                if sk not in ("line", "arrow"):
                    self._grad_row(b, e)
                    if e.get("color2"): self._field(b, e, "color2", "color", t(P + "color2")); self._field(b, e, "grad", "num", t(P + "grad_angle"), (0, 360, 5))
                    self._field(b, e, "outline", "color", t(P + "outline"))
                self._field(b, e, "outline_w", "num", t(P + "outline_w"), (0, 10, 0.1))
            if k in ("shape", "image", "text"):
                self._field(b, e, "opacity", "num", t(P + "opacity"), (0, 100, 5)); self._field(b, e, "shadow", "bool", t(P + "shadow"))
            self._field(b, e, "link", "entry", t(P + "link")); self._field(b, e, "everywhere", "bool", t(P + "everywhere"))
            self._field(b, e, "anim", "choice", t(P + "anim"), (pc.ANIMS, "an_"))
            self._field(b, e, "delay", "num", t(P + "delay"), (0, 600, 0.1)); self._field(b, e, "dur", "num", t(P + "dur"), (0.1, 30, 0.1))
            self._field(b, e, "emph", "choice", t(P + "emph"), (pc.EMPHS, "em_"))
            self._field(b, e, "emph_delay", "num", t(P + "emph_delay"), (0, 600, 0.1)); self._field(b, e, "emph_dur", "num", t(P + "emph_dur"), (0.1, 30, 0.1))
            self._field(b, e, "out", "choice", t(P + "out"), (pc.ANIMS, "out_"))
            self._field(b, e, "out_delay", "num", t(P + "out_delay"), (0, 600, 0.1)); self._field(b, e, "out_dur", "num", t(P + "out_dur"), (0.1, 30, 0.1))
        elif self.sel:
            self._el_box.append(Gtk.Label(label=tf(P + "selected", len(self.sel)), xalign=0))
        self._lock = False

    def _grad_row(self, box, e):
        """Interrupteur du dégradé : seconde couleur absente = remplissage uni."""
        row = Gtk.Box(spacing=8); row.append(Gtk.Label(label=t(P + "gradient"), xalign=0, hexpand=True))
        sw = Gtk.Switch(valign=Gtk.Align.CENTER, active=bool(e.get("color2")))
        def toggled(s, _p):
            if self._lock: return
            self._set(e, "color2", (e.get("color2") or "#ffffff") if s.get_active() else "")
            GLib.idle_add(self._el_fields)
        sw.connect("notify::active", toggled); row.append(sw); box.append(row)

    # ── texte riche et grille de données ─────────────────────────────────────────────────────────────────────────────────────
    def _text_editor(self, box, e):
        """Saisie visuelle : on sélectionne des mots puis gras, italique, souligné, couleur ou taille ; puces et numéros par ligne."""
        bar = Gtk.Box(spacing=2); box.append(bar)
        tv = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, top_margin=4, bottom_margin=4, left_margin=4, right_margin=4); buf = tv.get_buffer(); self._editor = tv
        def tag(key, val):
            name = f"{key}={val}"; found = buf.get_tag_table().lookup(name)
            if found: return found
            props = {"b": {"weight": 700 if val else 400}, "i": {"style": Pango.Style.ITALIC if val else Pango.Style.NORMAL},
                     "u": {"underline": Pango.Underline.SINGLE if val else Pango.Underline.NONE},
                     "c": {"foreground": val}, "s": {"scale": float(val) / max(1.0, e["size"]) if key == "s" else 1.0}}[key]
            made = buf.create_tag(name, **props); made.gy = (key, val)
            return made
        def load():
            prev, self._lock = self._lock, True; buf.set_text(e["text"])
            for a, b, st in e.get("spans", []):
                for key, val in st.items():
                    buf.apply_tag(tag(key, val), buf.get_iter_at_offset(a), buf.get_iter_at_offset(b))
            self._lock = prev
        def sync(*_):
            if self._lock: return
            text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True); styles = []; it = buf.get_start_iter()
            for _i in range(len(text)):
                styles.append(dict(g.gy for g in it.get_tags() if hasattr(g, "gy"))); it.forward_char()
            e["text"] = text; e["spans"] = pe.to_spans(styles)
            row = self._els.get_row_at_index(self.sel[0]) if self.sel else None
            if row is not None: row.get_child().set_label(self.el_label(e))
            self.commit(tag=(id(e), "text"))
        def style(key, val, whole):
            bounds = buf.get_selection_bounds()
            if not bounds:  # sans sélection : toute la zone
                e[whole] = val; e["spans"] = pe.set_style(e["text"], e.get("spans"), 0, len(e["text"]), key, None)
                return GLib.idle_add(lambda: (self.commit(fields=True), False)[1])
            a, b = bounds; old = []
            buf.get_tag_table().foreach(lambda g: old.append(g) if getattr(g, "gy", ("",))[0] == key else None)
            for g in old: buf.remove_tag(g, a, b)
            buf.apply_tag(tag(key, val), a, b); sync()
        def toggle(key, whole):
            bounds = buf.get_selection_bounds()
            cur = pe.char_styles(e["text"], e.get("spans"))[bounds[0].get_offset()].get(key, e.get(whole)) if bounds else e.get(whole)
            style(key, not cur, whole)
        def lists(kind):
            bounds = buf.get_selection_bounds()
            a, b = (x.get_offset() for x in bounds) if bounds else (buf.props.cursor_position,) * 2
            e["text"], e["spans"] = pe.toggle_list(e["text"], e.get("spans"), a, b, kind); load(); self.commit()
        for key, cb in (("pres_bold", lambda: toggle("b", "bold")), ("pres_italic", lambda: toggle("i", "italic")), ("pres_underline", lambda: toggle("u", "underline")),
                        ("pres_bullets", lambda: lists("bullet")), ("pres_numbers", lambda: lists("number"))):
            btn = icon_button(key); btn.connect("clicked", lambda _b, f=cb: f()); bar.append(btn)
        col = _color_button(e["color"], lambda v: style("c", v, "color")); col.set_tooltip_text(t(P + "sel_color")); bar.append(col)
        size = Gtk.SpinButton.new_with_range(1, 40, 0.5); size.set_digits(1); size.set_value(e["size"]); size.set_tooltip_text(t(P + "sel_size"))
        size.connect("value-changed", lambda w: style("s", w.get_value(), "size")); bar.append(size)
        load(); buf.connect("changed", sync)
        keys = Gtk.EventControllerKey()
        def pressed(_c, val, _code, mods):
            act = {Gdk.KEY_b: ("b", "bold"), Gdk.KEY_i: ("i", "italic"), Gdk.KEY_u: ("u", "underline")}.get(Gdk.keyval_to_lower(val))
            if mods & Gdk.ModifierType.CONTROL_MASK and act:
                toggle(*act); return True
            return False
        keys.connect("key-pressed", pressed); tv.add_controller(keys)
        box.append(Gtk.ScrolledWindow(child=tv, min_content_height=110, css_classes=["pres-text-input"]))

    def _grid_editor(self, box, e):
        """Cases d'un tableau ou données d'un graphique (1re ligne : séries, 1re colonne : catégories)."""
        if e["kind"] == "chart": box.append(Gtk.Label(label=t(P + "chart_help"), xalign=0, wrap=True))
        grid = Gtk.Grid(row_spacing=2, column_spacing=2)
        current = [0, 0]
        def changed(w, i, j):
            e["rows"][i][j] = w.get_text(); self.commit(tag=(id(e), i, j))
        for i, row in enumerate(e["rows"]):
            for j, v in enumerate(row):
                w = Gtk.Entry(text=str(v), width_chars=7); w.connect("changed", changed, i, j)
                focus = Gtk.EventControllerFocus(); focus.connect("enter", lambda _c, a=i, b=j: current.__setitem__(slice(None), (a, b))); w.add_controller(focus); grid.attach(w, j, i, 1, 1)
        box.append(Gtk.ScrolledWindow(child=grid, min_content_height=110, propagate_natural_height=True, max_content_height=260))
        bar = Gtk.Box(spacing=2); box.append(bar)
        if e["kind"] == "table": self._cell_tools(box, e, current)
        def change(dr, dc):
            pe.grid_resize(e["rows"], dr, dc)
            for key in [k for k in e.get("cells", {}) if int(k.split(",")[0]) >= len(e["rows"]) or int(k.split(",")[1]) >= len(e["rows"][0])]:
                del e["cells"][key]
            GLib.idle_add(lambda: (self.commit(fields=True), False)[1])
        for key, dr, dc in (("pres_row_add", 1, 0), ("pres_row_del", -1, 0), ("pres_col_add", 0, 1), ("pres_col_del", 0, -1)):
            btn = icon_button(key); btn.connect("clicked", lambda _b, a=dr, c=dc: change(a, c)); bar.append(btn)

    def _cell_tools(self, box, e, current):
        """Mise en forme de la case où l'on écrit, de sa ligne ou de sa colonne."""
        box.append(Gtk.Label(label=t(P + "cell_help"), xalign=0, wrap=True))
        scope = Gtk.DropDown.new_from_strings([t(P + "sc_" + x) for x in ("cell", "row", "col")]); box.append(scope)
        def apply(key=None, value=None):
            if self._lock: return
            i, j = min(current[0], len(e["rows"]) - 1), min(current[1], len(e["rows"][0]) - 1)
            pe.style_cells(e, i, j, ("cell", "row", "col")[scope.get_selected()], key, value); self.commit()
        def flip(key):
            apply(key, not pe.cell_style(e, *current)[key])
        bar = Gtk.Box(spacing=2); box.append(bar)
        for key, tip, value in (("fill", "fill_color", e["fill"]), ("color", "color", e["color"])):
            w = _color_button(value, lambda v, k=key: apply(k, v)); w.set_tooltip_text(t(P + tip)); bar.append(w)
        for key, cb in (("pres_bold", lambda: flip("b")), ("pres_italic", lambda: flip("i")), ("pres_al_left", lambda: apply("align", "left")),
                        ("pres_al_hcenter", lambda: apply("align", "center")), ("pres_al_right", lambda: apply("align", "right")), ("pres_clear", apply)):
            btn = icon_button(key); btn.connect("clicked", lambda _b, f=cb: f()); bar.append(btn)

    def _redraw(self):
        self._hold = None   # tout redessin (édition, autre diapositive, fin de lecture) annule la position de pause
        self._canvas.area.queue_draw()
        if self._play: return
        try:
            self._rs = self._canvas.render_scale(); self._canvas.show_image(pc.render_frame(self.deck, self.si, self.time(), self._rs))
        except ImportError:
            self._missing_warn()
        except Exception:
            journaliser_erreur()   # jamais d'aperçu vide sans trace : l'erreur est écrite dans logs/studio.log

    def _set(self, obj, key, val):
        if self._lock or obj.get(key) == val: return
        obj[key] = val; self._dirty((id(obj), key))
        if obj is self.sl and key in ("hidden", "section"):
            GLib.idle_add(self._refresh_slides)
        if obj is self.sl and key == "duration":
            self._scrub_sync(self.time())
        if key == "path" and self.sel:
            row = self._els.get_row_at_index(self.sel[0])
            if row is not None: row.get_child().set_label(self.el_label(obj))
        self._redraw(); self._thumb(self.si); self._timeline.refresh()

    def _field(self, box, obj, key, kind, label, arg=None):
        """Une ligne de réglage liée à obj[key] : le widget est choisi selon le type (nombre, couleur, liste, interrupteur, texte, fichier, police)."""
        row = Gtk.Box(spacing=8); v = obj.get(key); lab = Gtk.Label(label=label, xalign=0, hexpand=True)
        if kind == "num":
            w = Gtk.SpinButton.new_with_range(*arg); w.set_digits(2 if arg[2] < 0.1 else 1 if arg[2] < 1 else 0); w.set_value(v or 0); w.connect("value-changed", lambda s: self._set(obj, key, s.get_value()))
        elif kind == "color":
            w = _color_button(v or self.deck["bg"], lambda c: self._set(obj, key, c))
        elif kind == "choice":
            vals, pre = arg; w = Gtk.DropDown.new_from_strings([t(P + pre + x) for x in vals]); w.set_selected(vals.index(v) if v in vals else 0)
            w.connect("notify::selected", lambda d, _p: self._set(obj, key, vals[d.get_selected()]))
        elif kind == "entry":
            w = Gtk.Entry(text=v or "", placeholder_text="https://…", width_chars=18); w.connect("changed", lambda s: self._set(obj, key, s.get_text().strip()))
        elif kind == "bool":
            w = Gtk.Switch(valign=Gtk.Align.CENTER, active=bool(v)); w.connect("notify::active", lambda s, _p: self._set(obj, key, s.get_active()))
        elif kind == "font":
            w = Gtk.FontDialogButton(dialog=Gtk.FontDialog())
            if v: w.set_font_desc(Pango.FontDescription.from_string(v))
            w.connect("notify::font-desc", lambda b, _p: self._set(obj, key, (b.get_font_desc().get_family() or "") if b.get_font_desc() else ""))
        else:  # file : image
            w = icon_button("pres_pick_image", label=Path(v).name if v else t(P + "choose")); _wl = w.get_child().get_last_child()
            w.connect("clicked", lambda b, _wl=_wl: self._pick("open", t(P + "image_file"), _IMAGES, lambda p: (_wl.set_label(Path(p).name), self._set(obj, key, p))))
        row.append(lab); row.append(w); box.append(row)

    # ── diapositives et éléments ─────────────────────────────────────────────────────────────────────────────────────────────
    def _on_slide_sel(self, _lb, row):
        if self._lock or row is None or row.get_index() == self.si: return
        self.si = row.get_index(); self._slide_changed()

    def _on_el_sel(self, *_):
        if self._lock: return
        chosen = [r.get_index() for r in self._els.get_selected_rows()]
        GLib.idle_add(lambda: (self.select(chosen), False)[1])

    def _slide_add(self, *_):
        s = pc.new_slide(); s["duration"] = self.sl["duration"]; s["transition"] = self.sl["transition"]
        self.deck["slides"].insert(self.si + 1, s); self.si += 1; self._dirty(); self._refresh_slides(); self._slide_changed()

    def _slide_dup(self, *_):
        self.deck["slides"].insert(self.si + 1, copy.deepcopy(self.sl)); self.si += 1; self._dirty(); self._refresh_slides(); self._slide_changed()

    def _slide_move(self, d):
        local = self.time()
        self.si = _move(self.deck["slides"], self.si, d); self._dirty(); self._refresh_slides(); self._scrub_sync(local)

    def _slide_del(self, *_):
        if len(self.deck["slides"]) > 1:
            del self.deck["slides"][self.si]; self.si = min(self.si, len(self.deck["slides"]) - 1); self._dirty(); self._refresh_slides(); self._slide_changed()

    def _el_add(self, kind):
        self.els.append(pc.new_element(kind, t(P + "default_text"))); self.sel = [len(self.els) - 1]; self.set_time(self.sl["duration"])
        self.commit(rows=True)

    def _el_move(self, d):
        if self.sel:
            self.sel = pe.reorder(self.els, pe.expand(self.els, self.sel), d); self.commit(rows=True)

    def _el_del(self, *_):
        ids = pe.expand(self.els, self.sel)
        if ids:
            for i in reversed(ids): del self.els[i]
            self.sel = []; self.commit(rows=True)

    def do(self, action):
        """Commandes de la barre d'outils et du clavier."""
        if self.playing: return
        els = self.els; ids = pe.expand(els, self.sel)
        if action in ("undo", "redo"):
            return self._history(-1 if action == "undo" else 1)
        if action in ("copy", "cut"):
            _CLIP[:] = ["els", pe.copy_elements(els, ids)] if ids else ["slide", copy.deepcopy(self.sl)]
            if action == "cut":
                return self._el_del() if ids else self._slide_del()
            return
        if action == "paste":
            if _CLIP[0] == "slide":
                self.deck["slides"].insert(self.si + 1, copy.deepcopy(_CLIP[1])); self.si += 1; self._dirty(); self._refresh_slides(); return self._slide_changed()
            self.sel = pe.paste(els, _CLIP[1])
        elif action == "duplicate":
            if not ids: return self._slide_dup()
            self.sel = pe.paste(els, pe.copy_elements(els, ids))
        elif action == "group": self.sel = pe.group(els, ids)
        elif action == "ungroup": pe.ungroup(els, ids)
        elif action in ("front", "back"): return self._el_move(2 if action == "front" else -2)
        elif ids: pe.align(els, ids, action)
        self.commit(rows=True)

    def _nudge(self, dx, dy, step):
        ids = self.sel; box = pe.bbox(self.els, ids)
        pe.place(self.els, ids, box, (box[0] + dx * step, box[1] + dy * step, *box[2:]))
        self.commit(fields=True, tag="nudge")

    def _on_key(self, _c, val, _code, mods):
        ctrl = bool(mods & Gdk.ModifierType.CONTROL_MASK); shift = bool(mods & Gdk.ModifierType.SHIFT_MASK); k = Gdk.keyval_to_lower(val)
        if ctrl and k == Gdk.KEY_s:
            self._save(); return True
        if val == Gdk.KEY_F5:   # diaporama plein écran
            self._start_show(current=shift); return True
        if val == Gdk.KEY_F11:   # plein écran de la fenêtre du studio
            self.unfullscreen() if self.is_fullscreen() else self.fullscreen(); return True
        if ctrl and val in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add, Gdk.KEY_minus, Gdk.KEY_underscore, Gdk.KEY_KP_Subtract, Gdk.KEY_0, Gdk.KEY_KP_0):   # zoom du canevas
            if val in (Gdk.KEY_0, Gdk.KEY_KP_0): self._canvas.fit()
            else: self._canvas.zoom_by(1.25 if val in (Gdk.KEY_plus, Gdk.KEY_equal, Gdk.KEY_KP_Add) else 1 / 1.25)
            return True
        focus = self.get_focus()
        if self.playing or mods & Gdk.ModifierType.ALT_MASK or isinstance(focus, (Gtk.Text, Gtk.TextView)):
            return False  # pendant une saisie, les raccourcis restent ceux du champ
        if ctrl:
            act = {Gdk.KEY_z: "redo" if shift else "undo", Gdk.KEY_y: "redo", Gdk.KEY_c: "copy", Gdk.KEY_x: "cut", Gdk.KEY_v: "paste", Gdk.KEY_d: "duplicate",
                   Gdk.KEY_g: "ungroup" if shift else "group"}.get(k)
            if act: self.do(act)
            elif k == Gdk.KEY_a: self.select(range(len(self.els)))
            else: return False
            return True
        if val in (Gdk.KEY_Delete, Gdk.KEY_BackSpace):
            if self.sel: self._el_del()
            elif focus is not None and (focus is self._slides or focus.is_ancestor(self._slides)): self._slide_del()
            return True
        if val == Gdk.KEY_Escape:
            self.select([]); return True
        if val in (Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
            i = self.si + (1 if val == Gdk.KEY_Page_Down else -1)
            if 0 <= i < len(self.deck["slides"]): self._slides.select_row(self._slides.get_row_at_index(i))
            return True
        if val in (Gdk.KEY_less, Gdk.KEY_greater):   # < et > : diapositive précédente / suivante, avec ou sans sélection
            i = self.si + (1 if val == Gdk.KEY_greater else -1)
            if 0 <= i < len(self.deck["slides"]): self._slides.select_row(self._slides.get_row_at_index(i))
            return True
        if not self.sel and not isinstance(focus, (Gtk.Scale, Gtk.ToggleButton)) and val in (Gdk.KEY_Home, Gdk.KEY_End, Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_Up, Gdk.KEY_Down):
            n = len(self.deck["slides"]); i = {Gdk.KEY_Home: 0, Gdk.KEY_End: n - 1}.get(val, self.si + (1 if val in (Gdk.KEY_Right, Gdk.KEY_Down) else -1))   # sans sélection : les touches parcourent les diapositives
            if 0 <= i < n: self._slides.select_row(self._slides.get_row_at_index(i))
            return True
        if val in _ARROWS and self.sel and not isinstance(focus, (Gtk.Scale, Gtk.ToggleButton)):
            self._nudge(*_ARROWS[val], 5 if shift else 0.5); return True
        return False

    def _on_format(self, d, _p):
        if self._lock: return
        self.deck["format"] = list(pc.FORMATS)[d.get_selected()]; self._dirty(); self._refresh_slides(); self._redraw()

    def _on_fps(self, s):
        if not self._lock: self.deck["fps"] = int(s.get_value()); self._dirty()

    def _set_audio(self, p):
        self.deck["audio"] = p; self._dirty(); self._audio_label()

    def _pick_audio(self, *_):
        self._pick("open", t(P + "audio"), _AUDIO, self._set_audio)

    # ── voix de la diapositive : importée (toute extension) ou enregistrée ; entendue seulement en lecture complète et dans le MP4 ─────────
    def _voice_row(self, box):
        slide = self.sl; v = slide.get("voice") or ""
        box.append(Gtk.Label(label=t(P + "voice"), xalign=0, wrap=True))
        row = Gtk.Box(spacing=4); box.append(row)
        info = tf(P + "voice_info", Path(v).name, f"{pc.voice_seconds(v):.1f}") if v and Path(v).is_file() else (t(P + "voice_gone") if v else t(P + "voice_none"))
        row.append(Gtk.Label(label=info, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE))
        for key, cb in (("pres_voice_import", self._voice_pick), ("pres_voice_rec", self._voice_record), ("delete", lambda *_: self._voice_set(slide, "", 0.0))):
            b = icon_button(key); b.connect("clicked", cb); row.append(b)

    def _voice_dir(self):
        return work_subdir("presentation_voix")

    def _voice_pick(self, *_):
        slide = self.sl; dest = self._voice_dir()   # aucune liste d'extensions : tout fichier audio (ou vidéo, on garde le son) est accepté
        self._pick("open", t(P + "voice_import"), None, lambda src: self._bg(lambda: pc.voice_import(src, dest), self._voice_done(slide)))

    def _voice_record(self, *_):
        if not pv.available(): return self._toast(tf(P + "missing", "pyaudio"))
        slide = self.sl; dest = self._voice_dir()
        pv.VoiceRecorder(self, lambda data, rate: self._bg(lambda: pc.voice_save_pcm(data, rate, dest), self._voice_done(slide))).present()

    def _voice_done(self, slide):
        def done(r, err):
            if err is None: self._voice_set(slide, *r)
            elif isinstance(err, pc.Missing): self._toast(tf(P + "missing", str(err)))
            else: self._toast(tf(P + "error", str(err)))
        return done

    def _voice_set(self, slide, path, secs):
        """Attache (ou retire) la voix ; une diapositive plus courte que sa voix est allongée pour ne pas la couper."""
        if slide not in self.deck["slides"]: return   # diapositive supprimée pendant la conversion
        slide["voice"] = path; note = ""
        if secs + 0.3 > slide["duration"]:
            slide["duration"] = math.ceil((secs + 0.3) * 2) / 2; note = tf(P + "voice_longer", f"{slide['duration']:.1f}")
        self._dirty()
        if slide is self.sl: self._slide_changed()
        else: self._scrub_sync(self.time())   # la durée totale a changé : la barre se recale
        self._timeline.refresh(); self._thumb(self.deck["slides"].index(slide))
        if note: self._toast(note)

    # ── lecture de l'aperçu ──────────────────────────────────────────────────────────────────────────────────────────────────
    def _toggle_play(self, *_):
        if self._play:
            GLib.source_remove(self._play); return self._stop_play(pause=True)
        hold, self._hold = self._hold, None   # reprise après une pause : on repart de l'image où l'on s'était arrêté, pas du début de la diapositive
        self._tg = hold if hold is not None and hold < pc.duration(self.deck) - 0.05 else sum(s["duration"] for s in self.deck["slides"][:self.si])
        self._vsi = -1; self._btn_play.set_icon_name("media-playback-pause-symbolic"); self._tlast = time.monotonic()
        self._play = GLib.timeout_add(66, self._tick); self._canvas.area.queue_draw()

    def _voice_stop(self):
        m, self._vm, self._vsi = self._vm, None, -1
        if m is not None:
            try: m.pause()
            except Exception: pass

    def _voice_sync(self):
        """Voix de la diapositive en cours : lancée au passage d'une diapositive à l'autre (ou au point de départ de la lecture), jamais en édition."""
        acc, si = 0.0, len(self.deck["slides"]) - 1
        for i, sl in enumerate(self.deck["slides"]):
            if self._tg < acc + sl["duration"]: si = i; break
            acc += sl["duration"]
        if si == self._vsi: return
        self._voice_stop(); self._vsi = si; v = self.deck["slides"][si].get("voice")
        if not (v and Path(v).is_file()): return
        try:
            m = Gtk.MediaFile.new_for_filename(v); off = self._tg - acc
            if off > 0.05:   # lecture lancée au milieu de la diapositive : on rejoint la voix au bon endroit
                def seek(*_):
                    if m.get_prepared() and not getattr(m, "_gs_seeked", False): m._gs_seeked = True; m.seek(int(off * 1e6))
                m.connect("notify::prepared", seek); seek()
            m.play(); self._vm = m
        except Exception:
            self._vm = None   # pas de lecteur audio GTK : la lecture reste muette, l'export MP4 n'en dépend pas

    def _stop_play(self, pause=False):
        self._voice_stop(); self._play = 0; self._btn_play.set_icon_name("media-playback-start-symbolic")
        if not pause: self._scrub_sync(); return self._redraw()   # fin de lecture : la barre revient à la diapositive sélectionnée
        self._canvas.area.queue_draw()
        try:   # pause : l'image reste celle de l'instant courant (pas de retour à la 1re image)
            self._canvas.show_image(pc.frame_at(self.deck, self._tg, self._rs)); self._hold = self._tg
        except ImportError:
            self._redraw()

    def _tick(self):
        now = time.monotonic(); self._tg += min(now - self._tlast, 0.5); self._tlast = now   # horloge réelle : un rendu lent ne ralentit plus la lecture ni ne la décale de la voix
        self._voice_sync()
        prev, self._lock = self._lock, True; self._scrub.set_value(min(self._tg, self._scrub.get_adjustment().get_upper())); self._lock = prev   # la barre avance avec la lecture
        if self._tg >= pc.duration(self.deck):
            self._stop_play(); return False
        try:
            self._canvas.show_image(pc.frame_at(self.deck, self._tg, self._rs))
        except ImportError:
            self._stop_play(); self._missing_warn(); return False
        return True

    # ── fichiers : ouvrir, enregistrer, exporter ─────────────────────────────────────────────────────────────────────────────
    def _pick(self, mode, title, exts, cb, name=""):
        dlg = Gtk.FileDialog(title=title); st = self._start() or GS_ROOT_DIR
        if st and Path(str(st)).is_dir(): dlg.set_initial_folder(Gio.File.new_for_path(str(st)))
        if exts and mode != "folder":
            flt = Gtk.FileFilter(); flt.set_name(", ".join("*." + e for e in exts))
            for e in exts: flt.add_suffix(e)
            ls = Gio.ListStore.new(Gtk.FileFilter); ls.append(flt); dlg.set_filters(ls); dlg.set_default_filter(flt)
        if name: dlg.set_initial_name(name)
        meth = {"open": ("open", "open_finish"), "save": ("save", "save_finish"), "folder": ("select_folder", "select_folder_finish")}[mode]
        def _done(d, res):
            try:
                f = getattr(d, meth[1])(res)
            except GLib.Error:
                return  # annulé
            if f and f.get_path(): cb(f.get_path())
        getattr(dlg, meth[0])(self, None, _done)

    def _confirm(self, cb):
        """Modifications non enregistrées : enregistrer, abandonner ou annuler avant d'agir."""
        if not self.modified: return cb()
        dlg = Adw.MessageDialog(transient_for=self, heading=t(P + "discard_title"), body=t(P + "discard_body"))
        for r in ("cancel", "discard", "save"): dlg.add_response(r, t(P + r))
        dlg.set_response_appearance("discard", Adw.ResponseAppearance.DESTRUCTIVE); dlg.set_response_appearance("save", Adw.ResponseAppearance.SUGGESTED); dlg.set_close_response("cancel")
        dlg.connect("response", lambda _d, r: cb() if r == "discard" else (self._save(cb) if r == "save" else None)); dlg.present()

    def _on_close(self, *_):
        if self._play: GLib.source_remove(self._play); self._play = 0
        self._voice_stop()
        if self._closing or not self.modified: return False
        self._confirm(lambda: (setattr(self, "_closing", True), self.close())); return True

    def _new(self, *_):
        def go():
            self.deck = pc.new_deck(self.deck["format"]); self.path = None; self.modified = False; self._starter(); self._reload_all()
        self._confirm(go)

    def _load(self, p) -> bool:
        """Lit un .gspres, ou un .pptx (importé : textes, images, formes, animations d'entrée, transitions ; le reste est signalé)."""
        try:
            if str(p).lower().endswith(".pptx"):
                if pc.missing(pptx=True): raise pc.Missing(", ".join(pc.missing(pptx=True)))
                self.deck, lost = pc.import_pptx(p, work_subdir("temp", "pptx_" + Path(p).stem))
                if lost: self._toast(tf(P + "import_lost", lost))
            else:
                self.deck = pc.load(p)
            self.path = Path(p); self.modified = False
            return True
        except pc.Missing as e:
            self._toast(tf(P + "missing", str(e)))
        except Exception as e:
            self._toast(tf(P + "error", str(e)))
        return False

    def _open(self, *_):
        self._confirm(lambda: self._pick("open", t(P + "open"), ("gspres", "pptx"), lambda p: self._load(p) and self._reload_all()))

    def _save(self, after=None):
        def write(p):
            p = Path(p)
            if p.suffix.lower() not in (".gspres", ".pptx"): p = p.with_name(p.name + ".gspres")
            try:
                if p.suffix.lower() == ".pptx":  # enregistrement direct dans le PowerPoint ouvert ; l'original est gardé une fois en .original.pptx
                    if pc.missing(pptx=True): raise pc.Missing(", ".join(pc.missing(pptx=True)))
                    bak = p.with_name(p.stem + ".original.pptx")
                    if p.exists() and not bak.exists(): shutil.copy2(p, bak)
                    pc.export_pptx(self.deck, p)
                else:
                    pc.save(self.deck, p)
                self.path = p; self.modified = False; self._title()
            except pc.Missing as e:
                return self._toast(tf(P + "missing", str(e)))
            except Exception as e:
                return self._toast(tf(P + "error", str(e)))
            if after: after()
        if self.path: return write(self.path)
        self._pick("save", t(P + "save"), ("gspres",), write, "presentation.gspres")

    def _bg(self, work, done):
        def run():
            try:
                r, err = work(), None
            except BaseException as e:
                r, err = None, e
            GLib.idle_add(done, r, err)
        threading.Thread(target=run, daemon=True).start()

    def _export(self, kind):
        miss = pc.missing(pptx=(kind == "pptx"))
        if miss: return self._toast(tf(P + "missing", ", ".join(miss)))
        deck = copy.deepcopy(self.deck); base = self.path.stem if self.path else "presentation"
        def finish(out):
            def done(_r, err):
                if err is None: self._toast(tf(P + "exported", str(out)))
                elif isinstance(err, pc.Missing): self._toast(tf(P + "missing", str(err)))
                else: self._toast(tf(P + "error", str(err)))
            return done
        if kind == "images":
            self._pick("folder", t(P + "export_images"), None, lambda p: self._bg(lambda: pc.export_images(deck, Path(p) / base), finish(Path(p) / base)))
        elif kind == "pdf":
            self._pick("save", t(P + "export_pdf"), ("pdf",), lambda p: self._bg(lambda: pc.export_pdf(deck, p), finish(p)), base + ".pdf")
        elif kind == "pptx":
            self._pick("save", t(P + "export_pptx"), ("pptx",), lambda p: self._bg(lambda: pc.export_pptx(deck, p), finish(p)), base + ".pptx")
        else:
            self._pick("save", t(P + "export_mp4"), ("mp4",), lambda p: self._export_mp4(deck, p), base + ".mp4")

    def _export_mp4(self, deck, out):
        win = Gtk.Window(modal=True, transient_for=self, title=t(P + "rendering"), default_width=380, resizable=False)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10); _margins(box, 14); win.set_child(box)
        bar = Gtk.ProgressBar(show_text=True); stop = icon_button("pres_stop", label=t(P + "stop")); box.append(bar); box.append(stop)
        flag = {"stop": False}; stop.connect("clicked", lambda *_: flag.update(stop=True)); win.connect("close-request", lambda *_: (flag.update(stop=True), True)[1])
        def prog(a, b): GLib.idle_add(bar.set_fraction, a / b)
        def done(_r, err):
            win.destroy()
            if err is None: self._toast(tf(P + "exported", str(out)))
            elif isinstance(err, pc.Cancelled): Path(out).unlink(missing_ok=True); self._toast(t(P + "cancelled"))
            elif isinstance(err, pc.Missing): self._toast(tf(P + "missing", str(err)))
            else: self._toast(tf(P + "error", str(err)))
        win.present(); self._bg(lambda: pc.export_mp4(deck, out, prog, lambda: flag["stop"]), done)


def open_studio(app, path=None, *_):
    """Ouverture depuis la barre d'activité ou l'explorateur (.gspres) ; dossier proposé = projet ouvert, sinon dossier de travail."""
    start = lambda: app.project_root or load_config().get("work_dir") or GS_ROOT_DIR
    PresentationStudio(app.win, Path(path) if path else None, app._show_toast, start).present()
