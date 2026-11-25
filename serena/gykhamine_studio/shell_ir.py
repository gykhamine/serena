"""Shell IR — arbre d'instructions Bash/sh imbriqué — Serena
=====================================================================
Même patron que js_ir.py / native_ir.py / logic_ir.py (le code source reste
la source de vérité, une zone non reconnue est préservée telle quelle en
« leaf » opaque plutôt que mal interprétée), mais pour Bash : pas
d'accolades — les blocs se ferment par mots-clés (then/elif/else/fi,
do/done, case/esac) et les fonctions par `{ }`.

Structures éditables : if / elif / else, for, while, until, case (cas =
nœuds « pattern »), fonction. Tout le reste (commande, affectation,
pipeline, heredoc, groupe `{ ... }`, sous-shell, commentaire) est une
« leaf » : son texte est restitué à l'identique, les lignes de suite
(heredoc, continuation `\\`) gardent leur indentation d'origine.

Aucun appel bloquant sauf `syntax_error` (un `bash -n` de quelques ms,
timeout 3 s) — il n'est appelé qu'à l'enregistrement, jamais à chaque frappe.

NE PASSE PAS PAR LE SYSTÈME i18n (comme js_ir.py) : les squelettes
(new_if/new_for/...) posent du CODE Bash à écrire tel quel dans le fichier.
"""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field


@dataclass
class ShellNode:
    """kind : "if" | "for" | "while" | "until" | "case" | "pattern" | "func" | "leaf".

    - ``header`` : condition (if/while/until), « var in liste » ou ``((…))``
      (for), expression (case), motif (pattern), nom (func).
    - ``text`` : instruction brute d'une leaf (multi-lignes possible).
    - ``children`` : corps. ``branches`` : {"else": [...]} pour un if ; un
      « elif » est un if marqué ``meta["elif"]`` seul dans la branche else.
    - ``meta`` : ignoré par la régénération, sauf ``term`` (pattern : « ;; »)
      et ``kw`` (func : écrite « function nom {»). ``dependency`` marque une
      leaf produite par l'explorateur de dépendances (comme js_ir/logic_ir).
    """
    kind: str
    header: str = ""
    text: str = ""
    children: list = field(default_factory=list)
    branches: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)


# ── Fabriques (squelettes valides, jamais un corps vide) ─────────────────
def new_leaf(text: str = 'echo "message"') -> ShellNode:
    return ShellNode("leaf", text=text)


def new_if() -> ShellNode:
    return ShellNode("if", '[ -n "$VAR" ]', children=[new_leaf()])


def new_for() -> ShellNode:
    return ShellNode("for", "item in a b c", children=[new_leaf('echo "$item"')])


def new_for_c() -> ShellNode:
    return ShellNode("for", "(( i=0; i<10; i++ ))", children=[new_leaf('echo "$i"')])


def new_while() -> ShellNode:
    return ShellNode("while", '[ "$i" -lt 10 ]', children=[new_leaf()])


def new_until() -> ShellNode:
    return ShellNode("until", '[ "$i" -ge 10 ]', children=[new_leaf()])


def new_pattern() -> ShellNode:
    return ShellNode("pattern", "motif", children=[new_leaf()], meta={"term": ";;"})


def new_case() -> ShellNode:
    return ShellNode("case", '"$1"', children=[new_pattern(), ShellNode(
        "pattern", "*", children=[new_leaf()], meta={"term": ";;"})])


def new_func() -> ShellNode:
    return ShellNode("func", "ma_fonction", children=[new_leaf()])


# ── Analyse ──────────────────────────────────────────────────────────────
_HEREDOC_RE = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_]\w*)\1")
_FUNC_RE = re.compile(
    r"^(?:function\s+([\w.:-]+)(?:\s*\(\s*\))?|([\w.:-]+)\s*\(\s*\))\s*(\{?)$")
_CASE_RE = re.compile(r"^case\s+(.+?)\s+in$")
_PATTERN_RE = re.compile(r"^\(?\s*([^()]+?)\s*\)\s*(.*)$")
_WORD_RE = re.compile(r"(;;&|;;|;&|[^\s;]+)")


def _word(s: str) -> str:
    m = _WORD_RE.match(s)
    return m.group(1) if m else ""


def _incomplete(text: str) -> bool:
    """La commande continue-t-elle sur la ligne suivante ? (continuation,
    pipe/&&/|| final, guillemet ou parenthèse/accolade non fermés)."""
    st = text.rstrip()
    if st.endswith("\\") or re.search(r"(&&|\|\|?)$", st):
        return True
    q, depth, k = None, 0, 0
    while k < len(text):
        c = text[k]
        if c == "\\" and q != "'":
            k += 2
            continue
        if q:
            if c == q:
                q = None
        elif c in "'\"":
            q = c
        elif c == "#" and (k == 0 or text[k - 1].isspace()):
            e = text.find("\n", k)
            k = len(text) if e == -1 else e
            continue
        elif c in "({":
            depth += 1
        elif c in ")}":
            depth -= 1
        k += 1
    return q is not None or depth > 0


def _leaf_end(lines: list, i: int) -> int:
    """Dernière ligne de la commande qui commence en `i`."""
    n, j = len(lines), i
    while True:
        docs = _HEREDOC_RE.findall(lines[j])
        if docs:
            for _q, delim in docs:
                j += 1
                while j < n and lines[j].strip() != delim:
                    j += 1
            return min(j, n - 1)
        if j + 1 < n and _incomplete("\n".join(lines[i:j + 1])):
            j += 1
            continue
        return j


def _leaf(lines: list, i: int, j: int) -> ShellNode:
    rest = lines[i + 1:j + 1]
    return ShellNode("leaf", text="\n".join([lines[i].strip()] + rest))


def _opaque_end(lines: list, i: int) -> int:
    from .parser import _find_shell_block_end  # réutilisé : aucun 2e algorithme de fin de bloc
    return _find_shell_block_end(lines, i)


def _head(lines: list, i: int, kw: str, tail: str):
    """(en-tête, ligne suivante) de `kw … ; tail` (tail sur la même ligne ou la suivante)."""
    s = lines[i].strip()
    m = re.match(rf"^{kw}\s+(.*?)\s*(?:;|\s)\s*{tail}$", s)
    if m:
        return m.group(1), i + 1
    if re.match(rf"^{kw}\s+\S", s) and i + 1 < len(lines) and lines[i + 1].strip() == tail:
        return s[len(kw):].strip().rstrip(";").strip(), i + 2
    return None


def _parse_if(lines: list, cond: str, i: int):
    node = ShellNode("if", cond)
    node.children, i = _parse(lines, i, ("elif", "else", "fi"))
    if i >= len(lines):
        return None, i
    w = _word(lines[i].strip())
    if w == "elif":
        h = _head(lines, i, "elif", "then")
        sub, i = _parse_if(lines, *h) if h else (None, i)
        if sub is None:
            return None, i
        sub.meta["elif"] = True  # ferme toute la chaîne (un seul fi)
        node.branches["else"] = [sub]
        return node, i
    if w == "else":
        if lines[i].strip() != "else":
            return None, i
        node.branches["else"], i = _parse(lines, i + 1, ("fi",))
    if i >= len(lines) or lines[i].strip() != "fi":
        return None, i
    return node, i + 1


def _parse_case(lines: list, expr: str, i: int):
    node, n = ShellNode("case", expr), len(lines)
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        if s == "esac":
            return node, i + 1
        m = _PATTERN_RE.match(s)
        if not m:  # commentaire entre deux cas, motif exotique… : bloc conservé tel quel
            return None, i
        pat, rest = m.groups()
        pn = ShellNode("pattern", pat)
        if rest:  # cas sur une seule ligne : `a) cmd ;;`
            mt = re.match(r"^(.*?)\s*(;;&|;;|;&)$", rest)
            if not mt:
                return None, i
            pn.children = [ShellNode("leaf", text=mt.group(1))] if mt.group(1) else []
            pn.meta["term"] = mt.group(2)
            i += 1
        else:
            pn.children, i = _parse(lines, i + 1, (";;", ";;&", ";&", "esac"))
            if i >= n:
                return None, i
            t = lines[i].strip()
            if t in (";;", ";;&", ";&"):
                pn.meta["term"] = t
                i += 1
        node.children.append(pn)
    return None, i


def _parse(lines: list, i: int, stops: tuple = ()):
    """Analyse à partir de la ligne `i` jusqu'à un mot d'arrêt (non consommé)."""
    nodes, n = [], len(lines)
    while i < n:
        s = lines[i].strip()
        if not s:
            i += 1
            continue
        w = _word(s)
        if w in stops and (w != "}" or s == "}"):
            break
        node, j = None, i
        if s.startswith("#"):
            node, j = _leaf(lines, i, i), i + 1
        elif _FUNC_RE.match(s):
            m = _FUNC_RE.match(s)
            nxt = i + 1
            ok = bool(m.group(3))
            if not ok and nxt < n and lines[nxt].strip() == "{":
                ok, nxt = True, nxt + 1
            if ok:
                func = ShellNode("func", m.group(1) or m.group(2))
                if m.group(1):
                    func.meta["kw"] = True
                func.children, j = _parse(lines, nxt, ("}",))
                node, j = (func, j + 1) if j < n and lines[j].strip() == "}" else (None, i)
        elif w == "if":
            h = _head(lines, i, "if", "then")
            node, j = _parse_if(lines, *h) if h else (None, i)
        elif w in ("for", "while", "until"):
            h = _head(lines, i, w, "do")
            if h:
                node = ShellNode(w, h[0])
                node.children, j = _parse(lines, h[1], ("done",))
                node, j = (node, j + 1) if j < n and lines[j].strip() == "done" else (None, i)
        elif w == "case" and _CASE_RE.match(s):
            node, j = _parse_case(lines, _CASE_RE.match(s).group(1), i + 1)
        if node is None:
            # construction composée non reconnue (ou simple commande) : leaf opaque
            compound = w in ("if", "for", "while", "until", "case", "select") or bool(_FUNC_RE.match(s))
            j = (_opaque_end(lines, i) if compound else _leaf_end(lines, i))
            node, j = _leaf(lines, i, j), j + 1
        nodes.append(node)
        i = j
    return nodes, i


def parse_block(text: str) -> list:
    """Découpe un bloc Bash (corps de fonction, bloc de haut niveau) en nœuds frères."""
    return _parse(text.splitlines(), 0)[0]


# ── Régénération ─────────────────────────────────────────────────────────
def _body(nodes: list, ind: str, step: str) -> list:
    out: list = []
    for n in nodes:
        out.extend(_render(n, ind, step))
    return out or [ind + ":"]  # un corps vide est une erreur de syntaxe en Bash


def _render(n: ShellNode, ind: str, step: str) -> list:
    if n.kind == "leaf":
        first, *rest = n.text.split("\n")
        return [ind + first] + rest  # lignes de suite (heredoc…) restituées brutes
    if n.kind == "func":
        head = f"function {n.header} {{" if n.meta.get("kw") else f"{n.header}() {{"
        return [ind + head] + _body(n.children, ind + step, step) + [ind + "}"]
    if n.kind == "if":
        out = [f"{ind}if {n.header}; then"] + _body(n.children, ind + step, step)
        cur = n
        while "else" in cur.branches:
            br = cur.branches["else"]
            if len(br) == 1 and br[0].kind == "if" and br[0].meta.get("elif"):
                cur = br[0]
                out += [f"{ind}elif {cur.header}; then"] + _body(cur.children, ind + step, step)
                continue
            out += [ind + "else"] + _body(br, ind + step, step)
            break
        return out + [ind + "fi"]
    if n.kind in ("for", "while", "until"):
        return ([f"{ind}{n.kind} {n.header}; do"] + _body(n.children, ind + step, step)
                + [ind + "done"])
    if n.kind == "case":
        out = [f"{ind}case {n.header} in"]
        for p in n.children:
            out.append(f"{ind}{step}{p.header})")
            out += [ln for c in p.children for ln in _render(c, ind + step * 2, step)]
            if p.meta.get("term"):
                out.append(f"{ind}{step * 2}{p.meta['term']}")
        return out + [ind + "esac"]
    return []


def render_indented_body(nodes: list, indent: str) -> str:
    """Prêt à être splicé entre l'en-tête et l'accolade fermante d'une fonction
    existante (même contrat que js_ir/logic_ir.render_indented_body)."""
    return "\n".join(_body(nodes, indent, indent or "  ")) + "\n"


def regenerate_source(nodes: list) -> str:
    return render_indented_body(nodes, "")


def syntax_error(code: str):
    """Message de `bash -n` si `code` est invalide, sinon None (ou si bash est absent)."""
    try:
        r = subprocess.run(["bash", "-n"], input=code, capture_output=True,
                           text=True, timeout=3)
    except (OSError, subprocess.SubprocessError):
        return None
    return (r.stderr.strip() or "syntax error") if r.returncode else None
