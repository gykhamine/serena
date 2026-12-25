"""Constructeur visuel no-code de templates Django — Serena
=========================================================================
Même patron que DjangoAdminBuilderDialog / DjangoMigrationsDialog / Django
MiddlewareCeleryDialog déjà présents dans le Control Panel : détection
automatique du projet, analyse (widgets/django_template_analyzer.py),
interface à onglets.

Portée (voir cahier des charges fourni par le client, fichier « Tp », 185 §
+ cahier « Écriture ») :
  • Colonne de gauche : liste des templates HTML détectés dans le projet.
  • Onglet « Structure » : arbre structurel unifié HTML + Django Template
    Language du template sélectionné (§2/§3/§20/§21) — PAS un rendu, une
    carte structurelle (§2) ; cliquer un noeud affiche son détail (classes/
    id, nature statique/dynamique/conditionnelle/générée §11-§15, règles
    CSS qui le concernent avec provenance fichier/ligne §166/§167).
    Pour un noeud "element" (§22, phase écriture) :
      - attributs éditables (ajout/modification/suppression, y compris
        class/id — sérialisation §18) ;
      - déplacer ▲▼ / dupliquer ⧉ / supprimer 🗑 parmi ses frères directs ;
      - insérer un nouvel élément enfant ;
      - éditer directement les propriétés CSS des règles qui le concernent.
  • Onglet « Classes & IDs » : catalogue projet (§163/§164/§165) — chaque
    classe/id avec tous ses usages et ses règles CSS.
  • Onglet « Diagnostics » : tout ce que détecte django_template_analyzer
    (id dupliqué, extends/include introuvable, sélecteur inutilisé, tag
    inconnu...) — §170, navigation vers le fichier via on_open_in_editor.

RÈGLE ABSOLUE (§172/§181) : le code source réel reste la seule source de
vérité. Chaque écriture ne touche QUE l'octet précis qu'elle décrit (jamais
de réécriture globale d'un fichier), un backup .bak est créé avant toute
modification, et un garde-fou anti-conflit refuse d'écrire si le fichier a
changé depuis l'analyse (voir django_template_analyzer.TemplateWriteError).
Après toute écriture, le graphe projet est reconstruit — §173, jamais
d'écritures enchaînées sur des objets Node/CssRule périmés."""
from __future__ import annotations
from ..i18n import t, tf, t_const
from ..ui_icons import tab_label_box
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import List

import gi
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Pango

from ..ui_icons import set_icon_label

from ..config import global_log, set_margins, enable_window_controls
from ..async_utils import run_async, StaleGuard, chunked
from .django_template_analyzer import (
    build_project_graph, css_rules_for_element, ProjectTemplateGraph, Node, CssRule,
    TemplateWriteError,
    can_write_structure, write_remove_element, write_duplicate_element,
    write_swap_siblings, move_element_among_siblings,
    can_write_insert, write_insert_element, write_insert_django_tag,
    can_write_django_tag_args, write_django_tag_args,
    can_insert_branch, write_insert_branch,
    can_remove_branch, write_remove_branch,
    move_branch_among_siblings, write_swap_branches,
    ALLOWED_BRANCH_KINDS as _ALLOWED_BRANCH_KINDS,
    can_write_css_rule, write_css_rule_properties,
    write_element_attrs,
    can_write_inner_text, read_element_inner_text, write_element_inner_text,
    list_page_selectors, find_selector_rule, get_or_create_css_rule, _default_css_target,
    locate_block_editor_block,
)
from .use_dialog import open_explain_dialog, read_code_slice
from . import css_catalog
from . import html_catalog
from . import django_tag_catalog
from .extra_stmts_editor import build_readonly_code_preview, can_edit_as_js, open_toplevel_js_editor
from .nocode.node_row import build_node_row
from .nocode.content_editor import ContentSourceEditor
from .nocode.syntax_palette import colorier_element
from .nocode.template_markup import node_markup, GENRES
from .nocode.syntax_palette import poser_markup
from .autosize_text import autosize_textview


def _collect_focus_roots(node: Node, lo: int, hi: int, acc: list) -> None:
    """Cherche, dans le sous-arbre de `node`, le(s) noeud(s) les plus haut
    placés dont la portée COMPLÈTE (line → end_line) tient dans [lo, hi]
    (lignes 1-indexées) — utilisé par le bouton 🧬 d'un bloc template
    (widgets/block_card.py) pour n'afficher que le fragment concerné dans
    l'onglet Structure, sans reconstruire un arbre séparé : on descend
    juste moins loin dans le MÊME schema.root que la vue non ciblée."""
    start = node.line
    end = node.end_line or start
    if start and lo <= start and end <= hi:
        acc.append(node)
        return
    for c in node.children:
        _collect_focus_roots(c, lo, hi, acc)

# ── Analyse de la construction dynamique JS ──────────────────────────────────
# Détecte les fonctions qui construisent du HTML via JS (template literals,
# innerHTML, createElement) dans les fichiers JS/HTML du projet de base.
# Même règle absolue que pour HTML : on ne réécrit que l'octet précis édité,
# backup .bak avant toute écriture, rechargement complet après.

_RE_FUNC_DECL = re.compile(
    r'(?:async\s+)?function\s+([A-Za-z_$][\w$]*)\s*\(([^)]*)\)\s*\{',
)
_RE_ARROW_FUNC = re.compile(
    r'(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s+)?\(([^)]*)\)\s*=>\s*\{',
)
# Template literals HTML dans .innerHTML = `...` ou buildCard(...)
_RE_INNERHTML_BLOCK = re.compile(
    r'(\.innerHTML\s*[+=]+\s*`)(.*?)(`)',
    re.DOTALL,
)
_RE_INNERHTML_STR = re.compile(
    r'(\.innerHTML\s*[+=]+\s*["\'])(.*?)(["\'])',
    re.DOTALL,
)
# Variables qui accumulent du HTML : html += `...` / html += "..."
_RE_HTML_ACCUM = re.compile(
    r'\bhtml\s*\+=\s*(?:`(.*?)`|["\']([^"\']*)["\'])',
    re.DOTALL,
)
# Déclaration let/const html = "..." / html = `...`
_RE_HTML_INIT = re.compile(
    r'\bhtml\s*=\s*(?:`(.*?)`|["\']([^"\']*)["\'])',
    re.DOTALL,
)


@dataclass
class JsDynBlock:
    """Un bloc de construction HTML dynamique détecté dans le JS."""
    func_name: str        # fonction englobante
    source_file: Path
    line_start: int       # 1-based, début du literal/statement
    line_end: int
    kind: str             # "innerHTML" | "html_accum" | "createElement"
    raw_js: str           # le code JS brut de ce bloc
    html_preview: str     # extrait HTML approximatif (template literal dé-backtickisé)


@dataclass
class JsDynFunction:
    """Fonction JS qui construit du HTML dynamiquement."""
    name: str
    source_file: Path
    line_start: int
    line_end: int
    params: str
    blocks: List[JsDynBlock] = field(default_factory=list)


def _count_lines_to(text: str, pos: int) -> int:
    """Ligne 1-based de la position pos dans text."""
    return text[:pos].count("\n") + 1


def _find_func_end(text: str, brace_open: int) -> int:
    """Trouve l'accolade fermante d'une fonction (comptage de profondeur)."""
    depth = 0
    i = brace_open
    in_str = None
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\" :
                i += 2
                continue
            if c == in_str:
                in_str = None
        elif c in ('"', "'"):
            in_str = c
        elif c == "`":
            # template literal : chercher le ` fermant (simplifié)
            i += 1
            depth_tl = 0
            while i < len(text):
                cc = text[i]
                if cc == "\\" :
                    i += 2
                    continue
                if cc == "${":
                    depth_tl += 1
                elif cc == "}" and depth_tl:
                    depth_tl -= 1
                elif cc == "`" and not depth_tl:
                    break
                i += 1
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return len(text) - 1


def _extract_html_from_literal(js_fragment: str) -> str:
    """Extrait une approximation HTML depuis un template literal JS.
    Remplace ${...} par ⟨expr⟩ pour lisibilité."""
    # Enlever les backticks entourants si présents
    s = js_fragment.strip()
    if s.startswith("`") and s.endswith("`"):
        s = s[1:-1]
    # Remplacer ${...} imbriqués par un placeholder
    result = []
    i = 0
    depth = 0
    while i < len(s):
        if s[i:i+2] == "${":
            depth += 1
            result.append("⟨")
            i += 2
        elif s[i] == "}" and depth:
            depth -= 1
            result.append("⟩")
            i += 1
        else:
            if not depth:
                result.append(s[i])
            i += 1
    preview = "".join(result)
    # Limiter à 400 chars pour l'affichage
    return preview[:400] + ("…" if len(preview) > 400 else "")


def scan_js_dynamic_builders(project_root: Path) -> List[JsDynFunction]:
    """Scanne tous les .js et .html du projet pour trouver les fonctions
    qui construisent du HTML dynamiquement."""
    results: List[JsDynFunction] = []
    # Chercher dans templates/ et static/
    globs = ["**/*.js", "**/templates/**/*.html"]
    seen: set[Path] = set()
    candidates: list[Path] = []
    for g in globs:
        for p in project_root.rglob(g.lstrip("**/")):
            if p not in seen and p.stat().st_size < 2_000_000:
                seen.add(p)
                candidates.append(p)

    for path in candidates:
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        # Trouver toutes les fonctions
        for pattern in (_RE_FUNC_DECL, _RE_ARROW_FUNC):
            for m in pattern.finditer(text):
                func_name = m.group(1)
                params = m.group(2).strip()
                brace_pos = text.index("{", m.start())
                func_end = _find_func_end(text, brace_pos)
                body = text[brace_pos + 1:func_end]

                # Vérifier si la fonction construit du HTML
                has_inner = _RE_INNERHTML_BLOCK.search(body) or _RE_INNERHTML_STR.search(body)
                has_accum = _RE_HTML_ACCUM.search(body) or _RE_HTML_INIT.search(body)
                has_create = "createElement" in body
                if not (has_inner or has_accum or has_create):
                    continue

                line_start = _count_lines_to(text, m.start())
                line_end = _count_lines_to(text, func_end)
                func = JsDynFunction(
                    name=func_name,
                    source_file=path,
                    line_start=line_start,
                    line_end=line_end,
                    params=params,
                )

                # Extraire les blocs HTML dans cette fonction
                offset = brace_pos + 1
                for bm in _RE_INNERHTML_BLOCK.finditer(body):
                    raw = bm.group(0)
                    ln = _count_lines_to(text, offset + bm.start())
                    ln_end = _count_lines_to(text, offset + bm.end())
                    func.blocks.append(JsDynBlock(
                        func_name=func_name, source_file=path,
                        line_start=ln, line_end=ln_end,
                        kind="innerHTML",
                        raw_js=raw,
                        html_preview=_extract_html_from_literal(bm.group(2)),
                    ))
                if not func.blocks:
                    for bm in _RE_HTML_ACCUM.finditer(body):
                        raw = bm.group(0)
                        ln = _count_lines_to(text, offset + bm.start())
                        ln_end = _count_lines_to(text, offset + bm.end())
                        content = bm.group(1) or bm.group(2) or ""
                        func.blocks.append(JsDynBlock(
                            func_name=func_name, source_file=path,
                            line_start=ln, line_end=ln_end,
                            kind="html_accum",
                            raw_js=raw,
                            html_preview=_extract_html_from_literal("`" + content + "`"),
                        ))

                results.append(func)

    results.sort(key=lambda f: (f.source_file.name, f.line_start))
    return results


def write_js_block(block: JsDynBlock, new_js: str) -> None:
    """Réécrit chirurgicalement un bloc JS dynamique dans le fichier source.
    Crée un backup .bak avant toute modification. Lève TemplateWriteError
    si le fichier a changé depuis l'analyse (garde-fou anti-conflit)."""
    path = block.source_file
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines(keepends=True)
    total = len(lines)
    if block.line_start > total or block.line_end > total:
        raise TemplateWriteError(
            tf("widgets/django_templates_dialog.py:r:313:12", path.name, block.line_start, block.line_end, total))
    # Vérifier que le contenu de la ligne de départ correspond encore
    ref_line = lines[block.line_start - 1]
    if block.raw_js[:30].strip() not in ref_line and block.raw_js[:30].strip():
        raise TemplateWriteError(
            tf("widgets/django_templates_dialog.py:r:320:12", block.line_start, path.name))
    # Backup
    bak = path.with_suffix(path.suffix + ".bak")
    shutil.copy2(path, bak)
    # Remplacement chirurgical des lignes concernées
    prefix = "".join(lines[:block.line_start - 1])
    suffix = "".join(lines[block.line_end:])
    new_text = prefix + new_js + ("\n" if not new_js.endswith("\n") else "") + suffix
    path.write_text(new_text, encoding="utf-8")

_KIND_ICON = {
    "element": "🏷",
    "django_block": "🔁",
    "django_tag": "🔧",
    "branch": "↳",
    "variable": "🔤",
    "comment": "💬",
}


def open_and_select_template(parent, project_root, log, template_name: str,
                              on_open_in_editor=None, project_graph=None, ai_engine=None):
    """Ouvre le Constructeur de Templates directement sur `template_name`
    (ex. "app/page.html", tel qu'utilisé dans un render() de vue) — point
    d'entrée de navigation croisée pour les constructeurs (Vues...) qui ne
    connaissent le template lié que par son nom Django, jamais par un
    chemin résolu. Même principe que django_models_dialog.
    open_and_select_model : résolution du nom vers un fichier réel via
    django_view_analyzer.resolve_template_path, puis `focus_path` (déjà
    géré par __init__ ci-dessous, utilisé jusqu'ici seulement par le
    bouton 🧬 de block_card.py). Si le nom ne résout à aucun fichier
    existant, le dialogue s'ouvre quand même sur la vue projet complète
    (jamais d'erreur bloquante)."""
    from .django_view_analyzer import resolve_template_path
    path = resolve_template_path(project_root, template_name) if project_root else None
    from ..nav_router import reuse
    dlg, fresh = reuse(("templates", str(project_root)), lambda: DjangoTemplateBuilderDialog(
        parent, project_root, log, on_open_in_editor=on_open_in_editor,
        project_graph=project_graph, ai_engine=ai_engine,
        focus_path=path, focus_line_range=None,
    ))
    if not fresh and path and path in getattr(getattr(dlg, "graph", None), "templates", ()):
        dlg._on_select_template(None, path)  # page déjà ouverte : même sélection que focus_path dans __init__
    dlg.present()
    return dlg


class DjangoTemplateBuilderDialog(Gtk.Window):
    """Explorateur + éditeur visuel structurel des templates Django d'un
    projet — HTML + CSS + Django Template Language."""

    def __init__(self, parent, project_root: Path | None, log_callback=None, on_open_in_editor=None,
                 project_graph=None, ai_engine=None, focus_path: Path | None = None,
                 focus_line_range: tuple[int, int] | None = None):
        super().__init__()
        self.set_default_size(1180, 820)
        if parent:
            win = parent.get_root() if not isinstance(parent, __import__("gi.repository", fromlist=["Gtk"]).Gtk.Window) else parent
            self.set_transient_for(win)
        enable_window_controls(self, t("widgets/django_templates_dialog.py:v:377:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        self.ai_engine = ai_engine
        # Graphe global (§178/§179) : passé par control_panel.py, permet de
        # savoir quelles vues rendent le template sélectionné. Optionnel —
        # reste utilisable seul (self.graph, ci-dessous, couvre déjà
        # extends/include/CSS en interne) si aucun graphe global n'est fourni.
        self.project_graph = project_graph
        self.graph: ProjectTemplateGraph | None = None
        self._selected_node: Node | None = None
        self._detail_box: Gtk.Box | None = None
        self._current_path: Path | None = None
        self._current_selector: str | None = None
        self._js_funcs: List[JsDynFunction] = []
        self._selected_js_func: JsDynFunction | None = None
        # Ouverture ciblée depuis le bouton 🧬 d'un bloc template
        # (widgets/block_card.py) : (lo, hi) en lignes 1-indexées du bloc
        # concerné. N'affecte QUE l'affichage de l'onglet Structure (les
        # autres onglets — Classes/CSS/Diagnostics/JS — restent
        # volontairement vue-projet complète, car ces informations ont du
        # sens même en dehors du bloc) ; jamais un second arbre en mémoire,
        # toujours le même schema.root que la vue non ciblée.
        self._focus_path = focus_path
        self._focus_range = focus_line_range

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(status, 10)
        root.append(status)
        self._status = status

        if not project_root:
            status.set_label(t("widgets/django_templates_dialog.py:416:30"))
            return

        # Analyse complète du projet (parsing HTML + CSS + résolution
        # extends/include, potentiellement des dizaines de fichiers) —
        # lancée sur un thread d'arrière-plan (async_utils.run_async) pour
        # ne jamais geler l'interface à l'ouverture du dialogue. Le reste
        # de la fenêtre (colonnes, onglets) n'est construit qu'une fois le
        # graphe prêt, dans `_on_project_scanned` ci-dessous.
        self._root_box = root
        spinner_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(spinner_row, 10)
        init_spinner = SpinnerPct()
        init_spinner.start()
        spinner_row.append(init_spinner)
        spinner_row.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:431:44")))
        root.append(spinner_row)
        self._init_spinner_row = spinner_row
        status.set_label(t("widgets/django_templates_dialog.py:434:26"))

        def _work():
            return build_project_graph(project_root)

        def _on_done(graph):
            self.graph = graph
            self._on_project_scanned()

        def _on_error(exc):
            status.set_label(tf("widgets/django_templates_dialog.py:445:31", type(exc).__name__, exc))
            self.log(tf("widgets/django_templates_dialog.py:r:446:21", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_project_scanned(self):
        """Construit le reste de la fenêtre une fois `self.graph` prêt
        (rappelé sur le thread GTK principal par run_async, voir __init__)."""
        root = self._root_box
        if self._init_spinner_row is not None:
            root.remove(self._init_spinner_row)
            self._init_spinner_row = None

        banner = Adw.Banner(
            title=t("widgets/django_templates_dialog.py:459:18"),
            revealed=True,
        )
        root.append(banner)

        # §division « onglets séparés par tâche » (demande du 19/09/2026) :
        # plus de colonne de gauche (liste des templates) toujours visible
        # à côté des onglets — la liste des fichiers rejoint désormais
        # l'onglet Structure (seul onglet où elle a un sens, voir
        # _build_structure_page) comme un sous-onglet de plus, au lieu
        # d'être en permanence à l'écran quel que soit l'onglet actif.
        self.notebook = Gtk.Notebook()
        self.notebook.set_vexpand(True)
        root.append(self.notebook)

        structure_page = self._build_structure_page()
        self.notebook.append_page(structure_page, tab_label_box("find-location-symbolic", "Structure"))

        # §fusion demandée : classes/id/sélecteur CSS n'étaient qu'une seule
        # et même notion présentée trois fois (onglet Classes & IDs, onglet
        # Sélecteurs CSS, panneau "règles applicables" d'un élément) — un
        # seul onglet désormais, le sélecteur CSS comme base commune ;
        # chaque sélecteur affiche aussi ses usages (ex-onglet Classes & IDs).
        css_sel_page = self._build_css_selectors_page()
        self.notebook.append_page(css_sel_page, tab_label_box("edit-find-symbolic", t("widgets/django_templates_dialog.py:g:483:84")))

        js_dyn_page = self._build_js_dynamic_page()
        self.notebook.append_page(js_dyn_page, tab_label_box("flash-symbolic", "JS Dynamique"))

        self._refresh_status()
        self._populate_css_selectors_box()
        self._populate_js_dynamic_box()

        if self._focus_path and self._focus_path in self.graph.templates:
            self._on_select_template(None, self._focus_path)
            self.notebook.set_current_page(0)  # 🧭 Structure
        else:
            first = sorted(self.graph.templates)[0] if self.graph.templates else None
            if first:
                self._on_select_template(None, first)

    def _rel(self, path: Path) -> str:
        try:
            return str(path.relative_to(self.project_root))
        except Exception:
            return str(path)

    def _open(self, path: Path | None):
        if path and self.on_open_in_editor:
            self.on_open_in_editor(path)

    # ── Rafraîchissement après écriture ──────────────────────────────────────
    def _refresh_status(self):
        n_tpl = len([s for s in self.graph.templates.values() if s])
        n_err = len([s for s in self.graph.templates.values() if not s])
        self._status.set_label(
            tf("widgets/django_templates_dialog.py:g:515:12", n_tpl)
            + (tf("widgets/django_templates_dialog.py:g:516:15", n_err) if n_err else "")
            + tf("widgets/django_templates_dialog.py:g:517:14", len(self.graph.css_rules))
        )

    @chunked()
    def _populate_left_box(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt
        if not self.graph.templates:
            self._left_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:529:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
        for path in sorted(self.graph.templates):
            rel = self._rel(path)
            btn = Gtk.Button()
            btn.set_has_frame(False)
            schema = self.graph.templates[path]
            icon = "📄" if schema else "⚠️"
            set_icon_label(btn, icon, str(rel), wrap=True)
            btn.connect("clicked", self._on_select_template, path)
            self._left_box.append(btn)
            yield

    def _reload_graph(self, status_msg: str | None = None):
        """Reconstruit le graphe projet après une écriture (§173) et
        rafraîchit les trois onglets. Les objets Node/CssRule d'avant cet
        appel sont désormais périmés — jamais les réutiliser.

        Le nouveau scan complet du projet (build_project_graph) est lancé
        sur un thread d'arrière-plan (async_utils.run_async) — même raison
        qu'à l'ouverture du dialogue (__init__) : ne jamais geler
        l'interface après une simple modification d'élément. Un StaleGuard
        ignore le résultat d'un rechargement devenu obsolète si une autre
        écriture relance un rechargement avant la fin du précédent."""
        if status_msg:
            self.log(status_msg)

        prev_guard = getattr(self, "_reload_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._reload_guard = guard
        root_project = self.project_root

        def _work():
            return build_project_graph(root_project)

        def _on_done(graph, _g=guard):
            if _g.stale or self.project_root != root_project:
                return  # un rechargement plus récent a déjà pris le relais
            self.graph = graph
            self._refresh_status()
            self._populate_left_box()
            self._populate_css_selectors_box()
            self._populate_js_dynamic_box()
            cur = self._current_path
            if cur and cur in self.graph.templates:
                self._on_select_template(None, cur)
            elif self.graph.templates:
                self._on_select_template(None, sorted(self.graph.templates)[0])
            if self._current_selector:
                self._open_selector_detail(self._current_selector)

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/django_templates_dialog.py:r:585:21", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ── Onglet Structure ─────────────────────────────────────────────────────
    def _build_structure_page(self) -> Gtk.Widget:
        # §division « onglets séparés par tâche » : la liste des fichiers
        # (ex-colonne de gauche globale), le rendu no-code de la structure
        # (ex-panneau gauche du Paned) et le détail/édition (ex-panneau
        # droit) sont désormais 3 sous-onglets, jamais affichés ensemble —
        # aucune des méthodes qui peuplent ces 3 boîtes (_populate_left_box,
        # _on_select_template/_append_node_row, _on_select_node...) n'est
        # modifiée : elles continuent de cibler les mêmes self._left_box/
        # _tree_box/_detail_box, seul leur conteneur change.
        sub = Gtk.Notebook()
        sub.set_vexpand(True)
        self._structure_subnb = sub

        files_scroll = Gtk.ScrolledWindow()
        files_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        files_scroll.set_vexpand(True)
        self._left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(self._left_box, 8)
        files_scroll.set_child(self._left_box)
        sub.append_page(files_scroll, tab_label_box("folder-symbolic", t("widgets/django_templates_dialog.py:g:607:71")))
        self._populate_left_box()

        tree_scroll = Gtk.ScrolledWindow()
        tree_scroll.set_vexpand(True)
        self._tree_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        set_margins(self._tree_box, 8)
        tree_scroll.set_child(self._tree_box)
        sub.append_page(tree_scroll, tab_label_box("view-reveal-symbolic", "Visualisation"))

        detail_scroll = Gtk.ScrolledWindow()
        detail_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self._detail_box, 12)
        detail_scroll.set_child(self._detail_box)
        sub.append_page(detail_scroll, tab_label_box("document-edit-symbolic", t("widgets/django_templates_dialog.py:g:622:79")))

        self._detail_box.append(Gtk.Label(
            label=t("widgets/django_templates_dialog.py:627:18"),
            xalign=0, css_classes=["dim-label"], wrap=True))

        return sub

    @chunked()
    def _on_select_template(self, _btn, path: Path):
        schema = self.graph.templates.get(path)
        child = self._tree_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._tree_box.remove(child)
            child = nxt

        self._current_path = path
        header = Gtk.Label(label=f"📄 {self._rel(path)}", xalign=0, css_classes=["control-section-title"])
        self._tree_box.append(header)

        if not schema:
            self._tree_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:646:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return

        meta_bits = []
        if schema.extends:
            meta_bits.append(f"extends « {schema.extends} »")
        if schema.blocks:
            meta_bits.append(f"{len(schema.blocks)} bloc(s) : {', '.join(sorted(schema.blocks))}")
        if schema.includes:
            meta_bits.append(f"{len(schema.includes)} include(s)")
        if meta_bits:
            self._tree_box.append(Gtk.Label(
                label=" · ".join(meta_bits), xalign=0, wrap=True, css_classes=["dim-label"]))

        self._append_cross_module_section(path)

        if self._focus_range and path == self._focus_path:
            lo, hi = self._focus_range
            roots: list[Node] = []
            for child_node in schema.root.children:
                _collect_focus_roots(child_node, lo, hi, roots)
            self._tree_box.append(Gtk.Label(
                label=tf("widgets/django_templates_dialog.py:g:667:22", lo, hi),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            if not roots:
                self._tree_box.append(Gtk.Label(
                    label=t("widgets/django_templates_dialog.py:674:27"),
                    xalign=0, wrap=True, css_classes=["dim-label"]))
            for r in roots:
                yield from self._append_node_row(r)
            return

        # §division « onglets séparés par tâche » : le fichier vient d'être
        # choisi dans l'onglet 📁 Fichiers, on bascule vers 👁 Visualisation
        # pour afficher son arbre sans clic supplémentaire. (§asynchrone 24/10/2026 : l'arbre
        # se trace par tranches — on bascule AVANT, les premières lignes sont déjà visibles.)
        if getattr(self, "_structure_subnb", None) is not None:
            self._structure_subnb.set_current_page(1)

        for child_node in schema.root.children:
            yield from self._append_node_row(child_node)

    def _append_cross_module_section(self, path: Path):
        """Section « Utilisé par ces vues » — graphe global §178/§179.
        N'apparaît que si control_panel.py a fourni un project_graph ; ne
        casse rien si ce n'est pas le cas (rétro-compatible)."""
        if not self.project_graph:
            return

        views = self.project_graph.views_for_template(path)
        if views:
            self._tree_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:699:23"), xalign=0, css_classes=["dim-label"]))
            views_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            for v in views:
                btn_v = Gtk.Button(label=f"{v.name} ({v.source_file.name})")
                btn_v.set_has_frame(False)
                btn_v.add_css_class("dim-label")
                btn_v.set_tooltip_text(tf("widgets/django_templates_dialog.py:706:41", v.name))
                btn_v.connect(
                    "clicked",
                    lambda *_, n=v.name, a=v.source_file.parent.name: self._open_view_by_name(n, a))
                views_row.append(btn_v)
            self._tree_box.append(views_row)
        else:
            self._tree_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:713:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        file_diags = [d for d in self.project_graph.diagnostics_for_file(path)
                      if d.link == "vues->templates"]
        for d in file_diags:
            icon = {"error": "❌", "warning": "⚠️", "info": "ℹ️"}.get(d.severity, "•")
            self._tree_box.append(Gtk.Label(
                label=f"{icon} {d.message}", xalign=0, wrap=True, css_classes=["dim-label"]))

    def _open_view_by_name(self, name: str, app_hint: str | None = None):
        from .django_views_builder_dialog import open_and_select_view
        open_and_select_view(self.get_root(), self.project_root, self.log, name,
                              app_hint=app_hint, project_graph=self.project_graph,
                              ai_engine=self.ai_engine)

    def _node_label(self, node: Node) -> str:
        icon = _KIND_ICON.get(node.kind, "•")
        if node.kind == "element":
            bits = node.tag
            if node.id_value:
                bits += f"  #{node.id_value}" + ("(dyn)" if node.id_dynamic else "")
            static_cls = [c.name for c in node.classes if c.kind == "static"]
            other_cls = [c for c in node.classes if c.kind != "static"]
            if static_cls:
                bits += "  ." + " .".join(static_cls)
            if other_cls:
                bits += "  ⚡" + ",".join(f"{c.kind}:{c.name}" for c in other_cls)
            return f"{icon} {bits}"
        if node.kind == "django_block":
            return f"{icon} {{% {node.tag} {node.args} %}}".rstrip()
        if node.kind == "branch":
            return f"{icon} {{% {node.tag} {node.args} %}}".rstrip()
        if node.kind == "django_tag":
            return f"{icon} {{% {node.tag} {node.args} %}}".rstrip()
        if node.kind == "variable":
            return f"{icon} {{{{ {node.args} }}}}"
        if node.kind == "comment":
            return f"{icon} {{# ... #}}"
        return f"{icon} {node.kind}"

    def _append_node_row(self, node: Node):
        # §uniformisation (17/09/2026) : même patron que build_node_row —
        # icône séparée du libellé, cadre "logic-node-box", boutons ▲▼⧉🗑.
        # Contrairement aux listes « carte » (urls/middleware/readme), les
        # boutons restent toujours présents mais grisés à une extrémité
        # (up_sensitive/down_sensitive) : dans un arbre indenté, faire
        # apparaître/disparaître des boutons casserait l'alignement des
        # colonnes d'une ligne à l'autre.
        icon = _KIND_ICON.get(node.kind, "•")
        label_text = self._node_label(node)
        if label_text.startswith(icon + " "):
            label_text = label_text[len(icon) + 1:]
        btn = Gtk.Button()
        btn.set_has_frame(False)
        set_icon_label(btn, icon, label_text.replace("⚡", "dyn "), ellipsize=True)
        poser_markup(btn.get_child().get_last_child(), lambda n=node: node_markup(n))
        btn.connect("clicked", self._on_select_node, node)

        editable = node.kind in ("element", "django_block", "django_tag")
        ok = editable and can_write_structure(node)[0]
        if ok:
            row = build_node_row(
                icon, btn,
                on_move_up=lambda n=node: self._on_move_element(None, n, "up"),
                on_move_down=lambda n=node: self._on_move_element(None, n, "down"),
                on_duplicate=lambda n=node: self._on_duplicate_element(None, n),
                on_delete=lambda n=node: self._on_remove_element(None, n),
                delete_tooltip=t("widgets/django_templates_dialog.py:r:781:31"),
                up_sensitive=move_element_among_siblings(node, "up") is not None,
                down_sensitive=move_element_among_siblings(node, "down") is not None)
        else:
            row = build_node_row(icon, btn)
        row.set_margin_start(14 * node.depth)

        self._tree_box.append(row)
        yield
        for c in node.children:
            yield from self._append_node_row(c)

    # ── Actions structurelles (§22) ──────────────────────────────────────────
    def _on_move_element(self, _btn, node: Node, direction: str):
        sib = move_element_among_siblings(node, direction)
        if sib is None:
            return
        try:
            write_swap_siblings(node, sib)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:803:27", node.tag))

    def _on_duplicate_element(self, _btn, node: Node):
        try:
            write_duplicate_element(node)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:811:27", node.tag))

    def _on_remove_element(self, _btn, node: Node):
        try:
            write_remove_element(node)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:819:27", node.tag))

    def _on_select_node(self, _btn, node: Node):
        self._selected_node = node
        # §division « onglets séparés par tâche » : bascule vers ✏️ Détails
        # / Édition dès qu'un noeud est choisi dans 👁 Visualisation.
        if getattr(self, "_structure_subnb", None) is not None:
            self._structure_subnb.set_current_page(2)
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        titre = Gtk.Label(xalign=0, wrap=True, css_classes=["control-section-title"])
        poser_markup(titre, lambda: node_markup(node))
        self._detail_box.append(titre)
        self._detail_box.append(Gtk.Label(
            label=tf("widgets/django_templates_dialog.py:836:20", node.line) + (f"–{node.end_line}" if node.end_line else ""),
            xalign=0, css_classes=["dim-label"]))
        editor_block = locate_block_editor_block(node.source_file, node.line)
        if editor_block:
            self._detail_box.append(Gtk.Label(
                label=tf("widgets/django_templates_dialog.py:g:838:22", t_const(str(editor_block.get('name', editor_block.get('type'))), "parser.py"), editor_block['start'] + 1, editor_block['end'] + 1),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        if node.kind == "element":
            self._build_element_editor(node)
        elif node.kind in ("django_block", "django_tag", "branch"):
            self._build_django_tag_args_editor(node)
            # §récursivité conteneurs : un {% if %}/{% for %}/{% block %}...
            # est un conteneur au même titre qu'une balise HTML — on peut y
            # ajouter des enfants (HTML ou Django) exactement de la même
            # façon, jamais un simple bloc de texte figé.
            ok_ins, _reason_ins = can_write_insert(node)
            if ok_ins:
                self._detail_box.append(Gtk.Separator())
                self._detail_box.append(Gtk.Label(
                    label=t("widgets/django_templates_dialog.py:856:27"), xalign=0, css_classes=["control-section-title"]))
                self._detail_box.append(self._build_html_insert_box(node))
                self._detail_box.append(Gtk.Label(
                    label=t("widgets/django_templates_dialog.py:859:27"), xalign=0,
                    css_classes=["control-section-title"]))
                self._detail_box.append(self._build_django_tag_insert_box(node))
        elif node.kind == "variable":
            root_name = node.args.split(".")[0].split("|")[0].strip()
            origin = None
            schema = self.graph.templates.get(self._current_path)
            if schema:
                origin = schema.context_vars.get(root_name)
            if origin:
                self._detail_box.append(self._readonly_text(f"origine probable de « {root_name} » : {origin}"))

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_open = Gtk.Button( icon_name="folder-open-symbolic")
        btn_open.set_tooltip_text(t("widgets/django_templates_dialog.py:873:35"))
        btn_open.connect("clicked", lambda *_: self._open(self._current_path))
        btn_row.append(btn_open)
        if node.kind != "root":
            btn_explain = Gtk.Button( icon_name="help-about-symbolic")
            btn_explain.set_tooltip_text(t("widgets/django_templates_dialog.py:878:42"))
            btn_explain.connect("clicked", lambda *_, n=node: open_explain_dialog(
                self, self._node_label(n), f"template_{n.kind}",
                read_code_slice(self._current_path, n.line, n.end_line or n.line),
                self.ai_engine, log=self.log))
            btn_row.append(btn_explain)
        btn_row.set_halign(Gtk.Align.START)
        self._detail_box.append(btn_row)

    # ── Édition d'un élément : attributs + insertion + CSS ──────────────────
    def _build_django_tag_args_editor(self, node: Node):
        """§1 du bilan « éditer une balise Django déjà existante » : la
        condition d'un {% if %}, l'itération d'un {% for %}, les
        assignations d'un {% with %}, la branche d'un {% elif %}, les
        paramètres d'un tag personnalisé — tout ça était affiché en texte
        brut lecture seule (« args bruts : ... »). Même mécanique
        d'édition qu'un attribut HTML : une entrée pré-remplie + un bouton
        Enregistrer, en écriture réelle sur le fichier (write_django_tag_args),
        jamais une simulation en mémoire."""
        self._detail_box.append(Gtk.Label(
            label=f"{{% {node.tag} ... %}}", xalign=0, css_classes=["control-section-title"]))
        ok, reason = can_write_django_tag_args(node)
        if not ok:
            self._detail_box.append(self._readonly_text(
                f"args bruts : {node.args or t("widgets/django_templates_dialog.py:g:900:45")}\n({reason})"))
            return
        entry = Gtk.Entry(text=node.args, hexpand=True,
                           placeholder_text=t("widgets/django_templates_dialog.py:905:45"))
        self._detail_box.append(entry)
        save_btn = Gtk.Button( icon_name="document-save-symbolic")
        save_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:908:35"))
        save_btn.set_halign(Gtk.Align.START)
        save_btn.connect("clicked", lambda *_a, n=node, e=entry: self._on_save_django_tag_args(n, e))
        self._detail_box.append(save_btn)

        # §2 du bilan « philosophie du constructeur de logique » : les
        # branches (elif/else pour if, empty pour for) deviennent de vrais
        # noeuds qu'on ajoute/supprime/réordonne — jamais un bloc de texte
        # figé qu'il faudrait retaper à la main pour changer sa structure.
        if node.kind == "branch":
            self._detail_box.append(Gtk.Separator())
            # §uniformisation (17/09/2026) : même build_node_row que
            # l'arbre de structure ci-dessus, contenu = juste le libellé
            # de la branche (le formulaire de condition est déjà affiché
            # au-dessus par ce même appelant).
            ok_del, reason_del = can_remove_branch(node)
            row = build_node_row(
                _KIND_ICON.get(node.kind, "•"),
                Gtk.Label(label=f"{{% {node.tag} %}}", xalign=0),
                on_move_up=(lambda n=node: self._on_move_branch(None, n, "up")) if node.tag == "elif" else None,
                on_move_down=(lambda n=node: self._on_move_branch(None, n, "down")) if node.tag == "elif" else None,
                on_delete=lambda n=node: self._on_remove_branch(None, n),
                delete_tooltip=tf("widgets/django_templates_dialog.py:r:931:31", node.tag),
                delete_sensitive=ok_del, delete_tooltip_disabled=reason_del,
                up_sensitive=(move_branch_among_siblings(node, "up") is not None) if node.tag == "elif" else True,
                down_sensitive=(move_branch_among_siblings(node, "down") is not None) if node.tag == "elif" else True)
            self._detail_box.append(row)
        elif node.kind == "django_block" and node.tag in _ALLOWED_BRANCH_KINDS:
            self._detail_box.append(Gtk.Separator())
            self._detail_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:938:23"), xalign=0, css_classes=["control-section-title"]))
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            for kind in _ALLOWED_BRANCH_KINDS[node.tag]:
                ok_b, reason_b = can_insert_branch(node, kind)
                btn = Gtk.Button()
                set_icon_label(btn, "➕", f"{{% {kind} %}}")
                btn.set_sensitive(ok_b)
                if not ok_b:
                    btn.set_tooltip_text(reason_b)
                if kind == "elif":
                    cond_entry = Gtk.Entry(placeholder_text="condition", hexpand=True)
                    row.append(cond_entry)
                    btn.connect("clicked", lambda *_a, n=node, k=kind, e=cond_entry:
                                self._on_insert_branch(n, k, e.get_text()))
                else:
                    btn.connect("clicked", lambda *_a, n=node, k=kind: self._on_insert_branch(n, k, ""))
                row.append(btn)
            self._detail_box.append(row)

    def _on_insert_branch(self, block_node: Node, branch_kind: str, args: str):
        try:
            write_insert_branch(block_node, branch_kind, args)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:964:27", branch_kind))

    def _on_remove_branch(self, _btn, node: Node):
        try:
            write_remove_branch(node)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:972:27", node.tag))

    def _on_move_branch(self, _btn, node: Node, direction: str):
        sib = move_branch_among_siblings(node, direction)
        if sib is None:
            return
        try:
            write_swap_branches(node, sib)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(t("widgets/django_templates_dialog.py:r:983:27"))

    def _on_save_django_tag_args(self, node: Node, entry: Gtk.Entry):
        try:
            write_django_tag_args(node, entry.get_text())
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:991:27", node.tag))

    def _build_element_editor(self, node: Node):
        self._detail_box.append(Gtk.Label(
            label=t("widgets/django_templates_dialog.py:994:19"), xalign=0, css_classes=["control-section-title"]))

        attrs_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for name, val in node.attrs.items():
            attrs_box.append(self._make_kv_row(name, val))
        add_row = self._make_add_row(attrs_box, "attribut", "valeur")
        attrs_box.append(add_row)
        self._detail_box.append(attrs_box)

        save_btn = Gtk.Button( icon_name="document-save-symbolic")
        save_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1004:35"))
        save_btn.set_halign(Gtk.Align.START)
        save_btn.connect("clicked", lambda *_a, n=node, b=attrs_box: self._on_save_attrs(n, b))
        self._detail_box.append(save_btn)

        # §correctif « JS en lecture seule » : le contenu d'un <script> (ou
        # <title>/tout élément texte) n'était accessible nulle part dans le
        # constructeur — seul le fichier .js externe l'était (onglet ⚡ JS
        # Dynamique). Le texte entre balise ouvrante et fermante est
        # maintenant éditable ici, avec la même assistance no-code que pour
        # un bloc de logique (LogicEditorWidget) — même bouton, même patron,
        # que dans l'onglet JS Dynamique.
        ok_txt, _reason_txt = can_write_inner_text(node)
        if ok_txt:
            self._detail_box.append(Gtk.Separator())
            self._detail_box.append(self._build_inner_text_editor(node))

        ok_ins, reason_ins = can_write_insert(node)
        if ok_ins:
            self._detail_box.append(Gtk.Separator())
            self._detail_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:1025:23"), xalign=0, css_classes=["control-section-title"]))
            self._detail_box.append(self._build_html_insert_box(node))
            self._detail_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:1028:23"), xalign=0,
                css_classes=["control-section-title"]))
            self._detail_box.append(self._build_django_tag_insert_box(node))

        # §fusion CSS : les règles qui concernent CET élément précis restent
        # visibles ici (provenance/traçabilité), mais éditées avec le MÊME
        # éditeur (catalogue uniquement pour ajouter, jamais de texte libre)
        # que l'onglet Sélecteurs CSS — un seul mécanisme, jamais deux.
        rules = css_rules_for_element(self.graph, node)
        self._detail_box.append(Gtk.Separator())
        if rules:
            self._detail_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:1040:23"), xalign=0,
                css_classes=["control-section-title"]))
            for sel, rule in rules:
                self._detail_box.append(self._build_css_rule_editor(sel, rule))
        else:
            self._detail_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:1046:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

    # ── Contenu texte interne (JS d'un <script>, texte d'un <title>...) ─────
    def _build_inner_text_editor(self, node: Node) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.append(Gtk.Label(
            label=t("widgets/django_templates_dialog.py:1053:19"), xalign=0, css_classes=["control-section-title"]))
        try:
            text = read_element_inner_text(node)
        except TemplateWriteError as e:
            box.append(Gtk.Label(label=f"⚠️ {e}", xalign=0, wrap=True, css_classes=["dim-label"]))
            return box

        state = {"src": text}
        preview_slot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(preview_slot)
        lang = "js" if node.tag == "script" else ("css" if node.tag == "style" else "html")

        def _refresh_preview():
            child = preview_slot.get_first_child()
            while child is not None:
                nxt = child.get_next_sibling()
                preview_slot.remove(child)
                child = nxt
            if state["src"].strip():
                preview_slot.append(build_readonly_code_preview(state["src"], lang))
            else:
                preview_slot.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1074:53"), xalign=0, css_classes=["dim-label"]))

        _refresh_preview()

        actions_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        if node.tag == "script" and can_edit_as_js(text):
            edit_btn = Gtk.Button( icon_name="applications-development-symbolic")
            edit_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1081:39"))
            edit_btn.add_css_class("suggested-action")
            edit_btn.set_halign(Gtk.Align.START)

            def _on_edit(*_a, n=node):
                def _apply(new_js):
                    state["src"] = new_js
                    _refresh_preview()
                    try:
                        write_element_inner_text(n, new_js)
                    except TemplateWriteError as e:
                        self.log(f"⚠️ {e}")
                        return
                    self._reload_graph(t("widgets/django_templates_dialog.py:r:1095:39"))

                open_toplevel_js_editor(
                    self, t("widgets/django_templates_dialog.py:r:1095:26"), state["src"],
                    on_save=_apply, ai_engine=self.ai_engine, log=self.log,
                )

            edit_btn.connect("clicked", _on_edit)
            actions_row.append(edit_btn)
        elif node.tag == "script":
            box.append(Gtk.Label(
                xalign=0, wrap=True, css_classes=["dim-label"],
                label=t("widgets/django_templates_dialog.py:1107:22")))
        else:
            # <title>/autre élément texte simple : édition directe en texte,
            # pas de no-code (pas de logique imbriquée à assister ici).
            entry = ContentSourceEditor(text, lang)
            box.append(entry)
            save_btn = Gtk.Button( icon_name="document-save-symbolic")
            save_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1114:39"))
            save_btn.set_halign(Gtk.Align.START)

            def _on_save_plain(*_a, n=node, e=entry):
                try:
                    write_element_inner_text(n, e.get_text())
                except TemplateWriteError as ex:
                    self.log(f"⚠️ {ex}")
                    return
                self._reload_graph(tf("widgets/django_templates_dialog.py:r:1123:35", n.tag))

            save_btn.connect("clicked", _on_save_plain)
            actions_row.append(save_btn)

        box.append(actions_row)
        return box

    # ── Catalogue de balises HTML (même pattern que _build_catalog_picker
    # pour le CSS, appliqué au NOM de la balise) : catégorie -> balise ->
    # Expliquer / Documenter / attributs usuels pré-remplis, puis le
    # formulaire existant (tag/attrs/texte) reste inchangé — on ne
    # duplique pas write_insert_element, on se contente de ne plus jamais
    # laisser taper le nom de la balise à la main. ──────────────────────
    def _build_html_insert_box(self, parent_node: Node) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        by_cat = html_catalog.catalog_by_category()

        cat_dd = Gtk.DropDown(model=Gtk.StringList.new(html_catalog.categories_affichees()))
        tag_dd = Gtk.DropDown()
        doc_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False)
        attrs_presets_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        attrs_presets_box.set_halign(Gtk.Align.START)

        tag_entry = Gtk.Entry(editable=False, can_focus=False)
        attrs_entry = Gtk.Entry(placeholder_text=t('widgets/django_templates_dialog.py:1148:50'))
        text_entry = ContentSourceEditor()
        text_entry.set_placeholder_text(t("widgets/django_templates_dialog.py:1149:49"))

        def _clear_box(b: Gtk.Box):
            c = b.get_first_child()
            while c:
                n = c.get_next_sibling()
                b.remove(c)
                c = n

        def _current_tags() -> list:
            cat = html_catalog.CATEGORIES[cat_dd.get_selected()]
            return by_cat.get(cat, [])

        def _refresh_explain(*_a):
            tags = _current_tags()
            idx = tag_dd.get_selected()
            doc_lbl.set_visible(False)
            _clear_box(attrs_presets_box)
            if not tags or idx is None or idx >= len(tags) or idx < 0:
                tag_entry.set_text("")
                text_entry.set_sensitive(True)
                return
            entry = tags[idx]
            tag_entry.set_text(entry.tag)
            doc_lbl.set_label(entry.doc_url)
            for attr_name, attr_val in entry.attrs:
                preset_text = f'{attr_name}="{attr_val}"' if attr_val else attr_name
                pbtn = Gtk.Button(label=preset_text, css_classes=["flat"])
                pbtn.connect("clicked", lambda _b, t=preset_text: attrs_entry.set_text(
                    (attrs_entry.get_text() + " " + t).strip()))
                attrs_presets_box.append(pbtn)
            if entry.void:
                text_entry.set_text("")
                text_entry.set_sensitive(False)
                text_entry.set_placeholder_text(t("widgets/django_templates_dialog.py:1183:49"))
            else:
                text_entry.set_sensitive(True)
                text_entry.set_placeholder_text(t("widgets/django_templates_dialog.py:1186:49"))

        def _refresh_tag_model(*_a):
            tags = _current_tags()
            names = [t.tag for t in tags] or [t("widgets/catalogues:aucune:balise")]
            tag_dd.set_model(Gtk.StringList.new(names))
            tag_dd.set_selected(0)
            _refresh_explain()

        cat_dd.connect("notify::selected", _refresh_tag_model)
        tag_dd.connect("notify::selected", _refresh_explain)
        _refresh_tag_model()

        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1199:36"), xalign=0))
        box.append(cat_dd)
        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1201:36"), xalign=0))
        box.append(tag_dd)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        explain_btn = Gtk.Button( icon_name="help-about-symbolic")
        explain_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1206:38"))

        def _on_explain(*_a):
            # Même correctif que pour le CSS : on envoie la balise réellement
            # proposée à l'écran (nom + attributs déjà saisis/pré-remplis +
            # contenu texte éventuel) à l'IA — jamais le texte figé du
            # catalogue.
            tags = _current_tags()
            idx = tag_dd.get_selected()
            if not tags or idx is None or idx >= len(tags) or idx < 0:
                return
            tag = tags[idx].tag
            attrs = attrs_entry.get_text().strip()
            attrs_part = f" {attrs}" if attrs else ""
            if tags[idx].void:
                code = f"<{tag}{attrs_part}>"
            else:
                text = text_entry.get_text().strip()
                code = f"<{tag}{attrs_part}>{text}</{tag}>"
            open_explain_dialog(self, tag, "html_tag", code, self.ai_engine, log=self.log)

        explain_btn.connect("clicked", _on_explain)
        doc_btn = Gtk.Button( icon_name="help-contents-symbolic")
        doc_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1229:34"))
        doc_btn.connect("clicked", lambda *_a: doc_lbl.set_visible(not doc_lbl.get_visible()))
        btn_row.append(explain_btn)
        btn_row.append(doc_btn)
        box.append(btn_row)
        box.append(doc_lbl)

        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1236:36"), xalign=0, css_classes=["dim-label"]))
        box.append(attrs_presets_box)

        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1239:36"), xalign=0))
        box.append(tag_entry)
        box.append(attrs_entry)
        box.append(text_entry)

        insert_btn = Gtk.Button( icon_name="view-grid-symbolic")
        insert_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1245:37"))
        insert_btn.add_css_class("suggested-action")
        insert_btn.set_halign(Gtk.Align.START)
        insert_btn.connect(
            "clicked", lambda *_a, n=parent_node: self._on_insert_child(n, tag_entry, attrs_entry, text_entry))
        box.append(insert_btn)
        return box

    # ── Catalogue de balises Django Template Language (§ « assistance aux
    # tags/conditions/boucles ») — même pattern EXACT que le catalogue HTML
    # ci-dessus : catégorie -> tag -> gabarit pré-rempli éditable (champ par
    # espace réservé) -> Expliquer / Documenter -> Utiliser. Un tag
    # "conteneur" (if/for/block/with...) redevient un vrai noeud
    # "django_block" au rechargement, avec ses propres enfants éditables de
    # la même façon, récursivement (§ philosophie logic_editor_widget :
    # les structures imbriquées sont des conteneurs qu'on édite, jamais du
    # texte plat qu'on retape). ─────────────────────────────────────────
    def _build_django_tag_insert_box(self, parent_node: Node) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        by_cat = django_tag_catalog.catalog_by_category()

        cat_dd = Gtk.DropDown(model=Gtk.StringList.new(django_tag_catalog.categories_affichees()))
        tag_dd = Gtk.DropDown()
        doc_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False)
        template_view = ContentSourceEditor()

        def _current_tags() -> list:
            cat = django_tag_catalog.CATEGORIES[cat_dd.get_selected()]
            return by_cat.get(cat, [])

        def _refresh_explain(*_a):
            tags = _current_tags()
            idx = tag_dd.get_selected()
            doc_lbl.set_visible(False)
            if not tags or idx is None or idx >= len(tags) or idx < 0:
                template_view.set_text("")
                return
            entry = tags[idx]
            doc_lbl.set_label(entry.doc_url)
            template_view.set_text(entry.template)

        def _refresh_tag_model(*_a):
            tags = _current_tags()
            names = [t.tag for t in tags] or [t("widgets/django_templates_dialog.py:g:1287:46")]
            tag_dd.set_model(Gtk.StringList.new(names))
            tag_dd.set_selected(0)
            _refresh_explain()

        cat_dd.connect("notify::selected", _refresh_tag_model)
        tag_dd.connect("notify::selected", _refresh_explain)
        _refresh_tag_model()

        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1301:36"), xalign=0))
        box.append(cat_dd)
        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1303:36"), xalign=0))
        box.append(tag_dd)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        explain_btn = Gtk.Button( icon_name="help-about-symbolic")
        explain_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1308:38"))

        def _on_explain(*_a):
            tags = _current_tags()
            idx = tag_dd.get_selected()
            if not tags or idx is None or idx >= len(tags) or idx < 0:
                return
            code = template_view.get_text()
            open_explain_dialog(self, tags[idx].tag, "django_tag", code, self.ai_engine, log=self.log)

        explain_btn.connect("clicked", _on_explain)
        doc_btn = Gtk.Button( icon_name="help-contents-symbolic")
        doc_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1321:34"))
        doc_btn.connect("clicked", lambda *_a: doc_lbl.set_visible(not doc_lbl.get_visible()))
        btn_row.append(explain_btn)
        btn_row.append(doc_btn)
        box.append(btn_row)
        box.append(doc_lbl)

        box.append(Gtk.Label(
            label=t("widgets/django_templates_dialog.py:1329:19"),
            xalign=0, css_classes=["dim-label"]))
        box.append(template_view)

        insert_btn = Gtk.Button( icon_name="view-grid-symbolic")
        insert_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1334:37"))
        insert_btn.add_css_class("suggested-action")
        insert_btn.set_halign(Gtk.Align.START)

        def _on_insert(*_a, n=parent_node):
            fragment = template_view.get_text()
            if not fragment.strip():
                self.log(t("widgets/django_templates_dialog.py:r:1342:25"))
                return
            try:
                write_insert_django_tag(n, fragment)
            except TemplateWriteError as e:
                self.log(f"⚠️ {e}")
                return
            self._reload_graph(tf("widgets/django_templates_dialog.py:r:1349:31", n.tag if n.kind == 'element' else n.tag))

        insert_btn.connect("clicked", _on_insert)
        box.append(insert_btn)
        return box

    def _make_kv_row(self, name: str, value: str, *, icon: str = "🏷") -> Gtk.Widget:
        """Ligne clé/valeur (attribut HTML ou propriété CSS déjà déclarée)
        au patron build_node_row (§uniformisation 17/09/2026) : liste-carte
        sans notion d'ordre (comme urls/middleware), donc seul 🗑 est fourni
        (▲▼⧉ omis = boutons absents, pas grisés). `icon` distingue visuellement
        un attribut (🏷, valeur par défaut) d'une propriété CSS (🎨, passé par
        les deux appelants CSS ci-dessous) sans changer le mécanisme."""
        content = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        name_entry = Gtk.Entry(text=name, width_chars=14)
        val_entry = Gtk.Entry(text=value, hexpand=True)
        if name in ("id", "class"):
            colorier_element(name_entry, GENRES[name])
            colorier_element(val_entry, GENRES[name])
        content.append(name_entry)
        content.append(val_entry)

        holder: list = []

        def _on_delete():
            row = holder[0]
            if row.get_parent():
                row.get_parent().remove(row)

        row = build_node_row(icon, content, on_delete=_on_delete,
                              delete_tooltip=t("widgets/django_templates_dialog.py:r:1377:45"))
        holder.append(row)
        row._kv_name_entry = name_entry
        row._kv_val_entry = val_entry
        return row

    def _make_add_row(self, target_box: Gtk.Box, name_ph: str, val_ph: str) -> Gtk.Widget:
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        new_name = Gtk.Entry(placeholder_text=name_ph, width_chars=14)
        new_val = Gtk.Entry(placeholder_text=val_ph, hexpand=True)
        add_btn = Gtk.Button( css_classes=["flat"], icon_name="list-add-symbolic")
        add_btn.set_tooltip_text("+")

        def _do_add(*_a):
            nm = new_name.get_text().strip()
            if not nm:
                return
            target_box.remove(row)
            target_box.append(self._make_kv_row(nm, new_val.get_text()))
            new_row = self._make_add_row(target_box, name_ph, val_ph)
            target_box.append(new_row)

        add_btn.connect("clicked", _do_add)
        row.append(new_name)
        row.append(new_val)
        row.append(add_btn)
        return row

    def _collect_kv_rows(self, box: Gtk.Box) -> dict:
        out = {}
        child = box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            if hasattr(child, "_kv_name_entry"):
                name = child._kv_name_entry.get_text().strip()
                if name:
                    out[name] = child._kv_val_entry.get_text()
            child = nxt
        return out

    def _on_save_attrs(self, node: Node, attrs_box: Gtk.Box):
        new_attrs = self._collect_kv_rows(attrs_box)
        try:
            write_element_attrs(node, new_attrs)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:1424:27", node.tag))

    def _on_insert_child(self, parent_node: Node, tag_entry, attrs_entry, text_entry):
        tag = tag_entry.get_text().strip().lower()
        if not tag:
            self.log(t("widgets/django_templates_dialog.py:r:1429:21"))
            return
        attrs = {}
        for m in re.finditer(
                r'''([a-zA-Z_:][\w:.-]*)(?:\s*=\s*"([^"]*)")?''', attrs_entry.get_text()):
            name, val = m.group(1), m.group(2)
            attrs[name] = val if val is not None else ""
        try:
            write_insert_element(parent_node, tag, attrs, inner_text=text_entry.get_text())
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:1441:27", tag, parent_node.tag))

    # ── Édition d'une règle CSS ───────────────────────────────────────────────
    def _build_css_rule_editor(self, sel: str, rule: CssRule) -> Gtk.Widget:
        frame = Gtk.Frame()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(box, 8)
        frame.set_child(box)

        rel_css = self._rel(rule.source_file) if rule.source_file else "?"
        media = f"  @media {rule.media}" if rule.media else ""
        box.append(Gtk.Label(
            label=f"{sel}{media}  ← {rel_css}:{rule.line}", xalign=0, wrap=True))

        # §une seule façon d'ajouter une règle CSS (catalogue) : les
        # propriétés déjà déclarées restent modifiables (valeur) et
        # supprimables ligne par ligne, mais on ne tape plus jamais un NOM
        # de propriété à la main — pour AJOUTER un style, voir le catalogue
        # juste en dessous (_build_catalog_picker), même mécanisme partout.
        ok_edit, reason = can_write_css_rule(rule)
        props_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for prop, val in rule.properties:
            row = self._make_kv_row(prop, val, icon="🎨")
            row._kv_name_entry.set_editable(False)
            row._kv_name_entry.set_can_focus(False)
            row._kv_val_entry.set_sensitive(ok_edit)
            props_box.append(row)
        box.append(props_box)

        if ok_edit:
            save_btn = Gtk.Button( icon_name="document-save-symbolic")
            save_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1472:39"))
            save_btn.set_halign(Gtk.Align.START)
            save_btn.connect("clicked", lambda *_a, r=rule, b=props_box: self._on_save_css_rule(r, b))
            box.append(save_btn)
            box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1476:40"), xalign=0,
                                  css_classes=["control-section-title"]))
            box.append(self._build_catalog_picker(sel))
        else:
            box.append(Gtk.Label(label=tf("widgets/django_templates_dialog.py:1481:41", reason), xalign=0,
                                  wrap=True, css_classes=["dim-label"]))

        return frame

    def _on_save_css_rule(self, rule: CssRule, props_box: Gtk.Box):
        new_props = self._collect_kv_rows(props_box)
        try:
            write_css_rule_properties(rule, new_props)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(t("widgets/django_templates_dialog.py:r:1492:27"))

    def _readonly_text(self, text: str) -> Gtk.Widget:
        tv = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD)
        tv.get_buffer().set_text(text)
        frame = Gtk.Frame()
        frame.set_child(tv)
        return frame

    # ── Onglet Sélecteurs CSS (sélecteur manuel + catalogue, §refonte CSS) ──
    #
    # On n'écrit jamais de CSS à la main : (1) sélecteur manuel listant TOUS
    # les sélecteurs possibles de la page (id/classe/tag/name) — pas besoin
    # d'avoir cliqué un élément précis dans l'onglet Structure ; (2) le style
    # est choisi dans un catalogue prédéfini (css_catalog.py) et appliqué
    # directement au sélecteur, portée globale comme le vrai CSS ; (3) tout
    # est stocké dans un vrai fichier .css généré (jamais du JSON interne).
    def _build_css_selectors_page(self) -> Gtk.Widget:
        # §division « onglets séparés par tâche » : liste des sélecteurs et
        # détail/édition ne sont plus côte à côte (Paned) mais 2 sous-
        # onglets — même principe que l'onglet Structure ; aucune méthode
        # de population (_populate_css_selectors_box/_open_selector_detail)
        # n'est modifiée, seul le conteneur des boîtes change.
        sub = Gtk.Notebook()
        sub.set_vexpand(True)
        self._css_sel_subnb = sub

        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_vexpand(True)
        self._css_sel_left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(self._css_sel_left_box, 8)
        left_scroll.set_child(self._css_sel_left_box)
        sub.append_page(left_scroll, tab_label_box("edit-find-symbolic", t("widgets/django_templates_dialog.py:g:1521:73")))

        detail_scroll = Gtk.ScrolledWindow()
        detail_scroll.set_vexpand(True)
        self._css_sel_detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self._css_sel_detail_box, 12)
        detail_scroll.set_child(self._css_sel_detail_box)
        sub.append_page(detail_scroll, tab_label_box("document-edit-symbolic", t("widgets/django_templates_dialog.py:g:1528:79")))

        self._css_sel_detail_box.append(Gtk.Label(
            label=t("widgets/django_templates_dialog.py:1535:18"),
            xalign=0, css_classes=["dim-label"], wrap=True))

        return sub

    @chunked()
    def _populate_css_selectors_box(self):
        box = self._css_sel_left_box
        child = box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            box.remove(child)
            child = nxt

        groups = list_page_selectors(self.graph)
        labels = {"id": "🆔 Id  (#…)", "classe": "🎨 Classe  (.…)",
                  "tag": "🏷 Tag", "name": "🔖 Name  ([name=…])"}
        any_sel = False
        for key in ("id", "classe", "tag", "name"):
            items = groups.get(key, [])
            box.append(Gtk.Label(label=f"{labels[key]} — {len(items)}", xalign=0,
                                  css_classes=["control-section-title"]))
            if not items:
                box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1558:44"), xalign=0, css_classes=["dim-label"]))
                continue
            any_sel = True
            for sel, count in items:
                btn = Gtk.Button()
                btn.set_has_frame(False)
                has_rule = find_selector_rule(self.graph, sel) is not None
                icon = "🟢" if has_rule else "⚪"
                set_icon_label(btn, icon, f"{sel}  ({count})", wrap=True)
                if key in ("id", "classe"):
                    colorier_element(btn.get_child().get_last_child(), GENRES["id" if key == "id" else "class"])
                btn.connect("clicked", lambda *_a, s=sel: self._open_selector_detail(s))
                box.append(btn)
                yield

        if not any_sel:
            box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:1572:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

    def _open_selector_detail(self, selector: str):
        self._current_selector = selector
        # §division « onglets séparés par tâche » : bascule vers ✏️ Détails
        # / Édition dès qu'un sélecteur est choisi dans 🎯 Sélecteurs.
        if getattr(self, "_css_sel_subnb", None) is not None:
            self._css_sel_subnb.set_current_page(1)
        box = self._css_sel_detail_box
        child = box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            box.remove(child)
            child = nxt

        box.append(Gtk.Label(label=tf("widgets/django_templates_dialog.py:1589:37", selector), xalign=0,
                              css_classes=["control-section-title"]))

        # §fusion « Classes & IDs » : usages du sélecteur (ex-onglet dédié)
        # — pour un id ou une classe, chaque élément qui le porte, plus
        # l'avertissement de doublon d'id. Pour tag/name, l'usage est déjà
        # visible via le compteur affiché dans la liste de gauche.
        if selector.startswith("#"):
            usages = self.graph.id_index.get(selector[1:], [])
            if len(usages) > 1:
                box.append(Gtk.Label(
                    label=tf("widgets/django_templates_dialog.py:1600:28", len(usages)),
                    xalign=0, wrap=True, css_classes=["dim-label"]))
            if usages:
                lines = [f"    {self._rel(p)}:{el.line}  <{el.tag}>" for p, el in usages]
                box.append(self._readonly_text("USAGES\n" + "\n".join(lines)))
        elif selector.startswith("."):
            usages = self.graph.class_index.get(selector[1:], [])
            if usages:
                lines = [f"    {self._rel(p)}:{el.line}  <{el.tag}>" for p, el in usages[:30]]
                box.append(self._readonly_text(f"USAGES ({len(usages)})\n" + "\n".join(lines)))

        rule = find_selector_rule(self.graph, selector)
        props_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        if rule is not None:
            loc = f"{self._rel(rule.source_file)}:{rule.line}" if rule.source_file else "?"
            box.append(Gtk.Label(label=tf("widgets/django_templates_dialog.py:1615:41", loc), xalign=0,
                                  wrap=True, css_classes=["dim-label"]))
            for prop, val in rule.properties:
                row = self._make_kv_row(prop, val, icon="🎨")
                row._kv_name_entry.set_editable(False)
                row._kv_name_entry.set_can_focus(False)
                props_box.append(row)
        else:
            target = _default_css_target(self.project_root)
            box.append(Gtk.Label(
                label=tf("widgets/django_templates_dialog.py:g:1619:22", self._rel(target)),
                xalign=0, wrap=True, css_classes=["dim-label"]))
        box.append(props_box)

        # §une seule façon d'ajouter une règle CSS : ici on ne fait
        # qu'éditer/supprimer des valeurs déjà déclarées — le catalogue
        # juste en dessous est l'unique point d'ajout d'une propriété.
        if rule is not None and rule.properties:
            save_btn = Gtk.Button( icon_name="document-save-symbolic")
            save_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1634:39"))
            save_btn.set_halign(Gtk.Align.START)
            save_btn.connect("clicked", lambda *_a, s=selector, b=props_box: self._on_save_selector_rule(s, b))
            box.append(save_btn)

        box.append(Gtk.Separator())
        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1640:36"), xalign=0,
                              css_classes=["control-section-title"]))
        box.append(self._build_catalog_picker(selector))

    def _on_save_selector_rule(self, selector: str, props_box: Gtk.Box):
        new_props = self._collect_kv_rows(props_box)
        rule = get_or_create_css_rule(self.graph, selector)
        try:
            write_css_rule_properties(rule, new_props)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:1651:27", selector))

    def _on_catalog_apply(self, selector: str, prop: str, value: str):
        rule = get_or_create_css_rule(self.graph, selector)
        new_props = dict(rule.properties)
        new_props[prop] = value
        try:
            write_css_rule_properties(rule, new_props)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(tf("widgets/django_templates_dialog.py:r:1662:27", prop, value, selector, ' (' + self._rel(rule.source_file) + ')' if rule.source_file else ''))

    def _build_catalog_picker(self, selector: str) -> Gtk.Widget:
        """Sélection catégorie -> propriété -> valeur (jamais de texte libre
        pour le NOM de la propriété), avec boutons Utiliser / Expliquer /
        Documenter — toujours le même pattern pour chaque propriété."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        by_cat = css_catalog.catalog_by_category()

        cat_dd = Gtk.DropDown(model=Gtk.StringList.new(css_catalog.categories_affichees()))
        prop_dd = Gtk.DropDown()
        doc_lbl = Gtk.Label(xalign=0, wrap=True, selectable=True, visible=False)
        presets_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        presets_box.set_halign(Gtk.Align.START)
        value_entry = Gtk.Entry(hexpand=True)

        def _clear_box(b: Gtk.Box):
            c = b.get_first_child()
            while c:
                n = c.get_next_sibling()
                b.remove(c)
                c = n

        def _current_props() -> list:
            cat = css_catalog.CATEGORIES[cat_dd.get_selected()]
            return by_cat.get(cat, [])

        def _refresh_explain(*_a):
            props = _current_props()
            idx = prop_dd.get_selected()
            doc_lbl.set_visible(False)
            _clear_box(presets_box)
            if not props or idx is None or idx >= len(props) or idx < 0:
                doc_lbl.set_label("")
                value_entry.set_text("")
                return
            entry = props[idx]
            doc_lbl.set_label(entry.doc_url)
            for preset in entry.presets:
                pbtn = Gtk.Button(label=preset, css_classes=["flat"])
                pbtn.connect("clicked", lambda _b, v=preset: value_entry.set_text(v))
                presets_box.append(pbtn)
            value_entry.set_text(entry.presets[0] if entry.presets else "")

        def _refresh_property_model(*_a):
            props = _current_props()
            names = [p.prop for p in props] or [t("widgets/catalogues:aucune:propriete")]
            prop_dd.set_model(Gtk.StringList.new(names))
            prop_dd.set_selected(0)
            _refresh_explain()

        cat_dd.connect("notify::selected", _refresh_property_model)
        prop_dd.connect("notify::selected", _refresh_explain)
        _refresh_property_model()

        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1719:36"), xalign=0))
        box.append(cat_dd)
        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1721:36"), xalign=0))
        box.append(prop_dd)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        explain_btn = Gtk.Button( icon_name="help-about-symbolic")
        explain_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1726:38"))

        def _on_explain(*_a):
            # §correctif « Expliquer = toujours l'IA » : on n'affiche plus le
            # texte figé du catalogue — on envoie la DÉCLARATION CSS réelle
            # actuellement proposée à l'écran (sélecteur + propriété + la
            # valeur choisie/prédéfinie affichée dans value_entry) à l'IA,
            # exactement comme pour une fonction Python/C : le code qui nous
            # intéresse part vers l'IA, jamais de texte générique pré-écrit.
            props = _current_props()
            idx = prop_dd.get_selected()
            if not props or idx is None or idx >= len(props) or idx < 0:
                return
            prop = props[idx].prop
            value = value_entry.get_text().strip() or (props[idx].presets[0] if props[idx].presets else "")
            code = f"{selector} {{\n  {prop}: {value};\n}}"
            open_explain_dialog(self, prop, "css_property", code, self.ai_engine, log=self.log)

        explain_btn.connect("clicked", _on_explain)
        doc_btn = Gtk.Button( icon_name="help-contents-symbolic")
        doc_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1746:34"))
        doc_btn.connect("clicked", lambda *_a: doc_lbl.set_visible(not doc_lbl.get_visible()))
        btn_row.append(explain_btn)
        btn_row.append(doc_btn)
        box.append(btn_row)
        box.append(doc_lbl)

        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1753:36"), xalign=0, css_classes=["dim-label"]))
        box.append(presets_box)
        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1755:36"), xalign=0))
        box.append(value_entry)

        use_btn = Gtk.Button( icon_name="emblem-ok-symbolic")
        use_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:1759:34"))
        use_btn.set_halign(Gtk.Align.START)

        def _on_use(*_a):
            props = _current_props()
            idx = prop_dd.get_selected()
            if not props or idx is None or idx >= len(props) or idx < 0:
                return
            value = value_entry.get_text().strip()
            if not value:
                self.log(t("widgets/django_templates_dialog.py:r:1768:25"))
                return
            self._on_catalog_apply(selector, props[idx].prop, value)

        use_btn.connect("clicked", _on_use)
        box.append(use_btn)
        return box

    # ── Onglet ⚡ JS Dynamique ────────────────────────────────────────────────
    # Permet de naviguer et éditer les fonctions JavaScript qui construisent
    # du HTML dynamiquement (innerHTML, template literals, createElement).
    # Couvre notamment le projet de base agentgy dont toute l'UI est JS.
    # Même règle absolue : backup .bak, remplacement chirurgical, rechargement.

    def _build_js_dynamic_page(self) -> Gtk.Widget:
        # §division « onglets séparés par tâche » : même principe que les
        # 2 onglets précédents — liste des fonctions et détail/édition en
        # 2 sous-onglets au lieu d'un Paned ; aucune méthode de population
        # (_populate_js_dynamic_box/_render_js_dynamic_box/
        # _on_select_js_func) n'est modifiée.
        sub = Gtk.Notebook()
        sub.set_vexpand(True)
        self._js_subnb = sub

        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        left_scroll.set_vexpand(True)
        self._js_left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(self._js_left_box, 8)
        left_scroll.set_child(self._js_left_box)
        sub.append_page(left_scroll, tab_label_box("flash-symbolic", "Fonctions"))

        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        self._js_detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self._js_detail_box, 12)
        right_scroll.set_child(self._js_detail_box)
        sub.append_page(right_scroll, tab_label_box("document-edit-symbolic", t("widgets/django_templates_dialog.py:g:1801:78")))

        self._js_detail_box.append(Gtk.Label(
            label=t("widgets/django_templates_dialog.py:1810:18"),
            xalign=0, css_classes=["dim-label"], wrap=True))
        return sub

    def _populate_js_dynamic_box(self):
        """Scanne le projet (tous les .js + templates HTML) et peuple la
        liste des fonctions JS dynamiques. Le scan lui-même (I/O + regex sur
        potentiellement des dizaines de fichiers) est lancé sur un thread
        d'arrière-plan (async_utils.run_async) — ne doit jamais geler
        l'interface. Un StaleGuard ignore un scan devenu obsolète si un
        nouveau rechargement (_reload_graph) est déclenché avant la fin du
        précédent."""
        # Vider la liste gauche
        child = self._js_left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._js_left_box.remove(child)
            child = nxt

        if not self.project_root:
            return

        self._js_left_box.append(Gtk.Label(
            label=t("widgets/django_templates_dialog.py:1833:19"),
            xalign=0, css_classes=["dim-label"]))

        prev_guard = getattr(self, "_js_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._js_scan_guard = guard
        root_project = self.project_root

        def _work():
            return scan_js_dynamic_builders(root_project)

        def _on_done(js_funcs, _g=guard):
            if _g.stale or self.project_root != root_project:
                return
            self._js_funcs = js_funcs
            self._render_js_dynamic_box()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/django_templates_dialog.py:r:1853:21", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _render_js_dynamic_box(self):
        """Peuple effectivement la liste gauche depuis `self._js_funcs`,
        déjà scanné — séparé de `_populate_js_dynamic_box` ci-dessus pour
        pouvoir être rappelé depuis son `on_done` une fois le scan terminé."""
        child = self._js_left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._js_left_box.remove(child)
            child = nxt

        if not self._js_funcs:
            self._js_left_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:1872:22"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return

        # Grouper par fichier
        by_file: dict[Path, list[JsDynFunction]] = {}
        for fn in self._js_funcs:
            by_file.setdefault(fn.source_file, []).append(fn)

        for path, funcs in by_file.items():
            rel = self._rel(path)
            self._js_left_box.append(Gtk.Label(
                label=f"📄 {rel}", xalign=0, wrap=True,
                css_classes=["control-section-title"]))
            for fn in funcs:
                n_blocks = len(fn.blocks)
                kind_icons = []
                if any(b.kind == "innerHTML" for b in fn.blocks):
                    kind_icons.append("🔲 innerHTML")
                if any(b.kind == "html_accum" for b in fn.blocks):
                    kind_icons.append("📝 html+=")
                label_txt = (
                    f"{'⚡' if fn.params else '🔧'} {fn.name}({fn.params[:20]}{'…' if len(fn.params) > 20 else ''})"
                    f"  ·  {n_blocks} bloc(s)"
                    + (f"  [{', '.join(kind_icons)}]" if kind_icons else "")
                )
                btn = Gtk.Button()
                btn.set_has_frame(False)
                btn.set_child(Gtk.Label(label=label_txt, xalign=0, wrap=True))
                btn.connect("clicked", self._on_select_js_func, fn)
                self._js_left_box.append(btn)

    def _on_select_js_func(self, _btn, fn: JsDynFunction):
        self._selected_js_func = fn
        # §division « onglets séparés par tâche » : bascule vers ✏️ Détails
        # / Édition dès qu'une fonction est choisie dans ⚡ Fonctions.
        if getattr(self, "_js_subnb", None) is not None:
            self._js_subnb.set_current_page(1)
        # Vider le panneau de détail
        child = self._js_detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._js_detail_box.remove(child)
            child = nxt

        rel = self._rel(fn.source_file)
        self._js_detail_box.append(Gtk.Label(
            label=f"⚡ {fn.name}({fn.params})",
            xalign=0, css_classes=["control-section-title"]))
        self._js_detail_box.append(Gtk.Label(
            label=tf("widgets/django_templates_dialog.py:1924:20", rel, fn.line_start, fn.line_end),
            xalign=0, css_classes=["dim-label"]))

        # Bouton ouvrir dans l'éditeur
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_open = Gtk.Button( icon_name="folder-open-symbolic")
        btn_open.set_tooltip_text(t("widgets/django_templates_dialog.py:1929:35"))
        btn_open.connect("clicked", lambda *_: self._open(fn.source_file))
        btn_row.append(btn_open)
        if fn.name:
            btn_explain = Gtk.Button( icon_name="help-about-symbolic")
            btn_explain.set_tooltip_text(t("widgets/django_templates_dialog.py:1934:42"))
            btn_explain.connect("clicked", lambda *_, f=fn: open_explain_dialog(
                self, f"function {f.name}", "js_dynamic_builder",
                read_code_slice(f.source_file, f.line_start, f.line_end),
                self.ai_engine, log=self.log))
            btn_row.append(btn_explain)
        btn_row.set_halign(Gtk.Align.START)
        self._js_detail_box.append(btn_row)

        if not fn.blocks:
            self._js_detail_box.append(Gtk.Label(
                label=t("widgets/django_templates_dialog.py:1945:23"),
                xalign=0, css_classes=["dim-label"], wrap=True))
            return

        self._js_detail_box.append(Gtk.Separator())
        self._js_detail_box.append(Gtk.Label(
            label=tf("widgets/django_templates_dialog.py:1952:20", len(fn.blocks)),
            xalign=0, css_classes=["control-section-title"]))

        for i, block in enumerate(fn.blocks, 1):
            self._js_detail_box.append(self._build_js_block_editor(i, block))

    def _build_js_block_editor(self, idx: int, block: JsDynBlock) -> Gtk.Widget:
        """Éditeur d'un bloc HTML dynamique (template literal JS)."""
        frame = Gtk.Frame()
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 8)
        frame.set_child(box)

        kind_label = {"innerHTML": "🔲 .innerHTML", "html_accum": "📝 html +=",
                      "createElement": "🏗 createElement"}.get(block.kind, block.kind)
        box.append(Gtk.Label(
            label=tf("widgets/django_templates_dialog.py:1968:20", idx, kind_label, block.line_start),
            xalign=0, wrap=True))

        # Aperçu HTML (lecture seule)
        if block.html_preview.strip():
            box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1972:40"), xalign=0,
                                  css_classes=["dim-label"]))
            prev_tv = Gtk.TextView(
                editable=False, monospace=True, cursor_visible=False,
                wrap_mode=Gtk.WrapMode.WORD_CHAR)
            prev_tv.get_buffer().set_text(block.html_preview)
            prev_scroll = autosize_textview(prev_tv, min_lines=2)
            box.append(prev_scroll)

        # Aperçu du code JS, coloré, en lecture seule — plus jamais une
        # zone de texte où retaper du JS à la main (14/09/2026 : « toujours
        # des formulaires, je ne veux pas voir de code », coloration
        # conservée pour la référence visuelle).
        box.append(Gtk.Label(label=t("widgets/django_templates_dialog.py:1988:36"), xalign=0,
                              css_classes=["dim-label"]))
        state = {"src": block.raw_js}
        preview_slot = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        box.append(preview_slot)

        def _refresh_preview():
            child = preview_slot.get_first_child()
            while child is not None:
                nxt = child.get_next_sibling()
                preview_slot.remove(child)
                child = nxt
            preview_slot.append(build_readonly_code_preview(state["src"], "js"))

        _refresh_preview()

        actions_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        if can_edit_as_js(block.raw_js):
            edit_btn = Gtk.Button( icon_name="applications-development-symbolic")
            edit_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:2008:39"))
            edit_btn.add_css_class("suggested-action")
            edit_btn.set_halign(Gtk.Align.START)

            def _on_edit(*_, b=block):
                def _apply(new_js):
                    state["src"] = new_js
                    _refresh_preview()
                    self._on_save_js_block(b, new_js)

                open_toplevel_js_editor(
                    self, tf("widgets/django_templates_dialog.py:r:2010:26", b.kind), state["src"],
                    on_save=_apply, ai_engine=self.ai_engine, log=self.log,
                )

            edit_btn.connect("clicked", _on_edit)
            actions_row.append(edit_btn)
        else:
            box.append(Gtk.Label(
                xalign=0, wrap=True, css_classes=["dim-label"],
                label=t("widgets/django_templates_dialog.py:2029:22"),
            ))

        explain_btn = Gtk.Button( icon_name="help-about-symbolic")
        explain_btn.set_tooltip_text(t("widgets/django_templates_dialog.py:2033:38"))
        explain_btn.set_halign(Gtk.Align.START)
        explain_btn.connect("clicked", lambda *_, b=block: open_explain_dialog(
            self, f"bloc JS dynamique ({b.kind})", "js_dynamic_block",
            b.raw_js, self.ai_engine, log=self.log))

        actions_row.append(explain_btn)
        box.append(actions_row)

        # Catalogue CSS : quelles classes du projet ce bloc génère-t-il ?
        classes_in_block = set(re.findall(r'class=["\`]([^"\`]+)["\`]', block.raw_js))
        classes_in_block |= set(re.findall(r'class=\\["\']([\w\s-]+)\\["\']', block.raw_js))
        # Aussi les className dans les template literals
        classes_in_block |= set(re.findall(r'className=["\`]([\w\s-]+)["\`]', block.raw_js))
        if classes_in_block:
            all_cls: set[str] = set()
            for cls_attr in classes_in_block:
                all_cls |= set(cls_attr.split())
            all_cls.discard("")
            if all_cls and self.graph:
                known = set(self.graph.class_index.keys())
                project_cls = all_cls & known
                unknown_cls = all_cls - known
                lines = []
                if project_cls:
                    lines.append(t("widgets/django_templates_dialog.py:r:2053:33") + ", ".join(sorted(project_cls)))
                if unknown_cls:
                    lines.append(t("widgets/django_templates_dialog.py:r:2055:33") + ", ".join(sorted(unknown_cls)))
                if lines:
                    box.append(Gtk.Label(
                        label=t("widgets/django_templates_dialog.py:2063:31").join(lines), xalign=0, wrap=True,
                        css_classes=["dim-label"]))

        return frame

    def _on_save_js_block(self, block: JsDynBlock, new_js: str):
        try:
            write_js_block(block, new_js)
        except TemplateWriteError as e:
            self.log(f"⚠️ {e}")
            return
        self._reload_graph(
            tf("widgets/django_templates_dialog.py:r:2070:12", block.kind, block.source_file.name, block.line_start))

    # (ex-onglets « Classes & IDs » et « Diagnostics » — supprimés à la
    # demande du client : le premier faisait doublon avec « Sélecteurs CSS »
    # — voir _open_selector_detail, qui affiche désormais aussi les usages
    # et le doublon d'id éventuel — et le second n'était pas nécessaire pour
    # ce constructeur.)
