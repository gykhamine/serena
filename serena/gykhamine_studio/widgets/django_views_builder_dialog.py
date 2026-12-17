"""Constructeur visuel de vues Django — Serena
===========================================================
ANALYSE / VISUALISATION des vues EXISTANTES (voir la note en tête de
django_view_analyzer.py sur les raisons pour lesquelles ViewSchema reste
volontairement un schéma d'analyse, pas un IR réversible).

Suit le même patron que les autres éditeurs Django déjà présents dans le
Control Panel (DjangoUrlsEditorDialog, DjangoSettingsEditorDialog,
DjangoModelsDialog, DjangoFormsDialog) : même fenêtre GTK/Adwaita, mêmes
helpers (set_margins, enable_window_controls), même façon de retrouver le
projet (widgets/django_project_utils.py), et la même navigation croisée
vers DjangoModelsDialog / DjangoFormsDialog déjà utilisée entre ces deux
derniers (voir django_forms_dialog.py:_open_related_model).

Écriture : bouton « ➕ Nouvelle vue » — génère une NOUVELLE vue
function-based à partir d'une recette simple (méthodes HTTP, Model/Form
optionnels, template, redirection) et l'ajoute en fin d'un fichier views.py
choisi (django_view_analyzer.append_new_view), sans jamais toucher au code
existant.

Bouton « 🧬 Éditer la logique (imbriquée) » — SEUL chemin d'édition d'une
vue existante : construit un véritable IR réversible (logic_ir.py, partagé
par tous les éditeurs no-code) à partir du corps RÉEL et EXISTANT de la
vue/méthode (django_view_analyzer.get_view_body_nodes), l'édite via
widgets/logic_editor_widget.LogicEditorWidget (imbrication libre de
conditions/boucles/try/except/finally/match, chaque instruction — même une
simple ligne non structurée — restant un nœud éditable), puis réinjecte
uniquement ce qui a été modifié (django_view_analyzer.rewrite_view_body) —
rien n'est jamais remplacé par un squelette générique. L'ancien bouton
« ♻️ Régénérer cette vue », qui remplaçait tout le corps existant par un
squelette recette (perte de toute logique personnalisée au-delà de cette
recette), a été retiré : il ajoutait de la complexité sans nécessité, la
même vue restant 100% éditable — no-code — via l'éditeur de logique.
"""
from __future__ import annotations
from ..i18n import t, tf
from ..popover_borne import borner_popover
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GtkSource

from ..ui_icons import set_icon_label

from ..async_utils import run_async, StaleGuard, chunked
from ..config import global_log, set_margins, enable_window_controls, apply_dark_source_scheme
from .nocode import builder_layout
from .django_project_utils import find_settings_py, find_root_urls_py, find_local_apps, rename_top_level_def, default_module_file
from .django_view_analyzer import (
    find_view_files, analyze_view_file, link_urls, append_new_view,
    ViewSchema, list_view_methods,
    get_view_body_nodes, rewrite_view_body, get_method_source,
    append_new_serializer, append_new_viewset, find_router_files, register_viewset_in_router,
    get_known_decorators, rewrite_view_decorators,
    get_view_render_contexts, rewrite_view_context,
)
from .django_admin_analyzer import write_extra_stmts
from .logic_editor_widget import LogicEditorWidget
from .nocode import structure_card
from .nocode.node_row import build_node_row
from .use_dialog import use_and_copy, open_explain_dialog, read_code_slice
from ..graph_compiler import ensure_imports_in_file
from .universal_builder_dialog import open_dependency_picker
from .extra_stmts_editor import build_extra_stmt_row

_KIND_ICON = {"function": "⚡", "class": "🏛"}
_API_PERMISSION_CHOICES = [
    "", "AllowAny", "IsAuthenticated",
    "IsAuthenticatedOrReadOnly", "IsAdminUser",
]

# Gabarit pré-rempli suggéré quand l'utilisateur choisit un décorateur
# connu dans le menu de l'éditeur de décorateurs — juste un point de
# départ éditable, jamais imposé (le champ reste un simple Gtk.Entry).
_DECORATOR_TEMPLATES: dict[str, str] = {
    "permission_required": 'permission_required("app.permission_codename")',
    "user_passes_test": "user_passes_test(lambda u: True)",
    "require_http_methods": 'require_http_methods(["GET", "POST"])',
    "cache_page": "cache_page(60 * 15)",
    "cache_control": "cache_control(private=True)",
    "vary_on_headers": 'vary_on_headers("User-Agent")',
    "condition": "condition(etag_func=None, last_modified_func=None)",
    "etag": "etag(lambda request: None)",
    "last_modified": "last_modified(lambda request: None)",
    "sensitive_post_parameters": "sensitive_post_parameters()",
    "sensitive_variables": "sensitive_variables()",
    "method_decorator": 'method_decorator(login_required, name="dispatch")',
    "api_view": 'api_view(["GET"])',
    "permission_classes": "permission_classes([IsAuthenticated])",
    "authentication_classes": "authentication_classes([])",
    "throttle_classes": "throttle_classes([])",
    "renderer_classes": "renderer_classes([])",
    "parser_classes": "parser_classes([])",
    "action": 'action(detail=True, methods=["get"])',
}


def _path_to_module(path: Path, project_root: Path) -> str:
    """Convertit un chemin de fichier .py en chemin d'import Python
    pointillé relatif au projet (ex: monapp/views.py → monapp.views)."""
    rel = path.relative_to(project_root).with_suffix("")
    return ".".join(rel.parts)


def open_and_select_view(parent, project_root, log, view_name: str,
                          app_hint: str | None = None, project_graph=None, ai_engine=None):
    """Ouvre DjangoViewsBuilderDialog et pré-sélectionne directement
    `view_name` (§ « gérer le concept URL à 100% » — jusqu'ici l'Éditeur
    d'URLs ne connaissait la vue liée que par son nom, sans aucun moyen de
    l'ouvrir). Le scan des vues étant asynchrone (contrairement à
    DjangoModelsDialog), la sélection est chaînée en relançant
    `_rescan_views` avec son propre `on_done` — StaleGuard invalide
    proprement le premier scan lancé par __init__, jamais un double
    scan concurrent. Si `view_name` ne résout à aucune vue existante, le
    dialogue s'ouvre quand même sur la liste complète (jamais d'erreur
    bloquante)."""
    from ..nav_router import reuse
    dlg, _fresh = reuse(("views", str(project_root)), lambda: DjangoViewsBuilderDialog(
        parent, project_root, log, project_graph=project_graph, ai_engine=ai_engine))

    def _select_after_scan(d=dlg, name=view_name, hint=app_hint):
        d._select_view_by_name(name, hint)

    dlg._rescan_views(on_done=_select_after_scan)
    dlg.present()
    return dlg


class DjangoViewsBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des vues Django d'un projet : URL →
    paramètres → request → variables → Model/Form → logique → contexte →
    Template → Response/Redirect (§116 du cahier des charges). Les vues
    existantes s'éditent exclusivement via « 🧬 Éditer la logique » — non
    destructeur, corps réel préservé."""

    def __init__(self, parent, project_root: Path | None, log_callback=None,
                 project_graph=None, ai_engine=None):
        super().__init__()
        self.set_default_size(1040, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/django_views_builder_dialog.py:v:144:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.ai_engine = ai_engine
        # Graphe global (§178/§179) : permet de marquer, sur chaque template
        # rendu, s'il a bien été résolu vers un fichier réel du projet.
        self.project_graph = project_graph
        self._current_schema: ViewSchema | None = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(status, 10)
        root.append(status)

        if not project_root:
            status.set_label(t("widgets/django_views_builder_dialog.py:85:30"))
            return

        self.apps = []
        self.settings_path = None
        self.root_urls_path = None
        self._status_label = status

        # ── Analyse (lecture seule) ────────────────────────────────────────
        self._all_schemas: list[tuple[str, Path, ViewSchema]] = []  # (app_name, file, schema)

        banner = Adw.Banner(
            title=t("widgets/django_views_builder_dialog.py:174:18"),
            revealed=True,
        )
        root.append(banner)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(paned)  # empilé en portrait
        paned.set_hexpand(True)
        paned.set_vexpand(True)
        paned.set_position(340)
        root.append(paned)

        # ── Colonne gauche : liste des vues, groupées par app/fichier ──────
        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_size_request(340, -1)
        left_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(left_box, 10)
        left_scroll.set_child(left_box)
        paned.set_start_child(left_scroll)
        paned.set_resize_start_child(False)
        paned.set_shrink_start_child(False)
        self._left_box = left_box
        self._rebuild_left_list()

        # ── Colonne droite : détail de la vue sélectionnée ─────────────────
        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self._detail_box, 14)
        right_scroll.set_child(self._detail_box)
        paned.set_end_child(right_scroll)

        self._detail_box.append(Gtk.Label(
            label=t("widgets/django_views_builder_dialog.py:136:19"),
            xalign=0, css_classes=["dim-label"]))

        self._status_label.set_label(t("widgets/django_views_builder_dialog.py:211:38"))
        self._rescan_views(on_done=self._rebuild_left_list)

    # ── (Re)scan et (re)construction de la liste ────────────────────────────
    def _rescan_views(self, on_done=None):
        """Découverte des apps/settings/urls racine + scan/parsing de toutes
        les vues sur un thread d'arrière-plan (async_utils.run_async) —
        StaleGuard ignore un résultat devenu obsolète si un nouveau scan est
        relancé entre-temps. `on_done` (optionnel) est rappelé APRÈS
        l'application du résultat, sur le thread GTK."""
        prev_guard = getattr(self, "_rescan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = self._rescan_guard = StaleGuard()
        project_root = self.project_root

        def _work():
            apps = find_local_apps(project_root)
            settings_path = find_settings_py(project_root)
            root_urls_path = find_root_urls_py(project_root, settings_path)
            all_schemas: list[tuple[str, Path, ViewSchema]] = []
            total_views = 0
            for app in apps:
                app_path: Path = app["path"]
                for view_file in find_view_files(app_path):
                    schemas = analyze_view_file(view_file)
                    if not schemas:
                        continue
                    link_urls(schemas, root_urls_path)
                    if app["has_urls"]:
                        link_urls(schemas, app_path / "urls.py")
                    for s in schemas:
                        all_schemas.append((app["name"], view_file, s))
                    total_views += len(schemas)
            return apps, settings_path, root_urls_path, all_schemas, total_views

        def _on_scan_done(result, _g=guard):
            if _g.stale:
                return
            apps, settings_path, root_urls_path, all_schemas, total_views = result
            self.apps = apps
            self.settings_path = settings_path
            self.root_urls_path = root_urls_path
            self._all_schemas = all_schemas
            self._status_label.set_label(
                tf("widgets/django_views_builder_dialog.py:g:255:16", total_views, len(self.apps))
            )
            if on_done:
                on_done()

        def _on_scan_error(exc, _g=guard):
            if _g.stale:
                return
            self._status_label.set_label(tf("widgets/django_views_builder_dialog.py:264:43", type(exc).__name__, exc))

        run_async(_work, on_done=_on_scan_done, on_error=_on_scan_error)

    @chunked()
    def _rebuild_left_list(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        if not self._all_schemas:
            self._left_box.append(Gtk.Label(
                label=t("widgets/django_views_builder_dialog.py:168:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        by_app: dict[str, list[tuple[Path, ViewSchema]]] = {}
        for app_name, view_file, schema in self._all_schemas:
            by_app.setdefault(app_name, []).append((view_file, schema))

        for app_name, entries in sorted(by_app.items()):
            self._left_box.append(Gtk.Label(
                label=f"📦 {app_name}", xalign=0, css_classes=["control-section-title"]))
            by_file: dict[Path, list[ViewSchema]] = {}
            for view_file, schema in entries:
                by_file.setdefault(view_file, []).append(schema)
            for view_file, schemas in sorted(by_file.items()):
                rel = view_file.relative_to(self.project_root) if self.project_root else view_file
                file_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                file_row.append(Gtk.Label(label=str(rel), xalign=0, hexpand=True, css_classes=["dim-label"]))
                btn_add = Gtk.Button(icon_name="list-add-symbolic")
                btn_add.set_tooltip_text(t("widgets/django_views_builder_dialog.py:295:42"))
                btn_add.connect("clicked", lambda _, f=view_file: self._open_new_view_form(preselect_file=f))
                file_row.append(btn_add)
                _blk = builder_layout.wrap_file_row(self._left_box, file_row)
                for schema in schemas:
                    btn = Gtk.Button()
                    btn.set_has_frame(False)
                    label_txt = schema.name
                    if schema.url_route:
                        label_txt += f"   ->  /{schema.url_route.lstrip('/')}"
                    set_icon_label(btn, _KIND_ICON.get(schema.kind, "▪"), label_txt, ellipsize=True)
                    btn.connect("clicked", self._on_select_view, schema)
                    builder_layout.style_item_button(btn); _blk.append(btn)
                    yield

    # ── Création d'une nouvelle vue ──────────────────────────────────────────
    def _open_new_view_form(self, preselect_file: Path | None = None):
        view_files = []
        for app in self.apps:
            view_files.extend(find_view_files(app["path"]))
        view_files = sorted(set(view_files)) or [default_module_file(self.apps[0]["path"], "views")] if self.apps else []
        if not view_files:
            self.log(t("widgets/django_views_builder_dialog.py:r:318:21"))
            return

        dlg = Gtk.Window()
        dlg.set_title(t("widgets/django_views_builder_dialog.py:207:23"))
        dlg.set_default_size(520, 560)
        dlg.set_transient_for(self)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer_scroll = Gtk.ScrolledWindow()
        outer_scroll.set_vexpand(True)
        outer_scroll.set_child(outer)
        dlg.set_child(outer_scroll)

        # ── Champs communs aux deux types (nom + fichier destination) ───────
        common_grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        outer.append(common_grid)
        r = 0

        name_entry = Gtk.Entry(placeholder_text="ma_nouvelle_vue")
        common_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:219:37"), xalign=0), 0, r, 1, 1)
        common_grid.attach(name_entry, 1, r, 1, 1); r += 1

        file_rel = [str(f.relative_to(self.project_root)) for f in view_files]
        file_dd = Gtk.DropDown.new_from_strings(file_rel)
        if preselect_file in view_files:
            file_dd.set_selected(view_files.index(preselect_file))
        common_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:224:37"), xalign=0), 0, r, 1, 1)
        common_grid.attach(file_dd, 1, r, 1, 1); r += 1

        type_dd = Gtk.DropDown.new_from_strings([t("widgets/django_views_builder_dialog.py:900:2"), t("widgets/django_views_builder_dialog.py:900:3")])
        common_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:1"), xalign=0), 0, r, 1, 1)
        common_grid.attach(type_dd, 1, r, 1, 1); r += 1

        for w in (name_entry, file_dd, type_dd):
            w.set_hexpand(True)

        # ── Section « Vue classique (fonction) » ─────────────────────────────
        classic_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.append(classic_box)
        classic_grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        classic_box.append(classic_grid)
        r = 0

        get_chk = Gtk.CheckButton(label=t("widgets/django_views_builder_dialog.py:227:41"), active=True)
        post_chk = Gtk.CheckButton(label=t("widgets/django_views_builder_dialog.py:228:42"), active=False)
        methods_row = Gtk.Box(spacing=8); methods_row.append(get_chk); methods_row.append(post_chk)
        classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:230:37"), xalign=0), 0, r, 1, 1)
        classic_grid.attach(methods_row, 1, r, 1, 1); r += 1

        model_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:233:50"))
        classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:234:37"), xalign=0), 0, r, 1, 1)
        classic_grid.attach(model_entry, 1, r, 1, 1); r += 1

        model_mod_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:237:54"))
        classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:238:37"), xalign=0), 0, r, 1, 1)
        classic_grid.attach(model_mod_entry, 1, r, 1, 1); r += 1

        form_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:241:49"))
        classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:242:37"), xalign=0), 0, r, 1, 1)
        classic_grid.attach(form_entry, 1, r, 1, 1); r += 1

        form_mod_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:245:53"))
        classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:246:37"), xalign=0), 0, r, 1, 1)
        classic_grid.attach(form_mod_entry, 1, r, 1, 1); r += 1

        template_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:249:53"))
        classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:250:37"), xalign=0), 0, r, 1, 1)
        classic_grid.attach(template_entry, 1, r, 1, 1); r += 1

        redirect_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:253:53"))
        classic_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:254:37"), xalign=0), 0, r, 1, 1)
        classic_grid.attach(redirect_entry, 1, r, 1, 1); r += 1

        for w in (model_entry, model_mod_entry, form_entry, form_mod_entry, template_entry, redirect_entry):
            w.set_hexpand(True)

        # ── Section « ViewSet API (DRF) » ────────────────────────────────────
        # Complète le manque signalé : jusqu'ici l'éditeur no-code de vues ne
        # savait qu'ANALYSER/éditer la logique des APIView/ViewSet DRF déjà
        # écrits à la main (voir django_view_analyzer._CBV_HINT_BASES) — ce
        # formulaire sait maintenant aussi en CRÉER un nouveau (ModelViewSet +
        # ModelSerializer), avec enregistrement optionnel dans le router DRF.
        api_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.append(api_box)
        api_grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        api_box.append(api_grid)
        r = 0

        api_model_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:405:54"))
        api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:4"), xalign=0), 0, r, 1, 1)
        api_grid.attach(api_model_entry, 1, r, 1, 1); r += 1

        api_model_mod_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:409:58"))
        api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:6"), xalign=0), 0, r, 1, 1)
        api_grid.attach(api_model_mod_entry, 1, r, 1, 1); r += 1

        api_serializer_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:413:59"))
        api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:8"), xalign=0), 0, r, 1, 1)
        api_grid.attach(api_serializer_entry, 1, r, 1, 1); r += 1

        api_gen_serializer_chk = Gtk.CheckButton(
            label=t("widgets/django_views_builder_dialog.py:900:10"), active=True)
        api_grid.attach(api_gen_serializer_chk, 1, r, 1, 1); r += 1

        api_serializer_mod_entry = Gtk.Entry(placeholder_text=t("widgets/django_views_builder_dialog.py:421:63"))
        api_serializer_mod_lbl = Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:11"), xalign=0)
        api_grid.attach(api_serializer_mod_lbl, 0, r, 1, 1)
        api_grid.attach(api_serializer_mod_entry, 1, r, 1, 1); r += 1

        def _sync_serializer_mod_sensitive(*_):
            generating = api_gen_serializer_chk.get_active()
            api_serializer_mod_entry.set_sensitive(not generating)
            api_serializer_mod_lbl.set_sensitive(not generating)
        api_gen_serializer_chk.connect("toggled", _sync_serializer_mod_sensitive)
        _sync_serializer_mod_sensitive()

        api_permission_dd = Gtk.DropDown.new_from_strings(
            [t("widgets/django_views_builder_dialog.py:900:14")] + _API_PERMISSION_CHOICES[1:])
        api_grid.attach(Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:13"), xalign=0), 0, r, 1, 1)
        api_grid.attach(api_permission_dd, 1, r, 1, 1); r += 1

        api_router_chk = Gtk.CheckButton(label=t("widgets/django_views_builder_dialog.py:900:15"), active=True)
        api_grid.attach(api_router_chk, 1, r, 1, 1); r += 1

        api_basename_entry = Gtk.Entry(placeholder_text="articles")
        api_basename_lbl = Gtk.Label(label=t("widgets/django_views_builder_dialog.py:900:16"), xalign=0)
        api_grid.attach(api_basename_lbl, 0, r, 1, 1)
        api_grid.attach(api_basename_entry, 1, r, 1, 1); r += 1

        def _sync_basename_sensitive(*_):
            active = api_router_chk.get_active()
            api_basename_entry.set_sensitive(active)
            api_basename_lbl.set_sensitive(active)
        api_router_chk.connect("toggled", _sync_basename_sensitive)
        _sync_basename_sensitive()

        for w in (api_model_entry, api_model_mod_entry, api_serializer_entry,
                  api_serializer_mod_entry, api_permission_dd, api_basename_entry):
            w.set_hexpand(True)

        def _sync_type(*_):
            is_api = type_dd.get_selected() == 1
            classic_box.set_visible(not is_api)
            api_box.set_visible(is_api)
        type_dd.connect("notify::selected", _sync_type)
        _sync_type()

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = name_entry.get_text().strip()
            idx = file_dd.get_selected()
            target = view_files[idx] if 0 <= idx < len(view_files) else view_files[0]

            # Extraction de tous les champs GTK nécessaires aux DEUX branches
            # AVANT tout passage en arrière-plan (async_utils.run_async) :
            # aucun widget ne doit être touché depuis le thread de fond.
            model_entry_text = model_entry.get_text().strip()
            model_mod_entry_text = model_mod_entry.get_text().strip()
            form_entry_text = form_entry.get_text().strip()
            form_mod_entry_text = form_mod_entry.get_text().strip()
            template_entry_text = template_entry.get_text().strip()
            redirect_entry_text = redirect_entry.get_text().strip()

            if type_dd.get_selected() == 1:
                # ── ViewSet API (DRF) ────────────────────────────────────────
                model_name = api_model_entry.get_text().strip()
                model_mod = api_model_mod_entry.get_text().strip()
                serializer_name = api_serializer_entry.get_text().strip()
                generate_serializer = api_gen_serializer_chk.get_active()
                serializer_mod = "" if generate_serializer else api_serializer_mod_entry.get_text().strip()
                perm_idx = api_permission_dd.get_selected()
                permission_class = _API_PERMISSION_CHOICES[perm_idx] if perm_idx > 0 else ""
                use_router = api_router_chk.get_active()
                basename = api_basename_entry.get_text().strip()

                if not name or not model_name or not model_mod or not serializer_name:
                    status_lbl.set_label(t("widgets/django_views_builder_dialog.py:495:42"))
                    return
                if not generate_serializer and not serializer_mod:
                    status_lbl.set_label(t("widgets/django_views_builder_dialog.py:498:42"))
                    return
                if use_router and not basename:
                    status_lbl.set_label(t("widgets/django_views_builder_dialog.py:501:42"))
                    return

                # Écriture (parsing + réinsertion AST, éventuellement suivie
                # de la mise à jour du router) sur un thread d'arrière-plan
                # (async_utils.run_async) : jamais de disque touché sur le
                # thread GTK.
                methods = [m for m, chk in (("GET", get_chk), ("POST", post_chk)) if chk.get_active()]

                def _work():
                    logs = []
                    if generate_serializer:
                        append_new_serializer(target, serializer_name, model_name, model_mod)
                    append_new_viewset(
                        target, name, model_name, model_mod,
                        serializer_name=serializer_name,
                        serializer_import_module=serializer_mod,
                        permission_class=permission_class,
                    )
                    rel = target.relative_to(self.project_root)
                    msg = f"✅ ViewSet {name}"
                    if generate_serializer:
                        msg += f" (+ Serializer {serializer_name})"
                    msg += tf("widgets/django_views_builder_dialog.py:v:526:27", rel)
                    logs.append(msg)

                    if use_router:
                        router_files = find_router_files(self.project_root)
                        viewset_module = _path_to_module(target, self.project_root)
                        if router_files:
                            try:
                                register_viewset_in_router(router_files[0], name, viewset_module, basename)
                                rel_router = router_files[0].relative_to(self.project_root)
                                logs.append(tf("widgets/django_views_builder_dialog.py:r:536:44", name, rel_router))
                                if len(router_files) > 1:
                                    logs.append(tf("widgets/django_views_builder_dialog.py:r:538:48", len(router_files) - 1))
                            except Exception as exc:
                                logs.append(tf("widgets/django_views_builder_dialog.py:r:540:44", type(exc).__name__, exc))
                        else:
                            logs.append(
                                tf("widgets/django_views_builder_dialog.py:r:543:32", basename, name, viewset_module)
                            )
                    return logs

            else:
                # ── Vue classique (fonction) ─────────────────────────────────
                methods = [m for m, chk in (("GET", get_chk), ("POST", post_chk)) if chk.get_active()]

                def _work():
                    append_new_view(
                        target, name, methods,
                        model_name=model_entry_text,
                        model_import_module=model_mod_entry_text,
                        form_name=form_entry_text,
                        form_import_module=form_mod_entry_text,
                        template_name=template_entry_text,
                        redirect_url_name=redirect_entry_text,
                    )
                    rel = target.relative_to(self.project_root)
                    return [tf("widgets/django_views_builder_dialog.py:v:562:28", name, rel)]

            def _on_done(logs):
                for msg in logs:
                    self.log(msg)
                dlg.close()
                self._rescan_views(on_done=self._rebuild_left_list)

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_views_builder_dialog.py:572:39", type(exc).__name__, exc))

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_views_builder_dialog.py:575:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_views_builder_dialog.py:289:39"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/django_views_builder_dialog.py:291:39"))
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()

    def _select_view_by_name(self, name: str, app_hint: str | None = None) -> bool:
        """Sélectionne la vue `name` sans disposer d'un ViewSchema résolu —
        point d'entrée pour la navigation croisée depuis les constructeurs
        qui ne connaissent la vue liée que par son nom (URLs...). `name`
        peut être qualifié (« views.ma_vue », « app.views.MaVue ») : seul le
        dernier segment est comparé. `app_hint` (nom de dossier d'app
        Django) désambiguïse si plusieurs apps définissent une vue du même
        nom ; sinon on prend la première trouvée. Retourne False si aucune
        vue `name` n'existe dans le projet (le bouton ne doit alors rien
        casser)."""
        short_name = name.rsplit(".", 1)[-1]
        candidates = [(a, f, s) for a, f, s in self._all_schemas if s.name == short_name]
        if not candidates:
            return False
        if app_hint:
            for a, f, s in candidates:
                if a == app_hint:
                    self._on_select_view(None, s)
                    return True
        self._on_select_view(None, candidates[0][2])
        return True

    # ── Sélection d'une vue ─────────────────────────────────────────────────
    def _on_select_view(self, _btn, schema: ViewSchema):
        self._current_schema = schema
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        title_icon = _KIND_ICON.get(schema.kind, '▪')
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions = []  # boutons intégrés à la carte de description (liste verticale)
        header.append(Gtk.Label(label=title_icon, xalign=0, css_classes=["control-section-title"]))

        name_entry = Gtk.Entry()
        name_entry.set_text(schema.name)
        name_entry.set_width_chars(max(12, len(schema.name) + 2))
        header.append(name_entry)
        btn_rename = Gtk.Button( icon_name="document-edit-symbolic")
        btn_rename.set_tooltip_text(t("widgets/django_views_builder_dialog.py:633:37"))
        rename_status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        btn_rename.connect("clicked", lambda *_: self._on_rename_view(schema, name_entry, rename_status))
        header.append(btn_rename)

        if schema.kind == "function":
            btn_logic = Gtk.Button(icon_name="document-edit-symbolic")
            btn_logic.set_tooltip_text(t("widgets/django_views_builder_dialog.py:320:42"))
            btn_logic.connect("clicked", lambda *_: self._open_logic_editor_dialog(schema, None))
            actions.append(btn_logic)
            btn_explain = Gtk.Button( icon_name="help-about-symbolic")
            btn_explain.set_tooltip_text(t("widgets/django_views_builder_dialog.py:644:42"))
            btn_explain.connect("clicked", lambda *_: open_explain_dialog(
                self, schema.name, "django_view",
                read_code_slice(schema.source_file, schema.line_start, schema.line_end),
                self.ai_engine, log=self.log))
            actions.append(btn_explain)
            btn_use = Gtk.Button( icon_name="view-grid-symbolic")
            btn_use.set_tooltip_text(t("widgets/django_views_builder_dialog.py:651:38"))
            btn_use.connect("clicked", lambda *_: use_and_copy(
                self, schema.name, [(p, "") for p in schema.parameters], self.log,
                source_file=schema.source_file))
            actions.append(btn_use)
        btn_decorators = Gtk.Button( icon_name="document-properties-symbolic")
        btn_decorators.set_tooltip_text(t("widgets/django_views_builder_dialog.py:657:41"))
        btn_decorators.connect("clicked", lambda *_: self._open_decorators_dialog(schema))
        actions.append(btn_decorators)
        btn_url = Gtk.Button( icon_name="insert-link-symbolic")
        btn_url.set_tooltip_text(
            t("widgets/django_views_builder_dialog.py:662:12"))
        btn_url.connect("clicked", lambda *_: self._open_urls_editor())
        actions.append(btn_url)
        if schema.templates:
            btn_tmpl = Gtk.Button(icon_name="text-x-generic-symbolic")
            n = len(schema.templates)
            btn_tmpl.set_tooltip_text(
                t("widgets/django_views_builder_dialog.py:g:668:16")
                + (schema.templates[0] if n == 1 else tf("widgets/django_views_builder_dialog.py:g:669:54", n)))
            btn_tmpl.connect("clicked", lambda *_: self._open_template_dialog(schema))
            actions.append(btn_tmpl)
        if schema.kind == "function":
            btn_context = Gtk.Button(icon_name="view-list-symbolic")
            btn_context.set_tooltip_text(t("widgets/django_views_builder_dialog.py:676:42"))
            btn_context.connect("clicked", lambda *_: self._open_context_dialog(schema))
            actions.append(btn_context)
        self._detail_box.append(header)
        self._detail_box.append(rename_status)

        rel = schema.source_file.relative_to(self.project_root) if self.project_root else schema.source_file
        self._detail_box.append(Gtk.Label(
            label=tf("widgets/django_views_builder_dialog.py:684:20", rel, schema.line_start, schema.line_end),
            xalign=0, css_classes=["dim-label"]))

        if schema.inconsistent_params:
            for msg in schema.inconsistent_params:
                self._detail_box.append(Gtk.Label(
                    label=f"⚠️ {msg}", xalign=0, wrap=True, css_classes=["ctrl-btn-warn-label"]))

        tv = Gtk.TextView()
        tv.set_editable(False)
        tv.set_monospace(True)
        tv.set_cursor_visible(False)
        tv.set_wrap_mode(Gtk.WrapMode.WORD)
        tv.get_buffer().set_text(self._render_structure(schema))
        frame = Gtk.Frame()
        frame.set_child(tv)
        self._detail_box.append(structure_card.attach_actions(frame, actions))

        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for mname in schema.models:
            btn_m = Gtk.Button( icon_name="document-open-symbolic")
            btn_m.set_tooltip_text(tf("widgets/django_views_builder_dialog.py:705:37", mname))
            btn_m.connect(
                "clicked",
                lambda *_, n=mname, h=schema.source_file.parent.name: self._open_models_dialog(n, h),
            )
            structure_card.attach_actions(frame, [btn_m])
        if schema.forms:
            btn_forms = Gtk.Button( icon_name="x-office-document-symbolic")
            btn_forms.set_tooltip_text(tf("widgets/django_views_builder_dialog.py:713:41", ', '.join(schema.forms)))
            btn_forms.connect("clicked", lambda *_: self._open_forms_dialog())
            structure_card.attach_actions(frame, [btn_forms])
        if nav.get_first_child() is not None:
            self._detail_box.append(nav)

        # Méthodes (CBV uniquement) — §correctif « même architecture que le
        # constructeur de modèle » : remplace l'ancien bouton unique
        # « 🧬 Éditer la logique (imbriquée) » qui ouvrait une fenêtre
        # intermédiaire de choix de méthode (« Choisir une méthode »),
        # laquelle n'apportait rien et bloquait l'ouverture propre de
        # l'éditeur (deux Gtk.Window transitoires empilées coup sur coup).
        # Chaque méthode a désormais directement SA propre section, avec
        # les mêmes boutons que widgets/django_models_dialog.py::
        # _build_methods_section (Voir le code source / Éditer la logique /
        # Expliquer / Utiliser) — jamais de fenêtre intermédiaire.
        if schema.kind == "class":
            self._detail_box.append(self._build_view_methods_section(schema))

        # Éléments atypiques (CBV uniquement — les FBV n'ont pas de corps de classe)
        if schema.kind == "class" and getattr(schema, "extra_stmts", []):
            self._detail_box.append(self._build_view_extra_widget(schema))

    def _on_rename_view(self, schema: ViewSchema, name_entry: Gtk.Entry, status_lbl: Gtk.Label):
        new_name = name_entry.get_text().strip()
        old_name = schema.name
        if not new_name or new_name == old_name:
            return

        # Écriture (renommage AST) sur un thread d'arrière-plan
        # (async_utils.run_async) : jamais de disque touché sur le thread GTK.
        def _work():
            rename_top_level_def(schema.source_file, old_name, new_name, schema.line_start)

        def _on_write_done(_result):
            self.log(tf("widgets/django_views_builder_dialog.py:r:749:21", old_name, new_name, schema.source_file.name))
            if schema.url_route:
                status_lbl.set_label(
                    tf("widgets/django_views_builder_dialog.py:g:750:20", schema.url_route.lstrip('/'), old_name))
            else:
                status_lbl.set_label(t("widgets/django_views_builder_dialog.py:755:38"))

            def _after_rescan():
                self._rebuild_left_list()
                new_schema = next(
                    (s for _app, vf, s in self._all_schemas
                     if vf == schema.source_file and s.name == new_name), None)
                if new_schema is not None:
                    self._on_select_view(None, new_schema)

            self._rescan_views(on_done=_after_rescan)

        def _on_write_error(exc):
            status_lbl.set_label(f"❌ {exc}")

        run_async(_work, on_done=_on_write_done, on_error=_on_write_error)

    def _build_view_extra_widget(self, schema: ViewSchema) -> Gtk.Widget:
        frame = Gtk.Frame(label=tf("widgets/django_views_builder_dialog.py:773:34", len(schema.extra_stmts)))
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(outer, 8)
        frame.set_child(outer)
        outer.append(Gtk.Label(
            label=t("widgets/django_views_builder_dialog.py:778:18"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))
        rows: list[dict] = []
        rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.append(rows_box)

        status_lbl = Gtk.Label(xalign=0, css_classes=["dim-label"])

        def _on_delete(cell):
            rows.remove(cell)
            rows_box.remove(cell["row"])

        for lineno, src in schema.extra_stmts:
            cell: dict = {}
            rb, state = build_extra_stmt_row(
                self, lineno, src,
                on_change=lambda: None,
                on_delete=lambda _c=cell: _on_delete(_c),
                open_dependency_picker=lambda receive: open_dependency_picker(
                    self, self.project_root,
                    log_callback=self.log, ai_engine=self.ai_engine,
                    include_project_sources=True,
                    on_insert_code=receive,
                ),
                log=self.log,
            )
            cell["row"] = rb
            cell["state"] = state
            rows.append(cell)
            rows_box.append(rb)

        save_btn = Gtk.Button(icon_name="document-save-symbolic")
        save_btn.set_tooltip_text(t("widgets/django_views_builder_dialog.py:812:35"))
        save_btn.set_halign(Gtk.Align.START)

        def _on_save(*_):
            result = [(rw["state"]["lineno"], rw["state"]["src"]) for rw in rows]
            try:
                write_extra_stmts(schema, result)
                schema.extra_stmts = result
                status_lbl.set_label(t("widgets/django_views_builder_dialog.py:820:38"))
            except Exception as exc:
                status_lbl.set_label(f"❌ {exc}")

        save_btn.connect("clicked", _on_save)
        outer.append(save_btn)
        outer.append(status_lbl)
        return frame

    def _build_view_methods_section(self, schema: ViewSchema) -> Gtk.Widget:
        """Section « Méthodes » d'une vue class-based — même patron que
        widgets/django_models_dialog.py::_build_methods_section : un
        Gtk.Expander par méthode, avec ses boutons directement dedans
        (jamais de fenêtre intermédiaire à choisir avant d'agir)."""
        methods = list_view_methods(schema)
        frame = Gtk.Frame(label=tf("widgets/django_views_builder_dialog.py:835:34", len(methods)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)

        if not methods:
            inner.append(Gtk.Label(
                label=t("widgets/django_views_builder_dialog.py:842:23"), xalign=0, css_classes=["dim-label"]))
            return frame

        for mname in methods:
            exp = Gtk.Expander(label=f"🧬 {mname}")
            exp_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            set_margins(exp_inner, 8)
            exp.set_child(exp_inner)
            inner.append(exp)

            # §correctif « interfaces no-code unifiées, jamais de code »
            # (17/09/2026) : carte structurelle dans l'Expander, plus de
            # bouton "Voir le code source" ouvrant du code brut.
            _src, _params = get_method_source(schema, mname)
            try:
                nodes = get_view_body_nodes(schema, mname)
            except Exception:
                nodes = None
            _acts = []
            _card = structure_card.build_function_card(
                mname, [p for p in _params if p != "self"],
                len(_src.splitlines()), nodes=nodes)

            edit_btn = Gtk.Button( icon_name="applications-development-symbolic")
            edit_btn.set_tooltip_text(t("widgets/django_views_builder_dialog.py:866:39"))
            edit_btn.add_css_class("suggested-action")
            edit_btn.connect("clicked", lambda *_, m=mname: self._open_logic_editor_dialog(schema, m))
            _acts.append(edit_btn)

            explain_btn = Gtk.Button( icon_name="help-about-symbolic")
            explain_btn.set_tooltip_text(t("widgets/django_views_builder_dialog.py:872:42"))
            explain_btn.connect("clicked", lambda *_, m=mname: open_explain_dialog(
                self, f"{schema.name}.{m}", "django_view",
                get_method_source(schema, m)[0], self.ai_engine, log=self.log))
            _acts.append(explain_btn)

            use_btn = Gtk.Button( icon_name="view-grid-symbolic")
            use_btn.set_tooltip_text(t("widgets/django_views_builder_dialog.py:879:38"))
            use_btn.connect("clicked", lambda *_, m=mname: self._use_view_method(schema, m))
            _acts.append(use_btn)
            exp_inner.append(structure_card.attach_actions(_card, _acts))  # boutons dans la description, en liste verticale

        return frame

    def _use_view_method(self, schema: ViewSchema, method_name: str):
        code, params = get_method_source(schema, method_name)
        if not code:
            self.log(tf("widgets/django_views_builder_dialog.py:r:888:21", schema.name, method_name))
            return
        use_and_copy(self, method_name, [(p, "") for p in params], self.log, source_file=schema.source_file)

    def _open_logic_editor_dialog(self, schema: ViewSchema, method_name: str | None):
        """Éditeur de logique imbriquée (conditions/boucles/exceptions/
        match, imbrication arbitraire) sur le CORPS RÉEL et EXISTANT de la
        vue (ou de la méthode, pour une vue class-based) — contrairement à
        « ♻️ Régénérer », rien n'est remplacé par un squelette générique :
        seul ce que l'utilisateur modifie explicitement dans l'arbre change,
        le reste du corps est préservé."""
        try:
            nodes = get_view_body_nodes(schema, method_name)
        except Exception as exc:
            self.log(tf("widgets/django_views_builder_dialog.py:r:902:21", schema.name, exc))
            return

        dlg = Gtk.Window()
        title = tf("widgets/django_views_builder_dialog.py:907:18", schema.name) + (f".{method_name}" if method_name else "")
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_views_builder_dialog.py:916:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        editor = LogicEditorWidget(
            nodes,
            on_open_dependency=lambda receive: open_dependency_picker(
                self, self.project_root,
                log_callback=self.log, ai_engine=self.ai_engine,
                include_project_sources=True,
                on_insert_code=receive,
            ),
        )
        editor.set_vexpand(True)
        outer.append(editor)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_save(*_):
            try:
                rewrite_view_body(schema, editor.get_nodes(), method_name)
            except Exception as exc:
                status_lbl.set_label(tf("widgets/django_views_builder_dialog.py:939:39", type(exc).__name__, exc))
                return
            rel = schema.source_file.relative_to(self.project_root) if self.project_root else schema.source_file
            where = f"{schema.name}.{method_name}" if method_name else schema.name
            self.log(tf("widgets/django_views_builder_dialog.py:r:941:21", where, rel))
            if editor.pending_imports:
                try:
                    added = ensure_imports_in_file(schema.source_file, editor.pending_imports)
                except Exception as exc:
                    self.log(tf("widgets/django_views_builder_dialog.py:r:946:29", type(exc).__name__, exc, ', '.join(editor.pending_imports)))
                else:
                    if added:
                        self.log(tf("widgets/django_views_builder_dialog.py:r:950:33", rel, ', '.join(added)))
                    editor.pending_imports.clear()
            self._rescan_views(on_done=self._rebuild_left_list)
            dlg.close()

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_views_builder_dialog.py:533:39"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_views_builder_dialog.py:535:37"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

        dlg.present()

    # ── Édition directe des décorateurs ─────────────────────────────────────
    def _open_urls_editor(self):
        """§liaison URLs↔Vues : ouvre l'Éditeur URLs (widgets/django_urls_
        dialog.DjangoUrlsEditorDialog) directement depuis le constructeur de
        vues, pour créer/modifier la route d'une vue sans quitter ce
        contexte. À sa fermeture (« close-request »), relance _rescan_views
        (même analyse que l'ouverture initiale, incluant link_urls) et
        réaffiche la vue actuellement sélectionnée avec sa route à jour —
        jamais besoin de rouvrir le constructeur pour voir un lien
        URL↔vue fraîchement créé dans l'autre éditeur."""
        from .django_urls_dialog import DjangoUrlsEditorDialog
        current = self._current_schema
        dlg = DjangoUrlsEditorDialog(self, self.project_root, log_callback=self.log)

        def _on_close(*_a):
            def _reselect():
                if current is None:
                    return
                match = next(
                    (s for _app, vf, s in self._all_schemas
                     if s.name == current.name and vf == current.source_file), None)
                if match is not None:
                    self._on_select_view(None, match)
            self._rebuild_left_list()
            self._rescan_views(on_done=_reselect)
            return False  # laisse la fenêtre se fermer normalement

        dlg.connect("close-request", _on_close)
        dlg.present()

    def _open_decorators_dialog(self, schema: ViewSchema):
        """Éditeur direct de la liste des décorateurs d'une vue (function-
        ou class-based) — ajoute/retire/réordonne sans jamais toucher à la
        signature ni au corps existant (voir django_view_analyzer.
        rewrite_view_decorators). Le menu de suggestions couvre tout le
        catalogue connu (auth/csrf/http/cache/vary/clickjacking/debug/DRF)
        — reste éditable librement, ce n'est qu'un point de départ."""
        dlg = Gtk.Window()
        title = tf("widgets/django_views_builder_dialog.py:1013:18", schema.name)
        dlg.set_title(title)
        dlg.set_default_size(560, 480)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_views_builder_dialog.py:1022:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        rows: list[dict] = []
        rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        scroller = Gtk.ScrolledWindow(vexpand=True)
        scroller.set_child(rows_box)
        outer.append(scroller)

        def _make_row(text: str = "") -> dict:
            rb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            at_lbl = Gtk.Label(label="@")
            entry = Gtk.Entry(text=text)
            entry.set_hexpand(True)
            rb.append(at_lbl); rb.append(entry)
            row = {"entry": entry}
            # build_node_row (§uniformisation 17/09/2026) : réordonnancement
            # géré ici par insert_child_after (pas de rebuild), boutons
            # toujours actifs comme avant (_move_row sort sans effet hors
            # bornes) — "box" pointe désormais vers le wrapper, c'est bien
            # lui qu'il faut ajouter/retirer/repositionner dans rows_box.
            row["box"] = build_node_row(
                "🏷️", rb,
                on_move_up=lambda: _move_row(row, -1),
                on_move_down=lambda: _move_row(row, 1),
                on_delete=lambda: _remove_row(row))
            return row

        def _remove_row(row):
            if row in rows:
                rows.remove(row)
                rows_box.remove(row["box"])

        def _move_row(row, delta):
            idx = rows.index(row)
            new_idx = idx + delta
            if not (0 <= new_idx < len(rows)):
                return
            rows[idx], rows[new_idx] = rows[new_idx], rows[idx]
            rows_box.remove(row["box"])
            rows_box.insert_child_after(row["box"], rows[new_idx - 1]["box"] if new_idx > 0 else None)

        for dec in schema.decorators:
            row = _make_row(dec)
            rows.append(row)
            rows_box.append(row["box"])

        # ── Ajout depuis le catalogue connu ou en texte libre ───────────────
        add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        catalog = [""] + get_known_decorators()
        catalog_dd = Gtk.DropDown.new_from_strings([t("ui2.068")] + catalog[1:])
        catalog_dd.set_hexpand(True)
        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/django_views_builder_dialog.py:1078:34"))
        add_row.append(catalog_dd)
        add_row.append(btn_add)

        def _on_add(*_):
            idx = catalog_dd.get_selected()
            name = catalog[idx] if 0 <= idx < len(catalog) else ""
            text = _DECORATOR_TEMPLATES.get(name, name)
            row = _make_row(text)
            rows.append(row)
            rows_box.append(row["box"])
            catalog_dd.set_selected(0)

        btn_add.connect("clicked", _on_add)
        outer.append(add_row)

        btn_add_blank = Gtk.Button( icon_name="list-add-symbolic")
        btn_add_blank.set_tooltip_text(t("widgets/django_views_builder_dialog.py:1095:40"))
        btn_add_blank.set_halign(Gtk.Align.START)

        def _on_add_blank(*_):
            row = _make_row("")
            rows.append(row)
            rows_box.append(row["box"])

        btn_add_blank.connect("clicked", _on_add_blank)
        outer.append(btn_add_blank)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_save(*_):
            decorators = [r["entry"].get_text().strip() for r in rows]
            decorators = [d for d in decorators if d]
            try:
                added = rewrite_view_decorators(schema, decorators)
            except Exception as exc:
                status_lbl.set_label(tf("widgets/django_views_builder_dialog.py:1115:39", type(exc).__name__, exc))
                return
            rel = schema.source_file.relative_to(self.project_root) if self.project_root else schema.source_file
            self.log(tf("widgets/django_views_builder_dialog.py:r:1113:21", schema.name, rel))
            if added:
                self.log(tf("widgets/django_views_builder_dialog.py:r:1115:25", rel, ', '.join(added)))
            self._rescan_views(on_done=self._rebuild_left_list)
            dlg.close()

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_views_builder_dialog.py:1127:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_views_builder_dialog.py:1130:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _open_template_dialog(self, schema: ViewSchema):
        """Ouvre directement le Constructeur de Templates sur le template
        rendu par cette vue (§ « gérer le concept Vue à 100% » — jusqu'ici
        schema.templates n'était qu'affiché, jamais ouvrable). S'il y en a
        plusieurs (rare — plusieurs render() dans la même vue), un petit
        menu de choix précède l'ouverture ; sinon ouverture directe."""
        from .django_templates_dialog import open_and_select_template
        names = schema.templates
        if len(names) == 1:
            open_and_select_template(
                self, self.project_root, self.log, names[0],
                project_graph=self.project_graph, ai_engine=self.ai_engine)
            return
        popover = Gtk.Popover()
        borner_popover(popover)   # ne dépasse jamais la fenêtre
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(box, 6)
        for name in names:
            b = Gtk.Button(label=name)
            b.set_has_frame(False)

            def _pick(_b, n=name):
                popover.popdown()
                open_and_select_template(
                    self, self.project_root, self.log, n,
                    project_graph=self.project_graph, ai_engine=self.ai_engine)

            b.connect("clicked", _pick)
            box.append(b)
        popover.set_child(box)
        popover.set_parent(self._detail_box)
        popover.popup()

    def _open_context_dialog(self, schema: ViewSchema):
        """Éditeur direct des variables de CONTEXTE passées au template par
        cette vue (§ « gérer le concept Vue à 100% ») — clé/valeur libre,
        ajout/retrait, sans jamais toucher au reste du corps (voir
        django_view_analyzer.rewrite_view_context). Ne couvre que les
        contextes littéraux `{...}` passés directement à render()/
        render_to_response() — un contexte construit ailleurs (variable)
        reste éditable via l'éditeur de logique (🧬), qui n'a aucune
        restriction de forme."""
        contexts = get_view_render_contexts(schema)
        dlg = Gtk.Window()
        title = tf("widgets/django_views_builder_dialog.py:1183:18", schema.name)
        dlg.set_title(title)
        dlg.set_default_size(600, 480)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)

        if not contexts:
            outer.append(Gtk.Label(
                label=t("widgets/django_views_builder_dialog.py:1194:22"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            dlg.set_child(outer)
            dlg.present()
            return

        ctx = contexts[0]
        if len(contexts) > 1:
            outer.append(Gtk.Label(
                label=tf("widgets/django_views_builder_dialog.py:g:1196:22", len(contexts), ctx['line'], ctx['template']),
                xalign=0, wrap=True, css_classes=["ctrl-btn-warn-label"]))
        outer.append(Gtk.Label(
            label=tf("widgets/django_views_builder_dialog.py:g:1200:18", ctx['template']),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        rows: list[dict] = []
        rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        scroller = Gtk.ScrolledWindow(vexpand=True)
        scroller.set_child(rows_box)
        outer.append(scroller)

        def _make_row(key: str = "", value: str = "") -> dict:
            rb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            key_entry = Gtk.Entry(text=key, placeholder_text=t("widgets/django_views_builder_dialog.py:1224:62"))
            key_entry.set_width_chars(14)
            eq_lbl = Gtk.Label(label=":")
            val_entry = Gtk.Entry(text=value, placeholder_text=t("widgets/django_views_builder_dialog.py:1227:64"))
            val_entry.set_hexpand(True)
            rb.append(key_entry); rb.append(eq_lbl); rb.append(val_entry)
            row = {"key": key_entry, "value": val_entry}
            row["box"] = build_node_row(
                "🔤", rb,
                on_move_up=lambda: _move_row(row, -1),
                on_move_down=lambda: _move_row(row, 1),
                on_delete=lambda: _remove_row(row))
            return row

        def _remove_row(row):
            if row in rows:
                rows.remove(row)
                rows_box.remove(row["box"])

        def _move_row(row, delta):
            idx = rows.index(row)
            new_idx = idx + delta
            if not (0 <= new_idx < len(rows)):
                return
            rows[idx], rows[new_idx] = rows[new_idx], rows[idx]
            rows_box.remove(row["box"])
            rows_box.insert_child_after(row["box"], rows[new_idx - 1]["box"] if new_idx > 0 else None)

        for key, value in ctx["entries"]:
            row = _make_row(key, value)
            rows.append(row)
            rows_box.append(row["box"])

        btn_add_blank = Gtk.Button(icon_name="list-add-symbolic")
        btn_add_blank.set_tooltip_text(t("widgets/django_views_builder_dialog.py:1258:40"))
        btn_add_blank.set_halign(Gtk.Align.START)

        def _on_add_blank(*_):
            row = _make_row("", "")
            rows.append(row)
            rows_box.append(row["box"])

        btn_add_blank.connect("clicked", _on_add_blank)
        outer.append(btn_add_blank)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_save(*_):
            entries = [(r["key"].get_text(), r["value"].get_text()) for r in rows]
            try:
                rewrite_view_context(schema, ctx["line"], entries)
            except Exception as exc:
                status_lbl.set_label(tf("widgets/django_views_builder_dialog.py:1277:39", type(exc).__name__, exc))
                return
            rel = schema.source_file.relative_to(self.project_root) if self.project_root else schema.source_file
            self.log(tf("widgets/django_views_builder_dialog.py:r:1268:21", schema.name, rel))
            self._rescan_views(on_done=self._rebuild_left_list)
            dlg.close()

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_views_builder_dialog.py:1287:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_views_builder_dialog.py:1290:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _render_structure(self, s: ViewSchema) -> str:
        """Mode STRUCTURE (§101) + DATA FLOW condensé (§102) en texte —
        même esprit que l'exemple complet du cahier des charges (§99/§115)."""
        lines = []
        lines.append(f"URL         {('/' + s.url_route) if s.url_route else t("widgets/django_views_builder_dialog.py:v:1288:76")}")
        if s.url_name:
            lines.append(tf("carte.nom", s.url_name))
        lines.append("")
        lines.append(tf("carte.vue", f"{s.kind} — {s.name}"))
        if s.base_classes:
            lines.append(tf("widgets/django_views_builder_dialog.py:v:1294:25", ', '.join(s.base_classes)))
        if s.decorators:
            lines.append(tf("widgets/django_views_builder_dialog.py:v:1296:25", ', '.join(s.decorators)))
        if s.parameters:
            lines.append(tf("widgets/django_views_builder_dialog.py:v:1298:25", ', '.join(str(p) for p in s.parameters)))
        lines.append("")
        lines.append(t("carte.requete"))
        lines.append(f"  GET     {t("carte.oui") if s.request_get else '—'}")
        lines.append(f"  POST    {t("carte.oui") if s.request_post else '—'}")
        lines.append(f"  FILES   {t("carte.oui") if s.request_files else '—'}")
        lines.append("")
        if s.variables:
            lines.append(tf("carte.variables", ', '.join(s.variables)))
        if s.models:
            lines.append(tf("carte.modeles", ', '.join(s.models)))
        if s.querysets:
            lines.append(tf("carte.querysets", ', '.join(s.querysets)))
        if s.forms:
            lines.append(tf("carte.formulaires", ', '.join(s.forms)))
        if s.functions:
            lines.append(tf("carte.services", ', '.join(s.functions)))
        lines.append("")
        lines.append(t("carte.logique"))
        lines.append(tf("carte.si", s.conditions))
        lines.append(tf("carte.boucles", s.loops))
        lines.append(tf("carte.essayer", s.tries))
        lines.append(tf("carte.cas", s.matches))
        lines.append("")
        if s.context_keys:
            lines.append(tf("carte.contexte", ', '.join(s.context_keys)))
        if s.templates:
            lines.append(tf("carte.gabarits", ', '.join(s.templates)))
            for marker in self._template_resolution_markers(s):
                lines.append(f"            {marker}")
        if s.responses:
            lines.append(tf("carte.reponse", ', '.join(s.responses)))
        if s.redirects:
            lines.append(tf("carte.redirection", ', '.join(s.redirects)))
        return "\n".join(lines)

    # ── Navigation croisée (même principe que django_forms_dialog.py) ──────
    def _template_resolution_markers(self, s: ViewSchema) -> list[str]:
        """Statut de résolution de chaque template rendu par cette vue,
        d'après le graphe global (§178/§179). Liste vide si aucun graphe
        n'a été fourni (rétro-compatible avec l'usage sans graphe global)."""
        if not self.project_graph:
            return []
        markers = []
        diags = {d.message: d for d in self.project_graph.diagnostics_for_file(s.source_file)
                 if d.link == "vues->templates" and d.line == s.line_start}
        for tmpl_name in s.templates:
            hit = next((d for msg, d in diags.items() if tmpl_name in msg), None)
            if hit:
                icon = {"error": "❌", "warning": "⚠️"}.get(hit.severity, "ℹ️")
                markers.append(f"{icon} {tmpl_name} — {hit.message}")
            else:
                markers.append(tf("widgets/django_views_builder_dialog.py:v:1350:31", tmpl_name))
        return markers

    def _open_models_dialog(self, model_name: str | None = None, app_hint: str | None = None):
        from .django_models_dialog import DjangoModelsDialog, open_and_select_model
        if model_name:
            open_and_select_model(self.get_root(), self.project_root, self.log, model_name, app_hint)
        else:
            DjangoModelsDialog(self.get_root(), self.project_root, self.log).present()

    def _open_forms_dialog(self):
        from .django_forms_dialog import DjangoFormsDialog
        DjangoFormsDialog(self.get_root(), self.project_root, self.log).present()
