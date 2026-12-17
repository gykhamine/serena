"""Carte structurelle no-code — Serena
=====================================================
Remplace l'affichage automatique de code brut (Gtk.TextView(fn.code) /
Gtk.TextView(sc.code)) qui existait encore dans js_builder_dialog.py et
native_cpp_builder_dialog.py lors de la simple SÉLECTION d'une fonction ou
d'une classe/struct dans la liste, par une carte graphique (Entrées /
Calcul / Sortie pour une fonction, Membres pour une classe/struct) — même
esprit que native_cpp_builder_dialog._render_function_card, désormais
partagé pour ne jamais dupliquer le composant (§4) et unifier les trois
langages (Python/JS/C-C++) sur EXACTEMENT le même patron :

  « Dans l'interface no-code, on ne voit pas le code — on voit des
  formulaires et des structures bien définies. Si on veut voir le code,
  on le voit dans l'éditeur de bloc. » (règle du 17/09/2026)

Le bouton « Voir le code » (déjà présent dans les deux dialogues, branché
sur `on_open_in_editor`) reste l'UNIQUE endroit où le code réel est
visible — il bascule vers l'éditeur de bloc, jamais un second aperçu ici.
"""
from __future__ import annotations

import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from .syntax_palette import colorier_carte


def attach_actions(frame: Gtk.Frame, actions) -> Gtk.Frame:
    """Intègre des boutons DANS la carte de description, en liste verticale
    (sous le texte), au lieu d'une rangée horizontale d'en-tête. Réutilisable
    sur toute Gtk.Frame dont l'enfant est le texte de description ; peut être
    rappelée plusieurs fois (les boutons s'ajoutent à la suite)."""
    actions = [a for a in (actions or []) if a is not None]
    if not actions:
        return frame
    box = frame.get_child()
    if not getattr(box, "_gy_actions", False):
        tv = box
        frame.set_child(None)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box._gy_actions = True
        box.append(tv)
        frame.set_child(box)
    for b in actions:
        b.set_hexpand(True)
        box.append(b)
    return frame


def _card_view(text: str, actions=None) -> Gtk.Widget:
    tv = Gtk.TextView(editable=False, monospace=True, cursor_visible=False,
                       wrap_mode=Gtk.WrapMode.WORD)
    tv.get_buffer().set_text(text)
    colorier_carte(tv.get_buffer())   # nom / entrées / sortie dans la couleur de leur élément
    tv.add_css_class("nocode-structure-card")
    frame = Gtk.Frame()
    frame.set_child(tv)
    return attach_actions(frame, actions)


def _iter_nodes(nodes):
    """Parcourt récursivement un arbre de nodes (logic_ir/js_ir/native_ir —
    même duck-typing : .children, .branches (dict de listes), .cases pour
    le switch C/C++), sans jamais toucher au texte/code sous-jacent."""
    for n in nodes or []:
        yield n
        yield from _iter_nodes(getattr(n, "children", None) or [])
        for blist in (getattr(n, "branches", None) or {}).values():
            yield from _iter_nodes(blist)
        for case in getattr(n, "cases", None) or []:
            yield from _iter_nodes(getattr(case, "children", None) or [])


_CONDITION_KINDS = {"if"}
_LOOP_KINDS = {"for", "forof", "forin", "while", "dowhile"}
_EXCEPTION_KINDS = {"try", "switch", "match"}


def count_control_kinds(nodes: list) -> tuple[int, int, int]:
    """(conditions, boucles, essayer/switch) sur tout l'arbre — pour donner
    à la carte de fonction JS/C la même section « LOGIQUE » que celle déjà
    affichée côté Python (logic_module_dialog._render_function_card),
    sans jamais afficher le code lui-même."""
    conditions = loops = exceptions = 0
    for n in _iter_nodes(nodes):
        k = getattr(n, "kind", None)
        if k in _CONDITION_KINDS:
            conditions += 1
        elif k in _LOOP_KINDS:
            loops += 1
        elif k in _EXCEPTION_KINDS:
            exceptions += 1
    return conditions, loops, exceptions


def build_function_card(name: str, params: list[str], body_size: int,
                         return_info: str | None = None,
                         extra: str | None = None,
                         nodes: list | None = None,
                         actions=None) -> Gtk.Widget:
    """Carte ENTRÉES / LOGIQUE / SORTIE d'une fonction — jamais son code
    source. `body_size` est un nombre indicatif (lignes ou instructions de
    haut niveau) affiché si `nodes` n'est pas fourni ; quand `nodes` (l'arbre
    déjà parsé par l'appelant) est fourni, la section LOGIQUE détaille le
    nombre de conditions/boucles/essayer-switch, comme côté Python. `extra`
    est une ligne libre optionnelle (ex. « fonction fléchée »)."""
    lines = [name, ""]
    lines.append(t("widgets/nocode/structure_card.py:v:106:17"))
    if params:
        for p in params:
            lines.append(f"  ├── {p}")
    else:
        lines.append(t("widgets/nocode/structure_card.py:v:111:21"))
    lines.append("")
    lines.append(t("carte.logique") if nodes is not None else t("carte.calcul"))
    if nodes is not None:
        conditions, loops, exceptions = count_control_kinds(nodes)
        lines.append(tf("carte.si", conditions))
        lines.append(tf("carte.boucles", loops))
        lines.append(tf("carte.essayer_switch", exceptions))
    else:
        lines.append(tf("widgets/nocode/structure_card.py:v:120:21", body_size))
    if extra:
        lines.append(f"  {extra}")
    if return_info:
        lines.append("")
        lines.append(t("carte.sortie"))
        lines.append(f"  └── {return_info}")
    return _card_view("\n".join(lines), actions)


def build_class_card(name: str, keyword: str, bases: str, member_count: int,
                      is_template: bool = False, actions=None) -> Gtk.Widget:
    """Carte STRUCTURE d'une classe/struct — jamais son code source."""
    title = f"{keyword} {name}".strip() + (t("widgets/nocode/structure_card.py:v:133:43") if is_template else "")
    lines = [title, ""]
    if bases:
        lines.append(tf("widgets/nocode/structure_card.py:v:136:21", bases))
        lines.append("")
    lines.append(t("carte.membres"))
    lines.append(tf("widgets/nocode/structure_card.py:v:139:17", member_count))
    return _card_view("\n".join(lines), actions)
