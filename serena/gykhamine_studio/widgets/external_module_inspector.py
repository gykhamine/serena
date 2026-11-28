"""Introspection réelle des modules Python EXTERNES au projet — Gykhamine
Studio.
=======================================================================
Jusqu'ici, le graphe d'ontologie (project_dashboard.py) classait les
imports Python en 4 familles (stdlib / django / locale / tierce) mais ne
faisait AUCUNE introspection au-delà du nom : un module « tiers » (pip)
n'était qu'un nom + un compteur, cliquable dans le schéma de liaison sans
qu'aucune information supplémentaire n'apparaisse ; un module « stdlib »
(builtin) n'était même pas ajouté au graphe (exclu explicitement).

Ce module comble ce manque : à partir d'un simple nom de module (ex.
"requests", "os", "PIL"), il tente une introspection RÉELLE, en LECTURE
SEULE, jamais bloquante (§ mêmes règles défensives que tous les autres
analyseurs du projet — un import qui échoue ou un module qui n'est pas
installé ne doit jamais faire planter le dashboard) :
  - stdlib (builtin) ou paquet tiers installé via pip ?
  - si pip : version installée (via importlib.metadata, plusieurs noms
    de distribution essayés — le nom d'import et le nom du paquet pip
    diffèrent souvent, ex. `PIL` vs paquet `Pillow`)
  - chemin du fichier/paquet sur disque
  - résumé (première ligne de la docstring du module)
  - liste des fonctions et classes PUBLIQUES de premier niveau, avec leur
    signature (inspect.signature) et un résumé d'une ligne — plafonnée
    pour rester lisible sur des modules énormes (ex. `os`, `re`).

Navigation en profondeur (V2) : `inspect_external_module` accepte
n'importe quel chemin pointé — pas seulement un nom de module racine.
"requests" -> "requests.Session" -> (méthodes de Session), autant de
niveaux que la vraie structure Python le permet, jamais une profondeur
devinée ou plafonnée arbitrairement :
  - un chemin qui se résout en MODULE ou PAQUET liste ses fonctions,
    classes ET sous-modules réels (`pkgutil.iter_modules`, pas seulement
    ceux déjà chargés en mémoire) ;
  - un chemin qui se résout en CLASSE liste ses méthodes publiques
    (instance, classmethod, staticmethod, propriétés) ;
  - un chemin qui se résout en fonction/méthode n'a plus d'enfants —
    c'est une feuille, terminus de la navigation.
`ModuleMember.has_children` indique si un membre peut être exploré plus
loin (module/paquet/classe) ou s'il s'agit d'une feuille utilisable
(fonction/méthode) — sert à afficher « Explorer -> » ou « Utiliser ».

Aucune écriture, aucune modification de l'environnement Python : ce
module se contente d'importer (import_module standard, déjà fait à
chaque lancement de Python de toute façon) et de lire des attributs.
"""
from __future__ import annotations

from ..erreurs import signaler_erreur
import ast
import importlib
import importlib.util
import inspect
import pkgutil
import re
import sys
import textwrap
from dataclasses import dataclass, field
from pathlib import Path

from ..async_utils import run_async
from ..i18n import t, tf

try:
    from importlib import metadata as _importlib_metadata
except ImportError:  # pragma: no cover — Python < 3.8, non supporté par l'app
    _importlib_metadata = None

# Plafond de membres listés : 0 = AUCUN plafond. Tout ce que le module/la classe expose
# réellement est listé (un plafond cachait des éléments légitimes, ex. NumPy).
MAX_MEMBERS = 0

# §Correspondance nom d'import -> nom de distribution pip, pour les cas où
# les deux diffèrent (le cas le plus fréquent d'échec de résolution de
# version) — liste indicative, jamais bloquante : si un nom ne s'y trouve
# pas, on retente simplement avec le nom d'import lui-même (et ses variantes
# tiret/underscore) avant d'abandonner proprement.
KNOWN_DIST_NAME_OVERRIDES = {
    "PIL": "Pillow", "cv2": "opencv-python", "yaml": "PyYAML",
    "bs4": "beautifulsoup4", "gi": "PyGObject", "dotenv": "python-dotenv",
    "psycopg2": "psycopg2-binary", "Crypto": "pycryptodome",
    "sklearn": "scikit-learn", "cairo": "pycairo", "usb": "pyusb",
    "serial": "pyserial", "jwt": "PyJWT", "OpenSSL": "pyOpenSSL",
    "docx": "python-docx", "pptx": "python-pptx", "magic": "python-magic",
    "attr": "attrs", "dateutil": "python-dateutil", "git": "GitPython",
    "Xlib": "python-xlib", "gnupg": "python-gnupg", "nmap": "python-nmap",
    "websocket": "websocket-client",
}


@dataclass
class ModuleMember:
    """Un élément (fonction, classe, méthode ou sous-module) exposé par
    l'objet inspecté au chemin `path` fourni à `inspect_external_module`."""
    name: str
    kind: str          # "function" | "class" | "method" | "module"
    signature: str      # "(...)"  — "(?)" si inspect.signature échoue
    summary: str        # première ligne de la docstring, "" si absente
    path: str            # chemin pointé complet depuis la racine, ex. "requests.sessions.Session.get"
    has_children: bool = False   # True = explorable plus loin (module/classe), False = feuille (Utiliser)


@dataclass
class ModuleInspection:
    """Résultat complet de l'introspection d'un chemin pointé (module,
    sous-module, classe ou fonction/méthode)."""
    name: str            # chemin demandé, tel quel
    kind: str = "module"  # "module" | "class" | "function"
    is_stdlib: bool = False
    importable: bool = True
    version: str | None = None          # None si stdlib ou non résolue
    location: str | None = None
    summary: str = ""
    full_doc: str = ""                   # docstring complète — sert au bouton Documenter
    members: list[ModuleMember] = field(default_factory=list)
    truncated: bool = False             # True si members a été plafonné
    error: str | None = None            # message si importable=False


def _dist_name_candidates(import_name: str) -> list[str]:
    """Noms de distribution pip à essayer, dans l'ordre, pour retrouver la
    version installée d'un module importé sous `import_name`."""
    candidates = []
    override = KNOWN_DIST_NAME_OVERRIDES.get(import_name)
    if override:
        candidates.append(override)
    candidates.append(import_name)
    if "_" in import_name:
        candidates.append(import_name.replace("_", "-"))
    if "-" in import_name:
        candidates.append(import_name.replace("-", "_"))
    # dédoublonne en gardant l'ordre
    seen = set()
    out = []
    for c in candidates:
        if c not in seen:
            seen.add(c)
            out.append(c)
    return out


def _resolve_version(import_name: str) -> str | None:
    if _importlib_metadata is None:
        return None
    for candidate in _dist_name_candidates(import_name):
        try:
            return _importlib_metadata.version(candidate)
        except Exception:
            continue
    return None


def _first_doc_line(doc: str | None) -> str:
    if not doc:
        return ""
    stripped = doc.strip()
    return stripped.splitlines()[0].strip() if stripped else ""


def _full_doc(doc: str | None) -> str:
    return (doc or "").strip()


def resolve_dotted_path(path: str):
    """Résout un chemin pointé arbitraire (ex. "requests", "os.path",
    "requests.sessions.Session", "requests.sessions.Session.request") vers
    l'objet Python réel, quelle que soit sa profondeur — jamais une
    profondeur plafonnée arbitrairement, seulement limitée par la vraie
    structure du module.

    Algorithme (§ jamais de devinette, seulement de l'introspection réelle) :
    on essaie d'importer les préfixes du chemin du plus long au plus court
    (les sous-modules réels s'importent directement, ex. "os.path"), puis on
    redescend avec `getattr` pour le reste (les classes/fonctions/méthodes
    ne s'importent pas, elles sont des ATTRIBUTS d'un module ou d'une
    classe déjà importée).

    Retourne (objet, root_module_name, is_stdlib) ou lève une Exception
    explicite (toujours capturée par l'appelant, jamais propagée telle
    quelle à l'UI)."""
    parts = path.split(".")
    imported_module = None
    import_len = 0
    for i in range(len(parts), 0, -1):
        candidate = ".".join(parts[:i])
        try:
            imported_module = importlib.import_module(candidate)
            import_len = i
            break
        except Exception:
            continue
    if imported_module is None:
        raise ImportError(f"Impossible d'importer un préfixe quelconque de « {path} ».")

    obj = imported_module
    for attr in parts[import_len:]:
        obj = getattr(obj, attr)

    root_name = parts[0]
    is_stdlib = root_name in getattr(sys, "stdlib_module_names", ())
    return obj, root_name, is_stdlib


def _list_submodules(module) -> list[str]:
    """Sous-modules RÉELS d'un paquet, via pkgutil — inclut les
    sous-modules non encore chargés en mémoire (contrairement à `vars()`
    qui ne voit que ce qui a déjà été importé quelque part)."""
    if not hasattr(module, "__path__"):
        return []
    try:
        return sorted(
            m.name for m in pkgutil.iter_modules(module.__path__)
            if not m.name.startswith("_")
        )
    except Exception:
        return []


def _inspect_module_like(obj, path: str, root_name: str, is_stdlib: bool) -> ModuleInspection:
    version = None if is_stdlib else _resolve_version(root_name)
    location = getattr(obj, "__file__", None)
    if location is None and hasattr(obj, "__path__"):
        try:
            location = next(iter(obj.__path__), None)
        except Exception:
            location = None
    doc = inspect.getdoc(obj)
    summary = _first_doc_line(doc)

    members: list[ModuleMember] = []
    truncated = False

    # Sous-modules réels du paquet (explorables) — ajoutés en premier pour
    # que la navigation en profondeur soit visible avant la liste (souvent
    # longue) des fonctions/classes de premier niveau.
    for sub_name in _list_submodules(obj):
        if MAX_MEMBERS and len(members) >= MAX_MEMBERS:
            truncated = True
            break
        members.append(ModuleMember(
            name=sub_name, kind="module", signature="", summary="",
            path=f"{path}.{sub_name}", has_children=True,
        ))

    try:
        public_names = sorted(n for n in dir(obj) if not n.startswith("_"))
    except Exception:
        try:
            public_names = sorted(n for n in vars(obj) if not n.startswith("_"))
        except Exception:
            public_names = []

    for member_name in public_names:
        if MAX_MEMBERS and len(members) >= MAX_MEMBERS:
            truncated = True
            break
        try:
            value = getattr(obj, member_name)
        except Exception:
            continue
        if inspect.isclass(value):
            kind, has_children = "class", True
        elif callable(value) and not inspect.ismodule(value):
            # fonctions, builtins, ufuncs, wrappers (numpy._ArrayFunctionDispatcher), partial…
            kind, has_children = "function", False
        else:
            continue
        try:
            signature = str(inspect.signature(value))
        except (ValueError, TypeError):
            signature = "(...)"
        members.append(ModuleMember(
            name=member_name, kind=kind, signature=signature,
            summary=_first_doc_line(inspect.getdoc(value)),
            path=f"{path}.{member_name}", has_children=has_children,
        ))

    return ModuleInspection(
        name=path, kind="module", is_stdlib=is_stdlib, importable=True,
        version=version, location=str(location) if location else None,
        summary=summary, full_doc=_full_doc(doc), members=members, truncated=truncated,
    )


def _inspect_class_like(obj, path: str, root_name: str, is_stdlib: bool) -> ModuleInspection:
    """Liste les méthodes PUBLIQUES d'une classe (instance/class/static
    methods et propriétés) — c'est le niveau juste sous un module dans la
    navigation, et le dernier avant les feuilles (méthodes = Utiliser)."""
    doc = inspect.getdoc(obj)
    summary = _first_doc_line(doc)
    members: list[ModuleMember] = []
    truncated = False

    try:
        public_names = sorted(n for n in dir(obj) if not n.startswith("_"))
    except Exception:
        public_names = []

    for member_name in public_names:
        if MAX_MEMBERS and len(members) >= MAX_MEMBERS:
            truncated = True
            break
        try:
            value = getattr(obj, member_name)
        except Exception:
            continue
        if inspect.isclass(value):
            kind = "class"  # classe imbriquée — encore explorable
        elif isinstance(value, property):
            kind = "method"
        elif callable(value):
            kind = "method"  # méthodes, descripteurs, wrappers, ufuncs…
        else:
            continue
        try:
            signature = "" if isinstance(value, property) else str(inspect.signature(value))
        except (ValueError, TypeError):
            signature = "" if isinstance(value, property) else "(...)"
        members.append(ModuleMember(
            name=member_name, kind=kind, signature=signature,
            summary=_first_doc_line(inspect.getdoc(value)),
            path=f"{path}.{member_name}", has_children=(kind == "class"),
        ))

    return ModuleInspection(
        name=path, kind="class", is_stdlib=is_stdlib, importable=True,
        location=None, summary=summary, full_doc=_full_doc(doc),
        members=members, truncated=truncated,
    )


def inspect_external_module(path: str) -> ModuleInspection:
    """Introspection complète et défensive d'un CHEMIN POINTÉ — module,
    sous-module, classe ou fonction/méthode, à n'importe quelle profondeur.
    Ne lève JAMAIS d'exception : tout échec (chemin introuvable, import qui
    plante, signature illisible sur un membre précis) est capturé et
    reflété dans le résultat plutôt que de remonter à l'appelant."""
    path = (path or "").strip()
    if not path:
        return ModuleInspection(name=path, importable=False, error="Chemin vide.")

    try:
        obj, root_name, is_stdlib = resolve_dotted_path(path)
    except Exception as exc:
        is_stdlib = path.split(".")[0] in getattr(sys, "stdlib_module_names", ())
        return ModuleInspection(
            name=path, is_stdlib=is_stdlib, importable=False,
            error=f"{type(exc).__name__}: {exc}",
        )

    try:
        if inspect.ismodule(obj):
            return _inspect_module_like(obj, path, root_name, is_stdlib)
        if inspect.isclass(obj):
            return _inspect_class_like(obj, path, root_name, is_stdlib)
        # Fonction/méthode : feuille terminale, pas d'enfants à lister —
        # l'appelant utilise directement full_doc + summary pour Utiliser/
        # Documenter, aucune inspection supplémentaire n'est nécessaire.
        doc = inspect.getdoc(obj)
        return ModuleInspection(
            name=path, kind="function", is_stdlib=is_stdlib, importable=True,
            summary=_first_doc_line(doc), full_doc=_full_doc(doc), members=[],
        )
    except Exception as exc:
        return ModuleInspection(
            name=path, is_stdlib=is_stdlib, importable=False,
            error=f"{type(exc).__name__}: {exc}",
        )


def inspect_external_module_async(path: str, on_done=None, on_error=None):
    """Variante asynchrone de `inspect_external_module` — `import_module`
    sur un paquet tiers arbitraire peut exécuter du code de module coûteux
    (ex. un gros paquet ML). Pas encore câblée à un widget GTK aujourd'hui
    (voir python_environment_analyzer.py), fournie par anticipation pour que
    l'intégration future n'appelle jamais ceci sur le thread GTK."""
    return run_async(lambda: inspect_external_module(path), on_done=on_done, on_error=on_error)


# ─────────────────────────────────────────────────────────────────────────
# CODE SOURCE RÉEL d'un membre (fonction / méthode / classe) pour les
# explicateurs IA. Règle de l'utilisateur : l'IA reçoit TOUJOURS la définition
# exacte lue dans le fichier .py où elle vit (dist-packages, /usr/lib,
# /usr/local, /usr/share/..., autres chemins du système) — jamais une
# signature + docstring fabriquées (beaucoup de modules n'ont pas de docstring).
# Ordre : fichier déjà localisé -> fichier du module (find_spec, sys.path,
# racines système) -> symbole réexporté (from x import Symbole) suivi jusqu'à sa
# vraie définition -> inspect.getsource. La docstring n'est que le DERNIER repli,
# pour un objet sans aucun source Python (extension C).
# ─────────────────────────────────────────────────────────────────────────
_SYSTEM_ROOTS = ("/usr/local/lib", "/usr/local/share", "/usr/share", "/usr/lib", "/usr/lib64", "/opt")
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _as_py_source(file) -> "Path | None":
    """Fichier .py lisible correspondant à `file` (.py, .pyc de __pycache__, ou extension compilée .so/.pyd
    dont le .py voisin existe, ex. module déployé par Nuitka) ; None sinon."""
    if not file or str(file) in ("builtin", "stdlib"):
        return None
    f = Path(str(file))
    if f.suffix == ".py":
        return f if f.is_file() else None
    stem = f.name.split(".")[0]
    bases = [f.parent.parent if f.parent.name == "__pycache__" else f.parent]
    for base in bases:
        for cand in (base / f"{stem}.py", base / stem / "__init__.py"):
            if cand.is_file():
                return cand
    return None


def _find_module_file(module: str) -> "Path | None":
    """Fichier .py réel d'un module, sans deviner : find_spec, puis sys.path, puis racines système (profondeur
    bornée à 3 dossiers) — ex. /usr/local/lib/..., /usr/share/<appli>/..."""
    if not module:
        return None
    try:
        spec = importlib.util.find_spec(module)
    except Exception:
        spec = None
    if spec is not None:
        cands = [spec.origin] + [str(Path(d) / "__init__.py") for d in (spec.submodule_search_locations or [])]
        for cand in cands:
            found = _as_py_source(cand)
            if found:
                return found
    rel = module.replace(".", "/")
    bases = [Path(b) for b in sys.path if b] + [Path(r) for r in _SYSTEM_ROOTS]
    for base in bases:
        for cand in (base / f"{rel}.py", base / rel / "__init__.py"):
            try:
                if cand.is_file():
                    return cand
            except OSError:
                continue
    for root in _SYSTEM_ROOTS:
        r = Path(root)
        if not r.is_dir():
            continue
        for depth in range(1, 4):
            pattern = "*/" * depth
            for tail in (f"{rel}.py", f"{rel}/__init__.py"):
                try:
                    hit = next(iter(r.glob(pattern + tail)), None)
                except OSError:
                    hit = None
                if hit:
                    return hit
    return None


def _statements(scope):
    """Instructions d'un corps, y compris celles posées sous if/try/with/for (définitions conditionnelles)."""
    for node in scope:
        yield node
        if isinstance(node, (ast.If, ast.Try, ast.With, ast.For, ast.While)):
            for field_name in ("body", "orelse", "finalbody"):
                yield from _statements(getattr(node, field_name, []) or [])
            for h in getattr(node, "handlers", []) or []:
                yield from _statements(h.body)


def _find_node(tree, symbol: str, parent: str):
    """Nœud AST (def / async def / class / affectation) de `symbol` dans la classe `parent` (chaîne pointée, ""
    = niveau module) ; None si absent."""
    scope = tree.body
    for part in [x for x in parent.split(".") if x]:
        cls = next((n for n in _statements(scope) if isinstance(n, ast.ClassDef) and n.name == part), None)
        if cls is None:
            cls = next((n for n in ast.walk(tree) if isinstance(n, ast.ClassDef) and n.name == part), None)
        if cls is None:
            return None
        scope = cls.body
    for n in _statements(scope):
        if isinstance(n, _DEFS) and n.name == symbol:
            return n
    for n in _statements(scope):
        targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, ast.AnnAssign) else []
        if any(isinstance(x, ast.Name) and x.id == symbol for x in targets):
            return n
    return None


def _node_text(text: str, node) -> str:
    """Texte exact du nœud, décorateurs compris, tel qu'écrit dans le fichier (indentation commune retirée)."""
    start = min([node.lineno] + [d.lineno for d in getattr(node, "decorator_list", [])])
    return textwrap.dedent("\n".join(text.splitlines()[start - 1:node.end_lineno]))


def _source_in_file(file: Path, module: str, symbol: str, parent: str, depth: int = 0) -> str:
    """Définition de `symbol` dans `file` ; si le fichier ne fait que la réexporter (from x import symbole,
    relatif ou absolu), on suit l'import jusqu'au fichier de la vraie définition."""
    try:
        text = file.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(text)
    except Exception:
        return ""
    node = _find_node(tree, symbol, parent)
    if node is not None:
        return _node_text(text, node)
    if depth >= 6 or parent:
        return ""
    pkg = module if file.name == "__init__.py" else module.rpartition(".")[0]
    for imp in (n for n in _statements(tree.body) if isinstance(n, ast.ImportFrom)):
        base = pkg.split(".") if pkg else []
        if imp.level:
            base = base[:len(base) - (imp.level - 1)] if imp.level > 1 else base
            target = ".".join(base + ([imp.module] if imp.module else []))
        else:
            target = imp.module or ""
        for alias in imp.names:
            if alias.name == "*":
                original = symbol
            elif (alias.asname or alias.name) == symbol:
                original = alias.name
            else:
                continue
            sub = _find_module_file(target)
            if sub and sub != file:
                found = _source_in_file(sub, target, original, "", depth + 1)
                if found:
                    return found
    return ""


def get_real_source(module: str, symbol: str, parent: str = "", source_file: str = "") -> str:
    """Définition EXACTE (fonction, méthode ou classe) lue dans le fichier source réel, ou "" si aucun source
    Python n'existe (extension C). Jamais de docstring ni de signature reconstruite."""
    tried = set()
    files = []
    known = _as_py_source(source_file)
    if known:
        files.append((known, module))
    mod_file = _find_module_file(module)
    if mod_file and mod_file != known:
        files.append((mod_file, module))
    for f, mod_name in files:
        if f in tried:
            continue
        tried.add(f)
        found = _source_in_file(f, mod_name, symbol, parent)
        if found:
            return found
    # Dernier recours Python : l'introspection ne sert qu'à LOCALISER le code (getsource), jamais à lire la docstring.
    try:
        obj, _, _ = resolve_dotted_path(".".join(x for x in (module, parent, symbol) if x))
        return inspect.getsource(inspect.unwrap(obj))
    except Exception:
        return ""


def get_explain_source(path: str) -> tuple[str, str]:
    """Contenu à donner à l'IA pour « Expliquer/Documenter » un membre (fonction/méthode/classe) désigné par son
    chemin pointé : le VRAI code source lu dans son fichier (voir get_real_source), kind = "source". Seul un objet
    sans aucun source Python (extension C) donne un repli signature + docstring (kind = "signature_doc") ;
    chemin non résolu : kind = "error"."""
    parts = path.split(".")
    for i in range(len(parts) - 1, 0, -1):  # module = préfixe le plus long qui a un fichier .py ; reste = [classe.]symbole
        module, rest = ".".join(parts[:i]), parts[i:]
        if _find_module_file(module):
            found = get_real_source(module, rest[-1], ".".join(rest[:-1]))
            if found:
                return found, "source"
    try:
        obj, _, _ = resolve_dotted_path(path)
    except Exception as exc:
        return f"# Impossible de résoudre {path} : {exc}", "error"

    try:
        return inspect.getsource(inspect.unwrap(obj)), "source"
    except Exception:
        signaler_erreur()

    try:
        signature = str(inspect.signature(obj))
    except (ValueError, TypeError):
        signature = "(...)"
    doc = _full_doc(inspect.getdoc(obj)) or t("widgets/external_module_inspector.py:v:396:44")
    name = path.rsplit(".", 1)[-1]
    fallback = f"{name}{signature}\n\n\"\"\"\n{doc}\n\"\"\""
    return fallback, "signature_doc"


def get_explain_source_from_file(source_file: str, symbol: str, parent: str = "", module: str = "") -> str:
    """Code RÉEL d'une fonction/méthode/classe lu DIRECTEMENT sur le fichier déjà localisé (op.source_file) — pas
    de ré-import ; réexport suivi si `module` est donné. Compatible avec l'ancien appel (3 arguments)."""
    return get_real_source(module, symbol, parent, source_file)


# ─────────────────────────────────────────────────────────────────────────
# Même règle pour TOUS les langages pris en charge : le code transmis à l'IA est le texte réel
# du fichier (C/C++, JavaScript, HTML, scripts de commandes, Python), jamais une signature ou une doc.
# ─────────────────────────────────────────────────────────────────────────
_HTML_VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}
_HTML_TAG = re.compile(r"<(/?)([A-Za-z][\w:-]*)([^>]*?)(/?)>")


def _html_element_text(lines: list[str], idx: int) -> str:
    """Élément HTML complet (balise ouvrante -> balise fermante correspondante) qui commence à la ligne `idx`
    (0-indexée) du fichier ; repli : la ligne seule."""
    text = "\n".join(lines[idx:])
    first = _HTML_TAG.search(text)
    if not first or first.group(1):
        return lines[idx] if idx < len(lines) else ""
    name = first.group(2).lower()
    if name in _HTML_VOID or first.group(4):
        return text[:first.end()]
    depth = 0
    for m in _HTML_TAG.finditer(text, first.start()):
        if m.group(2).lower() != name or m.group(4):
            continue
        depth += -1 if m.group(1) else 1
        if depth == 0:
            return text[first.start():m.end()]
    return text[first.start():first.end()]


EXPLAIN_MAX_LINES = 300  # au-delà, « Expliquer » fait choisir un morceau au lieu d'envoyer tout le code d'un bloc


def split_code_parts(text: str, language: str, source_file: str = "", limit: int = EXPLAIN_MAX_LINES) -> list[tuple[str, str, int]]:
    """Répartit un long code en morceaux explicables [(libellé, code, 1re ligne)] : Python = fonctions, classes ET méthodes lues dans
    l'AST du texte (noms en « _ » compris) ; C/C++ et JavaScript = fonctions/classes de l'analyseur, quand le texte est le fichier
    lui-même ; sinon (ou si rien n'est trouvé) tranches d'environ `limit` lignes, coupées sur une ligne vide."""
    from ..callable_operation import LANG_PYTHON, LANG_C, LANG_CPP, LANG_JS
    lines, parts = text.splitlines(), []
    try:
        if language == LANG_PYTHON:
            def add(label, n):
                s = min([n.lineno] + [d.lineno for d in n.decorator_list])
                parts.append((label, textwrap.dedent("\n".join(lines[s - 1:n.end_lineno])), s))
            for n in _statements(ast.parse(text).body):
                if isinstance(n, _DEFS):
                    add(n.name, n)
                    for m in (_statements(n.body) if isinstance(n, ast.ClassDef) else ()):
                        if isinstance(m, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            add(f"{n.name}.{m.name}", m)
        elif language in (LANG_C, LANG_CPP, LANG_JS) and source_file and Path(source_file).read_text(encoding="utf-8", errors="replace") == text:
            if language == LANG_JS:
                from .js_module_analyzer import analyze_js_file
                sc = analyze_js_file(Path(source_file))
                parts = [(x.name, x.code, x.line_start) for x in list(sc.classes) + list(sc.functions)]
            else:
                from .native_module_analyzer import analyze_native_file
                sc = analyze_native_file(Path(source_file))
                parts = [(f"{f.class_name}.{f.name}" if f.class_name else f.name, f.code, f.line_start + 1) for f in sc.callables] \
                    + [(s.name, s.code, s.line_start + 1) for s in sc.struct_class_defs]
            parts.sort(key=lambda p: p[2])
    except Exception:
        parts = []
    if len(parts) < 2:  # rien à répartir par nom (ou une seule fonction géante) : tranches de lignes
        parts, i = [], 0
        while i < len(lines):
            j = k = min(i + limit, len(lines))
            while k < len(lines) and k > i + limit // 2 and lines[k - 1].strip():
                k -= 1
            j = k if (k >= len(lines) or not lines[k - 1].strip()) else j
            parts.append((tf("widgets/external_module_inspector.py:parts:range", i + 1, j), "\n".join(lines[i:j]), i + 1))
            i = j
    return parts


def get_real_code_for_op(op) -> str:
    """Texte RÉEL du code d'une CallableOperation, lu dans son fichier source, pour l'explication IA :
      - code déjà capturé par l'analyseur (op.source_code) ;
      - Python : fonction/méthode/classe exacte (get_real_source) ;
      - C/C++ : fonction, méthode ou struct/classe relue par l'analyseur natif sur le fichier ;
      - JavaScript : fonction ou classe relue par l'analyseur JS sur le fichier ;
      - HTML : l'élément complet (balise ouvrante -> fermante) à sa ligne ;
      - commande : le fichier lui-même si c'est un script (shebang) ; un binaire n'a pas de source -> "".
    "" si rien de réel n'est lisible (l'appelant choisit alors son repli)."""
    from ..callable_operation import LANG_PYTHON, LANG_C, LANG_CPP, LANG_JS, LANG_HTML, LANG_COMMAND
    if op.source_code:
        return op.source_code
    f = str(op.source_file or "")
    if not f or f in ("builtin", "stdlib"):
        return ""
    if (op.extra or {}).get("_is_header_node"):
        # NOEUD HEADER / FICHIER C-C++ (symbole = nom du fichier lui-même) : on ne cherche jamais ce nom DANS son
        # propre fichier (aucune fonction ne s'appelle « stdio.h ») — le code réel est le fichier entier ; l'utilisateur
        # choisit les lignes à envoyer. Même règle que le nœud module Python.
        try:
            return Path(f).read_text(encoding="utf-8", errors="replace")
        except OSError:
            return ""
    path, lang = Path(f), op.language
    try:
        if lang == LANG_PYTHON:
            return get_real_source(op.module, op.symbol, op.parent, f) if op.module else ""
        if lang in (LANG_C, LANG_CPP):
            from .native_module_analyzer import analyze_native_file
            schema = analyze_native_file(path)
            for strict in (True, False):
                for fn in schema.callables:
                    if fn.name == op.symbol and (not strict or not op.parent or fn.class_name == op.parent):
                        return fn.code
            return next((sc.code for sc in schema.struct_class_defs if sc.name == op.symbol), "")
        if lang == LANG_JS:
            from .js_module_analyzer import analyze_js_file
            schema = analyze_js_file(path)
            return next((x.code for x in list(schema.functions) + list(schema.classes) if x.name == op.symbol), "")
        if lang == LANG_HTML:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            return _html_element_text(lines, max((op.line_start or 1) - 1, 0))
        if lang == LANG_COMMAND:
            data = path.read_bytes()[:1048576]
            if data.startswith(b"#!") and b"\0" not in data:
                return data.decode("utf-8", "replace")
    except Exception:
        return ""
    return ""
