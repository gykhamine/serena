"""fiche_fichier — cartographie des dépendances d'un fichier du projet (analyse pure, sans GTK, sans exécution du code analysé).

Pour un fichier cible, le module répond à : « de quoi dépend-il ? », « qui dépend de lui ? », « quelles fonctions / classes /
constantes définit-il, qui les utilise, qu'appellent-elles ? » et « que faut-il craindre si je le modifie ? » (impact transitif), et dans quel module (dossier) il vit : modules utilisés / utilisateurs, cycles, carte du projet.

Sources de liens (arêtes) entre fichiers du projet :
  • Python (ast) : import / from … import (absolus, relatifs, différés dans une fonction), chaînes littérales qui désignent un module
    ou un fichier du projet (include("app.urls"), open("config.json")…).
  • JavaScript / TypeScript : import … from, import(), require().
  • HTML / gabarits Django : src, href, {% extends %}, {% include %}, {% static %}.
  • CSS : @import, url(…).   • Shell : source / . / bash x.sh / python x.py.
  • Citations textuelles : tout autre fichier texte qui écrit le chemin ou le nom du fichier (documentation, configuration…).

Le résultat est un simple dict (voir fiche()), que l'interface (widgets/file_panel/fiche_dialog.py) traduit et affiche — aucun
texte affiché à l'utilisateur ne vit ici, seulement des codes (kind, how, lang…)."""
from __future__ import annotations
import ast
import os
import re
import sys
from pathlib import Path

_IGNORED_DIRS = {".git", ".hg", ".svn", "__pycache__", "node_modules", ".mypy_cache", ".pytest_cache", ".tox", ".idea",
                 ".vscode", ".cache", "site-packages", ".eggs"}
_LANG = {".py": "python", ".pyw": "python",
         ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript", ".ts": "javascript", ".tsx": "javascript", ".jsx": "javascript",
         ".html": "html", ".htm": "html", ".css": "css", ".scss": "css", ".sh": "shell", ".bash": "shell",
         ".c": "c", ".h": "c", ".cc": "c", ".cpp": "c", ".cxx": "c", ".hpp": "c", ".hxx": "c",
         ".md": "text", ".txt": "text", ".rst": "text",
         ".json": "data", ".yaml": "data", ".yml": "data", ".toml": "data", ".ini": "data", ".cfg": "data", ".conf": "data", ".env": "data"}
_DOC_EXT = {".md", ".txt", ".rst"}
_STDLIB = getattr(sys, "stdlib_module_names", frozenset())
_JS_EXT = ("", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".json")
_LINK_KINDS = {"import", "lazy", "string", "include", "asset", "source"}   # arêtes qui comptent pour l'impact (pas les simples citations)
_DOTTED = re.compile(r"^[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+$")
_PATHLIKE = re.compile(r"^[\w./-]+\.\w{1,6}$")

_JS_RE = (re.compile(r"""(?:import|export)\s[^'"\n;]*?from\s*['"]([^'"]+)['"]"""),
          re.compile(r"""import\s*['"]([^'"]+)['"]"""),
          re.compile(r"""require\(\s*['"]([^'"]+)['"]\s*\)"""),
          re.compile(r"""import\(\s*['"]([^'"]+)['"]\s*\)"""))
_JS_DEF = (re.compile(r"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\s*\*?\s*([A-Za-z_$][\w$]*)", re.M),
           re.compile(r"^\s*(?:export\s+)?class\s+([A-Za-z_$][\w$]*)", re.M),
           re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?(?:\([^)]*\)|[A-Za-z_$][\w$]*)\s*=>", re.M),
           re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?function", re.M))
_HTML_RE = re.compile(r"""(?:src|href)\s*=\s*["']([^"'#?{}]+)""", re.I)
_TPL_RE = re.compile(r"""\{%\s*(extends|include|static)\s+["']([^"']+)["']""")
_CSS_RE = (re.compile(r"""@import\s+(?:url\()?\s*["']?([^"')\s;]+)"""), re.compile(r"""url\(\s*["']?([^"')\s]+)"""))
_SH_RE = (re.compile(r"""^\s*(?:source|\.)\s+["']?([^\s"';|&]+)""", re.M),
          re.compile(r"""\b(?:bash|sh|python3?)\s+["']?([^\s"';|&]+\.(?:sh|py))""", re.M))
_C_INC = re.compile(r"""^[ \t]*#[ \t]*include[ \t]*"([^"\n]+)\"""", re.M)
_EXTERNAL_URL = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//)", re.I)


# ── modèle ─────────────────────────────────────────────────────────────────────────────────────────────────────────────
class FileInfo:
    __slots__ = ("rel", "ext", "lang", "size", "lines", "text", "py", "error")

    def __init__(self, rel, ext, size):
        self.rel, self.ext, self.size = rel, ext, size
        self.lang = _LANG.get(ext, "other")
        self.lines = 0
        self.text = ""
        self.py = None       # dict d'analyse Python (imports, defs, références…) ou None
        self.error = ""      # erreur de syntaxe éventuelle (le fichier reste listé)


class _PyVisitor(ast.NodeVisitor):
    """Collecte en un seul passage : imports, définitions de premier niveau (+ méthodes), références de noms et d'attributs,
    appels par définition, chaînes littérales susceptibles de désigner un module ou un fichier."""

    def __init__(self):
        self.imports, self.defs, self.consts = [], [], []
        self.name_refs: dict[str, list[int]] = {}
        self.attr_refs: list[tuple[str, str, int]] = []   # (attribut, nom racine, ligne)
        self.calls: dict[str, list[tuple[str, str, int]]] = {}   # clé de définition -> [(nom appelé, racine, ligne)]
        self.strs: list[tuple[str, int]] = []
        self._fn, self._cls, self._key = [], [], []

    def _register(self, node, kind):
        parent = self._cls[-1] if self._cls else ""
        key = f"{parent}.{node.name}" if parent else node.name
        self.defs.append({"name": node.name, "kind": kind, "line": node.lineno, "parent": parent, "key": key,
                          "end": getattr(node, "end_lineno", node.lineno), "doc": ast.get_docstring(node) is not None})
        return key

    def _func(self, node):
        top = not self._fn
        if top:
            self._key.append(self._register(node, "method" if self._cls else "function"))
        self._fn.append(node.name)
        self.generic_visit(node)
        self._fn.pop()
        if top:
            self._key.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = _func

    def visit_ClassDef(self, node):
        if self._fn:
            return self.generic_visit(node)
        self._register(node, "class")
        self._cls.append(node.name)
        self.generic_visit(node)
        self._cls.pop()

    def _var(self, name, line):
        """Variable de premier niveau (constante si MAJUSCULES) ou attribut de classe ; une seule entrée par nom."""
        if (name.startswith("__") and name.endswith("__")) or self._fn:
            return
        parent = self._cls[-1] if self._cls else ""
        key = f"{parent}.{name}" if parent else name
        if any(d["key"] == key for d in self.defs):
            return
        kind = "attr" if parent else ("const" if name.isupper() else "var")
        self.defs.append({"name": name, "kind": kind, "line": line, "parent": parent, "key": key, "end": line, "doc": True})

    def _targets(self, tg, line):
        if isinstance(tg, ast.Name):
            self._var(tg.id, line)
        elif isinstance(tg, (ast.Tuple, ast.List)):
            for e in tg.elts:
                self._targets(e, line)

    def visit_Assign(self, node):
        for tg in node.targets:
            self._targets(tg, node.lineno)
        self.generic_visit(node)

    def visit_AnnAssign(self, node):
        self._targets(node.target, node.lineno)
        self.generic_visit(node)

    def visit_Import(self, node):
        for a in node.names:
            self.imports.append({"module": a.name, "level": 0, "names": [], "alias": a.asname, "line": node.lineno,
                                 "lazy": bool(self._fn), "is_from": False})

    def visit_ImportFrom(self, node):
        self.imports.append({"module": node.module or "", "level": node.level or 0, "alias": None, "line": node.lineno,
                             "names": [(a.name, a.asname) for a in node.names], "lazy": bool(self._fn), "is_from": True})

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.name_refs.setdefault(node.id, []).append(node.lineno)

    def visit_Attribute(self, node):
        root = node.value
        while isinstance(root, ast.Attribute):
            root = root.value
        self.attr_refs.append((node.attr, root.id if isinstance(root, ast.Name) else "", node.lineno))
        self.generic_visit(node)

    def visit_Call(self, node):
        f = node.func
        if isinstance(f, ast.Name):
            item = (f.id, "", node.lineno)
        elif isinstance(f, ast.Attribute):
            r = f.value
            while isinstance(r, ast.Attribute):
                r = r.value
            item = (f.attr, r.id if isinstance(r, ast.Name) else "", node.lineno)
        else:
            item = None
        if item:
            self.calls.setdefault(self._key[-1] if self._key else "<module>", []).append(item)
        self.generic_visit(node)

    def visit_Constant(self, node):
        v = node.value
        if isinstance(v, str) and (_DOTTED.match(v) or (_PATHLIKE.match(v) and not v.startswith(("http", "www")))):
            self.strs.append((v, node.lineno))


def _analyse_python(text: str):
    """(dict d'analyse, message d'erreur). Un fichier illisible par ast reste listé, sans détail."""
    try:
        tree = ast.parse(text)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as e:
        return None, f"{type(e).__name__}: {e}"
    v = _PyVisitor()
    v.visit(tree)
    attr_by_name: dict[str, list[tuple[str, int]]] = {}
    for a, root, line in v.attr_refs:
        attr_by_name.setdefault(a, []).append((root, line))
    return {"imports": v.imports, "defs": v.defs, "name_refs": v.name_refs, "attr_by_name": attr_by_name,
            "calls": v.calls, "strs": v.strs, "bind": []}, ""


def _norm(value: str) -> str:
    """Retire les « ./ » de tête (sans toucher aux noms commençant par un point : « .env »)."""
    while value.startswith("./"):
        value = value[2:]
    return value


def _line_of(text: str, pos: int) -> int:
    return text.count("\n", 0, pos) + 1


# ── index du projet ────────────────────────────────────────────────────────────────────────────────────────────────────
def _iter_files(root: Path):
    for cur, dirs, names in os.walk(root, topdown=True):
        dirs[:] = [d for d in dirs if d not in _IGNORED_DIRS and not os.path.isfile(os.path.join(cur, d, "pyvenv.cfg"))]
        for n in names:
            p = os.path.join(cur, n)
            if os.path.islink(p):
                continue
            yield p


def _signature(root: Path):
    n, mx, tot = 0, 0, 0
    for p in _iter_files(root):
        try:
            st = os.stat(p)
        except OSError:
            continue
        n += 1
        mx = max(mx, st.st_mtime_ns)
        tot += st.st_size
    return n, mx, tot


class ProjectIndex:
    def __init__(self, root: Path):
        self.root = Path(root)
        self.files: dict[str, FileInfo] = {}
        self.edges: list[dict] = []          # {src, dst|None, kind, line, label, names, external}
        self.out_by: dict[str, list[dict]] = {}
        self.in_by: dict[str, list[dict]] = {}
        self.mod_exact: dict[str, str] = {}
        self.mod_suffix: dict[str, list[str]] = {}
        self.attr_index: dict[str, list[tuple[str, str, int]]] = {}
        self._basenames: dict[str, int] = {}
        self._read()
        self._index_modules()
        for fi in self.files.values():
            if fi.py is not None:
                self._link_python(fi)
            elif fi.lang == "javascript":
                self._link_js(fi)
            elif fi.lang == "html":
                self._link_html(fi)
            elif fi.lang == "css":
                self._link_css(fi)
            elif fi.lang == "shell":
                self._link_shell(fi)
            elif fi.lang == "c":
                self._link_c(fi)
        for e in self.edges:
            self.out_by.setdefault(e["src"], []).append(e)
            if e["dst"]:
                self.in_by.setdefault(e["dst"], []).append(e)

    # lecture ------------------------------------------------------------------------------------------------------------
    def _read(self):
        for p in _iter_files(self.root):
            rel = os.path.relpath(p, self.root).replace(os.sep, "/")
            ext = os.path.splitext(rel)[1].lower()
            try:
                size = os.path.getsize(p)
            except OSError:
                continue
            fi = FileInfo(rel, ext, size)
            self.files[rel] = fi
            base = rel.rsplit("/", 1)[-1]
            self._basenames[base] = self._basenames.get(base, 0) + 1
            try:
                with open(p, "rb") as f:
                    raw = f.read()
            except OSError:
                continue
            fi.text = raw.decode("utf-8", "ignore")
            fi.lines = fi.text.count("\n") + 1 if fi.text else 0
            if fi.lang == "python":
                fi.py, fi.error = _analyse_python(fi.text)
                if fi.py is not None:
                    for a, lst in fi.py["attr_by_name"].items():
                        for root, line in lst:
                            self.attr_index.setdefault(a, []).append((rel, root, line))

    # modules Python -----------------------------------------------------------------------------------------------------
    def _index_modules(self):
        self.path_suffix: dict[str, list[str]] = {}   # « b/c.html » -> [« a/b/c.html »…] pour retrouver un chemin partiel en O(1)
        for rel in self.files:
            segs = rel.split("/")
            for i in range(1, len(segs)):
                self.path_suffix.setdefault("/".join(segs[i:]), []).append(rel)
        for rel in self.files:
            if not rel.endswith(".py"):
                continue
            parts = rel[:-3].split("/")
            if parts[-1] == "__init__":
                parts = parts[:-1]
            name = ".".join(parts)
            self.mod_exact[name] = rel
            for i in range(1, len(parts)):
                self.mod_suffix.setdefault(".".join(parts[i:]), []).append(rel)

    def _find_module(self, dotted: str):
        """Fichier d'un nom de module absolu : nom exact, ou préfixé par le nom du dossier racine (projet = paquet), ou suffixe unique."""
        if dotted in self.mod_exact:
            return self.mod_exact[dotted]
        rn = self.root.name
        if dotted == rn and "__init__.py" in self.files:
            return "__init__.py"
        if dotted.startswith(rn + ".") and dotted[len(rn) + 1:] in self.mod_exact:
            return self.mod_exact[dotted[len(rn) + 1:]]
        lst = self.mod_suffix.get(dotted)
        return lst[0] if lst and len(set(lst)) == 1 else None

    def _find_path(self, value: str):
        """Fichier désigné par une chaîne de type chemin : chemin exact depuis la racine, ou suffixe unique."""
        v = _norm(value)
        if v in self.files:
            return v
        lst = self.path_suffix.get(v)
        return lst[0] if lst and len(lst) == 1 else None

    def _ext_tag(self, top: str) -> str:
        return "stdlib" if top in _STDLIB else "third"

    def _edge(self, src, dst, kind, line, label, names=(), external=""):
        if dst == src:
            return
        self.edges.append({"src": src, "dst": dst, "kind": kind, "line": line, "label": label, "names": list(names), "external": external})

    def _resolve_from(self, rel, rec):
        """`from … import …` (absolu ou relatif) -> [(fichier|None, noms importés, module lié (bool), étiquette, tag externe)].
        Un nom qui est aussi un sous-module (from pkg import sous_module) donne un lien vers ce sous-module."""
        mod, lvl = rec["module"], rec["level"]
        label = "." * lvl + mod
        if lvl:
            pkg = rel.split("/")[:-1]
            if lvl - 1 > len(pkg):
                return [(None, [n for n, _a in rec["names"]], False, label, "unresolved")]
            base = pkg[:len(pkg) - (lvl - 1)] + (mod.split(".") if mod else [])

            def find(extra):
                return self.mod_exact.get(".".join(base + extra))
            ext = "unresolved"
        else:
            base = mod.split(".")

            def find(extra):
                return self._find_module(".".join(base + extra))
            ext = self._ext_tag(base[0])
        base_dst = find([])
        out, plain = [], []
        for n, _a in rec["names"]:
            d = find([n]) if n != "*" else None
            if d and d != base_dst:
                out.append((d, [], True, label + ("" if label.endswith(".") else ".") + n, ""))
            else:
                plain.append(n)
        if base_dst and (plain or not out):
            out.insert(0, (base_dst, plain, False, label, ""))
        if not base_dst and plain:
            out.append((None, plain, False, label, ext))
        return out

    def _link_python(self, fi: FileInfo):
        py, rel = fi.py, fi.rel
        bind, linked = py["bind"], set()
        for rec in py["imports"]:
            kind = "lazy" if rec["lazy"] else "import"
            res = self._resolve_from(rel, rec) if rec["is_from"] else self._resolve_plain_import(rel, rec)
            for dst, names, as_module, label, ext in res:
                self._edge(rel, dst, kind, rec["line"], label, names, ext)
                if not dst:
                    continue
                linked.add(dst)
                if not rec["is_from"]:
                    bind.append((rec["alias"] or rec["module"].split(".")[0], dst, None))
                elif as_module:
                    n = label.rsplit(".", 1)[-1]
                    a = next((al for nm, al in rec["names"] if nm == n), None)
                    bind.append((a or n, dst, None))
                else:
                    for n in names:
                        a = next((al for nm, al in rec["names"] if nm == n), None)
                        bind.append(("*" if n == "*" else (a or n), dst, "*" if n == "*" else n))
        for value, line in py["strs"]:   # chaînes qui désignent un module / un fichier du projet
            dst = None
            if _DOTTED.match(value):
                parts = value.split(".")
                for k in range(len(parts), 1, -1):
                    dst = self._find_module(".".join(parts[:k]))
                    if dst:
                        break
            if not dst and _PATHLIKE.match(value):
                dst = self._find_path(value)
            if dst and dst != rel and dst not in linked:
                linked.add(dst)
                self._edge(rel, dst, "string", line, value)

    def _resolve_plain_import(self, rel, rec):
        mod = rec["module"]
        parts = mod.split(".")
        for k in range(len(parts), 0, -1):
            d = self._find_module(".".join(parts[:k]))
            if d:
                return [(d, [], True, mod, "")]
        return [(None, [], False, mod, self._ext_tag(parts[0]))]

    # autres langages ----------------------------------------------------------------------------------------------------
    def _resolve_file(self, rel, target, exts=("",), index=False):
        """Cible relative au dossier du fichier, puis depuis la racine (lien absolu de gabarit/ressource), puis suffixe unique."""
        t = target.split("?")[0].split("#")[0]
        if not t:
            return None
        cands = []
        if t.startswith("/"):
            cands.append(t.lstrip("/"))
        else:
            cands.append(os.path.normpath(os.path.join(os.path.dirname(rel), t)).replace(os.sep, "/"))
            cands.append(_norm(t))
        for c in cands:
            for e in exts:
                if c + e in self.files:
                    return c + e
            if index:
                for e in exts[1:]:
                    if f"{c}/index{e}" in self.files:
                        return f"{c}/index{e}"
        hit = self._find_path(t)
        return hit

    def _link_js(self, fi: FileInfo):
        seen = set()
        for rx in _JS_RE:
            for m in rx.finditer(fi.text):
                spec, pos = m.group(1), m.start()
                if (spec, pos) in seen:
                    continue
                seen.add((spec, pos))
                line = _line_of(fi.text, pos)
                if spec.startswith((".", "/")):
                    dst = self._resolve_file(fi.rel, spec, _JS_EXT, index=True)
                    self._edge(fi.rel, dst, "import", line, spec, external="" if dst else "unresolved")
                else:
                    self._edge(fi.rel, None, "import", line, spec, external="third")

    def _link_html(self, fi: FileInfo):
        for m in _HTML_RE.finditer(fi.text):
            v = m.group(1).strip()
            if not v or _EXTERNAL_URL.match(v):
                continue
            dst = self._resolve_file(fi.rel, v)
            if dst:
                self._edge(fi.rel, dst, "asset", _line_of(fi.text, m.start()), v)
        for m in _TPL_RE.finditer(fi.text):
            what, v = m.group(1), m.group(2)
            dst = self._find_path(v) or self._resolve_file(fi.rel, v)
            if dst:
                self._edge(fi.rel, dst, "asset" if what == "static" else "include", _line_of(fi.text, m.start()), v)

    def _link_css(self, fi: FileInfo):
        for i, rx in enumerate(_CSS_RE):
            for m in rx.finditer(fi.text):
                v = m.group(1)
                if not v or _EXTERNAL_URL.match(v) or v.startswith("data:"):
                    continue
                dst = self._resolve_file(fi.rel, v, ("", ".css", ".scss"))
                if dst:
                    self._edge(fi.rel, dst, "include" if i == 0 else "asset", _line_of(fi.text, m.start()), v)

    def _link_c(self, fi: FileInfo):
        for m in _C_INC.finditer(fi.text):
            dst = self._resolve_file(fi.rel, m.group(1))
            if dst:
                self._edge(fi.rel, dst, "include", _line_of(fi.text, m.start()), m.group(1))

    def _link_shell(self, fi: FileInfo):
        for rx in _SH_RE:
            for m in rx.finditer(fi.text):
                v = m.group(1)
                if "$" in v or _EXTERNAL_URL.match(v):
                    continue
                dst = self._resolve_file(fi.rel, v)
                if dst:
                    self._edge(fi.rel, dst, "source", _line_of(fi.text, m.start()), v)


_CACHE: dict[str, tuple] = {}


def get_index(root, refresh: bool = False) -> ProjectIndex:
    """Index du projet, mis en cache tant que ni le nombre de fichiers, ni la date de modification la plus récente, ni la taille
    totale ne changent (un enregistrement dans l'éditeur invalide donc le cache tout seul)."""
    root = Path(root).resolve()
    sig = _signature(root)
    hit = _CACHE.get(str(root))
    if hit and hit[0] == sig and not refresh:
        return hit[1]
    idx = ProjectIndex(root)
    _CACHE[str(root)] = (sig, idx)
    return idx


# ── fiche d'un fichier ─────────────────────────────────────────────────────────────────────────────────────────────────
def _adjacence(start: str, nxt) -> dict:
    """{fichier: [voisins]} pour `start` et tout fichier atteint depuis lui : de quoi dessiner l'ARBRE (chaque fichier se déplie
    en ses voisins) sans rien recalculer dans l'interface. Les cycles restent dans le graphe ; c'est l'affichage qui les coupe."""
    adj, frontier = {}, [start]
    while frontier:
        suite = []
        for f in frontier:
            if f not in adj:
                adj[f] = nxt(f)
                suite += [n for n in adj[f] if n not in adj]
        frontier = suite
    return adj


def _bfs(start: str, nxt):
    """Niveaux de parcours en largeur depuis `start` (start exclu, cycles sans effet) : [[rel…] niveau 1, [rel…] niveau 2, …]."""
    seen, levels, frontier = {start}, [], [start]
    while frontier:
        level = []
        for f in frontier:
            for n in nxt(f):
                if n not in seen:
                    seen.add(n)
                    level.append(n)
        if level:
            levels.append(sorted(level))
        frontier = level
    return levels


_JS_VAR = re.compile(r"^(?:export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=", re.M)   # premier niveau seulement (colonne 0) : après les fonctions


def _js_end(text: str, pos: int, lang: str = "javascript") -> int:
    """Offset de l'accolade fermante qui équilibre la première « { » après `pos` (chaînes et commentaires ignorés) ; `pos` si aucune."""
    i, depth, n, quote = text.find("{", pos), 0, len(text), ""
    a = text.find("=>", pos, i if i >= 0 else n)
    if i < 0 or (a >= 0 and not text[a + 2:].lstrip().startswith("{")):   # pas de corps entre accolades (flèche à expression)
        return pos
    while i < n:
        c = text[i]
        if quote:
            if c == "\\":
                i += 1
            elif c == quote:
                quote = ""
        elif lang == "shell" and c == "#" and (i == 0 or text[i - 1] in " \t\n"):
            i = text.find("\n", i) if "\n" in text[i:] else n
        elif c in "\"'`":
            quote = c
        elif text.startswith("//", i) and lang != "shell":
            i = text.find("\n", i) if "\n" in text[i:] else n
        elif text.startswith("/*", i):
            i = text.find("*/", i) + 1 or n
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return pos


# Définitions par langage : (nature, motif dont le groupe 1 = le nom, corps entre accolades ?) — UNE table, un seul extracteur (_defs_regex).
_C_FN = re.compile(r"^(?!\s*(?:if|for|while|switch|else|return|do|typedef)\b)[A-Za-z_][\w \t*&:<>,~]*?[ \t*&]([A-Za-z_~][\w:~]*)[ \t]*\([^;{}]*\)\s*(?:const\s*)?\{", re.M)
_DEFS = {"javascript": [("function", _JS_DEF[0], True), ("class", _JS_DEF[1], True), ("function", _JS_DEF[2], True), ("function", _JS_DEF[3], True), ("var", _JS_VAR, False)],
         "c": [("function", _C_FN, True), ("class", re.compile(r"^[ \t]*(?:typedef[ \t]+)?(?:class|struct|enum|union)[ \t]+([A-Za-z_]\w*)[^;{}]*\{", re.M), True),
               ("const", re.compile(r"^[ \t]*#[ \t]*define[ \t]+([A-Za-z_]\w*)", re.M), False)],
         "shell": [("function", re.compile(r"^[ \t]*function[ \t]+([\w.:-]+)", re.M), True), ("function", re.compile(r"^[ \t]*([\w.:-]+)[ \t]*\([ \t]*\)", re.M), True),
                   ("const", re.compile(r"^(?:export[ \t]+)?([A-Z][A-Z0-9_]*)=", re.M), False)],
         "css": [("function", re.compile(r"@keyframes[ \t]+([\w-]+)"), True), ("const", re.compile(r"(--[\w-]+)[ \t]*:"), False),
                 ("class", re.compile(r"(?<![\w)\d-])\.(-?[A-Za-z_][\w-]*)(?=[^{};]*\{)"), True)],
         "html": [("var", re.compile(r"\bid[ \t]*=[ \t]*[\"']([\w-]+)[\"']"), False), ("function", re.compile(r"\{%-?[ \t]*block[ \t]+(\w+)"), False)]}
_NOT_DEF = frozenset("if for while switch else return do sizeof".split())


def _defs_regex(fi: FileInfo):
    """Définitions de premier niveau d'un fichier non Python (JS, C/C++, shell, CSS, HTML/gabarit) : nom, nature, ligne, fin, commentaire de tête."""
    defs, seen, text = [], set(), fi.text
    lines = text.split("\n")
    for kind, rx, braces in _DEFS.get(fi.lang, ()):
        for m in rx.finditer(text):
            n = m.group(1)
            if n in seen or n in _NOT_DEF:
                continue
            seen.add(n)
            pos = m.start(1)
            line = _line_of(text, pos)
            prev = lines[line - 2].strip() if line > 1 else ""
            defs.append({"name": n, "kind": ("const" if n.isupper() else "var") if kind == "var" and fi.lang == "javascript" else kind, "line": line, "parent": "", "key": n,
                         "doc": not braces or prev.endswith(("*/", "-->")) or prev.startswith(("//", "#", "<!--")),
                         "end": _line_of(text, _js_end(text, pos, fi.lang)) if braces else line})
    return sorted(defs, key=lambda d: d["line"])


def _mentions(idx: ProjectIndex, rel: str, already: set):
    base = rel.rsplit("/", 1)[-1]
    pats = [re.compile(r"(?<![\w./-])" + re.escape(rel) + r"(?![\w])")]
    if idx._basenames.get(base, 0) == 1:
        pats.append(re.compile(r"(?<![\w-])" + re.escape(base) + r"(?![\w])"))
    if rel.endswith(".py"):
        dotted = rel[:-3].replace("/", ".")
        dotted = dotted[:-9] if dotted.endswith(".__init__") else dotted
        if "." in dotted:
            pats.append(re.compile(r"(?<![\w.])" + re.escape(dotted) + r"(?![\w])"))
    out = []
    for r, fi in idx.files.items():
        if r == rel or r in already or not fi.text or not any(p.search(fi.text) for p in pats):
            continue   # pré-filtre sur le texte entier : la boucle par ligne ne tourne que pour les fichiers qui citent vraiment la cible
        lines = []
        for i, ln in enumerate(fi.text.split("\n"), 1):
            if any(p.search(ln) for p in pats):
                lines.append(i)
        if lines:
            out.append({"rel": r, "lines": lines, "doc": fi.ext in _DOC_EXT})
    return sorted(out, key=lambda m: (m["doc"], m["rel"]))


def _py_defs(idx: ProjectIndex, fi: FileInfo, importers: list):
    py, rel = fi.py, fi.rel
    top_names = {d["name"] for d in py["defs"] if not d["parent"]}
    methods = {d["name"] for d in py["defs"] if d["parent"]}
    bind = {}
    for local, dst, orig in py["bind"]:
        bind.setdefault(local, (dst, orig))
    out = []
    for d in py["defs"]:
        name = d["name"]
        used, approx = [], False
        internal = len(py["name_refs"].get(name, [])) if not d["parent"] else len(py["attr_by_name"].get(name, []))
        if d["parent"]:   # méthode / classe imbriquée : référencée par attribut, donc approximatif (par nom)
            if not (name.startswith("__") and name.endswith("__")):
                approx = True
                for r, root, line in idx.attr_index.get(name, []):
                    if r != rel:
                        used.append({"rel": r, "line": line, "how": "name"})
        else:
            for src in importers:
                sp = idx.files[src].py
                if sp is None:
                    continue
                found = False
                for local, dst, orig in sp["bind"]:
                    if dst != rel:
                        continue
                    if orig == name:
                        lines = sp["name_refs"].get(local, [])
                        for ln in lines:
                            used.append({"rel": src, "line": ln, "how": "import"})
                        found = found or bool(lines)
                    elif orig == "*":
                        for ln in sp["name_refs"].get(name, []):
                            used.append({"rel": src, "line": ln, "how": "star"})
                    elif orig is None:
                        for root, ln in sp["attr_by_name"].get(name, []):
                            if root == local:
                                used.append({"rel": src, "line": ln, "how": "attr"})
                if not any(u["rel"] == src for u in used):
                    e = next((x for x in idx.in_by.get(rel, []) if x["src"] == src and name in x["names"]), None)
                    if e:
                        used.append({"rel": src, "line": e["line"], "how": "imported"})
        same, other = set(), set()
        for cname, root, _ln in py["calls"].get(d["key"], []):
            if (root in ("self", "cls") and cname in methods) or (root == "" and cname in top_names):
                same.add(cname)
            elif root == "" and cname in bind and bind[cname][0]:
                other.add((bind[cname][0], bind[cname][1] if bind[cname][1] not in (None, "*") else cname))
            elif root and root in bind and bind[root][1] is None:
                other.add((bind[root][0], cname))
        same.discard(name)
        out.append({"name": name, "kind": d["kind"], "line": d["line"], "parent": d["parent"], "approx": approx, "end": d["end"], "doc": d["doc"],
                    "internal": internal, "used_by": used, "used_total": len(used),
                    "calls_same": sorted(same), "calls_other": [{"rel": r, "name": n} for r, n in sorted(other)]})
    return out


# ── Qualité du code : 10 constats d'analyse statique du fichier (ast pour Python, métriques pour tous) — codes seulement ──────────
_FN, _NEST = (ast.FunctionDef, ast.AsyncFunctionDef), (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With, ast.AsyncWith)
_BRANCH = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.ExceptHandler, ast.IfExp, ast.Assert, ast.comprehension)
_CMT = {"python": "#", "shell": "#", "javascript": "//", "c": "//", "css": "/*", "html": "<!--"}
_SEUIL = {"cx": 0, "deep": 0, "params": 0}   # aucun seuil : toute fonction est listée (complexité, niveaux d'imbrication, paramètres hors self/cls)


def _funcs(n, pre=""):
    for c in ast.iter_child_nodes(n):
        if isinstance(c, _FN):
            yield pre + c.name, c
        yield from _funcs(c, pre + c.name + "." if isinstance(c, (*_FN, ast.ClassDef)) else pre)


def _depth(n, d=0):
    return max([_depth(c, d + isinstance(c, _NEST)) for c in ast.iter_child_nodes(n) if not isinstance(c, (*_FN, ast.ClassDef, ast.Lambda))] + [d])


_JS_NU = re.compile(r"""//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\\n])*"|'(?:\\.|[^'\\\n])*'|`(?:\\.|[^`\\])*`""", re.S)   # commentaires et chaînes JS
_SH_NU = re.compile(r"\"(?:\\.|[^\"\\])*\"|'[^']*'|(?<![\w${])#[^\n]*")   # chaînes et commentaires shell
_SH_BR = re.compile(r"\b(?:if|elif|for|while|until|case)\b|&&|\|\|")
_JS_BR = re.compile(r"\b(?:if|for|while|case|catch)\b|&&|\|\||\?(?![.?])")
_JS_IMP = re.compile(r"""import\s+([\w$]+)?\s*,?\s*(?:\{([^}]*)\}|\*\s*as\s+([\w$]+))?\s*from\s*['"]|(?:const|let|var)\s+(?:([\w$]+)|\{([^}]*)\})\s*=\s*require\(""")
_JS_FIN = re.compile(r"^\s*(?:return\b|throw\b|break\s*;|continue\s*;)[^\n]*;\s*$")
_JS_CATCH = re.compile(r"catch\s*(?:\([^)]*\))?\s*\{\s*\}|\.catch\(\s*(?:\([^)]*\)|[\w$]+)?\s*=>\s*\{\s*\}\s*\)")


def _own(f):
    """Nœuds du corps de `f` sans ceux des fonctions, classes ou lambdas imbriquées (elles sont comptées à part)."""
    pile = [f]
    while pile:
        n = pile.pop()
        yield n
        pile += [c for c in ast.iter_child_nodes(n) if not isinstance(c, (*_FN, ast.ClassDef, ast.Lambda))]


def _brace_depth(text: str) -> int:
    d = best = 0
    for ch in text:
        d += (ch == "{") - (ch == "}")
        best = max(best, d)
    return best


def _sh_depth(text: str) -> int:
    d = best = 0
    for w in re.findall(r"\b(?:if|for|while|until|case|fi|done|esac)\b", text):
        d += -1 if w in ("fi", "done", "esac") else 1
        best = max(best, d)
    return best


def _js_qualite(fi: FileInfo, ls: list) -> dict:
    """Mêmes constats que Python pour un fichier JavaScript, C/C++ ou shell : estimation par regex sur le texte sans chaînes ni commentaires (lignes conservées)."""
    sh, js = fi.lang == "shell", fi.lang == "javascript"
    NU, BR = (_SH_NU, _SH_BR) if sh else (_JS_NU, _JS_BR)
    sub = lambda m: (" ".join(x.replace("\n", " ") for x in re.findall(r"\$\{([^}]*)\}", m.group(0))) if m.group(0)[0] == "`" else "") + "\n" * m.group(0).count("\n")
    nu = NU.sub(sub, fi.text)
    nl, out, seen = nu.split("\n"), {}, {}
    rows, out["dupfn"] = {"cx": [], "deep": [], "params": []}, []
    for d in (d for d in _defs_regex(fi) if d["kind"] == "function" and d["end"] > d["line"]):
        body = "\n".join(nl[d["line"] - 1:d["end"]])
        head = body[:body.find("{")] if "{" in body else body
        args = head[head.find("(") + 1:head.rfind(")")] if "(" in head and not sh else ""
        prof = _sh_depth(body) + 1 if sh else _brace_depth(body)
        rows["cx"].append((d, 1 + len(BR.findall(body))))
        rows["deep"].append((d, prof - 1))
        rows["params"].append((d, len([a for a in re.split(r",(?![^(\[{]*[)\]}])", args) if a.strip()])))
        k = re.sub(r"\s+", "", body[body.find("{"):])
        if d["end"] - d["line"] >= 1 and k in seen:
            out["dupfn"].append({"name": d["name"], "line": d["line"], "other": seen[k]})
        seen.setdefault(k, d["name"])
    for k, r in rows.items():
        out[k] = sorted(({"name": d["name"], "line": d["line"], "n": n} for d, n in r if n > _SEUIL[k]), key=lambda x: -x["n"])
    imp = []
    for m in (_JS_IMP.finditer(fi.text) if js else ()):
        noms = [m.group(g) for g in (1, 3, 4) if m.group(g)] + [x.split(" as ")[-1].strip() for g in (2, 5) if m.group(g) for x in m.group(g).split(",")]
        imp += [{"name": n, "line": _line_of(fi.text, m.start())} for n in noms if n and len(re.findall(r"(?<![\w$])" + re.escape(n) + r"(?![\w$])", nu)) <= 1]
    out["unused"], cnt = imp, {}
    for m in NU.finditer(fi.text):
        if m.group(0)[0] in "\"'" and len(m.group(0)) >= 3:
            cnt.setdefault(m.group(0)[1:-1], []).append(_line_of(fi.text, m.start()))
    out["dupstr"] = sorted(({"name": s, "line": min(l), "n": len(l)} for s, l in cnt.items() if len(l) >= 2), key=lambda x: -x["n"])
    out["swallow"] = [{"name": "catch", "line": _line_of(nu, m.start()), "tag": "pass"} for m in _JS_CATCH.finditer(nu)] if js else []
    out["unreach"] = []
    for i, l in enumerate(nl[:-1] if not sh else ()):
        if _JS_FIN.match(l):
            j = next((j for j in range(i + 1, len(nl)) if nl[j].strip()), None)
            if j is not None and not nl[j].strip().startswith(("}", ")", "]", "case ", "case\t", "default", "else", "function", "async function", "class ")):
                out["unreach"].append({"name": ls[j].strip(), "tag": l.split()[0].rstrip(";"), "line": j + 1})
    return out


def _qualite(fi: FileInfo) -> dict:
    ls = fi.text.split("\n")
    blank, com = sum(not l.strip() for l in ls), sum(bool(_CMT.get(fi.lang)) and l.strip().startswith(_CMT[fi.lang]) for l in ls)
    out = {"metrics": {"code": len(ls) - blank - com, "comment": com, "blank": blank, "ratio": round(100 * com / max(1, len(ls) - blank))}}
    if fi.lang in ("javascript", "c", "shell"):
        out.update(_js_qualite(fi, ls))
    if fi.py is None:
        return out
    tree = ast.parse(fi.text)
    fns = list(_funcs(tree))
    nb = lambda f: (lambda a: len(a.posonlyargs + a.args + a.kwonlyargs) + bool(a.vararg) + bool(a.kwarg) - bool(a.args and a.args[0].arg in ("self", "cls")))(f.args)
    rows = {"cx": [(q, f, 1 + sum(len(x.values) - 1 if isinstance(x, ast.BoolOp) else isinstance(x, _BRANCH) for x in _own(f))) for q, f in fns],
            "deep": [(q, f, _depth(f)) for q, f in fns], "params": [(q, f, nb(f)) for q, f in fns]}
    for k, r in rows.items():
        out[k] = sorted(({"name": q, "line": f.lineno, "n": n} for q, f, n in r if n > _SEUIL[k]), key=lambda x: -x["n"])
    out["mutdef"] = [{"name": q, "line": f.lineno} for q, f in fns if any(isinstance(d, (ast.List, ast.Dict, ast.Set)) or isinstance(d, ast.Call)
                     and getattr(d.func, "id", "") in ("list", "dict", "set") for d in f.args.defaults + [x for x in f.args.kw_defaults if x])]
    sonde = {i.lineno for t in ast.walk(tree) if isinstance(t, ast.Try) for b in t.body for i in ast.walk(b) if isinstance(i, (ast.Import, ast.ImportFrom))}
    used = {x.id for x in ast.walk(tree) if isinstance(x, ast.Name)} | {s.value for x in ast.walk(tree) if isinstance(x, ast.Assign)
            and any(getattr(g, "id", "") == "__all__" for g in x.targets) for s in ast.walk(x.value) if isinstance(s, ast.Constant)}
    ann = [a for x in ast.walk(tree) for a in (getattr(x, "annotation", None), getattr(x, "returns", None)) if a]   # annotation écrite en chaîne : usage réel
    used |= {w for a in ann for c in ast.walk(a) if isinstance(c, ast.Constant) and isinstance(c.value, str) for w in re.findall(r"\w+", c.value)}
    docs = {id(s.value) for s in ast.walk(tree) if isinstance(s, ast.Expr)}
    used |= {w for x in ast.walk(tree) if isinstance(x, ast.Constant) and isinstance(x.value, str) and "\n" in x.value and len(x.value) > 40 and id(x) not in docs
             for w in re.findall(r"\w+", x.value)}   # script généré dans une chaîne : ses noms comptent comme usage
    out["unused"] = [{"name": n, "line": i.lineno} for i in ast.walk(tree) if isinstance(i, (ast.Import, ast.ImportFrom)) and i.lineno not in sonde
                     and "noqa" not in ls[i.lineno - 1] and getattr(i, "module", "") != "__future__" and not fi.rel.endswith("__init__.py")
                     for a in i.names if a.name != "*" and (n := (a.asname or a.name).split(".")[0]) not in used]
    skip = {id(a) for c in ast.walk(tree) if isinstance(c, ast.Call) and getattr(c.func, "id", "") in ("t", "tf", "_") for a in c.args} \
        | {id(s.value) for s in ast.walk(tree) if isinstance(s, ast.Expr)} | {id(v) for s in ast.walk(tree) if isinstance(s, ast.JoinedStr) for v in s.values}
    cnt = {}
    for x in ast.walk(tree):
        if isinstance(x, ast.Constant) and isinstance(x.value, str) and len(x.value) >= 1 and id(x) not in skip:
            cnt.setdefault(x.value, []).append(x.lineno)
    out["dupstr"] = sorted(({"name": s, "line": min(l), "n": len(l)} for s, l in cnt.items() if len(l) >= 2), key=lambda x: -x["n"])
    seen, out["dupfn"] = {}, []
    for q, f in fns:
        body = f.body[1:] if ast.get_docstring(f) is not None else f.body
        if len(body) >= 1:
            k = ast.dump(ast.Module(body, []))
            if k in seen:
                out["dupfn"].append({"name": q, "line": f.lineno, "other": seen[k]})
            seen.setdefault(k, q)
    sw = []
    for h in (h for t in ast.walk(tree) if isinstance(t, ast.Try) and not any(isinstance(y, (ast.Import, ast.ImportFrom)) for b in t.body for y in ast.walk(b))
              for h in t.handlers):   # essai d'import facultatif : l'échec est la réponse, pas une erreur
        tn = ast.unparse(h.type) if h.type else ""
        quiet = not any(isinstance(y, (ast.Raise, ast.Call)) for b in h.body for y in ast.walk(b))
        tag = "bare" if not tn else "pass" if all(isinstance(b, ast.Pass) for b in h.body) else "wide" if quiet and tn in ("Exception", "BaseException") else ""
        if tag:
            sw.append({"name": ("except " + tn).strip(), "line": h.lineno, "tag": tag})
    out["swallow"] = sw
    out["unreach"] = [{"name": ls[l[i + 1].lineno - 1].strip(), "tag": type(l[i]).__name__.lower(), "line": l[i + 1].lineno} for n in ast.walk(tree)
                      for f in ("body", "orelse", "finalbody") if isinstance(l := getattr(n, f, None), list)
                      for i in range(len(l) - 1) if isinstance(l[i], (ast.Return, ast.Raise, ast.Continue, ast.Break))]
    return out


# ── Diagnostic : 10 constats tirés de l'index déjà construit (aucune exécution, aucun second parcours du projet) ───────────────
_MARK = re.compile(r"(?:#|//|/\*|<!--|^\s*\*)\s*(TODO|FIXME|HACK|XXX)\b[:\s]*(.*)", re.I)
_RISKY = re.compile(r"\b(eval|exec)\s*\(|\b(os\.system|pickle\.loads?|yaml\.load)\s*\(|(shell\s*=\s*True)")
_DYN = {"python": re.compile(r"""\b(getattr|setattr|hasattr)\s*\([^,\n]+,\s*(?![\s"'])|\b(import_module|__import__)\s*\(\s*(?![\s"')])|\b(globals|locals)\(\)\s*\["""),
        "javascript": re.compile(r"""\b(require|import)\s*\(\s*(?![\s"'`)])""")}
_DYNLINE = re.compile(r"(?:getattr|hasattr|globals\(\)|locals\(\)|import_module|__import__)[^\n]*")   # ligne qui construit un nom à l'exécution
_DYNPRE = re.compile(r"""\bf["'](\w+)\{|["'](\w+)["']\s*\+|["'](\w+)(?:%s|\{\})["']""")   # « pre{x} », « "pre" + x », « "pre%s" % x », « "pre{}".format(x) »
_DYNSUF = re.compile(r"""\bf["'][^"'{]*\{[^}]*\}(\w+)["']|\+\s*["'](\w+)["']|["'](?:%s|\{\})(\w+)["']""")   # « {x}suf », « x + "suf" », « "%ssuf" »
_TESTISH = re.compile(r"(?:^|/)(?:tests?/|test_[^/]*$|[^/]*_test\.\w+$)")


def _dead(idx: ProjectIndex, defs: list, entry: bool, rel: str, importers: list) -> list:
    """Définitions publiques sans utilisation visible. Un nom désigné par une chaîne « nom » du projet, par un mot d'un fichier de données
    (.json, .conf, .yaml…), ou construit par préfixe / suffixe (f"on_{x}", "on_" + x, "%s_done" % x…) n'est pas mort. Reste le cas d'un nom
    vraiment calculé à l'exécution : il ne peut pas être décidé à froid, donc toute définition encore candidate dont un appel
    dynamique (getattr / globals()[…] / import_module à variable) peut atteindre le module est marquée « doubt » au lieu d'être affirmée."""
    if idx.files[rel].lang in ("css", "html"):   # classes / ids / blocs : usage par le nom seulement, jamais affirmé « mort »
        return []
    cand = [d for d in defs if d["kind"] in ("function", "class") and not d["parent"] and not d["used_total"] and not d["internal"]
            and not d["name"].startswith("_") and not entry and not (d["name"] == "main" and idx.files[rel].lang == "c")]
    if not cand:
        return []
    pre, suf = set(), set()
    for f in idx.files.values():
        for m in _DYNLINE.finditer(f.text) if f.text else ():
            pre.update(g for t in _DYNPRE.findall(m.group(0)) for g in t if g)
            suf.update(g for t in _DYNSUF.findall(m.group(0)) for g in t if g)
    dynamic = any(_DYN["python"].search(idx.files[r].text) for r in {rel, *importers} if r in idx.files)   # un nom calculé peut atteindre ce module
    out = []
    for d in cand:
        n = d["name"]
        word, quoted = re.compile(r"(?<![\w$])" + re.escape(n) + r"(?![\w$])"), re.compile(r"""["']""" + re.escape(n) + r"""["']""")
        if any(n.startswith(p) for p in pre) or any(n.endswith(s) for s in suf):
            continue
        if any(n in f.text and (quoted.search(f.text) or (f.lang == "data" and word.search(f.text))) for f in idx.files.values() if f.text):
            continue
        out.append({"name": n, "line": d["line"], "kind": d["kind"], "doubt": dynamic})
    return out


def _diagnostic(idx: ProjectIndex, fi: FileInfo, defs: list, importers: list, link_in, link_out) -> dict:
    """Codes seulement (l'interface les traduit) : risk, ca/ce/instab, role, cycles, dead, long, nodoc, marks, risky, tests."""
    rel = fi.rel
    users, needs = _bfs(rel, link_in), _bfs(rel, link_out)
    hard = lambda m, k: (lambda r: sorted({e[k] for e in m.get(r, []) if e[k] and e["kind"] == "import"}))   # cycles RÉELS : imports de module (les imports différés ne bloquent pas)
    hard_in, hard_out = _bfs(rel, hard(idx.in_by, "src")), _bfs(rel, hard(idx.out_by, "dst"))
    n_imp = sum(len(lv) for lv in users)
    ca, ce = len(link_in(rel)), len(link_out(rel))
    entry = bool(re.search(r"""__name__\s*==\s*["']__main__["']""", fi.text))
    marks, risky, dyn = [], [], []
    for i, ln in enumerate(fi.text.split("\n"), 1):
        if (rx := _DYN.get(fi.lang)) and (m := rx.search(ln)) and not ln.lstrip().startswith(("#", "//", "*")):
            dyn.append({"line": i, "tag": next(g for g in m.groups() if g), "text": ln.strip()})
        if m := _MARK.search(ln):
            marks.append({"line": i, "tag": m.group(1).upper(), "text": m.group(2).strip()})
        if (m := _RISKY.search(ln)) and not ln.lstrip().startswith(("#", "//", "*")):
            risky.append({"line": i, "tag": next(g for g in m.groups() if g).replace(" ", ""), "text": ln.strip()})
    big = [d for d in defs if d["kind"] in ("function", "method") and d.get("end")]
    stem = Path(rel).stem
    return {
        "risk": "none" if not n_imp else "low" if n_imp <= 5 else "medium" if n_imp <= 20 else "high",
        "ca": ca, "ce": ce, "instab": round(100 * ce / (ca + ce)) if ca + ce else 0,
        "role": "entry" if entry else "orphan" if not ca and not ce and not importers else "normal",
        "cycles": sorted({f for lv in hard_in for f in lv} & {f for lv in hard_out for f in lv}),
        "dead": _dead(idx, defs, entry, rel, importers),
        "dyn": dyn,
        "long": sorted(({"name": (d["parent"] + "." if d["parent"] else "") + d["name"], "line": d["line"], "n": d["end"] - d["line"] + 1}
                        for d in big), key=lambda x: -x["n"]),
        "nodoc": [{"name": (d["parent"] + "." if d["parent"] else "") + d["name"], "line": d["line"]} for d in defs
                  if d["kind"] in ("function", "class", "method") and "doc" in d and not d["doc"] and not d["name"].startswith("_") and fi.lang not in ("css", "html")],
        "marks": marks, "risky": risky,
        **_qualite(fi),
        "tests": [r for r, f in idx.files.items() if r != rel and _TESTISH.search(r) and (r in importers or (len(stem) > 3 and stem in f.text))],
    }


# ── Cartographie des modules : un module = le dossier d'un fichier (paquet Python, gabarits, assets…) ────────────────────────
def _mod_of(rel: str) -> str:
    return rel.rsplit("/", 1)[0] if "/" in rel else ""


def _mod_graph(idx: ProjectIndex) -> dict:
    """Graphe des modules du projet, construit une seule fois par index (le cache de l'index le renouvelle) : files (module -> fichiers),
    out / inn (module -> {module lié: {(src, dst)}}), hard (module -> modules importés par import de module), internal (liens dans le module)."""
    g = getattr(idx, "_modg", None)
    if g is not None:
        return g
    files: dict = {}
    for rel in idx.files:
        files.setdefault(_mod_of(rel), []).append(rel)
    out, inn = {m: {} for m in files}, {m: {} for m in files}
    hard, internal = {m: set() for m in files}, {m: set() for m in files}
    for e in idx.edges:
        s, d = e["src"], e["dst"]
        if not d or s == d or e["kind"] not in _LINK_KINDS:
            continue
        ms, md = _mod_of(s), _mod_of(d)
        if ms == md:
            internal[ms].add((s, d))
            continue
        out[ms].setdefault(md, set()).add((s, d))
        inn[md].setdefault(ms, set()).add((s, d))
        if e["kind"] == "import":
            hard[ms].add(md)
    g = idx._modg = {"files": files, "out": out, "inn": inn, "hard": hard, "internal": internal}
    g["all"] = sorted((_mod_summary(idx, g, m) for m in files), key=lambda x: (-(x["ca"] + x["ce"]), x["mod"]))
    return g


def _mod_summary(idx: ProjectIndex, g: dict, m: str) -> dict:
    """Chiffres d'un module : fichiers, lignes, modules utilisés (ce) / utilisateurs (ca), instabilité, liens internes / externes, cohésion."""
    ca, ce = len(g["inn"][m]), len(g["out"][m])
    n_int = len(g["internal"][m])
    n_ext = sum(len(p) for p in g["out"][m].values()) + sum(len(p) for p in g["inn"][m].values())
    return {"mod": m, "n_files": len(g["files"][m]), "n_lines": sum(idx.files[f].lines for f in g["files"][m]), "ca": ca, "ce": ce,
            "instab": round(100 * ce / (ca + ce)) if ca + ce else 0, "internal": n_int, "external": n_ext,
            "cohesion": round(100 * n_int / (n_int + n_ext)) if n_int + n_ext else 0}


def _modules(idx: ProjectIndex, fi: FileInfo) -> dict:
    """Cartographie des modules autour de `fi` (chemins et codes seulement ; l'interface traduit) : self, files, uses, used_by, file_uses,
    file_used_by (modules liés, avec les fichiers concernés), cycles, needs / impact (niveaux de modules), all (tous les modules)."""
    g = _mod_graph(idx)
    rel, mod = fi.rel, _mod_of(fi.rel)

    def view(links, theirs, mine, only=None):
        """links : {module lié: {(src, dst)}} ; theirs / mine : rang (0 = src, 1 = dst) du fichier du module lié / du module affiché ; only : un seul fichier."""
        res = []
        for m, ps in links.items():
            ps = [p for p in ps if only is None or p[mine] == only]
            if ps:
                res.append({"mod": m, "n": len(ps), "files": [{"rel": f, "by": [] if only else sorted({p[mine] for p in ps if p[theirs] == f})}
                                                             for f in sorted({p[theirs] for p in ps})]})
        return sorted(res, key=lambda x: (-x["n"], x["mod"]))
    eo, ei, io, ii = {}, {}, {}, {}
    for ps in g["out"][mod].values():
        for s, d in ps:
            eo.setdefault(s, set()).add(d)
    for ps in g["inn"][mod].values():
        for s, d in ps:
            ei.setdefault(d, set()).add(s)
    for s, d in g["internal"][mod]:
        io.setdefault(s, set()).add(d)
        ii.setdefault(d, set()).add(s)
    hard_out = _bfs(mod, lambda m: sorted(g["hard"].get(m, ())))
    hard_in = _bfs(mod, lambda m: sorted(x for x, s in g["hard"].items() if m in s))
    return {
        "self": _mod_summary(idx, g, mod),
        "files": [{"rel": f, "lines": idx.files[f].lines, "ext_in": len(ei.get(f, ())), "ext_out": len(eo.get(f, ())),
                   "int_in": len(ii.get(f, ())), "int_out": len(io.get(f, ()))} for f in sorted(g["files"][mod])],
        "uses": view(g["out"][mod], 1, 0), "used_by": view(g["inn"][mod], 0, 1),
        "file_uses": view(g["out"][mod], 1, 0, rel), "file_used_by": view(g["inn"][mod], 0, 1, rel),
        "cycles": sorted({m for lv in hard_out for m in lv} & {m for lv in hard_in for m in lv}),
        "needs": _bfs(mod, lambda m: sorted(g["out"].get(m, {}))), "impact": _bfs(mod, lambda m: sorted(g["inn"].get(m, {}))),
        "all": g["all"],
    }


def fiche(root, target, refresh: bool = False) -> dict:
    """Fiche complète de `target` (chemin absolu ou relatif au projet) : voir les clés du dict retourné ci-dessous."""
    idx = get_index(root, refresh)
    t = Path(target)
    rel = (os.path.relpath(t.resolve(), idx.root) if t.is_absolute() else str(t)).replace(os.sep, "/")
    fi = idx.files.get(rel)
    if fi is None:
        return {"rel": rel, "found": False}
    out_edges = idx.out_by.get(rel, [])
    in_edges = idx.in_by.get(rel, [])
    importers = sorted({e["src"] for e in in_edges if e["kind"] in _LINK_KINDS})
    link_out = lambda r: sorted({e["dst"] for e in idx.out_by.get(r, []) if e["dst"] and e["kind"] in _LINK_KINDS})
    link_in = lambda r: sorted({e["src"] for e in idx.in_by.get(r, []) if e["kind"] in _LINK_KINDS})
    defs = _py_defs(idx, fi, importers) if fi.py is not None else _defs_regex(fi)
    if fi.py is None:   # hors Python : usage approximatif par le nom, dans les fichiers liés (un id HTML est utilisé par les CSS / JS que la page charge)
        users = sorted({*importers, *(link_out(rel) if fi.lang == "html" else ())})
        for d in defs:
            word = _word(d["name"], fi.lang)
            used = [{"rel": src, "line": i, "how": "name"} for src in users if d["name"] in idx.files[src].text
                    for i, ln in enumerate(idx.files[src].text.split("\n"), 1) if word.search(ln)]
            d.update({"approx": True, "internal": max(0, len(word.findall(fi.text)) - 1), "used_by": used, "used_total": len(used), "calls_same": [], "calls_other": []})
    already = {e["src"] for e in in_edges}
    mentions = _mentions(idx, rel, already)
    return {
        "rel": rel, "found": True, "lang": fi.lang, "size": fi.size, "lines": fi.lines, "error": fi.error,
        "out": sorted(out_edges, key=lambda e: (e["dst"] is None, e["dst"] or e["label"], e["line"])),
        "inn": sorted(in_edges, key=lambda e: (e["src"], e["line"])),
        "defs": defs, "mentions": mentions,
        "impact": _bfs(rel, link_in),      # niveaux : qui casse si on modifie ce fichier
        "needs": _bfs(rel, link_out),      # niveaux : de quoi ce fichier dépend, directement ou non
        "tree": {"needs": _adjacence(rel, link_out), "impact": _adjacence(rel, link_in)},   # même parcours, en arbre (onglet Arbre)
        "project_files": len(idx.files),
        "diag": _diagnostic(idx, fi, defs, importers, link_in, link_out),
        "modules": _modules(idx, fi),   # cartographie des modules (dossiers) autour du fichier
    }


# ── Exploration à la demande : toutes les utilisations d'UN symbole dans TOUS les fichiers du projet ─────────────────────────
def _word(name: str, lang: str):
    """Le nom comme mot entier ; en CSS / HTML le tiret fait partie du mot (« btn » n'est pas « btn-primary »)."""
    w = r"[\w$-]" if lang in ("css", "html") else r"[\w$]"
    return re.compile(r"(?<!" + w + ")" + re.escape(name) + "(?!" + w + ")")


def _symbol_regexes(name: str, parent: str, lang: str):
    """(motif d'utilisation, motif de chaîne littérale « "nom" » : appel dynamique, getattr, clé d'événement…)."""
    n = re.escape(name)
    word = _word(name, lang).pattern
    use = re.compile((r"\." + n + r"(?![\w$])|\bdef\s+" + n + r"(?![\w$])") if parent and lang != "javascript" else word)
    return use, re.compile(r"""["']""" + n + r"""["']""")


def usages(root, rel: str, name: str, parent: str = "", def_line: int = 0, refresh: bool = False) -> dict:
    """Toutes les occurrences du symbole `name` (défini dans `rel`) dans chaque fichier du projet — lancé SEULEMENT à la demande.

    Retour : {"name", "files": [{"rel", "linked" (le fichier importe/référence `rel`, ou c'est `rel` lui-même),
    "hits": [{"line", "text", "how"}]}], "total", "n_files", "scanned"}. `how` : definition | import | attr | name | string | text.
    Les fichiers liés (import vérifié) passent avant les correspondances « par le nom » (approximatives)."""
    idx = get_index(root, refresh)
    me = idx.files.get(rel)
    lang = me.lang if me else "other"
    use, quoted = _symbol_regexes(name, parent, lang)
    importers = {e["src"] for e in idx.in_by.get(rel, []) if e["kind"] in _LINK_KINDS}
    files, total = [], 0
    for r, fi in idx.files.items():
        if not fi.text or name not in fi.text:
            continue   # pré-filtre : le découpage par ligne ne tourne que pour les fichiers qui contiennent le nom
        py = fi.py
        imp_lines = {i["line"] for i in py["imports"] if any(n == name for n, _a in i["names"])} if py else set()
        attr_lines = {ln for _root, ln in py["attr_by_name"].get(name, [])} if py else set()
        name_lines = set(py["name_refs"].get(name, [])) if py else set()
        hits = []
        for i, ln in enumerate(fi.text.split("\n"), 1):
            is_use, is_str = use.search(ln), quoted.search(ln)
            if not (is_use or is_str):
                continue
            if r == rel and i == def_line:
                how = "definition"
            elif i in imp_lines:
                how = "import"
            elif i in attr_lines:
                how = "attr"
            elif i in name_lines:
                how = "name"
            elif is_use and py is None:
                how = "name"
            elif is_use and ln.lstrip().startswith(("#", "//", "*", "/*")):
                how = "text"
            else:
                how = "string" if is_str and not is_use else "text"
            hits.append({"line": i, "text": ln.strip()[:200], "how": how})
        if hits:
            total += len(hits)
            files.append({"rel": r, "linked": r == rel or r in importers, "hits": hits})
    files.sort(key=lambda f: (f["rel"] != rel, not f["linked"], f["rel"]))
    return {"name": name, "parent": parent, "files": files, "total": total, "n_files": len(files), "scanned": len(idx.files)}
