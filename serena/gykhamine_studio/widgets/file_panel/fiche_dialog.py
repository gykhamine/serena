"""fiche_dialog — « Fiche » d'un fichier : cartographie de ce qu'il utilise, de qui l'utilise, de ses fonctions et de l'impact d'une modification.

L'analyse (fiche_fichier.fiche) tourne sur un thread d'arrière-plan ; ce module ne fait qu'afficher son résultat. Tout texte passe par
t()/tf() (catalogues i18n_defaults/*.json, clés « widgets/file_panel/fiche_dialog.py:… »). Chaque fichier cité a deux boutons : ouvrir dans
l'éditeur, ou « fiche de ce fichier » (la fiche se recentre sur lui : on navigue ainsi dans la cartographie, retour possible)."""
from __future__ import annotations
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango
from ...i18n import t, tf
from ...erreurs import signaler_erreur
from ...config import set_margins, enable_window_controls, close_routed
from ...async_utils import run_async
from ...fiche_fichier import fiche as analyser_fiche, usages as chercher_usages

def _size_text(n: int) -> str:
    for unit in ("o", "Ko", "Mo"):
        if n < 1024 or unit == "Mo":
            return f"{n} {unit}" if unit == "o" else f"{n:.1f} {unit}"
        n /= 1024
    return ""


def _lang_text(code: str) -> str:
    return {"python": t("widgets/file_panel/fiche_dialog.py:lang_python"),
            "javascript": t("widgets/file_panel/fiche_dialog.py:lang_javascript"),
            "html": t("widgets/file_panel/fiche_dialog.py:lang_html"),
            "css": t("widgets/file_panel/fiche_dialog.py:lang_css"),
            "shell": t("widgets/file_panel/fiche_dialog.py:lang_shell"),
            "c": t("widgets/file_panel/fiche_dialog.py:lang_c"),
            "text": t("widgets/file_panel/fiche_dialog.py:lang_text"),
            "data": t("widgets/file_panel/fiche_dialog.py:lang_data")}.get(code, t("widgets/file_panel/fiche_dialog.py:lang_other"))


def _kind_text(code: str) -> str:
    return {"import": t("widgets/file_panel/fiche_dialog.py:kind_import"),
            "lazy": t("widgets/file_panel/fiche_dialog.py:kind_lazy"),
            "string": t("widgets/file_panel/fiche_dialog.py:kind_string"),
            "include": t("widgets/file_panel/fiche_dialog.py:kind_include"),
            "asset": t("widgets/file_panel/fiche_dialog.py:kind_asset"),
            "source": t("widgets/file_panel/fiche_dialog.py:kind_source")}.get(code, code)


def _def_kind_text(code: str) -> str:
    return {"function": t("widgets/file_panel/fiche_dialog.py:def_function"),
            "class": t("widgets/file_panel/fiche_dialog.py:def_class"),
            "method": t("widgets/file_panel/fiche_dialog.py:def_method"),
            "const": t("widgets/file_panel/fiche_dialog.py:def_const"),
            "var": t("widgets/file_panel/fiche_dialog.py:def_var"),
            "attr": t("widgets/file_panel/fiche_dialog.py:def_attr")}.get(code, code)


def _how_text(code: str) -> str:
    return {"import": t("widgets/file_panel/fiche_dialog.py:how_import"),
            "imported": t("widgets/file_panel/fiche_dialog.py:how_imported"),
            "attr": t("widgets/file_panel/fiche_dialog.py:how_attr"),
            "star": t("widgets/file_panel/fiche_dialog.py:how_star"),
            "name": t("widgets/file_panel/fiche_dialog.py:how_name")}.get(code, code)


def _hit_how_text(code: str) -> str:
    return t("widgets/file_panel/fiche_dialog.py:explore_how_" + code) if code in ("definition", "import", "attr", "name", "string", "text") else code


def _external_text(code: str) -> str:
    return {"stdlib": t("widgets/file_panel/fiche_dialog.py:ext_stdlib"),
            "third": t("widgets/file_panel/fiche_dialog.py:ext_third")}.get(code, t("widgets/file_panel/fiche_dialog.py:ext_unresolved"))


def _lines_text(lines) -> str:
    ls = sorted(set(lines))
    return tf("widgets/file_panel/fiche_dialog.py:line_fmt", ", ".join(str(n) for n in ls))


def _group(items, key):
    """Regroupe une liste de dicts par `key` en conservant l'ordre d'apparition : {clé: [dict…]}."""
    out: dict = {}
    for it in items:
        out.setdefault(key(it), []).append(it)
    return out


class FicheRendu:
    """Rendu des onglets de la fiche : tout ce qui construit les pages à partir d'un dict fiche() ; l'hôte fournit pages, stack, root, status, _cur, _goto, _open."""

    @staticmethod
    def _icon_btn(icon, tip, cb):
        b = Gtk.Button(icon_name=icon, tooltip_text=tip, valign=Gtk.Align.CENTER, css_classes=["flat"])
        b.connect("clicked", cb)
        return b

    @staticmethod
    def _clear(box):
        c = box.get_first_child()
        while c is not None:
            nxt = c.get_next_sibling()
            box.remove(c)
            c = nxt

    def _set_title(self, name, text):
        self.stack.get_page(self.stack.get_child_by_name(name)).set_title(text)

    def _heading(self, text):
        return Gtk.Label(label=text, xalign=0, wrap=True, css_classes=["heading"])

    def _note(self, text):
        return Gtk.Label(label=text, xalign=0, wrap=True, css_classes=["dim-label"])

    def _file_row(self, rel, sub="", nav=True):
        """Ligne « fichier » : chemin, détail grisé, et (si le fichier existe dans le projet) boutons ouvrir / fiche."""
        row = Gtk.Box(spacing=6)
        set_margins(row, 6)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
        col.append(Gtk.Label(label=rel, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.CHAR))
        if sub:
            col.append(Gtk.Label(label=sub, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, css_classes=["dim-label", "caption"]))
        row.append(col)
        if nav:
            row.append(self._icon_btn("dialog-information-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_fiche"), lambda *_b, r=rel: self._goto(r)))
            row.append(self._icon_btn("document-edit-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_open"), lambda *_b, r=rel: self._open(r)))
        return row

    def _list(self, rows):
        """ListBox « boxed-list » de toutes les lignes, sans plafond."""
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE, css_classes=["boxed-list"])
        for r in rows:
            lb.append(r)
        return lb

    def _lazy_expander(self, label, build, expanded=False, markup=False):
        """Expander dont le contenu n'est construit qu'à la première ouverture (des centaines de fonctions restent instantanées)."""
        exp = Gtk.Expander(label=label, use_markup=markup)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(inner, 6)
        exp.set_child(inner)
        state = {"done": False}

        def _fill(*_):
            if exp.get_expanded() and not state["done"]:
                state["done"] = True
                build(inner)
        exp.connect("notify::expanded", _fill)
        if expanded:
            exp.set_expanded(True)
        return exp

    def _levels(self, page, levels, head_key, none_text, key1, keyn):
        if not levels:
            page.append(self._note(none_text))
            return
        page.append(self._heading(tf(head_key, sum(len(lv) for lv in levels))))
        for i, lv in enumerate(levels, 1):
            label = tf(key1, len(lv)) if i == 1 else tf(keyn, i, len(lv))
            page.append(self._lazy_expander(label, lambda inner, files=lv: inner.append(self._list([self._file_row(f) for f in files])), expanded=(i == 1)))

    def _render_impact(self, data):
        page = self.pages["impact"]
        self._levels(page, data["impact"], "widgets/file_panel/fiche_dialog.py:impact_head", t("widgets/file_panel/fiche_dialog.py:impact_none"),
                     "widgets/file_panel/fiche_dialog.py:impact_level_1", "widgets/file_panel/fiche_dialog.py:impact_level_n")
        page.append(Gtk.Separator())
        self._levels(page, data["needs"], "widgets/file_panel/fiche_dialog.py:needs_head", t("widgets/file_panel/fiche_dialog.py:needs_none"),
                     "widgets/file_panel/fiche_dialog.py:needs_level_1", "widgets/file_panel/fiche_dialog.py:needs_level_n")

    # ── onglet Arbre : ce que le fichier utilise / qui l'utilise, en arbre ; un fichier se déplie à la demande (jamais tout d'un coup) ──
    def _tree_node(self, rel, adj, chemin, ouvert=False):
        """Un nœud : flèche (si le fichier a des voisins), nom, nombre de voisins, boutons fiche / ouvrir ; enfants construits au premier dépliage.
        `chemin` = ancêtres : un voisin déjà dans le chemin est un cycle, affiché sans flèche (sinon l'arbre ne finirait jamais)."""
        K = "widgets/file_panel/fiche_dialog.py:"
        enfants = adj.get(rel, [])
        node = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        tete = Gtk.Box(spacing=4)
        fleche = Gtk.ToggleButton(icon_name="pan-end-symbolic", css_classes=["flat"], valign=Gtk.Align.CENTER, tooltip_text=t(K + "tree_toggle"), sensitive=bool(enfants) and rel not in chemin)
        tete.append(fleche)
        sub = tf(K + "tree_count", len(enfants)) if enfants else ""
        if rel in chemin:
            sub = t(K + "tree_cycle")
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, hexpand=True)
        col.append(Gtk.Label(label=rel, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.CHAR))
        if sub:
            col.append(Gtk.Label(label=sub, xalign=0, css_classes=["dim-label", "caption"]))
        tete.append(col)
        tete.append(self._icon_btn("dialog-information-symbolic", t(K + "btn_fiche"), lambda *_b, r=rel: self._goto(r)))
        tete.append(self._icon_btn("document-edit-symbolic", t(K + "btn_open"), lambda *_b, r=rel: self._open(r)))
        node.append(tete)
        if enfants and rel not in chemin:
            sous = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_start=22, visible=False)
            node.append(sous)
            etat = {"fait": False}

            def _bascule(b):
                if b.get_active() and not etat["fait"]:
                    etat["fait"] = True
                    for c in enfants:
                        sous.append(self._tree_node(c, adj, chemin | {rel}))
                b.set_icon_name("pan-down-symbolic" if b.get_active() else "pan-end-symbolic")
                sous.set_visible(b.get_active())
            fleche.connect("toggled", _bascule)
            if ouvert:
                fleche.set_active(True)
        return node

    def _render_tree(self, data):
        page, K = self.pages["tree"], "widgets/file_panel/fiche_dialog.py:"
        page.append(self._note(t(K + "tree_hint")))
        for cle, vide, titre in (("needs", "needs_none", "tree_needs_head"), ("impact", "impact_none", "tree_impact_head")):
            adj = data["tree"][cle]
            page.append(self._heading(t(K + titre)))
            page.append(self._tree_node(data["rel"], adj, frozenset(), ouvert=True) if adj.get(data["rel"]) else self._note(t(K + vide)))

    def _edge_sub(self, edges):
        kinds = sorted({_kind_text(e["kind"]) for e in edges})
        names = sorted({n for e in edges for n in e["names"]})
        parts = [", ".join(kinds), _lines_text([e["line"] for e in edges])]
        if names:
            parts.append(tf("widgets/file_panel/fiche_dialog.py:names_fmt", ", ".join(names)))
        return " · ".join(parts)

    def _render_links(self, page, edges, key, external, empty_text):
        if not edges and not external:
            page.append(self._note(empty_text))
            return
        groups = _group(edges, lambda e: e[key])
        if groups:
            page.append(self._list([self._file_row(rel, self._edge_sub(es)) for rel, es in groups.items()]))
        if external:
            page.append(self._heading(t("widgets/file_panel/fiche_dialog.py:external_head")))
            ext_groups = _group(external, lambda e: (e["label"], e["external"]))
            rows = []
            for (label, tag), es in ext_groups.items():
                names = sorted({n for e in es for n in e["names"]})
                sub = _external_text(tag) + (" · " + tf("widgets/file_panel/fiche_dialog.py:names_fmt", ", ".join(names)) if names else "")
                rows.append(self._file_row(label, sub, nav=False))
            page.append(self._list(rows))

    def _render_defs(self, data):
        page = self.pages["defs"]
        if not data["defs"]:
            page.append(self._note(t("widgets/file_panel/fiche_dialog.py:defs_empty")))
            return
        page.append(self._note(t("widgets/file_panel/fiche_dialog.py:defs_hint")))
        for d in data["defs"]:
            name = f"{d['parent']}.{d['name']}" if d["parent"] else d["name"]
            usage = (tf("widgets/file_panel/fiche_dialog.py:def_usage_approx", d["used_total"]) if d["approx"]
                     else tf("widgets/file_panel/fiche_dialog.py:def_usage", d["used_total"]))
            bits = [_def_kind_text(d["kind"]), tf("widgets/file_panel/fiche_dialog.py:line_fmt", d["line"]), usage]
            if d["internal"]:
                bits.append(tf("widgets/file_panel/fiche_dialog.py:def_internal", d["internal"]))
            label = f"<b>{GLib.markup_escape_text(name)}</b>   <small>{GLib.markup_escape_text(' · '.join(bits))}</small>"
            page.append(self._lazy_expander(label, lambda inner, dd=d: self._fill_def(inner, dd), markup=True))

    # ── exploration à la demande : toutes les utilisations d'UN symbole dans TOUT le projet (rien ne tourne sans clic) ──
    def _explore_row(self, inner, d):
        """Bouton « Explorer… » + zone de résultats ; la recherche ne démarre qu'au clic, puis chaque fichier se déploie à son tour."""
        res = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        btn = Gtk.Button(label=t("widgets/file_panel/fiche_dialog.py:explore_btn"), halign=Gtk.Align.START, css_classes=["suggested-action"])
        state = {"data": None, "linked": False}

        def _show(*_):
            self._clear(res)
            data = state["data"]
            if data is None:
                return
            files = [f for f in data["files"] if f["linked"]] if state["linked"] else data["files"]
            total = sum(len(f["hits"]) for f in files)
            res.append(self._heading(tf("widgets/file_panel/fiche_dialog.py:explore_head", total, len(files), data["scanned"])))
            if not data["files"]:
                res.append(self._note(t("widgets/file_panel/fiche_dialog.py:explore_none")))
                return
            tools = Gtk.Box(spacing=6)
            tog = Gtk.ToggleButton(label=t("widgets/file_panel/fiche_dialog.py:explore_linked_only"), active=state["linked"])
            tog.connect("toggled", lambda b: (state.update(linked=b.get_active()), _show()))
            cp = Gtk.Button(label=t("widgets/file_panel/fiche_dialog.py:explore_copy"))
            cp.connect("clicked", lambda *_b: self._copy_usages(d, files))
            tools.append(tog); tools.append(cp)
            res.append(tools)
            for f in files:
                how = t("widgets/file_panel/fiche_dialog.py:explore_linked") if f["linked"] else t("widgets/file_panel/fiche_dialog.py:explore_byname")
                label = (f"<b>{GLib.markup_escape_text(f['rel'])}</b>   <small>"
                         f"{GLib.markup_escape_text(tf('widgets/file_panel/fiche_dialog.py:explore_file_sub', len(f['hits']), how))}</small>")
                res.append(self._lazy_expander(label, lambda box, ff=f: self._fill_usage_file(box, ff), markup=True))

        def _click(*_):
            btn.set_sensitive(False)
            self._clear(res)
            res.append(self._note(t("widgets/file_panel/fiche_dialog.py:explore_busy")))

            def _done(data):
                btn.set_sensitive(True)
                state["data"] = data
                _show()

            def _err(exc):
                btn.set_sensitive(True)
                self._clear(res)
                res.append(self._note(tf("widgets/file_panel/fiche_dialog.py:error", exc)))

            run_async(lambda: chercher_usages(self.root, self._cur, d["name"], d["parent"], d["line"]), on_done=_done, on_error=_err)
        btn.connect("clicked", _click)
        inner.append(btn)
        inner.append(res)

    def _fill_usage_file(self, box, f):
        """Contenu d'un fichier déployé : boutons fiche / ouvrir, puis chaque ligne trouvée (numéro, nature, extrait)."""
        box.append(self._file_row(f["rel"], "", nav=True))
        for h in f["hits"]:
            row, col = Gtk.Box(spacing=6), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, hexpand=True)
            col.append(Gtk.Label(label=f"{tf('widgets/file_panel/fiche_dialog.py:line_fmt', h['line'])} · {_hit_how_text(h['how'])}", xalign=0, css_classes=["dim-label", "caption"]))
            col.append(Gtk.Label(label=h["text"], xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, css_classes=["monospace"]))
            row.append(col)
            row.append(self._icon_btn("document-edit-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_open"), lambda *_b, r=f["rel"], n=h["line"]: self._open(r, n)))
            box.append(row)

    def _copy_usages(self, d, files):
        name = f"{d['parent']}.{d['name']}" if d["parent"] else d["name"]
        L = [f"# {name} ({self._cur}:{d['line']})"]
        for f in files:
            L.append(f"## {f['rel']}")
            L.extend(f"- {f['rel']}:{h['line']} [{_hit_how_text(h['how'])}] {h['text']}" for h in f["hits"])
        self.get_clipboard().set("\n".join(L))
        self.status.set_text(t("widgets/file_panel/fiche_dialog.py:copied_usages"))
        self.status.set_visible(True)

    def _fill_def(self, inner, d):
        self._explore_row(inner, d)
        inner.append(self._heading(t("widgets/file_panel/fiche_dialog.py:used_by")))
        if not d["used_by"]:
            inner.append(self._note(t("widgets/file_panel/fiche_dialog.py:no_use")))
        else:
            rows = []
            for rel, us in _group(d["used_by"], lambda u: u["rel"]).items():
                hows = ", ".join(sorted({_how_text(u["how"]) for u in us}))
                rows.append(self._file_row(rel, f"{hows} · {_lines_text([u['line'] for u in us])}"))
            inner.append(self._list(rows))
        if d["calls_same"]:
            inner.append(self._heading(t("widgets/file_panel/fiche_dialog.py:calls_same")))
            inner.append(Gtk.Label(label=", ".join(d["calls_same"]), xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True))
        if d["calls_other"]:
            inner.append(self._heading(t("widgets/file_panel/fiche_dialog.py:calls_other")))
            inner.append(self._list([self._file_row(c["rel"], c["name"]) for c in d["calls_other"]]))

    def _line_rows(self, items):
        """Lignes (nom, détail, n° de ligne) avec bouton « ouvrir » qui va à la ligne."""
        rows = []
        for name, sub, line in items:
            row, col = Gtk.Box(spacing=6), Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, hexpand=True)
            set_margins(row, 6)
            col.append(Gtk.Label(label=name, xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, css_classes=["monospace"]))
            col.append(Gtk.Label(label=f"{tf('widgets/file_panel/fiche_dialog.py:line_fmt', line)}" + (" · " + sub if sub else ""), xalign=0, css_classes=["dim-label", "caption"]))
            row.append(col)
            row.append(self._icon_btn("document-edit-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_open"), lambda *_b, n=line: self._open(self._cur, n)))
            rows.append(row)
        return self._list(rows)

    def _diag_sections(self, g):
        """[(clé du titre, nombre, lignes (nom, détail, ligne) | fichiers)] des constats non vides."""
        K = "widgets/file_panel/fiche_dialog.py:diag_"
        return [(K + "cycles", g["cycles"], None), (K + "dead", [(d["name"], _def_kind_text(d["kind"]) + (" · " + t(K + "doubt") if d.get("doubt") else ""), d["line"]) for d in g["dead"]], True),
                (K + "long", [(d["name"], tf(K + "long_item", d["n"]), d["line"]) for d in g["long"]], True),
                (K + "nodoc", [(d["name"], "", d["line"]) for d in g["nodoc"]], True),
                (K + "marks", [(d["text"] or d["tag"], d["tag"], d["line"]) for d in g["marks"]], True),
                (K + "risky", [(d["text"], d["tag"], d["line"]) for d in g["risky"]], True),
                (K + "dyn", [(d["text"], d["tag"], d["line"]) for d in g["dyn"]], True), (K + "tests", g["tests"], None),
                (K + "cx", [(d["name"], tf(K + "cx_item", d["n"]), d["line"]) for d in g.get("cx", [])], True),
                (K + "deep", [(d["name"], tf(K + "deep_item", d["n"]), d["line"]) for d in g.get("deep", [])], True),
                (K + "params", [(d["name"], tf(K + "params_item", d["n"]), d["line"]) for d in g.get("params", [])], True),
                (K + "mutdef", [(d["name"], "", d["line"]) for d in g.get("mutdef", [])], True),
                (K + "unused", [(d["name"], "", d["line"]) for d in g.get("unused", [])], True),
                (K + "dupstr", [(d["name"], tf(K + "dupstr_item", d["n"]), d["line"]) for d in g.get("dupstr", [])], True),
                (K + "dupfn", [(d["name"], tf(K + "dupfn_item", d["other"]), d["line"]) for d in g.get("dupfn", [])], True),
                (K + "swallow", [(d["name"], t(K + "swallow_" + d["tag"]), d["line"]) for d in g.get("swallow", [])], True),
                (K + "unreach", [(d["name"], d["tag"], d["line"]) for d in g.get("unreach", [])], True),]

    def _render_diag(self, g):
        """Onglet Diagnostic : risque, rôle, couplage, puis chaque constat non vide (cycles, code mort, fonctions longues, sans docstring,
        marqueurs, appels sensibles, tests associés) — tout vient de l'index déjà construit."""
        page, K = self.pages["diag"], "widgets/file_panel/fiche_dialog.py:diag_"
        page.append(self._heading(tf(K + "risk", t(K + "risk_" + g["risk"]))))
        page.append(self._note(t(K + "role_" + g["role"]) + " · " + tf(K + "coupling", g["ca"], g["ce"], g["instab"])))
        if g.get("metrics"):
            page.append(self._note(tf(K + "metrics", *(g["metrics"][k] for k in ("code", "comment", "blank", "ratio")))))
        shown = False
        for key, items, lined in self._diag_sections(g):
            if not items:
                continue
            shown = True
            if len(items) > 100:   # des centaines de lignes : construites à l'ouverture seulement
                page.append(self._lazy_expander(tf(key, len(items)), lambda box, i=items, l=lined: box.append(self._line_rows(i) if l else self._list([self._file_row(f) for f in i]))))
                continue
            page.append(self._heading(tf(key, len(items))))
            page.append(self._line_rows(items) if lined else self._list([self._file_row(f) for f in items]))
        if not shown:
            page.append(self._note(t(K + "none")))

    # ── onglet Modules : cartographie du dossier du fichier et de ses liens avec les autres dossiers du projet ─────────────────
    @staticmethod
    def _mod_name(m):
        return m or t("widgets/file_panel/fiche_dialog.py:mod_root")

    def _mod_stats(self, s):
        K = "widgets/file_panel/fiche_dialog.py:mod_"
        txt = tf(K + "stats", s["n_files"], s["n_lines"], s["ce"], s["ca"], s["instab"])
        return txt + (" · " + tf(K + "cohesion", s["cohesion"], s["internal"]) if s["internal"] + s["external"] else "")

    def _mod_block(self, page, head_key, items, by_key):
        """Un déroulant par module lié : ses fichiers (boutons fiche / ouvrir) et, en grisé, les fichiers du côté opposé concernés."""
        if not items:
            return
        page.append(self._heading(tf(head_key, len(items))))
        for i in items:
            page.append(self._lazy_expander(tf("widgets/file_panel/fiche_dialog.py:mod_link_label", self._mod_name(i["mod"]), i["n"]),
                                            lambda inner, fs=i["files"]: inner.append(self._list([self._file_row(f["rel"], tf(by_key, ", ".join(f["by"])) if f["by"] else "") for f in fs]))))

    def _mod_levels(self, page, levels, head_key):
        """Modules touchés (ou nécessaires) par niveaux : direct d'abord, puis indirects."""
        if not levels:
            return
        K = "widgets/file_panel/fiche_dialog.py:mod_"
        page.append(self._heading(tf(head_key, sum(len(lv) for lv in levels))))
        for i, lv in enumerate(levels, 1):
            label = tf(K + "level_1", len(lv)) if i == 1 else tf(K + "level_n", i, len(lv))
            page.append(self._lazy_expander(label, lambda inner, ms=lv: inner.append(self._list([self._file_row(self._mod_name(m), nav=False) for m in ms])), expanded=(i == 1)))

    def _render_modules(self, mp):
        page, K, s = self.pages["modules"], "widgets/file_panel/fiche_dialog.py:mod_", mp["self"]
        page.append(self._heading(tf(K + "head", self._mod_name(s["mod"]))))
        page.append(self._note(self._mod_stats(s)))
        page.append(self._note(t(K + "hint")))
        if mp["cycles"]:
            page.append(self._heading(tf(K + "cycles", len(mp["cycles"]))))
            page.append(self._note(", ".join(self._mod_name(m) for m in mp["cycles"])))
        if not (mp["file_uses"] or mp["file_used_by"]):
            page.append(self._note(t(K + "file_none")))
        self._mod_block(page, K + "file_uses", mp["file_uses"], K + "by_fmt")
        self._mod_block(page, K + "file_used_by", mp["file_used_by"], K + "uses_fmt")
        page.append(Gtk.Separator())
        fs = mp["files"]
        page.append(self._lazy_expander(tf(K + "files_head", len(fs)), lambda inner: inner.append(self._list([self._file_row(
            f["rel"], (t(K + "this_file") + " · " if f["rel"] == self._cur else "") + tf(K + "file_fmt", f["lines"], f["ext_in"], f["ext_out"], f["int_in"], f["int_out"])) for f in fs])),
            expanded=len(fs) <= 30))
        for items, head, none, by in ((mp["uses"], "uses_head", "uses_none", "by_fmt"), (mp["used_by"], "used_by_head", "used_by_none", "uses_fmt")):
            if items:
                self._mod_block(page, K + head, items, K + by)
            else:
                page.append(self._note(t(K + none)))
        self._mod_levels(page, mp["needs"], K + "needs_head")
        self._mod_levels(page, mp["impact"], K + "impact_head")
        page.append(Gtk.Separator())
        page.append(self._lazy_expander(tf(K + "all_head", len(mp["all"])), lambda inner: inner.append(self._list([self._file_row(
            self._mod_name(m["mod"]), (t(K + "this_module") + " · " if m["mod"] == s["mod"] else "") + self._mod_stats(m), nav=False) for m in mp["all"]]))))

    def _render_mentions(self, data):
        page = self.pages["mentions"]
        if not data["mentions"]:
            page.append(self._note(t("widgets/file_panel/fiche_dialog.py:mentions_empty")))
            return
        page.append(self._note(t("widgets/file_panel/fiche_dialog.py:mentions_hint")))
        rows = []
        for m in data["mentions"]:
            sub = _lines_text(m["lines"])
            if m["doc"]:
                sub = t("widgets/file_panel/fiche_dialog.py:mention_doc") + " · " + sub
            rows.append(self._file_row(m["rel"], sub))
        page.append(self._list(rows))

    def _render_onglets(self, data):
        """Titres et contenu des 8 onglets (impact, arbre, utilise, utilisé par, définitions, mentions, diagnostic, modules) à partir d'un dict de type fiche() —
        partagé avec la fiche d'un bloc (widgets/block_fiche_dialog.py), qui fournit le même dict restreint aux lignes du bloc."""
        out_int = [e for e in data["out"] if e["dst"]]
        out_ext = [e for e in data["out"] if not e["dst"]]
        n_uses = len({e["dst"] for e in out_int})
        n_users = len({e["src"] for e in data["inn"]})
        impact_total = sum(len(lv) for lv in data["impact"])
        self._set_title("impact", t("widgets/file_panel/fiche_dialog.py:tab_impact"))
        self._set_title("tree", t("widgets/file_panel/fiche_dialog.py:tab_tree"))
        self._set_title("out", tf("widgets/file_panel/fiche_dialog.py:tab_out", n_uses))
        self._set_title("inn", tf("widgets/file_panel/fiche_dialog.py:tab_in", n_users))
        self._set_title("defs", tf("widgets/file_panel/fiche_dialog.py:tab_defs", len(data["defs"])))
        self._set_title("mentions", tf("widgets/file_panel/fiche_dialog.py:tab_mentions", len(data["mentions"])))
        self._set_title("diag", t("widgets/file_panel/fiche_dialog.py:tab_diag"))
        self._set_title("modules", tf("widgets/file_panel/fiche_dialog.py:tab_modules", len({i["mod"] for i in data["modules"]["uses"] + data["modules"]["used_by"]})))
        self._render_impact(data)
        self._render_tree(data)
        self._render_diag(data["diag"])
        self._render_modules(data["modules"])
        self._render_links(self.pages["out"], out_int, "dst", out_ext, t("widgets/file_panel/fiche_dialog.py:out_empty"))
        self._render_links(self.pages["inn"], data["inn"], "src", [], t("widgets/file_panel/fiche_dialog.py:in_empty"))
        self._render_defs(data)
        self._render_mentions(data)

    def _export_lignes(self, d, L):
        """Ajoute à la liste `L` le texte de toutes les sections de la fiche `d` (impact, utilise, utilisé par, définitions, mentions, modules, diagnostic)."""
        def block(title, levels, k1, kn):
            L.append(f"## {title}")
            for i, lv in enumerate(levels, 1):
                L.append(f"### {tf(k1, len(lv)) if i == 1 else tf(kn, i, len(lv))}")
                L.extend(f"- {f}" for f in lv)
            L.append("")
        block(t("widgets/file_panel/fiche_dialog.py:tab_impact"), d["impact"], "widgets/file_panel/fiche_dialog.py:impact_level_1", "widgets/file_panel/fiche_dialog.py:impact_level_n")
        block(t("widgets/file_panel/fiche_dialog.py:needs_title"), d["needs"], "widgets/file_panel/fiche_dialog.py:needs_level_1", "widgets/file_panel/fiche_dialog.py:needs_level_n")
        L.append("## " + tf("widgets/file_panel/fiche_dialog.py:tab_in", len({e["src"] for e in d["inn"]})))
        for src, es in _group(d["inn"], lambda e: e["src"]).items():
            L.append(f"- {src} ({self._edge_sub(es)})")
        L.append("")
        L.append("## " + tf("widgets/file_panel/fiche_dialog.py:tab_out", len({e["dst"] for e in d["out"] if e["dst"]})))
        for e in d["out"]:
            L.append(f"- {e['dst'] or e['label']} ({_kind_text(e['kind'])}, {_lines_text([e['line']])})")
        L.append("")
        L.append("## " + tf("widgets/file_panel/fiche_dialog.py:tab_defs", len(d["defs"])))
        for df in d["defs"]:
            who = sorted({u["rel"] for u in df["used_by"]})
            L.append(f"- {df['parent'] + '.' if df['parent'] else ''}{df['name']} ({_def_kind_text(df['kind'])}, "
                     f"{tf('widgets/file_panel/fiche_dialog.py:line_fmt', df['line'])}) → {', '.join(who) if who else '∅'}")
        L.append("")
        L.append("## " + tf("widgets/file_panel/fiche_dialog.py:tab_mentions", len(d["mentions"])))
        L.extend(f"- {m['rel']} ({_lines_text(m['lines'])})" for m in d["mentions"])
        mp, K = d["modules"], "widgets/file_panel/fiche_dialog.py:mod_"
        L += ["", "## " + tf("widgets/file_panel/fiche_dialog.py:tab_modules", len({i["mod"] for i in mp["uses"] + mp["used_by"]})),
              tf(K + "head", self._mod_name(mp["self"]["mod"])), self._mod_stats(mp["self"])]
        if mp["cycles"]:
            L.append("### " + tf(K + "cycles", len(mp["cycles"])))
            L.extend(f"- {self._mod_name(m)}" for m in mp["cycles"])
        for key, items in ((K + "file_uses", mp["file_uses"]), (K + "file_used_by", mp["file_used_by"]), (K + "uses_head", mp["uses"]), (K + "used_by_head", mp["used_by"])):
            if items:
                L.append("### " + tf(key, len(items)))
                L.extend("- " + tf(K + "link_label", self._mod_name(i["mod"]), i["n"]) + " : " + ", ".join(f["rel"] for f in i["files"]) for i in items)
        g = d["diag"]
        L += ["", "## " + t("widgets/file_panel/fiche_dialog.py:tab_diag"), tf("widgets/file_panel/fiche_dialog.py:diag_risk", t("widgets/file_panel/fiche_dialog.py:diag_risk_" + g["risk"]))]
        if g.get("metrics"):
            L.append(tf("widgets/file_panel/fiche_dialog.py:diag_metrics", *(g["metrics"][k] for k in ("code", "comment", "blank", "ratio"))))
        for key, items, lined in self._diag_sections(g):
            if items:
                L.append("### " + tf(key, len(items)))
                L.extend(f"- {i[0]} ({i[2]})" if lined else f"- {i}" for i in items)


class FicheDialog(FicheRendu, Gtk.Window):
    def __init__(self, parent, root, path, open_file=None):
        super().__init__()
        if parent:
            self.set_transient_for(parent)
        self.set_default_size(860, 720)
        enable_window_controls(self, t("widgets/file_panel/fiche_dialog.py:window_title"))
        self.root, self.open_file = Path(root), open_file
        self._history: list[str] = []
        self._cur: str | None = None
        self._token = 0
        self._data: dict | None = None

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        self.set_child(box)

        top = Gtk.Box(spacing=6)
        self.btn_back = self._icon_btn("go-previous-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_back"), self._back)
        self.btn_back.set_sensitive(False)
        self.title_lbl = Gtk.Label(xalign=0, hexpand=True, wrap=True, wrap_mode=Pango.WrapMode.CHAR, selectable=True, css_classes=["title-3"])
        self.btn_open = self._icon_btn("document-edit-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_open"), lambda *_: self._open(self._cur))
        self.btn_refresh = self._icon_btn("view-refresh-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_refresh"), lambda *_: self._load(self._cur, True))
        self.btn_copy = self._icon_btn("edit-copy-symbolic", t("widgets/file_panel/fiche_dialog.py:btn_copy"), self._copy)
        for w in (self.btn_back, self.title_lbl, self.btn_open, self.btn_refresh, self.btn_copy):
            top.append(w)
        self.meta = Gtk.Label(xalign=0, css_classes=["dim-label"])
        self.summary = Gtk.Label(xalign=0, wrap=True)
        self.status = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])

        self.stack = Gtk.Stack(vexpand=True, hexpand=True, transition_type=Gtk.StackTransitionType.NONE)
        self.pages: dict[str, Gtk.Box] = {}
        for name in ("impact", "tree", "out", "inn", "defs", "mentions", "diag", "modules"):
            content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
            set_margins(content, 4)
            self.pages[name] = content
            self.stack.add_titled(Gtk.ScrolledWindow(child=content, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER), name, name)
        switcher = Gtk.StackSwitcher(stack=self.stack, halign=Gtk.Align.START)
        for w in (top, self.meta, self.summary, self.status, switcher, self.stack):
            box.append(w)
        self._load(self._rel(path))

    # ── utilitaires ────────────────────────────────────────────────────────────────────────────────────────────────────
    def _rel(self, path) -> str:
        p = Path(path)
        try:
            return p.resolve().relative_to(self.root.resolve()).as_posix() if p.is_absolute() else p.as_posix()
        except ValueError:
            return p.as_posix()

    # ── chargement ─────────────────────────────────────────────────────────────────────────────────────────────────────
    def _load(self, rel, refresh=False):
        self._token += 1
        token = self._token
        self._cur = rel
        self.title_lbl.set_text(rel)
        self.status.set_text(t("widgets/file_panel/fiche_dialog.py:analyzing"))
        self.status.set_visible(True)
        self.btn_back.set_sensitive(bool(self._history))

        def _done(data):
            if token == self._token:
                self._render(data)

        def _err(exc):
            if token == self._token:
                self.status.set_text(tf("widgets/file_panel/fiche_dialog.py:error", exc))

        run_async(lambda: analyser_fiche(self.root, rel, refresh), on_done=_done, on_error=_err)

    def _goto(self, rel):
        if rel == self._cur:
            return
        if self._cur:
            self._history.append(self._cur)
        self._load(rel)

    def _back(self, *_):
        if self._history:
            self._load(self._history.pop())

    def _open(self, rel, line=0):
        if not rel or self.open_file is None:
            return
        try:
            self.open_file(self.root / rel, line) if line else self.open_file(self.root / rel)
        except Exception:
            signaler_erreur()
        close_routed(self)   # la fiche est une page plein cadre : on la ferme pour laisser voir le fichier ouvert

    # ── rendu ──────────────────────────────────────────────────────────────────────────────────────────────────────────
    def _render(self, data):
        self._data = data
        for p in self.pages.values():
            self._clear(p)
        if not data.get("found"):
            self.status.set_text(tf("widgets/file_panel/fiche_dialog.py:not_found", data.get("rel", "")))
            self.meta.set_text(""); self.summary.set_text("")
            return
        self.status.set_visible(False)
        out_int = [e for e in data["out"] if e["dst"]]
        out_ext = [e for e in data["out"] if not e["dst"]]
        n_uses = len({e["dst"] for e in out_int})
        n_users = len({e["src"] for e in data["inn"]})
        impact_total = sum(len(lv) for lv in data["impact"])
        self.meta.set_text(tf("widgets/file_panel/fiche_dialog.py:meta", _lang_text(data["lang"]), _size_text(data["size"]), data["lines"]))
        txt = tf("widgets/file_panel/fiche_dialog.py:summary", n_uses, n_users, impact_total)
        if data.get("error"):
            txt += "\n" + tf("widgets/file_panel/fiche_dialog.py:syntax_error", data["error"])
        self.summary.set_text(txt)
        self._render_onglets(data)

    # ── export texte ───────────────────────────────────────────────────────────────────────────────────────────────────
    def _copy(self, *_):
        d = self._data
        if not d or not d.get("found"):
            return
        L = [f"# {d['rel']}", self.meta.get_text(), self.summary.get_text(), ""]

        self._export_lignes(d, L)
        self.get_clipboard().set("\n".join(L))
        self.status.set_text(t("widgets/file_panel/fiche_dialog.py:copied"))
        self.status.set_visible(True)


def show_fiche_dialog(parent, root, path, open_file=None):
    """Ouvre la fiche de `path` (fichier du projet `root`). `open_file(Path)` : ouverture dans l'éditeur (boutons « ouvrir »)."""
    from .retract import retracter_a_la_fermeture
    retracter_a_la_fermeture(FicheDialog(parent, root, path, open_file)).present()  # fermée = explorateur replié
