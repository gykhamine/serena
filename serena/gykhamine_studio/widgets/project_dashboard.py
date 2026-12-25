"""Tableau de bord du projet : statistiques de code + état système, graphiques seaborn,
et schéma de liaison complet (graphe) entre apps / modèles / vues / urls / templates /
formulaires / serializers / admin / commandes / modules tiers.

L'inspection des imports (et donc la détection des modules tiers) se fait directement en
parsant l'AST de chaque fichier .py du projet — pas de regex approximative sur le texte."""
from ..erreurs import signaler_erreur
from ..i18n import t, tf, t_const
from .dashboard_table import table_section
from ..ui_icons import tab_label_box
import os, re, sys, ast, math, threading, tempfile
from pathlib import Path
from collections import Counter

import gi
from ..spinner_pct import SpinnerPct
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

        root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

        # Actions de la fenêtre descendues sous la barre de titre (et non
        # plus dedans) : toutes les fenêtres de l'app suivent désormais la
        # même disposition, avec un bouton fermer systématiquement seul
        # dans la barre de titre (voir bind_window_close_controls).
        toolbar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        toolbar.set_halign(Gtk.Align.END)
        set_margins(toolbar, 10)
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

        self.spinner = SpinnerPct(); self.spinner.set_size_request(-1, -1)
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
        self.spinner = SpinnerPct(); self.spinner.set_size_request(-1, -1); self.spinner.start()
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
            graph = None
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
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        l1 = Gtk.Label(label=label, xalign=0, wrap=True); l1.set_width_chars(38); l1.set_max_width_chars(38)   # valeur juste à côté du libellé
        l2 = Gtk.Label(label=str(value), xalign=0, wrap=True, hexpand=True); l2.add_css_class("heading")
        box.append(l1); box.append(l2)
        return box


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
            self.content.append(table_section(t("widgets/project_dashboard.py:1308:40").strip(" :"), ("app",),
                                              [(x,) for x in stats["django_apps"]]))

        self._set_tab(1)

        # Éléments Django — noms complets, listes repliables
        self.content.append(self._section_title(t("widgets/project_dashboard.py:g:1556:48")))
        T = table_section
        A, N, F = "app", "name", "file"
        for titre, cle, cols, champs in (
                (t("widgets/project_dashboard.py:r:1558:12"), "models", (A, N, F), ("app", "name", "file")),
                (t("widgets/project_dashboard.py:v:1561:12"), "views", (A, N, "kind", F), ("app", "name", "kind", "file")),
                ("🧭 Routes d'URL", "urls", (A, "route", "view", N), ("app", "route", "view_expr", "name")),
                (t("widgets/project_dashboard.py:v:1570:12"), "forms", (A, N, F), ("app", "name", "file")),
                ("🔁 Serializers (DRF)", "serializers", (A, N, F), ("app", "name", "file")),
                (t("widgets/project_dashboard.py:r:1573:12"), "admin_registrations", (A, "model", F), ("app", "model", "file")),
                ("⌨️ Commandes manage.py", "commands", (A, N, F), ("app", "name", "file"))):
            self.content.append(T(titre, cols, [tuple(("/" if c == "route" else "") + str(x.get(c) or "") for c in champs)
                                                 for x in stats[cle]]))
        self.content.append(T("🌐 Templates (.html)", (F,), [(x,) for x in stats["templates_all"]]))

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

            # Une table par catégorie
            def table(titre, cols, lignes):
                if lignes:
                    self.content.append(table_section(titre, ("file", *cols), lignes))

            def noms(*cles):
                return [(g["file"], n) for g in generic for c in cles for n in g.get(c, [])]

            table(t("widgets/project_dashboard.py:r:1636:66"), ("name",), noms("functions"))
            table("🏛 Classes / structs / types", ("name",), noms("classes"))
            table(t("widgets/project_dashboard.py:r:1638:66"), ("name", "base"), [(g["file"], n, b) for g in generic for n, b in g.get("class_bases", {}).items()])
            table(t("widgets/project_dashboard.py:r:1639:66"), ("caller", "callee"), [(g["file"], a, b) for g in generic for a, b in g.get("calls", [])])
            table(t("widgets/project_dashboard.py:r:1640:71"), ("module",), noms("imports_local"))
            table("📦 Imports externes (tiers/stdlib)", ("module",), noms("imports_ext"))
            table(t("widgets/project_dashboard.py:r:1642:66"), ("name",), noms("controls"))
            table("🗄 Tables SQL", ("name",), noms("tables"))
            table(t("widgets/project_dashboard.py:v:1645:66"), ("name",), noms("procedures", "sql_views"))
            table(t("widgets/project_dashboard.py:r:1645:66"), ("name",), noms("rules", "at_rules"))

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
            self.content.append(table_section("⚙️ Settings", ("file",), [(x,) for x in stats["settings_files"]]))

        self._set_tab(2)

        # Modules & apps — issus de l'inspection directe des imports (AST)
        self.content.append(self._section_title(t("widgets/project_dashboard.py:g:1671:48")))
        ac = stats["apps_classified"]
        ic = stats["imports_classified"]
        self.content.append(self._stat_row("Apps Django built-in (INSTALLED_APPS)", len(ac["django"])))
        self.content.append(self._stat_row(t("widgets/project_dashboard.py:r:1675:43"), len(ac["locale"])))
        self.content.append(self._stat_row("Apps / packages tiers (INSTALLED_APPS)", len(ac["tierce"])))
        self.content.append(table_section(t("widgets/project_dashboard.py:r:1678:12"), ("module", "count"), ic["tierce"].most_common()))
        self.content.append(table_section(t("widgets/project_dashboard.py:r:1681:12"), ("module", "count"), ic["django"].most_common()))
        if stats["requirements"]:
            self.content.append(table_section("📄 requirements.txt", ("name",), [(x.strip(),) for x in stats["requirements"]]))

        gic = stats.get("generic_imports_classified")
        if gic and (gic["local"] or gic["ext"]):
            self.content.append(table_section(t("widgets/project_dashboard.py:r:1689:16"), ("module", "count"), gic["local"].most_common()))
            self.content.append(table_section(t("widgets/project_dashboard.py:r:1692:16"), ("module", "count"), gic["ext"].most_common()))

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


    def _prepare_charts(self, stats: dict, sys_stats: dict, graph) -> dict:
        """Génère (calcul + savefig) tous les PNG de graphiques du tableau de
        bord — appelé UNIQUEMENT depuis le thread d'arrière-plan de
        _start_scan (voir _work ci-dessus), jamais depuis le thread GTK
        principal, puisque _generate_chart_* ne fait que du calcul matplotlib/
        networkx pur + écriture disque (aucun appel GTK)."""
        charts = {}
        if not HAS_CHARTS:
            return charts
        charts["lines_by_ext"] = self._generate_chart_lines_by_ext(stats["ext_lines"])
        charts["apps_breakdown"] = self._generate_chart_apps_breakdown(stats["apps_classified"])
        charts["system_usage"] = self._generate_chart_system_usage(sys_stats)
        return charts






