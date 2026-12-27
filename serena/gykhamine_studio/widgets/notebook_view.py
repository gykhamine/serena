"""Notebook natif : l'interface de Jupyter Notebook (cellules code/Markdown, In [n]/Out [n], modes commande/édition, raccourcis, sorties
texte/images/graphiques/tableaux) dans GTK, sur des fichiers .ipynb ordinaires. Aucun serveur : un noyau ipykernel par notebook.
Tout le fond (fichier, noyau, Markdown, exports PDF/DOCX) est dans notebook_core.py, partagé avec les exports."""
from __future__ import annotations
import copy, re, threading
from ..popover_borne import borner_popover
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gdk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Gdk, GLib, Gio, Pango, GtkSource
from .. import notebook_core as nbc
from ..config import enable_window_controls, set_margins, global_log, work_subdir
from ..i18n import t, tf
from ..ui_icons import icon_button
from ..docstrings_cellules import decouper_notebook
from ..autocomplete import installer as _installer_autocomplete  # mêmes moteurs que l'éditeur de blocs (block_card.py)
from ..autoclose import installer as _installer_autoclose
from .nocode.syntax_palette import colorier_tampon
from .responsive import WrapLayout

_CSS = """
.nb-cell { border-left: 4px solid transparent; padding: 4px 8px 4px 4px; }
.nb-cell.nb-sel { border-left-color: #42a5f5; background-color: #202327 !important; }
.nb-cell.nb-edit { border-left-color: #66bb6a; }
.nb-in { color: #7986cb; font-family: monospace; }
.nb-out { color: #ff7043; font-family: monospace; }
.nb-src { border: 1px solid #5b9dd9; border-radius: 0; background-color: #202327 !important; min-height: 38px; }
.nb-src scrolledwindow, .nb-src textview, .nb-src textview text { background-color: #202327 !important; font-family: monospace; }
.nb-mono { font-family: monospace; }
.nb-err { color: #ff6b6b; }
.nb-tbl { border: 1px solid #3a3e43; padding: 3px 8px; }
.nb-th { font-weight: bold; background-color: #2a2d31; }
.nb-note { border-left-style: dashed; opacity: 0.75; }
.nb-cover { border: 1px solid #3a3e43; border-radius: 0; padding: 24px 16px; margin: 0 0 12px 0; background-color: #202327 !important; }
"""
_ANSI_COL = {"30": "#555555", "31": "#d32f2f", "32": "#2e7d32", "33": "#f9a825", "34": "#1565c0", "35": "#8e24aa", "36": "#00838f", "37": "#bdbdbd",
             "90": "#757575", "91": "#e53935", "92": "#43a047", "93": "#fdd835", "94": "#1e88e5", "95": "#ab47bc", "96": "#00acc1", "97": "#eeeeee"}
_css_done = False


def _ensure_css():
    global _css_done
    if _css_done: return
    from ..styles_unifie import installer_css   # point unique : suit le thème (sombre/blanc), couleurs OPAQUES comme styles.py (pas d'alpha)
    # priorité USER : les fonds « box/textview !important » de styles.py ne masquent plus le champ ; « fait » seulement si la feuille est
    # réellement installée (installer_css renvoie None sans écran) : sinon la prochaine ouverture réessaie, au lieu de perdre le CSS pour de bon
    if installer_css(_CSS, Gtk.STYLE_PROVIDER_PRIORITY_USER) is not None:
        _css_done = True


def ansi_markup(s: str) -> str:
    """Texte avec séquences ANSI (traces d'erreur) -> markup Pango coloré, comme dans Jupyter."""
    out, open_ = [], False
    for part in re.split(r"(\x1b\[[0-9;]*m)", s or ""):
        m = re.fullmatch(r"\x1b\[([0-9;]*)m", part)
        if not m:
            out.append(GLib.markup_escape_text(nbc.strip_ansi(part))); continue
        if open_: out.append("</span>"); open_ = False
        codes = [c for c in m.group(1).split(";") if c]
        col = next((_ANSI_COL[c] for c in codes if c in _ANSI_COL), None)
        bold = "1" in codes
        if col or bold:
            out.append(f'<span{f" foreground={chr(34)}{col}{chr(34)}" if col else ""}{" weight=%sbold%s" % (chr(34), chr(34)) if bold else ""}>'); open_ = True
    return "".join(out) + ("</span>" if open_ else "")


def _runs_markup(runs) -> str:
    """Morceaux de texte -> markup Pango, avec la mise en forme du Markdown/HTML (couleur, fond, police, taille, souligné, barré, indice, exposant, lien)."""
    s = ""
    for txt, fl in runs:
        e, r = GLib.markup_escape_text(txt), nbc.run_style(fl)
        for flag, tag in (("c", "tt"), ("b", "b"), ("i", "i"), ("u", "u"), ("s", "s"), ("sup", "sup"), ("sub", "sub")):
            if flag in r: e = f"<{tag}>{e}</{tag}>"
        if r.get("href"): e = f'<a href="{GLib.markup_escape_text(r["href"])}">{e}</a>'
        at = "".join(f' {k}="{GLib.markup_escape_text(r[f])}"' for f, k in (("color", "foreground"), ("bg", "background"), ("font", "font_family")) if r.get(f))
        if r.get("size"): at += f' size="{int(float(r["size"]) * 1024)}"'
        s += f"<span{at}>{e}</span>" if at else e
    return s


def _look(markup, st, role):
    """Aspect du rapport (police, couleur, taille) pour un rôle (h, p, quote, mono) : seules les valeurs que l'utilisateur a changées sont posées, le reste suit le thème."""
    d, at = nbc.new_style(), ""
    fam = st["mono_font"] if role == "mono" else st["heading_font"] if role == "h" else st["body_font"]
    col = (st["heading_color"] or st["body_color"]) if role == "h" else st["body_color"] if role == "p" else \
          (st["quote_color"] if st["quote_color"] != d["quote_color"] else st["body_color"]) if role == "quote" else ""
    if fam: at += f' font_family="{GLib.markup_escape_text(fam)}"'
    if col: at += f' foreground="{col}"'
    if role == "p" and st["body_size"] != d["body_size"]: at += f' size="{int(st["body_size"] * 1024)}"'
    return f"<span{at}>{markup}</span>" if at else markup


def _label(markup="", mono=False, cls=None, align=""):
    lb = Gtk.Label(use_markup=True, label=markup, xalign=0, selectable=True, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, hexpand=True, halign=Gtk.Align.FILL)
    if mono: lb.add_css_class("nb-mono")
    if cls: lb.add_css_class(cls)
    if align:  # alignement demandé en Markdown/HTML (center, right, justify) ou par le réglage « texte justifié »
        lb.set_xalign({"center": 0.5, "right": 1.0}.get(align, 0.0))
        lb.set_justify({"center": Gtk.Justification.CENTER, "right": Gtk.Justification.RIGHT, "justify": Gtk.Justification.FILL}.get(align, Gtk.Justification.LEFT))
    return lb


class _FitPicture(Gtk.Picture):
    """Image de sortie : largeur naturelle = sa vraie taille (plafonnée), réduite à la largeur disponible, hauteur calculée depuis la largeur (ratio conservé) : jamais réduite à un point, jamais agrandie."""

    def __init__(self, tex, maxw):
        super().__init__(paintable=tex, can_shrink=True, halign=Gtk.Align.START, content_fit=Gtk.ContentFit.CONTAIN)
        self._tw, self._th, self._maxw = max(1, tex.get_width()), max(1, tex.get_height()), max(1, maxw)

    def do_get_request_mode(self): return Gtk.SizeRequestMode.HEIGHT_FOR_WIDTH

    def do_measure(self, orientation, for_size):
        if orientation == Gtk.Orientation.HORIZONTAL: return (0, self._maxw, -1, -1)
        w = self._maxw if for_size < 0 else min(for_size, self._maxw); h = max(1, int(self._th * w / self._tw))
        return (h, h, -1, -1)


def render_blocks(blocks, style=None) -> Gtk.Box:
    """Blocs notebook_core -> widgets GTK (titres, paragraphes, listes, code, tableaux, images) : même source que le PDF/DOCX ; `style` : aspect du rapport."""
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, hexpand=True)
    sizes = {1: "xx-large", 2: "x-large", 3: "large", 4: "medium", 5: "small", 6: "small"}
    st = style or nbc.new_style(); d = nbc.new_style()
    for b in blocks:
        k = b[0]
        if k == "h":
            sz = int(nbc.H_PT[b[1] - 1] * st["body_size"] / 10 * 1024) if st["body_size"] != d["body_size"] else sizes[b[1]]
            w = _label(_look(f'<span size="{sz}" weight="bold">{_runs_markup(b[2])}</span>', st, "h"), align=nbc.block_align(b[2]))
        elif k == "p": w = _label(_look(_runs_markup(b[1]), st, "p"), align=nbc.block_align(b[1]) or ("justify" if st["justify"] else ""))
        elif k == "quote": w = _label(_look(f"<i>{_runs_markup(b[1])}</i>", st, "quote"), align=nbc.block_align(b[1])); w.set_margin_start(14)
        elif k == "li": w = _label(_look(f"{b[2][1]} {_runs_markup(b[1])}", st, "p"), align=nbc.block_align(b[1])); w.set_margin_start(14 + 18 * b[2][0])
        elif k == "pre": w = _label(_look(GLib.markup_escape_text(b[1]), st, "mono"), mono=True); w.add_css_class("nb-src")
        elif k == "out": w = _label(_look(ansi_markup(b[1]), st, "mono"), mono=True)
        elif k == "err": w = _label(_look(ansi_markup(b[1]) if "\x1b" in b[1] else GLib.markup_escape_text(b[1]), st, "mono"), mono=True)
        elif k == "hr": w = Gtk.Separator()
        elif k == "table":
            w = Gtk.Grid(halign=Gtk.Align.START)
            for i, row in enumerate(b[1]):
                for j, c in enumerate(row):
                    txt = GLib.markup_escape_text(c)
                    if i == 0 and st["table_head_bg"] != d["table_head_bg"]: txt = f'<span background="{st["table_head_bg"]}">{txt}</span>'  # même fond d'en-tête que les exports
                    cl = Gtk.Label(use_markup=True, label=_look(txt, st, "p"), xalign=0, selectable=True); cl.add_css_class("nb-tbl")
                    if i == 0: cl.add_css_class("nb-th")
                    w.attach(cl, j, i, 1, 1)
            w = Gtk.ScrolledWindow(child=w, hscrollbar_policy=Gtk.PolicyType.AUTOMATIC, vscrollbar_policy=Gtk.PolicyType.NEVER, min_content_width=0,
                                   propagate_natural_width=True, propagate_natural_height=True, hexpand=True)  # tableau large : défile dans sa zone au lieu d'élargir la fenêtre
        elif k == "image":
            try:
                tex = Gdk.Texture.new_from_bytes(GLib.Bytes.new(b[1]))
                wpt, _h = nbc.img_size_pt(b[1], b[2] if len(b) > 2 else None, 900 * 0.75, 10 ** 6)  # même taille que les exports (width/height respectés)
                w = _FitPicture(tex, max(1, int(wpt / 0.75)))
            except GLib.Error:
                continue
        else: continue
        box.append(w)
    return box


class NbCell(Gtk.Box):
    """Une cellule : invite In/Out à gauche, éditeur (code/brut/Markdown en édition), Markdown rendu ou sorties à droite."""

    def __init__(self, view, data):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        self.view, self.data, self._stream = view, data, None
        self.add_css_class("nb-cell"); self.set_focusable(True)
        if nbc.NO_EXPORT_TAG in ((data.get("metadata") or {}).get("tags") or []): self.add_css_class("nb-note")  # consigne du modèle : jamais exportée
        self.prompt = Gtk.Label(xalign=0, width_chars=9); self.prompt.add_css_class("nb-in")
        head = Gtk.Box(spacing=2, halign=Gtk.Align.START)   # UNE seule rangée sous la cellule : invite In [ ] + Deeper + Exécuter + déplacer/insérer
        self.prompt.set_valign(Gtk.Align.CENTER); head.append(self.prompt)
        origine = ((data.get("metadata") or {}).get("serena_docstring") or {}).get("dans")
        if origine:      # Markdown tiré d'une docstring : la classe ou la fonction où il retournera
            head.append(Gtk.Label(label=f"docstring : {origine}", css_classes=["dim-label"]))
        self.btn_run = icon_button("nb_cell_run", css_classes=["flat"]); self.btn_run.set_focus_on_click(False)
        self.btn_run.connect("clicked", lambda *_: view.run_cell_button(self))
        self.btn_deeper = icon_button("nb_cell_deeper", css_classes=["flat"]); self.btn_deeper.set_focus_on_click(False)
        self.btn_deeper.connect("clicked", lambda *_: view.deeper_cell(self))
        head.append(self.btn_deeper); head.append(self.btn_run)
        # déplacer / insérer depuis la cellule elle-même (au-dessus, en dessous, entre deux cellules déjà exécutées ou non)
        for key, tip, fn in (("nb_up", None, lambda: view.move_cell(-1)), ("nb_down", None, lambda: view.move_cell(1)),
                             ("nb_add_above", None, lambda: view.insert_cell(0)), ("nb_add", None, lambda: view.insert_cell(1))):
            b = icon_button(key, css_classes=["flat"], **({"tooltip_override": tip} if tip else {})); b.set_focus_on_click(False)
            if key in ("nb_add_above", "nb_add"):   # même « + » mais flèche vers le haut / le bas : on voit où la cellule sera créée (tab-new et list-add se ressemblent)
                mini = Gtk.Box(spacing=0, orientation=Gtk.Orientation.VERTICAL)
                fl = Gtk.Image.new_from_icon_name("pan-up-symbolic" if key == "nb_add_above" else "pan-down-symbolic"); fl.set_pixel_size(10)
                pl = Gtk.Image.new_from_icon_name("list-add-symbolic")
                for w_ in ((fl, pl) if key == "nb_add_above" else (pl, fl)): mini.append(w_)
                b.set_child(mini)
            b.connect("clicked", lambda _b, fn=fn: (view.select(self), fn())); head.append(b)
        self.buf = GtkSource.Buffer(text=data.get("source", ""))
        self.buf.connect("changed", lambda *_: view._touch())
        self.tv = GtkSource.View(buffer=self.buf, monospace=True, top_margin=4, bottom_margin=4, left_margin=6, right_margin=6, accepts_tab=True,
                                 auto_indent=True, insert_spaces_instead_of_tabs=True, tab_width=4, indent_width=4)  # réglages de l'éditeur de blocs
        sw = Gtk.ScrolledWindow(child=self.tv, hscrollbar_policy=Gtk.PolicyType.AUTOMATIC, vscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True, min_content_height=34)
        self.src = Gtk.Box(); self.src.append(sw); sw.set_hexpand(True); self.src.add_css_class("nb-src"); self.src.set_size_request(-1, 38)  # champ toujours visible, même vide
        self.rendered = Gtk.Box(hexpand=True)
        self.outs = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True)
        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True)
        self.cap = Gtk.Entry(placeholder_text=t("widgets/notebook_view.py:cap_hint"), text=(data.get("metadata") or {}).get("gs_caption", ""), hexpand=True)
        self.cap.connect("changed", self._cap_changed)
        body.append(self.src); body.append(self.rendered); body.append(self.outs); body.append(self.cap); self.append(body)
        self.append(head)   # la rangée de boutons est EN DESSOUS de la cellule (éditeur et sorties au-dessus)
        kc = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE); kc.connect("key-pressed", self._edit_key); self.tv.add_controller(kc)
        fc = Gtk.EventControllerFocus(); fc.connect("enter", lambda *_: self._mode(True)); fc.connect("leave", lambda *_: self._mode(False)); self.tv.add_controller(fc)
        self._ac = []   # branchés par refresh() -> _source_setup(), après le contrôleur Maj+Entrée ci-dessus
        g = Gtk.GestureClick(); g.connect("pressed", lambda _g, n, *_: (view.select(self), self.edit() if n == 2 and self.kind == "markdown" else None)); self.add_controller(g)
        self.refresh()

    kind = property(lambda s: s.data["cell_type"])

    def _source_setup(self):
        """Coloration + autocomplétion + fermeture des paires, seulement pour une cellule de code (Markdown/brut : texte libre, rien n'est branché).
        Appelé à la création et à chaque changement de type ; l'ordre des contrôleurs (autocomplétion avant autoclose) est celui de block_card.py."""
        code = self.kind == "code"
        lid = {"code": "python", "markdown": "markdown"}.get(self.kind)
        lang = GtkSource.LanguageManager.get_default().get_language(lid) if lid else None
        self.buf.set_language(lang)
        colorier_tampon(self.buf, "python" if code else "text")
        if not getattr(self, "_scheme", False):
            from ..styles_unifie import enregistrer_schema_gtksource, nom_schema
            enregistrer_schema_gtksource()
            sm = GtkSource.StyleSchemeManager.get_default()
            sch = sm.get_scheme(nom_schema()) or sm.get_scheme("gy-dark")
            if sch is not None: self.buf.set_style_scheme(sch)
            self._scheme = True
        if getattr(self, "_ac_kind", None) != self.kind:   # type changé : on retire les contrôleurs (moteurs alors inertes) puis on rebranche ce qui convient
            for c in self._ac: self.tv.remove_controller(c)
            self._ac, self._ac_kind = [], self.kind
            root = lambda: self.view.base_dir() or self.view._start_dir()   # dossier du notebook (sinon dossier proposé) : imports locaux, chemins de fichiers
            if code: self._ac.append(_installer_autocomplete(self.tv, "python", "py", root, self._fil_precedent))
            if lid: self._ac.append(_installer_autoclose(self.tv, lid, "py" if code else "md"))   # paires ( ) [ ] { } " ' ` aussi en Markdown ; brut : libre
            self._ac = [c for c in self._ac if c is not None]

    def output_text(self):
        """Texte des sorties de la cellule (flux, erreur, résultat) : contexte donné à Deeper pour comprendre une erreur."""
        parts = []
        for o in self.data.get("outputs") or []:
            ot = o.get("output_type")
            if ot == "stream": parts.append(nbc._join(o.get("text")))
            elif ot == "error": parts.append(f"{o.get('ename', '')}: {o.get('evalue', '')}\n" + re.sub(r"\x1b\[[0-9;]*m", "", "\n".join(o.get("traceback") or [])))
            else: parts.append(nbc._join((o.get("data") or {}).get("text/plain")))
        return "".join(parts).strip()[-6000:]

    def _fil_precedent(self):
        """Code des cellules de code situées AVANT celle-ci : l'autocomplétion suit le fil du notebook (imports, variables, fonctions) sans réimporter."""
        out = []
        for c in self.view.cells:
            if c is self: break
            if c.kind == "code":
                out.append("\n".join(l for l in c.text().splitlines() if not l.lstrip().startswith(("%", "!"))))   # magics IPython : pas du Python
        return "\n".join(out)

    def refresh(self):
        """Apparence selon le type : code (éditeur + sorties), Markdown (rendu tant qu'on n'édite pas), brut."""
        code, md = self.kind == "code", self.kind == "markdown"
        self._source_setup()
        if getattr(self, "btn_run", None) is not None: self.btn_run.set_visible(self.kind != "raw")   # code : exécute ; Markdown : rend ; brut : rien à exécuter
        n = self.data.get("execution_count")
        self.prompt.set_label(f"In [{n if n is not None else ' '}]:" if code else "")
        self.outs.set_visible(code)
        self.src.set_visible(not md or not self.rendered.get_first_child())
        self.rendered.set_visible(md and bool(self.rendered.get_first_child()))
        if md and not self.buf.get_char_count(): self.src.set_visible(True)
        if code: self.rebuild_outputs()
        self._cap_vis()

    def _cap_vis(self):
        """Légende (figure ou tableau) : proposée dès qu'une cellule de code a un résultat."""
        self.cap.set_visible(False)  # champ de légende retiré de l'écran (inutile) ; une légende déjà enregistrée dans le fichier reste intacte

    def _cap_changed(self, e):
        md, txt = self.data.setdefault("metadata", {}), e.get_text()
        if txt.strip(): md["gs_caption"] = txt
        else: md.pop("gs_caption", None)
        self.view._touch()

    def text(self) -> str:
        return self.buf.get_text(self.buf.get_start_iter(), self.buf.get_end_iter(), True)

    def sync(self):
        self.data["source"] = self.text()

    def edit(self):
        self.src.set_visible(True); self.rendered.set_visible(False); self.tv.grab_focus()

    def render_markdown(self):
        """Cellule Markdown : rendu avec le convertisseur Markdown du projet (mêmes blocs que l'export)."""
        self.sync()
        if self.kind != "markdown": return
        while (c := self.rendered.get_first_child()): self.rendered.remove(c)
        if self.data["source"].strip():
            self.rendered.append(render_blocks(nbc.md_blocks(self.data["source"], self.view.base_dir()), self.view._st))
            self.src.set_visible(False); self.rendered.set_visible(True)
        else:
            self.src.set_visible(True)

    def _mode(self, editing):
        (self.add_css_class if editing else self.remove_css_class)("nb-edit")
        if editing: self.view.select(self)  # cliquer dans l'éditeur sélectionne la cellule

    def _edit_key(self, _c, keyval, _kc, state):
        shift, ctrl, alt = (bool(state & m) for m in (Gdk.ModifierType.SHIFT_MASK, Gdk.ModifierType.CONTROL_MASK, Gdk.ModifierType.ALT_MASK))
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and (shift or ctrl or alt):
            self.view.run_selected(self, "advance" if shift else "stay" if ctrl else "insert"); return True
        if alt and not (shift or ctrl) and keyval in (Gdk.KEY_Up, Gdk.KEY_Down):   # Alt+Haut / Alt+Bas : monte / descend la cellule sans quitter l'édition
            self.view.select(self); self.view.move_cell(-1 if keyval == Gdk.KEY_Up else 1); return True
        if alt and shift and keyval in (Gdk.KEY_Up, Gdk.KEY_Down):   # Alt+Maj+Haut / Bas : nouvelle cellule au-dessus / en dessous
            self.view.select(self); self.view.insert_cell(0 if keyval == Gdk.KEY_Up else 1); return True
        if keyval == Gdk.KEY_Escape:
            self.grab_focus(); return True  # mode commande
        return False

    # sorties ---------------------------------------------------------------------------------------------------------------
    def clear_outputs(self):
        self.data["outputs"] = []; self._stream = None
        while (c := self.outs.get_first_child()): self.outs.remove(c)
        self._cap_vis()

    def rebuild_outputs(self):
        while (c := self.outs.get_first_child()): self.outs.remove(c)
        self._stream = None
        for o in self.data.get("outputs", []): self._show(o)

    def add_output(self, o):
        outs = self.data["outputs"]
        if o["output_type"] == "stream" and outs and outs[-1].get("output_type") == "stream" and outs[-1].get("name") == o["name"]:
            outs[-1]["text"] += o["text"]  # flux continu : on complète le même bloc, comme Jupyter
            if self._stream is not None: self._stream.set_markup(_look(ansi_markup(outs[-1]["text"]), self.view._st, "mono"))
            else: self.rebuild_outputs()
            return
        outs.append(o); self._show(o); self._cap_vis()

    def _show(self, o):
        row = Gtk.Box(spacing=6)
        lab = Gtk.Label(xalign=1, yalign=0, width_chars=9, valign=Gtk.Align.START); lab.add_css_class("nb-out")
        if o.get("output_type") == "execute_result": lab.set_label(f"Out[{o.get('execution_count') if o.get('execution_count') is not None else ' '}]:")
        row.append(lab)
        w = render_blocks(nbc.output_blocks(o, rich=True), self.view._st); self._stream = None
        if o.get("output_type") == "stream" and w.get_first_child() is not None:
            self._stream = w.get_first_child()
            if o.get("name") == "stderr": self._stream.add_css_class("nb-err")
        row.append(w); self.outs.append(row)


class NotebookView(Gtk.Box):
    """Barre d'outils + liste de cellules + noyau. `get_start_dir()` : dossier proposé aux sélecteurs de fichiers."""

    def __init__(self, parent, path=None, toast_cb=None, get_start_dir=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL)
        _ensure_css()
        self.parent_win, self._toast, self._start_dir = parent, toast_cb or (lambda _m: None), get_start_dir or (lambda: None)
        self.path, self.nb, self.cells, self.sel, self.modified, self._st = None, nbc.new_notebook(), [], None, False, nbc.new_style()
        self.kernel, self._queue, self._running, self._pending_d = None, [], False, False
        self._counter, self._focus_new = 0, True
        bar = Gtk.Box(spacing=2); set_margins(bar, 4); bar.set_layout_manager(WrapLayout(2, grow_min=80))  # portrait : les boutons passent à la ligne, rien ne dépasse de la fenêtre
        for item in (("nb_new", self.new), ("nb_open", self.open_dialog), ("nb_save", self.save), ("nb_save_as", self.save_as), ("nb_template", self.new_from_template), ("nb_cover", self.edit_cover), ("nb_style", self.edit_style), ("nb_dataset", self.open_dataset), None,
                        ("nb_add", lambda *_: self.insert_cell(1)), ("nb_delete", lambda *_: self.delete_cell()), ("nb_up", lambda *_: self.move_cell(-1)), ("nb_down", lambda *_: self.move_cell(1)), None,
                        ("nb_run", lambda *_: self.run_selected(self.sel, "advance")), ("nb_run_all", self.run_all), ("nb_interrupt", self.interrupt), ("nb_restart", self.restart), None,
                        ("nb_pdf", lambda *_: self.export("pdf")), ("nb_docx", lambda *_: self.export("docx")), ("nb_script", lambda *_: self.export("py"))):
            if item is None: bar.append(Gtk.Separator(orientation=Gtk.Orientation.VERTICAL)); continue   # séparateur : jamais dépaqueté en (clé, rappel)
            key, cb = item
            b = icon_button(key, css_classes=["flat"])
            if key in ("nb_pdf", "nb_docx"): b.connect("clicked", lambda btn, f=key[3:]: self._choose_export_lang(btn, f))   # PDF / Word : langue d'export au choix
            else: b.connect("clicked", cb)
            bar.append(b)
        self.kind_dd = Gtk.DropDown.new_from_strings([t("widgets/notebook_view.py:kind_code"), t("widgets/notebook_view.py:kind_md"), t("widgets/notebook_view.py:kind_raw")])
        self._kind_h = self.kind_dd.connect("notify::selected", self._kind_changed); bar.append(self.kind_dd)
        self.status = Gtk.Label(xalign=1, hexpand=True, css_classes=["dim-label"]); bar.append(self.status)
        self.append(bar)
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4); set_margins(self.box, 8)
        self.cover_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); set_margins(self.cover_box, 8)  # page de garde, au-dessus des cellules
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL); inner.append(self.cover_box); inner.append(self.box)
        self.append(Gtk.ScrolledWindow(child=inner, vexpand=True, hexpand=True))
        kc = Gtk.EventControllerKey(); kc.connect("key-pressed", self._command_key); self.add_controller(kc)
        self._status(t("widgets/notebook_view.py:st_idle"))
        self.load_nb(nbc.new_notebook()) if not path else self.open_path(Path(path))

    # Deeper -----------------------------------------------------------------------------------------------------------------
    def deeper_cell(self, cell):
        """Ouvre Deeper avec le contexte de CETTE cellule (source + sorties) ; « Ramener » dépose le texte dans la cellule et revient ici."""
        from .deeper import open_deeper, _STACK_HOST
        self.select(cell); cell.sync()
        def ctx():
            cell.sync()
            n = self.cells.index(cell) + 1 if cell in self.cells else 0
            items = [(f"{t('widgets/notebook_view.py:deeper_cell')} {n} ({'python' if cell.kind == 'code' else cell.kind})", cell.data["source"])] if cell.data["source"].strip() else []
            out = cell.output_text() if cell.kind == "code" else ""
            return items + ([(tf("widgets/notebook_view.py:deeper_out", n), out)] if out else [])
        win = self.get_root()
        tab = open_deeper(win, ctx, lambda text: self._deeper_back(cell, text), None, False, single_target=True)
        tab.bind_owner(win, cell.tv)   # « retour à la source » rend le focus à l'éditeur de CETTE cellule
        app = _STACK_HOST.get("app")
        if app is not None and getattr(app, "win", None) is not None:
            app.win.present(); win.minimize()   # la fenêtre du notebook ne masque pas Deeper ; elle revient au « ramener »

    def _deeper_back(self, cell, text):
        """Texte ramené par Deeper -> remplace le contenu de la cellule (annulable d'un Ctrl+Z), la fenêtre du notebook revient, prêt à exécuter."""
        if cell not in self.cells: return
        if cell.kind == "code":
            blocs = re.findall(r"```[\w+-]*\n(.*?)```", text, re.S)   # blocs de code Markdown : seul le code est gardé (plusieurs : mis bout à bout)
            text = "\n\n".join(b.rstrip("\n") for b in blocs) if blocs else text.strip("\n")
        cell.buf.begin_user_action(); cell.buf.set_text(text); cell.buf.end_user_action()
        win = self.get_root()
        if win is not None: win.present()
        self.select(cell); cell.edit()

    def open_dataset(self, *_):
        """Visionneuse CSV / Excel en lecture seule (widgets/dataset_viewer.py)."""
        from .dataset_viewer import pick_dataset
        pick_dataset(self.parent_win, self.base_dir() or self._start_dir())

    # fichier ---------------------------------------------------------------------------------------------------------------
    def _status(self, txt): self.status.set_label(txt)

    def _touch(self):
        if not self.modified: self.modified = True; self._title()

    def _title(self):
        w = self.get_root()
        if w: w.set_title(("• " if self.modified else "") + (self.path.name if self.path else t("widgets/notebook_view.py:untitled")))

    def load_nb(self, nb, path=None):
        self.shutdown_kernel()
        self.nb, self.path, self.modified, self.cells, self._st = nb, path, False, [], nbc.get_style(nb)
        while (c := self.box.get_first_child()): self.box.remove(c)
        for d in nb["cells"]: self._add_widget(d)
        if not self.cells: self.insert_cell(0)
        self.select(self.cells[0]); self._title(); self._status(t("widgets/notebook_view.py:st_idle")); self._refresh_cover()

    def _add_widget(self, d, at=None):
        c = NbCell(self, d)
        if d["cell_type"] == "markdown": c.render_markdown()
        if at is None: self.cells.append(c); self.box.append(c)
        else: self.cells.insert(at, c); self.box.insert_child_after(c, self.cells[at - 1] if at else None)
        return c

    def new(self, *_):
        self._confirm_discard(lambda: self.load_nb(nbc.new_notebook()))

    # page de garde et modèle de rapport -------------------------------------------------------------------------------------
    def new_from_template(self, *_):
        """Plan complet d'une étude data (résumé, sommaire, 9 parties, annexes) dans la langue de l'interface, puis saisie de la page de garde."""
        def go(): self.load_nb(nbc.template_notebook()); self.edit_cover()
        self._confirm_discard(go)

    def base_dir(self):
        """Dossier du notebook : les images relatives d'une cellule Markdown s'y cherchent (comme dans Jupyter)."""
        return self.path.parent if self.path else None

    def edit_style(self, *_):
        from .notebook_style import StyleDialog
        StyleDialog(self.parent_win, nbc.get_style(self.nb), self._style_applied).present()

    def _style_applied(self, st):
        """Aspect du rapport (polices installées, couleurs) : rangé dans le .ipynb, appliqué à l'écran et repris par le PDF et le DOCX."""
        nbc.set_style(self.nb, st); self._st = nbc.get_style(self.nb); self._touch()
        for c in self.cells:
            if c.kind == "markdown" and c.rendered.get_visible(): c.render_markdown()  # une cellule en cours d'édition n'est pas touchée
            elif c.kind == "code": c.rebuild_outputs()

    def edit_cover(self, *_):
        from .notebook_cover import CoverDialog
        CoverDialog(self.parent_win, nbc.get_cover(self.nb), self._cover_applied).present()

    def _cover_applied(self, cv):
        nbc.set_cover(self.nb, cv); self._refresh_cover(); self._touch()

    def _refresh_cover(self):
        """Carte de la page de garde au-dessus des cellules : mêmes lignes (nbc.cover_lines) que le PDF et le DOCX ; double-clic = modifier."""
        while (c := self.cover_box.get_first_child()): self.cover_box.remove(c)
        cv = nbc.get_cover(self.nb)
        if not nbc.cover_filled(cv): return
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, hexpand=True); card.add_css_class("nb-cover"); card.set_tooltip_text(t("widgets/notebook_view.py:cover_card_tip"))
        look = {"inst": 'size="large" weight="bold"', "inst2": "", "small": 'size="small"', "type": 'weight="bold" foreground="#3f51b5"', "title": 'size="xx-large" weight="bold"',
                "subtitle": 'size="large"', "label": 'size="x-small"', "name": "", "meta": 'size="small"'}
        for ln in nbc.cover_lines(cv):
            if ln[0] == "gap": card.append(Gtk.Box(height_request=14)); continue
            if ln[0] == "logo":
                try:
                    tex = Gdk.Texture.new_from_bytes(GLib.Bytes.new(ln[1])); h = 90; w = int(tex.get_width() * h / max(1, tex.get_height()))
                    pic = Gtk.Picture(paintable=tex, can_shrink=True, halign=Gtk.Align.CENTER, content_fit=Gtk.ContentFit.CONTAIN); pic.set_size_request(w, h); card.append(pic)
                except GLib.Error:
                    pass
                continue
            txt = GLib.markup_escape_text(ln[1].upper() if ln[0] == "label" else ln[1])
            lb = Gtk.Label(use_markup=True, label=f"<span {look[ln[0]]}>{txt}</span>", justify=Gtk.Justification.CENTER, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, hexpand=True)
            if ln[0] in ("small", "label", "meta"): lb.add_css_class("dim-label")
            card.append(lb)
        g = Gtk.GestureClick(); g.connect("pressed", lambda _g, n, *_: self.edit_cover() if n == 2 else None); card.add_controller(g)
        self.cover_box.append(card)

    def open_dialog(self, *_):
        def go():
            d = Gtk.FileDialog(title=t("widgets/notebook_view.py:open_title")); self._filters(d)
            if (s := self._start_dir()) and Path(s).is_dir(): d.set_initial_folder(Gio.File.new_for_path(str(s)))
            def done(dd, res):
                try: f = dd.open_finish(res)
                except GLib.Error: return
                if f and f.get_path(): self.open_path(Path(f.get_path()))
            d.open(self.parent_win, None, done)
        self._confirm_discard(go)

    @staticmethod
    def _filters(d):
        f = Gtk.FileFilter(); f.set_name("Jupyter Notebook (*.ipynb)"); f.add_pattern("*.ipynb")
        ls = Gio.ListStore.new(Gtk.FileFilter); ls.append(f); d.set_filters(ls)

    def open_path(self, path: Path):
        try:
            self.load_nb(decouper_notebook(nbc.load_notebook(path)), path)
            global_log(tf("widgets/notebook_view.py:log_open", str(path)))
        except Exception as e:
            self._toast(tf("widgets/notebook_view.py:open_fail", path.name, e))
            if not self.cells: self.load_nb(nbc.new_notebook())

    def collect(self):
        for c in self.cells: c.sync()
        self.nb["cells"] = [c.data for c in self.cells]
        return self.nb

    def save(self, *_, then=None):
        if not self.path: return self.save_as(then=then)
        from ..gy_machine import assurer_ecriture   # dossier en lecture seule (live) : remonté automatiquement avant d'écrire
        _ok, _msg = assurer_ecriture(self.path)
        if not _ok: return self._toast(_msg)
        try:
            nbc.save_notebook(self.collect(), self.path); self.modified = False; self._title(); self._toast(tf("widgets/notebook_view.py:saved", self.path.name))
            if then: then()
        except Exception as e:
            self._toast(tf("widgets/notebook_view.py:save_fail", e))

    def save_as(self, *_, then=None):
        d = Gtk.FileDialog(title=t("widgets/notebook_view.py:save_title")); self._filters(d)
        d.set_initial_name(self.path.name if self.path else "notebook.ipynb")
        d.set_initial_folder(Gio.File.new_for_path(str(work_subdir("downloads"))))  # un notebook enregistré est une sortie : dossier « downloads » du dossier de travail (comme les exports)
        def done(dd, res):
            try: f = dd.save_finish(res)
            except GLib.Error: return
            if f and f.get_path():
                p = Path(f.get_path()); self.path = p if p.suffix == ".ipynb" else p.with_name(p.name + ".ipynb"); self.save(then=then)
        d.save(self.parent_win, None, done)

    @staticmethod
    def _free_name(folder: Path, stem: str, ext: str) -> Path:
        """<folder>/<stem>.<ext>, ou <stem>_2.<ext>, <stem>_3.<ext>… si le fichier existe déjà : une sortie n'en écrase jamais une autre."""
        p, n = folder / f"{stem}.{ext}", 2
        while p.exists():
            p = folder / f"{stem}_{n}.{ext}"; n += 1
        return p

    def _choose_export_lang(self, btn, fmt):
        """Petit menu sous le bouton PDF/Word : langue de l'export (par défaut celle de l'interface). L'interface elle-même n'est pas refaite."""
        from .. import i18n
        from .language_dialog import _LANGUAGE_NAMES
        pop = getattr(btn, "_gy_lang_pop", None)
        if pop is not None: pop.unparent()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2); set_margins(box, 6)
        box.append(Gtk.Label(label=t("widgets/notebook_view.py:export_lang_title"), xalign=0, css_classes=["dim-label"]))
        pop = Gtk.Popover(child=box); pop.set_parent(btn); btn._gy_lang_pop = pop
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        def go(code): pop.popdown(); self.export(fmt, code)
        for code, label in [(None, t("widgets/notebook_view.py:export_lang_ui"))] + [(c, _LANGUAGE_NAMES.get(c, c)) for c in i18n.available_languages()]:
            b = Gtk.Button(label=label, css_classes=["flat"]); b.get_child().set_halign(Gtk.Align.START)
            b.connect("clicked", lambda _b, c=code: go(c)); box.append(b)
        pop.popup()

    def export(self, fmt, lang=None):
        """Sortie du notebook (PDF, Word, script .py) : écrite directement dans un fichier du dossier « downloads » du dossier de travail
        (work_subdir, point de passage unique de toute sortie du logiciel), sans boîte de dialogue ; nom libre garanti."""
        stem = self.path.stem if self.path else "notebook"
        out = self._free_name(work_subdir("downloads"), stem, fmt)
        nb, base = copy.deepcopy(self.collect()), self.base_dir()
        def work():
            try:
                if fmt == "py": out.write_text(nbc.export_script(nb), encoding="utf-8")  # notebook -> script
                else:
                    from .. import i18n
                    with i18n.langue_temporaire(lang):   # titres, « Figure »/« Tableau », sommaire… dans la langue choisie, interface inchangée
                        (nbc.export_pdf if fmt == "pdf" else nbc.export_docx)(nb, str(out), stem, base)
                GLib.idle_add(self._toast, tf("widgets/notebook_view.py:exported", str(out)))
            except Exception as e:
                GLib.idle_add(self._toast, tf("widgets/notebook_view.py:export_fail", e))
        threading.Thread(target=work, daemon=True).start()

    def _confirm_discard(self, go):
        if not self.modified: return go()
        from gi.repository import Adw
        dlg = Adw.MessageDialog(transient_for=self.parent_win, heading=t("widgets/notebook_view.py:discard_title"), body=t("widgets/notebook_view.py:discard_body"))
        for r, l in (("cancel", "discard_cancel"), ("discard", "discard_no"), ("save", "discard_save")): dlg.add_response(r, t(f"widgets/notebook_view.py:{l}"))
        dlg.set_response_appearance("save", Adw.ResponseAppearance.SUGGESTED); dlg.set_default_response("save"); dlg.set_close_response("cancel")
        dlg.connect("response", lambda _d, r: go() if r == "discard" else self.save(then=go) if r == "save" else None); dlg.present()

    # cellules --------------------------------------------------------------------------------------------------------------
    def select(self, cell):
        if self.sel is not None: self.sel.remove_css_class("nb-sel")
        self.sel = cell; cell.add_css_class("nb-sel")
        self.kind_dd.handler_block(self._kind_h); self.kind_dd.set_selected(("code", "markdown", "raw").index(cell.kind)); self.kind_dd.handler_unblock(self._kind_h)

    def _idx(self): return self.cells.index(self.sel) if self.sel in self.cells else 0

    def insert_cell(self, off, kind="code", edit=True):
        """off=0 au-dessus de la sélection, 1 en dessous."""
        at = (self._idx() + off) if self.cells else 0
        c = self._add_widget(nbc.new_cell(kind), at); self._touch(); self.select(c)
        if edit: GLib.idle_add(lambda: c.edit() and False)
        return c

    def delete_cell(self):
        if not self.cells: return
        i = self._idx(); c = self.cells.pop(i); self.box.remove(c); self._touch()
        if not self.cells: self.insert_cell(0)
        else: self.select(self.cells[min(i, len(self.cells) - 1)])

    def move_cell(self, d):
        i, j = self._idx(), self._idx() + d
        if not 0 <= j < len(self.cells): return
        c = self.cells.pop(i); self.cells.insert(j, c)
        editing = c.tv.has_focus()
        self.box.reorder_child_after(c, self.cells[j - 1] if j else None); self._touch()
        if editing: GLib.idle_add(lambda: c.tv.grab_focus() and False)   # le déplacement ne fait pas perdre la saisie

    def _kind_changed(self, dd, _p):
        if self.sel is None: return
        k = ("code", "markdown", "raw")[dd.get_selected()]; self.set_kind(self.sel, k)

    def set_kind(self, c, k):
        c.sync()
        if k == c.kind: return
        c.data["cell_type"] = k
        if k == "code": c.data.setdefault("outputs", []); c.data.setdefault("execution_count", None)
        else: c.data.pop("outputs", None); c.data.pop("execution_count", None)
        c.refresh()
        if k == "markdown": c.render_markdown()
        else: c.src.set_visible(True); c.rendered.set_visible(False)
        self._touch()

    def _command_key(self, _c, keyval, _kc, state):
        """Mode commande (le focus est sur la cellule, pas dans son éditeur) : mêmes touches que Jupyter."""
        if self.sel is None or isinstance(self.get_root().get_focus(), (Gtk.TextView, Gtk.Editable)): return False  # saisie de texte (éditeur, légende) : pas de raccourcis
        ch = chr(keyval) if 32 <= keyval < 127 else ""
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            if state & Gdk.ModifierType.SHIFT_MASK: self.run_selected(self.sel, "advance")
            elif state & Gdk.ModifierType.CONTROL_MASK: self.run_selected(self.sel, "stay")
            else: self.sel.edit()
            return True
        nav = {Gdk.KEY_Up: -1, Gdk.KEY_Down: 1, ord("k"): -1, ord("j"): 1}
        if keyval in nav:
            j = self._idx() + nav[keyval]
            if 0 <= j < len(self.cells): self.select(self.cells[j]); self.cells[j].grab_focus()
            return True
        if state & (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.ALT_MASK): return False  # Ctrl+A/Ctrl+D/Ctrl+R… ne sont pas les touches a/d/r de Jupyter
        if ch == "a": self.insert_cell(0, edit=False)
        elif ch == "b": self.insert_cell(1, edit=False)
        elif ch == "m": self.set_kind(self.sel, "markdown"); self.select(self.sel)
        elif ch == "y": self.set_kind(self.sel, "code"); self.select(self.sel)
        elif ch == "r": self.set_kind(self.sel, "raw"); self.select(self.sel)
        elif ch == "d":
            if self._pending_d: self._pending_d = False; self.delete_cell()
            else:
                self._pending_d = True; GLib.timeout_add(900, lambda: setattr(self, "_pending_d", False) and False)
            return True
        else: return False
        if self.sel: self.sel.grab_focus()
        return True

    # noyau -----------------------------------------------------------------------------------------------------------------
    def _ensure_kernel(self, ready):
        if self.kernel and self.kernel.alive: return ready()
        if not nbc.kernel_available():
            self._abort_queue(); return self._toast(t("widgets/notebook_view.py:no_kernel"))
        self._status(t("widgets/notebook_view.py:st_start"))
        cwd = self.path.parent if self.path else (self._start_dir() or Path.home())
        def work():
            try:
                k = nbc.KernelSession(cwd=cwd); k.start(); GLib.idle_add(self._kernel_up, k, ready)
            except Exception as e:
                GLib.idle_add(self._kernel_fail, e)
        threading.Thread(target=work, daemon=True).start()

    def _kernel_up(self, k, ready):
        self.kernel = k; self._status(t("widgets/notebook_view.py:st_idle")); ready(); return False

    def _abort_queue(self):
        for c in self._queue: c.prompt.set_label(f"In [{c.data.get('execution_count') if c.data.get('execution_count') is not None else ' '}]:")
        self._queue.clear(); self._running = False; self._status(t("widgets/notebook_view.py:st_idle"))

    def _kernel_fail(self, e):
        self._abort_queue(); self._status(t("widgets/notebook_view.py:st_idle")); self._toast(tf("widgets/notebook_view.py:kernel_fail", e)); return False

    def shutdown_kernel(self):
        k, self.kernel = self.kernel, None
        self._queue.clear(); self._running = False
        if k: threading.Thread(target=k.shutdown, daemon=True).start()

    def run_selected(self, cell, then):
        """then : advance (Maj+Entrée), stay (Ctrl+Entrée), insert (Alt+Entrée)."""
        cell = cell or self.sel
        if cell is None: return
        i = self.cells.index(cell); self.select(cell)
        self._focus_new = True   # Maj+Entrée, Ctrl+Entrée, bouton : la nouvelle cellule reçoit le curseur après la réponse
        self._run_cells([cell])
        if cell.kind == "markdown" and then != "insert" and cell is self.cells[-1]: self._offer_cell(md=True)  # dernière cellule Markdown rendue : nouvelle cellule de code proposée
        if then == "insert": self.insert_cell(1)  # Alt+Entrée : nouvelle cellule tout de suite sous celle exécutée
        elif then == "advance" and i + 1 == len(self.cells): pass  # dernière cellule : la suivante est proposée automatiquement APRÈS la réponse (_offer_cell)
        elif then == "advance":   # la cellule suivante est PRÊTE à recevoir la saisie (curseur dans l'éditeur), sans clic ; Markdown déjà rendu : sélectionnée seulement
            n = self.cells[i + 1]; self.select(n)
            if n.kind == "markdown" and n.rendered.get_first_child(): n.grab_focus()
            else: GLib.idle_add(lambda: n.edit() and False)
        else: cell.grab_focus()

    def run_cell_button(self, cell):
        """Bouton ▶ d'une cellule : exécute UNIQUEMENT cette cellule, autant de fois qu'on veut (ré-exécution), sans avancer ni insérer."""
        if cell in self._queue or cell.prompt.get_label().startswith("In [*]"): return   # déjà en file ou en cours : pas de doublon
        self.run_selected(cell, "stay")

    def run_all(self, *_):
        self._focus_new = True; self._run_cells(list(self.cells))
        if not self._running and self.cells and self.cells[-1].kind == "markdown": self._offer_cell(md=True)  # que du Markdown : la file du noyau ne démarre pas

    def _run_cells(self, cells):
        for c in cells:
            if c.kind == "markdown": c.render_markdown(); continue
            if c.kind != "code": continue
            c.sync(); c.clear_outputs(); c.prompt.set_label("In [*]:"); self._queue.append(c)
        if self._queue and not self._running:
            self._running = True; self._ensure_kernel(self._next)

    def _next(self):
        if not self._queue: self._running = False; self._status(t("widgets/notebook_view.py:st_idle")); self._offer_cell(); return
        c = self._queue.pop(0); k = self.kernel; self._status(t("widgets/notebook_view.py:st_busy")); err = []
        def item(kind, v):
            if kind == "count": c.data["execution_count"] = v
            elif kind == "clear": GLib.idle_add(c.clear_outputs)
            else:
                if v.get("output_type") == "error": err.append(1)
                GLib.idle_add(c.add_output, v)
        def work():
            ok = True
            try:
                if c.data["source"].strip(): ok = k.execute(c.data["source"], item) and not err  # erreur dans la cellule : la file s'arrête, comme « Run All » de Jupyter
            except Exception as e:
                ok = False; GLib.idle_add(c.add_output, {"output_type": "error", "ename": type(e).__name__, "evalue": str(e), "traceback": [str(e)]})
            GLib.idle_add(self._done, c, ok)
        threading.Thread(target=work, daemon=True).start()

    def _done(self, c, ok):
        n = c.data.get("execution_count"); c.prompt.set_label(f"In [{n if n is not None else ' '}]:"); self._touch()
        if not ok: self._abort_queue(); self._offer_cell()
        else: self._next()
        return False

    def _offer_cell(self, md=False):
        """Après la réponse du noyau : si la dernière cellule est du code déjà exécuté, une cellule de code vide est ajoutée dessous
        et le curseur y est placé, sans cliquer sur « + ». Aucune cellule vide en double."""
        if not self.cells or self._queue: return
        last = self.cells[-1]
        rendu = md and last.kind == "markdown" and last.data.get("source", "").strip()   # Markdown « exécuté » = rendu : même proposition que le code
        if not rendu and (last.kind != "code" or last.data.get("execution_count") is None or not last.data.get("source", "").strip()): return
        c = self._add_widget(nbc.new_cell("code")); self._touch()
        if getattr(self, "_focus_new", True):
            self.select(c); GLib.idle_add(lambda: c.edit() and False)

    def interrupt(self, *_):
        self._queue.clear()
        if self.kernel: self.kernel.interrupt()

    def restart(self, *_):
        self._queue.clear(); self._running = False
        if not self.kernel: return
        self._status(t("widgets/notebook_view.py:st_start"))
        k = self.kernel
        def work():
            try: k.restart(); GLib.idle_add(self._status, t("widgets/notebook_view.py:st_idle"))
            except Exception as e: GLib.idle_add(self._toast, tf("widgets/notebook_view.py:kernel_fail", e))
        threading.Thread(target=work, daemon=True).start()
        for c in self.cells:
            if c.kind == "code": c.prompt.set_label("In [ ]:"); c.data["execution_count"] = None


class NotebookDialog(Gtk.Window):
    """Fenêtre du notebook natif ; proposer d'enregistrer avant de fermer, arrêter le noyau à la fermeture."""

    def __init__(self, parent, path=None, toast_cb=None, get_start_dir=None):
        super().__init__()
        self.set_default_size(1000, 760)
        if parent: self.set_transient_for(parent)
        enable_window_controls(self, path.name if path else t("widgets/notebook_view.py:untitled"))
        self.nbv = NotebookView(self, path, toast_cb, get_start_dir); self.set_child(self.nbv)
        self._closing = False
        self.connect("close-request", self._on_close)

    def _on_close(self, *_):
        if self._closing or not self.nbv.modified:
            self.nbv.shutdown_kernel(); return False
        self.nbv._confirm_discard(lambda: (setattr(self, "_closing", True), self.nbv.shutdown_kernel(), self.close()))
        return True
