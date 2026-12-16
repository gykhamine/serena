"""Rendu coloré (Pango) des éléments d'un template : balise, #id, .classe et tags Django, avec la palette des
constructeurs Python/JS (syntax_palette). Sans dépendance GTK."""
from __future__ import annotations

import html

from .syntax_palette import couleur, markup

# Élément du template -> genre de la palette
GENRES = {"tag": "function", "id": "constant", "class": "string", "keyword": "keyword", "variable": "variable",
          "attribute": "attribute", "comment": "comment", "punct": "punct"}


def _span(texte: str, element: str, gras: bool = False) -> str:
    c = couleur(GENRES[element])
    attrs = (f' foreground="{c}"' if c else "") + (' weight="bold"' if gras else "")
    return f"<span{attrs}>{html.escape(texte, quote=False)}</span>"


def _expr(texte: str) -> str:
    return markup(texte, "python") or ""


def node_markup(node) -> str:
    """Étiquette d'un noeud : « div  #principal  .carte .large », chaque élément séparé et dans sa couleur."""
    if node.kind == "element":
        groupes = [_span(node.tag, "tag")]
        if node.id_value:
            dyn = _span(" (dyn)", "punct") if node.id_dynamic else ""
            groupes.append(_span(f"#{node.id_value}", "id", True) + dyn)
        statiques = [_span(f".{c.name}", "class", True) for c in node.classes if c.kind == "static"]
        if statiques:
            groupes.append(" ".join(statiques))
        autres = [_span(f"dyn {c.kind}:{c.name}", "variable") for c in node.classes if c.kind != "static"]
        if autres:
            groupes.append(", ".join(autres))
        return "   ".join(groupes)
    if node.kind in ("django_block", "branch", "django_tag"):
        args = f" {_expr(node.args)}" if node.args else ""
        return f"{_span('{%', 'punct')} {_span(node.tag, 'keyword', True)}{args} {_span('%}', 'punct')}"
    if node.kind == "variable":
        return f"{_span('{{', 'punct')} {_expr(node.args)} {_span('}}', 'punct')}"
    if node.kind == "comment":
        return _span("{# ... #}", "comment")
    return html.escape(node.kind, quote=False)
