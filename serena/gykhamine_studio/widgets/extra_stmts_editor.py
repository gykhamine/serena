"""Édition no-code des « Éléments atypiques » (extra_stmts).

Contexte : DjangoModelsDialog / DjangoFormsDialog / DjangoViewsBuilderDialog
range dans un bucket "extra_stmts" toute instruction de haut niveau (au sein
du corps de la classe) qui n'est ni un champ, ni une méthode, ni Meta —
jamais perdue (§121), mais jusqu'ici présentée dans une zone GtkSource
ÉDITABLE : l'utilisateur devait retaper du code Python à la main pour la
modifier, ce qui contredit l'exigence « toujours des formulaires, je ne
veux pas voir de code » (14/09/2026).

Ce module remplace cette zone éditable par :
  • un aperçu GtkSource en LECTURE SEULE (coloration conservée — l'utilisateur
    veut explicitement garder la coloration syntaxique comme référence) ;
  • un bouton « 🧬 Éditer » qui ouvre le même IR réversible (logic_ir.py) et
    le même LogicEditorWidget que pour un corps de méthode/fonction — aucun
    nouveau parser, exactement le mécanisme déjà utilisé par
    _open_method_logic_editor/_open_logic_editor_dialog dans les dialogues
    Modèles/Formulaires/Vues/Tags (§22).

Si l'instruction ne peut pas être analysée comme une séquence de statements
Python valides (cas limite très rare), le bouton d'édition est simplement
omis et seul l'aperçu en lecture seule reste affiché — jamais un repli sur
une zone de texte éditable (même patron que le repli "inventory only" de
DjangoTemplateTagsBuilderDialog pour un @register.tag bas niveau).
"""
from __future__ import annotations
from ..i18n import t, tf

import ast

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GtkSource

from ..config import set_margins, enable_window_controls, apply_dark_source_scheme
from .. import logic_ir
from .nocode.syntax_palette import colorier_tampon


def build_readonly_code_preview(src: str, language: str = "python") -> Gtk.Widget:
    """Aperçu GtkSource en lecture seule, coloré — jamais éditable."""
    buf = GtkSource.Buffer()
    lang = GtkSource.LanguageManager.get_default().get_language(language)
    if lang is not None:
        buf.set_language(lang)
    apply_dark_source_scheme(buf)
    colorier_tampon(buf, language)
    buf.set_text(src)
    view = GtkSource.View(buffer=buf)
    view.set_editable(False)
    view.set_cursor_visible(False)
    view.set_monospace(True)
    view.set_show_line_numbers(True)
    view.set_size_request(-1, max(40, src.count("\n") * 20 + 30))
    scr = Gtk.ScrolledWindow()
    scr.set_child(view)
    scr.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.NEVER)
    return scr


def can_edit_as_logic(src: str) -> bool:
    """True si `src` s'analyse comme une suite de statements Python valides
    (condition pour proposer le bouton « 🧬 Éditer » plutôt que le seul
    aperçu en lecture seule)."""
    try:
        tree = ast.parse(src)
    except SyntaxError:
        return False
    return bool(tree.body)


def open_toplevel_logic_editor(
    parent: Gtk.Window,
    title: str,
    src: str,
    on_save,
    open_dependency_picker=None,
    log=None,
):
    """Ouvre un LogicEditorWidget (imbrication libre if/for/while/try/match,
    identique aux corps de méthode) sur `src`, une suite d'instructions
    Python de haut niveau. `on_save(new_src)` est appelé avec le code
    régénéré (via logic_ir.render_indented_body, indentation 0) quand
    l'utilisateur clique « Enregistrer ». Ne fait rien d'autre — c'est à
    l'appelant de répercuter new_src dans son propre modèle et de
    rafraîchir son aperçu."""
    try:
        tree = ast.parse(src)
        nodes = logic_ir.build_body(tree.body)
    except Exception as exc:
        if log:
            log(tf("widgets/extra_stmts_editor.py:r:91:16", type(exc).__name__, exc))
        return

    from .logic_editor_widget import LogicEditorWidget

    dlg = Gtk.Window()
    dlg.set_title(title)
    dlg.set_default_size(760, 560)
    dlg.set_transient_for(parent)
    enable_window_controls(dlg, title)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    set_margins(outer, 12)
    outer.append(Gtk.Label(
        label=t("widgets/extra_stmts_editor.py:106:14"),
        xalign=0, wrap=True, css_classes=["dim-label"]))

    editor_kwargs = {}
    if open_dependency_picker is not None:
        editor_kwargs["on_open_dependency"] = open_dependency_picker
    editor = LogicEditorWidget(nodes, **editor_kwargs)
    editor.set_vexpand(True)
    outer.append(editor)

    status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
    outer.append(status_lbl)

    def _on_save(*_):
        try:
            new_src = logic_ir.render_indented_body(editor.get_nodes(), "").rstrip()
        except Exception as exc:
            status_lbl.set_label(tf("widgets/extra_stmts_editor.py:124:35", type(exc).__name__, exc))
            return
        on_save(new_src)
        dlg.close()

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    btn_row.set_halign(Gtk.Align.END)
    btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
    btn_cancel.set_tooltip_text(t("widgets/extra_stmts_editor.py:131:33"))
    btn_cancel.connect("clicked", lambda *_: dlg.close())
    btn_save = Gtk.Button(icon_name="document-save-symbolic")
    btn_save.set_tooltip_text(t("widgets/extra_stmts_editor.py:134:31"))
    btn_save.add_css_class("suggested-action")
    btn_save.connect("clicked", _on_save)
    btn_row.append(btn_cancel)
    btn_row.append(btn_save)
    outer.append(btn_row)

    dlg.set_child(outer)
    dlg.present()


def can_edit_as_js(src: str) -> bool:
    """True si `src` s'analyse comme un bloc JS de haut niveau valide via
    js_ir.parse_block (condition pour proposer l'édition no-code plutôt que
    le seul aperçu en lecture seule — un extrait tronqué à 600 caractères,
    par ex., peut être syntaxiquement incomplet)."""
    from .. import js_ir
    try:
        nodes = js_ir.parse_block(src)
    except Exception:
        return False
    return bool(nodes)


def open_toplevel_js_editor(parent: Gtk.Window, title: str, src: str, on_save, ai_engine=None, log=None):
    """Équivalent JS de open_toplevel_logic_editor : ouvre un JsEditorWidget
    (même IR réversible js_ir.py, aucun second analyseur) sur `src`. Ne
    rien afficher (et ne rien proposer) si `src` n'est pas un bloc JS
    valide — jamais de repli sur une zone de texte éditable."""
    from .. import js_ir
    try:
        nodes = js_ir.parse_block(src)
    except Exception as exc:
        if log:
            log(tf("widgets/extra_stmts_editor.py:r:168:16", type(exc).__name__, exc))
        return

    from .js_editor_widget import JsEditorWidget

    dlg = Gtk.Window()
    dlg.set_title(title)
    dlg.set_default_size(760, 560)
    dlg.set_transient_for(parent)
    enable_window_controls(dlg, title)

    outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    set_margins(outer, 12)

    editor = JsEditorWidget(nodes, ai_engine=ai_engine, log=log)
    editor.set_vexpand(True)
    outer.append(editor)

    status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
    outer.append(status_lbl)

    def _on_save(*_):
        try:
            new_src = js_ir.render_indented_body(editor.get_nodes(), "").rstrip()
        except Exception as exc:
            status_lbl.set_label(tf("widgets/extra_stmts_editor.py:195:35", type(exc).__name__, exc))
            return
        on_save(new_src)
        dlg.close()

    btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    btn_row.set_halign(Gtk.Align.END)
    btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
    btn_cancel.set_tooltip_text(t("widgets/extra_stmts_editor.py:202:33"))
    btn_cancel.connect("clicked", lambda *_: dlg.close())
    btn_save = Gtk.Button(icon_name="document-save-symbolic")
    btn_save.set_tooltip_text(t("widgets/extra_stmts_editor.py:205:31"))
    btn_save.add_css_class("suggested-action")
    btn_save.connect("clicked", _on_save)
    btn_row.append(btn_cancel)
    btn_row.append(btn_save)
    outer.append(btn_row)

    dlg.set_child(outer)
    dlg.present()


def build_extra_stmt_row(
    parent: Gtk.Window,
    lineno: int,
    src: str,
    on_change,
    on_delete,
    open_dependency_picker=None,
    log=None,
) -> tuple[Gtk.Widget, dict]:
    """Construit une ligne « Élément atypique » no-code complète : en-tête
    (numéro de ligne + 🗑 Supprimer), aperçu coloré en lecture seule, et
    bouton « 🧬 Éditer » (omis si `src` n'est pas analysable — voir
    can_edit_as_logic). Retourne (widget_de_la_ligne, état) où état est un
    dict {"lineno": int, "src": str} tenu à jour par le module : c'est lui
    qu'il faut relire à l'enregistrement (plus jamais un buffer texte).

    on_change() est appelé après une édition réussie (pour rafraîchir un
    aperçu global de code généré, par ex.) ; on_delete() est appelé quand
    l'utilisateur clique 🗑 sur cette ligne."""
    state = {"lineno": lineno, "src": src}

    row_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

    hdr = Gtk.Box(spacing=6)
    hdr.append(Gtk.Label(label=tf("widgets/extra_stmts_editor.py:241:33", lineno), xalign=0, css_classes=["dim-label"]))
    btn_del = Gtk.Button(icon_name="user-trash-symbolic")
    btn_del.set_tooltip_text(t("widgets/extra_stmts_editor.py:242:30"))
    btn_del.set_halign(Gtk.Align.END)
    btn_del.set_hexpand(True)
    hdr.append(btn_del)
    row_box.append(hdr)

    preview_slot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
    row_box.append(preview_slot)

    def _refresh_preview():
        child = preview_slot.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            preview_slot.remove(child)
            child = nxt
        preview_slot.append(build_readonly_code_preview(state["src"]))

    _refresh_preview()

    if can_edit_as_logic(src):
        btn_edit = Gtk.Button( icon_name="applications-development-symbolic")
        btn_edit.set_tooltip_text(t("widgets/extra_stmts_editor.py:263:35"))
        btn_edit.add_css_class("suggested-action")
        btn_edit.set_halign(Gtk.Align.START)

        def _on_edit(*_):
            def _apply(new_src):
                state["src"] = new_src
                _refresh_preview()
                on_change()

            open_toplevel_logic_editor(
                parent, tf("widgets/extra_stmts_editor.py:r:272:24", state['lineno']), state["src"],
                on_save=_apply, open_dependency_picker=open_dependency_picker, log=log,
            )

        btn_edit.connect("clicked", _on_edit)
        row_box.append(btn_edit)
    else:
        row_box.append(Gtk.Label(
            xalign=0, wrap=True, css_classes=["dim-label"],
            label=t("widgets/extra_stmts_editor.py:284:18"),
        ))

    btn_del.connect("clicked", lambda *_: on_delete())

    return row_box, state
