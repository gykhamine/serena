"""Moteur de construction partagé — éditeurs de logique no-code
================================================================
§unification « père spirituel Python » (demande du 19/09/2026) :
logic_editor_widget.LogicEditorLevel (Python) est la référence visuelle/
interactive de TOUS les éditeurs de logique imbriquée. js_editor_widget.
JsEditorLevel (JavaScript) et native_editor_widget.NativeEditorLevel
(C/C++) répliquaient jusqu'ici ce patron par COPIER-COLLER (mêmes
docstrings « réplique JS »/« réplique C » dans chaque fichier) au lieu de
partager un seul moteur — donc trois maintenances séparées pour une seule
et même mécanique. Ce module factorise la partie strictement mécanique
(reconstruction visuelle de l'arbre, déplacement/suppression/insertion
d'un nœud) commune aux trois langages : SEULES les propriétés propres à
chaque nœud (icônes, formulaires d'en-tête par kind, types insérables)
restent dans logic_editor_widget.py/js_editor_widget.py/
native_editor_widget.py, chacun avec son propre IR (logic_ir/js_ir/
native_ir).

`level` doit exposer : .nodes (liste), ._add_button(at_index, compact),
._row_for(node, index) et être lui-même un Gtk.Box (append/remove/
get_first_child/get_next_sibling) — déjà le cas des 3 classes existantes.
"""
from __future__ import annotations
from ...erreurs import journaliser_erreur


_BATCH_FIRST = 12   # lignes tracées tout de suite (de quoi remplir l'écran sans attendre)
_BATCH = 6          # lignes par passage de la boucle GTK ensuite


def rebuild_tree_level(level) -> None:
    """Algorithme de référence Python (logic_editor_widget.LogicEditorLevel
    ._rebuild) : un seul point d'insertion séparé avant le tout premier
    nœud, puis un point d'insertion collé à la fin de CHAQUE ligne déjà
    tracée — jamais une rangée de boutons tous détachés en haut du
    niveau (ancien comportement JS/C, désormais aligné).

    §asynchrone (24/10/2026) : un niveau de plus de _BATCH_FIRST nœuds ne
    se trace plus d'un bloc (c'est ce qui gelait l'interface à l'ouverture
    d'un gros éditeur no-code) : les premières lignes apparaissent tout de
    suite, le reste suit par lots à chaque passage de la boucle GTK. Ordre
    et rendu identiques ; un nouveau rebuild (ou la sortie du niveau)
    annule proprement les lots restants (jeton _rb_gen)."""
    from gi.repository import GLib
    child = level.get_first_child()
    while child:
        nxt = child.get_next_sibling()
        level.remove(child)
        child = nxt
    gen = level._rb_gen = getattr(level, "_rb_gen", 0) + 1
    nodes = level.nodes
    n = len(nodes)

    def _add(i):
        node = nodes[i]
        if i == 0:
            level.append(level._add_button(0, compact=True))
        row = level._row_for(node, i)
        row.append(level._add_button(i + 1, compact=(i + 1 < n)))
        level.append(row)

    if not nodes:
        level.append(level._add_button(0))
        return
    first = min(n, _BATCH_FIRST)
    for i in range(first):
        _add(i)
    if first == n:
        return
    pos = [first]

    def _step():
        # périmé (rebuild relancé, liste modifiée) : on s'arrête
        if level._rb_gen != gen or len(level.nodes) != n:
            return False
        stop = min(n, pos[0] + _BATCH)
        for i in range(pos[0], stop):
            _add(i)
        pos[0] = stop
        return stop < n
    GLib.idle_add(_step, priority=GLib.PRIORITY_DEFAULT_IDLE)


def move_node(nodes: list, index: int, direction: int) -> None:
    j = index + direction
    if 0 <= index < len(nodes) and 0 <= j < len(nodes):
        nodes[index], nodes[j] = nodes[j], nodes[index]


def delete_node(nodes: list, index: int, on_restore=None) -> None:
    """Supprime le nœud ; avec `on_restore` (le _notify_and_rebuild du niveau), une notification
    « Élément supprimé — Annuler » permet de le remettre à sa place (bloc entier, enfants compris)."""
    if not 0 <= index < len(nodes):
        return
    node = nodes.pop(index)
    if on_restore is None:
        return
    try:
        from ...i18n import t
        from ...notifications import notifier

        def _undo(*_):
            if not any(n is node for n in nodes):  # jamais deux fois (identité, pas égalité)
                nodes.insert(min(index, len(nodes)), node)
                on_restore()
        notifier(t("widgets/nocode/tree_ops.py:supprime"), None, t("widgets/nocode/tree_ops.py:annuler"), _undo)
    except Exception:
        journaliser_erreur()  # la suppression reste faite ; seule l'annulation est indisponible


def insert_nodes(nodes: list, at_index: int | None, node_or_list) -> None:
    idx = len(nodes) if at_index is None else min(at_index, len(nodes))
    nodes[idx:idx] = node_or_list if isinstance(node_or_list, list) else [node_or_list]
