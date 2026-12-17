"""Éditeur visuel de class Python — Serena
=================================================================
Complète logic_editor_widget.py (qui édite le CORPS d'une fonction/
méthode) avec l'édition de la DÉFINITION d'une classe Python : champs,
méthodes (dont le corps est réédité récursivement via LogicEditorLevel —
jamais un second éditeur de logique dupliqué, §4), décorateurs et bases
(héritage).

Même patron exact que NativeStructClassWidget (widgets/
native_struct_class_widget.py) : toute la logique d'arbre vit dans
logic_ir.py (PyClassNode/ClassMember/parse_class/render_class) — ce widget
n'est qu'une vue GTK récursive dessus, sans aperçu séparé (non nécessaire
pour ce bouton d'éditeur no-code). ``ClassMember`` (champ "kind"/"text"/"signature"/
"body") est le même objet que pour le C++ (importé de native_ir), donc la
ligne de membre (icône, entrée, boutons ▲▼🗑) est déjà un patron connu — pas
un widget de membre supplémentaire par langage (§22)."""
from __future__ import annotations
from ..i18n import tf
from ..i18n import t, t_const
from ..popover_borne import borner_popover
from .nocode.node_row import ranger_actions_sous

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from .. import logic_ir
from .logic_editor_widget import LogicEditorLevel
from . import expression_builder
from .signature_form_widget import SignatureFormWidget
from .field_form_widget import FieldFormWidget
from .decorator_list_widget import DecoratorListEditor
from .bases_list_widget import BasesListEditor
from .nocode.syntax_palette import colorier_element

_MEMBER_ICON = {"field": "▪️", "method": "🔧", "leaf": "▫️", "class": "🏛"}

_INSERTABLE_MEMBERS = [
    ("field", "Champ (attribut de classe)"),
    ("method", t("ui3.103")),
    # §correctif « construction paresseuse » : une classe imbriquée (ex.
    # `class Meta:` d'un modèle/formulaire Django, très fréquente) n'est
    # plus un "leaf" opaque — c'est un PyClassNode complet et récursif,
    # édité par ce MÊME widget (voir _row_for kind == "class" ci-dessous),
    # jamais une seconde représentation (§22).
    ("class", t("ui3.120")),
]


class PyClassMemberLevel(Gtk.Box):
    """Liste éditable des membres d'une classe — un seul niveau (les
    classes Python n'imbriquent pas de sous-niveau de MEMBRES ; le corps
    d'une méthode, lui, est un LogicEditorLevel classique récursif)."""

    def __init__(self, members: list, on_change=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.members = members
        self.on_change = on_change or (lambda: None)
        # §fusion variables/instruction : une liste de variables propre à
        # CHAQUE méthode (indexée par identité du membre, survit aux
        # _rebuild() puisque les objets ClassMember sont mutés en place,
        # pas recréés) — la section « Variables » du popover « ➕ Ajouter »
        # d'un corps de méthode ne propose que les variables de CETTE
        # méthode, jamais celles d'une autre méthode de la même classe.
        self._member_var_entries: dict[int, list] = {}
        self._rebuild()

    def _notify(self):
        self.on_change()

    def _notify_and_rebuild(self):
        self._rebuild()
        self._notify()

    def _rebuild(self):
        child = self.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.remove(child)
            child = nxt
        # §correctif « ajout bloqué au milieu de la classe » — même
        # principe que logic_editor_widget.py::LogicEditorLevel._rebuild :
        # un seul « ＋ Ajouter un membre » n'existait qu'en fin de liste,
        # rendant impossible l'insertion d'un champ/méthode entre deux
        # membres déjà écrits (obligeant à tout réordonner à la main
        # ensuite). Désormais chaque emplacement (avant chaque membre, et
        # après le dernier) a son propre point d'insertion.
        for i, m in enumerate(self.members):
            self.append(self._add_button(i, compact=True))
            self.append(self._row_for(m, i))
        self.append(self._add_button(len(self.members)))

    def _row_for(self, member, index: int) -> Gtk.Widget:
        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.add_css_class("logic-node-box")

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.append(Gtk.Label(label=_MEMBER_ICON.get(member.kind, "▫️")))

        if member.kind == "field":
            field_form = FieldFormWidget(member.text, "python",
                                          lambda raw, m=member: self._on_text_edited_raw(m, raw))
            field_form.set_hexpand(True)
            header.append(field_form)
        elif member.kind == "leaf":
            # Zone non reconnue (docstring, pass...) — aucun formulaire
            # structuré possible ici (pas de structure à projeter, §22) :
            # reste l'échappatoire texte, préservée telle quelle.
            entry = Gtk.Entry(text=member.text, hexpand=True)
            entry.set_tooltip_text(t("widgets/py_class_widget.py:105:36"))
            entry.connect("changed", lambda w, m=member: self._on_text_edited(m, w))
            header.append(entry)
        elif member.kind == "method":
            pass  # le formulaire de signature complet est ajouté ci-dessous (wrapper), pas ici
        elif member.kind == "class":
            header.append(colorier_element(Gtk.Label(label="class"), "keyword"))
            name_e = Gtk.Entry(text=member.nested.name, width_chars=10)
            colorier_element(name_e, "type")
            name_e.set_tooltip_text(t("widgets/py_class_widget.py:113:37"))
            name_e.connect("changed", lambda w, m=member: self._on_nested_name_edited(m, w))
            header.append(name_e)

        del_btn = Gtk.Button(icon_name="user-trash-symbolic")
        del_btn.set_tooltip_text(t("widgets/py_class_widget.py:118:34"))
        del_btn.add_css_class("flat")
        del_btn.connect("clicked", lambda w, i=index: self._delete(i))
        up_btn = Gtk.Button(icon_name="go-up-symbolic")
        up_btn.set_tooltip_text(t("widgets/py_class_widget.py:tip_up"))
        up_btn.add_css_class("flat")
        up_btn.connect("clicked", lambda w, i=index: self._move(i, -1))
        down_btn = Gtk.Button(icon_name="go-down-symbolic")
        down_btn.set_tooltip_text(t("widgets/py_class_widget.py:tip_down"))
        down_btn.add_css_class("flat")
        down_btn.connect("clicked", lambda w, i=index: self._move(i, 1))
        header.append(up_btn)
        header.append(down_btn)
        header.append(del_btn)
        wrapper.append(header)
        ranger_actions_sous(wrapper, header)   # boutons sous l'élément (pas au coin droit)

        if member.kind == "method":
            # §correctif « signature/décorateurs en texte brut » : la
            # signature ENTIÈRE (nom, paramètres, type de retour) passe par
            # SignatureFormWidget (réutilise ParamListEditor — une ligne
            # structurée par paramètre, plus de `def`/parenthèses/`:` à
            # taper), et les décorateurs par DecoratorListEditor (catalogue
            # + personnalisé) — même convention partout dans ce widget (§22).
            sig_wrap = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            sig_wrap.set_margin_start(16)
            sig_form = SignatureFormWidget(
                member.signature, "python",
                lambda raw, m=member: self._on_signature_edited_raw(m, raw))
            sig_wrap.append(sig_form)
            wrapper.append(sig_wrap)

            deco_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            deco_row.set_margin_start(16)
            deco_row.append(Gtk.Label(label=t("widgets/py_class_widget.py:149:45")))
            deco_editor = DecoratorListEditor(member.decorators, None)
            deco_editor.on_change = lambda m=member, de=deco_editor: self._on_method_decorators_edited_raw(m, de)
            deco_row.append(deco_editor)
            wrapper.append(deco_row)

            var_entries = self._member_var_entries.setdefault(id(member), [])
            body_level = LogicEditorLevel(
                member.body, self._notify, depth=1,
                var_entries=var_entries, var_syntax="python")
            wrapper.append(body_level)
        elif member.kind == "class":
            bases_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            bases_row.set_margin_start(16)
            bases_row.append(Gtk.Label(label=t("widgets/py_class_widget.py:163:46")))
            bases_editor = BasesListEditor(member.nested.bases, "python", None)
            bases_editor.on_change = lambda m=member, be=bases_editor: self._on_nested_bases_edited_raw(m, be)
            bases_row.append(bases_editor)
            wrapper.append(bases_row)

            deco_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            deco_row.set_margin_start(16)
            deco_row.append(Gtk.Label(label=t("widgets/py_class_widget.py:171:45")))
            deco_editor = DecoratorListEditor(member.nested.decorators, None)
            deco_editor.on_change = lambda m=member, de=deco_editor: self._on_nested_decorators_edited_raw(m, de)
            deco_row.append(deco_editor)
            wrapper.append(deco_row)

            nested_level = PyClassMemberLevel(member.nested.members, None)
            nested_level.set_margin_start(16)
            wrapper.append(nested_level)

        return wrapper

    def _on_text_edited(self, member, widget):
        member.text = widget.get_text()
        self._notify()

    def _on_text_edited_raw(self, member, raw: str):
        member.text = raw
        self._notify()

    def _on_signature_edited_raw(self, member, raw: str):
        member.signature = raw
        self._notify()

    def _on_nested_name_edited(self, member, widget):
        member.nested.name = widget.get_text().strip() or "MaClasse"
        self._notify()

    def _on_nested_bases_edited_raw(self, member, bases_editor):
        member.nested.bases = bases_editor.get_raw()
        self._notify()

    def _on_nested_decorators_edited_raw(self, member, deco_editor):
        member.nested.decorators = deco_editor.get_raw()
        self._notify()

    def _on_method_decorators_edited_raw(self, member, deco_editor):
        if deco_editor is None:
            return
        member.decorators = deco_editor.get_raw()
        self._notify()

    def _add_button(self, at_index: int, compact: bool = False) -> Gtk.Widget:
        """`at_index` = position EXACTE où le membre choisi sera inséré
        dans self.members (même contrat que
        logic_editor_widget.py::LogicEditorLevel._add_button)."""
        if compact:
            btn = Gtk.MenuButton(icon_name="list-add-symbolic")
            btn.set_tooltip_text(t("widgets/py_class_widget.py:219:34"))
            btn.add_css_class("flat")
            btn.add_css_class("logic-insert-here")
        else:
            btn = Gtk.MenuButton()
            btn.set_icon_name("list-add-symbolic")
            btn.set_tooltip_text(t("widgets/py_class_widget.py:225:34"))
            btn.add_css_class("flat")
        # §correctif clic-mort (voir logic_editor_widget.py::_add_button) :
        # zone cliquable ramenée à la largeur naturelle du bouton.
        btn.set_halign(Gtk.Align.START)
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for kind, text in _INSERTABLE_MEMBERS:
            text = t_const(text, "widgets/py_class_widget.py")
            b = Gtk.Button(label=text)
            b.add_css_class("flat")
            b.connect("clicked", lambda w, k=kind, p=popover, idx=at_index: self._insert(k, p, idx))
            box.append(b)
        popover.set_child(box)
        btn.set_popover(popover)
        return btn

    def _insert(self, kind: str, popover, at_index: int | None = None):
        idx = len(self.members) if at_index is None else at_index
        if kind == "field":
            self.members.insert(idx, logic_ir.new_class_field())
        elif kind == "method":
            self.members.insert(idx, logic_ir.new_class_method())
        elif kind == "class":
            self.members.insert(idx, logic_ir.new_nested_class_member())
        popover.popdown()
        self._notify_and_rebuild()

    def _delete(self, index: int):
        if 0 <= index < len(self.members):
            del self.members[index]
        self._notify_and_rebuild()

    def _move(self, index: int, direction: int):
        j = index + direction
        if 0 <= index < len(self.members) and 0 <= j < len(self.members):
            self.members[index], self.members[j] = self.members[j], self.members[index]
        self._notify_and_rebuild()


class PyClassWidget(Gtk.Box):
    """Widget racine : en-tête (nom, bases/héritage, décorateurs) + membres
    éditables, sans aperçu de code régénéré (non nécessaire pour ce
    bouton d'éditeur no-code)."""

    def __init__(self, node: logic_ir.PyClassNode):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        self.node = node

        deco_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        deco_row.append(Gtk.Label(label=t("widgets/py_class_widget.py:274:41")))
        deco_editor = DecoratorListEditor(node.decorators, None)
        deco_editor.on_change = lambda de=deco_editor: self._set_decorators_raw(de)
        deco_row.append(deco_editor)
        self.append(deco_row)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        header.append(colorier_element(Gtk.Label(label="class"), "keyword"))
        name_entry = Gtk.Entry(text=node.name, hexpand=True)
        colorier_element(name_entry, "type")
        name_entry.set_tooltip_text(t("widgets/py_class_widget.py:283:37"))
        name_entry.connect("changed", lambda w: self._set("name", w.get_text()))
        header.append(name_entry)
        self.append(header)

        bases_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        bases_row.append(Gtk.Label(label=t("widgets/py_class_widget.py:289:42")))
        bases_editor = BasesListEditor(node.bases, "python", None)
        bases_editor.on_change = lambda be=bases_editor: self._set("bases", be.get_raw())
        bases_row.append(bases_editor)
        self.append(bases_row)

        scroller = Gtk.ScrolledWindow(vexpand=True)
        self.member_level = PyClassMemberLevel(node.members, None)
        scroller.set_child(self.member_level)
        self.append(scroller)

    def _set(self, attr: str, value: str):
        setattr(self.node, attr, value)

    def _set_decorators_raw(self, deco_editor):
        self.node.decorators = deco_editor.get_raw()

    def get_node(self) -> logic_ir.PyClassNode:
        return self.node
