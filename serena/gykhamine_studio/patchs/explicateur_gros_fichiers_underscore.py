"""Dépendances (Expliquer) : (1) membres/sous-modules/modules dont le nom commence par « _ » enfin listés (seuls les __dunder__ restent
cachés, sauf __init__/__call__ d'une classe) ; (2) un code de plus de 300 lignes n'est plus envoyé d'un bloc : il est lu hors du
thread GTK puis réparti en morceaux (fonctions, classes, méthodes ; C/C++ et JS par leur analyseur ; sinon tranches de lignes) et
l'utilisateur choisit lequel expliquer. i18n fr/en. Idempotent."""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent


def patch(rel, old, new):
    p = R / rel
    s = p.read_text(encoding="utf-8")
    if new in s:
        return
    if s.count(old) != 1:
        sys.exit(f"ancre introuvable ou multiple dans {rel} : {old[:70]!r}")
    p.write_text(s.replace(old, new), encoding="utf-8")


# 1. Noms en « _ »
C = "callable_operation.py"
patch(C, '    for name in dir(mod):\n        if name.startswith("_"):\n            continue\n',
      '    for name in sorted(dir(mod), key=lambda n: (n.startswith("_"), n)):  # publics d\'abord, puis les « _privés »\n'
      '        if name.startswith("__") and name.endswith("__"):\n            continue\n')
patch(C, '    for name in dir(cls):\n        if name.startswith("_") and name not in ("__init__", "__call__"):\n            continue\n',
      '    for name in sorted(dir(cls), key=lambda n: (n.startswith("_"), n)):\n'
      '        if name.startswith("__") and name.endswith("__") and name not in ("__init__", "__call__"):\n            continue\n')
P = "python_environment_analyzer.py"
patch(P, "def list_stdlib_module_names() -> list[str]:", "def list_stdlib_module_names(private: bool = False) -> list[str]:")
patch(P, '        return sorted(n for n in names if not n.startswith("_"))',
      '        return sorted((n for n in names if private or not n.startswith("_")), key=lambda n: (n.startswith("_"), n))')
patch(P, '            if entry.name.startswith("_"):\n                continue\n            if entry.is_dir()',
      '            if entry.name.startswith("_") and not private:\n                continue\n            if entry.is_dir()')
patch(P, '    return sorted(n for n in discovered if not n.startswith("_"))',
      '    return sorted((n for n in discovered if private or not n.startswith("_")), key=lambda n: (n.startswith("_"), n))')
patch(P, "def list_submodules(module_name: str) -> list[ModuleTreeEntry]:",
      "def list_submodules(module_name: str, private: bool = False) -> list[ModuleTreeEntry]:")
patch(P, 'if sub_name in seen or sub_name.startswith("_"):', 'if sub_name in seen or (sub_name.startswith("_") and not private):')
U = "widgets/universal_builder_dialog.py"
patch(U, "for mod_name in pyenv.list_stdlib_module_names():", "for mod_name in pyenv.list_stdlib_module_names(private=True):")
patch(U, "for sub in pyenv.list_submodules(module_name):", "for sub in pyenv.list_submodules(module_name, private=True):")
patch(U, "                if not mod_name or mod_name.startswith(\"_\"):\n", "                if not mod_name:\n")

# 2. Découpage des longs codes
E = "widgets/external_module_inspector.py"
patch(E, "def get_real_code_for_op(op) -> str:", '''EXPLAIN_MAX_LINES = 300  # au-delà, « Expliquer » fait choisir un morceau au lieu d'envoyer tout le code d'un bloc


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
                parts.append((label, textwrap.dedent("\\n".join(lines[s - 1:n.end_lineno])), s))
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
                parts = [(f"{f.class_name}.{f.name}" if f.class_name else f.name, f.code, f.line_start + 1) for f in sc.callables] \\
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
            parts.append((tf("widgets/external_module_inspector.py:parts:range", i + 1, j), "\\n".join(lines[i:j]), i + 1))
            i = j
    return parts


def get_real_code_for_op(op) -> str:''')
patch(E, "from ..i18n import t\n", "from ..i18n import t, tf\n")

patch(U, '''    def _on_explain(self, *_):
        op = self._selected_op
        if op is None:
            return
        from .use_dialog import open_explain_dialog
        kind = {''', '''    def _on_explain(self, *_):
        """Le code réel est lu HORS du thread GTK (un fichier de milliers de lignes gelait la fenêtre) ; s'il dépasse
        EXPLAIN_MAX_LINES, l'utilisateur choisit d'abord le morceau à expliquer (_explain_show)."""
        op = self._selected_op
        if op is None:
            return
        self._set_status(t("widgets/universal_builder_dialog.py:parts:reading"))
        run_async(lambda: self._explain_code(op), lambda r: self._explain_show(op, *r), lambda e: self._set_status(str(e)))

    def _explain_code(self, op):
        """(nature, code, morceaux) du code à expliquer ; morceaux = [] si le code est court. Aucun widget touché ici."""
        from .external_module_inspector import split_code_parts, EXPLAIN_MAX_LINES
        kind = {''')
patch(U, '''        code = code or op.documentation or op.signature
        open_explain_dialog(self.get_root(), op.symbol, kind, code, self.ai_engine, log=self._set_status)
''', '''        code = code or op.documentation or op.signature
        parts = split_code_parts(code, op.language, op.source_file) if code.count("\\n") + 1 > EXPLAIN_MAX_LINES else []
        return kind, code, parts

    def _explain_show(self, op, kind, code, parts):
        """Code court : fenêtre Expliquer directement. Long code : liste filtrable des morceaux (fonctions, classes, méthodes ou
        tranches de lignes) ; le clic ouvre Expliquer sur ce morceau seulement."""
        from .use_dialog import open_explain_dialog
        root = self.get_root()

        def go(name, c):
            open_explain_dialog(root, name, kind, c, self.ai_engine, log=self._set_status)
        if not parts:
            return go(op.symbol, code)
        title = tf("widgets/universal_builder_dialog.py:parts:title", op.symbol)
        dlg = Gtk.Window(title=title, transient_for=root, modal=True)
        dlg.set_default_size(560, 640)
        enable_window_controls(dlg, title)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 10)
        search = Gtk.SearchEntry(placeholder_text=t("widgets/universal_builder_dialog.py:parts:search"))
        lb = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        for name, c in [(tf("widgets/universal_builder_dialog.py:parts:whole", code.count("\\n") + 1), code)] + [(p[0], p[1]) for p in parts]:
            row, rb = Gtk.ListBoxRow(), Gtk.Box(spacing=8)
            row._k = (op.symbol if c is code else name, c)
            rb.append(Gtk.Label(label=name, xalign=0, hexpand=True, ellipsize=3))
            rb.append(Gtk.Label(label=tf("widgets/universal_builder_dialog.py:parts:lines", c.count("\\n") + 1), css_classes=["dim-label"]))
            set_margins(rb, 4)
            row.set_child(rb)
            lb.append(row)
        lb.set_filter_func(lambda r: search.get_text().strip().lower() in r._k[0].lower())
        search.connect("search-changed", lambda *_: lb.invalidate_filter())
        lb.connect("row-activated", lambda _l, r: (dlg.close(), go(*r._k)))
        box.append(search)
        box.append(Gtk.ScrolledWindow(child=lb, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=200))
        dlg.set_child(box)
        dlg.present()
''')
patch(U, "from ..config import global_log, set_margins\n", "from ..config import global_log, set_margins, enable_window_controls\n")

FR = {
    "widgets/universal_builder_dialog.py:parts:title": "Expliquer « {0} » : quelle partie ?",
    "widgets/universal_builder_dialog.py:parts:search": "Filtrer par nom…",
    "widgets/universal_builder_dialog.py:parts:whole": "Tout le code ({0} lignes)",
    "widgets/universal_builder_dialog.py:parts:lines": "{0} lignes",
    "widgets/universal_builder_dialog.py:parts:reading": "Lecture du code…",
    "widgets/external_module_inspector.py:parts:range": "lignes {0}–{1}",
}
EN = {
    "widgets/universal_builder_dialog.py:parts:title": "Explain “{0}”: which part?",
    "widgets/universal_builder_dialog.py:parts:search": "Filter by name…",
    "widgets/universal_builder_dialog.py:parts:whole": "All the code ({0} lines)",
    "widgets/universal_builder_dialog.py:parts:lines": "{0} lines",
    "widgets/universal_builder_dialog.py:parts:reading": "Reading the code…",
    "widgets/external_module_inspector.py:parts:range": "lines {0}–{1}",
}
for lang, new in (("fr", FR), ("en", EN)):
    p = R / "i18n_defaults" / f"{lang}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    if all(d.get(k) == v for k, v in new.items()):
        continue
    d.update(new)
    p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")

# 3. Fichiers du projet en « _ » (_utils.py, __init__.py) : plus ignorés par le scan des modules de logique
patch("widgets/logic_module_analyzer.py", '        if p.name.startswith("_"):\n            continue\n        if p.stem in _EXCLUDED_STEMS:',
      '        if p.stem in _EXCLUDED_STEMS:  # les fichiers en « _ » (_utils.py, __init__.py) sont des modules comme les autres')
