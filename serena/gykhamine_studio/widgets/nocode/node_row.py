"""Ligne no-code standard — Serena
=================================================
Extrait du patron visuel/interactif de logic_editor_widget.py (l'éditeur
« le plus joli », désigné comme référence à suivre par TOUS les éditeurs
no-code — §demande du 17/09/2026) pour que chaque dialogue de liste
(routes urls.py, entrées MIDDLEWARE, signaux, templatetags, sections
README, règles CSS, etc.) construise ses lignes de la même façon au lieu
de réinventer son propre Gtk.Box à chaque fois :

  - même enveloppe visuelle : Gtk.Box vertical, classe CSS
    "logic-node-box" (celle déjà utilisée par logic_editor_widget,
    expression_builder, js_class_widget, native_editor_widget,
    py_class_widget, native_struct_class_widget, js_editor_widget,
    html_content_editor_widget — donc déjà la norme de fait du côté
    éditeur de bloc, maintenant étendue aux dialogues de plus haut
    niveau) ;
  - même en-tête : icône + contenu (les champs propres à CE type de
    ligne — fournis par l'appelant, jamais du code brut, voir
    .nocode.syntax_entry.NoCodeSyntaxEntry pour les champs texte) ;
  - mêmes contrôles ▲▼🗑 en boutons "flat", seulement ceux fournis
    (on_move_up/on_move_down/on_delete — None = bouton absent, pas
    désactivé, pour les listes qui n'ont pas de notion d'ordre).

C'est un patron STRUCTUREL/INTERACTIF, pas un thème CSS tout fait :
".logic-node-box" n'a aujourd'hui aucune règle dans styles.py (classe
posée par tous les éditeurs de bloc mais jamais stylée) — l'uniformité
vient de la même disposition et des mêmes interactions, pas d'un habillage
visuel à part. Si une règle CSS est ajoutée un jour pour ".logic-node-box",
tous les appelants de ce module en bénéficient d'un coup.
"""
from __future__ import annotations
from ...i18n import t

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ...ui_icons import EMOJI_ICON_MAP


def build_node_row(icon: str, content: Gtk.Widget, *,
                    on_move_up=None, on_move_down=None, on_duplicate=None,
                    on_delete=None, delete_tooltip: str = "Supprimer",
                    up_sensitive: bool = True, down_sensitive: bool = True,
                    delete_sensitive: bool = True, delete_tooltip_disabled: str | None = None) -> Gtk.Box:
    """Construit une ligne au patron de logic_editor_widget.LogicEditorLevel
    ._row_for : icône + `content` (widget fourni par l'appelant — ses
    propres champs/formulaire) dans un en-tête horizontal, avec des
    boutons ▲▼⧉🗑 optionnels alignés à droite. Ne modifie jamais `content` :
    ce module ne connaît rien du type de donnée édité, seulement la mise
    en forme commune.

    Deux façons d'omettre un bouton, selon le contexte de l'appelant
    (§adaptation contextuelle demandée le 17/09/2026) : passer None au
    callback correspondant (bouton absent — le bon choix pour une liste
    façon « carte », où un bouton sans effet à une extrémité n'a pas sa
    place) ou passer un callback avec *_sensitive=False (bouton présent
    mais grisé — le bon choix pour un arbre/tableau où l'alignement des
    colonnes doit rester constant d'une ligne à l'autre, ex. l'arbre de
    structure d'un template)."""
    wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
    wrapper.set_hexpand(True)
    wrapper.add_css_class("logic-node-box")

    header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
    _glyph = icon.strip().split(" ", 1)[0].replace("\ufe0f", "")
    _icon_name = EMOJI_ICON_MAP.get(_glyph)
    header.append(Gtk.Image.new_from_icon_name(_icon_name or "view-list-symbolic"))  # jamais d'emoji brut affiché
    content.set_hexpand(True)
    header.append(content)

    action_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
    action_btns.add_css_class("linked")
    action_btns.add_css_class("node-action-group")
    _has_action = False

    if on_move_up is not None:
        up_btn = Gtk.Button(icon_name="go-up-symbolic")
        up_btn.add_css_class("block-action-btn")
        up_btn.set_tooltip_text(t("widgets/nocode/node_row.py:81:33"))
        up_btn.set_sensitive(up_sensitive)
        up_btn.connect("clicked", lambda *_: on_move_up())
        action_btns.append(up_btn)
        _has_action = True
    if on_move_down is not None:
        down_btn = Gtk.Button(icon_name="go-down-symbolic")
        down_btn.add_css_class("block-action-btn")
        down_btn.set_tooltip_text(t("widgets/nocode/node_row.py:89:35"))
        down_btn.set_sensitive(down_sensitive)
        down_btn.connect("clicked", lambda *_: on_move_down())
        action_btns.append(down_btn)
        _has_action = True
    if on_duplicate is not None:
        dup_btn = Gtk.Button(icon_name="edit-copy-symbolic")
        dup_btn.add_css_class("block-action-btn")
        dup_btn.set_tooltip_text(t("widgets/nocode/node_row.py:97:34"))
        dup_btn.connect("clicked", lambda *_: on_duplicate())
        action_btns.append(dup_btn)
        _has_action = True
    if on_delete is not None:
        del_btn = Gtk.Button(icon_name="user-trash-symbolic")
        del_btn.add_css_class("block-action-btn")
        del_btn.set_tooltip_text(delete_tooltip if delete_sensitive else (delete_tooltip_disabled or delete_tooltip))
        del_btn.set_sensitive(delete_sensitive)
        del_btn.connect("clicked", lambda *_: on_delete())
        action_btns.append(del_btn)
        _has_action = True

    if _has_action:
        header.append(action_btns)

    wrapper.append(header)
    ranger_actions_sous(wrapper, header)   # boutons sous l'élément, jamais au coin droit
    return wrapper


_ACTION_ICONES = {"go-up-symbolic", "go-down-symbolic", "user-trash-symbolic", "edit-copy-symbolic"}
_CALC_ICONE = "accessories-calculator-symbolic"


def ranger_actions_sous(wrapper, header) -> None:
    """Range les boutons d'action d'une ligne (calculatrice des champs, ▲ ▼ ⧉ 🗑) dans une rangée PROPRE sous l'en-tête de la
    ligne, comme la barre d'un bloc de notebook, au lieu de les laisser collés au coin droit : en affichage portrait, la
    ligne n'est plus encombrée et les boutons restent sous l'élément qu'ils pilotent. Les boutons gardent leurs
    signaux/popovers : ils sont seulement déplacés (aucun texte ajouté). Sans bouton à déplacer, ne fait rien."""
    try:
        from gi.repository import Gtk as _Gtk
        pris = []

        def _icone(w):
            try: return w.get_icon_name()
            except Exception: return None

        enfant = header.get_first_child()
        while enfant is not None:   # boutons posés directement dans l'en-tête (et groupe « node-action-group » de build_node_row)
            if isinstance(enfant, (_Gtk.Button, _Gtk.MenuButton)) and _icone(enfant) in (_ACTION_ICONES | {_CALC_ICONE}):
                pris.append(enfant)
            elif isinstance(enfant, _Gtk.Box) and enfant.has_css_class("node-action-group"):
                pris.append(enfant)
            enfant = enfant.get_next_sibling()

        def _calculs(w):   # calculatrice d'un champ d'expression, quelle que soit sa profondeur dans l'en-tête
            c = w.get_first_child()
            while c is not None:
                if isinstance(c, _Gtk.MenuButton) and _icone(c) == _CALC_ICONE:
                    if c not in pris: pris.append(c)
                elif c not in pris:
                    _calculs(c)
                c = c.get_next_sibling()
        _calculs(header)
        if not pris: return
        pris.sort(key=lambda w: 0 if _icone(w) == _CALC_ICONE else 1)   # calculatrice d'abord, puis ▲ ▼ ⧉ 🗑 (tri stable)
        actions = _Gtk.Box(orientation=_Gtk.Orientation.HORIZONTAL, spacing=2)
        actions.add_css_class("node-actions-sous")
        actions.set_halign(_Gtk.Align.START)
        actions.set_margin_start(4)
        for w in pris:
            parent = w.get_parent()
            if parent is not None: parent.remove(w)
            actions.append(w)
        wrapper.insert_child_after(actions, header)
    except Exception:
        from ...erreurs import signaler_erreur
        signaler_erreur()
