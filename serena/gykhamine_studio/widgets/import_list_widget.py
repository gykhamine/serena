"""Éditeur visuel du bloc "import" — Serena
=================================================================
§correctif « imports en texte brut » : chaque ligne d'import
(Python import/from, JS import...from, C/C++ #include) était une
seule chaîne retapée à la main dans un Gtk.Entry — plus proche d'un
"leaf" opaque que d'un vrai formulaire no-code. Ce widget reparse
désormais chaque ligne via import_ir.py (§ voir ce module) et affiche
des champs dédiés (module, alias, noms importés...) ; seule une ligne
dont la syntaxe n'est reconnue par AUCUNE des formes courantes
retombe sur l'édition texte libre d'origine (§70/§71 : zone non
reconnue préservée telle quelle, jamais mal interprétée).

Le bouton "🧩 Parcourir un module Python" reste inchangé : il réutilise
TEL QUEL l'explorateur universel déjà construit pour insérer un appel
de dépendance (widgets/universal_builder_dialog.open_dependency_picker,
transmis ici via ``on_open_dependency``) — seul son résultat
``imports`` (liste de racines de module) est utilisé, ``code`` (l'appel
généré) est ignoré puisqu'on veut la ligne d'import elle-même."""
from __future__ import annotations
from ..i18n import t, t_const

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import import_ir
from .nocode.node_row import build_node_row
from .nocode.syntax_palette import colorier_element

_LANG_LABEL = {"python": "🐍 Python — import / from", "js": "📜 JavaScript — import",
               "c": "⚙️ C/C++ — #include / préprocesseur"}


class ImportListWidget(Gtk.Box):
    """Widget racine : une ligne par instruction d'import, sans aperçu du
    bloc régénéré (non nécessaire pour ce bouton d'éditeur no-code).
    ``on_open_dependency``, si fourni (Python uniquement), propose le
    bouton "🧩 Parcourir" en plus de l'ajout manuel."""

    def __init__(self, node, on_open_dependency=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.node = node
        self._on_open_dependency = on_open_dependency

        self.append(Gtk.Label(label=t_const(_LANG_LABEL.get(node.lang, node.lang), "widgets/import_list_widget.py"), xalign=0))

        scroller = Gtk.ScrolledWindow(vexpand=True)
        self.list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        scroller.set_child(self.list_box)
        self.append(scroller)

        self._rebuild_rows()

    def _rebuild_rows(self):
        child = self.list_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.list_box.remove(child)
            child = nxt
        for i, line in enumerate(self.node.lines):
            self.list_box.append(self._row_for(i, line))
        self.list_box.append(self._add_bar())

    # ── ligne : formulaire structuré si la syntaxe est reconnue, repli
    #    texte libre sinon ────────────────────────────────────────────
    def _row_for(self, index: int, line: str) -> Gtk.Widget:
        content = self._structured_content(index, line)
        if content is None:
            content = Gtk.Entry(text=line, hexpand=True)
            content.set_tooltip_text(t("widgets/import_list_widget.py:68:38"))
            content.connect("changed", lambda w, i=index: self._on_edit(i, w))
        # build_node_row (§uniformisation 17/09/2026) : table à colonnes,
        # alignement constant -> boutons grisés aux bords.
        return build_node_row(
            "📦", content,
            on_move_up=lambda i=index: self._move(i, -1),
            on_move_down=lambda i=index: self._move(i, 1),
            on_delete=lambda i=index: self._delete(i),
            delete_tooltip=t("widgets/import_list_widget.py:r:78:27"),
            up_sensitive=index > 0, down_sensitive=index < len(self.node.lines) - 1)

    def _structured_content(self, index: int, line: str):
        spec = import_ir.parse_line(self.node.lang, line)
        if spec is None:
            return None
        if self.node.lang == "python":
            return self._python_row(index, spec)
        if self.node.lang == "js":
            return self._js_row(index, spec)
        if self.node.lang == "c":
            return self._c_row(index, spec)
        return None

    def _set_from_spec(self, index: int, spec) -> None:
        self.node.lines[index] = import_ir.render_spec(self.node.lang, spec)

    # -- Python -------------------------------------------------------------
    def _python_row(self, index: int, spec: import_ir.PyImportSpec) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        if spec.form == "import":
            box.append(Gtk.Label(label="import"))
            mod_e = Gtk.Entry(text=spec.module, hexpand=True, placeholder_text=t("widgets/import_list_widget.py:100:80"))
            colorier_element(mod_e, "module")
            box.append(mod_e)
            box.append(colorier_element(Gtk.Label(label="as"), "keyword"))
            alias_e = Gtk.Entry(text=spec.alias, width_chars=10, placeholder_text=t("widgets/import_list_widget.py:103:83"))
            colorier_element(alias_e, "variable")
            box.append(alias_e)

            def _sync(*_a):
                spec.module = mod_e.get_text().strip()
                spec.alias = alias_e.get_text().strip()
                self._set_from_spec(index, spec)
            mod_e.connect("changed", _sync)
            alias_e.connect("changed", _sync)
        else:
            box.append(Gtk.Label(label="from"))
            mod_e = Gtk.Entry(text=spec.module, hexpand=True, placeholder_text=t("widgets/import_list_widget.py:114:80"))
            colorier_element(mod_e, "module")
            box.append(mod_e)
            box.append(Gtk.Label(label="import"))

            def _sync(*_a):
                spec.module = mod_e.get_text().strip()
                self._set_from_spec(index, spec)
            mod_e.connect("changed", _sync)
            box.append(self._names_editor(spec, _sync))
        return box

    # -- JS -------------------------------------------------------------------
    def _js_row(self, index: int, spec: import_ir.JsImportSpec) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        box.append(Gtk.Label(label="import"))

        def _sync(*_a):
            self._set_from_spec(index, spec)

        if spec.style == "namespace":
            box.append(Gtk.Label(label="*"))
            box.append(colorier_element(Gtk.Label(label="as"), "keyword"))
            ns_e = Gtk.Entry(text=spec.namespace_name, width_chars=10, placeholder_text="ns")
            colorier_element(ns_e, "module")
            ns_e.connect("changed", lambda w: (setattr(spec, "namespace_name", w.get_text().strip()), _sync()))
            box.append(ns_e)
        elif spec.style == "default":
            name_e = Gtk.Entry(text=spec.default_name, width_chars=10, placeholder_text=t("widgets/import_list_widget.py:g:141:88"))
            colorier_element(name_e, "variable")
            name_e.connect("changed", lambda w: (setattr(spec, "default_name", w.get_text().strip()), _sync()))
            box.append(name_e)
        elif spec.style == "named":
            default_e = Gtk.Entry(text=spec.default_name, width_chars=8,
                                   placeholder_text=t("widgets/import_list_widget.py:145:53"))
            colorier_element(default_e, "variable")
            default_e.connect("changed",
                               lambda w: (setattr(spec, "default_name", w.get_text().strip()), _sync()))
            box.append(default_e)
            box.append(self._names_editor(spec, _sync))
        # style == "bare" : rien de plus avant le module

        if spec.style != "bare":
            box.append(Gtk.Label(label="from"))
        mod_e = Gtk.Entry(text=spec.module, hexpand=True, placeholder_text=t("widgets/import_list_widget.py:154:76"))
        colorier_element(mod_e, "module")
        mod_e.connect("changed", lambda w: (setattr(spec, "module", w.get_text().strip()), _sync()))
        box.append(mod_e)
        return box

    # -- C/C++ ----------------------------------------------------------------
    def _c_row(self, index: int, spec: import_ir.CIncludeSpec) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        box.append(Gtk.Label(label=t("widgets/import_list_widget.py:162:36")))
        kind_dd = Gtk.DropDown.new_from_strings(["<système> (<>)", "\"projet\" (\"\")"])
        kind_dd.set_selected(0 if spec.angled else 1)
        box.append(kind_dd)
        header_e = Gtk.Entry(text=spec.header, hexpand=True, placeholder_text=t("widgets/import_list_widget.py:166:79"))
        colorier_element(header_e, "module")
        box.append(header_e)

        def _sync(*_a):
            spec.angled = kind_dd.get_selected() == 0
            spec.header = header_e.get_text().strip()
            self._set_from_spec(index, spec)
        kind_dd.connect("notify::selected", _sync)
        header_e.connect("changed", _sync)
        return box

    # -- sous-liste de noms importés (Python from-import / JS named) --------
    def _names_editor(self, spec, on_change) -> Gtk.Widget:
        """Une puce "nom [as alias]" par nom importé, ＋ pour en ajouter
        — jamais une chaîne "a, b as c" combinée retapée à la main."""
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

        def _rebuild():
            child = box.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                box.remove(child)
                child = nxt
            for j, (name, alias) in enumerate(spec.names):
                chip = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
                name_e = Gtk.Entry(text=name, width_chars=8, placeholder_text=t("widgets/import_list_widget.py:g:192:78"))
                colorier_element(name_e, "attribute")
                alias_e = Gtk.Entry(text=alias, width_chars=8, placeholder_text=t("widgets/import_list_widget.py:192:81"))
                colorier_element(alias_e, "variable")

                def _sync(*_a, jj=j, ne=name_e, ae=alias_e):
                    spec.names[jj] = (ne.get_text().strip(), ae.get_text().strip())
                    on_change()
                name_e.connect("changed", _sync)
                alias_e.connect("changed", _sync)
                chip.append(name_e)
                chip.append(colorier_element(Gtk.Label(label="as"), "keyword"))
                chip.append(alias_e)
                rm = Gtk.Button(icon_name="user-trash-symbolic", css_classes=["flat"])
                rm.set_tooltip_text(t("widgets/import_list_widget.py:tip_rm_name"))

                def _del(_w, jj=j):
                    if 0 <= jj < len(spec.names):
                        del spec.names[jj]
                    _rebuild()
                    on_change()
                rm.connect("clicked", _del)
                chip.append(rm)
                box.append(chip)
            add_btn = Gtk.Button(icon_name="list-add-symbolic", css_classes=["flat"])
            add_btn.set_tooltip_text(t("widgets/import_list_widget.py:213:38"))

            def _add(_w):
                spec.names.append(("", ""))
                _rebuild()
                on_change()
            add_btn.connect("clicked", _add)
            box.append(add_btn)

        _rebuild()
        return box

    def _add_bar(self) -> Gtk.Widget:
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        add_btn = Gtk.Button( icon_name="list-add-symbolic")
        add_btn.set_tooltip_text(t("widgets/import_list_widget.py:228:34"))
        add_btn.add_css_class("flat")
        add_btn.connect("clicked", lambda w: self._insert_blank())
        bar.append(add_btn)
        if self.node.lang == "python" and self._on_open_dependency:
            browse_btn = Gtk.Button( icon_name="view-grid-symbolic")
            browse_btn.set_tooltip_text(t("widgets/import_list_widget.py:234:41"))
            browse_btn.add_css_class("flat")
            browse_btn.connect("clicked", lambda w: self._browse())
            bar.append(browse_btn)
        return bar

    def _on_edit(self, index: int, widget):
        self.node.lines[index] = widget.get_text()

    def _move(self, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(self.node.lines) and 0 <= j < len(self.node.lines):
            self.node.lines[index], self.node.lines[j] = self.node.lines[j], self.node.lines[index]
        self._rebuild_rows()

    def _delete(self, index: int):
        if 0 <= index < len(self.node.lines):
            del self.node.lines[index]
        self._rebuild_rows()

    def _insert_blank(self):
        # Formes reconnues par défaut (jamais vides) pour que la nouvelle
        # ligne s'ouvre directement en formulaire structuré plutôt qu'en
        # repli texte libre.
        placeholder = {"python": "import module", "js": "import 'module';",
                        "c": "#include <en_tete.h>"}.get(self.node.lang, "")
        self.node.lines.append(placeholder)
        self._rebuild_rows()

    def _browse(self):
        def _apply(code: str, imports: list) -> None:
            # `code` (l'appel généré par l'explorateur) est ignoré ici —
            # seule `imports` (racines de module) nous intéresse : c'est
            # une LIGNE D'IMPORT qu'on veut, pas un appel.
            for root in imports or []:
                line = f"import {root}"
                if not any(line in existing for existing in self.node.lines):
                    self.node.lines.append(line)
            self._rebuild_rows()
        self._on_open_dependency(_apply)

    def get_node(self):
        return self.node
