"""Constructeur visuel des templatetags Django — Serena
================================================================================
Même patron que DjangoSignalsBuilderDialog / DjangoAdminBuilderDialog : analyse
en lecture seule des filtres/tags déjà présents (app/templatetags/*.py, via
django_templatetags_analyzer.py — déjà seulement SCANNÉS jusqu'ici par
django_template_analyzer.py pour la résolution des templates, jamais
éditables), plus création no-code d'un nouveau filtre/simple_tag/
inclusion_tag (squelette avec TODO). L'édition du CORPS d'un filtre/tag
existant (hors @register.tag bas niveau, inventaire seul) se fait via un
éditeur de logique imbriquée (LogicEditorWidget, IR partagé logic_ir.py) —
un filtre/tag étant une fonction top-level, réutilise TEL QUEL le
localisateur générique logic_module_analyzer.FunctionSchema/
get_function_body_nodes/rewrite_function_body, même chemin exact que pour
un récepteur de signal (django_signals_dialog.py) ou une tâche Celery.

NOTE i18n : fichier nouveau, labels en anglais (langue par défaut de l'app) —
même remarque que django_signals_dialog.py, conversion i18n possible plus
tard via le même pipeline (i18n_extract.py) que les autres dialogues.
"""
from __future__ import annotations
from ..i18n import t, tf
from pathlib import Path
import re

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..async_utils import run_async, StaleGuard
from ..config import global_log, set_margins, enable_window_controls
from ..ui_icons import set_icon_label
from .nocode import builder_layout
from .django_project_utils import find_local_apps
from .django_templatetags_analyzer import (
    find_templatetags_files, analyze_templatetags_file, get_tag_source,
    create_filter, create_simple_tag, create_inclusion_tag, TagSchema,
)
from .logic_module_analyzer import FunctionSchema, get_function_body_nodes, rewrite_function_body
from .logic_editor_widget import LogicEditorWidget
from .universal_builder_dialog import open_dependency_picker
from ..graph_compiler import ensure_imports_in_file
from .extra_stmts_editor import build_readonly_code_preview

_KIND_ICON = {"filter": "🔡", "simple_tag": "🏷️", "inclusion_tag": "🧩", "tag": "⚙️"}
_KIND_LABELS = ["Filter", "Simple tag", "Inclusion tag"]
_KIND_VALUES = ["filter", "simple_tag", "inclusion_tag"]


class DjangoTemplateTagsBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des templatetags personnalisés d'un
    projet : un filtre/tag par fonction décorée @register.* dans
    app/templatetags/*.py, avec création no-code de nouveaux filtres/tags."""

    def __init__(self, parent, project_root: Path | None, log_callback=None,
                 on_open_in_editor=None, ai_engine=None):
        super().__init__()
        self.set_default_size(1040, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "🏷️ Templatetags Builder")

        self.log = log_callback or global_log
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        self.ai_engine = ai_engine

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self.status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self.status, 10)
        root.append(self.status)

        if not project_root:
            self.status.set_label(t("widgets/django_templatetags_dialog.py:75:35"))
            return

        self.apps = []  # rempli par _refresh_all (find_local_apps, glob disque : jamais sur le thread GTK)

        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(header_row, 10)
        btn_new = Gtk.Button( icon_name="list-add-symbolic")
        btn_new.set_tooltip_text(t("widgets/django_templatetags_dialog.py:83:34"))
        btn_new.add_css_class("suggested-action")
        btn_new.connect("clicked", lambda *_: self._open_new_tag_form())
        header_row.append(btn_new)
        root.append(header_row)

        banner = Adw.Banner(
            title=t("widgets/django_templatetags_dialog.py:91:18"),
            revealed=True,
        )
        root.append(banner)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(paned)  # empilé en portrait
        paned.set_hexpand(True)
        paned.set_vexpand(True)
        paned.set_position(340)
        root.append(paned)

        left_scroll = Gtk.ScrolledWindow()
        left_scroll.set_size_request(340, -1)
        left_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        self._left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(self._left_box, 10)
        left_scroll.set_child(self._left_box)
        paned.set_start_child(left_scroll)
        paned.set_resize_start_child(False)

        paned.set_shrink_start_child(False)

        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self._detail_box, 14)
        right_scroll.set_child(self._detail_box)
        paned.set_end_child(right_scroll)

        self._refresh_all()
        self._show_placeholder("⟵ Select a filter or tag to see its details.")

    # ── Analyse (par app / fichier) ────────────────────────────────────────
    def _refresh_all(self):
        # Scan/parsing de tous les fichiers templatetags/*.py de toutes les
        # apps sur un thread d'arrière-plan (async_utils.run_async), jamais
        # sur le thread GTK — StaleGuard ignore un résultat devenu obsolète
        # si une nouvelle analyse est relancée entre-temps (ex. création
        # d'un nouveau filtre pendant qu'un scan précédent est encore en vol).
        prev_guard = getattr(self, "_refresh_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = self._refresh_guard = StaleGuard()
        self.status.set_label(t("widgets/django_templatetags_dialog.py:134:31"))

        def _work():
            by_app: dict[str, dict] = {}
            n_tags = 0
            apps = find_local_apps(self.project_root)
            for app in apps:
                app_path: Path = app["path"]
                by_file: dict[Path, list[TagSchema]] = {}
                for f in find_templatetags_files(app_path):
                    tags = analyze_templatetags_file(f, app_name=app["name"])
                    if tags:
                        by_file[f] = tags
                        n_tags += len(tags)
                if by_file:
                    by_app[app["name"]] = {"path": app_path, "by_file": by_file}
            return by_app, n_tags, apps

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self.apps = result[2]
            self._apply_refresh(result[0], result[1])

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.status.set_label(tf("widgets/django_templatetags_dialog.py:160:36", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _apply_refresh(self, by_app: dict, n_tags: int):
        self._by_app = by_app

        self.status.set_label(
            f"🏷️ {n_tags} filter(s)/tag(s) detected in {len(self._by_app)} app(s) "
            f"— read-only analysis, creation via \"New filter / tag\"."
        )

        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        if not self._by_app:
            self._left_box.append(Gtk.Label(
                label=t("widgets/django_templatetags_dialog.py:179:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        for app_name in sorted(self._by_app):
            data = self._by_app[app_name]
            self._left_box.append(Gtk.Label(label=f"📦 {app_name}", xalign=0, css_classes=["control-section-title"]))
            for file_path, tags in sorted(data["by_file"].items()):
                rel = file_path.relative_to(self.project_root) if self.project_root else file_path
                _blk = builder_layout.group_block(self._left_box, str(rel))
                for tg in tags:
                    btn = Gtk.Button()
                    btn.set_has_frame(False)
                    icon = _KIND_ICON.get(tg.kind, "▪")
                    label_txt = f"{tg.registered_name}  ({tg.function_name})"
                    set_icon_label(btn, icon, label_txt, ellipsize=True)
                    btn.connect("clicked", self._on_select_tag, app_name, tg)
                    builder_layout.style_item_button(btn); _blk.append(btn)

    def _show_placeholder(self, text: str):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt
        self._detail_box.append(Gtk.Label(label=text, xalign=0, css_classes=["dim-label"]))

    # ── Détail d'un filtre/tag ─────────────────────────────────────────────
    def _on_select_tag(self, _btn, app_name: str, tg: TagSchema):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        box = self._detail_box
        icon = _KIND_ICON.get(tg.kind, "▪")
        box.append(Gtk.Label(label=f"{icon} {tg.registered_name}", xalign=0, css_classes=["title-2"]))

        grid = Gtk.Grid(row_spacing=6, column_spacing=10)
        r = 0
        rows = [
            ("Kind", tg.kind),
            ("Registered name", tg.registered_name),
            ("Function", tg.function_name),
            ("Arguments", ", ".join(tg.args) or "—"),
            ("takes_context", str(tg.takes_context)),
            ("App", app_name),
            ("File", str(tg.source_file.relative_to(self.project_root))
                if self.project_root and tg.source_file else str(tg.source_file)),
        ]
        if tg.kind == "inclusion_tag":
            rows.insert(4, ("Template", tg.template_name or "—"))
        for label, value in rows:
            grid.attach(Gtk.Label(label=label, xalign=0, css_classes=["dim-label"]), 0, r, 1, 1)
            grid.attach(Gtk.Label(label=str(value), xalign=0, wrap=True), 1, r, 1, 1)
            r += 1
        box.append(grid)

        # § « gérer le concept Templatetag à 100% » — jusqu'ici : (1) le
        # template rendu par un inclusion_tag n'était qu'affiché (texte),
        # jamais ouvrable ; (2) rien n'indiquait dans quels templates ce
        # tag/filtre est réellement utilisé (aucun équivalent du
        # class_index/id_index du graphe déjà exploité par le Constructeur
        # CSS). Les deux sont ajoutés ici SANS toucher au graphe partagé
        # (ProjectTemplateGraph ne connaît pas les tags custom par
        # emplacement) : résolution/scan dédiés, à la demande.
        if tg.kind == "inclusion_tag" and tg.template_name and self.project_root:
            from .django_view_analyzer import resolve_template_path
            tmpl_path = resolve_template_path(self.project_root, tg.template_name)
            if tmpl_path:
                btn_tmpl = Gtk.Button(icon_name="insert-link-symbolic")
                btn_tmpl.set_tooltip_text(tf("widgets/django_templatetags_dialog.py:251:44", tg.template_name))
                btn_tmpl.set_halign(Gtk.Align.START)
                btn_tmpl.connect("clicked", lambda *_, p=tmpl_path: self._open_template_at(p))
                box.append(btn_tmpl)

        usage_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        box.append(usage_box)
        self._scan_tag_usage(tg, usage_box)

        if tg.kind == "tag":
            box.append(Gtk.Label(
                xalign=0, wrap=True, css_classes=["dim-label"],
                label=t("widgets/django_templatetags_dialog.py:263:22"),
            ))

        src = get_tag_source(tg)
        if src:
            box.append(build_readonly_code_preview(src))

        if tg.kind != "tag":
            btn_logic = Gtk.Button( icon_name="applications-development-symbolic")
            btn_logic.set_tooltip_text(t("widgets/django_templatetags_dialog.py:272:40"))
            btn_logic.add_css_class("suggested-action")
            btn_logic.set_halign(Gtk.Align.START)
            btn_logic.connect("clicked", lambda *_: self._open_tag_logic_editor(tg))
            box.append(btn_logic)

        if self.on_open_in_editor and tg.source_file:
            btn_open = Gtk.Button( icon_name="text-editor-symbolic")
            btn_open.set_tooltip_text(t("widgets/django_templatetags_dialog.py:280:39"))
            btn_open.set_halign(Gtk.Align.START)
            btn_open.connect("clicked", lambda *_: self.on_open_in_editor(tg.source_file))
            box.append(btn_open)

    def _scan_tag_usage(self, tg: TagSchema, container: Gtk.Box):
        """Scan asynchrone (jamais bloquant) de tous les templates du
        projet, à la recherche d'un usage de `{% registered_name %}` ou
        `|registered_name` — best-effort par regex (pas de vrai parsing
        DTL ici, contrairement à django_template_analyzer) : suffisant
        pour retrouver les templates concernés et les ouvrir, jamais
        utilisé pour une écriture."""
        if not self.project_root:
            return
        from .django_template_analyzer import find_template_files
        project_root = self.project_root
        name = re.escape(tg.registered_name)
        pattern = re.compile(rf"(\{{%\s*{name}\b|\|\s*{name}\b)")

        def _work():
            hits = []
            for p in find_template_files(project_root):
                try:
                    if pattern.search(p.read_text(encoding="utf-8", errors="replace")):
                        hits.append(p)
                except Exception:
                    continue
            return hits

        def _on_done(hits):
            if hits:
                container.append(Gtk.Label(
                    label=t("widgets/django_templatetags_dialog.py:312:27"), xalign=0, css_classes=["dim-label"]))
                for p in hits:
                    rel = str(p.relative_to(project_root))
                    btn = Gtk.Button(label=rel)
                    btn.set_has_frame(False)
                    btn.add_css_class("dim-label")
                    btn.set_tooltip_text(tf("widgets/django_templatetags_dialog.py:319:43", rel))
                    btn.connect("clicked", lambda *_, path=p: self._open_template_at(path))
                    container.append(btn)

        run_async(_work, on_done=_on_done, on_error=lambda exc: None)

    def _open_template_at(self, path: Path):
        from .django_templates_dialog import DjangoTemplateBuilderDialog
        DjangoTemplateBuilderDialog(self.get_root(), self.project_root, self.log,
                                     focus_path=path).present()

    def _open_tag_logic_editor(self, tg: TagSchema):
        """Éditeur de logique imbriquée sur le CORPS RÉEL du filtre/tag —
        un filtre/tag est une fonction top-level : réutilise TEL QUEL
        logic_module_analyzer.get_function_body_nodes/rewrite_function_body
        (même localisateur name/class_name que pour un récepteur de signal
        ou une tâche Celery), via un FunctionSchema minimal construit
        depuis TagSchema — jamais une seconde implémentation de ce
        localisateur."""
        fn = FunctionSchema(
            name=tg.function_name, source_file=tg.source_file,
            line_start=tg.lineno, line_end=tg.end_lineno, class_name=None,
        )
        try:
            nodes = get_function_body_nodes(fn)
        except Exception as exc:
            self.log(f"❌ Cannot open {tg.function_name}: {exc}")
            return

        dlg = Gtk.Window()
        title = tf("widgets/django_templatetags_dialog.py:349:18", tg.function_name)
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_templatetags_dialog.py:358:18"),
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
                rewrite_function_body(fn, editor.get_nodes())
            except Exception as exc:
                status_lbl.set_label(tf("widgets/django_templatetags_dialog.py:381:39", type(exc).__name__, exc))
                return
            rel = tg.source_file.relative_to(self.project_root) if self.project_root else tg.source_file
            self.log(f"🧬 Logic of {tg.function_name} updated in {rel} (backup .bak created).")
            if editor.pending_imports:
                try:
                    added = ensure_imports_in_file(tg.source_file, editor.pending_imports)
                except Exception as exc:
                    self.log(f"⚠️ Imports not written ({type(exc).__name__} — {exc}): "
                              f"{', '.join(editor.pending_imports)} — add manually.")
                else:
                    if added:
                        self.log(f"➕ Import(s) added to {rel}: {', '.join(added)}.")
            self._refresh_all()
            dlg.close()

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_templatetags_dialog.py:399:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_templatetags_dialog.py:402:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── Création d'un nouveau filtre/tag ──────────────────────────────────
    def _open_new_tag_form(self):
        if not self.apps:
            self.log("⚠️ No app detected to create a filter/tag.")
            return

        dlg = Gtk.Window()
        dlg.set_title(t("widgets/django_templatetags_dialog.py:419:23"))
        dlg.set_default_size(480, 460)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, "➕ New filter / tag")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=8, column_spacing=10)
        outer.append(grid)
        r = 0

        app_names = [a["name"] for a in self.apps]
        app_dd = Gtk.DropDown.new_from_strings(app_names)
        grid.attach(Gtk.Label(label=t("widgets/django_templatetags_dialog.py:434:37"), xalign=0), 0, r, 1, 1)
        grid.attach(app_dd, 1, r, 1, 1); r += 1

        kind_dd = Gtk.DropDown.new_from_strings(_KIND_LABELS)
        grid.attach(Gtk.Label(label=t("widgets/django_templatetags_dialog.py:438:37"), xalign=0), 0, r, 1, 1)
        grid.attach(kind_dd, 1, r, 1, 1); r += 1

        module_entry = Gtk.Entry(text="extras", hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_templatetags_dialog.py:442:37"), xalign=0), 0, r, 1, 1)
        grid.attach(module_entry, 1, r, 1, 1); r += 1

        name_entry = Gtk.Entry(placeholder_text=t("widgets/django_templatetags_dialog.py:445:49"), hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_templatetags_dialog.py:446:37"), xalign=0), 0, r, 1, 1)
        grid.attach(name_entry, 1, r, 1, 1); r += 1

        func_entry = Gtk.Entry(placeholder_text="python_function_name", hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_templatetags_dialog.py:450:37"), xalign=0), 0, r, 1, 1)
        grid.attach(func_entry, 1, r, 1, 1); r += 1

        args_entry = Gtk.Entry(placeholder_text=t("widgets/django_templatetags_dialog.py:453:49"), hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_templatetags_dialog.py:454:37"), xalign=0), 0, r, 1, 1)
        grid.attach(args_entry, 1, r, 1, 1); r += 1

        context_chk = Gtk.CheckButton(label="takes_context")
        grid.attach(Gtk.Label(label="", xalign=0), 0, r, 1, 1)
        grid.attach(context_chk, 1, r, 1, 1); r += 1

        template_entry = Gtk.Entry(
            placeholder_text=t("widgets/django_templatetags_dialog.py:462:30"), hexpand=True, sensitive=False)
        grid.attach(Gtk.Label(label=t("widgets/django_templatetags_dialog.py:463:37"), xalign=0), 0, r, 1, 1)
        grid.attach(template_entry, 1, r, 1, 1); r += 1

        def _on_kind_changed(*_):
            is_inclusion = _KIND_VALUES[kind_dd.get_selected()] == "inclusion_tag"
            template_entry.set_sensitive(is_inclusion)
            is_filter = _KIND_VALUES[kind_dd.get_selected()] == "filter"
            args_entry.set_sensitive(not is_filter)
        kind_dd.connect("notify::selected", _on_kind_changed)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_templatetags_dialog.py:479:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="view-more-symbolic")
        btn_create.set_tooltip_text(t("widgets/django_templatetags_dialog.py:482:37"))
        btn_create.add_css_class("suggested-action")
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        def _on_create(*_):
            app_idx = app_dd.get_selected()
            if app_idx < 0 or app_idx >= len(self.apps):
                status_lbl.set_label(t("widgets/django_templatetags_dialog.py:491:38"))
                return
            app = self.apps[app_idx]
            kind = _KIND_VALUES[kind_dd.get_selected()]

            module_name = module_entry.get_text().strip()
            registered_name = name_entry.get_text().strip()
            function_name = func_entry.get_text().strip()
            if not module_name.isidentifier():
                status_lbl.set_label(t("widgets/django_templatetags_dialog.py:500:38"))
                return
            if not registered_name:
                status_lbl.set_label(t("widgets/django_templatetags_dialog.py:503:38"))
                return
            if not function_name.isidentifier():
                status_lbl.set_label(t("widgets/django_templatetags_dialog.py:506:38"))
                return

            args = [a.strip() for a in args_entry.get_text().split(",") if a.strip()]
            takes_context = context_chk.get_active()

            template_name = ""
            if kind == "inclusion_tag":
                template_name = template_entry.get_text().strip()
                if not template_name:
                    status_lbl.set_label(t("widgets/django_templatetags_dialog.py:516:42"))
                    return

            # Écriture (création/complétion du module templatetags/*.py) sur
            # un thread d'arrière-plan (async_utils.run_async) : jamais de
            # disque touché sur le thread GTK.
            def _work():
                if kind == "filter":
                    create_filter(app["path"], module_name, registered_name, function_name)
                elif kind == "simple_tag":
                    create_simple_tag(app["path"], module_name, registered_name, function_name,
                                       args=args, takes_context=takes_context)
                else:  # inclusion_tag
                    create_inclusion_tag(app["path"], module_name, registered_name, function_name,
                                          template_name, args=args, takes_context=takes_context)

            def _on_done(_result):
                btn_create.set_sensitive(True)
                self.log(f"🏷️ {kind} `{registered_name}` created in "
                          f"{app['name']}/templatetags/{module_name}.py.")
                self._refresh_all()
                dlg.close()

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_templatetags_dialog.py:542:39", type(exc).__name__, exc))

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_templatetags_dialog.py:544:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_create.connect("clicked", _on_create)
        dlg.present()
