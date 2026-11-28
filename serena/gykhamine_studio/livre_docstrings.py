"""livre_docstrings — « livre » des docstrings d'un projet Python (analyse pure, sans GTK, sans exécuter le code analysé).

Chaque fichier .py est lu avec `ast` (la docstring du module, des classes, des fonctions et des méthodes, imbriquées comprises ;
repli par expression régulière quand le fichier ne se compile pas, donc un fichier en chantier reste lisible). Le résultat est un simple
dict {chemin relatif: [entrée…]} ; `paginer` le range en PAGES — une page = un seul fichier, au plus `par_page` entrées et `max_car`
caractères — pour que l'interface (widgets/file_panel/livre_dialog.py) n'affiche jamais plus d'une page à la fois, même sur un gros projet.

Entrée : {"kind": module|class|function|method, "name": nom qualifié, "line": ligne de définition (1 = début), "sig": signature courte,
"doc": texte nettoyé}. Aucun texte affiché à l'utilisateur ne vit ici."""
from __future__ import annotations
import ast
import inspect
import os
import re
from pathlib import Path

from .fiche_fichier import _IGNORED_DIRS

MAX_OCTETS = 2_000_000   # un fichier .py plus gros (généré, données) n'est pas lu
MAX_DOC = 20_000         # une docstring plus longue est tronquée dans le livre (le fichier, lui, reste intact)
# signature sur plusieurs lignes admise (parenthèses bornées : pas de balayage jusqu'à la fin d'un fichier cassé) ; docstring en triple ou simples guillemets
_REPLI = re.compile(r"^([ \t]*)(class|(?:async[ \t]+)?def)[ \t]+(\w+)[ \t]*(?:\((?:[^()]|\([^()]*\)){0,2000}\))?[^:\n]*:[ \t]*\n[ \t]*[rRuUbB]{0,2}"
                    r"(?:(\"\"\"|''')(.*?)\4|\"([^\"\n]*)\"|'([^'\n]*)')", re.M | re.S)
_REPLI_MODULE = re.compile(r"\A﻿?(?:[ \t]*(?:#[^\n]*)?\n)*[rRuU]{0,2}(?:\"\"\"|''')(.*?)(?:\"\"\"|''')", re.S)


def fichiers_python(racine) -> list[str]:
    """Chemins relatifs (séparateur « / ») des .py du projet, triés. Dossiers techniques et environnements virtuels (pyvenv.cfg) ignorés."""
    racine, out = Path(racine), []
    for dp, dn, fn in os.walk(racine):
        dn[:] = sorted(d for d in dn if d not in _IGNORED_DIRS and not (Path(dp, d, "pyvenv.cfg")).exists())
        out += [(Path(dp, f).relative_to(racine)).as_posix() for f in fn if f.endswith((".py", ".pyw"))]
    return sorted(out)


def _signature(n) -> str:
    try:
        s = "(" + ast.unparse(n.args) + ")" if not isinstance(n, ast.ClassDef) else ("(" + ", ".join(map(ast.unparse, n.bases)) + ")" if n.bases else "")
    except Exception:
        return ""
    return s if len(s) <= 120 else s[:117] + "…)"


def _marche(noeud, pile, dans_classe, out):
    for n in ast.iter_child_nodes(noeud):
        if isinstance(n, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            doc = ast.get_docstring(n)
            if doc:
                kind = "class" if isinstance(n, ast.ClassDef) else "method" if dans_classe else "function"
                out.append({"kind": kind, "name": ".".join(pile + [n.name]), "line": n.lineno, "sig": _signature(n), "doc": doc[:MAX_DOC]})
            _marche(n, pile + [n.name], isinstance(n, ast.ClassDef), out)
        else:
            _marche(n, pile, dans_classe, out)   # def sous un if / try / with : trouvée aussi


def _repli(texte: str) -> list[dict]:
    """Fichier qui ne se compile pas : docstrings repérées à l'expression régulière. Module compris ; la hiérarchie (Classe.méthode) est
    reconstituée par l'indentation, avec les seuls parents DOCUMENTÉS."""
    out = []
    if (mm := _REPLI_MODULE.match(texte)) and (d := inspect.cleandoc(mm.group(1))):
        out.append({"kind": "module", "name": "", "line": 1, "sig": "", "doc": d[:MAX_DOC]})
    pile = []   # (indentation, nom, est une classe) des définitions documentées qui englobent la suivante
    for m in _REPLI.finditer(texte):
        ind, est_classe = len(m.group(1).expandtabs(4)), m.group(2) == "class"
        while pile and pile[-1][0] >= ind:
            pile.pop()
        dans_classe = pile[-1][2] if pile else ind > 0   # parent non documenté : l'indentation seule fait dire « méthode »
        nom = ".".join([p[1] for p in pile] + [m.group(3)])
        pile.append((ind, m.group(3), est_classe))
        doc = inspect.cleandoc(m.group(5) if m.group(4) else (m.group(6) or m.group(7) or ""))
        if doc:
            out.append({"kind": "class" if est_classe else "method" if dans_classe else "function", "name": nom,
                        "line": texte.count("\n", 0, m.start()) + 1, "sig": "", "doc": doc[:MAX_DOC]})
    return out


def docstrings(chemin, ignores: list | None = None) -> list[dict]:
    """Entrées d'un fichier, dans l'ordre du source (le module d'abord). [] si illisible ou trop gros : le chemin est alors ajouté à
    `ignores` (s'il est donné), pour qu'un fichier non lu ne se confonde pas avec un fichier sans docstring."""
    try:
        if os.path.getsize(chemin) > MAX_OCTETS:
            raise OSError("trop gros")
        texte = Path(chemin).read_text("utf-8", errors="replace")
    except OSError:
        if ignores is not None:
            ignores.append(str(chemin))
        return []
    try:
        arbre = ast.parse(texte)
    except (SyntaxError, ValueError, RecursionError):
        return _repli(texte)
    out = []
    if (d := ast.get_docstring(arbre)):
        out.append({"kind": "module", "name": "", "line": 1, "sig": "", "doc": d[:MAX_DOC]})
    _marche(arbre, [], False, out)
    return out


def scanner(racine, progression=None, annule=None, ignores: list | None = None) -> dict[str, list[dict]]:
    """{fichier relatif: entrées} pour tout le projet (les fichiers sans docstring n'y figurent pas). `progression(fait, total)` toutes les
    25 lectures ; `annule()` vrai = arrêt immédiat avec ce qui est déjà lu ; `ignores` (liste) reçoit les chemins relatifs non lus
    (trop gros ou illisibles)."""
    racine, res = Path(racine), {}
    fichiers = fichiers_python(racine)
    for i, rel in enumerate(fichiers):
        if annule and annule():
            break
        non_lu = []
        if (e := docstrings(racine / rel, non_lu)):
            res[rel] = e
        if non_lu and ignores is not None:
            ignores.append(rel)
        if progression and i % 25 == 0:
            progression(i + 1, len(fichiers))
    return res


def _correspond(rel: str, e: dict, f: str) -> bool:
    return not f or f in rel.lower() or f in e["name"].lower() or f in e["doc"].lower()


def paginer(resultats: dict, par_page: int = 10, max_car: int = 6000, filtre: str = "") -> list[dict]:
    """Pages du livre : [{"fichier", "entrees", "partie", "parties"}…], un fichier par page au plus (un gros fichier s'étale sur plusieurs
    parties). `filtre` (sous-chaîne, sans casse) garde les entrées dont le fichier, le nom ou le texte le contient ; un fichier dont le NOM
    correspond est gardé en entier. Le poids d'une entrée est borné : une docstring géante ne remplit pas une page à elle seule."""
    f, pages = filtre.strip().lower(), []
    for rel in sorted(resultats):
        garde = resultats[rel] if (f and f in rel.lower()) else [e for e in resultats[rel] if _correspond(rel, e, f)]
        lot, poids, debut = [], 0, len(pages)
        for e in garde:
            p = min(len(e["doc"]), 1500) + 80
            if lot and (len(lot) >= par_page or poids + p > max_car):
                pages.append({"fichier": rel, "entrees": lot})
                lot, poids = [], 0
            lot.append(e)
            poids += p
        if lot:
            pages.append({"fichier": rel, "entrees": lot})
        for k, pg in enumerate(pages[debut:], 1):
            pg["partie"], pg["parties"] = k, len(pages) - debut
    return pages


def sommaire(pages: list[dict]) -> list[tuple[str, int, int]]:
    """[(fichier, index de sa première page, nombre d'entrées)…] dans l'ordre du livre."""
    out: dict = {}
    for i, pg in enumerate(pages):
        r = out.setdefault(pg["fichier"], [pg["fichier"], i, 0])
        r[2] += len(pg["entrees"])
    return [tuple(v) for v in out.values()]
