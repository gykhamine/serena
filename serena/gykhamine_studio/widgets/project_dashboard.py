"""Tableau de bord du projet : statistiques de code + état système, graphiques seaborn,
et schéma de liaison complet (graphe) entre apps / modèles / vues / urls / templates /
formulaires / serializers / admin / commandes / modules tiers.

L'inspection des imports (et donc la détection des modules tiers) se fait directement en
parsant l'AST de chaque fichier .py du projet — pas de regex approximative sur le texte."""
from ..erreurs import signaler_erreur
from ..i18n import t, tf, t_const
from ..ui_icons import tab_label_box
import os, re, sys, ast, math, threading, tempfile
from pathlib import Path
from collections import Counter

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gdk, Gio

from ..config import global_log, set_margins, bind_window_close_controls, _install_failsafe_close_bar, work_subdir
from ..async_utils import run_async, StaleGuard
from .file_panel import IGNORED_DIRS
from ..parser import parse_blocks
from .django_project_utils import find_settings_py

try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# ── Chargement ASYNCHRONE de matplotlib/seaborn ─────────────────────────
# matplotlib (et surtout seaborn, qui traîne pandas/scipy derrière lui) est
# lent à importer (souvent 1 à quelques secondes). Ce module est importé
# dès le lancement de l'app (widgets/__init__.py → app.py, AVANT même que
# la fenêtre ne s'affiche) : un `import matplotlib` en tête de fichier
# bloquait donc tout le démarrage de l'interface le temps que ça charge,
# pour un dashboard que le client n'ouvre pas forcément tout de suite.
# On lance maintenant cet import dans un thread daemon en arrière-plan dès
# que ce module est chargé : l'interface principale peut s'afficher tout
# de suite pendant que matplotlib/seaborn finissent de charger en parallèle.
# `_CHARTS_READY` (Event) permet à qui a besoin des graphiques d'attendre
# la fin du chargement SANS jamais geler l'UI, à condition d'attendre
# depuis un thread de fond (voir _scan_thread ci-dessous, qui tourne déjà
# en arrière-plan) — jamais depuis le thread GTK principal.
plt = None
sns = None
HAS_CHARTS = False
_CHARTS_READY = threading.Event()

def _load_charts_async():
    global plt, sns, HAS_CHARTS
    try:
        import matplotlib
        matplotlib.use("Agg")  # backend hors-écran : ne doit jamais toucher la boucle GTK
        import matplotlib.pyplot as _plt
        import seaborn as _sns
        _sns.set_theme(style="darkgrid")
        plt, sns = _plt, _sns
        HAS_CHARTS = True
    except ImportError:
        HAS_CHARTS = False
    finally:
        _CHARTS_READY.set()

threading.Thread(target=_load_charts_async, daemon=True, name="charts-loader").start()

try:
    import networkx as nx
    HAS_NETWORKX = True
except ImportError:
    HAS_NETWORKX = False

# Toute extension couverte par un parseur (Python/Django) ou par
# _GENERIC_PATTERNS ci-dessous est analysée — la liste est dérivée
# dynamiquement de _GENERIC_PATTERNS plus bas (voir fin du fichier de
# patterns) pour ne jamais désynchroniser les deux.
CODE_EXTENSIONS = {".py"}
DEBUG_RE = re.compile(r"^\s*DEBUG\s*=\s*(\w+)", re.MULTILINE)
DB_ENGINE_RE = re.compile(r"['\"]ENGINE['\"]\s*:\s*['\"]([\w\.]+)['\"]")
INSTALLED_APPS_RE = re.compile(r"INSTALLED_APPS\s*=\s*\[(.*?)\]", re.DOTALL)

# Utilisé seulement si sys.stdlib_module_names est indisponible (Python < 3.10)
_FALLBACK_STDLIB = {
    "os", "sys", "re", "json", "math", "time", "datetime", "collections", "itertools",
    "functools", "pathlib", "subprocess", "threading", "asyncio", "logging", "typing",
    "abc", "io", "socket", "sqlite3", "hashlib", "uuid", "random", "string", "copy",
    "shutil", "tempfile", "unittest", "traceback", "argparse", "enum", "dataclasses",
    "csv", "xml", "html", "http", "urllib", "email", "base64", "struct", "pickle",
    "zipfile", "tarfile", "gzip", "inspect", "importlib", "contextlib", "warnings",
    "decimal", "fractions", "statistics", "queue", "multiprocessing", "signal", "ast",
}

# Types de nœuds affichés dans le schéma de liaison (ordre = ordre de la légende)
GRAPH_NODE_STYLE = {
    "company":    {"color": "#2F4858", "label": "Entreprise",       "size": 420},
    "app":        {"color": "#4C72B0", "label": "App",              "size": 260},
    "model":      {"color": "#DD8452", "label": "Modèle",           "size": 90},
    "view":       {"color": "#55A868", "label": "Vue",              "size": 90},
    "url":        {"color": "#C44E52", "label": "URL",              "size": 70},
    "template":   {"color": "#8172B2", "label": "Template",         "size": 70},
    "form":       {"color": "#9B8431", "label": "Formulaire",       "size": 80},
    "serializer": {"color": "#64B5CD", "label": "Serializer",       "size": 80},
    "admin":      {"color": "#937860", "label": "Admin",            "size": 80},
    "command":    {"color": "#DA8BC3", "label": "Commande manage",  "size": 80},
    "django":     {"color": "#8C8C8C", "label": "Django (core)",    "size": 180},
    "tierce":     {"color": "#B4B400", "label": "Module tiers",     "size": 140},
    "permission": {"color": "#B22222", "label": "Droit / Permission", "size": 60},
    "group":      {"color": "#2E8B57", "label": "Groupe",          "size": 60},
    "action":     {"color": "#D2A441", "label": "Action",          "size": 50},
    # Éléments génériques (tous langages hors Python/Django)
    "gclass":       {"color": "#E07A5F", "label": "Classe (autre langage)",  "size": 80},
    "gfunction":    {"color": "#3D8C8C", "label": "Fonction (autre langage)","size": 55},
    "gimport_local":{"color": "#81B29A", "label": "Import local (autre langage)", "size": 65},
    "gimport_ext":  {"color": "#F2CC8F", "label": "Import externe (autre langage)", "size": 65},
    "gfile":        {"color": "#B0A8B9", "label": "Fichier résolu (autre langage)", "size": 55},
}

# Plafond d'AFFICHAGE du schéma de liaison : au plus ce nombre de nœuds (et de liens) sont tracés autour de la
# racine courante ; le graphe complet reste construit en arrière-plan, rien n'est ignoré (voir _graph_view).
GRAPH_MAX_NODES = 2000


# ═══════════════════════════════════════════════════════════════════════
#  ANALYSE STATIQUE — parsing AST direct (imports, models, vues, urls, ...)
# ═══════════════════════════════════════════════════════════════════════

def _unparse(node) -> str:
    try:
        return ast.unparse(node)
    except Exception:
        return ""


def _meta_model(class_node) -> str:
    """Cherche, dans le corps d'une classe Form/Serializer, une sous-classe
    ``Meta`` avec ``model = NomDuModele`` et retourne ce nom (ou '' si absent).
    Sert à relier Formulaire/Serializer → Modèle dans le schéma de liaison."""
    for child in class_node.body:
        if isinstance(child, ast.ClassDef) and child.name == "Meta":
            for stmt in child.body:
                if isinstance(stmt, ast.Assign):
                    for target in stmt.targets:
                        if isinstance(target, ast.Name) and target.id == "model":
                            return _unparse(stmt.value)
    return ""


def _app_for_file(fpath: Path, project_root: Path, django_apps: set) -> str:
    """Rattache un fichier à l'app Django la plus proche (dossier connu contenant
    apps.py/models.py), sinon retombe sur le premier segment du chemin relatif."""
    try:
        parts = fpath.relative_to(project_root).parts
    except Exception:
        return "?"
    for part in parts:
        if part in django_apps:
            return part
    return parts[0] if parts else "?"


def _model_relations(class_node) -> list:
    """Cherche dans le corps d'un modèle les champs ForeignKey/OneToOneField/
    ManyToManyField et retourne les noms de modèles cibles référencés — pour
    relier un modèle aux autres entités auxquelles il est lié."""
    rel_fields = {"ForeignKey", "OneToOneField", "ManyToManyField"}
    targets = []
    for stmt in class_node.body:
        value = None
        if isinstance(stmt, ast.Assign):
            value = stmt.value
        elif isinstance(stmt, ast.AnnAssign):
            value = stmt.value
        if not isinstance(value, ast.Call):
            continue
        fname = value.func.attr if isinstance(value.func, ast.Attribute) else (
            value.func.id if isinstance(value.func, ast.Name) else None)
        if fname not in rel_fields or not value.args:
            continue
        arg0 = value.args[0]
        target = None
        if isinstance(arg0, ast.Constant) and isinstance(arg0.value, str):
            target = arg0.value
        elif isinstance(arg0, ast.Name):
            target = arg0.id
        elif isinstance(arg0, ast.Attribute):
            target = arg0.attr
        if target and target != "self":
            targets.append(target.split(".")[-1])
    return targets


def _view_extra(node, is_class: bool) -> dict:
    """Analyse une vue (classe ou fonction) pour en extraire les modèles utilisés,
    les droits/permissions requis, les groupes vérifiés, et une action déduite —
    pour densifier le schéma avec Vue → Modèle / Droit / Groupe / Action."""
    model_refs, permission_refs, group_refs = set(), [], []
    decorator_texts = [_unparse(d) for d in getattr(node, "decorator_list", [])]

    if is_class:
        bases_txt = " ".join(_unparse(b) for b in node.bases)
        for mixin, label in (("LoginRequiredMixin", "Connexion requise"),
                              ("PermissionRequiredMixin", "Permission requise"),
                              ("UserPassesTestMixin", t("widgets/project_dashboard.py:v:197:54"))):
            if mixin in bases_txt:
                permission_refs.append(label)
        for stmt in node.body:
            if isinstance(stmt, ast.Assign):
                for target in stmt.targets:
                    if not isinstance(target, ast.Name):
                        continue
                    if target.id in ("model",):
                        val = _unparse(stmt.value).split(".")[-1]
                        if val: model_refs.add(val)
                    elif target.id == "queryset":
                        m = re.search(r"([A-Z]\w*)\.objects", _unparse(stmt.value))
                        if m: model_refs.add(m.group(1))
                    elif target.id in ("permission_required", "permission_classes"):
                        permission_refs.append(_unparse(stmt.value).strip("'\"[]"))
                    elif target.id in ("allowed_groups", "group_required"):
                        group_refs.append(_unparse(stmt.value).strip("'\"[]"))
        action = {
            "ListView": "Liste", "CreateView": "Création", "UpdateView": "Modification",
            "DeleteView": "Suppression", "DetailView": "Détail", "FormView": "Formulaire",
        }.get(next((b for b in [_unparse(x) for x in node.bases] if b in (
            "ListView", "CreateView", "UpdateView", "DeleteView", "DetailView", "FormView")), None), "Vue personnalisée")
    else:
        for dec in decorator_texts:
            if "login_required" in dec:
                permission_refs.append("Connexion requise")
            elif dec.startswith("permission_required("):
                permission_refs.append(dec[len("permission_required("):-1].strip("'\""))
            elif dec.startswith("user_passes_test("):
                permission_refs.append(t("widgets/project_dashboard.py:v:227:39"))
            elif dec.startswith("group_required("):
                group_refs.append(dec[len("group_required("):-1].strip("'\""))
        for sub in ast.walk(node):
            if isinstance(sub, ast.Attribute) and sub.attr == "objects" and isinstance(sub.value, ast.Name):
                model_refs.add(sub.value.id)
            if isinstance(sub, ast.Call) and "groups" in _unparse(sub.func):
                for kw in sub.keywords:
                    if isinstance(kw.value, ast.Constant) and isinstance(kw.value.value, str):
                        group_refs.append(kw.value.value)
                for a in sub.args:
                    if isinstance(a, ast.Constant) and isinstance(a.value, str):
                        group_refs.append(a.value)
        name_l = node.name.lower()
        if name_l.startswith(("list", "index")): action = "Liste"
        elif name_l.startswith(("create", "add", "new")): action = t("widgets/project_dashboard.py:v:242:67")
        elif name_l.startswith(("update", "edit")): action = "Modification"
        elif name_l.startswith(("delete", "remove")): action = "Suppression"
        elif name_l.startswith(("detail", "show", "view")): action = t("widgets/project_dashboard.py:v:245:69")
        else: action = "Action"

    return {
        "model_refs": sorted(model_refs),
        "permission_refs": sorted(set(permission_refs)),
        "group_refs": sorted(set(group_refs)),
        "action": action,
    }


def _analyze_python_file(content: str, fpath: Path) -> dict:
    """Parse un fichier .py via `ast` et en extrait : imports, modèles, vues,
    formulaires, serializers, enregistrements admin, routes d'URL, templates référencés.
    C'est une inspection directe de l'arbre syntaxique, pas une regex sur le texte."""
    out = {
        "imports": [], "models": [], "views": [], "forms": [], "serializers": [],
        "admin_registrations": [], "urls": [], "templates_referenced": [],
    }
    try:
        tree = ast.parse(content, filename=str(fpath))
    except Exception:
        return out

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                out["imports"].append(alias.name.split(".")[0])

        elif isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:
                out["imports"].append(node.module.split(".")[0])

        elif isinstance(node, ast.ClassDef):
            bases = [_unparse(b) for b in node.bases]
            base_text = " ".join(bases)
            if any("View" in b for b in bases):
                out["views"].append({"name": node.name, "kind": "class", **_view_extra(node, is_class=True)})
            elif "models.Model" in base_text or re.search(r"(^|\.)Model$", base_text):
                out["models"].append({"name": node.name, "relations": _model_relations(node)})
            elif "Serializer" in base_text:
                out["serializers"].append({"name": node.name, "meta_model": _meta_model(node)})
            elif "forms." in base_text or re.search(r"\bForm\b", base_text):
                out["forms"].append({"name": node.name, "meta_model": _meta_model(node)})
            # Décorateur @admin.register(Model)
            for dec in node.decorator_list:
                dec_txt = _unparse(dec)
                m = re.match(r"admin\.register\((.*)\)", dec_txt)
                if m:
                    for arg in m.group(1).split(","):
                        arg = arg.strip()
                        if arg:
                            out["admin_registrations"].append(arg)

        elif isinstance(node, ast.FunctionDef):
            if node.args.args and node.args.args[0].arg == "request":
                out["views"].append({"name": node.name, "kind": "function", **_view_extra(node, is_class=False)})

        elif isinstance(node, ast.Call):
            fname = None
            if isinstance(node.func, ast.Name):
                fname = node.func.id
            elif isinstance(node.func, ast.Attribute):
                fname = node.func.attr
            func_full = _unparse(node.func)

            if fname in ("path", "re_path") and node.args:
                route, view_expr, name = None, None, None
                a0 = node.args[0]
                if isinstance(a0, ast.Constant) and isinstance(a0.value, str):
                    route = a0.value
                if len(node.args) > 1:
                    view_expr = _unparse(node.args[1])
                for kw in node.keywords:
                    if kw.arg == "name" and isinstance(kw.value, ast.Constant):
                        name = kw.value.value
                out["urls"].append({"route": route, "view_expr": view_expr, "name": name})

            elif fname == "render" and len(node.args) > 1:
                a1 = node.args[1]
                if isinstance(a1, ast.Constant) and isinstance(a1.value, str):
                    out["templates_referenced"].append(a1.value)

            elif func_full == "admin.site.register" and node.args:
                for arg in node.args[:1]:
                    txt = _unparse(arg)
                    if txt:
                        out["admin_registrations"].append(txt)

        elif isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in ("template_name",):
                    if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str):
                        out["templates_referenced"].append(node.value.value)

    return out


# ═══════════════════════════════════════════════════════════════════════
#  ANALYSE GÉNÉRIQUE — regex multi-langage (JS/TS, C/C++/Obj-C, C#, Java,
#  Kotlin, Go, Rust, PHP, Ruby, Lua, Swift, Dart, Perl, Scala, R, PowerShell,
#  Shell, CSS, HTML/Jinja, SQL, Vue…)
#
# Chaque pattern est un tuple (type, regex) :
#   - "function"/"class" : groupe 1 = nom. Pour "class", un groupe 2 optionnel
#     capture la classe/l'interface parente (héritage) quand le langage le permet.
#   - "import_local" / "import_ext" : le langage permet de distinguer
#     syntaxiquement un import local (chemin relatif, guillemets, etc.) d'un
#     import externe (paquet/lib tierce) — groupe 1 = chemin/nom.
#   - "import" : ambigu selon la seule syntaxe (ex: `import pkg.Class` en Java) —
#     classé a posteriori en local/externe via _classify_generic_import().
# ═══════════════════════════════════════════════════════════════════════

_GENERIC_PATTERNS = {
    # JavaScript / TypeScript
    ".js": [
        ("function", re.compile(r"^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*\(", re.M)),
        ("function", re.compile(r"^\s*(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?(?:function|\([^)]*\)\s*=>|\w+\s*=>)", re.M)),
        ("class",    re.compile(r"^\s*(?:export\s+)?(?:default\s+)?class\s+(\w+)(?:\s+extends\s+([\w.]+))?", re.M)),
        ("import_local", re.compile(r"""(?:import\s+(?:[\w*{}\s,]+from\s+)?|require\(\s*)["'](\.[^"']+)["']""")),
        ("import_ext",   re.compile(r"""(?:import\s+(?:[\w*{}\s,]+from\s+)?|require\(\s*)["']([^"'.][^"']*)["']""")),
    ],
    ".jsx": [], ".ts": [], ".tsx": [], ".mjs": [], ".cjs": [],
    # C / C++ / Objective-C
    ".c": [
        ("function", re.compile(r"^\s*(?:static\s+|inline\s+|extern\s+)?(?:void|int|char|float|double|bool|auto|unsigned|signed|long|short|size_t|uint\d+_t|int\d+_t|struct\s+\w+)\s+\**\s*(\w+)\s*\(", re.M)),
        ("class",    re.compile(r"^\s*(?:typedef\s+)?(?:struct|union|enum)\s+(\w+)\s*\{", re.M)),
        ("import_local", re.compile(r'#\s*include\s*"([^"]+)"', re.M)),
        ("import_ext",   re.compile(r"#\s*include\s*<([^>]+)>", re.M)),
    ],
    ".cpp": [
        ("function", re.compile(r"^\s*(?:(?:static|inline|virtual|explicit|constexpr|override)\s+)*(?:\w+(?:::\w+)*\s+)+\**\s*(\w+)\s*\(", re.M)),
        ("class",    re.compile(r"^\s*(?:typedef\s+)?(?:class|struct)\s+(\w+)(?:\s*(?:final\s*)?:\s*(?:public|private|protected)?\s*([\w:]+))?", re.M)),
        ("class",    re.compile(r"^\s*(?:union|enum(?:\s+class)?)\s+(\w+)", re.M)),
        ("namespace",re.compile(r"^\s*namespace\s+(\w+)\s*\{", re.M)),
        ("import_local", re.compile(r'#\s*include\s*"([^"]+)"', re.M)),
        ("import_ext",   re.compile(r"#\s*include\s*<([^>]+)>", re.M)),
    ],
    ".h": [], ".hpp": [], ".cc": [], ".cxx": [], ".hxx": [],
    # Objective-C / Objective-C++
    ".m": [
        ("function", re.compile(r"^\s*[-+]\s*\([\w\s*<>,]+\)\s*(\w+)", re.M)),
        ("class",    re.compile(r"@interface\s+(\w+)\s*(?::\s*(\w+))?", re.M)),
        ("class",    re.compile(r"@implementation\s+(\w+)", re.M)),
        ("import_local", re.compile(r'#\s*import\s*"([^"]+)"', re.M)),
        ("import_ext",   re.compile(r"#\s*import\s*<([^>]+)>", re.M)),
    ],
    ".mm": [],
    # Shell / Bash / Dockerfile / Makefile
    ".sh": [
        ("function", re.compile(r"^\s*(\w[\w_-]*)\s*\(\)\s*\{", re.M)),
        ("function", re.compile(r"^\s*function\s+(\w[\w_-]*)\s*(?:\(\))?\s*\{", re.M)),
        ("control",  re.compile(r"^\s*(if|for|while|until|case)\b", re.M)),
        ("import_local", re.compile(r"^\s*(?:source|\.)\s+[\"']?([./~][\w./-]*)[\"']?", re.M)),
    ],
    ".bash": [], ".zsh": [], ".fish": [], ".ps1": [
        ("function", re.compile(r"^\s*function\s+([\w-]+)", re.M)),
        ("import", re.compile(r"^\s*Import-Module\s+[\"']?([\w.:/\\-]+)[\"']?", re.M)),
    ],
    # CSS / SCSS
    ".css": [
        ("rule",     re.compile(r"^([\.\#][\w\-\.#\[\]:>~\s,]+)\s*\{", re.M)),
        ("at_rule",  re.compile(r"^(@[\w-]+[^{]*)\s*\{", re.M)),
        ("import",   re.compile(r"""@import\s+(?:url\(\s*)?["']?([^"'();]+)["']?\)?""", re.M)),
    ],
    ".scss": [], ".sass": [], ".less": [],
    # HTML / Jinja / Vue
    ".html": [
        ("block",    re.compile(r"\{%-?\s*block\s+(\w+)", re.M)),
        ("script",   re.compile(r"<script([^>]*)>", re.M)),
        ("style",    re.compile(r"<style([^>]*)>", re.M)),
        ("import_local", re.compile(r'\{%-?\s*(?:extends|include)\s+["\']([^"\']+)["\']', re.M)),
    ],
    ".jinja": [], ".jinja2": [], ".htm": [], ".xhtml": [],
    ".vue": [],  # composé (template+script+style) : voir fusion ci-dessous
    # SQL
    ".sql": [
        ("function", re.compile(r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?FUNCTION\s+(\w+)", re.M | re.I)),
        ("procedure",re.compile(r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?PROCEDURE\s+(\w+)", re.M | re.I)),
        ("table",    re.compile(r"^\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?(\w+)", re.M | re.I)),
        ("view",     re.compile(r"^\s*CREATE\s+(?:OR\s+REPLACE\s+)?VIEW\s+(\w+)", re.M | re.I)),
    ],
    ".mysql": [], ".pgsql": [],
    # Java / Kotlin / Scala
    ".java": [
        ("class",    re.compile(r"^\s*(?:public\s+|private\s+|protected\s+|abstract\s+|final\s+)*(?:class|interface|enum|record)\s+(\w+)(?:\s+extends\s+([\w.]+))?", re.M)),
        ("function", re.compile(r"^\s*(?:public|private|protected|static|final|native|synchronized|abstract|transient)[\w\s<>,\[\]]+\s+(\w+)\s*\(", re.M)),
        ("import",   re.compile(r"^\s*import\s+(?:static\s+)?([\w.]+?)(?:\.\*)?\s*;", re.M)),
    ],
    ".kt": [
        ("class",    re.compile(r"^\s*(?:data\s+|sealed\s+|abstract\s+|open\s+)?class\s+(\w+)(?:\s*:\s*([\w.]+))?", re.M)),
        ("function", re.compile(r"^\s*(?:suspend\s+)?fun\s+(\w+)\s*\(", re.M)),
        ("import",   re.compile(r"^\s*import\s+([\w.]+)", re.M)),
    ],
    ".kts": [],
    ".scala": [
        ("class",    re.compile(r"^\s*(?:case\s+)?(?:class|object|trait)\s+(\w+)(?:\s+extends\s+([\w.]+))?", re.M)),
        ("function", re.compile(r"^\s*(?:private\s+|protected\s+|final\s+)?def\s+(\w+)\s*[(\[]", re.M)),
        ("import",   re.compile(r"^\s*import\s+([\w.]+)", re.M)),
    ],
    # Go
    ".go": [
        ("function", re.compile(r"^\s*func\s+(?:\(\w+\s+\*?\w+\)\s+)?(\w+)\s*\(", re.M)),
        ("class",    re.compile(r"^\s*type\s+(\w+)\s+(?:struct|interface)\s*\{", re.M)),
        ("import",   re.compile(r'^\s*(?:import\s+)?"([\w./-]+)"\s*$', re.M)),
    ],
    # Rust
    ".rs": [
        ("function", re.compile(r"^\s*(?:pub\s+)?(?:async\s+)?fn\s+(\w+)\s*[(<]", re.M)),
        ("class",    re.compile(r"^\s*(?:pub\s+)?(?:struct|enum|trait)\s+(\w+)", re.M)),
        ("import",   re.compile(r"^\s*use\s+([\w:]+)", re.M)),
    ],
    # PHP
    ".php": [
        ("function", re.compile(r"^\s*(?:public\s+|private\s+|protected\s+|static\s+)*function\s+(\w+)\s*\(", re.M)),
        ("class",    re.compile(r"^\s*(?:abstract\s+|final\s+)?(?:class|interface|trait|enum)\s+(\w+)(?:\s+extends\s+([\w\\]+))?", re.M)),
        ("import_local", re.compile(r'(?:require|include)(?:_once)?\s*\(?\s*["\']([^"\']+)["\']', re.M)),
        ("import",       re.compile(r"^\s*use\s+([\w\\]+)", re.M)),
    ],
    # Ruby
    ".rb": [
        ("function", re.compile(r"^\s*def\s+(?:self\.)?(\w+)", re.M)),
        ("class",    re.compile(r"^\s*class\s+(\w+)(?:\s*<\s*([\w:]+))?", re.M)),
        ("module",   re.compile(r"^\s*module\s+(\w+)", re.M)),
        ("import_local", re.compile(r'require_relative\s+["\']([^"\']+)["\']', re.M)),
        ("import",       re.compile(r'^\s*require\s+["\']([^"\']+)["\']', re.M)),
    ],
    ".erb": [],
    # Lua
    ".lua": [
        ("function", re.compile(r"^\s*(?:local\s+)?function\s+(\w[\w.]*)\s*\(", re.M)),
        ("function", re.compile(r"^\s*(?:local\s+)?(\w+)\s*=\s*function\s*\(", re.M)),
        ("import",   re.compile(r'require\(\s*["\']([^"\']+)["\']\s*\)', re.M)),
    ],
    # Swift
    ".swift": [
        ("function", re.compile(r"^\s*(?:public\s+|private\s+|internal\s+|fileprivate\s+|open\s+)?(?:override\s+)?func\s+(\w+)", re.M)),
        ("class",    re.compile(r"^\s*(?:public\s+|private\s+|internal\s+)?(?:class|struct|enum|protocol|extension)\s+(\w+)(?:\s*:\s*([\w]+))?", re.M)),
        ("import",   re.compile(r"^\s*import\s+(\w+)", re.M)),
    ],
    # C#
    ".cs": [
        ("class",    re.compile(r"^\s*(?:public\s+|private\s+|internal\s+|protected\s+|abstract\s+|sealed\s+|static\s+|partial\s+)*(?:class|interface|struct|enum|record)\s+(\w+)(?:\s*:\s*([\w.<>]+))?", re.M)),
        ("function", re.compile(r"^\s*(?:public|private|protected|internal|static|virtual|override|async)[\w\s<>,\[\]]+\s+(\w+)\s*\(", re.M)),
        ("import",   re.compile(r"^\s*using\s+(?:static\s+)?([\w.]+)\s*;", re.M)),
    ],
    # Dart
    ".dart": [
        ("class",    re.compile(r"^\s*(?:abstract\s+)?class\s+(\w+)(?:\s+extends\s+([\w<>]+))?", re.M)),
        ("function", re.compile(r"^\s*(?:static\s+)?(?:Future<[\w<>,\s]+>|void|int|double|String|bool|var|dynamic|[\w<>]+)\s+(\w+)\s*\(", re.M)),
        ("import_local", re.compile(r"""import\s+["'](\.[^"']+|(?!package:|dart:)[\w/-]+\.dart)["']""", re.M)),
        ("import_ext",   re.compile(r"""import\s+["'](?:package:|dart:)([^"'/]+)""", re.M)),
    ],
    # Perl
    ".pl": [
        ("function", re.compile(r"^\s*sub\s+(\w+)", re.M)),
        ("import",   re.compile(r"^\s*use\s+([\w:]+)", re.M)),
    ],
    ".pm": [],
    # R
    ".r": [
        ("function", re.compile(r"^\s*[\"']?(\w+)[\"']?\s*(?:<-|=)\s*function\s*\(", re.M)),
        ("import",   re.compile(r"^\s*(?:library|require)\(\s*[\"']?([\w.]+)[\"']?\s*\)", re.M)),
    ],
}

# Propager les patterns identiques pour les alias d'extension
_ALIAS = {
    ".jsx": ".js", ".ts": ".js", ".tsx": ".js", ".mjs": ".js", ".cjs": ".js",
    ".h": ".c",
    ".hpp": ".cpp", ".cc": ".cpp", ".cxx": ".cpp", ".hxx": ".cpp",
    ".mm": ".m",
    ".bash": ".sh", ".zsh": ".sh", ".fish": ".sh",
    ".scss": ".css", ".sass": ".css", ".less": ".css",
    ".jinja": ".html", ".jinja2": ".html", ".htm": ".html", ".xhtml": ".html",
    ".mysql": ".sql", ".pgsql": ".sql",
    ".kts": ".kt",
    ".erb": ".rb",
    ".pm": ".pl",
    ".R": ".r",
}
for _alias, _src in _ALIAS.items():
    if not _GENERIC_PATTERNS.get(_alias):
        _GENERIC_PATTERNS[_alias] = _GENERIC_PATTERNS.get(_src, [])

# Le Vue SFC (.vue) mélange <template> (HTML/Jinja-like), <script> (JS/TS) et
# <style> (CSS) dans le même fichier : les 3 jeux de patterns s'appliquent
# directement sur le contenu brut (les balises délimitent naturellement les
# zones, une regex ancrée en ^ni ne dépend pas de savoir dans quelle section
# elle se trouve).
_GENERIC_PATTERNS[".vue"] = _GENERIC_PATTERNS[".html"] + _GENERIC_PATTERNS[".js"]

# Extensions "spéciales" identifiées par nom de fichier plutôt que suffixe
_SPECIAL_FILENAMES = {
    "Dockerfile": ".sh", "Makefile": ".sh", "Rakefile": ".rb", "Gemfile": ".rb",
    "CMakeLists.txt": ".sh",
}

# CODE_EXTENSIONS couvre maintenant .py + toutes les extensions avec des
# patterns génériques réellement définis (pas les alias vides fusionnés).
CODE_EXTENSIONS |= {ext for ext, pats in _GENERIC_PATTERNS.items() if pats}
CODE_EXTENSIONS.add(".html")  # toujours scanné pour templates_all même sans pattern


def _classify_generic_import(raw: str, local_names: set) -> str:
    """Classe un import ambigu (ni #include<>/"" ni chemin relatif explicite)
    en 'local' (référence un dossier/module du projet) ou 'ext' (bibliothèque
    tierce / stdlib du langage), par comparaison du premier segment avec les
    noms de dossiers du projet (local_names)."""
    r = (raw or "").strip()
    if not r:
        return "ext"
    if r.startswith((".", "/", "~/")):
        return "local"
    top = re.split(r"[./:\\]", r)[0].lower()
    if top in local_names:
        return "local"
    return "ext"


def _resolve_generic_local_target(raw: str, source_file_rel: str, project_root: Path) -> str | None:
    """Tente de résoudre un import/require/include LOCAL (chemin relatif
    explicite comme './utils' ou '../lib/foo', ou identifiant façon paquet
    comme 'com.example.Foo' / 'engine::calculs') vers un FICHIER RÉEL du
    projet — pour que le graphe de dépendances relie l'import à sa vraie
    cible au lieu de s'arrêter à un nœud isolé (comme le fait déjà la
    résolution Python/Django pour les modèles, formulaires, etc.).

    100% lecture seule : uniquement des tests d'existence sur le disque,
    jamais de lecture/écriture de contenu. Retourne le chemin relatif
    (POSIX, str) du fichier trouvé, ou None si rien de concluant — dans ce
    cas l'appelant retombe sur un lien vers le dossier du projet concerné,
    s'il y en a un (voir _build_link_graph)."""
    r = (raw or "").strip()
    if not r:
        return None

    source_dir = (project_root / source_file_rel).parent

    if r.startswith("~/"):
        candidate_root = project_root / r[2:]
    elif r.startswith("/"):
        candidate_root = project_root / r.lstrip("/")
    elif r.startswith(("./", "../")):
        candidate_root = source_dir / r
    else:
        # Identifiant façon paquet (Java/Kotlin/C#/Rust/Go/Lua/R/PowerShell…) :
        # les séparateurs de paquet deviennent des séparateurs de dossier.
        pkg_path = re.sub(r"::|\\", "/", r).replace(".", "/")
        candidate_root = project_root / pkg_path.strip("/")

    candidates = [candidate_root]
    if candidate_root.suffix == "":
        for ext in CODE_EXTENSIONS:
            candidates.append(candidate_root.with_name(candidate_root.name + ext))
        for idx_name in ("index", "mod", "__init__", "main"):
            for ext in CODE_EXTENSIONS:
                candidates.append(candidate_root / f"{idx_name}{ext}")

    try:
        root_resolved = project_root.resolve()
    except Exception:
        return None

    for cand in candidates:
        try:
            resolved = cand.resolve()
            resolved.relative_to(root_resolved)  # doit rester DANS le projet
        except Exception:
            continue
        if resolved.is_file():
            try:
                return resolved.relative_to(root_resolved).as_posix()
            except Exception:
                continue
    return None


def _analyze_generic_file(content: str, ext: str, local_names: set = frozenset()) -> dict:
    """Analyse un fichier source non-Python via regex : extrait fonctions, classes
    (avec classe parente si détectable), structures de contrôle, règles CSS,
    et imports/dépendances (classés local vs externe).  Retourne un dict unifié
    utilisable directement par _collect_project_stats pour tout langage."""
    out: dict = {
        "functions": [], "classes": [], "controls": [],
        "rules": [], "at_rules": [], "namespaces": [],
        "procedures": [], "tables": [], "sql_views": [],
        "modules": [], "blocks": [],
        "class_bases": {},        # nom classe -> nom classe/interface parente
        "imports_local": [],      # imports résolus vers le projet lui-même
        "imports_ext": [],        # imports vers une lib tierce / stdlib
    }
    patterns = _GENERIC_PATTERNS.get(ext, [])
    seen: set[tuple] = set()
    for kind, rx in patterns:
        for m in rx.finditer(content):
            try:
                raw = m.group(1).strip()
            except IndexError:
                raw = m.group(0).strip()
            base = None
            if kind == "class":
                try:
                    if m.lastindex and m.lastindex >= 2 and m.group(2):
                        base = m.group(2).strip()
                except IndexError:
                    base = None
            # Pour script/style HTML : extraire src= ou un label lisible
            if kind == "script":
                src_m = re.search(r'src=["\']([^"\']+)["\']', raw)
                name = src_m.group(1).split("/")[-1] if src_m else ("<script>" if not raw else f"<script {raw[:30]}>")
            elif kind == "style":
                name = raw if raw else "<style>"
            else:
                name = raw
            if not name or (kind, name) in seen:
                continue
            seen.add((kind, name))
            if kind == "function":
                out["functions"].append(name)
            elif kind == "class":
                out["classes"].append(name)
                if base and base != name:
                    out["class_bases"][name] = base
            elif kind == "control":
                out["controls"].append(name)
            elif kind == "namespace":
                out["namespaces"].append(name)
            elif kind == "module":
                out["modules"].append(name)
            elif kind == "rule":
                out["rules"].append(name)
            elif kind == "at_rule":
                out["at_rules"].append(name)
            elif kind == "procedure":
                out["procedures"].append(name)
            elif kind == "table":
                out["tables"].append(name)
            elif kind == "view":
                out["sql_views"].append(name)
            elif kind in ("block", "script", "style"):
                out["blocks"].append(name)
            elif kind == "import_local":
                out["imports_local"].append(name)
            elif kind == "import_ext":
                out["imports_ext"].append(name)
            elif kind == "import":
                bucket = "imports_local" if _classify_generic_import(name, local_names) == "local" else "imports_ext"
                out[bucket].append(name)
    return out


def _extract_generic_calls(content: str, ext: str, file_path: str, known_names: set) -> list:
    """Détecte des appels/références entre fonctions et classes CONNUES du même
    fichier, en s'appuyant sur le découpage en blocs déjà utilisé par l'éditeur
    de blocs (parse_blocks, robuste par langage — pas une regex approximative
    sur tout le fichier) : pour chaque bloc fonction/classe, on cherche dans son
    corps les autres noms connus référencés comme identifiants.  Retourne une
    liste de tuples (appelant, appelé). Portée volontairement limitée au même
    fichier : un vrai graphe d'appels inter-fichiers demanderait une résolution
    de symboles complète (imports, alias, portée) hors de portée d'une analyse
    statique légère par regex."""
    if not known_names or len(known_names) > 400:
        return []
    try:
        blocks = parse_blocks(content, file_path)
    except Exception:
        return []
    name_res = {n: re.compile(r"\b" + re.escape(n) + r"\b") for n in known_names if n.isidentifier()}
    calls = []
    for b in blocks:
        if b.get("type") not in ("function", "class"):
            continue
        caller = (b.get("name") or "").strip()
        if not caller or caller not in known_names:
            continue
        body = b.get("code", "")
        for name, rx in name_res.items():
            if name == caller:
                continue
            if rx.search(body):
                calls.append((caller, name))
    return calls


# Les 5 onglets du tableau de bord — l'ordre est l'index passé à _set_tab().
_DASHBOARD_TABS = [
    ("folder-symbolic",              "Projet"),
    ("view-grid-symbolic",           "Éléments"),
    ("package-x-generic-symbolic",   "Modules"),
    ("computer-symbolic",            "Système"),
    ("network-wired-symbolic",       "Schéma"),
]


class ProjectDashboardDialog(Gtk.Window):
    """Fenêtre affichant un tableau de bord complet : code du projet, noms détaillés de
    tous les éléments Django, état système, graphiques, et schéma de liaison complet."""

    def __init__(self, parent, project_root, show_toast=None, on_open_in_editor=None):
        super().__init__(title=t("widgets/project_dashboard.py:647:32"))
        self.set_transient_for(parent)
        self.set_default_size(920, 760)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        # La fenêtre construit sa propre Adw.HeaderBar juste en dessous : sans
        # set_decorated(False), GTK affiche EN PLUS sa barre de titre système
        # avec le même texte -> double titre superposé.
        self.set_decorated(False)
        self.set_resizable(True)
        self.add_css_class("rounded-dialog")
        self.project_root = Path(project_root) if project_root else None
        self.show_toast = show_toast or (lambda msg: None)
        self.on_open_in_editor = on_open_in_editor
        self._tmp_files = []
        self._graph_png_path = None
        # Position pixel (espace image, origine haut-gauche) de chaque nœud du
        # schéma de liaison + métadonnées, pour le clic sur nœud (voir
        # _chart_link_graph / _on_graph_clicked).
        self._graph_node_px = {}
        self._graph_img_size = (0, 0)
        self._graph_node_meta = {}
        self._link_graph = None      # graphe COMPLET (jamais tronqué) ; l'affichage n'en trace qu'un aperçu
        self._graph_holder = None    # conteneur GTK du schéma affiché (remplacé à chaque changement de focus)
        self._graph_crumb = None     # fil d'Ariane : où l'on se trouve dans la hiérarchie
        self._graph_lock = threading.Lock()   # matplotlib n'est pas réentrant : un seul tracé à la fois

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # Actions de la fenêtre descendues sous la barre de titre (et non
        # plus dedans) : toutes les fenêtres de l'app suivent désormais la
        # même disposition, avec un bouton fermer systématiquement seul
        # dans la barre de titre (voir bind_window_close_controls).
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        toolbar.set_halign(Gtk.Align.END)
        set_margins(toolbar, 10)
        self.btn_export_graph = Gtk.Button(icon_name="document-save-as-symbolic", tooltip_text=t("widgets/project_dashboard.py:675:50"))
        self.btn_export_graph.set_sensitive(False)
        self.btn_export_graph.connect("clicked", self._on_export_graph)
        toolbar.append(self.btn_export_graph)
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh.set_tooltip_text(t("widgets/project_dashboard.py:679:40"))
        btn_refresh.connect("clicked", lambda *_: self._start_scan())
        toolbar.append(btn_refresh)
        root_box.append(toolbar)

        self.scroll = Gtk.ScrolledWindow(); self.scroll.set_vexpand(True); self.scroll.set_hexpand(True); self.scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self.content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        set_margins(self.content, 16)
        self.scroll.set_child(self.content)
        # Page « loading » (spinner / erreur, self.content) puis les 5 onglets
        # (_DASHBOARD_TABS) : chaque onglet est un ScrolledWindow + Box, rempli
        # section par section via _set_tab() depuis _render_dashboard.
        self.stack = Gtk.Stack()
        self.stack.set_vexpand(True)
        self.stack.add_named(self.scroll, "loading")
        notebook = Gtk.Notebook()
        self._tab_boxes = []
        self._cur_tab = 0
        for _tab_icon, tab_label in _DASHBOARD_TABS:
            tab_label = t_const(tab_label, "widgets/project_dashboard.py")
            tab_scroll = Gtk.ScrolledWindow()
            tab_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
            tab_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
            set_margins(tab_box, 16)
            tab_scroll.set_child(tab_box)
            notebook.append_page(tab_scroll, tab_label_box(_tab_icon, tab_label))
            self._tab_boxes.append(tab_box)
        self.stack.add_named(notebook, "tabs")
        root_box.append(self.stack)

        self.set_child(root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)

        self.spinner = Gtk.Spinner(); self.spinner.set_size_request(-1, -1)
        self.status_label = Gtk.Label(label=t("widgets/project_dashboard.py:693:45"))
        self.content.append(self.spinner); self.content.append(self.status_label)

        if not self.project_root or not self.project_root.exists():
            self.status_label.set_text(t("widgets/project_dashboard.py:697:40"))
            self.spinner.stop()
        else:
            self.spinner.start()
            self._start_scan()

    # ── SCAN ─────────────────────────────────────────────────────────
    def _start_scan(self):
        """Lance le scan complet du projet (parsing AST + regex générique sur
        potentiellement des milliers de fichiers) sur un thread d'arrière-plan
        (async_utils.run_async), pour ne jamais geler l'interface — remplace
        l'ancien threading.Thread manuel + GLib.idle_add par le helper
        commun (§4 : ne jamais dupliquer un mécanisme). Un StaleGuard ignore
        le résultat d'un scan devenu obsolète si l'utilisateur reclique sur
        🔄 « Rafraîchir » avant la fin du précédent."""
        while (child := self.content.get_first_child()):
            self.content.remove(child)
        self.stack.set_visible_child_name("loading")
        self.btn_export_graph.set_sensitive(False)
        self._graph_png_path = None
        self.spinner = Gtk.Spinner(); self.spinner.set_size_request(-1, -1); self.spinner.start()
        self.status_label = Gtk.Label(label=t("widgets/project_dashboard.py:710:45"))
        self.content.append(self.spinner); self.content.append(self.status_label)

        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._scan_guard = guard

        def _work():
            stats = self._collect_project_stats()
            sys_stats = self._collect_system_stats()
            graph = self._build_link_graph(stats) if HAS_NETWORKX else None
            # Attend ici (thread de fond, pas le thread GTK) que le
            # chargement asynchrone de matplotlib/seaborn — démarré dès
            # l'import du module, voir plus haut — se termine, pour que
            # HAS_CHARTS reflète son résultat final au moment du rendu.
            # Timeout de sécurité : si l'import échoue/traîne anormalement,
            # on n'attend pas indéfiniment, HAS_CHARTS restera juste False.
            _CHARTS_READY.wait(timeout=15)
            # Génération des PNG (matplotlib/seaborn/networkx + savefig) elle
            # aussi effectuée ici, sur ce thread d'arrière-plan : le layout du
            # schéma de liaison notamment (O(n²)) peut prendre plusieurs
            # secondes sur un gros projet (voir _generate_chart_link_graph).
            charts = self._prepare_charts(stats, sys_stats, graph)
            return stats, sys_stats, graph, charts

        def _on_done(result, _g=guard):
            if _g.stale:
                return  # un scan plus récent a déjà pris le relais
            stats, sys_stats, graph, charts = result
            self._render_dashboard_progressive(stats, sys_stats, graph, charts)

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            global_log(tf("widgets/project_dashboard.py:log:877:23", type(exc).__name__, exc))
            self._show_error(str(exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _render_dashboard_progressive(self, stats: dict, sys_stats: dict, graph, charts: dict = None):
        """Collecte tous les widgets via _render_dashboard, puis les schedule
        un par un dans le thread GTK principal via GLib.idle_add pour éviter
        tout gel de l'interface pendant le rendu."""
        # Vider le contenu (spinner) immédiatement
        while (child := self.content.get_first_child()):
            self.content.remove(child)
        self.spinner = None
        self.status_label = None
        for tab_box in self._tab_boxes:
            while (child := tab_box.get_first_child()):
                tab_box.remove(child)
        self.stack.set_visible_child_name("tabs")

        # Intercepter les self.content.append() de _render_dashboard
        # pour collecter les widgets sans les afficher tout de suite
        collected: list = []

        class _Collector:
            def append(_, w):   # noqa: N805
                collected.append((self._cur_tab, w))
            def get_first_child(_):  # noqa: N805
                return None
            def remove(_, w):   # noqa: N805
                pass

        real_content = self.content
        self.content = _Collector()
        try:
            self._render_dashboard(stats, sys_stats, graph, charts or {})
        finally:
            self.content = real_content

        # Scheduler l'ajout progressif : un widget par idle_add
        def _add_next(widgets):
            if not widgets:
                return
            tab, w = widgets.pop(0)
            if w is not None:
                try:
                    self._tab_boxes[tab].append(w)
                except Exception:
                    signaler_erreur()
            if widgets:
                GLib.idle_add(_add_next, widgets)
        GLib.idle_add(_add_next, collected)

    def _collect_project_stats(self) -> dict:
        project_root = self.project_root
        stdlib_names = set(getattr(sys, "stdlib_module_names", ())) or _FALLBACK_STDLIB

        # Passe 1 : détection des apps Django (dossiers contenant apps.py/models.py)
        django_apps = set()
        for dirpath, dirnames, _ in os.walk(project_root):
            dirnames[:] = [d for d in dirnames if d not in IGNORED_DIRS and not d.endswith(".egg-info")]
            try:
                names_here = os.listdir(dirpath)
            except Exception:
                names_here = []
            if "apps.py" in names_here or "models.py" in names_here:
                django_apps.add(Path(dirpath).name)

        ext_lines = Counter(); ext_files = Counter()
        total_files = 0; total_lines = 0; total_size = 0

        models, views, forms, serializers, admin_regs, commands = [], [], [], [], [], []
        urls, templates_all = [], []
        view_template_edges = []  # (app, view_name, template_path)
        settings_files = []
        settings_info = {"debug": None, "db_engines": set(), "installed_apps": [], "debug_source": None, "apps_source": None}
        # Fichier settings.py réellement actif (résolu via manage.py →
        # DJANGO_SETTINGS_MODULE) : sert de source prioritaire pour DEBUG et
        # INSTALLED_APPS ci-dessous, plutôt que le premier fichier settings.py
        # croisé au hasard de l'ordre (non garanti) de os.walk — un projet avec
        # plusieurs settings (base/dev/prod) donnerait sinon une info fausse ou
        # instable d'une exécution à l'autre.
        active_settings_path = find_settings_py(project_root)
        try:
            active_settings_rel = str(active_settings_path.relative_to(project_root)) if active_settings_path else None
        except Exception:
            active_settings_rel = None
        imports_classified = {"stdlib": Counter(), "django": Counter(), "locale": Counter(), "tierce": Counter()}
        file_modules = {}  # rel_path -> {"app": app, "modules": set(third-party/django top-level names)}
        # Éléments génériques (tous langages hors Python/Django)
        generic_elements = []  # liste de dicts {file, ext, functions, classes, class_bases, calls, …}
        # Imports/dépendances des langages non-Python, classés local/externe (comme pour Python)
        generic_imports_classified = {"local": Counter(), "ext": Counter()}

        local_names = {a.lower() for a in django_apps}
        local_names.add(project_root.name.lower())
        # Pour une classification local/externe correcte des imports non-Python
        # (Java/Kotlin/Go/Rust/…), on élargit aux dossiers de premier niveau du
        # projet — pas seulement aux apps Django — ces langages n'ayant pas la
        # même convention de structuration.
        try:
            for entry in project_root.iterdir():
                if entry.is_dir() and entry.name not in IGNORED_DIRS:
                    local_names.add(entry.name.lower())
        except Exception:
            signaler_erreur()

        for dirpath, dirnames, filenames in os.walk(project_root):
            dirnames[:] = sorted(d for d in dirnames if d not in IGNORED_DIRS and not d.endswith(".egg-info"))
            filenames = sorted(filenames)
            for fname in filenames:
                fpath = Path(dirpath) / fname
                ext = fpath.suffix.lower()
                total_files += 1
                try:
                    total_size += fpath.stat().st_size
                except Exception:
                    signaler_erreur()

                if ext == ".html":
                    try:
                        templates_all.append(str(fpath.relative_to(project_root)))
                    except Exception:
                        signaler_erreur()

                if ext not in CODE_EXTENSIONS:
                    continue

                ext_files[ext] += 1
                try:
                    content = fpath.read_text(encoding="utf-8", errors="ignore")
                except Exception:
                    continue
                lines = content.splitlines(keepends=True)
                total_lines += len(lines); ext_lines[ext] += len(lines)

                rel = str(fpath.relative_to(project_root))
                app = _app_for_file(fpath, project_root, django_apps)

                # ── Langages non-Python : analyse générique ──────────────
                if ext != ".py":
                    if ext in _GENERIC_PATTERNS and _GENERIC_PATTERNS[ext]:
                        g = _analyze_generic_file(content, ext, local_names)
                        has_something = any(g[k] for k in g)
                        if has_something:
                            # Relations d'appel/référence entre éléments connus du même
                            # fichier (voir _extract_generic_calls) — basé sur le
                            # découpage en blocs réel de parser.py, pas une regex globale.
                            known = set(g["functions"]) | set(g["classes"])
                            g["calls"] = _extract_generic_calls(content, ext, str(fpath), known)
                            g["app"] = app
                            generic_elements.append({
                                "file": rel, "ext": ext, **g,
                            })
                            for imp in g["imports_local"]:
                                generic_imports_classified["local"][imp] += 1
                            for imp in g["imports_ext"]:
                                generic_imports_classified["ext"][imp] += 1
                    continue

                # Commandes de gestion : <app>/management/commands/<name>.py
                if fpath.parent.name == "commands" and "management" in fpath.parts and fname != "__init__.py":
                    commands.append({"name": fpath.stem, "app": app, "file": rel})

                # settings.py (racine ou dossier settings/)
                if fname == "settings.py" or (fname.endswith(".py") and "settings" in Path(dirpath).parts and fname != "__init__.py"):
                    settings_files.append(rel)
                    is_active_file = (active_settings_rel is not None and rel == active_settings_rel)
                    m = DEBUG_RE.search(content)
                    if m and (is_active_file or settings_info["debug"] is None):
                        settings_info["debug"] = m.group(1)
                        settings_info["debug_source"] = rel
                    settings_info["db_engines"].update(DB_ENGINE_RE.findall(content))
                    apps_match = INSTALLED_APPS_RE.search(content)
                    if apps_match and (is_active_file or not settings_info["installed_apps"]):
                        settings_info["installed_apps"] = re.findall(r"""['"]([\w\.]+)['"]""", apps_match.group(1))
                        settings_info["apps_source"] = rel

                # Inspection directe de l'AST (imports + éléments Django)
                analysis = _analyze_python_file(content, fpath)

                for m in analysis["models"]:
                    models.append({"name": m["name"], "app": app, "file": rel, "relations": m.get("relations", [])})
                for v in analysis["views"]:
                    views.append({
                        "name": v["name"], "kind": v["kind"], "app": app, "file": rel,
                        "model_refs": v.get("model_refs", []), "permission_refs": v.get("permission_refs", []),
                        "group_refs": v.get("group_refs", []), "action": v.get("action", ""),
                    })
                for name in analysis["forms"]:
                    forms.append({"name": name["name"], "app": app, "file": rel, "meta_model": name.get("meta_model", "")})
                for name in analysis["serializers"]:
                    serializers.append({"name": name["name"], "app": app, "file": rel, "meta_model": name.get("meta_model", "")})
                for model_ref in analysis["admin_registrations"]:
                    admin_regs.append({"model": model_ref, "app": app, "file": rel})
                if fname == "urls.py":
                    for u in analysis["urls"]:
                        u2 = dict(u); u2["app"] = app; u2["file"] = rel
                        urls.append(u2)
                for tpl in analysis["templates_referenced"]:
                    for v in analysis["views"]:
                        view_template_edges.append((app, v["name"], tpl))

                # Imports — classification directe (stdlib / django / locale / tierce)
                mods_here = set()
                for mod in analysis["imports"]:
                    top = mod.split(".")[0]
                    if not top or top.startswith("_"):
                        continue
                    if top in stdlib_names:
                        imports_classified["stdlib"][top] += 1
                    elif top == "django":
                        imports_classified["django"][top] += 1
                    elif top.lower() in local_names:
                        imports_classified["locale"][top] += 1
                    else:
                        imports_classified["tierce"][top] += 1
                        mods_here.add(top)
                    if top == "django" or top.lower() not in local_names and top not in stdlib_names:
                        mods_here.add(top)
                file_modules[rel] = {"app": app, "modules": mods_here}

        # Apps déclarées dans INSTALLED_APPS, classées django / locale / tierce
        apps_classified = {"django": [], "locale": [], "tierce": []}
        for entry in settings_info["installed_apps"]:
            short = entry.split(".")[-1].lower()
            if entry.startswith("django."):
                apps_classified["django"].append(entry)
            elif short in local_names or entry.lower() in local_names:
                apps_classified["locale"].append(entry)
            else:
                apps_classified["tierce"].append(entry)

        # requirements.txt à la racine, si présent
        requirements = []
        req_path = project_root / "requirements.txt"
        if req_path.exists():
            try:
                for line in req_path.read_text(encoding="utf-8", errors="ignore").splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    m = re.match(r"^([A-Za-z0-9_\-\.]+)", line)
                    if m:
                        requirements.append(m.group(1))
            except Exception:
                signaler_erreur()

        return {
            "total_files": total_files, "total_lines": total_lines,
            "total_size_mb": total_size / (1024 * 1024),
            "django_apps": sorted(django_apps),
            "models": models, "views": views, "forms": forms, "serializers": serializers,
            "admin_registrations": admin_regs, "commands": commands,
            "urls": urls, "templates_all": sorted(templates_all),
            "view_template_edges": view_template_edges,
            "settings_files": settings_files, "settings_info": settings_info,
            "apps_classified": apps_classified, "requirements": requirements,
            "imports_classified": imports_classified, "file_modules": file_modules,
            "ext_lines": ext_lines, "ext_files": ext_files,
            "generic_elements": generic_elements,
            "generic_imports_classified": generic_imports_classified,
        }

    def _collect_system_stats(self) -> dict:
        if not HAS_PSUTIL:
            return {}
        try:
            cpu = psutil.cpu_percent(interval=0.4)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage(str(self.project_root))
            return {
                "cpu_percent": cpu,
                "ram_used_gb": mem.used / (1024 ** 3),
                "ram_total_gb": mem.total / (1024 ** 3),
                "ram_percent": mem.percent,
                "disk_used_gb": disk.used / (1024 ** 3),
                "disk_total_gb": disk.total / (1024 ** 3),
                "disk_percent": disk.percent,
            }
        except Exception as e:
            global_log(tf("widgets/project_dashboard.py:log:1157:23", e))
            return {}

    # ── SCHÉMA DE LIAISON (graphe complet, pas un simple diagramme) ────
    def _build_link_graph(self, stats: dict):
        """Construit le graphe orienté des liaisons entre tous les éléments détectés :
        App → Modèle / Vue / URL / Template / Formulaire / Serializer / Admin / Commande,
        App → Module (Django ou tiers, d'après l'inspection directe des imports),
        URL → Vue (résolution par nom), Vue → Template (référencé dans le même fichier)."""
        g = nx.DiGraph()

        def add(node_id, ntype, **attrs):
            if not g.has_node(node_id):
                g.add_node(node_id, type=ntype, **attrs)

        for app in stats["django_apps"]:
            add(f"app:{app}", "app")

        for m in stats["models"]:
            add(f"app:{m['app']}", "app")
            nid = f"model:{m['app']}.{m['name']}"
            add(nid, "model", file=m.get("file"))
            g.add_edge(f"app:{m['app']}", nid)

        # Modèle → Modèle : relations FK / OneToOne / ManyToMany détectées dans les champs.
        model_by_name = {}
        for m in stats["models"]:
            model_by_name.setdefault(m["name"], f"model:{m['app']}.{m['name']}")
        for m in stats["models"]:
            src = f"model:{m['app']}.{m['name']}"
            for rel_target in m.get("relations", []):
                tgt = model_by_name.get(rel_target)
                if tgt and tgt != src:
                    g.add_edge(src, tgt)

        for v in stats["views"]:
            add(f"app:{v['app']}", "app")
            vnid = f"view:{v['app']}.{v['name']}"
            add(vnid, "view", file=v.get("file"))
            g.add_edge(f"app:{v['app']}", vnid)

            # Vue → Modèle(s) utilisés
            for mref in v.get("model_refs", []):
                tgt = model_by_name.get(mref)
                if tgt:
                    g.add_edge(vnid, tgt)

            # Vue → Droit / Permission (nœud partagé si plusieurs vues exigent le même droit)
            for perm in v.get("permission_refs", []):
                pnid = f"permission:{perm}"
                add(pnid, "permission")
                g.add_edge(vnid, pnid)

            # Vue → Groupe (nœud partagé si plusieurs vues vérifient le même groupe)
            for grp in v.get("group_refs", []):
                gnid = f"group:{grp}"
                add(gnid, "group")
                g.add_edge(vnid, gnid)

            # Vue → Action (Liste / Création / Modification / Suppression / Détail…)
            action = v.get("action")
            if action:
                anid = f"action:{action}"
                add(anid, "action")
                g.add_edge(vnid, anid)

        for f in stats["forms"]:
            add(f"app:{f['app']}", "app")
            nid = f"form:{f['app']}.{f['name']}"
            add(nid, "form", file=f.get("file"))
            g.add_edge(f"app:{f['app']}", nid)
            mm = (f.get("meta_model") or "").split(".")[-1]
            if mm:
                target = next((m for m in stats["models"] if m["name"] == mm), None)
                if target:
                    g.add_edge(nid, f"model:{target['app']}.{target['name']}")

        for s in stats["serializers"]:
            add(f"app:{s['app']}", "app")
            nid = f"serializer:{s['app']}.{s['name']}"
            add(nid, "serializer", file=s.get("file"))
            g.add_edge(f"app:{s['app']}", nid)
            mm = (s.get("meta_model") or "").split(".")[-1]
            if mm:
                target = next((m for m in stats["models"] if m["name"] == mm), None)
                if target:
                    g.add_edge(nid, f"model:{target['app']}.{target['name']}")

        for a in stats["admin_registrations"]:
            add(f"app:{a['app']}", "app")
            nid = f"admin:{a['app']}.{a['model']}"
            add(nid, "admin", file=a.get("file"))
            g.add_edge(f"app:{a['app']}", nid)
            mm = (a.get("model") or "").split(".")[-1]
            target = next((m for m in stats["models"] if m["name"] == mm and m["app"] == a["app"]), None) \
                or next((m for m in stats["models"] if m["name"] == mm), None)
            if target:
                g.add_edge(nid, f"model:{target['app']}.{target['name']}")

        for c in stats["commands"]:
            add(f"app:{c['app']}", "app")
            nid = f"command:{c['app']}.{c['name']}"
            add(nid, "command", file=c.get("file"))
            g.add_edge(f"app:{c['app']}", nid)

        view_names_by_app = {}
        for v in stats["views"]:
            view_names_by_app.setdefault(v["app"], []).append(v["name"])

        for u in stats["urls"]:
            app = u.get("app", "?")
            add(f"app:{app}", "app")
            label = u.get("route") or u.get("name") or f"url#{len(g)}"
            nid = f"url:{app}:{label}:{u.get('file','')}"
            add(nid, "url", file=u.get("file"))
            g.add_edge(f"app:{app}", nid)
            expr = u.get("view_expr") or ""
            if "include(" in expr:
                inc_m = re.search(r"include\(\s*['\"]([\w\.]+)", expr)
                if inc_m:
                    target_app = inc_m.group(1).split(".")[0]
                    add(f"app:{target_app}", "app")
                    g.add_edge(nid, f"app:{target_app}")
            else:
                for vname in view_names_by_app.get(app, []):
                    if not vname:
                        continue
                    # Couvre "vue", "vue.as_view()", "module.vue", "module.vue.as_view()"
                    if re.search(rf"(^|\.){re.escape(vname)}(\.as_view\(\))?\s*$", expr) or vname in expr:
                        g.add_edge(nid, f"view:{app}.{vname}")
                        break

        for path_str in stats["templates_all"]:
            add(f"template:{path_str}", "template", file=path_str)

        for app, view_name, tpl in stats["view_template_edges"]:
            vnid = f"view:{app}.{view_name}"
            matches = [t for t in stats["templates_all"] if t.endswith(tpl) or tpl in t]
            tid = f"template:{matches[0]}" if matches else f"template:{tpl}"
            add(tid, "template")
            if g.has_node(vnid):
                g.add_edge(vnid, tid)

        for rel, info in stats["file_modules"].items():
            app = info["app"]
            if not info["modules"]:
                continue
            add(f"app:{app}", "app")
            for mod in info["modules"]:
                mtype = "django" if mod == "django" else "tierce"
                nid = f"{mtype}:{mod}"
                add(nid, mtype)
                g.add_edge(f"app:{app}", nid)

        # ── Éléments génériques (tous langages hors Python/Django) ─────
        # Chaque fonction/classe détectée par _analyze_generic_file devient un
        # nœud cliquable rattaché à son "app" (dossier de premier niveau),
        # avec les relations d'héritage et d'appel détectées, et les imports
        # classés local/externe — même traitement que Django, langage-agnostique.
        gclass_id = {}   # (fichier, nom classe)    -> id de nœud (pour l'héritage)
        gfunc_id = {}    # (fichier, nom fonction)  -> id de nœud (pour les appels)
        # Premier passage : on pose tous les nœuds classe/fonction générique
        # AVANT de traiter les imports (deuxième passage plus bas), pour
        # qu'un import du fichier A pointant vers le fichier B trouve bien
        # les nœuds de B, même si B est traité après A dans la liste.
        for ge in stats.get("generic_elements", []):
            gfile = ge["file"]; gapp = ge.get("app") or "?"
            add(f"app:{gapp}", "app")
            for name in ge.get("classes", []):
                nid = f"gclass:{gfile}::{name}"
                add(nid, "gclass", file=gfile, name=name)
                g.add_edge(f"app:{gapp}", nid)
                gclass_id[(gfile, name)] = nid
            for name in ge.get("functions", []):
                nid = f"gfunction:{gfile}::{name}"
                add(nid, "gfunction", file=gfile, name=name)
                g.add_edge(f"app:{gapp}", nid)
                gfunc_id[(gfile, name)] = nid

        # Index fichier -> nœud(s) déjà posés (générique ET Python/Django :
        # modèle, vue, formulaire, serializer, admin, commande, template —
        # tout ce qui porte un attribut "file"), pour relier un import LOCAL
        # à sa VRAIE cible plutôt qu'à un nœud isolé — même principe que la
        # résolution par nom déjà en place pour Models→Forme/Admin, appliqué
        # ici à un vrai chemin de fichier résolu sur disque.
        file_to_nodes: dict[str, list[str]] = {}
        for nid, data in g.nodes(data=True):
            f = data.get("file")
            if f:
                file_to_nodes.setdefault(f, []).append(nid)

        # Dossiers de premier niveau réels du projet (casse d'origine), pour
        # le repli quand aucun fichier précis n'est identifiable — avant, ce
        # repli n'existait même pas : l'import restait une impasse.
        known_dirs: dict[str, str] = {}
        try:
            for entry in self.project_root.iterdir():
                if entry.is_dir() and entry.name not in IGNORED_DIRS:
                    known_dirs[entry.name.lower()] = entry.name
        except Exception:
            signaler_erreur()

        # Second passage : les imports, maintenant résolus.
        for ge in stats.get("generic_elements", []):
            gfile = ge["file"]; gapp = ge.get("app") or "?"

            for imp in ge.get("imports_local", []):
                # Un chemin relatif ('./x', '../x') dépend du fichier
                # importeur : deux fichiers différents important "./utils"
                # ne visent presque jamais le même fichier réel, donc le
                # nœud n'est PAS partagé entre eux dans ce cas (contrairement
                # à un identifiant de paquet absolu, qui lui reste partagé
                # comme avant : même cible projet-wide quel que soit
                # l'importeur).
                is_rel = imp.startswith((".", "/", "~"))
                inid = f"gimport_local:{gfile}::{imp}" if is_rel else f"gimport_local:{imp}"
                add(inid, "gimport_local", raw=imp)
                g.add_edge(f"app:{gapp}", inid)

                target_rel = _resolve_generic_local_target(imp, gfile, self.project_root)
                if target_rel and file_to_nodes.get(target_rel):
                    for tgt_nid in file_to_nodes[target_rel]:
                        if tgt_nid != inid:
                            g.add_edge(inid, tgt_nid)
                elif target_rel:
                    # Fichier réel trouvé sur disque mais sans élément connu
                    # dedans (fichier Python non-Django, JSON, ressource,
                    # fichier vide…) : nœud fichier générique, pour que le
                    # clic ouvre quand même la bonne cible.
                    gfid = f"gfile:{target_rel}"
                    add(gfid, "gfile", file=target_rel, name=Path(target_rel).name)
                    g.add_edge(inid, gfid)
                    file_to_nodes.setdefault(target_rel, []).append(gfid)
                else:
                    # Aucun fichier réel identifié : repli sur le dossier du
                    # projet correspondant si le premier segment de l'import
                    # en désigne un connu — désormais RELIÉ (avant : impasse).
                    top = re.split(r"[./:\\]", imp)[0].lower()
                    real_dir = known_dirs.get(top)
                    if real_dir and f"app:{real_dir}" != inid:
                        add(f"app:{real_dir}", "app")
                        g.add_edge(inid, f"app:{real_dir}")

            for imp in ge.get("imports_ext", []):
                inid = f"gimport_ext:{imp}"
                add(inid, "gimport_ext")
                g.add_edge(f"app:{gapp}", inid)

        # Héritage : classe -> classe parente (même fichier prioritaire,
        # sinon repli sur toute classe du projet portant ce nom).
        all_gclass_by_name = {}
        for (_f, _n), _nid in gclass_id.items():
            all_gclass_by_name.setdefault(_n, _nid)
        for ge in stats.get("generic_elements", []):
            gfile = ge["file"]
            for name, base in ge.get("class_bases", {}).items():
                src = gclass_id.get((gfile, name))
                if not src:
                    continue
                base_short = base.split(".")[-1].split("::")[-1].split("<")[0].strip()
                tgt = gclass_id.get((gfile, base_short)) or all_gclass_by_name.get(base_short)
                if tgt and tgt != src:
                    g.add_edge(src, tgt)

        # Appels : fonction/classe appelante -> fonction/classe connue
        # appelée (portée même fichier, voir _extract_generic_calls).
        for ge in stats.get("generic_elements", []):
            gfile = ge["file"]
            local_ids = {n: nid for (f, n), nid in gfunc_id.items() if f == gfile}
            local_ids.update({n: nid for (f, n), nid in gclass_id.items() if f == gfile})
            for caller, callee in ge.get("calls", []):
                src = local_ids.get(caller); tgt = local_ids.get(callee)
                if src and tgt and src != tgt:
                    g.add_edge(src, tgt)

        # Racine de la hiérarchie : le nœud « entreprise » (le projet) porte toutes les apps ; toute composante
        # restée isolée y est rattachée, pour que chaque nœud soit atteignable depuis la base.
        root = self._graph_root_id()
        g.add_node(root, type="company", name=self.project_root.name)
        for nid, d in list(g.nodes(data=True)):
            if d.get("type") == "app":
                g.add_edge(root, nid)
        for comp in list(nx.connected_components(g.to_undirected(as_view=True))):
            if root not in comp:
                g.add_edge(root, next((c for c in comp if c.startswith("app:")), next(iter(comp))))

        return g

    def _graph_root_id(self) -> str:
        return f"company:{self.project_root.name}"

    def _on_export_graph(self, *_):
        if not self._graph_png_path or not Path(self._graph_png_path).exists():
            self.show_toast(t("widgets/project_dashboard.py:1444:29"))
            return

        safe_name = "".join(c if c.isalnum() or c in "-_." else "_" for c in self.project_root.name)
        default_name = f"gykhamine_schema_{safe_name}.png"

        # Dossier initial : <dossier de travail>/exports/schemas
        initial_dir = work_subdir("exports", "schemas")

        fc = Gtk.FileChooserDialog(
            title=t("widgets/project_dashboard.py:1224:19"),
            transient_for=self.get_root(),
            action=Gtk.FileChooserAction.SAVE,
        )
        fc.add_button(t("widgets/project_dashboard.py:g:1453:22"), Gtk.ResponseType.CANCEL)
        fc.add_button(t("widgets/project_dashboard.py:g:1454:22"), Gtk.ResponseType.ACCEPT)
        fc.set_current_name(default_name)
        fc.set_current_folder(Gio.File.new_for_path(str(initial_dir)))

        png_filter = Gtk.FileFilter()
        png_filter.set_name(t("widgets/project_dashboard.py:keys:filter_images_png"))
        png_filter.add_pattern("*.png")
        fc.add_filter(png_filter)

        src_path = self._graph_png_path  # capturer avant fermeture éventuelle

        def _on_fc_response(fc_dialog, response):
            if response == Gtk.ResponseType.ACCEPT:
                gfile = fc_dialog.get_file()
                if gfile:
                    dest = Path(gfile.get_path())
                    if dest.suffix.lower() != ".png":
                        dest = dest.with_suffix(".png")

                    # Lecture/écriture disque (PIL) sur un thread d'arrière-plan
                    # (async_utils.run_async) — l'image du schéma peut être
                    # volumineuse (haute résolution, cf. GRAPH_DPI).
                    def _work():
                        from PIL import Image as PilImage
                        PilImage.open(src_path).save(str(dest), format="PNG")

                    def _on_done(_result):
                        self.show_toast(tf("widgets/project_dashboard.py:1490:42", dest))

                    def _on_error(exc):
                        global_log(tf("widgets/project_dashboard.py:log:1485:35", exc))
                        self.show_toast(tf("widgets/project_dashboard.py:1494:42", exc))

                    run_async(_work, on_done=_on_done, on_error=_on_error)
            fc_dialog.destroy()

        fc.connect("response", _on_fc_response)
        fc.present()

    # ── RENDU ────────────────────────────────────────────────────────
    def _set_tab(self, index: int):
        """Les sections suivantes de _render_dashboard vont dans l'onglet `index`."""
        self._cur_tab = index

    def _show_error(self, msg):
        while (child := self.content.get_first_child()):
            self.content.remove(child)
        self.stack.set_visible_child_name("loading")
        self.content.append(Gtk.Label(label=tf("widgets/project_dashboard.py:1264:46", msg)))

    def _section_title(self, text):
        lbl = Gtk.Label(label=text); lbl.add_css_class("control-section-title"); lbl.set_xalign(0)
        return lbl

    def _stat_row(self, label, value):
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        l1 = Gtk.Label(label=label); l1.set_xalign(0); l1.set_hexpand(True)
        l2 = Gtk.Label(label=str(value)); l2.add_css_class("heading"); l2.set_xalign(1)
        box.append(l1); box.append(l2)
        return box

    def _list_section(self, title: str, lines: list, empty_text=None):
        """Section repliable listant des noms complets (pas juste un compteur) — pratique
        pour les listes potentiellement longues (vues, urls, templates, modules...)."""
        expander = Gtk.Expander(label=f"{title} ({len(lines)})")
        expander.set_margin_top(4)
        if not lines:
            lbl = Gtk.Label(label=empty_text if empty_text is not None else t("widgets/project_dashboard.py:r:empty_text")); lbl.set_xalign(0); lbl.add_css_class("dim-label")
            set_margins(lbl, 6)
            expander.set_child(lbl)
            return expander
        scroll = Gtk.ScrolledWindow()
        scroll.set_min_content_height(min(280, 22 * min(len(lines), 14) + 10))
        scroll.set_max_content_height(340)
        tv = Gtk.TextView(); tv.set_editable(False); tv.set_monospace(True)
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR); tv.set_top_margin(6); tv.set_bottom_margin(6)
        tv.set_left_margin(8); tv.set_right_margin(8)
        tv.get_buffer().set_text("".join(lines))
        scroll.set_child(tv)
        expander.set_child(scroll)
        return expander

    def _render_dashboard(self, stats: dict, sys_stats: dict, graph, charts: dict = None):
        charts = charts or {}
        while (child := self.content.get_first_child()):
            self.content.remove(child)

        # Résumé projet
        self._set_tab(0)
        self.content.append(self._section_title(tf("widgets/project_dashboard.py:g:1543:48", self.project_root.name)))
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1544:43"), stats["total_files"]))
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1545:43"), stats["total_lines"]))
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1546:43"), f"{stats['total_size_mb']:.1f} Mo"))
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1547:43"), len(stats["django_apps"])))
        if stats["django_apps"]:
            apps_lbl = Gtk.Label(label=t("widgets/project_dashboard.py:1308:40") + ", ".join(stats["django_apps"]))
            apps_lbl.set_xalign(0); apps_lbl.set_wrap(True); apps_lbl.add_css_class("dim-label")
            self.content.append(apps_lbl)

        self._set_tab(1)

        # Éléments Django — noms complets, listes repliables
        self.content.append(self._section_title(t("widgets/project_dashboard.py:g:1556:48")))
        self.content.append(self._list_section(
            t("widgets/project_dashboard.py:r:1558:12"), [f"{m['app']} · {m['name']}  ({m['file']})" for m in stats["models"]]))
        self.content.append(self._list_section(
            t("widgets/project_dashboard.py:v:1561:12"), [f"{v['app']} · {v['name']}  [{v['kind']}]  ({v['file']})" for v in stats["views"]]))
        self.content.append(self._list_section(
            "🧭 Routes d'URL",
            [f"{u['app']} · /{u.get('route','')}"
             + (f"  → {u['view_expr']}" if u.get("view_expr") else "")
             + (f"  [name={u['name']}]" if u.get("name") else "")
             for u in stats["urls"]]))
        self.content.append(self._list_section("🌐 Templates (.html)", stats["templates_all"]))
        self.content.append(self._list_section(
            t("widgets/project_dashboard.py:v:1570:12"), [f"{f['app']} · {f['name']}  ({f['file']})" for f in stats["forms"]]))
        self.content.append(self._list_section(
            "🔁 Serializers (DRF)", [f"{s['app']} · {s['name']}  ({s['file']})" for s in stats["serializers"]]))
        self.content.append(self._list_section(
            t("widgets/project_dashboard.py:r:1573:12"), [f"{a['app']} · {a['model']}  ({a['file']})" for a in stats["admin_registrations"]]))
        self.content.append(self._list_section(
            "⌨️ Commandes manage.py", [f"{c['app']} · {c['name']}  ({c['file']})" for c in stats["commands"]]))

        # ── Éléments génériques (tous langages hors Python/Django) ──────
        generic = stats.get("generic_elements", [])
        if generic:
            self.content.append(Gtk.Separator())
            self.content.append(self._section_title(t("widgets/project_dashboard.py:g:1581:52")))
            hint_g = Gtk.Label(label=t("widgets/project_dashboard.py:1591:37"))
            hint_g.set_xalign(0); hint_g.set_wrap(True); hint_g.add_css_class("dim-label")
            self.content.append(hint_g)

            # Compteurs globaux
            total_fn  = sum(len(g["functions"])  for g in generic)
            total_cls = sum(len(g["classes"])     for g in generic)
            total_sql_tbl = sum(len(g["tables"])  for g in generic)
            total_sql_fn  = sum(len(g["procedures"]) + len(g["sql_views"]) for g in generic)
            total_css = sum(len(g["rules"]) + len(g["at_rules"]) for g in generic)
            total_bases = sum(len(g.get("class_bases", {})) for g in generic)
            total_calls = sum(len(g.get("calls", [])) for g in generic)
            total_imp_local = sum(len(g.get("imports_local", [])) for g in generic)
            total_imp_ext   = sum(len(g.get("imports_ext", []))   for g in generic)
            langs = sorted({g["ext"] for g in generic})
            self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1597:47"),  len(generic)))
            self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1598:47"), ", ".join(langs) if langs else "—"))
            if total_fn:  self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1599:61"), total_fn))
            if total_cls: self.content.append(self._stat_row("Classes / structs / types", total_cls))
            if total_bases: self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1601:63"), total_bases))
            if total_calls: self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1602:63"), total_calls))
            if total_imp_local or total_imp_ext:
                self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1604:51"), total_imp_local))
                self.content.append(self._stat_row("Imports externes (tiers / stdlib)", total_imp_ext))
            if total_sql_tbl: self.content.append(self._stat_row("Tables SQL", total_sql_tbl))
            if total_sql_fn:  self.content.append(self._stat_row(t("widgets/project_dashboard.py:v:1608:65"), total_sql_fn))
            if total_css: self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1608:61"), total_css))

            # Sections repliables par catégorie
            fn_lines, cls_lines, ctrl_lines, tbl_lines, proc_lines, rule_lines = [], [], [], [], [], []
            base_lines, call_lines, imp_local_lines, imp_ext_lines = [], [], [], []
            for g in generic:
                f = g["file"]
                for name in g["functions"]:
                    fn_lines.append(f"{f}  ·  {name}")
                for name in g["classes"]:
                    cls_lines.append(f"{f}  ·  {name}")
                for name in g["controls"]:
                    ctrl_lines.append(f"{f}  ·  {name}")
                for name in g["tables"]:
                    tbl_lines.append(f"{f}  ·  {name}")
                for name in g["procedures"] + g["sql_views"]:
                    proc_lines.append(f"{f}  ·  {name}")
                for name in g["rules"] + g["at_rules"]:
                    rule_lines.append(f"{f}  ·  {name}")
                for name, base in g.get("class_bases", {}).items():
                    base_lines.append(f"{f}  ·  {name}  →  {base}")
                for caller, callee in g.get("calls", []):
                    call_lines.append(f"{f}  ·  {caller}  →  {callee}")
                for imp in g.get("imports_local", []):
                    imp_local_lines.append(f"{f}  ·  {imp}")
                for imp in g.get("imports_ext", []):
                    imp_ext_lines.append(f"{f}  ·  {imp}")

            if fn_lines:   self.content.append(self._list_section(t("widgets/project_dashboard.py:r:1636:66"),           fn_lines))
            if cls_lines:  self.content.append(self._list_section("🏛 Classes / structs / types",       cls_lines))
            if base_lines: self.content.append(self._list_section(t("widgets/project_dashboard.py:r:1638:66"),     base_lines))
            if call_lines: self.content.append(self._list_section(t("widgets/project_dashboard.py:r:1639:66"),     call_lines))
            if imp_local_lines: self.content.append(self._list_section(t("widgets/project_dashboard.py:r:1640:71"),     imp_local_lines))
            if imp_ext_lines:   self.content.append(self._list_section("📦 Imports externes (tiers/stdlib)", imp_ext_lines))
            if ctrl_lines: self.content.append(self._list_section(t("widgets/project_dashboard.py:r:1642:66"),  ctrl_lines))
            if tbl_lines:  self.content.append(self._list_section("🗄 Tables SQL",                      tbl_lines))
            if proc_lines: self.content.append(self._list_section(t("widgets/project_dashboard.py:v:1645:66"),            proc_lines))
            if rule_lines: self.content.append(self._list_section(t("widgets/project_dashboard.py:r:1645:66"),                      rule_lines))

        self._set_tab(0)
        self.content.append(Gtk.Separator())

        # Settings
        self.content.append(self._section_title("⚙️ Settings"))
        si = stats["settings_info"]
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1653:43"), len(stats["settings_files"])))
        debug_label = si["debug"] if si["debug"] is not None else t("widgets/project_dashboard.py:r:1654:66")
        if si["debug"] is not None and si.get("debug_source"):
            debug_label = f"{debug_label}  (source : {si['debug_source']})"
        self.content.append(self._stat_row("DEBUG", debug_label))
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1658:43"), ", ".join(sorted(si["db_engines"])) or t("widgets/project_dashboard.py:r:1658:127")))
        apps_label = str(len(si["installed_apps"]))
        if si["installed_apps"] and si.get("apps_source"):
            apps_label = f"{apps_label}  (source : {si['apps_source']})"
        self.content.append(self._stat_row("INSTALLED_APPS (total)", apps_label))
        if stats["settings_files"]:
            lbl = Gtk.Label(label=", ".join(stats["settings_files"]))
            lbl.set_xalign(0); lbl.set_wrap(True); lbl.add_css_class("dim-label")
            self.content.append(lbl)

        self._set_tab(2)

        # Modules & apps — issus de l'inspection directe des imports (AST)
        self.content.append(self._section_title(t("widgets/project_dashboard.py:g:1671:48")))
        ac = stats["apps_classified"]
        ic = stats["imports_classified"]
        self.content.append(self._stat_row("Apps Django built-in (INSTALLED_APPS)", len(ac["django"])))
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1675:43"), len(ac["locale"])))
        self.content.append(self._stat_row("Apps / packages tiers (INSTALLED_APPS)", len(ac["tierce"])))
        self.content.append(self._list_section(
            t("widgets/project_dashboard.py:r:1678:12"),
            [tf("widgets/project_dashboard.py:v:1680:13", mod, count) for mod, count in ic["tierce"].most_common()]))
        self.content.append(self._list_section(
            t("widgets/project_dashboard.py:r:1681:12"),
            [tf("widgets/project_dashboard.py:v:1683:13", count) for mod, count in ic["django"].most_common()]))
        if stats["requirements"]:
            self.content.append(self._list_section("📄 requirements.txt", stats["requirements"]))

        gic = stats.get("generic_imports_classified")
        if gic and (gic["local"] or gic["ext"]):
            self.content.append(self._list_section(
                t("widgets/project_dashboard.py:r:1689:16"),
                [tf("widgets/project_dashboard.py:v:1691:17", imp, count) for imp, count in gic["local"].most_common()]))
            self.content.append(self._list_section(
                t("widgets/project_dashboard.py:r:1692:16"),
                [tf("widgets/project_dashboard.py:v:1694:17", imp, count) for imp, count in gic["ext"].most_common()]))

        self._set_tab(3)

        # État système
        self.content.append(self._section_title(t("widgets/project_dashboard.py:g:1698:48")))
        if sys_stats:
            self.content.append(self._stat_row("CPU", f"{sys_stats['cpu_percent']:.0f} %"))
            self.content.append(self._stat_row("RAM", f"{sys_stats['ram_used_gb']:.1f} / {sys_stats['ram_total_gb']:.1f} Go ({sys_stats['ram_percent']:.0f}%)"))
            self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1702:47"), f"{sys_stats['disk_used_gb']:.1f} / {sys_stats['disk_total_gb']:.1f} Go ({sys_stats['disk_percent']:.0f}%)"))
        else:
            self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1465:49")))

        self.content.append(Gtk.Separator())

        # Graphiques seaborn (répartitions) — PNG déjà générés en arrière-plan
        # (voir _prepare_charts, appelé depuis _start_scan) : ici on ne fait
        # plus que charger les fichiers déjà écrits dans des Gtk.Picture,
        # rapide même pour un gros projet.
        self.content.append(self._section_title("📈 Graphiques"))
        if not HAS_CHARTS:
            self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1472:49")))
        else:
            if charts.get("lines_by_ext"):
                self.content.append(self._picture_from_path(charts["lines_by_ext"], 260))
            if charts.get("apps_breakdown"):
                self.content.append(self._picture_from_path(charts["apps_breakdown"], 220))
            if charts.get("system_usage"):
                self.content.append(self._picture_from_path(charts["system_usage"], 220))

        self._set_tab(4)

        # Schéma de liaison complet (graphe, pas une simple visualisation)
        self.content.append(self._section_title(t("widgets/project_dashboard.py:g:1726:48")))
        hint = Gtk.Label(label=t("widgets/project_dashboard.py:1739:31"))
        hint.set_xalign(0); hint.set_wrap(True); hint.add_css_class("dim-label")
        self.content.append(hint)
        if not HAS_NETWORKX:
            self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1490:49")))
        elif not HAS_CHARTS:
            self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1492:49")))
        elif graph is None or graph.number_of_nodes() == 0:
            self.content.append(Gtk.Label(label=t("widgets/project_dashboard.py:1494:49")))
        else:
            self._link_graph = graph
            bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            btn_home = Gtk.Button(icon_name="go-home-symbolic", tooltip_text=t("widgets/project_dashboard.py:keys:graph_home_tip"))
            btn_home.connect("clicked", lambda *_: self._focus_graph(None))
            search = Gtk.SearchEntry(); search.set_hexpand(True)
            search.set_placeholder_text(t("widgets/project_dashboard.py:keys:graph_search_placeholder"))
            search.connect("activate", self._on_graph_search)
            bar.append(btn_home); bar.append(search)
            self.content.append(bar)
            self._graph_crumb = Gtk.Label(); self._graph_crumb.set_xalign(0); self._graph_crumb.set_wrap(True)
            self._graph_crumb.add_css_class("dim-label")
            self.content.append(self._graph_crumb)
            self._graph_holder = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            self.content.append(self._graph_holder)
            self._fill_graph(charts.get("link_graph"))

        self.spinner = None
        self.status_label = None

    # ── CHARTS ───────────────────────────────────────────────────────
    def _new_tmp_png(self) -> str:
        tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
        tmp.close()
        self._tmp_files.append(tmp.name)
        return tmp.name

    def _picture_from_path(self, path: str, height: int) -> Gtk.Picture:
        """Construit le Gtk.Picture (thread GTK principal uniquement) à partir
        d'un PNG déjà généré en arrière-plan par les méthodes _generate_chart_*
        ci-dessous — aucune I/O ni calcul matplotlib restant ici, juste le
        chargement (rapide) d'un fichier déjà écrit sur disque."""
        picture = Gtk.Picture.new_for_filename(path)
        picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        picture.set_size_request(-1, height)
        return picture

    def _generate_chart_lines_by_ext(self, ext_lines: Counter):
        """Calcule le graphique ET l'enregistre sur disque (PNG temporaire) —
        matplotlib/seaborn (backend Agg) et écriture fichier, aucun appel GTK :
        conçu pour tourner sur le thread d'arrière-plan de _start_scan (voir
        _prepare_charts), jamais sur le thread principal. Retourne le chemin
        du PNG, ou None si rien à tracer/erreur — la construction du widget
        Gtk.Picture se fait ensuite via _picture_from_path, sur le thread
        principal."""
        if not ext_lines:
            return None
        try:
            data = ext_lines.most_common(10)
            exts = [e for e, _ in data]
            values = [v for _, v in data]

            fig, ax = plt.subplots(figsize=(7, 3.2))
            sns.barplot(x=values, y=exts, hue=exts, palette="crest", legend=False, ax=ax)
            ax.set_title(t("widgets/project_dashboard.py:1521:26"))
            ax.set_xlabel(t("widgets/project_dashboard.py:v:1795:26")); ax.set_ylabel("")
            fig.tight_layout()

            path = self._new_tmp_png()
            fig.savefig(path, dpi=120, transparent=False)
            plt.close(fig)
            return path
        except Exception as e:
            global_log(tf("widgets/project_dashboard.py:log:1803:23", e))
            return None

    def _generate_chart_apps_breakdown(self, apps_classified: dict):
        """Voir _generate_chart_lines_by_ext : même principe (calcul + savefig
        sur le thread d'arrière-plan, sans aucun appel GTK)."""
        total = sum(len(v) for v in apps_classified.values())
        if not total:
            return None
        try:
            labels = ["Django (built-in)", t("widgets/project_dashboard.py:v:1813:43"), "Tierces (packages)"]
            values = [len(apps_classified["django"]), len(apps_classified["locale"]), len(apps_classified["tierce"])]

            fig, ax = plt.subplots(figsize=(7, 2.8))
            sns.barplot(x=labels, y=values, hue=labels, palette="mako", legend=False, ax=ax)
            ax.set_ylabel("Nombre d'apps")
            ax.set_title(t("widgets/project_dashboard.py:1548:26"))
            fig.tight_layout()

            path = self._new_tmp_png()
            fig.savefig(path, dpi=120, transparent=False)
            plt.close(fig)
            return path
        except Exception as e:
            global_log(tf("widgets/project_dashboard.py:log:1827:23", e))
            return None

    def _generate_chart_system_usage(self, sys_stats: dict):
        """Voir _generate_chart_lines_by_ext : même principe (calcul + savefig
        sur le thread d'arrière-plan, sans aucun appel GTK)."""
        if not sys_stats:
            return None
        try:
            labels = ["CPU", "RAM", "Disque"]
            values = [sys_stats.get("cpu_percent", 0), sys_stats.get("ram_percent", 0), sys_stats.get("disk_percent", 0)]

            fig, ax = plt.subplots(figsize=(7, 2.8))
            sns.barplot(x=labels, y=values, hue=labels, palette="flare", legend=False, ax=ax)
            ax.set_ylim(0, 100)
            ax.set_ylabel(t("widgets/project_dashboard.py:g:1841:26"))
            ax.set_title(t("widgets/project_dashboard.py:1574:26"))
            fig.tight_layout()

            path = self._new_tmp_png()
            fig.savefig(path, dpi=120, transparent=False)
            plt.close(fig)
            return path
        except Exception as e:
            global_log(tf("widgets/project_dashboard.py:log:1851:23", e))
            return None

    def _generate_chart_link_graph(self, graph, focus=None):
        """Calcule le schéma de liaison complet (node-link diagram) : chaque type
        d'élément est un nœud coloré, chaque relation détectée est une arête orientée.
        Taille de la figure et du rendu adaptée au nombre de nœuds pour rester lisible
        malgré l'exhaustivité (tous les éléments détectés sont inclus, pas un échantillon).

        Le layout à ressorts (spring_layout, O(n²) par itération) et le rendu
        matplotlib/networkx sont purement CPU + écriture disque (aucun appel
        GTK) : appelé depuis le thread d'arrière-plan de _start_scan (voir
        _prepare_charts) pour qu'un gros projet (des centaines de nœuds) ne
        gèle jamais l'interface pendant ce calcul. Retourne un dict
        {"path", "node_px", "img_size", "node_meta"} (assignés aux attributs
        self._graph_* ensuite, sur le thread principal, dans _render_dashboard)
        ou None si rien à tracer/erreur — la construction du widget zoomable
        se fait via _make_zoomable_picture, sur le thread principal."""
        try:
            total = graph.number_of_nodes()
            if total == 0:
                return None
            full = graph
            graph, pos, focus_id = self._graph_view(full, focus)
            n = graph.number_of_nodes()
            side = max(10, min(34, 8 + n * 0.12))
            GRAPH_DPI = 200  # fixe : doit être identique entre fig.dpi (utilisé pour
            # calculer les positions pixel des nœuds via transData) et le dpi de
            # savefig plus bas, sinon le clic sur nœud pointerait à côté.
            fig, ax = plt.subplots(figsize=(side, side * 0.72), dpi=GRAPH_DPI)

            for ntype, style in GRAPH_NODE_STYLE.items():
                nodelist = [nid for nid, d in graph.nodes(data=True) if d.get("type") == ntype]
                if not nodelist:
                    continue
                nx.draw_networkx_nodes(
                    graph, pos, nodelist=nodelist, node_color=style["color"],
                    node_size=style["size"], alpha=0.9, ax=ax, label=f"{t_const(style['label'], 'widgets/project_dashboard.py')} ({len(nodelist)})"
                )

            # Racine courante (entreprise ou nœud ayant le focus) : mise en évidence.
            nx.draw_networkx_nodes(graph, pos, nodelist=[focus_id], node_color="#FFD43B", node_size=520, edgecolors="black", linewidths=1.5, ax=ax)

            # Arêtes en multicolore selon le nœud SOURCE de la relation : plus
            # facile de suivre visuellement quelles liaisons partent d'une
            # App, d'un Modèle, d'une Vue, etc., au lieu d'un gris uniforme.
            # On garde une couleur de repli grise pour un type non répertorié.
            edgelist = list(graph.edges())
            edge_colors = []
            for u, _v in edgelist:
                src_type = graph.nodes[u].get("type")
                edge_colors.append(GRAPH_NODE_STYLE.get(src_type, {}).get("color", "#999999"))
            nx.draw_networkx_edges(graph, pos, edgelist=edgelist, alpha=0.5, arrows=n <= 600, arrowsize=6, width=0.7, ax=ax, edge_color=edge_colors)

            # Étiquettes : TOUS les nœuds sont maintenant nommés (avant, seuls
            # les nœuds structurants "app"/"django"/"tierce" l'étaient — le
            # reste apparaissait comme des points anonymes, illisible pour
            # savoir à quoi correspond quoi). Pour rester lisible malgré le
            # volume, les nœuds structurants gardent une police plus grande,
            # les autres une police réduite — et un léger fond blanc semi-
            # transparent derrière chaque texte pour qu'il ressorte des
            # arêtes qui se croisent partout.
            MAX_LABEL_CHARS = 10

            def _short_label(raw: str) -> str:
                name = raw.split(":", 1)[-1]
                if len(name) > MAX_LABEL_CHARS:
                    return name[:MAX_LABEL_CHARS - 1] + "…"
                return name

            label_types = {"company", "app", "django", "tierce"}
            major_labels = {nid: _short_label(nid) for nid, d in graph.nodes(data=True) if d.get("type") in label_types or nid == focus_id}
            minor_labels = {nid: _short_label(nid) for nid, d in graph.nodes(data=True) if d.get("type") not in label_types and nid != focus_id}

            label_bbox = dict(facecolor="white", alpha=0.65, edgecolor="none", pad=0.5)
            if n <= 600:   # au-delà, les petites étiquettes sont illisibles et très coûteuses à tracer
                nx.draw_networkx_labels(graph, pos, labels=minor_labels, font_size=6, ax=ax, bbox=label_bbox)
            nx.draw_networkx_labels(graph, pos, labels=major_labels, font_size=11, font_weight="bold", ax=ax, bbox=label_bbox)

            ax.set_title(tf("widgets/project_dashboard.py:keys:graph_title", n, graph.number_of_edges(), total), fontsize=13)
            ax.legend(loc="upper left", fontsize=10, framealpha=0.85, markerscale=0.7, ncol=2)
            ax.set_aspect("equal", adjustable="datalim")   # disposition en anneaux : cercles non déformés
            ax.axis("off")
            fig.tight_layout()

            # Positions pixel (espace image, origine haut-gauche) de chaque nœud —
            # calculées AVANT savefig, avec le même dpi, pour que le clic sur le
            # PNG affiché retombe exactement sur le bon nœud (voir _on_graph_clicked).
            fig.canvas.draw()
            img_w_px, img_h_px = fig.canvas.get_width_height()
            graph_node_px = {}
            for nid, (x, y) in pos.items():
                dx, dy = ax.transData.transform((x, y))
                graph_node_px[nid] = (dx, img_h_px - dy)
            graph_node_meta = {
                nid: {"type": d.get("type"), "file": d.get("file"), "name": d.get("name")}
                for nid, d in graph.nodes(data=True)
            }

            path = self._new_tmp_png()
            fig.savefig(path, dpi=GRAPH_DPI, transparent=False)
            plt.close(fig)

            # Fil d'Ariane : chemin entreprise -> racine courante dans le graphe complet.
            try:
                chain = nx.shortest_path(full.to_undirected(as_view=True), self._graph_root_id(), focus_id)
            except Exception:
                chain = [focus_id]
            crumb = [full.nodes[c].get("name") or c.split(":", 1)[-1] for c in chain]

            return {
                "path": path,
                "node_px": graph_node_px,
                "img_size": (img_w_px, img_h_px),
                "node_meta": graph_node_meta,
                "crumb": crumb,
            }
        except Exception as e:
            global_log(tf("widgets/project_dashboard.py:log:1969:23", e))
            return None

    def _prepare_charts(self, stats: dict, sys_stats: dict, graph) -> dict:
        """Génère (calcul + savefig) tous les PNG de graphiques du tableau de
        bord — appelé UNIQUEMENT depuis le thread d'arrière-plan de
        _start_scan (voir _work ci-dessus), jamais depuis le thread GTK
        principal, puisque _generate_chart_* ne fait que du calcul matplotlib/
        networkx pur + écriture disque (aucun appel GTK)."""
        charts = {"lines_by_ext": None, "apps_breakdown": None, "system_usage": None, "link_graph": None}
        if not HAS_CHARTS:
            return charts
        charts["lines_by_ext"] = self._generate_chart_lines_by_ext(stats["ext_lines"])
        charts["apps_breakdown"] = self._generate_chart_apps_breakdown(stats["apps_classified"])
        charts["system_usage"] = self._generate_chart_system_usage(sys_stats)
        if HAS_NETWORKX and graph is not None and graph.number_of_nodes() > 0:
            with self._graph_lock:
                charts["link_graph"] = self._generate_chart_link_graph(graph)
        return charts

    def _graph_view(self, full, focus=None):
        """Aperçu hiérarchique : au plus GRAPH_MAX_NODES nœuds (et liens) les plus proches de la racine, `focus` ou, à
        défaut, l'entreprise. Le graphe complet `full` n'est jamais modifié. Disposition en anneaux : un anneau par
        niveau de profondeur, les enfants regroupés sous leur parent. Retourne (sous-graphe, positions, racine)."""
        root = focus if focus in full else self._graph_root_id()
        und = full.to_undirected(as_view=True)
        parent, order = {root: None}, [root]
        for u, v in nx.bfs_edges(und, root):   # ordre de découverte = du plus proche au plus lointain
            if len(order) >= GRAPH_MAX_NODES:
                break
            parent[v] = u
            order.append(v)
        sub = full.subgraph(order)
        tree = {frozenset((v, p)) for v, p in parent.items() if p is not None}
        edges = [e for e in sub.edges() if frozenset(e) in tree] + [e for e in sub.edges() if frozenset(e) not in tree]
        view = nx.DiGraph()
        view.add_nodes_from((nid, full.nodes[nid]) for nid in order)
        view.add_edges_from(edges[:GRAPH_MAX_NODES])
        depth, layers = {root: 0}, [[root]]
        for v in order[1:]:
            depth[v] = depth[parent[v]] + 1
            if depth[v] == len(layers):
                layers.append([])
            layers[depth[v]].append(v)
        pos, ang, radius = {root: (0.0, 0.0)}, {root: 0.0}, 0.0
        for layer in layers[1:]:
            layer.sort(key=lambda v: ang[parent[v]])
            radius = max(radius + 1.0, len(layer) * 0.04)
            for i, v in enumerate(layer):
                ang[v] = 2 * math.pi * i / len(layer)
                pos[v] = (radius * math.cos(ang[v]), radius * math.sin(ang[v]))
        return view, pos, root

    def _fill_graph(self, link_data):
        """Place (ou remplace) le schéma calculé dans son conteneur, avec le fil d'Ariane."""
        holder = self._graph_holder
        while (child := holder.get_first_child()):
            holder.remove(child)
        if not link_data:
            return
        # Positions pixel + métadonnées calculées en arrière-plan (voir _generate_chart_link_graph) : assignées ici,
        # sur le thread principal, juste avant la construction du widget zoomable.
        self._graph_node_px = link_data["node_px"]
        self._graph_img_size = link_data["img_size"]
        self._graph_node_meta = link_data["node_meta"]
        self._graph_png_path = link_data["path"]  # toujours positionné avant le widget
        self._graph_crumb.set_text(tf("widgets/project_dashboard.py:keys:graph_crumb", " › ".join(link_data["crumb"])))
        try:
            img4 = self._make_zoomable_picture(link_data["path"])
        except Exception as ze:
            global_log(tf("widgets/project_dashboard.py:log:1750:31", ze))
            # Fallback : image non-zoomable mais PNG disponible pour export
            img4 = self._picture_from_path(link_data["path"], 400)
        if img4:
            holder.append(img4)
            self.btn_export_graph.set_sensitive(True)

    def _focus_graph(self, nid):
        """Donne le focus à `nid` (None = l'entreprise) : il devient la racine et les nœuds les plus proches (2000 au
        plus) partent de lui. Le tracé se fait en arrière-plan ; un focus plus récent rend l'ancien caduc."""
        if self._link_graph is None or self._graph_holder is None:
            return
        full = self._link_graph
        prev = getattr(self, "_focus_guard", None)
        if prev is not None:
            prev.invalidate()
        guard = self._focus_guard = StaleGuard()
        while (child := self._graph_holder.get_first_child()):
            self._graph_holder.remove(child)
        spinner = Gtk.Spinner(); spinner.start()
        self._graph_holder.append(spinner)

        def _work():
            with self._graph_lock:
                return self._generate_chart_link_graph(full, nid)

        def _on_done(result, _g=guard):
            if not _g.stale:
                self._fill_graph(result)

        def _on_error(exc, _g=guard):
            if not _g.stale:
                global_log(tf("widgets/project_dashboard.py:log:1969:23", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_graph_search(self, entry):
        """Entrée dans la recherche : le nœud trouvé (nom exact > début de nom > contient) prend le focus, qu'il
        figure ou non dans l'aperçu courant ; champ vide = retour à l'entreprise."""
        q = entry.get_text().strip().lower()
        if not q:
            self._focus_graph(None)
            return
        if self._link_graph is None:
            return
        best = None
        for nid, d in self._link_graph.nodes(data=True):
            low = (d.get("name") or nid.split(":", 1)[-1]).lower()
            tail = low.rsplit(".", 1)[-1]
            rank = 0 if q in (low, tail) else 1 if low.startswith(q) or tail.startswith(q) else 2 if q in low else None
            if rank is not None and (best is None or (rank, len(low), nid) < best[0]):
                best = ((rank, len(low), nid), nid)
        if best is None:
            self.show_toast(tf("widgets/project_dashboard.py:keys:graph_not_found", entry.get_text().strip()))
            return
        self._focus_graph(best[1])

    def _on_graph_node_click(self, img_x: float, img_y: float, n_press: int = 1):
        """Trouve le nœud du schéma de liaison le plus proche du clic (en espace
        pixel de l'image sauvegardée) et, s'il correspond à un fichier du projet,
        l'ouvre dans l'éditeur de blocs — sinon affiche juste un toast d'info
        (nœuds structurants sans fichier propre : App, module tiers, droit…)."""
        if not self._graph_node_px:
            return
        best_nid, best_dist = None, 1e18
        for nid, (nx_, ny_) in self._graph_node_px.items():
            d = (nx_ - img_x) ** 2 + (ny_ - img_y) ** 2
            if d < best_dist:
                best_dist, best_nid = d, nid
        # Seuil de tolérance en pixels (espace image 200dpi) — au-delà, on
        # considère que le clic visait le vide entre les nœuds, pas un nœud.
        if best_nid is None or best_dist > 28 ** 2:
            return
        meta = self._graph_node_meta.get(best_nid, {})
        ntype = meta.get("type")
        style = GRAPH_NODE_STYLE.get(ntype, {})
        label = meta.get("name") or best_nid.split(":", 1)[-1]
        rel_file = meta.get("file")
        info = f"{t_const(style.get('label', ntype), 'widgets/project_dashboard.py')} · {label}" + (f"  ({rel_file})" if rel_file else "")
        self.show_toast(info)
        if n_press < 2:   # clic simple : le nœud prend le focus (il devient la racine de l'aperçu)
            self._focus_graph(best_nid)
        elif rel_file and self.project_root:   # double-clic : ouvre le fichier dans l'éditeur
            full_path = self.project_root / rel_file
            if self.on_open_in_editor and full_path.exists():
                self.on_open_in_editor(str(full_path))

    def _make_zoomable_picture(self, image_path: str):
        """Enveloppe une image dans un conteneur zoomable/déplaçable : boutons +/-,
        molette+Ctrl, pincement tactile. Nécessaire pour un schéma dense où le texte
        est illisible à l'échelle par défaut."""
        picture = Gtk.Picture.new_for_filename(image_path)
        picture.set_content_fit(Gtk.ContentFit.CONTAIN)
        pixbuf = None
        try:
            from gi.repository import GdkPixbuf
            pixbuf = GdkPixbuf.Pixbuf.new_from_file(image_path)
            base_w, base_h = pixbuf.get_width(), pixbuf.get_height()
        except Exception:
            base_w, base_h = 1400, 1000
        # Taille d'affichage initiale (avant zoom) : limitée pour tenir dans le panneau
        display_scale = min(1.0, 1100 / base_w) if base_w else 1.0
        state = {"zoom": display_scale}

        def apply_zoom():
            picture.set_size_request(int(base_w * state["zoom"]), int(base_h * state["zoom"]))

        apply_zoom()

        # Clic sur un nœud du schéma : ouvre le fichier correspondant dans
        # l'éditeur de blocs (si connu) et affiche un toast d'info sinon —
        # voir les positions pixel calculées dans _chart_link_graph.
        click_ctrl = Gtk.GestureClick.new()
        def on_graph_click(gesture, n_press, x, y):
            zoom = state["zoom"] or 1.0
            img_x = x / zoom
            img_y = y / zoom
            self._on_graph_node_click(img_x, img_y, n_press)
        click_ctrl.connect("released", on_graph_click)
        picture.add_controller(click_ctrl)
        picture.set_cursor_from_name("pointer")

        scroller = Gtk.ScrolledWindow()
        scroller.set_overlay_scrolling(False)
        scroller.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroller.set_size_request(-1, 560)
        scroller.set_child(picture)

        def zoom_by(factor):
            state["zoom"] = max(0.2, min(4.0, state["zoom"] * factor))
            apply_zoom()

        def on_scroll(controller, dx, dy):
            zoom_by(1.1 if dy < 0 else (1 / 1.1))
            return True

        scroll_ctrl = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        scroll_ctrl.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        def on_scroll_ctrl(controller, dx, dy):
            state_mods = controller.get_current_event_state() if hasattr(controller, "get_current_event_state") else 0
            if state_mods & Gdk.ModifierType.CONTROL_MASK:
                zoom_by(1.1 if dy < 0 else (1 / 1.1))
                return True
            return False
        scroll_ctrl.connect("scroll", on_scroll_ctrl)
        scroller.add_controller(scroll_ctrl)

        zoom_gesture = Gtk.GestureZoom.new()
        zoom_gesture.connect("scale-changed", lambda g, scale: zoom_by(scale))
        scroller.add_controller(zoom_gesture)

        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        toolbar.set_margin_bottom(4)
        btn_out = Gtk.Button( icon_name="zoom-out-symbolic"); btn_out.set_tooltip_text(t("widgets/project_dashboard.py:1796:68"))
        btn_out.connect("clicked", lambda *_: zoom_by(1 / 1.25))
        btn_in = Gtk.Button( icon_name="zoom-in-symbolic"); btn_in.set_tooltip_text(t("widgets/project_dashboard.py:1798:66"))
        btn_in.connect("clicked", lambda *_: zoom_by(1.25))
        btn_reset = Gtk.Button( icon_name="edit-undo-symbolic"); btn_reset.set_tooltip_text(t("widgets/project_dashboard.py:1800:76"))
        def on_reset(*_):
            state["zoom"] = display_scale
            apply_zoom()
        btn_reset.connect("clicked", on_reset)
        hint = Gtk.Label(label=t("widgets/project_dashboard.py:1805:32"))
        hint.add_css_class("dim-label")
        toolbar.append(btn_out); toolbar.append(btn_in); toolbar.append(btn_reset); toolbar.append(hint)

        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        wrapper.append(toolbar)
        wrapper.append(scroller)
        return wrapper
