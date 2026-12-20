"""tree_scan — icônes et scan de l'arbre de fichiers.

Extrait de `widgets/file_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from pathlib import Path
from ...config import global_log
from ...i18n import tf


#  WIDGETS
# ═══════════════════════════════════════════════════════════════════════
TYPE_ICONS = {"import": "📦", "class": "🏛", "function": "⚡", "separator": "─", "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐", "django_block": "🧩", "style": "🎨", "style_rule": "🎨", "script": "⚙️", "script_block": "⚡", "c_block": "⚙️", "logic_block": "🔁"}


# Extensions to ignore in file explorer
IGNORED_DIRS = {"__pycache__", "node_modules", ".git", ".venv", "venv", ".mypy_cache", ".pytest_cache", ".tox", "dist", "build", ".eggs", "*.egg-info"}


EXT_ICONS = {
    '.css': '🎨', '.scss': '🎨', '.sass': '🎨', '.less': '🎨',
    '.js': '⚡', '.jsx': '⚡', '.ts': '⚡', '.tsx': '⚡', '.mjs': '⚡',
    '.c': '⚙️', '.cpp': '⚙️', '.h': '⚙️', '.hpp': '⚙️', '.cc': '⚙️',
    '.sh': '📜', '.bash': '📜', '.zsh': '📜',
    '.html': '🌐', '.htm': '🌐', '.jinja': '🌐', '.jinja2': '🌐',
    '.py': '🐍', '.pyw': '🐍',
    '.json': '📋', '.xml': '📋', '.yaml': '📋', '.yml': '📋', '.toml': '📋',
    '.md': '📝', '.rst': '📝', '.txt': '📄',
    '.sql': '🗃', '.db': '🗃', '.sqlite': '🗃',
    '.rb': '💎', '.go': '🔵', '.rs': '🦀', '.java': '☕', '.kt': '🟣',
    '.php': '🐘', '.lua': '🌙',
    '.png': '🖼', '.jpg': '🖼', '.jpeg': '🖼', '.gif': '🖼', '.svg': '🖼', '.ico': '🖼',
    '.zip': '📦', '.tar': '📦', '.gz': '📦',
    '.dockerfile': '🐳', '.env': '🔒',
}


def file_row_props(name: str, is_folder: bool, selectionne: bool = False):
    """(texte, gras, couleur) d'une ligne de l'arbre de fichiers — source unique de l'apparence du File Panel,
    réutilisée par Deeper (arbre des fichiers du projet). Couleur : texte du thème (blanc en thème noir, noir en thème blanc),
    gris pour les fichiers cachés ; ligne sélectionnée : couleur de texte de la sélection (jamais la même que son fond,
    car la couleur posée ici par cellule l'emporte sur le CSS)."""
    from ...styles_unifie import couleur_texte, couleurs_selection
    color = couleurs_selection()[1] if selectionne else ("#888888" if name.startswith('.') else couleur_texte())
    if is_folder:
        return f"📁 {name}", True, color
    special = {"settings.py": "⚙", "manage.py": "⚙", "views.py": "👁", "models.py": "🗄", "urls.py": "🔗",
               "forms.py": "📝", "admin.py": "🛡", "tests.py": "🧪", "Dockerfile": "🐳", "Makefile": "📜",
               "README.md": "📖", ".env": "🔒"}
    icon = special.get(name) or EXT_ICONS.get(Path(name).suffix.lower(), "📄")
    return f"  {icon} {name}", False, color


def render_tree_text(root_name: str, nodes: list) -> str:
    """Formate `nodes` (structure renvoyée par scan_project_tree) en texte
    façon commande `tree` (├── / └── / │), avec `root_name` en première
    ligne. Utilisé par le bouton "Exporter l'arborescence" du File Panel."""
    lines = [root_name]

    def _walk(items: list, prefix: str):
        count = len(items)
        for i, node in enumerate(items):
            is_last = (i == count - 1)
            connector = "└── " if is_last else "├── "
            name = node["name"] + ("/" if node["is_folder"] else "")
            lines.append(f"{prefix}{connector}{name}")
            if node["is_folder"] and node["children"]:
                extension = "    " if is_last else "│   "
                _walk(node["children"], prefix + extension)

    _walk(nodes, "")
    return "\n".join(lines) + "\n"


def scan_project_tree(directory: Path, show_hidden: bool) -> list:
    """Parcourt récursivement `directory` et renvoie une structure de
    données pure (aucun appel GTK) : liste de dicts
    {"name", "path", "is_folder", "children"}. Conçu pour tourner sur
    un thread d'arrière-plan (voir async_utils.run_async, appelé par
    FilePanel.load_project()/_refresh_tree() et par Deeper) — GTK n'étant pas
    thread-safe, cette méthode ne doit JAMAIS toucher self.tree_store
    ni aucun widget ; c'est _populate_tree_from_scan() qui s'en charge
    ensuite sur le thread principal, à partir du résultat déjà prêt."""
    if not directory:
        return []
    try:
        if not directory.exists():
            return []

        entries = []
        for entry in directory.iterdir():
            if entry.name in IGNORED_DIRS and entry.name != "venv" and not (show_hidden and entry.name.startswith('.')):   # « venv » (créé par l'app) toujours visible, jamais parcouru
                continue  # dossiers cachés de la liste (.git, .venv...) : visibles dès que « fichiers cachés » est actif
            if entry.name.endswith('.egg-info') and not show_hidden:
                continue
            if not show_hidden and entry.name.startswith('.'):
                continue
            entries.append(entry)

        entries.sort(key=lambda p: (not p.is_dir(), p.name.lower()))

        nodes = []
        for entry in entries:
            try:
                is_folder = entry.is_dir()
                node = {"name": entry.name, "path": str(entry), "is_folder": is_folder,
                        "children": scan_project_tree(entry, show_hidden) if is_folder and entry.name not in IGNORED_DIRS else []}  # affichés, jamais parcourus (.git : milliers de fichiers)
                nodes.append(node)
            except PermissionError:
                signaler_erreur()
            except Exception as e:
                global_log(tf("widgets/file_panel/tree_scan.py:log:106:27", entry.name, e))
        return nodes
    except PermissionError:
        return []
    except Exception as e:
        global_log(tf("widgets/file_panel/tree_scan.py:log:111:19", directory, e))
        return []
