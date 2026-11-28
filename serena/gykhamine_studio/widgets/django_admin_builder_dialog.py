"""Constructeur visuel AppConfig / Admin Django — Serena
=====================================================================
Même patron que DjangoViewsBuilderDialog (lui-même calqué sur
DjangoUrlsEditorDialog / DjangoModelsDialog / DjangoFormsDialog déjà
présents dans le Control Panel).

Vue d'ensemble par application (§124/§129 du cahier des charges) :
CONFIGURATION (AppConfig, éditable — ready() éditable via l'éditeur de
logique imbriquée, voir plus bas) → MODELS
enregistrés → ADMINISTRATION (ModelAdmin, Inline, actions, filtres...), avec
navigation croisée vers DjangoModelsDialog pour le(s) modèle(s) concerné(s).

Écriture (phase 2) : les attributs de type liste d'une classe ModelAdmin
(list_display, list_filter, search_fields, ordering, readonly_fields,
filter_horizontal/vertical, autocomplete_fields, raw_id_fields,
list_editable, inlines, actions) sont éditables directement (champs texte
séparés par des virgules) et réécrits chirurgicalement dans admin.py par
django_admin_analyzer.write_modeladmin_attributes — le reste de la classe
(méthodes personnalisées, décorateurs, attributs non reconnus) n'est jamais
touché. Une action référencée dans `actions=` qui ne correspond à aucune
méthode existante se voit proposer un squelette généré automatiquement.
AppConfig (apps.py) : name/label/verbose_name/path/default_auto_field sont
éditables et réécrits chirurgicalement par
django_admin_analyzer.write_appconfig_attributes, même garde-fous (backup
.bak + ast.parse) — les attributs non reconnus restent en lecture seule
(logique arbitraire, pas un simple attribut scalaire) ; ready() est
désormais éditable séparément via le bouton « 🧬 Éditer ready() »
(éditeur de logique imbriquée, voir django_admin_analyzer.
get_method_body_nodes/rewrite_method_body et widgets/
logic_editor_widget.py — même IR partagé que DjangoViewsBuilderDialog).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GtkSource

from ..async_utils import run_async, StaleGuard
from ..config import global_log, set_margins, enable_window_controls, apply_dark_source_scheme
from .nocode import builder_layout
from .django_project_utils import find_local_apps, rename_top_level_def, module_files, default_module_file
from .logic_editor_widget import LogicEditorWidget
from .nocode import structure_card
from .nocode.node_row import build_node_row
from .django_admin_analyzer import (
    find_appconfig_files, find_admin_files,
    analyze_appconfig_file, analyze_admin_file,
    write_modeladmin_attributes, append_admin_action_skeletons,
    write_appconfig_attributes, write_extra_stmts, write_other_attributes,
    get_method_source, append_new_modeladmin,
    AppConfigSchema, ModelAdminSchema, InlineSchema,
    get_method_body_nodes, rewrite_method_body,
)
from .use_dialog import use_and_copy, open_explain_dialog
from .universal_builder_dialog import open_dependency_picker
from ..graph_compiler import ensure_imports_in_file
from .extra_stmts_editor import build_extra_stmt_row

# Attributs éditables proposés dans le dialog, dans l'ordre d'affichage.
_EDITABLE_LIST_ATTRS = [
    ("list_display", "list_display"),
    ("list_filter", "list_filter"),
    ("search_fields", "search_fields"),
    ("ordering", "ordering"),
    ("readonly_fields", "readonly_fields"),
    ("filter_horizontal", "filter_horizontal"),
    ("filter_vertical", "filter_vertical"),
    ("autocomplete_fields", "autocomplete_fields"),
    ("raw_id_fields", "raw_id_fields"),
    ("list_editable", "list_editable"),
]


def _write_modeladmin_with_register(admin_file: Path, model_name: str, register_line: str) -> None:
    """Comme append_new_modeladmin mais avec une ligne admin.site.register() personnalisable.
    Si register_line est vide, utilise le défaut. Écrit la classe + la ligne d'enregistrement."""
    import ast as _ast
    src = admin_file.read_text(encoding="utf-8", errors="replace") if admin_file.is_file() else ""
    if "from django.contrib import admin" not in src and "import admin" not in src:
        lines = src.splitlines(keepends=True)
        insert_at = 0
        for i, ln in enumerate(lines):
            if ln.startswith(("import ", "from ")):
                insert_at = i + 1
            elif ln.strip() and not ln.startswith("#") and insert_at:
                break
        lines[insert_at:insert_at] = ["from django.contrib import admin\n"]
        src = "".join(lines)
    reg = register_line.strip() if register_line.strip() else f"admin.site.register({model_name}, {model_name}Admin)"
    if not reg.endswith("\n"):
        reg += "\n"
    code = (
        f"class {model_name}Admin(admin.ModelAdmin):\n"
        f"    pass\n\n\n"
        f"{reg}"
    )
    sep = "\n\n" if src and not src.endswith("\n\n") else ("\n" if src and not src.endswith("\n") else "")
    updated = src + sep + code
    _ast.parse(updated)
    if admin_file.is_file():
        backup = admin_file.with_suffix(admin_file.suffix + ".bak")
        backup.write_text(admin_file.read_text(encoding="utf-8", errors="replace"), encoding="utf-8")
    else:
        admin_file.parent.mkdir(parents=True, exist_ok=True)
    admin_file.write_text(updated, encoding="utf-8")


def open_and_select_app(parent, project_root, log, app_name: str, project_graph=None, ai_engine=None):
    """Ouvre DjangoAdminBuilderDialog et sélectionne directement l'app
    `app_name` (§ « gérer le concept Modèle à 100% » — permet au
    Constructeur de Modèles d'ouvrir le Constructeur Admin sur la bonne
    app, qu'un ModelAdmin y soit déjà enregistré ou non — dans ce dernier
    cas, le bouton « + Nouveau ModelAdmin » de cette app reste à portée de
    clic). `_rescan` accepte déjà un `on_done` (voir plus bas) : on le
    rappelle une fois ici, ce qui invalide proprement (StaleGuard) le
    premier scan lancé par __init__ — jamais de double scan concurrent."""
    from ..nav_router import reuse
    dlg, _fresh = reuse(("admin", str(project_root)), lambda: DjangoAdminBuilderDialog(
        parent, project_root, log, project_graph=project_graph, ai_engine=ai_engine))

    def _select_after_scan(d=dlg, name=app_name):
        if name in d._by_app:
            d._on_select_app(None, name)

    dlg._rescan(on_done=_select_after_scan)
    dlg.present()
    return dlg


class DjangoAdminBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des AppConfig / admin.py d'un projet :
    CONFIGURATION (éditable) → MODELS → ADMINISTRATION (éditable) (§124/§129)."""

    def __init__(self, parent, project_root: Path | None, log_callback=None, project_graph=None,
                 ai_engine=None):
        super().__init__()
        self.set_default_size(1040, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/django_admin_builder_dialog.py:v:144:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.ai_engine = ai_engine
        self._current_app: str | None = None
        # Graphe global (§178/§179) : diagnostics Models↔Admin (modèle
        # enregistré introuvable, list_display référençant un champ absent).
        self.project_graph = project_graph

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self._status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self._status, 10)
        root.append(self._status)

        if not project_root:
            self._status.set_label(t("widgets/django_admin_builder_dialog.py:84:30"))
            return

        self.apps = []
        self._by_app: dict[str, dict] = {}

        banner = Adw.Banner(
            title=t("widgets/django_admin_builder_dialog.py:113:19"),
            revealed=True,
        )
        root.append(banner)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(paned)  # empilé en portrait
        paned.set_hexpand(True)
        paned.set_vexpand(True)
        paned.set_position(340)
        root.append(paned)

        # ── Colonne gauche : une entrée par app ─────────────────────────────
        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_size_request(340, -1)
        left_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self._left_box, 10)
        left_scroll.set_child(self._left_box)
        paned.set_start_child(left_scroll)
        paned.set_resize_start_child(False)

        paned.set_shrink_start_child(False)

        # ── Colonne droite : détail de l'app sélectionnée ───────────────────
        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self._detail_box, 14)
        right_scroll.set_child(self._detail_box)
        paned.set_end_child(right_scroll)

        self._detail_box.append(Gtk.Label(
            label=t("widgets/django_admin_builder_dialog.py:153:19"),
            xalign=0, css_classes=["dim-label"]))

        self._rebuild_left_list()
        self._status.set_label(t("widgets/django_admin_builder_dialog.py:205:32"))
        self._rescan(on_done=self._rebuild_left_list)

    # ── (Re)scan par app ─────────────────────────────────────────────────
    def _rescan(self, on_done=None):
        """Découverte des apps + scan/parsing de leurs AppConfig/admin.py sur
        un thread d'arrière-plan (async_utils.run_async) — StaleGuard ignore
        un résultat devenu obsolète si un nouveau scan est relancé
        entre-temps. `on_done` (optionnel) est rappelé APRÈS l'application
        du résultat, sur le thread GTK."""
        prev_guard = getattr(self, "_rescan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = self._rescan_guard = StaleGuard()
        project_root = self.project_root

        def _work():
            apps = find_local_apps(project_root)
            by_app: dict[str, dict] = {}
            n_apps_cfg, n_admins = 0, 0
            for app in apps:
                app_path: Path = app["path"]
                appconfigs, admins, inlines = [], [], []
                for f in find_appconfig_files(app_path):
                    appconfigs.extend(analyze_appconfig_file(f))
                for f in find_admin_files(app_path):
                    a, i = analyze_admin_file(f)
                    admins.extend(a); inlines.extend(i)
                if not appconfigs and not admins and not inlines:
                    continue
                by_app[app["name"]] = {"appconfigs": appconfigs, "admins": admins, "inlines": inlines}
                n_apps_cfg += len(appconfigs)
                n_admins += len(admins)
            return apps, by_app, n_apps_cfg, n_admins

        def _on_scan_done(result, _g=guard):
            if _g.stale:
                return
            apps, by_app, n_apps_cfg, n_admins = result
            self.apps = apps
            self._by_app = by_app
            self._status.set_label(
                tf("widgets/django_admin_builder_dialog.py:g:247:16", n_apps_cfg, n_admins, len(self._by_app))
            )
            if on_done:
                on_done()

        def _on_scan_error(exc, _g=guard):
            if _g.stale:
                return
            self._status.set_label(tf("widgets/django_admin_builder_dialog.py:256:37", type(exc).__name__, exc))

        run_async(_work, on_done=_on_scan_done, on_error=_on_scan_error)

    def _rebuild_left_list(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        if not self._by_app:
            self._left_box.append(Gtk.Label(
                label=t("widgets/django_admin_builder_dialog.py:134:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        for app_name in sorted(self._by_app):
            btn = Gtk.Button()
            btn.set_has_frame(False)
            btn.set_hexpand(True)
            _ab = Gtk.Box(spacing=4)
            _ab.append(Gtk.Image.new_from_icon_name("package-x-generic-symbolic"))
            _ab.append(Gtk.Label(label=app_name, xalign=0))
            btn.set_child(_ab)
            btn.connect("clicked", self._on_select_app, app_name)
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            row.append(btn)
            btn_add = Gtk.Button(icon_name="list-add-symbolic")
            btn_add.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:284:38"))
            btn_add.connect("clicked", lambda _, a=app_name: self._open_new_modeladmin_form(preselect_app=a))
            row.append(btn_add)
            builder_layout.style_item_button(btn)
            builder_layout.wrap_file_row(self._left_box, row)

    # ── Nouveau ModelAdmin (écriture complète : class + register) ───────────
    def _open_new_modeladmin_form(self, preselect_app: str | None = None):
        if not self.apps:
            self.log(t("widgets/django_admin_builder_dialog.py:r:293:21"))
            return

        dlg = Gtk.Window()
        dlg.set_title(t("widgets/django_admin_builder_dialog.py:200:22"))
        dlg.set_default_size(520, 320)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, t("widgets/django_admin_builder_dialog.py:203:35"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=8, column_spacing=10)
        outer.append(grid)
        r = 0

        app_names = [a["name"] for a in self.apps]
        app_dd = Gtk.DropDown.new_from_strings(app_names)
        if preselect_app in app_names:
            app_dd.set_selected(app_names.index(preselect_app))
        grid.attach(Gtk.Label(label=t("widgets/django_admin_builder_dialog.py:215:29"), xalign=0), 0, r, 1, 1)
        grid.attach(app_dd, 1, r, 1, 1); r += 1

        # Entrée nom modèle + dropdown de découverte automatique
        model_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        model_entry = Gtk.Entry(placeholder_text=t("widgets/django_admin_builder_dialog.py:218:41"), hexpand=True)
        model_box.append(model_entry)
        model_dd = Gtk.DropDown.new_from_strings([])
        model_dd.set_visible(False)
        model_box.append(model_dd)
        grid.attach(Gtk.Label(label=t("widgets/django_admin_builder_dialog.py:219:29"), xalign=0), 0, r, 1, 1)
        grid.attach(model_box, 1, r, 1, 1); r += 1

        filename_entry = Gtk.Entry(text="admin", hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_admin_builder_dialog.py:223:29"), xalign=0), 0, r, 1, 1)
        grid.attach(filename_entry, 1, r, 1, 1); r += 1

        # Ligne d'enregistrement éditable
        register_entry = Gtk.Entry(hexpand=True)
        register_entry.set_placeholder_text(t("widgets/django_admin_builder_dialog.py:333:45"))
        grid.attach(Gtk.Label(label=t("widgets/django_admin_builder_dialog.py:334:37"), xalign=0), 0, r, 1, 1)
        grid.attach(register_entry, 1, r, 1, 1); r += 1

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        # ── Découverte automatique des modèles depuis le nom d'app ──────────
        def _refresh_model_suggestions(*_):
            import ast as _ast
            app_idx = app_dd.get_selected()
            if app_idx < 0 or app_idx >= len(self.apps):
                return
            app = self.apps[app_idx]
            app_path: Path = app["path"]
            model_names: list[str] = []
            for models_file in sorted(set(app_path.rglob("models*.py")) | set(module_files(app_path, "models"))):
                try:
                    src = models_file.read_text(encoding="utf-8", errors="replace")
                    tree = _ast.parse(src)
                    for node in _ast.walk(tree):
                        if isinstance(node, _ast.ClassDef) and node.bases:
                            bases = [_ast.unparse(b) for b in node.bases]
                            if any("Model" in b for b in bases):
                                model_names.append(node.name)
                except Exception:
                    signaler_erreur()
            if model_names:
                model_dd.set_model(Gtk.StringList.new(model_names))
                model_dd.set_visible(True)
            else:
                model_dd.set_visible(False)

        # Quand on choisit dans le dropdown, remplir model_entry + register_entry
        def _on_model_dd_selected(*_):
            selected = model_dd.get_selected()
            model_list = model_dd.get_model()
            if selected == Gtk.INVALID_LIST_POSITION or not model_list:
                return
            name = model_list.get_string(selected)
            model_entry.set_text(name)
            _update_register_entry()

        def _update_register_entry(*_):
            model_name = model_entry.get_text().strip()
            if model_name.isidentifier():
                register_entry.set_text(tf("widgets/django_admin_builder_dialog.py:379:42", model_name, model_name))

        app_dd.connect("notify::selected", _refresh_model_suggestions)
        model_dd.connect("notify::selected", _on_model_dd_selected)
        model_entry.connect("changed", _update_register_entry)
        _refresh_model_suggestions()

        def _on_create(*_):
            app_idx = app_dd.get_selected()
            if app_idx < 0 or app_idx >= len(self.apps):
                status_lbl.set_label(t("widgets/django_admin_builder_dialog.py:389:38"))
                return
            app = self.apps[app_idx]
            model_name = model_entry.get_text().strip()
            if not model_name.isidentifier():
                status_lbl.set_label(t("widgets/django_admin_builder_dialog.py:394:38"))
                return
            filename = filename_entry.get_text().strip() or "admin"
            register_line = register_entry.get_text().strip()

            def _work():
                _write_modeladmin_with_register(
                    default_module_file(app["path"], filename), model_name, register_line
                )

            def _on_done(_result):
                self.log(tf("widgets/django_admin_builder_dialog.py:r:405:25", model_name, app['name'], filename))
                dlg.close()
                self._rescan(on_done=self._rebuild_left_list)

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_admin_builder_dialog.py:411:39", type(exc).__name__, exc))

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_admin_builder_dialog.py:414:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:252:33"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:254:33"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()

    # ── Sélection d'une application ─────────────────────────────────────────
    def _on_select_app(self, _btn, app_name: str):
        self._current_app = app_name
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        data = self._by_app[app_name]
        self._detail_box.append(Gtk.Label(
            label=f"📦 {app_name}", xalign=0, css_classes=["control-section-title"]))

        # CONFIGURATION
        for cfg in data["appconfigs"]:
            self._detail_box.append(self._render_appconfig_frame(cfg))

        # ADMINISTRATION (avec les Inline utilisés en référence)
        inline_by_name = {i.name: i for i in data["inlines"]}
        for adm in data["admins"]:
            self._detail_box.append(self._render_admin_frame(adm, inline_by_name))

        if not data["admins"]:
            self._detail_box.append(Gtk.Label(
                label=t("widgets/django_admin_builder_dialog.py:179:23"),
                xalign=0, css_classes=["dim-label"]))

    def _render_appconfig_frame(self, cfg: AppConfigSchema) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        info_lines = [f"CONFIGURATION — {cfg.name}"]
        if cfg.base_classes:
            info_lines.append(tf("widgets/django_admin_builder_dialog.py:v:464:30", ', '.join(cfg.base_classes)))
        if cfg.other_attributes:
            info_lines.append(tf("widgets/django_admin_builder_dialog.py:v:466:30", ', '.join(cfg.other_attributes)))
        if cfg.ready:
            info_lines.append("")
            info_lines.append("  STARTUP / ready()")
            if cfg.ready.imports:
                info_lines.append(f"    IMPORT SIGNALS   {', '.join(cfg.ready.imports)}")
            if cfg.ready.calls:
                info_lines.append(f"    APPELS           {', '.join(cfg.ready.calls)}")
            if cfg.ready.dynamic_imports:
                info_lines.append(f"    DYNAMIQUE ⚠️      {', '.join(cfg.ready.dynamic_imports)}")
            info_lines.append(f"    IF/BOUCLES/TRY   {cfg.ready.conditions}/{cfg.ready.loops}/{cfg.ready.tries}")
        rel = cfg.source_file.relative_to(self.project_root) if self.project_root else cfg.source_file
        info_lines.append("")
        info_lines.append(f"  {rel} (lignes {cfg.line_start}–{cfg.line_end})")
        editable = bool(cfg.source_file and cfg.line_start)
        if not editable:
            box.append(Gtk.Label(
                label=t("widgets/django_admin_builder_dialog.py:211:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return box

        form = Gtk.Grid(row_spacing=4, column_spacing=8)
        set_margins(form, 8)
        widgets: dict[str, Gtk.Entry] = {}
        for row, attr in enumerate(("name", "label", "verbose_name", "path", "default_auto_field")):
            entry = Gtk.Entry(hexpand=True)
            entry.set_text(self._rendered_to_csv(cfg.attributes.get(attr, "")) if attr != "name" else cfg.attributes.get(attr, "").strip('"\''))
            if attr == "default_auto_field":
                entry.set_placeholder_text(t("widgets/django_admin_builder_dialog.py:228:44"))
            form.attach(Gtk.Label(label=attr, xalign=0), 0, row, 1, 1)
            form.attach(entry, 1, row, 1, 1)
            widgets[attr] = entry
        box.append(form)

        status_lbl = Gtk.Label(xalign=0, css_classes=["dim-label"])
        save_btn = Gtk.Button(icon_name="document-save-symbolic")
        save_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:235:37"))
        save_btn.set_halign(Gtk.Align.START)
        save_btn.connect("clicked", lambda *_: self._on_save_appconfig(cfg, widgets, status_lbl))
        box.append(save_btn)
        box.append(status_lbl)

        # §correctif « même architecture que le constructeur de modèle » :
        # le bouton « 🧬 Éditer ready() » annoncé dans la docstring de ce
        # fichier n'était jamais réellement posé — seul un texte l'annonçait
        # ("voir bouton d'édition ci-dessous", juste au-dessus). ready()
        # est toujours éditable (méthode présente ou non — rewrite_method_body
        # l'ajoute en fin de classe si absente), donc le bouton reste
        # toujours proposé, pas seulement quand cfg.ready est déjà rempli.
        edit_ready_btn = Gtk.Button( icon_name="applications-development-symbolic")
        edit_ready_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:516:41"))
        edit_ready_btn.add_css_class("suggested-action")
        edit_ready_btn.set_halign(Gtk.Align.START)
        edit_ready_btn.connect("clicked", lambda *_, c=cfg: self._open_method_logic_editor(c, "ready"))
        box.append(edit_ready_btn)

        other_w = self._build_other_attrs_widget(
            cfg,
            lambda new_other, _cfg=cfg: (
                write_other_attributes(_cfg, new_other),
                setattr(_cfg, "other_attributes", {
                    k: v for k, v in new_other.items() if v
                }),
            ),
        )
        if other_w:
            box.append(other_w)

        extra_w = self._build_extra_stmts_widget(
            cfg,
            lambda new_extra, _cfg=cfg: (
                write_extra_stmts(_cfg, new_extra),
                setattr(_cfg, "extra_stmts", new_extra),
            ),
        )
        if extra_w:
            box.append(extra_w)

        return box

    def _on_save_appconfig(self, cfg: AppConfigSchema, widgets: dict, status_lbl: Gtk.Label):
        attrs = {attr: w.get_text().strip() for attr, w in widgets.items()}
        try:
            write_appconfig_attributes(cfg, attrs)
        except Exception as exc:
            msg = tf("widgets/django_admin_builder_dialog.py:r:551:18", type(exc).__name__, exc)
            status_lbl.set_label(msg)
            self.log(msg)
            return

        rel = cfg.source_file.relative_to(self.project_root) if self.project_root else cfg.source_file
        msg = tf("widgets/django_admin_builder_dialog.py:r:557:14", cfg.name, rel)
        status_lbl.set_label(msg)
        self.log(msg)

        app_name = next((n for n, d in self._by_app.items() if cfg in d["appconfigs"]), None)
        if app_name:
            data = self._by_app[app_name]
            new_cfgs = analyze_appconfig_file(cfg.source_file)
            data["appconfigs"] = [c for c in data["appconfigs"] if c.source_file != cfg.source_file] + new_cfgs
            self._on_select_app(None, app_name)

    # ── Widget générique pour éléments atypiques ─────────────────────────────

    def _build_extra_stmts_widget(self, schema, on_save_extra) -> Gtk.Widget | None:
        """Retourne un Gtk.Frame listant les extra_stmts du schema,
        ou None s'il n'y en a pas. on_save_extra(list[(lineno,src)]) est
        appelé quand l'utilisateur clique « Enregistrer »."""
        extra = getattr(schema, "extra_stmts", [])
        if not extra:
            return None

        frame = Gtk.Frame(label=tf("widgets/django_admin_builder_dialog.py:578:34", len(extra)))
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(outer, 8)
        frame.set_child(outer)
        outer.append(Gtk.Label(
            label=t("widgets/django_admin_builder_dialog.py:583:18"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))

        rows: list[dict] = []
        rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        outer.append(rows_box)

        def _on_delete(cell):
            rows.remove(cell)
            rows_box.remove(cell["row"])

        def _add_row(lineno, src):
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

        for lineno, src in extra:
            _add_row(lineno, src)

        status_lbl = Gtk.Label(xalign=0, css_classes=["dim-label"])
        save_btn = Gtk.Button(icon_name="document-save-symbolic")
        save_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:620:35"))
        save_btn.set_halign(Gtk.Align.START)

        def _on_save(*_):
            result = [(c["state"]["lineno"], c["state"]["src"]) for c in rows]
            try:
                on_save_extra(result)
                status_lbl.set_label(t("widgets/django_admin_builder_dialog.py:627:38"))
            except Exception as exc:
                status_lbl.set_label(f"❌ {exc}")

        save_btn.connect("clicked", _on_save)
        outer.append(save_btn)
        outer.append(status_lbl)
        return frame

    # ── Widget générique pour les « autres attributs » (other_attributes) ────

    def _build_other_attrs_widget(self, schema, on_save_other) -> Gtk.Widget | None:
        """Retourne un Gtk.Frame listant les other_attributes du schema sous
        forme de lignes clé = valeur éditables, ou None s'il n'y en a pas.
        on_save_other(dict[str, str|None]) est appelé avec l'enregistrement.
        Complète _build_extra_stmts_widget : ici, ce sont des assignations
        de classe simples (`nom = expr`) déjà isolées par l'analyseur —
        éditables ligne par ligne au lieu de rester en code brut."""
        other = getattr(schema, "other_attributes", {})
        if not other:
            return None

        frame = Gtk.Frame(label=tf("widgets/django_admin_builder_dialog.py:649:34", len(other)))
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(outer, 8)
        frame.set_child(outer)
        outer.append(Gtk.Label(
            label=t("widgets/django_admin_builder_dialog.py:654:18"),
            xalign=0, wrap=True, css_classes=["dim-label"],
        ))

        rows: list[dict] = []
        rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        outer.append(rows_box)

        def _add_row(name: str, value: str):
            row = Gtk.Box(spacing=6)
            key_entry = Gtk.Entry(text=name, editable=False, hexpand=False)
            key_entry.set_size_request(160, -1)
            val_entry = Gtk.Entry(text=value, hexpand=True)
            row.append(key_entry)
            row.append(Gtk.Label(label="="))
            row.append(val_entry)
            w = {"row": None, "name": name, "val": val_entry, "deleted": False}

            def _remove(_w=w):
                _w["deleted"] = True
                rows_box.remove(_w["row"])

            wrapper = build_node_row("🔩", row, on_delete=_remove,
                                      delete_tooltip=t("widgets/django_admin_builder_dialog.py:r:676:53"))
            w["row"] = wrapper
            rows.append(w)
            rows_box.append(wrapper)

        for name, value in other.items():
            _add_row(name, value)

        status_lbl = Gtk.Label(xalign=0, css_classes=["dim-label"])
        save_btn = Gtk.Button(icon_name="document-save-symbolic")
        save_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:689:35"))
        save_btn.set_halign(Gtk.Align.START)

        def _on_save(*_):
            result: dict[str, str | None] = {}
            for w in rows:
                result[w["name"]] = None if w["deleted"] else w["val"].get_text().strip()
            try:
                on_save_other(result)
                status_lbl.set_label(t("widgets/django_admin_builder_dialog.py:698:38"))
            except Exception as exc:
                status_lbl.set_label(f"❌ {exc}")

        save_btn.connect("clicked", _on_save)
        outer.append(save_btn)
        outer.append(status_lbl)
        return frame

    @staticmethod
    def _rendered_to_csv(rendered: str) -> str:
        """Convertit une valeur rendue par ast.unparse (ex. ('nom', 'prix'))
        en une liste lisible séparée par des virgules, pour affichage dans
        un Gtk.Entry. Repli sur le texte brut si ce n'est pas un tuple/liste
        de littéraux simples (ex. attribut dynamique)."""
        import ast as _ast
        try:
            val = _ast.literal_eval(rendered)
        except Exception:
            return rendered
        if isinstance(val, (list, tuple)):
            return ", ".join(str(v) for v in val)
        return str(val)

    @staticmethod
    def _csv_to_list(text: str) -> list[str]:
        return [t.strip() for t in text.split(",") if t.strip()]

    def _graph_diagnostics_for(self, adm: ModelAdminSchema) -> list:
        """Diagnostics du graphe global (§178/§179) concernant ce ModelAdmin
        précis (modèle introuvable, list_display référençant un champ
        absent...). Liste vide si aucun graphe global fourni."""
        if not self.project_graph or not adm.source_file:
            return []
        return [d for d in self.project_graph.diagnostics_for_file(adm.source_file)
                if d.link == "models->admin" and d.line == adm.line_start]

    def _render_admin_frame(self, adm: ModelAdminSchema, inline_by_name: dict) -> Gtk.Widget:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        is_anonymous = adm.name == "(anonyme)"
        if is_anonymous:
            header.append(Gtk.Label(
                label=f"🏛 {adm.name}  →  {adm.model or '?'}", xalign=0, css_classes=["control-section-title"]))
        else:
            header.append(Gtk.Label(label="🏛", xalign=0, css_classes=["control-section-title"]))
            name_entry = Gtk.Entry(text=adm.name, hexpand=True)
            header.append(name_entry)
            header.append(Gtk.Label(label=f"→  {adm.model or '?'}", xalign=0))
            btn_rename = Gtk.Button( icon_name="document-edit-symbolic")
            btn_rename.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:749:41"))

            def _on_rename(*_, a=adm, entry=name_entry):
                new_name = entry.get_text().strip()
                old_name = a.name
                if not new_name or new_name == old_name:
                    return
                try:
                    rename_top_level_def(a.source_file, old_name, new_name, a.line_start)
                except Exception as exc:
                    self.log(tf("widgets/django_admin_builder_dialog.py:r:756:29", type(exc).__name__, exc))
                    return
                self.log(tf("widgets/django_admin_builder_dialog.py:r:758:25", old_name, new_name, a.source_file.relative_to(self.project_root)))
                a.name = new_name
                self._on_select_app(None, self._current_app)

            btn_rename.connect("clicked", _on_rename)
            header.append(btn_rename)
        if adm.model:
            btn_model = Gtk.Button(icon_name="document-open-symbolic")
            btn_model.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:290:42"))
            app_hint = adm.source_file.parent.name if adm.source_file else None
            btn_model.connect(
                "clicked",
                lambda *_, n=adm.model, h=app_hint: self._open_models_dialog(n, h),
            )
            header.append(btn_model)
        box.append(header)

        info_lines = [f"ENREGISTREMENT   {adm.registration_kind or '?'}"]
        if adm.dynamic_flags:
            info_lines.append(f"{'DYNAMIQUE ⚠️':<20} {', '.join(adm.dynamic_flags)}")
        if adm.other_attributes:
            info_lines.append(f"{'(autres, conservés)':<20} {', '.join(adm.other_attributes)}")
        for d in self._graph_diagnostics_for(adm):
            icon = {"error": "❌", "warning": "⚠️", "info": "ℹ️"}.get(d.severity, "•")
            info_lines.append(f"{icon} {d.message}")
        if adm.source_file:
            rel = adm.source_file.relative_to(self.project_root) if self.project_root else adm.source_file
            info_lines.append(f"{rel} (lignes {adm.line_start}–{adm.line_end})" if adm.line_start else f"{rel}")
        editable = bool(adm.source_file and adm.line_start)
        if not editable:
            box.append(Gtk.Label(
                label=t("widgets/django_admin_builder_dialog.py:322:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return box

        form = Gtk.Grid(row_spacing=4, column_spacing=8)
        set_margins(form, 8)
        widgets: dict[str, Gtk.Entry] = {}
        row = 0
        for attr, label in _EDITABLE_LIST_ATTRS:
            entry = Gtk.Entry(hexpand=True)
            entry.set_text(self._rendered_to_csv(adm.attributes.get(attr, "")))
            entry.set_placeholder_text(t("widgets/django_admin_builder_dialog.py:333:40"))
            form.attach(Gtk.Label(label=label, xalign=0), 0, row, 1, 1)
            form.attach(entry, 1, row, 1, 1)
            widgets[attr] = entry
            row += 1

        inlines_entry = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/django_admin_builder_dialog.py:339:66"))
        inlines_entry.set_text(", ".join(adm.inlines))
        form.attach(Gtk.Label(label="inlines", xalign=0), 0, row, 1, 1)
        form.attach(inlines_entry, 1, row, 1, 1)
        widgets["inlines"] = inlines_entry
        row += 1

        actions_entry = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/django_admin_builder_dialog.py:346:66"))
        actions_entry.set_text(self._rendered_to_csv(adm.attributes.get("actions", "")))
        form.attach(Gtk.Label(label="actions", xalign=0), 0, row, 1, 1)
        form.attach(actions_entry, 1, row, 1, 1)
        widgets["actions"] = actions_entry
        row += 1

        box.append(form)

        status_lbl = Gtk.Label(xalign=0, css_classes=["dim-label"])
        save_btn = Gtk.Button(icon_name="document-save-symbolic")
        save_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:356:37"))
        save_btn.set_halign(Gtk.Align.START)
        save_btn.connect("clicked", lambda *_: self._on_save_admin(adm, widgets, status_lbl))
        box.append(save_btn)
        box.append(status_lbl)

        if adm.inlines:
            inline_desc = []
            for name in adm.inlines:
                inl = inline_by_name.get(name)
                inline_desc.append(f"{name} ({inl.kind} → {inl.model})" if inl else name)
            box.append(Gtk.Label(
                label=tf("widgets/django_admin_builder_dialog.py:840:24", ', '.join(inline_desc)),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        # §correctif « même architecture que le constructeur de modèle » :
        # adm.custom_methods n'était jusqu'ici listé qu'en texte brut dans
        # info_lines — _open_method_logic_editor/_explain_admin_method/
        # _use_admin_method existaient déjà dans ce fichier mais n'étaient
        # jamais appelées nulle part. Même patron que
        # widgets/django_models_dialog.py::_build_methods_section /
        # widgets/django_views_builder_dialog.py::_build_view_methods_section
        # (un Expander par méthode, boutons directs, jamais de fenêtre
        # intermédiaire à choisir avant d'agir).
        if adm.custom_methods:
            box.append(self._build_admin_methods_section(adm))

        other_w = self._build_other_attrs_widget(
            adm,
            lambda new_other, _adm=adm: (
                write_other_attributes(_adm, new_other),
                setattr(_adm, "other_attributes", {
                    k: v for k, v in new_other.items() if v
                }),
            ),
        )
        if other_w:
            box.append(other_w)

        extra_w = self._build_extra_stmts_widget(
            adm,
            lambda new_extra, _adm=adm: (
                write_extra_stmts(_adm, new_extra),
                setattr(_adm, "extra_stmts", new_extra),
            ),
        )
        if extra_w:
            box.append(extra_w)

        return box

    def _on_save_admin(self, adm: ModelAdminSchema, widgets: dict, status_lbl: Gtk.Label):
        list_attrs = {attr: self._csv_to_list(w.get_text()) for attr, w in widgets.items()}
        action_names = list_attrs.get("actions", [])
        try:
            write_modeladmin_attributes(adm, list_attrs)
            created = append_admin_action_skeletons(adm, action_names) if action_names else []
        except Exception as exc:
            msg = tf("widgets/django_admin_builder_dialog.py:r:883:18", type(exc).__name__, exc)
            status_lbl.set_label(msg)
            self.log(msg)
            return

        rel = adm.source_file.relative_to(self.project_root) if self.project_root else adm.source_file
        msg = tf("widgets/django_admin_builder_dialog.py:r:889:14", adm.name, rel)
        if created:
            msg += tf("widgets/django_admin_builder_dialog.py:v:890:19", ', '.join(created))
        status_lbl.set_label(msg)
        self.log(msg)

        # Relit le fichier pour rafraîchir le modèle interne (positions
        # d'attributs, éventuelles nouvelles méthodes d'action) sans toucher
        # aux autres fichiers admin.py de la même app.
        app_name = next((n for n, d in self._by_app.items() if adm in d["admins"]), None)
        if app_name:
            data = self._by_app[app_name]
            admins2, inlines2 = analyze_admin_file(adm.source_file)
            data["admins"] = [a for a in data["admins"] if a.source_file != adm.source_file] + admins2
            data["inlines"] = [i for i in data["inlines"] if i.name not in {x.name for x in inlines2}] + inlines2
            self._on_select_app(None, app_name)

    def _explain_admin_method(self, schema, method_name: str):
        code, _params = get_method_source(schema, method_name)
        open_explain_dialog(self, f"{schema.name}.{method_name}", "admin_method",
                             code, self.ai_engine, log=self.log)

    def _use_admin_method(self, schema, method_name: str):
        code, params = get_method_source(schema, method_name)
        if not code:
            self.log(tf("widgets/django_admin_builder_dialog.py:r:914:21", schema.name, method_name))
            return
        use_params = [(p, "") for p in params]
        use_and_copy(self, method_name, use_params, self.log)

    def _build_admin_methods_section(self, adm: ModelAdminSchema) -> Gtk.Widget:
        """Section « Méthodes personnalisées » d'un ModelAdmin — même
        patron que widgets/django_models_dialog.py::_build_methods_section
        et widgets/django_views_builder_dialog.py::_build_view_methods_section :
        un Gtk.Expander par méthode, boutons directement dedans."""
        frame = Gtk.Frame(label=tf("widgets/django_admin_builder_dialog.py:927:34", len(adm.custom_methods)))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(inner, 8)
        frame.set_child(inner)

        for mname in adm.custom_methods:
            exp = Gtk.Expander(label=f"🧬 {mname}")
            exp_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            set_margins(exp_inner, 8)
            exp.set_child(exp_inner)
            inner.append(exp)

            # §correctif « interfaces no-code unifiées, jamais de code »
            # (17/09/2026) : carte structurelle dans l'Expander, plus de
            # bouton "Voir le code source" ouvrant du code brut.
            _src, _params = get_method_source(adm, mname)
            try:
                nodes = get_method_body_nodes(adm, mname)
            except Exception:
                nodes = None
            _acts = []
            _card = structure_card.build_function_card(
                mname, [p for p in _params if p != "self"],
                len(_src.splitlines()), nodes=nodes)

            edit_btn = Gtk.Button( icon_name="applications-development-symbolic")
            edit_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:953:39"))
            edit_btn.add_css_class("suggested-action")
            edit_btn.connect("clicked", lambda *_, m=mname: self._open_method_logic_editor(adm, m))
            _acts.append(edit_btn)

            explain_btn = Gtk.Button( icon_name="help-about-symbolic")
            explain_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:959:42"))
            explain_btn.connect("clicked", lambda *_, m=mname: self._explain_admin_method(adm, m))
            _acts.append(explain_btn)

            use_btn = Gtk.Button( icon_name="view-grid-symbolic")
            use_btn.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:964:38"))
            use_btn.connect("clicked", lambda *_, m=mname: self._use_admin_method(adm, m))
            _acts.append(use_btn)
            exp_inner.append(structure_card.attach_actions(_card, _acts))  # boutons dans la description, en liste verticale

        return frame

    def _open_method_logic_editor(self, schema, method_name: str):
        """Éditeur de logique imbriquée (conditions/boucles/exceptions/
        match, imbrication arbitraire) sur le CORPS RÉEL d'une méthode
        existante — ready() (AppConfigSchema) ou une méthode personnalisée
        de ModelAdminSchema. Même widget/patron que
        DjangoViewsBuilderDialog._open_logic_editor_dialog : rien n'est
        remplacé par un squelette générique, seul ce que l'utilisateur
        modifie explicitement dans l'arbre change."""
        try:
            nodes = get_method_body_nodes(schema, method_name)
        except Exception as exc:
            self.log(tf("widgets/django_admin_builder_dialog.py:r:979:21", schema.name, method_name, exc))
            return

        dlg = Gtk.Window()
        title = tf("widgets/django_admin_builder_dialog.py:986:18", schema.name, method_name)
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_admin_builder_dialog.py:995:18"),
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
            pending_imports = list(editor.pending_imports)

            def _work():
                rewrite_method_body(schema, method_name, editor.get_nodes())
                added, imports_error = [], None
                if pending_imports:
                    try:
                        added = ensure_imports_in_file(schema.source_file, pending_imports)
                    except Exception as exc:
                        imports_error = exc
                return added, imports_error

            def _on_done(result):
                added, imports_error = result
                rel = schema.source_file.relative_to(self.project_root) if self.project_root else schema.source_file
                self.log(tf("widgets/django_admin_builder_dialog.py:r:1026:25", schema.name, method_name, rel))
                if imports_error is not None:
                    self.log(tf("widgets/django_admin_builder_dialog.py:r:1028:29", type(imports_error).__name__, imports_error, ', '.join(pending_imports)))
                elif added:
                    self.log(tf("widgets/django_admin_builder_dialog.py:r:1031:29", rel, ', '.join(added)))
                editor.pending_imports.clear()
                self._refresh_after_logic_edit(schema)
                dlg.close()

            def _on_error(exc):
                btn_save.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_admin_builder_dialog.py:1042:39", type(exc).__name__, exc))

            btn_save.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_admin_builder_dialog.py:1045:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:451:39"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_admin_builder_dialog.py:453:37"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _refresh_after_logic_edit(self, schema):
        """Re-analyse le fichier touché (AppConfig ou ModelAdmin) et
        rafraîchit l'app actuellement affichée — même principe que
        _on_save_appconfig/_on_save_admin."""
        for app_name, data in self._by_app.items():
            if schema in data["appconfigs"]:
                new_cfgs = analyze_appconfig_file(schema.source_file)
                data["appconfigs"] = [c for c in data["appconfigs"] if c.source_file != schema.source_file] + new_cfgs
                self._on_select_app(None, app_name)
                return
            if schema in data["admins"]:
                new_admins, new_inlines = analyze_admin_file(schema.source_file)
                data["admins"] = [a for a in data["admins"] if a.source_file != schema.source_file] + new_admins
                data["inlines"] = [i for i in data["inlines"] if i.source_file != schema.source_file] + new_inlines
                self._on_select_app(None, app_name)
                return

    # ── Navigation croisée (même principe que django_views_builder_dialog.py) ──
    def _open_models_dialog(self, model_name: str | None = None, app_hint: str | None = None):
        from .django_models_dialog import DjangoModelsDialog, open_and_select_model
        if model_name:
            open_and_select_model(self.get_root(), self.project_root, self.log, model_name, app_hint)
        else:
            DjangoModelsDialog(self.get_root(), self.project_root, self.log).present()
