"""block_fiche_dialog — « Fiche » d'UN bloc de l'éditeur : uniquement ses informations (identité, position, signature, paramètres, appels, complexité,
utilisation dans le projet ; Python, JS, C/C++, shell, CSS, HTML/gabarits). L'analyse (block_fiche.analyser) est pure ; ce module ne fait que l'afficher. Tout texte passe par t()/tf()
(catalogues i18n_defaults/*.json, clés « widgets/block_fiche_dialog.py:… »). « Où est-il utilisé ? » ne tourne qu'à la demande, sur un thread d'arrière-plan."""
from __future__ import annotations
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, Pango
from ..i18n import t, tf, t_const
from ..config import set_margins, enable_window_controls
from ..async_utils import run_async
from ..block_fiche import analyser
from ..fiche_fichier import usages as chercher_usages
from .file_panel.fiche_dialog import _lang_text, _hit_how_text

K = "widgets/block_fiche_dialog.py:"
_FX = "widgets/file_panel/fiche_dialog.py:"   # textes déjà traduits de la fiche de fichier (recherche d'utilisations)


def _type_text(code: str) -> str:
    v = t(K + "type_" + code)
    return code.upper() if v == K + "type_" + code else v


def _lines_fmt(a, b) -> str:
    return "—" if a is None else (str(a) if b in (None, a) else tf(K + "lines_fmt", a, b))


class BlockFicheDialog(Gtk.Window):
    def __init__(self, parent, block: dict, file_ext: str = "", root=None, path=None):
        super().__init__()
        if parent:
            self.set_transient_for(parent)
        self.set_default_size(640, 720)
        enable_window_controls(self, t(K + "window_title"))
        self.root = Path(root) if root else None
        self.path = Path(path) if path else None
        self.d = analyser(block, file_ext)
        self._name = t_const(block.get("name", ""), "parser.py")   # noms de blocs du parseur : traduits à l'affichage
        self._summary: list[str] = []

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        self.set_child(box)
        top = Gtk.Box(spacing=6)
        title = " ".join(x for x in (self.d["hid"], self._name) if x) or _type_text(self.d["type"])
        top.append(Gtk.Label(label=title, xalign=0, hexpand=True, wrap=True, wrap_mode=Pango.WrapMode.CHAR, selectable=True, css_classes=["title-3"]))
        btn = Gtk.Button(icon_name="edit-copy-symbolic", tooltip_text=t(K + "btn_copy"), valign=Gtk.Align.CENTER, css_classes=["flat"])
        btn.connect("clicked", self._copy)
        top.append(btn)
        self.status = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        self.page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self.page, 4)
        for w in (top, Gtk.ScrolledWindow(child=self.page, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER), self.status):
            box.append(w)
        self._render()

    # ── briques d'affichage ───────────────────────────────────────────────────────────────────────────────────────────────
    def _heading(self, text):
        self._summary.append("")
        self._summary.append(text.upper())
        self.page.append(Gtk.Label(label=text, xalign=0, wrap=True, css_classes=["heading"]))

    def _note(self, text):
        self._summary.append(text)
        self.page.append(Gtk.Label(label=text, xalign=0, wrap=True, css_classes=["dim-label"]))

    def _rows(self, rows):
        """Tableau « libellé : valeur » ; les valeurs vides sont omises."""
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        for key, val in rows:
            if val in ("", None):
                continue
            row = Gtk.Box(spacing=12)
            set_margins(row, 8)
            row.append(Gtk.Label(label=key, xalign=0, css_classes=["dim-label"], width_chars=18))
            row.append(Gtk.Label(label=str(val), xalign=0, hexpand=True, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True))
            lb.append(row)
            self._summary.append(f"{key} : {val}")
        self.page.append(lb)

    def _lines(self, items, mono=True):
        """Liste de lignes (texte, détail grisé) ; mono = police à chasse fixe pour du code."""
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        for text, sub in items:
            row = Gtk.Box(spacing=8)
            set_margins(row, 6)
            row.append(Gtk.Label(label=text, xalign=0, hexpand=True, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, css_classes=["monospace"] if mono else []))
            if sub:
                row.append(Gtk.Label(label=sub, xalign=1, css_classes=["dim-label", "caption"]))
            lb.append(row)
            self._summary.append(f"  {text}" + (f"  ({sub})" if sub else ""))
        self.page.append(lb)

    # ── contenu ──────────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _render(self):
        d, py = self.d, self.d["py"]
        self._heading(t(K + "sec_identity"))
        self._rows([(t(K + "f_type"), _type_text(d["type"])), (t(K + "f_name"), self._name), (t(K + "f_id"), d["hid"]),
                    (t(K + "f_file"), self.path.name if self.path else ""), (t(K + "f_lang"), _lang_text(d["lang"])),
                    (t(K + "f_lines"), _lines_fmt(d["from"], d["to"])), (t(K + "f_count"), d["n_lines"]), (t(K + "f_chars"), d["n_chars"]),
                    (t(K + "f_blank"), d["n_blank"]), (t(K + "f_comments"), d["n_comments"])])
        if d.get("py_failed"):
            self._note(t(K + "partial"))
        if py and py["kind"] == "module" and py["imports"]:
            self._heading(tf(K + "sec_imports", len(py["imports"])))
            self._lines([(i, "") for i in py["imports"]])
        if py and py["kind"] in ("function", "class"):
            self._render_python(py)
        elif d.get("css"):
            self._render_css(d["css"])
        elif d.get("markup"):
            self._render_markup(d["markup"])
        elif not (py or d.get("css") or d.get("markup")) and d["first_line"]:
            self._heading(t(K + "sec_first"))
            self._lines([(d["first_line"], "")])
        self._render_usage()

    def _render_python(self, py):
        d = self.d
        if py["kind"] == "function":
            self._heading(t(K + "sec_signature"))
            self._rows([(t(K + "f_def"), py["ident"]), (t(K + "f_async"), t(K + "yes") if py["async"] else ""), (t(K + "f_returns"), py["returns"]),
                        (t(K + "f_line"), py["line"])])
            self._heading(tf(K + "sec_params", len(py["params"])))
            if not py["params"]:
                self._note(t(K + "no_params"))
            else:
                self._lines([(p["name"] + (f": {p['ann']}" if p["ann"] else "") + (f" = {p['default']}" if p["default"] else ""), t(K + "pk_" + p["kind"])) for p in py["params"]])
        else:
            self._heading(t(K + "sec_class"))
            self._rows([(t(K + "f_def"), py["ident"]), (t(K + "f_bases"), ", ".join(py["bases"])), (t(K + "f_line"), py["line"])])
            self._heading(tf(K + "sec_methods", len(py["methods"])))
            if not py["methods"]:
                self._note(t(K + "no_methods"))
            else:
                self._lines([(("async " if m["async"] else "") + m["name"], tf(K + "line_fmt", m["line"])) for m in py["methods"]])
        if py["decorators"]:
            self._heading(tf(K + "sec_decorators", len(py["decorators"])))
            self._lines([("@" + x, "") for x in py["decorators"]])
        self._heading(t(K + "sec_doc"))
        self._note(py["doc_first"] + (tf(K + "doc_more", py["doc_lines"]) if py["doc_lines"] > 1 else "") if py["doc_first"] else t(K + "no_doc"))
        self._heading(tf(K + "sec_calls", py["n_calls"]))
        if not py["calls"]:
            self._note(t(K + "no_calls"))
        else:
            self._lines([(name, f"×{n}" if n > 1 else "") for name, n in py["calls"]])
        self._heading(t(K + "sec_complexity"))
        self._rows([(t(K + "f_branches"), py["branches"]), (t(K + "f_depth"), py["depth"]), (t(K + "f_return_n"), py["returns_n"]), (t(K + "f_nested"), py["nested"])])

    def _counted(self, key, items):
        """Section « titre (n) » ; items = textes ou paires (texte, occurrences) ; omise si vide."""
        if items:
            self._heading(tf(K + key, len(items)))
            self._lines([(i, "") if isinstance(i, str) else (i[0], f"×{i[1]}" if i[1] > 1 else "") for i in items])

    def _render_css(self, c):
        self._heading(t(K + "sec_style"))
        self._rows([(t(K + "f_rules"), c["n_rules"]), (t(K + "f_props"), c["n_decl"]), (t(K + "f_important"), c["important"])])
        for key, items in (("sec_selectors", c["selectors"]), ("sec_css_props", c["props"]), ("sec_vars_def", c["vars_def"]), ("sec_vars_used", c["vars_used"]),
                           ("sec_colors", c["colors"]), ("sec_at_rules", c["at_rules"]), ("sec_urls", c["urls"])):
            self._counted(key, items)

    def _render_markup(self, m):
        for key, items in (("sec_tags", m["tags"]), ("sec_ids", m["ids"]), ("sec_classes", m["classes"]), ("sec_links", m["links"]),
                           ("sec_dj_tags", m["dj_tags"]), ("sec_dj_vars", m["dj_vars"])):
            self._counted(key, items)

    def _render_usage(self):
        py, rel = self.d["py"], self._rel()
        if not (py and py["kind"] in ("function", "class") and self.root and rel):
            return
        self._heading(t(K + "sec_usage"))
        res = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        btn = Gtk.Button(label=t(_FX + "explore_btn"), halign=Gtk.Align.START, css_classes=["suggested-action"])

        def _click(*_):
            btn.set_sensitive(False)
            res.append(Gtk.Label(label=t(_FX + "explore_busy"), xalign=0, css_classes=["dim-label"]))
            run_async(lambda: chercher_usages(self.root, rel, py["ident"], "", py["line"]), on_done=_done, on_error=lambda e: self.status.set_text(str(e)))

        def _done(data):
            c = res.get_first_child()
            while c is not None:
                nxt = c.get_next_sibling(); res.remove(c); c = nxt
            res.append(Gtk.Label(label=tf(_FX + "explore_head", data["total"], data["n_files"], data["scanned"]), xalign=0, wrap=True, css_classes=["heading"]))
            if not data["files"]:
                res.append(Gtk.Label(label=t(_FX + "explore_none"), xalign=0, css_classes=["dim-label"]))
            for f in data["files"]:
                how = t(_FX + "explore_linked") if f["linked"] else t(_FX + "explore_byname")
                res.append(Gtk.Label(label=f"{f['rel']}  —  {tf(_FX + 'explore_file_sub', len(f['hits']), how)}", xalign=0, wrap=True, css_classes=["caption"]))
                lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
                for h in f["hits"]:
                    lb.append(Gtk.Label(label=f"{h['line']} · {_hit_how_text(h['how'])} · {h['text']}", xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR,
                                        selectable=True, css_classes=["monospace", "caption"]))
                res.append(lb)
        btn.connect("clicked", _click)
        self.page.append(btn)
        self.page.append(res)

    def _rel(self) -> str:
        if not (self.root and self.path):
            return ""
        try:
            return self.path.resolve().relative_to(self.root.resolve()).as_posix()
        except ValueError:
            return ""

    def _copy(self, *_):
        Gdk.Display.get_default().get_clipboard().set("\n".join(self._summary).strip())
        self.status.set_text(t(K + "copied"))
