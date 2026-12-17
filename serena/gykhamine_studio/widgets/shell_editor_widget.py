"""Éditeur visuel de logique Bash imbriquée — Serena
==============================================================
Quatrième langage du no-code des blocs (avec Python, JavaScript et C/C++) :
même patron que js_editor_widget.JsEditorWidget — le moteur de
reconstruction/déplacement/suppression est partagé (widgets/nocode/
tree_ops.py), l'arbre vient de shell_ir.py (seul responsable du
découpage et de la régénération), ce widget n'est qu'une vue GTK récursive.

Ce qui est propre à Bash : conditions `[ … ]`/commande (avec un menu de
conditions courantes), `for x in liste` ou `for ((…))`, `case` (cas =
nœuds « pattern »), fonctions, affectations `nom=valeur` en formulaire,
leaf multi-lignes (heredoc, continuation) en zone de texte, et appel d'une
commande système via le même explorateur de dépendances que les autres
langages (🧩, target_language="sh" : la commande s'écrit telle quelle,
aucun import à ajouter).
"""
from __future__ import annotations

import re
from ..popover_borne import borner_popover

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import shell_ir
from ..i18n import t
from .nocode.node_row import ranger_actions_sous
from ..autoclose import installer as _installer_autoclose
from ..ui_icons import EMOJI_ICON_MAP
from .nocode.syntax_entry import NoCodeSyntaxEntry
from .autosize_text import autosize_textview
from .nocode.syntax_palette import mot_cle, bloc_mot_cle
from .nocode.leaf_form import build_branch_button
from .nocode.tree_ops import rebuild_tree_level, move_node, delete_node


def _t(key: str) -> str:
    return t("widgets/shell_editor_widget.py:" + key)


_KIND_ICON = {"if": "🔀", "for": "🔁", "while": "🔁", "until": "🔁", "case": "🔀",
              "pattern": "▫", "func": "⚡", "leaf": "▫"}
_HEADER_LABEL = {"if": "if_l", "while": "while_l", "until": "until_l", "case": "case_l",
                 "pattern": "pat_l", "func": "func_l", "for": "for_l"}

# (clé de libellé, fabrique) — l'ordre est celui du menu « Ajouter ».
_INSERTABLE = [
    ("if", shell_ir.new_if), ("for", shell_ir.new_for), ("for_c", shell_ir.new_for_c),
    ("while", shell_ir.new_while), ("until", shell_ir.new_until), ("case", shell_ir.new_case),
    ("func", shell_ir.new_func),
    ("assign", lambda: shell_ir.new_leaf('nom="valeur"')),
    ("echo", lambda: shell_ir.new_leaf('echo "texte"')),
    ("read", lambda: shell_ir.new_leaf("read -r reponse")),
    ("return", lambda: shell_ir.new_leaf("return 0")),
    ("exit", lambda: shell_ir.new_leaf("exit 0")),
    ("break", lambda: shell_ir.new_leaf("break")),
    ("continue", lambda: shell_ir.new_leaf("continue")),
    ("leaf", shell_ir.new_leaf),
]

# Conditions courantes proposées à côté de SI / TANT QUE / JUSQU'À.
_TESTS = [("t_file", '[ -f "$fichier" ]'), ("t_dir", '[ -d "$dossier" ]'),
          ("t_nonempty", '[ -n "$VAR" ]'), ("t_empty", '[ -z "$VAR" ]'),
          ("t_eq", '[ "$a" = "$b" ]'), ("t_lt", '[ "$n" -lt 10 ]'),
          ("t_cmd", "command -v nom >/dev/null 2>&1")]

_ASSIGN_RE = re.compile(r"^([A-Za-z_]\w*)=(.*)$")


def _scrolled_popover(box: Gtk.Box, min_w: int = 240) -> Gtk.Popover:
    """Popover à contenu variable : toujours dans un ScrolledWindow borné (règle des popovers GTK)."""
    sc = Gtk.ScrolledWindow()
    sc.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
    sc.set_propagate_natural_width(True)
    sc.set_propagate_natural_height(True)
    sc.set_min_content_width(min_w)
    sc.set_min_content_height(120)
    sc.set_max_content_height(480)
    sc.set_child(box)
    pop = Gtk.Popover()
    borner_popover(pop)   # ne dépasse jamais la fenêtre
    pop.set_child(sc)
    return pop


def _flat_button(label: str | None = None, icon: str | None = None, tip: str | None = None) -> Gtk.Button:
    b = Gtk.Button(label=label) if label else Gtk.Button(icon_name=icon)
    b.add_css_class("flat")
    if tip:
        b.set_tooltip_text(tip)
    return b


class ShellEditorLevel(Gtk.Box):
    """Un niveau (liste de ShellNode frères) de l'arbre — récursif."""

    def __init__(self, nodes: list, on_change=None, depth: int = 0,
                 request_dependency=None, patterns_only: bool = False):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.nodes = nodes
        self.on_change = on_change or (lambda: None)
        self.depth = depth
        self.request_dependency = request_dependency
        self.patterns_only = patterns_only  # corps d'un `case` : que des cas
        self.set_margin_start(16 if depth else 0)
        self._rebuild()

    def _notify_and_rebuild(self):
        self._rebuild()
        self.on_change()

    def _rebuild(self):
        rebuild_tree_level(self)

    def _child_level(self, nodes: list, patterns_only: bool = False) -> "ShellEditorLevel":
        return ShellEditorLevel(nodes, self.on_change, self.depth + 1,
                                self.request_dependency, patterns_only)

    # ── Rangée d'un nœud ────────────────────────────────────────────────
    def _row_for(self, node, index: int) -> Gtk.Widget:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.add_css_class("logic-node-box")
        if node.kind != "leaf":
            bloc_mot_cle(wrapper)
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        icon = EMOJI_ICON_MAP.get(_KIND_ICON.get(node.kind, "▫"))
        if icon:
            header.append(Gtk.Image.new_from_icon_name(icon))
        if node.kind == "if":
            node.branches = {k: v for k, v in node.branches.items() if v}  # plus de « sinon » vide

        k = node.kind
        if k == "leaf":
            self._leaf_form(node, header)
        elif k in ("if", "while", "until"):
            lbl = "elif_l" if node.meta.get("elif") else _HEADER_LABEL[k]
            header.append(mot_cle(_t(lbl)))
            header.append(self._entry(node, "header", hexpand=True))
            header.append(self._tests_button(node))
        elif k == "for":
            self._for_form(node, header)
        elif k in ("case", "pattern"):
            header.append(mot_cle(_t(_HEADER_LABEL[k])))
            header.append(self._entry(node, "header", hexpand=True))
        elif k == "func":
            header.append(mot_cle(_t("func_l")))
            name_e = Gtk.Entry(text=node.header, width_chars=18, placeholder_text=_t("name_ph"))
            name_e.connect("changed", lambda w, n=node: self._set(n, "header", w.get_text().strip()))
            header.append(name_e)

        for icon_name, tip, cb in (("go-up-symbolic", "up", lambda: self._move(index, -1)),
                                   ("go-down-symbolic", "down", lambda: self._move(index, 1)),
                                   ("user-trash-symbolic", "del", lambda: self._delete(index))):
            b = _flat_button(icon=icon_name, tip=_t(tip))
            b.connect("clicked", lambda w, f=cb: f())
            header.append(b)
        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)

        if k == "case":
            wrapper.append(self._child_level(node.children, patterns_only=True))
        elif k != "leaf":
            wrapper.append(self._child_level(node.children))
        if k == "if":
            self._else_part(node, wrapper)
        return wrapper

    # ── Champs ──────────────────────────────────────────────────────────
    def _set(self, node, attr: str, value: str):
        setattr(node, attr, value)
        self.on_change()

    def _entry(self, node, attr: str, hexpand: bool = False, width_chars: int | None = None,
               placeholder: str | None = None) -> NoCodeSyntaxEntry:
        e = NoCodeSyntaxEntry(text=getattr(node, attr), lang="sh", hexpand=hexpand,
                              width_chars=width_chars, placeholder_text=placeholder)
        e.connect("changed", lambda w, n=node, a=attr: self._set(n, a, w.get_text()))
        return e

    def _tests_button(self, node) -> Gtk.MenuButton:
        """Menu de conditions courantes : remplace le texte de la condition."""
        btn = Gtk.MenuButton(icon_name="view-grid-symbolic", tooltip_text=_t("tests"))
        btn.add_css_class("flat")
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        pop = _scrolled_popover(box)

        def _pick(text: str):
            node.header = text
            pop.popdown()
            self._notify_and_rebuild()
        for key, text in _TESTS:
            b = _flat_button(label=_t(key))
            b.connect("clicked", lambda w, x=text: _pick(x))
            box.append(b)
        btn.set_popover(pop)
        return btn

    def _for_form(self, node, header: Gtk.Box):
        header.append(mot_cle(_t("for_l")))
        if node.header.lstrip().startswith("(("):  # for ((i=0; i<n; i++))
            header.append(self._entry(node, "header", hexpand=True))
            return
        var, _sep, items = node.header.partition(" in ")
        var_e = Gtk.Entry(text=var.strip(), width_chars=10, placeholder_text=_t("name_ph"))
        items_e = NoCodeSyntaxEntry(text=items.strip(), lang="sh", hexpand=True,
                                    placeholder_text=_t("list_ph"))

        def _join(*_a):
            node.header = f"{var_e.get_text().strip()} in {items_e.get_text().strip()}"
            self.on_change()
        var_e.connect("changed", _join)
        items_e.connect("changed", _join)
        header.append(var_e)
        header.append(mot_cle(_t("in_l")))
        header.append(items_e)

    def _leaf_form(self, node, header: Gtk.Box):
        if "\n" in node.text:  # heredoc / continuation : zone de texte, jamais aplati sur une ligne
            tv = Gtk.TextView(monospace=True, hexpand=True, wrap_mode=Gtk.WrapMode.NONE)
            _installer_autoclose(tv, "sh")
            tv.get_buffer().set_text(node.text)
            tv.get_buffer().connect("changed", lambda b, n=node: self._set(
                n, "text", b.get_text(b.get_start_iter(), b.get_end_iter(), False)))
            header.append(autosize_textview(tv, min_lines=3))
            return
        m = _ASSIGN_RE.match(node.text.strip())
        if m and not node.meta.get("dependency"):  # nom = valeur, en formulaire
            name_e = Gtk.Entry(text=m.group(1), width_chars=12, placeholder_text=_t("name_ph"))
            val_e = NoCodeSyntaxEntry(text=m.group(2), lang="sh", hexpand=True,
                                      placeholder_text=_t("value_ph"))

            def _join(*_a):
                node.text = f"{name_e.get_text().strip()}={val_e.get_text()}"
                self.on_change()
            name_e.connect("changed", _join)
            val_e.connect("changed", _join)
            header.append(name_e)
            header.append(Gtk.Label(label="="))
            header.append(val_e)
            return
        header.append(self._entry(node, "text", hexpand=True))
        if node.meta.get("dependency") and self.request_dependency:
            redo = _flat_button(icon="view-refresh-symbolic", tip=_t("redo"))
            redo.connect("clicked", lambda w, n=node: self._replace_dependency(n))
            header.append(redo)

    def _else_part(self, node, wrapper: Gtk.Box):
        br = node.branches.get("else")
        if br is None:
            wrapper.append(build_branch_button([
                (_t("add_else_if"), lambda n=node: self._add_else(n, True)),
                (_t("add_else"), lambda n=node: self._add_else(n))]))
            return
        if not (len(br) == 1 and br[0].kind == "if" and br[0].meta.get("elif")):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            row.append(mot_cle(_t("else_l"), xalign=0, hexpand=True))
            rm = _flat_button(icon="user-trash-symbolic", tip=_t("del"))
            rm.connect("clicked", lambda w, n=node: self._remove_else(n))
            row.append(rm)
            wrapper.append(row)
        wrapper.append(self._child_level(br))

    def _add_else(self, node, elif_: bool = False):
        if elif_:
            sub = shell_ir.new_if()
            sub.meta["elif"] = True
            node.branches["else"] = [sub]
        else:
            node.branches["else"] = [shell_ir.new_leaf()]
        self._notify_and_rebuild()

    def _remove_else(self, node):
        node.branches.pop("else", None)
        self._notify_and_rebuild()

    # ── Ajout / déplacement / suppression ───────────────────────────────
    def _add_button(self, at_index: int, compact: bool = False) -> Gtk.Widget:
        if self.patterns_only:
            b = _flat_button(icon="list-add-symbolic", tip=_t("add_case"))
            b.set_halign(Gtk.Align.START)
            b.connect("clicked", lambda w, i=at_index: self._insert(shell_ir.new_pattern(), None, i))
            return b
        btn = Gtk.MenuButton(icon_name="list-add-symbolic", tooltip_text=_t("add"))
        btn.add_css_class("flat")
        if compact:
            btn.add_css_class("logic-insert-here")
        btn.set_halign(Gtk.Align.START)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        pop = _scrolled_popover(box)
        for key, factory in _INSERTABLE:
            b = _flat_button(label=_t(key))
            b.connect("clicked", lambda w, f=factory, i=at_index: self._insert(f(), pop, i))
            box.append(b)
        if self.request_dependency:
            b = _flat_button(label=_t("dep"))
            b.connect("clicked", lambda w, i=at_index: self._insert_dependency(pop, i))
            box.append(b)
        btn.set_popover(pop)
        return btn

    def _insert(self, node, popover, at_index: int):
        self.nodes.insert(at_index, node)
        if popover:
            popover.popdown()
        self._notify_and_rebuild()

    def _insert_dependency(self, popover, at_index: int):
        popover.popdown()

        def _apply(code: str) -> None:
            leaf = shell_ir.new_leaf(code)
            leaf.meta["dependency"] = True
            self.nodes.insert(at_index, leaf)
        self.request_dependency(_apply, self._notify_and_rebuild)

    def _replace_dependency(self, node) -> None:
        def _apply(code: str) -> None:
            node.text = code
            node.meta["dependency"] = True
        self.request_dependency(_apply, self._notify_and_rebuild)

    def _delete(self, index: int):
        delete_node(self.nodes, index, on_restore=self._notify_and_rebuild)
        self._notify_and_rebuild()

    def _move(self, index: int, direction: int):
        move_node(self.nodes, index, direction)
        self._notify_and_rebuild()


class ShellEditorWidget(Gtk.Box):
    """Widget racine d'un dialogue no-code Bash (même contrat que JsEditorWidget) :
    `header_widget` (nom de la fonction) est inséré en tête de l'UNIQUE zone défilable."""

    def __init__(self, nodes: list, ai_engine=None, log=None, params_raw: str = "",
                 on_open_dependency=None, header_widget=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.nodes = nodes
        self.pending_imports: list = []  # une commande Bash n'a jamais d'import à écrire
        self._on_open_dependency = on_open_dependency
        scroller = Gtk.ScrolledWindow(vexpand=True)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        if header_widget is not None:
            inner.append(header_widget)
        self.root_level = ShellEditorLevel(
            self.nodes, None,
            request_dependency=self._request_dependency if on_open_dependency else None)
        inner.append(self.root_level)
        scroller.set_child(inner)
        self.append(scroller)

    def get_nodes(self) -> list:
        return self.nodes

    def _request_dependency(self, apply_code, after_insert) -> None:
        def _receive(code: str, _imports: list) -> None:
            apply_code(code)
            after_insert()
        self._on_open_dependency(_receive)
