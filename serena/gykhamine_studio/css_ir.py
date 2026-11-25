"""CSS IR — édition no-code d'un bloc CSS isolé — Serena
=============================================================================
§ suite à l'échange du 13/09/2026 : « dans l'éditeur de blocs... le bloc
est découpé, c'est un morceau de code » — l'éditeur no-code des blocs
css_selector/css_at_*/css_property/css_variable réutilisait à tort le
Constructeur de Templates ENTIER (résolution projet, écriture immédiate
sur disque) au lieu de traiter le bloc comme n'importe quel autre corps de
fonction Python/JS/C : parsé en noeuds éditables, régénéré en texte,
écrit via on_save_cb (bouton Enregistrer), jamais de ré-analyse projet.

Ce module ne fait QUE ça — même patron exact que logic_ir.py/js_ir.py/
native_ir.py, appliqué au contenu d'un bloc CSS :

  - "decl" : une déclaration "propriété: valeur;" — éligible au catalogue
    widgets/css_catalog.py (même catalogue que le Constructeur de
    Templates, jamais un second catalogue).
  - "raw"  : tout le reste (règle imbriquée @media/@keyframes, sélecteur
    imbriqué, commentaire) — édité en texte libre, réordonnable/
    supprimable comme n'importe quel autre noeud, mais sans bouton
    catalogue (aucun second parseur CSS complet — la validation réelle
    reste le rôle du navigateur/linter du projet, jamais un vérificateur
    de syntaxe parallèle, même principe que native_ir/js_ir).

§21/§40 : aucun accès disque, aucune ré-analyse projet ici — le texte du
bloc (self.block["code"] dans BlockCard) est la seule entrée, comme pour
tous les autres langages.
"""
from __future__ import annotations
import re
from dataclasses import dataclass

_DECL_RE = re.compile(r"^([\w-]+)\s*:\s*(.*?)\s*;?\s*$", re.DOTALL)


@dataclass
class CssNode:
    kind: str        # "decl" | "raw"
    prop: str = ""   # kind == "decl" seulement
    value: str = ""  # kind == "decl" seulement
    raw: str = ""    # kind == "raw" seulement — texte brut tel quel


def _split_top_level(body: str) -> list:
    """Découpe body en morceaux top-level, chacun étant SOIT un groupe
    {..} complet (règle/étape imbriquée : @media { .x{..} }, @keyframes
    { 0%{..} }), SOIT un segment jusqu'au premier ';' rencontré à
    profondeur 0 (déclaration simple) — jamais de coupure au milieu d'un
    groupe imbriqué."""
    chunks = []
    i, n = 0, len(body)
    while i < n:
        while i < n and body[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        start = i
        depth = 0
        j = i
        while j < n:
            ch = body[j]
            if ch == "{":
                depth += 1
            elif ch == "}":
                if depth == 0:
                    break
                depth -= 1
                if depth == 0:
                    j += 1
                    break
            elif ch == ";" and depth == 0:
                j += 1
                break
            j += 1
        else:
            j = n
        chunk = body[start:j].strip()
        if chunk:
            chunks.append(chunk)
        i = max(j, start + 1)
    return chunks


def parse_block(body: str) -> list:
    """§ appelé par block_card._split_function_block_braces, comme
    js_ir.parse_block/native_ir.parse_block — reçoit le texte ENTRE les
    accolades du bloc (le sélecteur/at-rule lui-même reste dans
    header_src, peleé avant l'appel)."""
    nodes = []
    for chunk in _split_top_level(body):
        if "{" not in chunk:
            m = _DECL_RE.match(chunk)
            if m:
                nodes.append(CssNode(kind="decl", prop=m.group(1).strip(), value=m.group(2).strip()))
                continue
        nodes.append(CssNode(kind="raw", raw=chunk))
    return nodes


def render_indented_body(nodes: list, indent: str = "  ") -> str:
    """§ appelé par block_card._on_save, comme pour py/js/c — reconstitue
    UNIQUEMENT le corps (entre accolades) ; header_src/trailer_src
    (sélecteur/at-rule + accolades) sont déjà conservés tels quels par
    l'appelant."""
    lines = []
    for node in nodes:
        if node.kind == "decl":
            lines.append(f"{indent}{node.prop}: {node.value};")
        else:
            raw_lines = node.raw.splitlines() or [node.raw]
            lines.append(f"{indent}{raw_lines[0]}")
            lines.extend(raw_lines[1:])
    return "\n".join(lines) + ("\n" if lines else "")


def new_decl(prop: str = "color", value: str = "inherit") -> CssNode:
    return CssNode(kind="decl", prop=prop, value=value)


def new_raw(text: str = "/* règle */") -> CssNode:
    return CssNode(kind="raw", raw=text)


# ═════════════════════════════════════════════════════════════════════════
# Déclaration isolée (bloc "css_property"/"css_variable", kind="whole") —
# le bloc ENTIER est une seule déclaration, comme "class" pour native_ir.
# ═════════════════════════════════════════════════════════════════════════

def parse_declaration(code: str) -> "CssNode | None":
    nodes = parse_block(code)
    if len(nodes) != 1:
        return None
    return nodes[0]


def render_declaration(node: CssNode) -> str:
    if node.kind == "decl":
        return f"{node.prop}: {node.value};\n"
    return node.raw + "\n"
