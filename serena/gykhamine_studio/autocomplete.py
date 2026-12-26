"""autocomplete.py — autocomplétion « à la VS Code » des éditeurs de texte brut.

Une seule logique, branchée comme autoclose.py sur l'éditeur de bloc (ligne et
fenêtre de focus) et sur le mode mono. Elle ne dépend d'aucune source de
données propre : elle réutilise les moteurs de l'explorateur des dépendances.

* Python : package → module → classe/méthode → paramètres (`from x import …`,
  `import x.y`, `alias.membre`, `fonction(param=…)`) via callable_operation
  (inspect_python_module / inspect_python_class) et python_environment_analyzer ;
* C / C++ : `#include <…>` (arborescence réelle de /usr/include ou du projet) puis
  fonctions des en-têtes inclus (native_module_analyzer) ;
* JavaScript : GJS d'abord (`import GObject from 'gi://GObject'`, `gi://`, `imports.gi`, `resource:///org/gnome/shell/`,
  membres des bibliothèques GNOME par introspection, gjs_support) puis catalogue de l'éditeur no-code (modèles
  d'instruction) + fonctions du projet (js_module_analyzer) ; HTML : balises encadrées + attributs ; CSS :
  propriétés + valeurs usuelles (catalogues no-code).
Structures (tous les langages) : en début de ligne, `def`, `class`, `if`, `for`, `while`, `try`,
`except`, `match`/`case`, `with`, variable… (Python) ; `function`, `const`, `switch`, `try`… (JS) ;
`main`, `struct`, `enum`, `#include`… (C) ; `@media`, `@keyframes`… (CSS) ; `html5`… (HTML) : le
squelette est plaqué à l'indentation courante, le nom à saisir sélectionné ; `import` / `from` /
`#include` enchaînent sur le choix du module ou de l'en-tête.
Noms déjà écrits (tous les langages) : fonctions, classes, variables, macros et types du fichier,
puis ceux du module / de l'en-tête importé (`from x import *`, `#include`), membres vus après
`self.` / `this.` / `objet.` / `ptr->`, et mots du fichier (comme VS Code). Modules `.py` du projet
dans `import` / `from`. Fichiers et dossiers du projet dans les chaînes de chemin (`open("`, `src="`,
`url(`, `import … from "./`, `#include "`), dossier par dossier. Aucune suggestion dans un commentaire
ni dans un texte entre guillemets qui n'est pas un chemin.
Erreurs (`diagnostiquer`, à Entrée, sous le curseur, textes i18n `diag_*`) : appel d'un nom jamais défini, d'un module
introuvable, arguments manquants ou en trop d'une fonction du fichier, balise HTML ou propriété CSS inconnue ; en Python aussi (`ast`) : syntaxe,
indentation, variable non déclarée (portée réelle ; `import *` lu dans le module ; contrôlé même si une autre ligne du fichier est fautive), argument par défaut mutable, `is` sur un littéral, boucle sans fin,
récursion sans cas d'arrêt, division par 0, `str + int` ; en JavaScript / C / C++ aussi : `=` dans une condition, `;` parasite, constante réaffectée, division par 0, boucle sans fin,
chaîne non fermée (et, en C / C++, `;` oublié, fermante sans ouvrante) — avec la conséquence propre
au langage (Python : exception ; C / C++ : erreur de compilation ; JavaScript : valeur `undefined` ; HTML / CSS : ignoré sans message).
Les commandes ne sont pas proposées (une commande = une méthode à autocompléter).

Entrée : si un popup est ouvert, valide la proposition ; sinon la ligne suivante
descend d'une tabulation après une déclaration (Python : `def`, `if`, `for`… se
terminant par `:` ; autres langages : ligne se terminant par `{`, `(` ou `[`).
Ctrl+Espace force l'ouverture ; Échap ferme ; Tab valide aussi.
"""
from __future__ import annotations

from .erreurs import journaliser_erreur, signaler_erreur
from .popover_borne import borner_popover
import ast
import builtins
import inspect
import keyword
import os
import re
import sys
import threading
import time
from collections import Counter
from pathlib import Path

from . import cache_modules
from .autoclose import _ALIAS
from .i18n import tf
from .ts_core import parse as _ts_parse

_PY_DECL = {"def", "class", "if", "elif", "else", "for", "while", "try", "except",
            "finally", "with", "async", "match", "case"}
_CACHE: dict = {}          # chemin dotté / en-tête / racine → éléments (remplis en arrière-plan)
_MAX = 60
_DEDENT = {"else", "else:", "elif", "except", "finally", "case"}     # se rangent à un niveau plus haut que la ligne du dessus


def _lang(lang, ext):
    for v in (lang, ext):
        v = _ALIAS.get((v or "").strip().lower().lstrip("."), (v or "").strip().lower().lstrip("."))
        if v in ("python", "javascript", "html", "css", "scss", "less"):
            return "css" if v in ("scss", "less") else v
        if v in ("cpp", "cpphdr", "hpp", "cc", "cxx", "hxx", "hh"):
            return "cpp"
        if v in ("c", "chdr", "h"):
            return "c"
        if v in ("json", "jsonc", "json5", "geojson"):
            return "json"
    return None


# ── Structures : « ‹…› » = zone sélectionnée après insertion (« ‹› » = curseur seul), \t = une
# tabulation de l'éditeur, \n = nouvelle ligne à l'indentation courante. Le détail affiché
# est la première ligne du code (aucun texte à traduire).
_PY = [
    ("def", "def ‹nom›(args):\n\tpass"), ("async", "async def ‹nom›(args):\n\tpass"),
    ("class", "class ‹Nom›:\n\tdef __init__(self):\n\t\tpass"),
    ("var", "‹nom› = valeur"), ("lambda", "lambda ‹x›: x"),
    ("if", "if ‹condition›:\n\tpass\nelif ‹condition›:\n\tpass\nelse:\n\tpass"), ("elif", "elif ‹condition›:\n\tpass"), ("else", "else:\n\t‹pass›"),
    ("for", "for ‹element› in iterable:\n\tpass"), ("while", "while ‹condition›:\n\tpass"),
    ("try", "try:\n\t‹pass›\nexcept Exception as erreur:\n\tpass\nfinally:\n\tpass"),
    ("except", "except ‹Exception› as erreur:\n\tpass"), ("finally", "finally:\n\t‹pass›"),
    ("raise", "raise ‹Exception›(\"\")"), ("assert", "assert ‹condition›"),
    ("with", "with ‹open(chemin)› as f:\n\tpass"),
    ("match", "match ‹valeur›:\n\tcase motif:\n\t\tpass\n\tcase _:\n\t\tpass"),
    ("case", "case ‹motif›:\n\tpass"), ("return", "return ‹›"),
    ("main", "if __name__ == \"__main__\":\n\t‹main›()"),
    ("import", "import ‹›"), ("from", "from ‹› import nom"),
]
_JS = [
    ("function", "function ‹nom›(args) {\n\t\n}"), ("async", "async function ‹nom›(args) {\n\t\n}"),
    ("arrow", "const ‹nom› = (args) => {\n\t\n};"), ("class", "class ‹Nom› {\n\tconstructor() {\n\t\t\n\t}\n}"),
    ("const", "const ‹nom› = valeur;"), ("let", "let ‹nom› = valeur;"), ("var", "var ‹nom› = valeur;"),
    ("if", "if (‹condition›) {\n\t‹›\n} else if (‹condition›) {\n\t‹›\n} else {\n\t‹›\n}"), ("else", "else {\n\t‹›\n}"),
    ("for", "for (let ‹i› = 0; i < n; i++) {\n\t\n}"), ("forof", "for (const ‹element› of iterable) {\n\t\n}"),
    ("forin", "for (const ‹cle› in objet) {\n\t\n}"), ("while", "while (‹condition›) {\n\t\n}"),
    ("do", "do {\n\t\n} while (‹condition›);"),
    ("switch", "switch (‹valeur›) {\n\tcase x:\n\t\tbreak;\n\tdefault:\n\t\tbreak;\n}"),
    ("try", "try {\n\t‹›\n} catch (erreur) {\n\t‹›\n} finally {\n\t‹›\n}"), ("catch", "catch (‹erreur›) {\n\t\n}"),
    ("throw", "throw new Error(‹\"\"›);"), ("import", "import { ‹nom› } from \"module\";"),
    ("export", "export ‹›"),
]
_C = [
    ("#include", "#include <‹›>"), ("#define", "#define ‹NOM› valeur"), ("main", "int main(int argc, char **argv) {\n\t‹›\n\treturn 0;\n}"),
    ("func", "int ‹nom›(args) {\n\treturn 0;\n}"), ("var", "int ‹nom› = 0;"),
    ("if", "if (‹condition›) {\n\t‹›\n} else if (‹condition›) {\n\t‹›\n} else {\n\t‹›\n}"), ("else", "else {\n\t‹›\n}"),
    ("for", "for (int ‹i› = 0; i < n; i++) {\n\t\n}"), ("while", "while (‹condition›) {\n\t\n}"),
    ("do", "do {\n\t\n} while (‹condition›);"),
    ("switch", "switch (‹valeur›) {\n\tcase 0:\n\t\tbreak;\n\tdefault:\n\t\tbreak;\n}"),
    ("struct", "struct ‹Nom› {\n\tint champ;\n};"), ("enum", "enum ‹Nom› {\n\tVALEUR\n};"),
    ("typedef", "typedef struct {\n\tint champ;\n} ‹Nom›;"),
]
# C n'a pas d'exceptions : `try` / `throw` / `catch` deviennent les idiomes C (test du code retour,
# message sur stderr) ; le C++ ajoute les vraies structures du langage.
_C += [
    ("try", "if (‹appel›() != 0) {\n\tperror(\"erreur\");\n\treturn -1;\n}"),
    ("catch", "if (errno != 0) {\n\tperror(\"‹erreur›\");\n\treturn -1;\n}"),
    ("throw", "fprintf(stderr, \"‹erreur›\\n\");\nexit(EXIT_FAILURE);"),
    ("malloc", "‹type›* ptr = malloc(sizeof(*ptr));\nif (ptr == NULL) {\n\tperror(\"malloc\");\n\treturn -1;\n}"),
    ("fopen", "FILE* f = fopen(‹\"chemin\"›, \"r\");\nif (f == NULL) {\n\tperror(\"fopen\");\n\treturn -1;\n}"),
]
_CPP = [
    ("try", "try {\n\t‹›\n} catch (const std::exception& e) {\n\t‹›\n}"),
    ("catch", "catch (const ‹std::exception›& e) {\n\t\n}"), ("throw", "throw ‹std::runtime_error›(\"\");"),
    ("class", "class ‹Nom› {\npublic:\n\tNom();\n};"), ("namespace", "namespace ‹nom› {\n\t\n}"),
    ("template", "template <typename ‹T›>"), ("forrange", "for (auto& ‹x› : conteneur) {\n\t\n}"),
    ("auto", "auto ‹nom› = valeur;"), ("using", "using namespace ‹std›;"),
]
_HTML = [
    ("html5", "!DOCTYPE html>\n<html lang=\"fr\">\n<head>\n\t<meta charset=\"utf-8\">\n\t<title>‹Titre›</title>\n</head>\n<body>\n\t\n</body>\n</html>"),
    ("link-css", "link rel=\"stylesheet\" href=\"‹›\">"), ("script-src", "script src=\"‹›\"></script>"),
    ("ul-li", "ul>\n\t<li>‹›</li>\n</ul>"), ("table-ligne", "table>\n\t<tr>\n\t\t<td>‹›</td>\n\t</tr>\n</table>"),
]
_CSS = [
    ("@media", "@media (max-width: ‹768px›) {\n\t\n}"), ("@keyframes", "@keyframes ‹nom› {\n\tfrom { }\n\tto { }\n}"),
    ("@font-face", "@font-face {\n\tfont-family: ‹nom›;\n\tsrc: url(\"\");\n}"), ("@import", "@import url(\"‹›\");"),
    (":root", ":root {\n\t--‹nom›: valeur;\n}"),
]


def _zones(t):
    """Corps vide ou « pass » → zone à remplir (‹…›) : Tab y saute après la première zone."""
    t = re.sub(r"(\n\t+)pass(?=\n|$)", r"\1‹pass›", t)
    return re.sub(r"(\n\t+)(?=\n)", r"\1‹›", t, count=1) if "‹›" not in t[t.find("\n") + 1:] else t


def _snip(table):
    return [(n, _zones(t), 0, 0, t.split("\n")[0].replace("‹", "").replace("›", "")[:70]) for n, t in table]


def _expand_stops(ins, ind, unit):
    """Développe un modèle : (texte, [(début, longueur)] de chaque zone ‹…›, dans l'ordre)."""
    t = ins.replace("\t", unit).replace("\n", "\n" + ind)
    res, stops, i = "", [], 0
    while True:
        a = t.find("‹", i)
        b = t.find("›", a) if a >= 0 else -1
        if a < 0 or b < 0:
            return res + t[i:], stops
        res += t[i:a]
        stops.append((len(res), b - a - 1))
        res += t[a + 1:b]
        i = b + 1


def _expand(ins, ind, unit):
    """Développe un modèle : tabulations, indentation courante, première zone ‹…› → (texte, curseur, sélection)."""
    t, stops = _expand_stops(ins, ind, unit)
    return (t, stops[0][0], stops[0][1]) if stops else (t, len(t), 0)


def _detecter_unite(txt):
    """Unité d'indentation réellement utilisée dans `txt` (« \t » ou n espaces), None si rien d'indenté."""
    deltas, prev, tabs = Counter(), None, 0
    for ligne in txt.splitlines():
        if not ligne.strip():
            continue
        ind = ligne[:len(ligne) - len(ligne.lstrip(" \t"))]
        tabs += ind.startswith("\t")
        if prev is not None and prev[1].rstrip()[-1:] in (":", "{") and len(ind) > len(prev[0]) and "\t" not in ind:
            deltas[len(ind) - len(prev[0])] += 1
        prev = (ind, ligne)
    if tabs and not deltas:
        return "\t"
    d = [(n, w) for w, n in deltas.items() if 0 < w <= 8]
    return " " * max(d)[1] if d else None


# ── Éléments : (libellé, texte inséré, décalage du curseur, longueur sélectionnée, détail) ──
def _appel(nom, params, detail=""):
    a = ", ".join(p.name if p.kind == "positional" else p.name + "="
                  for p in params
                  if p.required and p.kind in ("positional", "keyword_only") and p.name not in ("self", "cls"))
    return (nom, nom + "(" + a + ")", len(nom) + 1, len(a), detail[:70])


# Noms spéciaux toujours proposés (même sans module importé) : seulement visibles une fois « _ » tapé (voir _montrer)
_DUNDERS_OBJET = sorted({n for n in dir(object) if n.startswith("__")} | {"__dict__", "__module__", "__weakref__", "__annotations__",
                         "__name__", "__qualname__", "__mro__", "__bases__", "__slots__"})
_DUNDERS_MODULE = ("__name__", "__doc__", "__file__", "__package__", "__spec__", "__loader__", "__builtins__", "__all__",
                   "__path__", "__import__", "__debug__", "__annotations__", "__dict__")


def _item_op(o):
    if o.extra.get("_is_module_node"):
        return (o.symbol, o.symbol, len(o.symbol), 0, "")
    if o.extra.get("_is_attribute"):                          # __doc__, __name__… : une valeur, jamais de « () »
        return (o.symbol, o.symbol, len(o.symbol), 0, (o.documentation or "").split("\n")[0][:70])
    return _appel(o.symbol, o.parameters, o.signature)


def _simple(nom, detail=""):
    return (nom, nom, len(nom), 0, detail)


# ── Noms déjà écrits : définitions, mots du fichier, fichiers du projet ──
_MOTS_CLES = set(keyword.kwlist) | {
    "function", "const", "let", "var", "new", "this", "typeof", "void", "int", "char", "long", "short", "float",
    "double", "struct", "enum", "union", "static", "extern", "unsigned", "signed", "include", "define", "return",
    "else", "true", "false", "null", "undefined", "self", "cls", "sizeof", "typedef", "namespace", "template",
    "public", "private", "const", "auto", "bool", "export", "import", "default", "switch", "case", "while"}
_DEFS = {
    "python": [(r"^[ \t]*(?:async[ \t]+)?def[ \t]+(\w+)[ \t]*\(([^)]*)\)", "f"), (r"^[ \t]*class[ \t]+(\w+)", "c"),
               (r"^[ \t]*([A-Za-z_]\w*)[ \t]*(?::[^=\n]+)?=(?!=)", "v")],
    "javascript": [(r"\bfunction\s*\*?\s*(\w+)\s*\(([^)]*)\)", "f"),
                   (r"\b(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s*)?\(([^)]*)\)\s*=>", "f"),
                   (r"\bclass\s+(\w+)", "c"), (r"\b(?:const|let|var)\s+(\w+)", "v")],
    "c": [(r"^[ \t]*(?!return\b|else\b|goto\b|case\b|delete\b|new\b|throw\b)(?:(?:static|inline|extern|virtual)[ \t]+)*"
           r"[A-Za-z_][\w \t\*&:<>,]*?[ \t\*&]+(\w+)[ \t]*\(([^)]*)\)\s*(?:const\s*)?[{;]", "f"),
          (r"\b(?:struct|enum|union|class|namespace)\s+(\w+)", "c"), (r"#\s*define\s+(\w+)", "m"),
          (r"\}\s*(\w+)\s*;", "t"), (r"\btypedef\b[^;{]*?\b(\w+)\s*;", "t"),
          (r"^[ \t]*(?:const\s+|static\s+|extern\s+|unsigned\s+)*(?:int|long|short|char|float|double|bool|size_t|auto|\w+_t)[ \t]*[\*&]*[ \t]*(\w+)[ \t]*(?:=|;|\[)", "v")],
}
_DEFS["cpp"] = _DEFS["c"]
_IGN = {".git", "__pycache__", "node_modules", ".venv", "venv", "env", ".mypy_cache", "dist", "build", ".idea", ".tox"}
_CHEMIN_AVANT = re.compile(r"(?:open|Path|join|read_\w+|write_\w+|src|href|action|poster|from|require|fetch|import|fopen"
                           r"|\w*(?:file|path|dir|url)\w*)\s*[(=:]?\s*$", re.I)


def _params(lg, brut):
    """Noms des paramètres obligatoires d'une liste écrite dans le code (sans défaut, sans self/cls)."""
    noms = []
    for p in brut.split(","):
        if "=" in p or p.strip().startswith(("*", "...")):
            continue
        ids = re.findall(r"[A-Za-z_$][\w$]*", p.split(":")[0] if lg == "python" else p)
        n = (ids[-1] if lg in ("c", "cpp") else ids[0]) if ids else ""
        if n and n not in ("self", "cls", "void"):
            noms.append(n)
    return noms


def _definitions(lg, texte, haut=False):
    """Fonctions, classes, variables, macros, types écrits dans `texte` (haut=True : niveau du module seulement)."""
    if haut and lg == "python":
        texte = "\n".join(l for l in texte.splitlines() if l[:1] not in (" ", "\t"))
    items, vus = [], set()
    for rx, kind in _DEFS.get(lg, []):
        for m in re.finditer(rx, texte, re.M):
            nom = m.group(1)
            if nom in vus or nom in _MOTS_CLES:
                continue
            vus.add(nom)
            if kind == "f":
                a = ", ".join(_params(lg, m.group(2)))
                items.append((nom, f"{nom}({a})", len(nom) + 1, len(a), f"{nom}({m.group(2).strip()})"[:70]))
            else:
                items.append(_simple(nom, "#define" if kind == "m" else ""))
    if lg in ("c", "cpp"):                                    # constantes d'enum
        for m in re.finditer(r"\benum\b[^{;]*\{([^}]*)\}", texte):
            items += [_simple(n) for n in re.findall(r"(\w+)\s*(?:=[^,}]*)?(?:,|$)", m.group(1)) if n not in vus]
    return items


def _mots(texte, pre, exclus):
    """Mots du fichier (comme VS Code), les plus fréquents d'abord."""
    c = Counter(re.findall(r"[A-Za-z_]\w{2,}", texte))
    return [_simple(w) for w, _n in c.most_common(400) if w not in exclus and w not in _MOTS_CLES and w != pre]


def _apres_point(texte, nom, sep=r"\."):
    """Membres vus dans le fichier après `nom.` (ou `nom->`)."""
    vus = dict.fromkeys(m.group(1) for m in re.finditer(r"(?<![\w.])" + re.escape(nom) + sep + r"(\w+)", texte))
    return [_simple(n) for n in vus]


def _methodes(texte, js=False):
    """Méthodes de classe écrites dans le fichier (`def f(self, …)` ou `nom(…) {` en JS), pour `self.` / `this.`."""
    rx = (r"^[ \t]+(?:async\s+)?(\w+)\s*\(([^)]*)\)\s*\{" if js else r"def[ \t]+(\w+)[ \t]*\([ \t]*self[ \t]*,?([^)]*)\)")
    r = []
    for m in re.finditer(rx, texte, re.M):
        if m.group(1) not in _MOTS_CLES and m.group(1) not in ("if", "for", "catch", "constructor"):
            r.append(_appel(m.group(1), [type("P", (), {"name": n, "kind": "positional", "required": True})
                                         for n in _params("javascript" if js else "python", m.group(2))],
                            m.group(1) + "(" + m.group(2).strip() + ")"))
    return r


def _fichiers(racine):
    """Chemins relatifs des fichiers du projet (parcours borné, remis à jour toutes les 20 s)."""
    ent = _CACHE.get("f:" + racine)
    if ent and time.time() - ent[0] < 20:
        return ent[1]
    r = []
    for d, dirs, fs in os.walk(racine):
        dirs[:] = [x for x in dirs if x not in _IGN and not x.startswith(".")]
        r += [os.path.relpath(os.path.join(d, x), racine) + "/" for x in dirs]
        r += [os.path.relpath(os.path.join(d, f), racine) for f in fs]
        if len(r) > 6000:
            break
    _CACHE["f:" + racine] = (time.time(), r)
    return r


def _propose_chemins(contenu, racine):
    """Fichiers et dossiers du projet pour le contenu d'une chaîne (`src/ut` → `utils.py`)."""
    if not racine:
        return None
    base = Path(racine)
    dossier, _, pre = contenu.rpartition("/")
    if "/" in contenu or contenu.startswith("."):
        d = Path("/") if contenu.startswith("/") and not dossier else (
            Path(dossier) if dossier.startswith("/") else base / dossier)
        items = []
        try:
            for e in sorted(d.iterdir()):
                if e.name not in _IGN:
                    items.append((e.name + "/", e.name + "/", len(e.name) + 1, 0, "") if e.is_dir() else _simple(e.name))
        except OSError:
            return None
        return pre, items
    return contenu, [(os.path.basename(f.rstrip("/")) + ("/" if f.endswith("/") else ""), f, len(f), 0, f)
                     for f in _fichiers(racine)]


def _chaine(zone, lg):
    """('chaine', contenu, texte avant le guillemet) si un guillemet est ouvert ; ('commentaire', …) ; sinon (None, …)."""
    q, deb, i = None, 0, 0
    while i < len(zone):
        c = zone[i]
        if q:
            if c == "\\":
                i += 1
            elif c == q:
                q = None
        elif c in "\"'`":
            q, deb = c, i
        elif (lg == "python" and c == "#") or (lg in ("javascript", "c", "cpp") and zone.startswith("//", i)):
            return "commentaire", "", ""
        i += 1
    return ("chaine", zone[deb + 1:], zone[:deb]) if q else (None, "", "")


# ── Projet : modules Python locaux ───────────────────────────────────────
def _modules_projet(racine, parent=""):
    """Modules `.py` et paquets du projet (à la racine, ou dans `parent` = a.b → a/b)."""
    d = Path(racine) / parent.replace(".", "/")
    r = []
    try:
        for e in sorted(d.iterdir()):
            if e.name in _IGN or e.name.startswith("."):
                continue
            if e.is_dir() and ((e / "__init__.py").exists() or any(e.glob("*.py"))):
                r.append(_simple(e.name))
            elif e.suffix == ".py" and e.stem != "__init__":
                r.append(_simple(e.stem))
    except OSError:
        signaler_erreur()
    return r


def _membres_projet(racine, chemin):
    """Membres d'un module du projet (`app.models`), ou None si ce n'est pas un module du projet."""
    p = Path(racine) / chemin.replace(".", "/")
    fichier = p.with_suffix(".py") if p.with_suffix(".py").is_file() else (p / "__init__.py")
    if not fichier.is_file() and not p.is_dir():
        return None
    r = []
    if fichier.is_file():
        try:
            r += _definitions("python", fichier.read_text(encoding="utf-8", errors="replace"), haut=True)
        except OSError:
            signaler_erreur()
    return r + (_modules_projet(racine, chemin) if p.is_dir() else [])


# ── Python ───────────────────────────────────────────────────────────────
def _imports(texte):
    """alias → chemin dotté, lus dans les `import` / `from … import` du fichier."""
    m = {}
    for l in texte.splitlines():
        a = re.match(r"\s*import\s+([^#]+)", l)
        for part in (a.group(1).split(",") if a else []):
            n, _, al = part.strip().partition(" as ")
            if n.strip():
                m[al.strip() or n.strip().split(".")[0]] = n.strip() if al else n.strip().split(".")[0]
        b = re.match(r"\s*from\s+([\w.]+)\s+import\s+([^#(]+)", l)
        for part in (b.group(2).split(",") if b else []):
            n, _, al = part.strip().partition(" as ")
            if n.strip() and n.strip() != "*":
                m[al.strip() or n.strip()] = b.group(1) + "." + n.strip()
    return m


def _membres_py(chemin, racine=""):
    if racine:                                  # un module du projet prime sur un module installé de même nom
        r = _membres_projet(racine, chemin)
        if r is not None:
            return r
    if chemin in _CACHE:
        return _CACHE[chemin]
    from . import python_environment_analyzer as pyenv
    from .callable_operation import inspect_python_class, inspect_python_module
    ops = inspect_python_module(chemin)
    subs = pyenv.list_submodules(chemin, private=True)       # _sous-modules privés aussi (visibles une fois « _ » tapé)
    if not ops and not subs and "." in chemin:
        mod, cls = chemin.rsplit(".", 1)
        ops = inspect_python_class(mod, cls)
    mod = sys.modules.get(chemin)       # sous-modules déjà chargés (ex. os.path), sans réimporter
    attrs = [n for n, v in vars(mod).items() if inspect.ismodule(v) and not (n.startswith("__") and n.endswith("__"))] if mod else []
    r = [_item_op(o) for o in ops] + [_simple(s.name.rsplit(".", 1)[-1]) for s in subs] + [_simple(n) for n in attrs]
    _CACHE[chemin] = r
    _CACHE["ops:" + chemin] = {o.symbol: o for o in ops}
    return r


def _racines_py(racine=""):
    return (_modules_projet(racine) if racine else []) + _racines_installees()


def _racines_installees():
    def calculer():
        from . import python_environment_analyzer as pyenv
        noms = set(pyenv.list_stdlib_module_names(private=True))
        for p in pyenv.list_pip_packages():
            noms.update(n for n in (p.top_level_modules or [p.distribution_name]) if n)
        return [_simple(n) for n in sorted(noms) if not n.startswith("__")]   # _modules privés inclus (_thread, _io…)
    return cache_modules.liste("racines", calculer)


def _liste_import(genre, chemin, racine=""):
    """Propositions après `import x.` (genre "import") ou `from x import` ("from"), relues du cache disque.
    Les modules du projet changent pendant qu'on écrit : ils sont toujours relus en direct."""
    if racine and _membres_projet(racine, chemin) is not None:
        items = _membres_py(chemin, racine)
        return [i for i in items if "(" not in i[1]] if genre == "import" else [_simple(i[0], i[4]) for i in items]

    def calculer():
        _CACHE.pop(chemin, None)
        items = _membres_py(chemin)
        return [i for i in items if "(" not in i[1]] if genre == "import" else [_simple(i[0], i[4]) for i in items]
    return cache_modules.liste(genre + ":" + chemin, calculer)


# ── Préchauffage du cache (même matière que l'explorateur de dépendances) ──────────────────────────────
# L'explorateur liste les modules installés (stdlib + pip + bibliothèques GNOME) et importe ceux qu'on ouvre ; l'autocomplétion, elle,
# importait à la première frappe — trop lent, la proposition arrivait après coup ou jamais. Ici le même travail est fait UNE fois,
# en arrière-plan, dès qu'un éditeur est branché : rien n'est bloqué, et rien du fonctionnement existant ne change (mêmes fonctions,
# même _CACHE). Borné : seuls les modules RÉELLEMENT utilisés sont importés, pas tout site-packages.
_PRECHAUFFE: set = set()
_PRECHAUFFE_VERROU = threading.Lock()
_PRECHAUFFE_SAUF = {"antigravity", "this", "tkinter", "turtle", "turtledemo", "idlelib", "__main__", "pydoc_data", "lib2to3", "test", "tests"}
_PRECHAUFFE_MAX_S = 90          # durée maximale du préchauffage d'une racine
_PRECHAUFFE_MAX_FICHIERS = 400  # fichiers .py du projet lus pour trouver leurs imports


def _imports_du_projet(racine):
    """Modules racine importés (`import x`, `from x import …`) par les .py du projet — même règle que l'explorateur (relatifs ignorés)."""
    noms = set()
    n = 0
    for d, dirs, fs in os.walk(racine):
        dirs[:] = [x for x in dirs if x not in _IGN and not x.startswith(".")]
        for f in fs:
            if not f.endswith(".py"):
                continue
            n += 1
            if n > _PRECHAUFFE_MAX_FICHIERS:
                return noms
            try:
                arbre = ast.parse(Path(d, f).read_text(encoding="utf-8", errors="replace"))
            except (SyntaxError, ValueError, OSError):
                continue
            for nd in ast.walk(arbre):
                if isinstance(nd, ast.Import):
                    noms.update(a.name for a in nd.names)
                elif isinstance(nd, ast.ImportFrom) and not nd.level and nd.module:
                    noms.add(nd.module)
    return noms


def prechauffer(racine=""):
    """Remplit _CACHE à l'avance (appelé dans un thread) : racines installées, bibliothèques GNOME, puis les membres des modules du
    projet (leurs imports) et des modules déjà chargés dans le processus. Chaque étape est isolée : une erreur n'arrête pas la suite."""
    debut = time.time()
    try:
        _racines_installees()
    except Exception:
        signaler_erreur()
    try:
        from . import gjs_support
        gjs_support.noms()
    except Exception:
        journaliser_erreur()
    try:
        connus = {i[0] for i in _racines_installees()}
        voulus = []
        if racine and os.path.isdir(racine):
            voulus += sorted(_imports_du_projet(racine))
        voulus += sorted(n for n in list(sys.modules) if "." not in n and not n.startswith("_"))   # déjà importés : aucun effet de bord
        vus = set()
        for chemin in voulus:
            if time.time() - debut > _PRECHAUFFE_MAX_S:
                break
            tete = chemin.split(".")[0]
            if chemin in vus or chemin in _CACHE or tete in _PRECHAUFFE_SAUF or (connus and tete not in connus):
                continue
            vus.add(chemin)
            try:
                _membres_py(chemin)
            except Exception:
                continue
            time.sleep(0.01)    # cède la main à l'interface
    except Exception:
        signaler_erreur()


def demarrer_prechauffage(racine=""):
    """Lance prechauffer() une seule fois par racine (thread daemon). Désactivable : réglage autocomplete_preload (page de configuration / .env)."""
    try:
        from .config import DEFAULT_CONFIG
        if not DEFAULT_CONFIG.get("autocomplete_preload", True):
            return
    except Exception:
        journaliser_erreur()
    racine = str(racine or "")
    with _PRECHAUFFE_VERROU:
        if racine in _PRECHAUFFE:
            return
        _PRECHAUFFE.add(racine)
    threading.Thread(target=prechauffer, args=(racine,), daemon=True, name="autocomplete-prechauffage").start()


def _chemin_py(chemin, imps):
    premier, *reste = chemin.split(".")
    base = imps.get(premier)
    return ".".join([base] + reste) if base else None


# ── Arguments d'un appel en cours (Python) ───────────────────────────────
def _scan_appel(code, lg="python"):
    """Appel ouvert à la fin de `code` (parenthèses imbriquées, chaînes et commentaires ignorés) :
    (appelé, [arguments déjà terminés], argument en cours, texte avant l'appelé) ou None."""
    pile, i, n = [], 0, len(code)
    py = lg == "python"
    quotes = "\"'" if lg != "javascript" else "\"'`"
    while i < n:
        c = code[i]
        if (py and c == "#") or (not py and code.startswith("//", i)):
            j = code.find("\n", i)
            if j < 0:
                return None
            i = j
            continue
        if not py and code.startswith("/*", i):
            j = code.find("*/", i + 2)
            if j < 0:
                return None
            i = j + 2
            continue
        if c in quotes:
            tri = code[i:i + 3] if py and code[i:i + 3] in ('"""', "\'\'\'") else c
            j = i + len(tri)
            while j < n and not code.startswith(tri, j):
                j += 2 if code[j] == "\\" else 1
            if j >= n:
                return None                      # curseur dans une chaîne
            i = j + len(tri)
            continue
        if c in "([{":
            pile.append([c, i, []])
        elif c in ")]}":
            if pile:
                pile.pop()
        elif c == "," and pile:
            pile[-1][2].append(i)
        i += 1
    if not pile or pile[-1][0] != "(":
        return None
    _c, pos, virgules = pile[-1]
    ident = r"[A-Za-z_]\w*" if py else r"[A-Za-z_$][\w$]*"
    sep = r"\s*\.\s*" if py else r"\s*(?:\?\.|\.|->|::)\s*"
    m = re.search(r"(" + ident + r"(?:" + sep + ident + r")*)\s*$", code[:pos])
    if not m or m.group(1) in keyword.kwlist or m.group(1) in _MOTS_APPEL:
        return None
    coupes = [pos] + virgules + [n]
    args = [code[coupes[k] + 1:coupes[k + 1]] for k in range(len(coupes) - 1)]
    nom = re.sub(r"\s+", "", m.group(1))
    if not py:
        nom = re.sub(r"\?\.|->|::", ".", nom)
    return nom, args[:-1], args[-1], code[:m.start()]


_MOTS_APPEL = {"if", "for", "while", "switch", "catch", "return", "sizeof", "typeof", "function", "else", "do",
               "case", "throw", "delete", "new", "await", "yield", "in", "of", "void", "alignof", "decltype"}


def _decouper(brut, ang=False):
    """Découpe une liste de paramètres sur les virgules de premier niveau."""
    morceaux, prof, cur, q = [], 0, [], ""
    for c in brut:
        if q:
            cur.append(c)
            q = "" if c == q else q
            continue
        if c in "\"'":
            q = c
        elif c in "([{" or (ang and c == "<"):
            prof += 1
        elif c in ")]}" or (ang and c == ">"):
            prof -= 1
        elif c == "," and prof == 0:
            morceaux.append("".join(cur))
            cur = []
            continue
        cur.append(c)
    morceaux.append("".join(cur))
    return morceaux


def _params_def(brut):
    """[(nom, annotation, défaut, mode)] ; mode : po (positionnel seul), pos, kw (par mot-clé seul)."""
    res, kw = [], False
    for p in _decouper(brut):
        p = p.strip()
        if not p:
            continue
        if p == "/":
            res = [(a, b, c, "po") for a, b, c, _m in res]
            continue
        if p.startswith("**"):
            continue
        if p.startswith("*"):
            kw = True
            continue
        m = re.match(r"([A-Za-z_]\w*)\s*(?::\s*([^=]+?))?\s*(?:=\s*(.+))?$", p, re.S)
        if m and m.group(1) not in ("self", "cls"):
            res.append((m.group(1), re.sub(r"\s+", " ", m.group(2) or ""), re.sub(r"\s+", " ", m.group(3) or ""),
                        "kw" if kw else "pos"))
    return res


def _bloc_parentheses(texte, debut):
    """Contenu entre la parenthèse ouverte avant `debut` et sa fermante, ou None si elle n'est pas fermée."""
    prof, q = 1, ""
    for j in range(debut, min(len(texte), debut + 3000)):
        c = texte[j]
        if q:
            q = "" if c == q else q
        elif c in "\"'`":
            q = c
        elif c in "([{":
            prof += 1
        elif c in ")]}":
            prof -= 1
            if prof == 0:
                return texte[debut:j]
    return None


def _sig_fichier(texte, appele):
    """Paramètres d'une fonction, méthode ou classe (`__init__`) écrite dans le fichier."""
    nom, pointe = appele.rsplit(".", 1)[-1], "." in appele
    trouve = None
    for m in re.finditer(r"^[ \t]*(?:async[ \t]+)?def[ \t]+" + re.escape(nom) + r"[ \t]*\(", texte, re.M):
        brut = _bloc_parentheses(texte, m.end())
        if brut is None:
            continue
        methode = re.match(r"\s*(?:self|cls)\b", brut) is not None
        if trouve is None or (pointe and methode):
            trouve = _params_def(brut)
        if methode == pointe:
            break
    if trouve is not None:
        return trouve
    for m in re.finditer(r"^[ \t]*class[ \t]+" + re.escape(nom) + r"\b[^\n]*:", texte, re.M):
        fin = re.search(r"^(?:class|def)\b", texte[m.end():], re.M)
        zone = texte[m.end():m.end() + fin.start()] if fin else texte[m.end():]
        i = re.search(r"def[ \t]+__init__[ \t]*\(", zone)
        if i:
            brut = _bloc_parentheses(zone, i.end())
            if brut is not None:
                return _params_def(brut)
    return None


def _sig_inspect(obj):
    try:
        sig = inspect.signature(obj)
    except (TypeError, ValueError):
        return None
    modes = {inspect.Parameter.POSITIONAL_ONLY: "po", inspect.Parameter.POSITIONAL_OR_KEYWORD: "pos",
             inspect.Parameter.KEYWORD_ONLY: "kw"}
    res = []
    for p in sig.parameters.values():
        if p.kind in modes and p.name not in ("self", "cls"):
            an = "" if p.annotation is inspect.Parameter.empty else inspect.formatannotation(p.annotation)
            df = "" if p.default is inspect.Parameter.empty else repr(p.default)
            res.append((p.name, an[:30], df[:30], modes[p.kind]))
    return res


def _sig_importee(appele, imps, racine):
    full = _chemin_py(appele, imps)
    if not full:
        return None
    if "." in full:
        mod, _, nom = full.rpartition(".")
        try:
            _membres_py(mod, racine)
        except Exception:
            signaler_erreur()
        op = _CACHE.get("ops:" + mod, {}).get(nom)
        if op and op.parameters:
            return [(p.name, p.annotation or "", p.default or "", "kw" if p.kind == "keyword_only" else "pos")
                    for p in op.parameters if p.kind in ("positional", "keyword_only") and p.name not in ("self", "cls")]
    parts = full.split(".")
    for k in range(len(parts), 0, -1):          # objets déjà chargés : aucun import déclenché ici
        mod = sys.modules.get(".".join(parts[:k]))
        if mod is not None:
            try:
                obj = mod
                for a in parts[k:]:
                    obj = getattr(obj, a)
            except Exception:
                return None
            return _sig_inspect(obj)
    return None


def _items_arguments(appel, texte, imps, racine):
    """Paramètres de la fonction/méthode en cours d'appel, proposés sous la forme `nom=` (le suivant d'abord)."""
    appele, finis, courant = appel[:3]
    if not re.match(r"^\s*\w*$", courant):
        return []                                  # valeur ou expression en cours : pas de nom de paramètre
    base = appele.split(".")[0]
    sig = None
    if base in imps:
        sig = _sig_importee(appele, imps, racine)
    if sig is None:
        sig = _sig_fichier(texte, appele)
    if sig is None and "." not in appele and hasattr(builtins, appele):
        sig = _sig_inspect(getattr(builtins, appele))
    if not sig:
        return []
    deja = {m.group(1) for a in finis for m in [re.match(r"\s*(\w+)\s*=(?!=)", a)] if m}
    par_nom = any(re.match(r"\s*\w+\s*=(?!=)", a) for a in finis)
    cands = [x for x in sig if x[3] != "po"]
    posit = [x for x in sig if x[3] != "kw"]
    nb_pos = next((k for k, a in enumerate(finis) if re.match(r"\s*\w+\s*=(?!=)", a)), len(finis))
    suivant = posit[nb_pos][0] if not par_nom and nb_pos < len(posit) else None
    items = []
    for nom, an, df, mode in cands:
        if nom in deja or (mode != "kw" and posit.index((nom, an, df, mode)) < nb_pos):
            continue
        rang = f"{posit.index((nom, an, df, mode)) + 1}/{len(posit)}" if mode != "kw" else "mot-clé"
        det = " ".join(x for x in (("→ " if nom == suivant else "") + rang, an, ("= " + df) if df else "") if x)
        items.append((nom == suivant, df == "", (nom + "=", nom + "=", len(nom) + 1, 0, det[:70])))
    items.sort(key=lambda t: (not t[0], not t[1]))     # le paramètre attendu, puis les obligatoires
    return [t[2] for t in items]


# ── Arguments d'un appel en cours (JavaScript, C, C++) ───────────────────
_SIG_JS = {
    "setTimeout": "callback, delay", "setInterval": "callback, delay", "addEventListener": "type, listener, options",
    "removeEventListener": "type, listener, options", "querySelector": "selectors", "querySelectorAll": "selectors",
    "getElementById": "id", "createElement": "tagName", "appendChild": "node", "setAttribute": "name, value",
    "fetch": "url, options", "parseInt": "string, radix", "parseFloat": "string", "stringify": "value, replacer, space",
    "parse": "text, reviver", "slice": "start, end", "splice": "start, deleteCount, ...items",
    "map": "callback", "filter": "callback", "reduce": "callback, initialValue", "forEach": "callback",
    "replace": "pattern, replacement", "split": "separator, limit", "indexOf": "searchElement, fromIndex",
    "includes": "searchElement, fromIndex", "join": "separator", "addClass": "name", "then": "onFulfilled, onRejected",
}
_SIG_C = {
    "printf": "const char *format, ...", "scanf": "const char *format, ...", "fprintf": "FILE *stream, const char *format, ...",
    "sprintf": "char *buffer, const char *format, ...", "snprintf": "char *buffer, size_t size, const char *format, ...",
    "malloc": "size_t size", "calloc": "size_t count, size_t size", "realloc": "void *ptr, size_t size",
    "free": "void *ptr", "memcpy": "void *dest, const void *src, size_t n", "memset": "void *s, int c, size_t n",
    "strlen": "const char *s", "strcpy": "char *dest, const char *src", "strncpy": "char *dest, const char *src, size_t n",
    "strcmp": "const char *s1, const char *s2", "strncmp": "const char *s1, const char *s2, size_t n",
    "strcat": "char *dest, const char *src", "strchr": "const char *s, int c", "strstr": "const char *haystack, const char *needle",
    "fopen": "const char *path, const char *mode", "fclose": "FILE *stream", "fgets": "char *s, int size, FILE *stream",
    "fread": "void *ptr, size_t size, size_t count, FILE *stream", "fwrite": "const void *ptr, size_t size, size_t count, FILE *stream",
    "puts": "const char *s", "atoi": "const char *str", "qsort": "void *base, size_t nmemb, size_t size, int (*compar)(const void *, const void *)",
}


def _params_brut(lg, brut):
    """[(nom à insérer ou '', texte du paramètre)] pour JavaScript / C / C++ ; « void » et « … » sont ignorés."""
    res = []
    for p in _decouper(brut, ang=lg in ("c", "cpp")):
        p = re.sub(r"\s+", " ", p).strip()
        if not p or p == "void":
            continue
        if lg == "javascript":
            nom = p.split("=")[0].strip()
            nom = nom.lstrip(".") if nom.startswith("...") else nom
            res.append((nom if re.fullmatch(r"[A-Za-z_$][\w$]*", nom) else "", p))
        else:
            if p == "...":
                continue
            base = p.split("=")[0].strip()
            m = re.search(r"([A-Za-z_]\w*)\s*(?:\[[^\]]*\])*$", base)
            nom = m.group(1) if m and len(re.findall(r"[A-Za-z_]\w*", base)) > 1 or (m and re.search(r"[*&]\s*" + m.group(1) + r"\s*(?:\[[^\]]*\])*$", base)) else ""
            res.append((nom, p))
    return res


def _sig_js(texte, appele, racine):
    nom = appele.rsplit(".", 1)[-1]
    n = re.escape(nom)
    for rx in (r"\bfunction\s*\*?\s*" + n + r"\s*\(", r"\b(?:const|let|var)\s+" + n + r"\s*=\s*(?:async\s*)?\(",
               r"\b(?:const|let|var)\s+" + n + r"\s*=\s*(?:async\s*)?function\s*\*?\s*\(",
               r"(?:^|(?<=[{};]))[ \t]*(?:static\s+)?(?:async\s+)?\*?" + n + r"\s*\("):
        for m in re.finditer(rx, texte, re.M):
            brut = _bloc_parentheses(texte, m.end())
            if brut is not None and (not rx.startswith("(?:^") or re.match(r"\s*\{", texte[m.end() + len(brut) + 1:])):
                return _params_brut("javascript", brut)
    for m in re.finditer(r"\bclass\s+" + n + r"\b[^{]*\{", texte):
        c = re.search(r"\bconstructor\s*\(", texte[m.end():])
        if c:
            brut = _bloc_parentheses(texte, m.end() + c.end())
            if brut is not None:
                return _params_brut("javascript", brut)
    if racine:
        try:
            if "jsig:" + racine not in _CACHE:
                from .callable_operation import from_js_function
                from .widgets.js_module_analyzer import analyze_project
                d = {}
                for fs in analyze_project(Path(racine)):
                    for f in fs.functions:
                        o = from_js_function(f, fs.path)
                        d.setdefault(o.symbol, [(x.name, x.name + (" = " + x.default if x.default else ""))
                                                for x in o.parameters if x.name])
                _CACHE["jsig:" + racine] = d
            if nom in _CACHE["jsig:" + racine]:
                return _CACHE["jsig:" + racine][nom]
        except Exception:
            journaliser_erreur()
    if nom in _SIG_JS:
        return _params_brut("javascript", _SIG_JS[nom])
    return None


def _sig_c(texte, appele, racine, cpp):
    nom = appele.rsplit(".", 1)[-1]
    sources = [texte]
    for h in re.findall(r"#\s*include\s*\"([^\"]+)\"", texte)[:20]:     # en-têtes locaux : prototypes
        for base in ([Path(racine)] if racine else []):
            try:
                f = base / h
                if f.is_file():
                    sources.append(f.read_text(errors="ignore", encoding="utf-8")[:200000])
            except OSError:
                signaler_erreur()
    rx = re.compile(r"^[ \t]*(?!return\b|else\b|new\b|delete\b|throw\b)(?:[A-Za-z_][\w \t\*&:<>,]*?[ \t\*&]+)"
                    + re.escape(nom) + r"[ \t]*\(", re.M)
    for src in sources:
        for m in rx.finditer(src):
            brut = _bloc_parentheses(src, m.end())
            if brut is not None and re.match(r"\s*(?:const\s*)?(?:noexcept\s*)?(?:override\s*)?[{;]", src[m.end() + len(brut) + 1:]):
                return _params_brut("cpp" if cpp else "c", brut)
    if nom in _SIG_C:
        return _params_brut("c", _SIG_C[nom])
    return None


def _items_arguments_ls(lg, appel, texte, racine):
    """Paramètre attendu (puis les suivants) de la fonction en cours d'appel : le nom est inséré et sélectionné."""
    appele, finis, courant, avant_app = appel
    if not re.match(r"^\s*[\w$]*$", courant):
        return []
    if lg == "javascript":
        if re.search(r"\bfunction\s*\*?\s*$", avant_app) or re.search(r"\bclass\s+$", avant_app):
            return []                                         # déclaration, pas un appel
        sig = _sig_js(texte, appele, racine)
    else:
        mot = re.search(r"([A-Za-z_]\w*)\s*[\*&]*\s*$", avant_app)
        if mot and mot.group(1) not in _MOTS_APPEL:
            return []                                         # « int f( » : déclaration
        sig = _sig_c(texte, appele, racine, lg == "cpp")
    if not sig or len(finis) >= len(sig):
        return []
    items = []
    for k, (nom, brut) in enumerate(sig[len(finis):], start=len(finis)):
        if nom:
            det = ("→ " if k == len(finis) else "") + f"{k + 1}/{len(sig)} {brut}"
            items.append((nom, nom, 0, len(nom), det[:70]))
    return items


def _propose_python(avant, texte, racine="", contexte=""):
    m = re.search(r"^\s*from\s+([\w.]+)\s+import\s+(?:[\w\s,]*,\s*)?(\w*)$", avant)
    if m:
        return m.group(2), _liste_import("from", m.group(1), racine)
    m = re.search(r"^\s*(?:import|from)\s+(?:[\w\s,]*,\s*)?([\w.]*)$", avant)
    if m:
        parent, _, pre = m.group(1).rpartition(".")
        return pre, _liste_import("import", parent, racine) if parent else _racines_py(racine)
    imps = _imports(texte)
    m = re.search(r"([A-Za-z_]\w*(?:\.\w+)*)\.(\w*)$", avant)
    if m:
        full = _chemin_py(m.group(1), imps)
        if full:
            return m.group(2), _membres_py(full, racine)
        if m.group(1) == "self":                       # méthodes et attributs écrits dans le fichier
            return m.group(2), _methodes(texte) + _apres_point(texte, "self") + [_simple(n) for n in _DUNDERS_OBJET]
        return m.group(2), _apres_point(texte, m.group(1)) + [_simple(n) for n in _DUNDERS_OBJET]
    pre = (re.search(r"(\w*)$", avant) or [None, ""])[1]
    items = []
    appel = _scan_appel(contexte or avant)                     # paramètres de la fonction en cours
    args = _items_arguments(appel, texte, imps, racine) if appel else []
    if re.match(r"^\s*\w*$", avant):
        items = _snip(_PY) + items
    items += _definitions("python", texte)                       # fonctions, classes, variables du fichier
    items += [_simple(a, c) for a, c in imps.items()]
    for mod in re.findall(r"^\s*from\s+([\w.]+)\s+import\s+\*", texte, re.M):   # from x import *
        items += _membres_py(mod, racine)
    items += [_simple(n) for n in dir(builtins) if not n.startswith("_")]
    items += [_simple(n) for n in _DUNDERS_MODULE]
    items += _mots(texte, pre, {i[0] for i in items})
    return pre, args + items


# ── C / C++ ──────────────────────────────────────────────────────────────
def _C_CPP(cpp):
    """Structures du C, ou du C++ (les siennes remplacent celles du C de même nom : try, catch, throw)."""
    if not cpp:
        return _C
    noms = {n for n, _t in _CPP}
    return [x for x in _C if x[0] not in noms] + _CPP


def _dossiers_include(base, cpp):
    """/usr/include (ou dossier du projet) ; en C++, aussi la bibliothèque standard (<iostream>…)."""
    dirs = [base]
    if cpp and str(base).startswith("/usr/include"):
        dirs += sorted(Path("/usr/include/c++").glob("*"))[-1:]
    return dirs


def _propose_c(avant, texte, racine, cpp=False):
    m = re.search(r"^\s*#\s*include\s*([<\"])([\w./+-]*)$", avant)
    if m:
        dossier, _, pre = m.group(2).rpartition("/")
        base = (Path("/usr/include") if m.group(1) == "<" else Path(racine or "."))
        items, vus = [], set()
        for d in _dossiers_include(base, cpp):
            try:
                for e in sorted((d / dossier).iterdir()):
                    if e.name in vus:
                        continue
                    vus.add(e.name)
                    if e.is_dir():
                        items.append((e.name + "/", e.name + "/", len(e.name) + 1, 0, ""))
                    elif e.suffix in (".h", ".hpp", ".hh", ".hxx", ""):
                        items.append(_simple(e.name))
            except OSError:
                signaler_erreur()
        return pre, items
    mm = re.search(r"([A-Za-z_]\w*)(?:\.|->)(\w*)$", avant)     # membre d'une structure vue dans le fichier
    if mm:
        return mm.group(2), _apres_point(texte, mm.group(1), r"(?:\.|->)")
    m = re.search(r"^\s*(#?\w*)$", avant)
    pre = m.group(1) if m else (re.search(r"(\w*)$", avant) or [None, ""])[1]
    from .callable_operation import from_native_function
    items = _snip(_C_CPP(cpp)) if m else []
    for d, nom in re.findall(r"#\s*include\s*([<\"])([^>\"]+)", texte):
        p = next((b / nom for b in _dossiers_include(Path("/usr/include") if d == "<" else Path(racine or "."), cpp)
                  if (b / nom).is_file()), Path(nom))
        if str(p) not in _CACHE and p.is_file():
            try:
                from .widgets.native_module_analyzer import analyze_native_file
                fonctions = [_item_op(from_native_function(f, p)) for f in analyze_native_file(p).callables]
            except Exception:
                fonctions = []
            _CACHE[str(p)] = fonctions + _definitions("c", p.read_text(encoding="utf-8", errors="replace"))
        items += _CACHE.get(str(p), [])
    items += _definitions("c", texte)                           # noms déclarés dans le fichier
    items += _mots(texte, pre, {i[0] for i in items})
    return pre, items


# ── GJS (extensions GNOME Shell) : bibliothèques GObject d'abord, noms lus par introspection ──
def _alias_gi(texte):
    """{alias: espace de noms} des `import X from 'gi://Ns'`, `const X = imports.gi.Ns` et `const {A, B} = imports.gi`."""
    r = {m.group(1): m.group(2) for m in re.finditer(r"\bimport\s+(\w+)\s+from\s+['\"]gi://(\w+)", texte)}
    r.update({m.group(1): m.group(2) for m in re.finditer(r"\b(?:const|let|var)\s+(\w+)\s*=\s*imports\.gi\.(\w+)", texte)})
    for m in re.finditer(r"\b(?:const|let|var)\s*\{([^}]*)\}\s*=\s*imports\.gi\b", texte):
        r.update({n.strip(): n.strip() for n in m.group(1).split(",") if n.strip()})
    return r


def _appel_gi(nom, doc, ns):
    """Appel avec les paramètres obligatoires lus par introspection ; le détail affiche la signature complète."""
    from . import gjs_support
    pars, _ret = gjs_support.parametres(doc)
    P = type("P", (), {})
    ps = []
    for n, _ty, d in pars:
        p = P(); p.name, p.kind, p.required = n, "positional", d is None
        ps.append(p)
    return _appel(nom, ps, doc.split("\n")[0] if doc else ns)


def _membres_gi(ns, classe=""):
    from . import gjs_support
    m = gjs_support.membres(ns)
    if classe:
        return [_appel_gi(n, d, classe) for n, d in (m.get(classe) or {}).items()]
    return [_simple(n, ns) if not isinstance(v, str) else _appel_gi(n, v, ns) for n, v in m.items()]   # str = fonction, dict = classe, 0 = constante


def _propose_gjs(avant, texte):
    """None si le curseur n'est pas sur du GJS ; sinon (préfixe, éléments) : `import X from 'gi://|'`, `imports.gi.|`,
    `resource:///org/gnome/shell/|`, `import |` (GObject proposé en premier) et les membres de `Ns.` / `Ns.Classe.`."""
    from . import gjs_support
    m = re.search(r"\bfrom\s+['\"]gi://(\w*)$", avant) or re.search(r"\bimports\.gi\.(\w*)$", avant)
    if m:
        return m.group(1), [_simple(n, "gi://") for n in gjs_support.noms()]
    m = re.search(r"\bfrom\s+['\"]resource:///org/gnome/shell/([\w/.]*)$", avant)
    if m:
        return m.group(1), [_simple(x, "GNOME Shell") for x in gjs_support.MODULES_SHELL]
    m = re.search(r"^\s*import\s+(\w*)$", avant)
    if m:
        return m.group(1), [(n, f"{n} from 'gi://{n}';", len(n), 0, "gi://") for n in gjs_support.noms()]
    al = _alias_gi(texte)
    m = re.search(r"(?<![\w.])(\w+)\.(?:(\w+)\.)?(\w*)$", avant)
    if m and m.group(1) in al and (not m.group(2) or m.group(2)[:1].isupper()):
        return m.group(3), _membres_gi(al[m.group(1)], m.group(2) or "")
    return None


def _propose_import_js(avant, racine):
    """Nom de module dans `import … from '|'`, `import('|`, `require('|` : scripts .js/.mjs du projet (`./x.js`) ; si le projet
    est une extension GNOME (metadata.json), aussi `gi://…` et `resource:///org/gnome/shell/…` (listes de gjs_support). None sinon."""
    m = re.search(r"(?:\bfrom|\bimport\s*\(?|\brequire\s*\()\s*['\"]([\w@:/.-]*)$", avant)
    if not racine or not m or m.group(1).startswith((".", "/")):         # chemins `./`, `../` : _propose_chemins s'en charge
        return None
    from . import gjs_support
    items = [(f, "./" + f, len(f) + 2, 0, "projet") for f in _fichiers(racine) if f.endswith((".js", ".mjs"))]
    if gjs_support.uuid_projet(racine):                                  # extension : bibliothèques GNOME et modules du Shell
        items += [_simple("gi://" + n, "gi://") for n in gjs_support.noms()]
        items += [_simple("resource:///org/gnome/shell/" + x, "GNOME Shell") for x in gjs_support.MODULES_SHELL]
    return m.group(1), items


# ── JavaScript / HTML / CSS (catalogues de l'éditeur no-code) ────────────
def _propose_js(avant, texte, racine):
    pre = (re.search(r"(?<![\w.$])([A-Za-z_$][\w$.]*)$", avant) or [None, ""])[1]
    from .widgets import js_catalog
    m = re.search(r"([A-Za-z_$][\w$.]*)\.(\w*)$", avant)
    if m and not any(n.startswith(m.group(1) + ".") for n in js_catalog.CATALOG):
        return m.group(2), (_methodes(texte, True) if m.group(1) == "this" else []) + _apres_point(texte, m.group(1))
    items = (_snip(_JS) if re.match(r"^\s*\w*$", avant) else []) + [(d.name, d.template.rstrip("\n"), len(d.template.rstrip("\n")), 0, d.explain[:70])
             for d in js_catalog.CATALOG.values()]
    if racine:
        if racine not in _CACHE:
            from .callable_operation import from_js_function
            from .widgets.js_module_analyzer import analyze_project
            _CACHE[racine] = [_appel(o.symbol, o.parameters, o.signature)
                              for fs in analyze_project(Path(racine)) for o in (from_js_function(f, fs.path) for f in fs.functions)]
        items += _CACHE[racine]
    items += _definitions("javascript", texte)
    items += _mots(texte, pre, {i[0] for i in items})
    return pre, items


def _propose_html(avant):
    from .widgets import html_catalog as h
    m = re.search(r"<([\w-]*)$", avant)
    if m:
        return m.group(1), _snip(_HTML) + [(t.tag, t.tag + ">" + ("" if t.void else f"</{t.tag}>"), len(t.tag) + 1, 0, t.explain[:70])
                            for t in h.CATALOG.values()]
    m = re.search(r"<([\w-]+)\s[^<>]*?([\w:-]*)$", avant)
    if m and h.get_tag(m.group(1)):
        attrs = list(h.get_tag(m.group(1)).attrs) + [a for a in h.GLOBAL_ATTRS if a[0] != "data-"]
        return m.group(2), [(n, f'{n}="{v}"', len(n) + 2, len(v), "") for n, v in attrs]
    return "", []


def _propose_css(avant):
    from .widgets import css_catalog as c
    m = re.search(r"^\s*([\w-]+)\s*:\s*([\w-]*)$", avant)
    if m and c.get_property(m.group(1)):
        return m.group(2), [(v, v, len(v), 0, "") for v in c.get_property(m.group(1)).presets]
    m = re.search(r"^\s*(@?:?[\w-]*)$", avant)
    if not m:
        return "", []
    r = _snip(_CSS)
    for d in c.CATALOG.values():
        v = d.presets[0] if d.presets else ""
        r.append((d.prop, f"{d.prop}: {v};", len(d.prop) + 2, len(v), d.explain[:70]))
    return m.group(1), r


def filtrer(pre, items):
    """Suggestions à montrer : préfixe saisi, chaque nom une seule fois (structure > définition > import > mot)."""
    p = pre.lower()
    vus, uniques = set(), []
    for i in items:
        if i[0] not in vus and i[0].lower().startswith(p) and not (i[0] == pre and i[1] == i[0]) and (p or not i[0].startswith("_")):
            vus.add(i[0])
            uniques.append(i)
    return uniques[:_MAX]


def propose(lg, avant, texte, racine, contexte=""):
    """(préfixe, éléments) pour le texte avant le curseur — appelé en arrière-plan."""
    zone = avant
    if lg == "html":                                     # les guillemets ne comptent qu'à l'intérieur d'une balise
        t = re.search(r"<[A-Za-z][^<>]*$", avant)
        zone = t.group(0) if t else ""
    if lg == "json":                                     # JSON : aucune suggestion (seul le diagnostic de la ligne validée, via Tree-sitter)
        return "", []
    etat, contenu, avant_q = _chaine(zone, lg)
    if etat == "commentaire":
        return "", []
    if lg == "javascript" and (g := _propose_gjs(avant, texte)) is not None:     # GJS : gi:// et membres GObject d'abord
        return g
    if lg == "javascript" and etat == "chaine" and (g := _propose_import_js(avant, racine)) is not None:   # modules du projet / de l'extension
        return g
    if etat == "chaine" and not (lg in ("c", "cpp") and re.search(r"#\s*include\s*$", avant_q)):
        if "/" in contenu or contenu.startswith(".") or _CHEMIN_AVANT.search(avant_q):
            r = _propose_chemins(contenu, racine)        # nom de fichier du projet
            if r:
                return r
        return "", []                                    # texte d'une chaîne : pas de suggestions de code
    if lg == "css":
        m = re.search(r"url\(\s*([^\"')]*)$", avant)
        if m:
            return _propose_chemins(m.group(1), racine) or ("", [])
    if lg == "python":
        return _propose_python(avant, texte, racine, contexte)
    if lg in ("javascript", "c", "cpp"):
        r = _propose_js(avant, texte, racine) if lg == "javascript" else _propose_c(avant, texte, racine, lg == "cpp")
        if r and not re.search(r"(?:\.|->|::)\w*$", avant) and not re.match(r"^\s*#", avant):
            ap = _scan_appel(contexte or avant, lg)
            if ap:
                try:
                    return r[0], _items_arguments_ls(lg, ap, texte, racine) + list(r[1])
                except Exception:
                    signaler_erreur()
        return r
    if lg == "html":
        return _propose_html(avant)
    return _propose_css(avant)


def indent_apres(lg, avant, apres):
    """True si la ligne qui suit doit descendre d'une tabulation (déclaration ouverte)."""
    s = avant.rstrip()
    if lg == "python":
        mots = s.split(None, 1)
        return s.endswith(":") and bool(mots) and mots[0].rstrip(":") in _PY_DECL
    return s[-1:] in ("{", "(", "[") and apres.strip()[:1] not in ("}", ")", "]")

# ── Erreurs de définition : la ligne validée est contrôlée ; la conséquence dépend du langage (textes i18n « diag_* ») ──
def _diag_appels(lg, ligne, texte, racine, prefixe=""):
    # appels `f(…)` : nom jamais défini (Python), arguments manquants ou en trop (fonction écrite dans le fichier)
    res, c = [], lg in ("c", "cpp")
    for m in re.finditer(r"(?<![\w.$>:])([A-Za-z_$][\w$]*)\s*\(", ligne):
        nom, brut = m.group(1), _bloc_parentheses(ligne, m.end())
        if brut is None or nom in _MOTS_APPEL or re.search(r"\b(?:def|class)\s+$", ligne[:m.start()]):
            continue                                                # mot-clé, déclaration ou parenthèse non fermée
        args = [a for a in _decouper(brut, c) if a.strip() not in ("", "void")]
        n, k = len(args), {x.group(1) for a in args for x in [re.match(r"\s*(\w+)\s*=(?!=)", a)] if x}
        if lg == "python":
            sig = _sig_fichier((prefixe + "\n" + texte) if prefixe else texte, nom)
            if sig is None or any(a.strip()[:1] == "*" for a in args):
                continue
            n, pos = n - len(k), [x[0] for x in sig if x[3] != "kw"]
            manque, cap = [x[0] for x in sig if not x[2] and x[0] not in k and x[0] not in pos[:n]], len(pos)
        else:
            sig = _sig_js(texte, nom, racine) if lg == "javascript" else _sig_c(texte, nom, racine, lg == "cpp")
            if sig is None or nom in (_SIG_JS if lg == "javascript" else _SIG_C):
                continue
            manque, cap = [x[0] or x[1] for x in sig[n:] if "=" not in x[1] and not x[1].startswith("...")], len(sig)
        if manque or (n > cap and lg != "javascript" and not re.search(re.escape(nom) + r"\s*\([^)]*" + (r"\*" if lg == "python" else r"\.\.\."), texte)):
            res.append(tf("autocomplete.py:keys:diag_" + ("manque_" if manque else "trop_") + lg, nom, ", ".join(manque) if manque else cap, n))
    return res


_COMP = (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)
_PORTEE = (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef) + _COMP
_TYPES_C = r"(?:const|let|var|int|long|short|char|float|double|bool|auto|unsigned|size_t|string)"
_TP = tuple(getattr(ast, x) for x in ("TypeVar", "ParamSpec", "TypeVarTuple") if hasattr(ast, x))     # paramètres de type (Python 3.12+)


def _liaisons(arbre):
    # Python, portée réelle : noms liés par portée (module, def, lambda, class, compréhension) + chaîne de portées de chaque nom lu
    lies, lus, pile = {}, [], []

    def lier(nom, portee=None):
        if isinstance(nom, str):
            lies.setdefault(id(portee or pile[-1]), set()).add(nom.split(".")[0])

    def visite(n):
        dehors = []                                         # décorateurs, bases, valeurs par défaut : évalués dans la portée qui contient le def / class
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            lier(n.name)                                    # le nom d'un def / class appartient à la portée qui le contient
            dehors = n.decorator_list + (n.bases + [x.value for x in n.keywords] if isinstance(n, ast.ClassDef) else n.args.defaults + [x for x in n.args.kw_defaults if x])
            for c in dehors:
                visite(c)
        if isinstance(n, _PORTEE):
            pile.append(n)
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            lus.append((n, tuple(pile)))
        elif isinstance(n, ast.Name):
            lier(n.id)
        elif isinstance(n, ast.alias):
            lier(n.asname or n.name)
        elif isinstance(n, ast.arg):
            lier(n.arg)
        elif isinstance(n, (ast.ExceptHandler, ast.MatchAs, ast.MatchStar) + _TP):
            lier(n.name)
        elif isinstance(n, ast.MatchMapping):
            lier(n.rest)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            for x in n.names:
                lier(x)
                lier(x, arbre)
        elif isinstance(n, ast.NamedExpr):                  # `:=` dans une compréhension : lié à la fonction qui la contient
            lier(n.target.id, next(s for s in reversed(pile) if not isinstance(s, _COMP)))
        for c in ast.iter_child_nodes(n):
            if c not in dehors:
                visite(c)
        if isinstance(n, _PORTEE):
            pile.pop()
    visite(arbre)
    return lies, lus


def _declare(nom, chaine, lies):
    # le nom est-il lié dans la chaîne de portées ? une classe n'est visible que de son propre corps (compréhensions comprises)
    ouvert = True
    for s in reversed(chaine):
        if (ouvert or not isinstance(s, ast.ClassDef)) and nom in lies.get(id(s), ()):
            return True
        ouvert = ouvert and isinstance(s, _COMP)
    return False


def _diag_ast(texte, ligne, racine="", prefixe=""):
    # Python : syntaxe, indentation, noms non déclarés (portée réelle ; `import *` lu dans le module), sémantique, algorithmique, calculs impossibles (analyse `ast`)
    # prefixe : code des cellules précédentes d'un notebook (noms déjà importés/définis) ; seule la ligne de la cellule courante est contrôlée
    pre = prefixe.split("\n") if prefixe.strip() else []
    lignes = pre + texte.split("\n")
    ok = {i + 1 for i, l in enumerate(lignes) if i >= len(pre) and l == ligne}
    for _ in range(30):                                     # une ligne fautive ailleurs devient `pass` (puis vide) : la ligne validée reste contrôlée
        try:
            arbre = ast.parse("\n".join(lignes))
            break
        except SyntaxError as e:
            k = e.lineno or 0
            if k in ok | {x + 1 for x in ok}:
                encours = any(x in e.msg for x in ("indented block", "never closed", "unexpected EOF"))     # bloc ou parenthèse en cours de saisie
                return [] if encours else [("indentation" if isinstance(e, IndentationError) else "syntaxe", e.msg)]
            if not 0 < k <= len(lignes) or not lignes[k - 1]:
                return []
            pas = re.match(r"\s*", lignes[k - 1]).group() + "pass"
            lignes[k - 1] = pas if lignes[k - 1] != pas else ""
    else:
        return []
    lies, lus = _liaisons(arbre)
    connus = set(dir(builtins)) | {"__file__", "__class__", "__builtins__"}
    for n in ast.walk(arbre):                               # `from x import *` : noms du module ; module illisible ou relatif : contrôle des noms désactivé
        if isinstance(n, ast.ImportFrom) and any(a.name == "*" for a in n.names):
            try:
                noms = {i[0] for i in _membres_py(n.module, racine)} if n.module and not n.level else set()
            except Exception:
                noms = set()
            connus |= noms or {"*"}
    res = [("nom", n.id) for n, ch in lus if n.lineno in ok and n.id not in connus and "*" not in connus and not _declare(n.id, ch, lies)]
    for n in ast.walk(arbre):
        ici, dedans = getattr(n, "lineno", 0) in ok, any(getattr(n, "lineno", 0) <= k <= getattr(n, "end_lineno", 0) for k in ok)
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if ici and any(isinstance(d, (ast.List, ast.Dict, ast.Set)) for d in n.args.defaults + [d for d in n.args.kw_defaults if d]):
                res.append(("defaut_mutable", n.name))
            if any(isinstance(c, ast.Call) and getattr(c.func, "id", "") == n.name and c.lineno in ok for c in ast.walk(n)) \
                    and not any(isinstance(c, (ast.If, ast.IfExp, ast.Match)) for c in ast.walk(n)):
                res.append(("recursion", n.name))
        elif isinstance(n, ast.While) and dedans:
            corps = [x for b in n.body for x in ast.walk(b)]
            modif = {x.id for x in corps if isinstance(x, ast.Name) and not isinstance(x.ctx, ast.Load)} | {
                m.id for c in corps if isinstance(c, ast.Call) for m in ast.walk(c) if isinstance(m, ast.Name)}
            sortie = any(isinstance(x, (ast.Break, ast.Return, ast.Raise, ast.Yield)) or (isinstance(x, ast.Call) and getattr(x.func, "attr", getattr(x.func, "id", "")) in ("exit", "quit")) for x in corps)
            if not sortie and not any(isinstance(x, ast.Call) for x in ast.walk(n.test)) and not {x.id for x in ast.walk(n.test) if isinstance(x, ast.Name)} & modif:
                res.append(("boucle",))
        elif ici and isinstance(n, ast.Compare) and any(isinstance(o, (ast.Is, ast.IsNot)) for o in n.ops) and any(
                isinstance(c, ast.Constant) and c.value not in (None, True, False, ...) for c in n.comparators):
            res.append(("is_litteral",))
        elif ici and isinstance(n, ast.BinOp):
            a, b = n.left, n.right
            if isinstance(n.op, (ast.Div, ast.FloorDiv, ast.Mod)) and isinstance(b, ast.Constant) and b.value == 0 and not isinstance(b.value, bool):
                res.append(("zero",))
            elif isinstance(n.op, ast.Add) and (lambda t: str in t and t & {int, float})({type(x.value) for x in (a, b) if isinstance(x, ast.Constant)}):
                res.append(("types",))
    return list(dict.fromkeys(res))


def _nettoyer(t):
    # texte sans commentaires ni contenu des chaînes, mêmes numéros de ligne (JavaScript / C / C++)
    return re.sub(r"/\*.*?\*/|//[^\n]*|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'|`[^`]*`",
                  lambda m: ("" if m.group()[:2] in ("/*", "//") else '""') + "\n" * m.group().count("\n"), t, flags=re.S)


def _diag_regex(lg, ligne, texte):
    # REPLI sans Tree-sitter (libtree-sitter ou grammaire absente) : mêmes constats que _diag_ts, ligne par ligne sur le texte nettoyé ; renvoie des tuples
    js, res = lg == "javascript", []
    k = "javascript" if js else "c"
    orig, net = texte.split("\n"), _nettoyer(texte).split("\n")
    tout, prof = "\n".join(net), lambda t: sum((c in "([{") - (c in ")]}") for c in t)
    for i in [i for i, l in enumerate(orig) if l == ligne and i < len(net)]:
        s, avant, reste = net[i].strip(), "\n".join(net[:i]), "\n".join(net[i:])
        suite = net[i + 1].strip() if i + 1 < len(net) else ""
        m = re.match(r"(?:else\s+)?(if|while|for)\s*\(", s)
        g = _bloc_parentheses(s, m.end()) if m else None
        if g is not None:
            haut = g
            for _ in range(5):                              # seule compte la condition elle-même : `while ((c = f()) != 0)` est voulu
                haut = re.sub(r"\([^()]*\)", "", haut)
            if m.group(1) != "for" and re.search(r"(?<![=!<>+\-*/%&|^])=(?![=>])", haut):
                res.append(("affectation", g.strip()))
            if m.group(1) != "while" and re.fullmatch(r"\)\s*;", s[m.end() + len(g):]):
                res.append(("pv",))
        b = re.match(r"\s*(?:while\s*\(\s*(?:1|true)\s*\)|for\s*\(\s*;\s*;\s*\))\s*\{", reste)
        corps = _bloc_parentheses(reste, b.end()) if b else None
        if corps and corps.strip() and not re.search(r"\b(?:break|return|goto|throw|yield|await|abort|longjmp|\w*exit\w*)\b", corps):
            res.append(("boucle",))
        c = re.match(r"(\w+)\s*(?:[-+*/%&|^]?=(?![=>])|\+\+|--)", s)
        if c and re.search(r"\bconst\s+(?:[\w:<>]+[\s&]+)*%s\s*=(?!=)" % c.group(1), avant) \
                and len(re.findall(r"\b%s\b[^;{}()=]*?\b%s\b\s*[=;,)\[]" % (_TYPES_C, c.group(1)), tout)) == 1:
            res.append(("constante",))
        if re.search(r"[\w)\]]\s*[/%]\s*0(?![\w.])", s):
            res.append(("zero",))
        if re.search(r"[\"']", s.replace('""', "")) and not (js and texte.count("`") % 2):
            res.append(("chaine",))
        if not js and re.match(r"(?:return\b.*|break|continue|(?:(?:const|unsigned|static)\s+)*(?:int|long|short|char|float|double|bool|size_t|auto)\b[\s*&]*\w+\s*(?:\[\w*\])?\s*(?:=.*)?)$", s) \
                and s[-1] not in ";{,([+-*/&|=<>?:\\" and s.count("(") == s.count(")") and not re.match(r"[)\],.+\-*/&|=<>?:]", suite):
            res.append(("pv_manquant",))
        if not js and re.search(r"[)\]}]", s) and prof(avant) >= 0 > prof(avant + "\n" + net[i]):
            res.append(("ferme",))
    return res


# noms qui, dans l'arbre, sont un USAGE et non une déclaration (le reste compte comme déclaration : on sur-estime, donc au moindre doute pas de constat)
_USAGES = {"assignment_expression", "augmented_assignment_expression", "update_expression", "binary_expression", "unary_expression", "call_expression",
           "argument_list", "arguments", "member_expression", "field_expression", "subscript_expression", "pointer_expression", "expression_statement",
           "return_statement", "parenthesized_expression", "conditional_expression", "ternary_expression", "comma_expression", "sequence_expression",
           "cast_expression", "sizeof_expression", "initializer_list", "array", "spread_element", "template_substitution", "condition_clause"}


def _ts_nom(d):
    # déclarateur nu d'une déclaration : traverse `x = ...` et `&x`, s'arrête sur un pointeur (`const char *s` : le pointeur lui-même reste modifiable)
    while d is not None and d.type in ("init_declarator", "reference_declarator"):
        d = d.field("declarator") or next(iter(d.kids), None)
    return d


def _ts_const(root, raw, nom, pos):
    # `nom` est-il déclaré const avant `pos`, et une seule fois dans tout le fichier ?
    txt, decl, n_decl, pile = (lambda n: raw[n.start_byte:n.end_byte].decode("utf-8", "replace")), False, 0, [(root, None)]
    while pile:
        n, p = pile.pop()
        t = n.type
        if t in ("identifier", "shorthand_property_identifier_pattern") and txt(n) == nom and p is not None and p.type not in _USAGES:
            v = p.field("value") if p.type in ("init_declarator", "variable_declarator") else None
            n_decl += v is None or v.start_byte != n.start_byte
        elif t == "declaration" and any(k.type == "type_qualifier" and txt(k) in ("const", "constexpr") for k in n.kids):  # C / C++
            decl = decl or n.start_byte < pos and any((d := _ts_nom(k)) is not None and d.type == "identifier" and txt(d) == nom for k in n.kids)
        elif t == "lexical_declaration" and raw[n.start_byte:n.start_byte + 5] == b"const":  # JavaScript
            decl = decl or n.start_byte < pos and any((d := k.field("name")) is not None and d.type == "identifier" and txt(d) == nom
                                                      for k in n.kids if k.type == "variable_declarator")
        pile.extend((k, n) for k in n.kids)
    return decl and n_decl == 1


def _ts_ligne(js, raw, root, i):
    # constats de la ligne `i` (0-indexée) lus dans l'arbre Tree-sitter : seuls les nœuds qui couvrent cette ligne sont parcourus
    txt, res, noms, pile = (lambda n: raw[n.start_byte:n.end_byte].decode("utf-8", "replace")), [], [], [root]
    vide = lambda x: x is None or x.type == "empty_statement"
    while pile:
        n = pile.pop()
        a, b = n.start_point, n.end_point
        if not a.row <= i <= b.row:
            continue
        t = n.type
        pile.extend(n.children)
        if t == "ERROR" and a.row == i:                     # morceau que l'analyseur n'a pas pu lire : fermante orpheline, guillemet jamais refermé
            e = txt(n).strip()
            if e and e[0] in ")]}" and not js:
                res.append(("ferme",))
            elif e and e[0] in "\"'":                       # guillemet de tête dont le nombre, sur la fin de la ligne, est impair (`\"` ignoré)
                q = e[0].encode()
                fin = raw.find(b"\n", n.start_byte)
                if raw[n.start_byte:fin if fin >= 0 else len(raw)].replace(b"\\" + q, b"").count(q) % 2:
                    res.append(("chaine",))
        if not js and t in ("return_statement", "break_statement", "continue_statement", "goto_statement", "do_statement", "type_definition", "declaration"):
            ch = n.children                                 # `;` ajouté (MISSING) par l'analyseur : la ligne fautive est la dernière ligne réelle de l'instruction
            reel = [c for c in ch if not c.is_missing and c.type != "comment"]
            if reel and reel[-1].end_point.row == i and any(c.is_missing and c.type == ";" for c in ch) and not any(c.type == "function_declarator" for c in n.kids):
                res.append(("pv_manquant",))
        if t in ("if_statement", "while_statement") and a.row == i and (c := n.field("condition")) is not None:      # `=` dans la condition
            x = c.field("value") or next(iter(c.kids), None)
            suite = [x] if x is not None and c.type in ("parenthesized_expression", "condition_clause") else []
            while suite:                                    # on ne descend que dans `&&`, `||`, `!` : `((c = f()))` et `f(c = 1)` sont voulus
                y = suite.pop()
                g, d = y.field("left"), y.field("right")
                if y.type == "assignment_expression" and g is not None and d is not None and raw[g.end_byte:d.start_byte].decode("utf-8", "replace").strip() == "=":
                    res.append(("affectation", txt(c).strip()[1:-1].strip()))
                    break
                if y.type in ("binary_expression", "unary_expression"):
                    suite.extend(y.kids)
        if t in ("if_statement", "for_statement", "for_in_statement", "for_range_loop") and a.row == i:             # `;` juste après la condition
            corps = n.field("consequence" if t == "if_statement" else "body")
            if corps is not None and corps.type in ("expression_statement", "empty_statement") and corps.start_point.row == i and txt(corps).strip() == ";":
                res.append(("pv",))
        if t in ("while_statement", "for_statement") and a.row == i and (corps := n.field("body")) is not None and corps.type in ("compound_statement", "statement_block") and corps.kids:
            c = n.field("condition")                        # `while (1)` / `while (true)` / `for (;;)` sans `break`, `return`, `exit`...
            if (t == "while_statement" and c is not None and txt(c).strip("() \t\r\n") in ("1", "true")) or (
                    t == "for_statement" and all(vide(n.field(f)) for f in ("initializer", "condition", "update", "increment"))):
                suite, sort = [corps], False
                while suite and not sort:
                    y = suite.pop()
                    sort = y.type in ("break_statement", "return_statement", "goto_statement", "throw_statement", "yield_expression", "await_expression",
                                      "co_return_statement", "co_yield_statement", "co_await_expression") or (
                        y.type == "identifier" and re.fullmatch(r"abort|longjmp|\w*exit\w*", txt(y)) is not None)
                    suite.extend(y.kids)
                if not sort:
                    res.append(("boucle",))
        if t in ("assignment_expression", "augmented_assignment_expression", "update_expression") and a.row == i:   # candidat « constante réaffectée »
            x = n.field("left") or n.field("argument")
            if x is not None and x.type == "identifier":
                noms.append((txt(x), n.start_byte))
        if t == "binary_expression" and (d := n.field("right")) is not None and (g := n.field("left")) is not None and d.start_point.row == i \
                and raw[g.end_byte:d.start_byte].decode("utf-8", "replace").strip() in ("/", "%") and re.fullmatch(r"0+|0[xX]0+", txt(d)):
            res.append(("zero",))
    return res + [("constante",) for nom, pos in dict.fromkeys(noms) if _ts_const(root, raw, nom, pos)]


def _diag_ts(lg, ligne, texte):
    # JavaScript / C / C++ lus dans l'arbre Tree-sitter (ts_core : libtree-sitter + grammaire, via ctypes) ; None si absents ou si l'API surprend -> repli _diag_regex
    try:
        raw, orig = texte.encode("utf-8"), texte.split("\n")
        with _ts_parse(lg, raw) as root:
            if root is None:
                return None
            return [r for i in range(len(orig)) if orig[i] == ligne for r in _ts_ligne(lg == "javascript", raw, root, i)]
    except Exception:
        return None


def _diag_c_js(lg, ligne, texte):
    # JavaScript / C / C++ : `=` dans une condition, `;` parasite, constante réaffectée, division par 0, boucle sans fin, chaîne non fermée ;
    # en C / C++ aussi `;` oublié et fermante sans ouvrante. Tree-sitter d'abord (_diag_ts), repli sur le texte nettoyé (_diag_regex) s'il est absent.
    res = _diag_ts(lg, ligne, texte)
    if res is None:
        res = _diag_regex(lg, ligne, texte)
    nom, k = "JavaScript" if lg == "javascript" else "C++" if lg == "cpp" else "C", "javascript" if lg == "javascript" else "c"
    return [tf("autocomplete.py:keys:diag_%s_%s" % (r[0], k), nom, *r[1:]) for r in dict.fromkeys(res)]


def _diag_json(ligne, texte):
    # JSON lu dans l'arbre Tree-sitter (libtree-sitter-json) : virgule oubliée entre deux éléments (jeton MISSING) ou syntaxe invalide (nœud ERROR) sur la ligne
    # validée ; [] si Tree-sitter, la grammaire ou le texte ne le permet pas (aucun repli : une erreur supposée serait pire que le silence).
    try:
        raw, orig = texte.encode("utf-8"), texte.split("\n")
        cibles = {i for i, l in enumerate(orig) if l == ligne}
        res = []
        with _ts_parse("json", raw) as root:
            if root is None or not root.has_error:
                return []
            pile = [root]
            while pile:
                n = pile.pop()
                if not n.has_error and not n.is_missing:
                    continue
                ch = n.children
                if n.type == "ERROR" and n.start_point.row in cibles:
                    res.append(("syntaxe",))
                for j, c in enumerate(ch):
                    if c.is_missing and c.type == ",":      # virgule ajoutée par l'analyseur : la ligne fautive est celle de l'élément qui précède
                        reel = [x for x in ch[:j] if not x.is_missing and x.type != "comment"]
                        if reel and reel[-1].end_point.row in cibles:
                            res.append(("virgule",))
                pile.extend(ch)
        return list(dict.fromkeys(res))
    except Exception:
        return []


def diagnostiquer(lg, ligne, texte, racine="", prefixe=""):
    # erreurs probables de la ligne validée (textes traduits, conséquence propre au langage) ; [] si rien de sûr
    s = ligne.strip()
    if lg == "json":
        return [tf("autocomplete.py:keys:diag_%s_json" % r[0]) for r in _diag_json(ligne, texte)] if s else []
    if not s or s.startswith(("/*", "<!--")) or _chaine(ligne, lg)[0] == "commentaire":
        return []
    if lg == "html":
        from .widgets import html_catalog as h
        return [tf("autocomplete.py:keys:diag_balise_html", t) for t in dict.fromkeys(re.findall(r"</?([A-Za-z][\w:.]*)", s)) if "-" not in t and not h.get_tag(t.lower())][:2] if "<svg" not in texte.lower() else []
    if lg == "css":
        from .widgets import css_catalog as c
        m = re.match(r"([a-z][\w-]*)\s*:[^;{}]+;\s*$", s)
        return [tf("autocomplete.py:keys:diag_propriete_css", m.group(1))] if m and not c.get_property(m.group(1)) else []
    res, m = [tf("autocomplete.py:keys:diag_%s_python" % k[0], *k[1:]) for k in (_diag_ast(texte, ligne, racine, prefixe) if lg == "python" else [])] + _diag_appels(lg, ligne, texte, racine, prefixe) + (
        _diag_c_js(lg, ligne, texte) if lg in ("javascript", "c", "cpp") else []), re.match(r"(?:from|import)\s+([A-Za-z]\w*)", s)
    if lg == "python" and m and m.group(1) not in sys.modules and m.group(1) not in {i[0] for i in _racines_py(racine)}:
        res.append(tf("autocomplete.py:keys:diag_module_python", m.group(1)))
    return res


# ── Colle GTK ────────────────────────────────────────────────────────────
_CSS_POP_MODELE = """
popover.gs-ac, popover.gs-ac > contents { background-color: %(fond)s !important; background-image: none !important; border: 1px solid #5b9dd9; border-radius: 6px; padding: 2px; }
popover.gs-ac scrolledwindow, popover.gs-ac viewport, popover.gs-ac list, popover.gs-ac row, popover.gs-ac row box { background-color: %(fond)s !important; background-image: none !important; }
popover.gs-ac row { padding: 2px 8px; min-height: 22px; }
popover.gs-ac row label { color: %(texte)s !important; }
popover.gs-ac row label.dim-label { color: %(discret)s !important; opacity: 1; }
popover.gs-ac row label.gs-diag { color: %(diag)s !important; }
popover.gs-ac row:selected, popover.gs-ac row:selected:hover, popover.gs-ac row:selected:focus,
popover.gs-ac row:selected box { background-color: #2f6fb3 !important; background-image: none !important; }
popover.gs-ac row:selected label, popover.gs-ac row:selected label.dim-label { color: #ffffff !important; }
"""
# Thème sombre : marine ; thème blanc : fond blanc, textes foncés (le CSS global du thème impose le fond en !important : il faut des couleurs explicites pour les deux)
_COULEURS_POP = {False: dict(fond="#1b2a44", texte="#e6edf7", discret="#8fa3c0", diag="#ffb86b"),
                 True: dict(fond="#ffffff", texte="#1b2a44", discret="#4a5d7a", diag="#a14d00")}
_css_ok = []   # [fournisseur CSS, thème clair ?]


def _installer_css():
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gdk, Gtk
        try:
            from .styles_unifie import est_clair
            clair = bool(est_clair())
        except Exception:
            clair = False
        if _css_ok and _css_ok[1] == clair:
            return
        prov = _css_ok[0] if _css_ok else Gtk.CssProvider()   # thème changé en cours de route : on recharge le même fournisseur
        prov.load_from_data((_CSS_POP_MODELE % _COULEURS_POP[clair]).encode("utf-8"))
        if not _css_ok:
            Gtk.StyleContext.add_provider_for_display(
                Gdk.Display.get_default(), prov, Gtk.STYLE_PROVIDER_PRIORITY_USER + 50)
        _css_ok[:] = [prov, clair]
    except Exception:
        journaliser_erreur()


def installer(view, lang=None, ext=None, root_cb=None, prefix_cb=None):
    """Branche l'autocomplétion sur un GtkSource.View — À APPELER AVANT autoclose.installer
    (les deux contrôleurs sont en phase CAPTURE : le premier branché voit Entrée en premier).
    prefix_cb : texte déjà « vu » avant ce tampon (cellules précédentes d'un notebook) ; il alimente imports, variables et définitions des propositions."""
    lg = _lang(lang, ext)
    if lg is None:
        return None
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gdk, GLib, Gtk
    if lg == "python":   # cache chaud dès le premier éditeur Python, sans attendre l'ouverture de l'explorateur de dépendances
        try:
            demarrer_prechauffage(str(root_cb() or "") if root_cb else "")
        except Exception:
            signaler_erreur()

    st = {"id": 0, "frappe": False, "pop": None, "lb": None, "items": [], "pre": "", "stops": [], "snip": None}
    interdits = Gdk.ModifierType.ALT_MASK | Gdk.ModifierType.SUPER_MASK | Gdk.ModifierType.META_MASK

    def _unite():
        if not view.get_insert_spaces_instead_of_tabs():
            return "\t"
        b = view.get_buffer()
        u = _detecter_unite(b.get_text(b.get_start_iter(), b.get_end_iter(), False)[:30000])
        if u:
            return u
        w = view.get_indent_width()
        return " " * (w if 0 < w <= 8 else 4)

    def _fermer():
        st["id"] += 1
        if st["pop"] is not None and st["pop"].get_visible():
            st["pop"].popdown()

    def _ouvert():
        return st["pop"] is not None and st["pop"].get_visible() and bool(st["items"])

    def _selection(delta):
        lb = st["lb"]
        row = lb.get_selected_row()
        i = max(0, min(len(st["items"]) - 1, (row.get_index() if row else -1) + delta))
        nrow = lb.get_row_at_index(i)
        lb.select_row(nrow)
        adj = lb.get_ancestor(Gtk.ScrolledWindow).get_vadjustment()
        adj.set_value(max(0, nrow.get_allocation().y - 3 * nrow.get_allocation().height))

    def _effacer_zones():
        buf = view.get_buffer()
        for m in [m for ab in st["stops"] for m in ab] + list(st["snip"] or ()):
            buf.delete_mark(m)
        st["stops"], st["snip"] = [], None

    def _saut():
        """Tab : sélectionne la zone suivante du modèle inséré (False si le curseur en est sorti)."""
        buf = view.get_buffer()
        cur = buf.get_iter_at_mark(buf.get_insert())
        deb, fin = (buf.get_iter_at_mark(m) for m in st["snip"])
        if cur.compare(deb) < 0 or cur.compare(fin) > 0:
            _effacer_zones()
            return False
        a, z = st["stops"].pop(0)
        ia, iz = buf.get_iter_at_mark(a), buf.get_iter_at_mark(z)
        buf.delete_mark(a)
        buf.delete_mark(z)
        buf.select_range(ia, iz) if iz.compare(ia) > 0 else buf.place_cursor(ia)
        if not st["stops"]:
            _effacer_zones()
        view.scroll_mark_onscreen(buf.get_insert())
        return True

    def _accepter(*_a):
        row = st["lb"].get_selected_row() if st["lb"] else None
        if row is None:
            return
        _lbl, ins, cur, sel, _d = st["items"][row.get_index()]
        buf = view.get_buffer()
        fin = buf.get_iter_at_mark(buf.get_insert())
        ld = fin.copy()
        ld.set_line_offset(0)
        ligne = buf.get_text(ld, fin, False)
        suite = []
        if any(c in ins for c in "‹\n\t"):          # structure : indentation courante + tabulations
            unite = _unite()
            ind = ligne[:len(ligne) - len(ligne.lstrip(" \t"))]
            extra = ""
            if ligne.strip() == st["pre"] and ins.split("\n")[0].split(" ")[0] not in _DEDENT:
                prec = ld.copy()                                  # ligne juste au-dessus : bloc ouvert → on s'y range
                if prec.backward_line():
                    pt = buf.get_text(prec, ld, False).rstrip("\n")
                    pi = pt[:len(pt) - len(pt.lstrip(" \t"))]
                    if pt.strip() and pt.rstrip()[-1:] in ((":",) if lg == "python" else ("{", "(", "[")) \
                            and len(pi + unite) > len(ind):
                        extra, ind = (pi + unite)[len(ind):], pi + unite
            ins, stops = _expand_stops(extra + ins, ind, unite)
            cur, sel = stops[0] if stops else (len(ins), 0)
            suite = stops[1:]
        pos = fin.get_offset() - len(st["pre"])
        _fermer()
        buf.begin_user_action()
        buf.delete(buf.get_iter_at_offset(pos), fin)
        buf.insert(buf.get_iter_at_offset(pos), ins)
        c = buf.get_iter_at_offset(pos + cur)
        if sel:
            buf.select_range(c, buf.get_iter_at_offset(pos + cur + sel))
        else:
            buf.place_cursor(c)
        _effacer_zones()
        if suite:                                                # Tab saute à la zone suivante
            st["snip"] = (buf.create_mark(None, buf.get_iter_at_offset(pos), True),
                          buf.create_mark(None, buf.get_iter_at_offset(pos + len(ins)), False))
            st["stops"] = [(buf.create_mark(None, buf.get_iter_at_offset(pos + d), True),
                            buf.create_mark(None, buf.get_iter_at_offset(pos + d + n), False)) for d, n in suite]
        buf.end_user_action()
        view.grab_focus()
        ic = buf.get_iter_at_mark(buf.get_insert())          # « import » / « #include » : module ou header proposé aussitôt
        lc = ic.copy()
        lc.set_line_offset(0)
        if not sel and (ins.endswith("/") or (lg in ("python", "c", "cpp") and re.search(
                r"^\s*(?:import|from)\s+$|#\s*include\s*[<\"]$", buf.get_text(lc, ic, False)))):
            st["id"] += 1
            GLib.timeout_add(60, _lancer, st["id"], True)

    def _montrer(ident, pre, items, diag=()):
        if ident != st["id"] or not view.get_realized():
            return False
        items = filtrer(pre, items)
        if not items and not diag:
            _fermer()
            return False
        if st["pop"] is None:
            _installer_css()
            pop = Gtk.Popover()
            borner_popover(pop)   # ne dépasse jamais la fenêtre
            pop.add_css_class("gs-ac")
            pop.set_parent(view)
            pop.set_autohide(False)
            pop.set_has_arrow(False)
            pop.set_position(Gtk.PositionType.BOTTOM)
            sw = Gtk.ScrolledWindow()
            sw.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            sw.set_max_content_height(220)
            sw.set_propagate_natural_height(True)
            sw.set_min_content_width(380)
            sw.set_max_content_width(560)
            sw.set_propagate_natural_width(True)
            lb = Gtk.ListBox()
            lb.set_focusable(False)
            lb.connect("row-activated", lambda _l, r: (_l.select_row(r), _accepter()))
            sw.set_child(lb)
            pop.set_child(sw)
            pop.set_focusable(False)
            st["pop"], st["lb"] = pop, lb
            view.connect("unrealize", lambda *_: (pop.unparent(), st.update(pop=None, lb=None)))
        lb = st["lb"]
        while (r := lb.get_row_at_index(0)) is not None:
            lb.remove(r)
        st["items"], st["pre"] = items, pre
        for lbl, _i, _c, _s, det in items:
            box = Gtk.Box(spacing=12)
            a = Gtk.Label(label=lbl.split("\n")[0], xalign=0, ellipsize=3, max_width_chars=32)
            a.add_css_class("monospace")
            box.append(a)
            if det:
                d = Gtk.Label(label=str(det).split("\n")[0], xalign=0, hexpand=True, ellipsize=3,
                              max_width_chars=40)
                d.add_css_class("dim-label")
                box.append(d)
            lb.append(box)
        for d in diag:                                           # erreur détectée : ligne non sélectionnable
            lb.append(Gtk.ListBoxRow(selectable=False, activatable=False, child=Gtk.Label(label=d, xalign=0, wrap=True, max_width_chars=60, css_classes=["gs-diag"])))
        lb.select_row(lb.get_row_at_index(0))
        buf = view.get_buffer()
        r = view.get_iter_location(buf.get_iter_at_mark(buf.get_insert()))
        x, y = view.buffer_to_window_coords(Gtk.TextWindowType.WIDGET, r.x, r.y)
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = x, y, 1, r.height
        st["pop"].set_pointing_to(rect)
        if not st["pop"].get_visible():
            st["pop"].popup()
        return False

    def _lancer(ident, force=False, ligne=None):
        if ident != st["id"] or not view.get_editable():
            return False
        buf = view.get_buffer()
        it = buf.get_iter_at_mark(buf.get_insert())
        ld = it.copy()
        ld.set_line_offset(0)
        avant = buf.get_text(ld, it, False)[-500:]
        dc = it.copy()
        dc.backward_chars(min(it.get_offset(), 3000))
        contexte = buf.get_text(dc, it, False)
        texte = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), False)[:300000]
        try:
            prefixe = (prefix_cb() or "") if prefix_cb else ""
        except Exception:
            prefixe, _ = "", signaler_erreur()
        texte_prop = (prefixe[-200000:] + "\n" + texte) if prefixe else texte   # propositions et diagnostics : tout le fil (les diagnostics ne contrôlent que la ligne de la cellule)
        racine = str(root_cb() or "") if root_cb else ""

        def _travail():
            try:
                pre, items, diag = ("", [], diagnostiquer(lg, ligne, texte, racine, prefixe[-200000:] if lg == "python" else "")) if ligne is not None else (*propose(lg, avant, texte_prop, racine, contexte), [])
            except Exception:
                return
            if force or pre or diag or avant.rstrip()[-1:] in (".", "<", "/", ":", "(", ",", " "):
                GLib.idle_add(_montrer, ident, pre, items, diag)
        threading.Thread(target=_travail, daemon=True).start()
        return False

    def _touche(_c, keyval, _kc, state, *_):
        if not view.get_editable() or state & interdits:
            return False
        ctrl = bool(state & Gdk.ModifierType.CONTROL_MASK)
        if ctrl and keyval == Gdk.KEY_space:
            st["id"] += 1
            _lancer(st["id"], True)
            return True
        if ctrl:
            return False
        if keyval == Gdk.KEY_Tab and st["stops"] and not _ouvert() and _saut():
            return True
        if keyval == Gdk.KEY_Escape and st["stops"]:
            _effacer_zones()
        if _ouvert():
            if keyval in (Gdk.KEY_Down, Gdk.KEY_Up):
                _selection(1 if keyval == Gdk.KEY_Down else -1)
                return True
            if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter, Gdk.KEY_Tab):
                _accepter()
                return True
            if keyval in (Gdk.KEY_Escape, Gdk.KEY_Left, Gdk.KEY_Right, Gdk.KEY_Home, Gdk.KEY_End,
                          Gdk.KEY_Page_Up, Gdk.KEY_Page_Down):
                _fermer()
                return keyval == Gdk.KEY_Escape
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter) and not view.get_buffer().get_has_selection():
            buf = view.get_buffer()
            it = buf.get_iter_at_mark(buf.get_insert())
            ld, lf = it.copy(), it.copy()
            ld.set_line_offset(0)
            if not lf.ends_line():
                lf.forward_to_line_end()
            avant, apres = buf.get_text(ld, it, False), buf.get_text(it, lf, False)
            GLib.timeout_add(80, lambda: _lancer(st["id"], False, avant + apres))      # erreurs de la ligne validée
            if indent_apres(lg, avant, apres):
                unite = _unite()
                ind = avant[:len(avant) - len(avant.lstrip(" \t"))]
                buf.begin_user_action()
                buf.insert(it, "\n" + ind + unite)
                buf.end_user_action()
                view.scroll_mark_onscreen(buf.get_insert())
                return True
            return False
        code = Gdk.keyval_to_unicode(keyval)
        if keyval == Gdk.KEY_BackSpace or (code > 0 and (chr(code).isalnum() or chr(code) in "_.<:/(, ")):
            st["frappe"] = True
        return False

    def _change(buf):
        if not st["frappe"]:
            return
        st["frappe"] = False
        st["id"] += 1
        GLib.timeout_add(120, _lancer, st["id"])

    ctrl = Gtk.EventControllerKey()
    ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    ctrl.connect("key-pressed", _touche)
    view.add_controller(ctrl)
    view.get_buffer().connect("changed", _change)
    view.connect("notify::has-focus", lambda *_: None if view.has_focus() else _fermer())
    return ctrl
