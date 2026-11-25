"""Détection de projet Django — partagée entre l'éditeur settings.py et
l'éditeur urls.py.

Un projet Django « standard » créé par `django-admin startproject nom` a la
forme :

    project_root/
        manage.py
        nom/
            settings.py
            urls.py
            wsgi.py / asgi.py
        app1/
        app2/

Ces fonctions retrouvent settings.py, le urls.py racine (celui référencé par
ROOT_URLCONF) et la liste des apps locales (dossiers contenant models.py ou
apps.py), sans dépendre d'un nom de dossier particulier — pour fonctionner
avec n'importe quel projet, pas seulement ceux générés par Serena.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
import ast
import keyword
import re
from pathlib import Path

from .. import logic_ir
from ..parser import parse_blocks
from ..async_utils import run_async
from ..i18n import t, tf

_IGNORED_DIRS = {"__pycache__", ".git", "venv", "env", ".venv", "node_modules",
                  "migrations", "static", "media", "staticfiles", "templates",
                  # "build" : dossier généré par widgets/native_build_dialog.py
                  # pour un build CMake (cmake .. && make) — contient des
                  # stubs de détection de compilateur (CMakeCCompilerId.c…)
                  # et des .o, jamais du vrai code du projet ; sans cette
                  # exclusion, l'explorateur de dépendances (universal_
                  # builder_dialog._list_c_dir) et native_module_analyzer.
                  # find_native_files le proposeraient comme ressource C/C++.
                  "build"}


def find_manage_py(project_root: Path) -> Path | None:
    direct = project_root / "manage.py"
    if direct.is_file():
        return direct
    # certains projets ont un sous-dossier intermédiaire (ex. backend/manage.py)
    for p in project_root.glob("*/manage.py"):
        return p
    return None


def find_settings_py(project_root: Path) -> Path | None:
    """Retrouve settings.py : d'abord via manage.py (DJANGO_SETTINGS_MODULE),
    sinon par recherche directe dans l'arborescence (le premier settings.py
    hors dossiers ignorés)."""
    manage = find_manage_py(project_root)
    if manage:
        try:
            content = manage.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"DJANGO_SETTINGS_MODULE['\"]?\s*,\s*['\"]([\w\.]+)['\"]", content)
            if m:
                mod_path = m.group(1).replace(".", "/") + ".py"
                candidate = manage.parent / mod_path
                if candidate.is_file():
                    return candidate
        except Exception:
            signaler_erreur()
    for p in project_root.rglob("settings.py"):
        if not any(part in _IGNORED_DIRS for part in p.relative_to(project_root).parts):
            return p
    return None


def find_root_urls_py(project_root: Path, settings_path: Path | None = None) -> Path | None:
    """Retrouve le urls.py racine via ROOT_URLCONF dans settings.py, sinon le
    urls.py situé dans le même dossier que settings.py."""
    settings_path = settings_path or find_settings_py(project_root)
    if settings_path and settings_path.is_file():
        try:
            content = settings_path.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"ROOT_URLCONF\s*=\s*['\"]([\w\.]+)['\"]", content)
            if m:
                mod_path = m.group(1).replace(".", "/") + ".py"
                candidate = settings_path.parent.parent / mod_path if not (settings_path.parent / mod_path).is_file() else settings_path.parent / mod_path
                if candidate.is_file():
                    return candidate
        except Exception:
            signaler_erreur()
        sibling = settings_path.parent / "urls.py"
        if sibling.is_file():
            return sibling
    for p in project_root.rglob("urls.py"):
        if not any(part in _IGNORED_DIRS for part in p.relative_to(project_root).parts):
            return p
    return None


def find_local_apps(project_root: Path) -> list[dict]:
    """Liste les apps Django locales : dossiers de premier/second niveau
    contenant apps.py ou models.py. Retourne [{"name", "path", "has_urls"}]."""
    apps = []
    seen = set()
    # models/ views/ forms/ en PACKAGE (structure officielle Django, ex. engine/models/__init__.py) :
    # le dossier de l'app est le parent du package, pas le package lui-même.
    for depth_glob in ("*/apps.py", "*/models.py", "*/*/apps.py",
                       "*/models/__init__.py", "*/views/__init__.py", "*/forms/__init__.py"):
        for p in project_root.glob(depth_glob):
            app_dir = p.parent.parent if p.parent.name in ("models", "views", "forms") and p.name == "__init__.py" else p.parent
            if any(part in _IGNORED_DIRS for part in app_dir.relative_to(project_root).parts):
                continue
            if app_dir in seen:
                continue
            seen.add(app_dir)
            apps.append({
                "name": app_dir.name,
                "path": app_dir,
                "has_urls": (app_dir / "urls.py").is_file(),
            })
    apps.sort(key=lambda a: a["name"])
    return apps


def module_files(app_path: Path, name: str) -> list[Path]:
    """Fichiers qui composent le module `name` (models/views/forms/admin…) d'une app, que ce soit
    `name.py` (fichier unique) ou le package `name/` (structure officielle : `__init__.py` + sous-modules,
    y compris les parties `_header.py`/`_part_001.py` produites par scripts/scinder_module.py).
    `__init__.py` est exclu (il ne fait que ré-exporter). Liste vide si ni l'un ni l'autre n'existe."""
    single = app_path / f"{name}.py"
    files = [single] if single.is_file() else []
    pkg = app_path / name
    if pkg.is_dir():
        files += sorted(p for p in pkg.rglob("*.py")
                        if p.name != "__init__.py" and not any(part in _IGNORED_DIRS for part in p.relative_to(pkg).parts))
    return files


def default_module_file(app_path: Path, name: str) -> Path:
    """Fichier où AJOUTER une nouvelle classe/vue de `name` dans cette app.
    - `name.py` existe → ce fichier ;
    - sinon le package `name/` existe → sa dernière partie (`_part_NNN.py`, sinon le dernier sous-module) ;
    - sinon `name.py` (à créer). Évite de créer un `models.py` à côté d'un package `models/`
      (le package l'emporte à l'import : le nouveau fichier serait ignoré en silence)."""
    single = app_path / f"{name}.py"
    if single.is_file():
        return single
    pkg = app_path / name
    if pkg.is_dir():
        parts = sorted(pkg.glob("_part_*.py"))
        if parts:
            return parts[-1]
        subs = [p for p in sorted(pkg.glob("*.py")) if p.name != "__init__.py"]
        if subs:
            return subs[-1]
        return pkg / "__init__.py"
    return single


def find_local_apps_async(project_root: Path, on_done=None, on_error=None):
    """Variante asynchrone de `find_local_apps` — cette fonction est appelée
    au constructeur par la plupart des dialogues Django (forms/models/admin/
    urls/views/templatetags builders) ; sur un projet volumineux ou un
    répertoire réseau, le `glob()` peut prendre un temps notable. À utiliser
    à la place de l'appel direct dans tout nouveau dialogue (ou toute
    conversion ultérieure d'un dialogue existant) pour ne jamais scanner le
    disque sur le thread GTK."""
    return run_async(lambda: find_local_apps(project_root), on_done=on_done, on_error=on_error)


# ── Parsing des routes réelles (path()) ──────────────────────────────────────
# Utilisé par l'éditeur urls.py pour proposer de vrais formulaires (route /
# vue / nom) au lieu de se limiter à l'inclusion des apps.

_PATH_RE = re.compile(
    r'\bpath\(\s*r?["\']([^"\']*)["\']\s*,\s*'
    r'([^,()]+(?:\([^()]*\))?)\s*'
    r'(?:,\s*name\s*=\s*["\']([^"\']+)["\'])?\s*,?\s*\)'
)


def parse_url_patterns(urls_path: Path | None) -> list[dict]:
    """Extrait les path() « simples » (hors include()) d'un urls.py.

    Retourne [{"route", "view", "name"}]. Les path() qui appellent include()
    sont ignorés ici : ils relèvent de l'inclusion d'apps (voir
    parse_root_includes), pas des routes individuelles d'une app."""
    if not urls_path or not urls_path.is_file():
        return []
    try:
        content = urls_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return []
    patterns = []
    for m in _PATH_RE.finditer(content):
        route, view, name = m.group(1), m.group(2).strip(), m.group(3) or ""
        if "include(" in view:
            continue
        patterns.append({"route": route, "view": view, "name": name})
    return patterns


def parse_urlpatterns_nodes(urls_path: Path | None) -> tuple[list, str]:
    """Comme parse_url_patterns, mais pour L'ÉDITEUR (DjangoUrlsEditorDialog) :
    retourne un arbre logic_ir.LogicNode réel (une feuille "appel" par
    path()), jamais des dicts reconstruits par regex — §mandat « l'éditeur
    no-code doit récupérer le code existant exactement comme l'éditeur de
    bloc le récupère, pas par une décomposition indépendante ».

    parse_url_patterns() (regex, ci-dessus) reste utilisé tel quel par les
    lecteurs SEULS (ex. django_view_analyzer.py, tableau de bord en lecture
    seule) : ce n'est qu'un affichage, jamais une édition, donc pas
    concerné par ce mandat. Ici, en revanche, le résultat est directement
    muté par l'UI (logic_ir.set_call_arg/get_call_arg) puis réinjecté par
    logic_ir.render_list_body — le VRAI ast.Call de chaque route est donc
    la source de vérité du début à la fin, jamais un texte reconstruit.

    Les path() qui appellent include() sont ignorés (relèvent de
    l'inclusion d'apps — parse_root_includes), comme dans
    parse_url_patterns().

    Retourne (nodes, tail_extra). ``urlpatterns`` n'est pas toujours un
    pur littéral de liste : motif réel rencontré (engine/urls.py
    d'agentgy) — ``urlpatterns = [...] + urlpatterns_paiement +
    urlpatterns_wallet + urlpatterns_blockchain`` pour fusionner plusieurs
    urls.py. Une telle chaîne de concaténations (ast.BinOp / Add) est
    décomposée : le membre le plus à gauche doit être le littéral de
    liste (routes éditées ci-dessous) ; chaque opérande suivant est
    conservé tel quel — jamais aplati dans le littéral ni perdu — dans
    ``tail_extra`` (texte source déjà ast.unparse, ex.
    "urlpatterns_paiement + urlpatterns_wallet + urlpatterns_blockchain"),
    réinjecté par _build_app_urls_body au moment d'Enregistrer.
    Un urlpatterns absent, introuvable, ou dont le membre gauche de la
    chaîne n'est finalement pas un littéral de liste renvoie ([], "") —
    jamais une valeur inventée."""
    if not urls_path or not urls_path.is_file():
        return [], ""
    try:
        content = urls_path.read_text(encoding="utf-8", errors="replace")
        tree = ast.parse(content)
    except (OSError, SyntaxError):
        return [], ""
    for stmt in tree.body:
        if not isinstance(stmt, ast.Assign):
            continue
        if not any(isinstance(t, ast.Name) and t.id == "urlpatterns" for t in stmt.targets):
            continue
        value = stmt.value
        tail_parts: list[str] = []
        while isinstance(value, ast.BinOp) and isinstance(value.op, ast.Add):
            try:
                tail_parts.insert(0, ast.unparse(value.right).strip())
            except Exception:
                return [], ""
            value = value.left
        if not isinstance(value, ast.List):
            return [], ""
        elts = [e for e in value.elts if not _calls_include(e)]
        return logic_ir.build_list_body(elts), " + ".join(tail_parts)
    return [], ""


def _calls_include(elt: ast.expr) -> bool:
    """True si un élément de urlpatterns (un appel path()/re_path()) passe
    par include(...) dans l'un de ses arguments — ces routes relèvent de
    parse_root_includes (inclusion d'apps), pas des routes individuelles
    éditées ici."""
    if not isinstance(elt, ast.Call):
        return False
    candidates = list(elt.args) + [kw.value for kw in elt.keywords]
    return any(isinstance(a, ast.Call) and isinstance(a.func, ast.Name) and a.func.id == "include"
               for a in candidates)


def detect_view_names(app_path: Path) -> list[str]:
    """Repère les vues disponibles dans views.py d'une app : fonctions
    (def nom(request...)) et classes (class Nom(...View)). Retourne des
    expressions prêtes à l'emploi dans un path(), ex. "views.index" ou
    "views.ArticleList.as_view()"."""
    # views.py OU package views/ (les noms y sont ré-exportés par __init__.py : « views.nom » reste valable)
    view_files = module_files(app_path, "views")
    if not view_files:
        return []
    names = []
    for views_file in view_files:
        try:
            content = views_file.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        names += [f"views.{n}" for n in re.findall(r'^def\s+(\w+)\s*\(', content, re.MULTILINE)
                  if not n.startswith("_")]
        names += [f"views.{c}.as_view()" for c in re.findall(r'^class\s+(\w+)\s*\(', content, re.MULTILINE)]
    return sorted(set(names))


def parse_root_includes(urls_path: Path | None) -> dict[str, dict]:
    """Relit, dans le urls.py racine, les inclusions d'apps déjà écrites par
    l'éditeur (bloc GYSTUDIO:URLS_INCLUDES ou code équivalent) pour préremplir
    préfixe/namespace réels au lieu de valeurs par défaut arbitraires.
    Retourne {app_name: {"prefix", "namespace"}}."""
    if not urls_path or not urls_path.is_file():
        return {}
    try:
        content = urls_path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return {}
    result = {}
    pattern = re.compile(
        r'path\(\s*["\']([^"\']*)["\']\s*,\s*include\(\(\s*["\']([\w\.]+)\.urls["\']\s*,\s*'
        r'["\']([\w\.]+)["\']\s*\)\s*,\s*namespace\s*=\s*["\']([^"\']+)["\']\s*\)\s*\)'
    )
    for m in pattern.finditer(content):
        prefix, app_name, _label, namespace = m.groups()
        result[app_name] = {"prefix": prefix, "namespace": namespace}
    return result


def is_django_project(project_root: Path | None) -> bool:
    if not project_root:
        return False
    return find_manage_py(project_root) is not None or find_settings_py(project_root) is not None


# ── Édition idempotente par blocs marqués ────────────────────────────────────
# Chaque section gérée par les éditeurs est écrite entre deux commentaires
# marqueurs uniques. Ré-appliquer une section remplace uniquement son bloc
# (le reste du fichier — code déjà écrit par le développeur — n'est jamais
# touché) ; une première application ajoute le bloc en fin de fichier.

def marker_start(key: str) -> str:
    return f"# === GYSTUDIO:{key} START — géré par Serena, modifiable à la main ==="


def marker_end(key: str) -> str:
    return f"# === GYSTUDIO:{key} END ==="


def _start_regex(key: str) -> str:
    """Motif du marqueur de début : accepte aussi l'ancien libellé « Gykhamine Studio » (blocs déjà écrits dans des projets existants)."""
    return re.escape(f"# === GYSTUDIO:{key} START — géré par ") + r"(?:Gykhamine Studio|Serena)" + re.escape(", modifiable à la main ===")


def apply_block(file_path: Path, key: str, block_body: str, make_backup: bool = True) -> None:
    """Insère ou remplace le bloc marqué `key` dans file_path. Crée le fichier
    s'il n'existe pas encore. Sauvegarde une copie .bak avant toute écriture."""
    start = marker_start(key)
    end = marker_end(key)
    new_block = f"{start}\n{block_body.rstrip()}\n{end}\n"

    original = file_path.read_text(encoding="utf-8") if file_path.is_file() else ""
    pattern = re.compile(_start_regex(key) + r".*?" + re.escape(end) + r"\n?", re.DOTALL)

    if make_backup and file_path.is_file():  # un lot d'écritures sauvegarde UNE fois, avant la première (sinon le .bak ne garde que l'avant-dernier état)
        backup = file_path.with_suffix(file_path.suffix + ".bak")
        backup.write_text(original, encoding="utf-8")

    if pattern.search(original):
        updated = pattern.sub(new_block, original)
    else:
        sep = "\n\n" if original and not original.endswith("\n\n") else ""
        updated = original + sep + new_block

    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(updated, encoding="utf-8")


def remove_block(file_path: Path, key: str) -> None:
    if not file_path.is_file():
        return
    start = marker_start(key)
    end = marker_end(key)
    original = file_path.read_text(encoding="utf-8")
    pattern = re.compile(_start_regex(key) + r".*?" + re.escape(end) + r"\n?", re.DOTALL)
    updated = pattern.sub("", original)
    if updated != original:
        file_path.write_text(updated, encoding="utf-8")


# ── Lecture / écriture des réglages RÉELS d'un settings.py ───────────────────
# Toute assignation `NOM = valeur` (au premier niveau ou dans un if/try/for),
# telle qu'elle est dans le fichier : l'éditeur affiche ce que le fichier
# contient, pas une structure figée dans le code.

_NO_LITERAL = object()  # valeur qui n'est pas un littéral Python (appel, os.environ, calcul...)


def _assign_name(node) -> str | None:
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        return node.targets[0].id
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.value is not None:
        return node.target.id
    return None


def _walk_assignments(body, top=True):
    for node in body:
        name = _assign_name(node)
        if name:
            yield name, node, top
        elif not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            for field in ("body", "orelse", "finalbody"):
                yield from _walk_assignments(getattr(node, field, []), False)
            for handler in getattr(node, "handlers", []):
                yield from _walk_assignments(handler.body, False)


def read_settings_assignments(file_path: Path) -> list[dict]:
    """[{name, line, source, value (littéral ou _NO_LITERAL), block (clé GYSTUDIO ou None), top}]
    dans l'ordre du fichier."""
    src = file_path.read_text(encoding="utf-8", errors="replace")
    spans = [(m.group(1), src.count("\n", 0, m.start()) + 1, src.count("\n", 0, m.end()) + 1)
             for m in re.finditer(r"# === GYSTUDIO:(\w+) START.*?# === GYSTUDIO:\1 END ===", src, re.DOTALL)]
    out = []
    for name, node, top in _walk_assignments(ast.parse(src).body):
        try:
            value = ast.literal_eval(node.value)
        except Exception:
            value = _NO_LITERAL
        out.append({"name": name, "line": node.lineno, "source": ast.get_source_segment(src, node.value),
                    "value": value, "top": top,
                    "block": next((k for k, a, b in spans if a <= node.lineno <= b), None)})
    return out


def write_settings_assignments(file_path: Path, changes: dict, make_backup: bool = True) -> None:
    """changes: {(nom, ligne): "expression"} — remplace UNIQUEMENT l'expression de l'assignation
    située à cette ligne (le `NOM =` et le commentaire de fin de ligne restent). Aucune écriture si
    le fichier a changé depuis la lecture ou si le résultat n'est plus du Python valide."""
    src = file_path.read_text(encoding="utf-8")
    lines = src.split("\n")
    nodes = {(n, nd.lineno): nd for n, nd, _top in _walk_assignments(ast.parse(src).body)}
    for (name, line), expr in sorted(changes.items(), key=lambda kv: -kv[0][1]):
        nd = nodes.get((name, line))
        if nd is None:
            raise ValueError(tf("widgets/django_project_utils.py:r:429:29", name, line))
        v = nd.value
        head = lines[v.lineno - 1].encode()[:v.col_offset].decode()
        tail = lines[v.end_lineno - 1].encode()[v.end_col_offset:].decode()
        lines[v.lineno - 1:v.end_lineno] = [head + expr + tail]
    updated = "\n".join(lines)
    ast.parse(updated)
    if make_backup:
        file_path.with_suffix(file_path.suffix + ".bak").write_text(src, encoding="utf-8")
    file_path.write_text(updated, encoding="utf-8")


# ── Écriture chirurgicale générique par membre de classe ─────────────────────
# Même patron que django_admin_analyzer.write_modeladmin_attributes /
# write_appconfig_attributes, généralisé ici pour être partagé par TOUS les
# éditeurs no-code (DjangoModelsDialog, DjangoFormsDialog, en plus de
# ModelAdmin/AppConfig) : chaque champ/attribut/bloc imbriqué (Meta) est
# localisé par AST puis remplacé/ajouté/supprimé UNIQUEMENT sur ses propres
# lignes — tout le reste de la classe (méthodes, docstring, décorateurs,
# commentaires, attributs non gérés par l'éditeur) n'est jamais touché.
# Backup .bak + revérification ast.parse() avant toute écriture, comme
# partout ailleurs dans l'app.

def _find_class_by_name_and_line(tree: ast.Module, class_name: str, class_line_start: int) -> ast.ClassDef | None:
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == class_name and node.lineno == class_line_start:
            return node
    return None


def write_simple_attrs(
    source_file: Path,
    class_name: str,
    class_line_start: int,
    class_first_body_line: int,
    attr_lines: dict,
) -> None:
    """Réécrit chirurgicalement un ensemble d'attributs top-level (assignations
    simples `nom = ...` — champs de modèle/formulaire, attributs ModelAdmin…)
    d'une classe déjà localisée dans le fichier.
      attr_lines: {"nom": "    nom = valeur\\n"} pour ajouter/remplacer,
                  {"nom": None} pour supprimer l'attribut s'il existe.
    Un attribut absent de attr_lines n'est jamais touché, quelle que soit sa
    valeur actuelle — c'est l'appelant qui décide ce qui a changé."""
    if not source_file or not class_line_start:
        raise ValueError(tf("widgets/django_project_utils.py:r:474:25", class_name))
    src = source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)

    class_node = _find_class_by_name_and_line(tree, class_name, class_line_start)
    if class_node is None:
        raise ValueError(tf("widgets/django_project_utils.py:r:480:25", class_name, class_line_start))

    lines = src.splitlines(keepends=True)

    current_spans: dict[str, tuple[int, int]] = {}
    for item in class_node.body:
        if isinstance(item, ast.Assign) and len(item.targets) == 1 and isinstance(item.targets[0], ast.Name):
            current_spans[item.targets[0].id] = (item.lineno, item.end_lineno)

    edits: list[tuple[int, int, str | None]] = []
    insertions: list[str] = []
    for attr, text in attr_lines.items():
        if attr in current_spans:
            sl, el = current_spans[attr]
            edits.append((sl - 1, el - 1, text))
        elif text is not None:
            insertions.append(text)

    edits.sort(key=lambda e: e[0], reverse=True)
    for sl0, el0, text in edits:
        if text is None:
            del lines[sl0:el0 + 1]
        else:
            lines[sl0:el0 + 1] = [text]

    if insertions:
        insert_at = class_first_body_line - 1 if class_first_body_line else len(lines)
        for i, ln in enumerate(lines):
            if ln.lstrip().startswith(f"class {class_name}(") or ln.lstrip().startswith(f"class {class_name}:"):
                insert_at = i + 1
                break
        lines[insert_at:insert_at] = insertions

    updated = "".join(lines)
    ast.parse(updated)
    backup = source_file.with_suffix(source_file.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    source_file.write_text(updated, encoding="utf-8")


def write_other_attributes(
    source_file: Path,
    class_name: str,
    class_line_start: int,
    class_first_body_line: int,
    class_indent: str,
    attrs: dict,
) -> None:
    """Écrit/remplace des « autres attributs » (other_attributes) — assignations
    de classe simples (`nom = expr`) qui ne correspondent à aucun champ ou
    attribut structuré reconnu (ex. `objects = MonManager()`, `__all__ = [...]`,
    une constante de classe) mais qui sont conservées et désormais éditables au
    lieu de tomber dans les éléments atypiques en code brut.
      attrs: {"nom": "expression_source"} pour ajouter/remplacer,
             {"nom": None} ou {"nom": ""} pour supprimer l'attribut.
    Patch chirurgical via write_simple_attrs — même garde-fous (backup .bak,
    ast.parse de revérification), rien d'autre dans la classe n'est touché.
    """
    indent = class_indent or "    "
    attr_lines = {
        name: (f"{indent}{name} = {value}\n" if value else None)
        for name, value in attrs.items()
    }
    write_simple_attrs(source_file, class_name, class_line_start, class_first_body_line, attr_lines)


def write_nested_class_block(
    source_file: Path,
    class_name: str,
    class_line_start: int,
    nested_name: str,
    new_block: str | None,
) -> None:
    """Réécrit chirurgicalement une classe imbriquée (ex. `class Meta:`) d'une
    classe déjà localisée dans le fichier : remplace son bloc entier si elle
    existe déjà, l'ajoute en fin de classe si new_block est fourni et qu'elle
    n'existe pas encore, la supprime si new_block est None. Le reste de la
    classe parente (champs, méthodes, docstring, commentaires) n'est jamais
    touché.
      new_block: texte complet du bloc, ex. "    class Meta:\\n        ...\\n" """
    if not source_file or not class_line_start:
        raise ValueError(tf("widgets/django_project_utils.py:r:561:25", class_name))
    src = source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)

    class_node = _find_class_by_name_and_line(tree, class_name, class_line_start)
    if class_node is None:
        raise ValueError(tf("widgets/django_project_utils.py:r:567:25", class_name, class_line_start))

    nested_node = None
    for item in class_node.body:
        if isinstance(item, ast.ClassDef) and item.name == nested_name:
            nested_node = item
            break

    lines = src.splitlines(keepends=True)

    if nested_node is not None:
        sl, el = nested_node.lineno - 1, nested_node.end_lineno - 1
        if new_block is None:
            del lines[sl:el + 1]
        else:
            lines[sl:el + 1] = [new_block]
    elif new_block is not None:
        class_end_line = getattr(class_node, "end_lineno", class_node.lineno)
        sep = "\n" if not new_block.startswith("\n") else ""
        lines[class_end_line:class_end_line] = [sep + new_block]
    else:
        return

    updated = "".join(lines)
    ast.parse(updated)
    backup = source_file.with_suffix(source_file.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    source_file.write_text(updated, encoding="utf-8")


def write_class_docstring(
    source_file: Path,
    class_name: str,
    class_line_start: int,
    class_indent: str,
    new_docstring: str | None,
) -> None:
    """Réécrit chirurgicalement la docstring d'une classe (premier statement
    du corps, s'il s'agit d'une constante chaîne) : remplace si elle existe
    déjà, l'ajoute en tête de classe si new_docstring est fourni et qu'elle
    n'existe pas encore, la supprime si new_docstring est None. Le reste de
    la classe n'est jamais touché."""
    if not source_file or not class_line_start:
        raise ValueError(tf("widgets/django_project_utils.py:r:610:25", class_name))
    src = source_file.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(src)

    class_node = _find_class_by_name_and_line(tree, class_name, class_line_start)
    if class_node is None:
        raise ValueError(tf("widgets/django_project_utils.py:r:616:25", class_name, class_line_start))

    indent = class_indent or "    "
    has_doc = bool(class_node.body) and isinstance(class_node.body[0], ast.Expr) \
        and isinstance(class_node.body[0].value, ast.Constant) and isinstance(class_node.body[0].value.value, str)

    lines = src.splitlines(keepends=True)
    escaped = (new_docstring or "").replace('"""', '\\"\\"\\"')
    new_line = f'{indent}"""{escaped}"""\n' if new_docstring else None

    if has_doc:
        doc_node = class_node.body[0]
        sl, el = doc_node.lineno - 1, doc_node.end_lineno - 1
        if new_line is None:
            del lines[sl:el + 1]
        else:
            lines[sl:el + 1] = [new_line]
    elif new_line is not None:
        insert_at = class_node.lineno
        for i, ln in enumerate(lines):
            if ln.lstrip().startswith(f"class {class_name}(") or ln.lstrip().startswith(f"class {class_name}:"):
                insert_at = i + 1
                break
        lines[insert_at:insert_at] = [new_line]
    else:
        return

    updated = "".join(lines)
    ast.parse(updated)
    backup = source_file.with_suffix(source_file.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    source_file.write_text(updated, encoding="utf-8")


# ── Réordonnancement / suppression d'une définition top-level entière ────────
# Nécessaire pour que les cartes des éditeurs no-code (DjangoModelsDialog,
# DjangoFormsDialog, DjangoViewsBuilderDialog…) offrent les mêmes actions
# ⬆/⬇/✕ qu'une carte de l'éditeur de blocs, au niveau d'une classe/fonction
# top-level entière (pas seulement d'un attribut interne). Générique par
# nom : fonctionne aussi bien sur `class Nom(...):` que `def nom(...):`.
#
# IMPORTANT — back-end unique : ces deux fonctions ne font PLUS leur propre
# repérage/découpage AST du fichier. Elles délèguent à parser.parse_blocks(),
# le même parseur générique que celui utilisé par l'éditeur de blocs
# (widgets/block_editor_view.py), pour retrouver le bloc top-level visé. Le
# ⬆/⬇/✕ d'une carte no-code devient alors rigoureusement la même opération
# qu'un ⬆/⬇/✕ sur une carte de code : permuter/retirer une entrée de la
# liste de blocs, puis reconstruire le fichier par "".join(code des blocs).
# Il n'existe plus qu'un seul back-end de manipulation de blocs pour les
# deux front-ends (texte et no-code).

def _find_block_index(blocks: list[dict], name: str, line_start: int | None = None) -> int | None:
    """Retrouve, dans la liste de blocs produite par parser.parse_blocks(),
    l'index du bloc top-level (class/def) portant ce nom. Si line_start est
    fourni (ast node.lineno, 1-indexé, tel que stocké par les dialogues
    no-code), on vérifie en plus que cette ligne tombe bien dans l'étendue
    du bloc — l'étendue peut démarrer avant node.lineno si des décorateurs
    précèdent la classe/fonction, donc un test d'intervalle plutôt qu'une
    égalité stricte."""
    for idx, b in enumerate(blocks):
        if b.get("type") not in ("class", "function") or b.get("name") != name:
            continue
        if line_start is None or (b["start"] + 1) <= line_start <= (b["end"] + 1):
            return idx
    return None


def swap_top_level_defs(source_file: Path, name_a: str, name_b: str,
                         line_a: int | None = None, line_b: int | None = None) -> None:
    """Échange l'ordre physique de deux classes/fonctions top-level dans le
    fichier (bouton ⬆/⬇ d'une carte no-code) — via le back-end de l'éditeur
    de blocs : parse_blocks() découpe le fichier, les deux blocs sont
    permutés dans la liste, le fichier est reconstruit en recollant le code
    de chaque bloc dans l'ordre. Backup .bak + ast.parse de revérification
    avant toute écriture, comme le reste de ce module."""
    src = source_file.read_text(encoding="utf-8", errors="replace")
    blocks = parse_blocks(src, str(source_file))

    idx_a = _find_block_index(blocks, name_a, line_a)
    idx_b = _find_block_index(blocks, name_b, line_b)
    if idx_a is None or idx_b is None:
        raise ValueError(t("widgets/django_project_utils.py:r:697:25"))

    blocks[idx_a], blocks[idx_b] = blocks[idx_b], blocks[idx_a]
    updated = "".join(b["code"] for b in blocks)
    ast.parse(updated)  # revérification avant écriture
    backup = source_file.with_suffix(source_file.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    source_file.write_text(updated, encoding="utf-8")


def delete_top_level_def(source_file: Path, name: str, line_start: int | None = None) -> None:
    """Supprime intégralement une classe/fonction top-level du fichier
    (bouton ✕ d'une carte no-code) — même back-end que ⬆/⬇ ci-dessus :
    parse_blocks() découpe le fichier, le bloc visé est retiré de la liste,
    le fichier est reconstruit en recollant le code des blocs restants.
    Backup .bak + ast.parse de revérification avant toute écriture."""
    src = source_file.read_text(encoding="utf-8", errors="replace")
    blocks = parse_blocks(src, str(source_file))

    idx = _find_block_index(blocks, name, line_start)
    if idx is None:
        raise ValueError(tf("widgets/django_project_utils.py:r:718:25", name))

    del blocks[idx]
    updated = "".join(b["code"] for b in blocks)
    ast.parse(updated)
    backup = source_file.with_suffix(source_file.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    source_file.write_text(updated, encoding="utf-8")


_RENAME_DEF_TEMPLATE = r'^(\s*(?:async\s+)?def\s+){old}(\s*\()'
_RENAME_CLASS_TEMPLATE = r'^(\s*class\s+){old}(\s*[:\(])'


def rename_top_level_def(source_file: Path, old_name: str, new_name: str,
                          line_start: int | None = None) -> None:
    """Renomme une classe/fonction top-level (ex. une vue depuis le
    constructeur de vues) — édition chirurgicale identique en esprit à
    swap_top_level_defs/delete_top_level_def ci-dessus : seule la ligne
    `def`/`class` du bloc visé est modifiée (le corps, les décorateurs et
    tout le reste du fichier restent intacts, y compris d'éventuels appels
    récursifs internes qui référencent l'ancien nom — non réécrits, portée
    volontairement limitée à ce seul fichier). Les références EXTERNES
    (ex. urls.py) ne sont jamais touchées ici : chaque dialog reste
    responsable de ses propres écritures (voir project_graph.py) — c'est à
    l'appelant de signaler que la route associée doit être mise à jour dans
    l'Éditeur URLs. Backup .bak + ast.parse de revérification avant toute
    écriture, comme le reste de ce module."""
    if not new_name.isidentifier() or keyword.iskeyword(new_name):
        raise ValueError(tf("widgets/django_project_utils.py:r:747:25", new_name))

    src = source_file.read_text(encoding="utf-8", errors="replace")
    blocks = parse_blocks(src, str(source_file))

    idx = _find_block_index(blocks, old_name, line_start)
    if idx is None:
        raise ValueError(tf("widgets/django_project_utils.py:r:754:25", old_name))
    if new_name == old_name:
        return
    if any(i != idx and b.get("type") in ("class", "function") and b.get("name") == new_name
           for i, b in enumerate(blocks)):
        raise ValueError(tf("widgets/django_project_utils.py:r:759:25", new_name))

    block = blocks[idx]
    template = _RENAME_DEF_TEMPLATE if block["type"] == "function" else _RENAME_CLASS_TEMPLATE
    rx = re.compile(template.format(old=re.escape(old_name)), re.M)
    new_code, n = rx.subn(lambda m: m.group(1) + new_name + m.group(2), block["code"], count=1)
    if n == 0:
        raise ValueError(tf("widgets/django_project_utils.py:r:766:25", old_name))
    block["code"] = new_code
    block["name"] = new_name

    updated = "".join(b["code"] for b in blocks)
    ast.parse(updated)
    backup = source_file.with_suffix(source_file.suffix + ".bak")
    backup.write_text(src, encoding="utf-8")
    source_file.write_text(updated, encoding="utf-8")
