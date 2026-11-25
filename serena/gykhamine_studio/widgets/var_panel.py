"""var_panel — section "Variables" fusionnée dans le formulaire "➕ Ajouter"
================================================================================
Utilisée par LogicEditorLevel (Python), NativeEditorLevel (C/C++) et
JsEditorLevel (JS), ainsi que par les éditeurs de classe qui réutilisent
ces mêmes niveaux pour le corps de leurs méthodes (PyClassMemberLevel,
ClassMemberLevel, JsClassMemberLevel) — §4 du cahier des charges : ne
jamais dupliquer un composant.

Ne s'affiche plus comme panneau séparé au-dessus de l'arbre édité : la
gestion des variables (nom + valeur) ET leur insertion se font
directement DANS le même popover « ➕ Ajouter » que celui utilisé pour
insérer Si / Pour / Tant que / Instruction simple / etc. — cliquer
« ＋ Insérer » sur une variable ajoute immédiatement une instruction de
déclaration au niveau courant (racine, corps d'un bloc, branche
elif/except/case), sans copier-coller manuel ni panneau séparé.

Fournit :
  build_inline_var_section(var_entries, syntax, on_insert) -> Gtk.Box

``var_entries`` : liste mutable partagée [{"name":..., "value":...}, ...] —
LA MÊME référence pour tous les niveaux (racine et imbriqués) d'un même
éditeur : ajouter/supprimer une variable dans un popover ouvert à
n'importe quel niveau la rend immédiatement disponible partout ailleurs
dans ce même éditeur.

``syntax`` : "python" | "c" | "js" — adapte le texte de la déclaration
insérée comme instruction.

``on_insert(code: str)`` : callback appelé avec le texte de la
déclaration à ajouter comme nouvelle instruction (leaf) au niveau
courant — c'est l'appelant (LogicEditorLevel/NativeEditorLevel/
JsEditorLevel._add_button) qui l'ajoute à self.nodes et referme le
popover, exactement comme pour les autres entrées du menu « ➕ Ajouter ».
"""
from __future__ import annotations
from ..i18n import t, tf

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk

from . import expression_builder
from .nocode.syntax_entry import NoCodeSyntaxEntry
from .nocode.node_row import build_node_row
from .nocode.syntax_palette import colorier_element

# ── libellés de déclaration selon le langage ────────────────────────────────
_DECL = {
    "python": lambda name, val: f"{name} = {val}",
    "c":      lambda name, val: f"{name} = {val};",
    "js":     lambda name, val: f"const {name} = {val};",
}

_ICONS = {"python": "🐍", "c": "⚙️", "js": "📜"}


def build_inline_var_section(var_entries: list, syntax: str, on_insert,
                              declared_vars: list | None = None,
                              on_insert_ref=None,
                              request_dependency=None) -> Gtk.Box:
    """Construit la section « Variables » à insérer DANS le popover
    « ➕ Ajouter » d'un niveau d'éditeur no-code. Mutations directes sur
    ``var_entries`` (liste partagée) ; ``on_insert(code)`` est appelé
    quand l'utilisateur clique « ＋ Insérer » sur une variable NOUVELLE
    (déclarée à la main, nom + valeur) — c'est l'unique moment où
    l'appelant doit ajouter une instruction et refermer le popover
    (ajouter/éditer/supprimer une variable, eux, ne referment jamais le
    popover).

    ``declared_vars``, si fourni : liste de ``logic_ir.VariableRef``
    (Python uniquement pour l'instant) obtenue par un scan RÉEL de
    l'arbre (``collect_declared_variables``) — affichée en LECTURE SEULE,
    scindée « 🌐 Globales » / « 📍 Locales », avec un bouton « ＋ Insérer »
    par variable qui appelle ``on_insert_ref(name)`` (référence au nom,
    jamais une redéclaration). Ne remplace pas la déclaration manuelle
    ci-dessous (nom + valeur) : les deux cohabitent.

    ``request_dependency`` : même callable ``(apply_code, after_insert)``
    que ``LogicEditorLevel.request_dependency`` (voir
    ``logic_editor_widget.py::_insert_dependency``/``_request_dependency``)
    — §correctif « la valeur d'une variable est très limitée » : jusqu'ici,
    seul un nouveau NŒUD/INSTRUCTION pouvait recevoir le résultat de
    l'explorateur de dépendances (🧩 Appel d'une dépendance, dans le menu
    « ➕ »), jamais la VALEUR d'une variable elle-même — pour « passer un
    modèle/une fonction/une instance comme objet », il fallait retaper le
    chemin à la main. Si fourni, ajoute un bouton « 🔗 Dépendance » à côté
    de chaque champ valeur : ouvre le même explorateur (Python installé/
    projet, C/C++ système/projet, commande système), avec les mêmes modes
    « 📞 Appeler » / « 🔗 Passer comme objet » déjà proposés là-bas, et
    écrit l'expression obtenue directement dans le champ valeur — jamais
    une nouvelle instruction séparée. Les imports requis sont mémorisés
    exactement comme pour une dépendance insérée en instruction (même
    ``apply_code``/``after_insert`` que pour ``_insert_dependency``,
    §imports en attente). ``None`` (par défaut) = bouton absent, comme
    avant ce correctif. Câblé pour les 3 langages (logic_editor_widget.py,
    native_editor_widget.py, js_editor_widget.py)."""

    decl_fn = _DECL.get(syntax, _DECL["python"])
    icon = _ICONS.get(syntax, "")

    section = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    section.set_margin_top(6)
    section.set_margin_bottom(2)

    sep = Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL)
    section.append(sep)

    if declared_vars is not None:
        globals_ = [v for v in declared_vars if v.scope == "global"]
        locals_ = [v for v in declared_vars if v.scope == "local"]

        def _detected_group(label: str, refs: list) -> None:
            if not refs:
                return
            section.append(Gtk.Label(label=label, xalign=0, css_classes=["dim-label"]))
            seen = set()
            for ref in refs:
                if ref.name in seen:
                    continue  # une variable réassignée plusieurs fois n'apparaît qu'une fois
                seen.add(ref.name)
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                row.append(Gtk.Label(label=ref.name, xalign=0, hexpand=True))
                ins_btn = Gtk.Button( icon_name="list-add-symbolic")
                ins_btn.add_css_class("flat")
                ins_btn.set_tooltip_text(t("widgets/var_panel.py:123:42"))
                if on_insert_ref:
                    ins_btn.connect("clicked", lambda w, n=ref.name: on_insert_ref(n))
                row.append(ins_btn)
                section.append(row)

        _detected_group("🌐 Globales", globals_)
        _detected_group("📍 Locales", locals_)
        if not declared_vars:
            section.append(Gtk.Label(
                label=t("widgets/var_panel.py:133:23"),
                xalign=0, css_classes=["dim-label"]))
        section.append(Gtk.Separator(orientation=Gtk.Orientation.HORIZONTAL))

    title_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    title_row.append(Gtk.Label(
        label=tf("widgets/var_panel.py:140:16", icon), xalign=0, hexpand=True, css_classes=["heading"]))
    add_btn = Gtk.Button( icon_name="list-add-symbolic")
    add_btn.set_tooltip_text(t("widgets/var_panel.py:141:30"))
    add_btn.add_css_class("flat")
    title_row.append(add_btn)
    section.append(title_row)

    list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    section.append(list_box)

    def _rebuild_list():
        child = list_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            list_box.remove(child)
            child = nxt

        for i, var in enumerate(var_entries):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)

            # §correctif 1 : le nom reste un simple identifiant (aucune
            # coloration utile) → Gtk.Entry ordinaire, comme le nom de
            # classe dans py_class_widget.py. La VALEUR, elle, est un
            # fragment de code réel (littéral, appel de fonction/
            # commande, instance, objet...) : jusqu'ici affichée en texte
            # brut dans un Gtk.Entry alors que tout le reste de l'éditeur
            # no-code (block_card.py et tous les widgets listés dans
            # nocode/syntax_entry.py) colore ce même genre de fragment —
            # remplacé par NoCodeSyntaxEntry pour rester cohérent avec
            # "des champs, des indicateurs et des boutons comme
            # l'éditeur" plutôt qu'un simple champ de texte brut.
            name_e = Gtk.Entry(text=var["name"], placeholder_text=t("widgets/var_panel.py:g:171:66"), width_chars=8)
            colorier_element(name_e, "variable")
            val_e = expression_builder.NoCodeExpressionField(
                text=var["value"], language=syntax, width_chars=8, hexpand=True,
                placeholder_text=t("widgets/var_panel.py:g:174:33"),
                get_declared_vars=lambda: [])

            def _on_name(w, idx=i):
                var_entries[idx]["name"] = w.get_text()

            def _on_val(w, idx=i):
                var_entries[idx]["value"] = w.get_text()

            name_e.connect("changed", _on_name)
            val_e.connect("changed", _on_val)

            # §correctif 1 (suite) : « au défaut de la valeur on peut
            # insérer une fonction, une commande, une instance, un objet
            # etc » — même bouton « 🧮 Construire » que celui déjà posé à
            # côté des champs condition/itérable ailleurs dans l'éditeur
            # (voir logic_editor_widget.py::_expr_builder_button), plutôt
            # qu'un mécanisme réinventé ici. Propose les variables/
            # instances/objets réellement détectés à cet endroit (scan
            # RÉEL, `declared_vars`, recalculé à chaque ouverture) comme
            # opérandes — donc jamais bloquant si rien n'est détecté
            # encore. Le champ reste un Gtk.Entry-compatible : la valeur
            # produite est simplement écrite dans val_e, donc reste
            # éditable normalement ensuite, y compris après une
            # déclaration déjà faite (aucun verrouillage une fois posée).
            expr_btn = expression_builder.attach_expression_builder_button(
                val_e, syntax, get_declared_vars=lambda dv=declared_vars: dv,
                tooltip=t("widgets/var_panel.py:200:25"))

            # §correctif « définir une dépendance dans une variable » :
            # bouton « 🔗 Dépendance » à côté du champ valeur — ouvre le
            # même explorateur universel que « 🧩 Appel d'une dépendance »
            # (menu « ➕ »), mais écrit le résultat DIRECTEMENT dans ce
            # champ valeur (val_e) au lieu d'ajouter une nouvelle
            # instruction. « 📞 Appeler » (module.fonction(args)) et
            # « 🔗 Passer comme objet » (module.fonction, sans appel — pour
            # une instance/un modèle/un callback passé tel quel) sont déjà
            # proposés dans ce même explorateur (usage_mode, §nouveau
            # callable_operation.py) : rien à dupliquer ici, seule la
            # destination du texte généré change.
            dep_btn = Gtk.Button(icon_name="insert-link-symbolic")
            dep_btn.add_css_class("flat")
            dep_btn.set_tooltip_text(
                t("widgets/var_panel.py:217:16"))
            dep_btn.set_visible(request_dependency is not None)

            def _on_dep(_w, idx=i, entry=val_e):
                def _apply(code: str) -> None:
                    entry.set_text(code)
                    var_entries[idx]["value"] = code
                request_dependency(_apply, lambda: None)

            dep_btn.connect("clicked", _on_dep)

            # « ＋ Insérer » : ajoute directement la déclaration comme
            # nouvelle instruction du niveau courant — plus de
            # copier-coller manuel via le presse-papiers.
            def _do_insert(w, idx=i):
                v = var_entries[idx]
                on_insert(decl_fn(v["name"] or "var", v["value"] or "None"))

            ins_btn = Gtk.Button( icon_name="list-add-symbolic")
            ins_btn.add_css_class("flat")
            ins_btn.set_tooltip_text(
                t("widgets/var_panel.py:g:238:16"))
            ins_btn.connect("clicked", _do_insert)

            def _del(idx=i):
                if 0 <= idx < len(var_entries):
                    del var_entries[idx]
                _rebuild_list()

            row.append(name_e)
            row.append(Gtk.Label(label="="))
            row.append(val_e)
            row.append(expr_btn)
            row.append(dep_btn)
            row.append(ins_btn)
            # build_node_row (§uniformisation 17/09/2026) : liste-carte
            # sans notion d'ordre -> seul 🗑 est fourni.
            list_box.append(build_node_row(icon or "🔤", row, on_delete=_del,
                                            delete_tooltip=t("widgets/var_panel.py:r:255:59")))

    def _add_var(_btn):
        var_entries.append({"name": "", "value": ""})
        _rebuild_list()

    add_btn.connect("clicked", _add_var)
    _rebuild_list()

    return section
