"""Constructeur visuel Middleware Django + Celery — Serena
========================================================================
Deux pipelines (§114 du cahier des charges) :
  - PIPELINE HTTP     : REQUEST → Middleware (dans l'ordre) → VIEW →
                        Middleware (ordre inverse) → RESPONSE
  - PIPELINE ASYNCHRONE : App Celery → Tâches (@shared_task/@app.task) →
                        Celery Beat (tâches périodiques)

Écriture (phase 2) :
  - MIDDLEWARE : réordonnancement (▲▼) ET ajout/suppression d'entrées,
    réécrits sur disque uniquement lorsque MIDDLEWARE est une affectation
    simple `MIDDLEWARE = [...]` dans settings.py (pas de += / .extend()
    ailleurs dans le fichier). L'ajout propose de générer un squelette de
    classe middleware si le chemin pointé ne correspond à rien d'existant.
  - CELERY : ajout d'une nouvelle tâche (squelette @shared_task/@app.task)
    dans un fichier tasks.py choisi, suppression d'une tâche existante.
  - CELERY BEAT : ajout/édition/suppression d'entrées de planification
    (CELERY_BEAT_SCHEDULE), réécriture complète du dict à chaque
    enregistrement.
  - LOGIQUE (corps existant) : chaque hook d'un middleware CLASSE
    (__call__, process_request, process_response, une méthode CUSTOM...)
    et chaque tâche Celery existante s'éditent désormais via un bouton
    « 🧬 Logique » — même LogicEditorWidget réutilisé TEL QUEL que pour
    les vues/modèles/formulaires/module logique (§4), lecture/écriture
    par django_admin_analyzer.get_method_body_nodes/rewrite_method_body
    (hooks de classe) et logic_module_analyzer.get_function_body_nodes/
    rewrite_function_body (tâches, fonctions top-level) — jamais une
    seconde implémentation de l'éditeur. Reste hors périmètre : le corps
    d'un middleware FONCTION (factory `def mw(get_response): ...`, dont
    la logique vit dans une fonction imbriquée non localisable par le
    même schéma name/class_name que les autres constructeurs).
Backup .bak systématique avant toute écriture.
"""
from __future__ import annotations
from ..i18n import t, tf
from pathlib import Path

import gi
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..config import global_log, set_margins, enable_window_controls
from ..ui_icons import tab_label_box
from ..async_utils import run_async, StaleGuard
from ..graph_compiler import ensure_imports_in_file
from .django_middleware_celery_analyzer import (
    analyze_middleware, find_celery_apps, find_tasks, find_beat_schedule,
    find_celery_candidate_files,
    can_write_middleware_order, write_middleware_order, write_middleware_list,
    create_middleware_skeleton, append_task_skeleton, remove_task,
    write_beat_schedule, analyze_middleware_entry,
    MiddlewareSchema, TaskSchema, BeatScheduleEntry,
)
from .django_admin_analyzer import get_method_body_nodes, rewrite_method_body
from .logic_module_analyzer import FunctionSchema, get_function_body_nodes, rewrite_function_body
from .logic_editor_widget import LogicEditorWidget
from .use_dialog import use_and_copy, open_explain_dialog, read_code_slice
from .universal_builder_dialog import open_dependency_picker
from .nocode.node_row import build_node_row
from .nocode.builder_layout import bound_width

_KIND_ICON = {"builtin": "🧱", "class": "🧩", "function": "⚙️", "third_party": "📦", "unresolved": "❓"}


class DjangoMiddlewareCeleryDialog(Gtk.Window):
    """Explorateur visuel Middleware + Celery d'un projet, en lecture seule."""

    def __init__(self, parent, project_root: Path | None, log_callback=None,
                 ai_engine=None):
        super().__init__()
        self.set_default_size(1040, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/django_middleware_celery_dialog.py:v:75:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.ai_engine = ai_engine

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(self.root)

        self.status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self.status, 10)
        self.root.append(self.status)

        if not project_root:
            self.status.set_label(t("widgets/django_middleware_celery_dialog.py:88:35"))
            return

        self._order_editable = False
        self._order_dirty = False
        self._middleware_box: Gtk.Box | None = None
        self._save_btn: Gtk.Button | None = None

        # analyze_middleware/find_celery_apps/find_tasks/find_beat_schedule
        # parcourent tous les fichiers .py du projet (settings, apps,
        # tasks.py...) : lancé sur un thread d'arrière-plan
        # (async_utils.run_async) pour ne jamais geler l'ouverture de la
        # fenêtre sur un gros projet Django. Le reste de l'interface n'est
        # construit qu'une fois l'analyse terminée, dans _build_body().
        self._analysis_spinner = SpinnerPct(); self._analysis_spinner.set_size_request(-1, -1)
        self._analysis_spinner.set_halign(Gtk.Align.START)
        self._analysis_spinner.start()
        self.root.append(self._analysis_spinner)
        self.status.set_label(t("widgets/django_middleware_celery_dialog.py:106:31"))

        prev_guard = getattr(self, "_analysis_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # une analyse précédente encore en vol devient obsolète
        guard = StaleGuard()
        self._analysis_guard = guard

        def _work():
            return self._run_analysis(project_root)

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self._apply_analysis(result)
            self.root.remove(self._analysis_spinner)
            self._build_body()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:128:21", type(exc).__name__, exc))
            self.root.remove(self._analysis_spinner)
            self.status.set_label(tf("widgets/django_middleware_celery_dialog.py:130:36", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _run_analysis(self, project_root: Path) -> dict:
        """Analyse complète (lecture seule) du projet — middleware, apps
        Celery, tâches, planification Beat. Pure I/O + parsing `ast`, aucun
        appel GTK : conçu pour tourner sur le thread d'arrière-plan lancé
        par __init__ (voir run_async ci-dessus)."""
        settings_path, middlewares = analyze_middleware(project_root)
        celery_apps = find_celery_apps(project_root)
        tasks = find_tasks(project_root)
        beat_entries = find_beat_schedule(project_root)
        return {
            "settings_path": settings_path, "middlewares": middlewares,
            "celery_apps": celery_apps, "tasks": tasks, "beat_entries": beat_entries,
        }

    def _apply_analysis(self, result: dict):
        """Affecte le résultat de _run_analysis() aux attributs d'instance —
        appelé uniquement depuis le thread GTK principal (on_done)."""
        self.settings_path = result["settings_path"]
        self.middlewares = result["middlewares"]
        self.celery_apps = result["celery_apps"]
        self.tasks = result["tasks"]
        self.beat_entries = result["beat_entries"]
        self._order_editable = bool(self.settings_path) and can_write_middleware_order(self.settings_path)

    def _build_body(self):
        """Construit le reste de l'interface (bannière, onglets Middleware/
        Celery) une fois l'analyse terminée — déjà sur le thread GTK
        principal (appelé depuis on_done)."""
        root = self.root
        self._refresh_status()

        self.banner = Adw.Banner(
            title=(t("widgets/django_middleware_celery_dialog.py:g:166:19") if self._order_editable
                   else t("widgets/django_middleware_celery_dialog.py:g:167:24")),
            revealed=True,
        )
        root.append(self.banner)

        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        root.append(notebook)

        notebook.append_page(self._build_middleware_page(),
                              tab_label_box("network-transmit-receive-symbolic", "Middleware (pipeline HTTP)"))
        notebook.append_page(self._build_celery_page(),
                              tab_label_box("system-run-symbolic", "Celery (pipeline asynchrone)"))

    def _refresh_status(self):
        self.status.set_label(
            tf("widgets/django_middleware_celery_dialog.py:g:184:12", len(self.middlewares), len(self.celery_apps), len(self.tasks), len(self.beat_entries))
            + ("" if self._order_editable else " — lecture seule")
        )

    # ── Onglet MIDDLEWARE ────────────────────────────────────────────────────
    def _build_middleware_page(self) -> Gtk.Widget:
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 12)
        scroll.set_child(box)

        if not self.middlewares:
            box.append(Gtk.Label(
                label=t("widgets/django_middleware_celery_dialog.py:198:23"),
                xalign=0, css_classes=["dim-label"]))
            return scroll

        box.append(Gtk.Label(
            label=tf("widgets/django_middleware_celery_dialog.py:204:20", self._rel(self.settings_path)),
            xalign=0, css_classes=["dim-label"]))
        box.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:205:36"), xalign=0, css_classes=["control-section-title"]))

        rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.append(rows_box)
        self._middleware_box = rows_box
        self._render_all_middleware_rows()

        box.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:212:36"), xalign=0, css_classes=["control-section-title"]))

        if self._order_editable:
            add_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            self._add_mw_entry = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/django_middleware_celery_dialog.py:216:75"))
            add_row.append(self._add_mw_entry)
            self._add_mw_skeleton_chk = Gtk.CheckButton(
                label=t("widgets/django_middleware_celery_dialog.py:219:23"), active=True)
            add_row.append(self._add_mw_skeleton_chk)
            btn_add = Gtk.Button( icon_name="list-add-symbolic")
            btn_add.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:222:38"))
            btn_add.connect("clicked", self._on_add_middleware)
            add_row.append(btn_add)
            box.append(add_row)

            save_btn = Gtk.Button( icon_name="document-save-symbolic")
            save_btn.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:228:39"))
            save_btn.set_sensitive(False)
            save_btn.connect("clicked", self._on_save_order)
            save_btn.set_halign(Gtk.Align.START)
            self._save_btn = save_btn
            box.append(save_btn)

        bound_width(box)
        return scroll

    def _on_add_middleware(self, _btn):
        path = self._add_mw_entry.get_text().strip()
        if not path or "." not in path:
            self.log(t("widgets/django_middleware_celery_dialog.py:r:240:21"))
            return
        if self._add_mw_skeleton_chk.get_active() and not path.startswith("django."):
            try:
                create_middleware_skeleton(self.project_root, path)
            except Exception as e:
                self.log(tf("widgets/django_middleware_celery_dialog.py:r:246:25", e))
                return
        schema = analyze_middleware_entry(self.project_root, path, len(self.middlewares))
        self.middlewares.append(schema)
        self._add_mw_entry.set_text("")
        self._order_dirty = True
        if self._save_btn:
            self._save_btn.set_sensitive(True)
        self._render_all_middleware_rows()

    def _on_remove_middleware(self, index: int):
        del self.middlewares[index]
        for k, mw in enumerate(self.middlewares):
            mw.order = k
        self._order_dirty = True
        if self._save_btn:
            self._save_btn.set_sensitive(True)
        self._render_all_middleware_rows()

    def _render_all_middleware_rows(self):
        child = self._middleware_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._middleware_box.remove(child)
            child = nxt
        for i, mw in enumerate(self.middlewares):
            self._middleware_box.append(bound_width(self._render_middleware_row(mw, i)))

    def _move_middleware(self, index: int, delta: int):
        j = index + delta
        if j < 0 or j >= len(self.middlewares):
            return
        self.middlewares[index], self.middlewares[j] = self.middlewares[j], self.middlewares[index]
        for k, mw in enumerate(self.middlewares):
            mw.order = k
        self._order_dirty = True
        if self._save_btn:
            self._save_btn.set_sensitive(True)
        self._render_all_middleware_rows()

    def _on_save_order(self, _btn):
        try:
            write_middleware_list(self.settings_path, [mw.dotted_path for mw in self.middlewares])
        except Exception as e:
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:290:21", e))
            return
        self._order_dirty = False
        self._save_btn.set_sensitive(False)
        self.log(tf("widgets/django_middleware_celery_dialog.py:r:294:17", self._rel(self.settings_path)))

    def _render_middleware_row(self, mw: MiddlewareSchema, index: int) -> Gtk.Widget:
        # §uniformisation (17/09/2026) : même patron que
        # LogicEditorLevel._row_for via .nocode.node_row.build_node_row
        # (icône + cadre "logic-node-box" + ▲▼🗑) au lieu du Frame +
        # colonne de boutons verticale maison — mêmes règles de
        # sensibilité (▲ désactivé en tête de liste, ▼ en fin), et
        # movers/suppression toujours absents ensemble quand l'ordre
        # n'est pas éditable (comportement inchangé).
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        set_margins(inner, 4)

        header = Gtk.Label(
            label=f"{mw.order + 1}. {mw.dotted_path}  [{mw.kind}]",
            xalign=0)
        inner.append(header)

        if mw.kind == "class":
            if mw.hooks:
                inner.append(Gtk.Label(label=tf("widgets/django_middleware_celery_dialog.py:316:47", ', '.join(mw.hooks)), xalign=0, css_classes=["dim-label"]))
                if mw.source_file:
                    hooks_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                    for hook_label in mw.hooks:
                        btn_hook = Gtk.Button(icon_name="applications-development-symbolic", css_classes=["flat"])
                        btn_hook.set_tooltip_text(
                            tf("widgets/django_middleware_celery_dialog.py:g:322:28", mw.name, hook_label.split(' (')[0]))
                        btn_hook.connect("clicked", lambda *_, m=mw, h=hook_label: self._open_middleware_hook_logic(m, h))
                        hooks_row.append(btn_hook)
                    inner.append(hooks_row)
            if mw.is_async:
                inner.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:327:46"), xalign=0, css_classes=["dim-label"]))
            if mw.request_accesses:
                inner.append(Gtk.Label(label=tf("widgets/django_middleware_celery_dialog.py:330:47", ', '.join(mw.request_accesses)), xalign=0, css_classes=["dim-label"]))
            if mw.response_modifications:
                inner.append(Gtk.Label(label=tf("widgets/django_middleware_celery_dialog.py:332:47", ', '.join(mw.response_modifications)), xalign=0, css_classes=["dim-label"]))
            if mw.calls:
                inner.append(Gtk.Label(label=tf("widgets/django_middleware_celery_dialog.py:334:47", ', '.join(mw.calls)), xalign=0, css_classes=["dim-label"]))
            if mw.conditions or mw.loops or mw.tries:
                inner.append(Gtk.Label(
                    label=tf("widgets/django_middleware_celery_dialog.py:337:28", mw.conditions, mw.loops, mw.tries),
                    xalign=0, css_classes=["dim-label"]))
            if mw.source_file:
                inner.append(Gtk.Label(
                    label=tf("widgets/django_middleware_celery_dialog.py:341:28", self._rel(mw.source_file), mw.line_start, mw.line_end),
                    xalign=0, css_classes=["dim-label"]))
                btn_explain = Gtk.Button(icon_name="help-about-symbolic", css_classes=["flat"])
                btn_explain.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:343:46"))
                btn_explain.set_halign(Gtk.Align.START)
                btn_explain.connect("clicked", lambda *_, m=mw: open_explain_dialog(
                    self, m.name, "middleware",
                    read_code_slice(m.source_file, m.line_start, m.line_end),
                    self.ai_engine, log=self.log))
                inner.append(btn_explain)
        elif mw.kind == "builtin":
            inner.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:351:42"), xalign=0, css_classes=["dim-label"]))
        elif mw.kind == "third_party":
            inner.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:353:42"), xalign=0, css_classes=["dim-label"]))
        elif mw.kind == "unresolved":
            inner.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:355:42"), xalign=0, css_classes=["dim-label"]))

        if self._order_editable:
            return build_node_row(
                _KIND_ICON.get(mw.kind, "▪"), inner,
                on_move_up=(lambda i=index: self._move_middleware(i, -1)) if index > 0 else None,
                on_move_down=(lambda i=index: self._move_middleware(i, 1)) if index < len(self.middlewares) - 1 else None,
                on_delete=lambda i=index: self._on_remove_middleware(i),
                delete_tooltip="Retirer ce middleware")
        return build_node_row(_KIND_ICON.get(mw.kind, "▪"), inner)

    # ── Onglet CELERY ────────────────────────────────────────────────────────
    def _build_celery_page(self) -> Gtk.Widget:
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 12)
        scroll.set_child(box)

        box.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:374:36"), xalign=0, css_classes=["control-section-title"]))
        if not self.celery_apps:
            box.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:376:40"), xalign=0, css_classes=["dim-label"]))
        for app in self.celery_apps:
            lines = [f"{app.variable_name} = Celery({app.app_name_arg})"]
            if app.broker:
                lines.append(tf("carte.broker", app.broker))
            if app.backend:
                lines.append(tf("carte.backend", app.backend))
            if app.other_conf:
                lines.append(tf("carte.autres", ', '.join(f'{k}={v}' for k, v in app.other_conf.items())))
            lines.append(f"  {self._rel(app.source_file)} (ligne {app.line_start})")
            box.append(self._text_frame("\n".join(lines)))

        self._tasks_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.append(Gtk.Label(label=tf("widgets/django_middleware_celery_dialog.py:390:37"), xalign=0, css_classes=["control-section-title"]))
        box.append(self._tasks_box)
        self._render_tasks()

        add_task_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self._task_name_entry = Gtk.Entry(placeholder_text="nom_de_la_tache")
        self._task_owner_entry = Gtk.Entry(placeholder_text=t("widgets/django_middleware_celery_dialog.py:395:61"))
        self._task_owner_entry.set_hexpand(True)
        btn_add_task = Gtk.Button( icon_name="list-add-symbolic")
        btn_add_task.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:398:39"))
        btn_add_task.connect("clicked", self._on_add_task)
        add_task_row.append(self._task_name_entry)
        add_task_row.append(self._task_owner_entry)
        add_task_row.append(btn_add_task)
        box.append(add_task_row)
        if self.celery_apps:
            files = sorted({str(self._rel(t.source_file)) for t in self.tasks} |
                            {str(self._rel(f)) for f in find_celery_candidate_files(self.project_root)})
        else:
            files = sorted({str(self._rel(f)) for f in find_celery_candidate_files(self.project_root)})
        self._task_file_dd = Gtk.DropDown.new_from_strings(files or ["tasks.py"])
        box.append(Gtk.Box(spacing=6, orientation=Gtk.Orientation.HORIZONTAL))
        file_row = Gtk.Box(spacing=6)
        file_row.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:412:41"), xalign=0))
        file_row.append(self._task_file_dd)
        box.append(file_row)
        self._task_files = files or ["tasks.py"]

        self._beat_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        box.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:418:36"), xalign=0, css_classes=["control-section-title"]))
        box.append(self._beat_box)
        self._render_beat()

        add_beat_row = Gtk.Button( icon_name="list-add-symbolic")
        add_beat_row.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:423:39"))
        add_beat_row.set_halign(Gtk.Align.START)
        add_beat_row.connect("clicked", lambda *_: self._on_add_beat_entry())
        box.append(add_beat_row)

        save_beat_btn = Gtk.Button( icon_name="document-save-symbolic")
        save_beat_btn.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:429:40"))
        save_beat_btn.set_halign(Gtk.Align.START)
        save_beat_btn.connect("clicked", self._on_save_beat)
        box.append(save_beat_btn)

        bound_width(box)
        return scroll

    # ── Tâches : ajout / suppression ────────────────────────────────────────
    def _render_tasks(self):
        child = self._tasks_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._tasks_box.remove(child)
            child = nxt
        if not self.tasks:
            self._tasks_box.append(Gtk.Label(
                label=t("widgets/django_middleware_celery_dialog.py:446:23"),
                xalign=0, css_classes=["dim-label"]))
        for task in self.tasks:
            self._tasks_box.append(bound_width(self._render_task_row(task)))

    def _render_task_row(self, task: TaskSchema) -> Gtk.Widget:
        # §uniformisation (17/09/2026) : même cadre "logic-node-box" que
        # les lignes de middleware ci-dessus — icône ⚡ à gauche (comme
        # dans logic_editor_widget._KIND_ICON), 🗑 dans les contrôles de
        # build_node_row, le reste (Expliquer/Utiliser/Logique) reste
        # dans le contenu, ce ne sont pas des contrôles de liste au sens
        # ▲▼🗑 mais des actions propres à ce type de nœud.
        lines = [f"{task.name}  @{task.decorator}" + ("  (async def)" if task.is_async_def else "")]
        if task.options:
            lines.append(f"  OPTIONS  {', '.join(f'{k}={v}' for k, v in task.options.items())}")
        if task.calls_other_tasks:
            lines.append(tf("carte.appelle_c", ', '.join(task.calls_other_tasks)))
        if task.uses_retry:
            lines.append(t("widgets/django_middleware_celery_dialog.py:v:462:25"))
        if task.conditions or task.loops or task.tries:
            lines.append(tf("carte.logique_courte", task.conditions, task.loops, task.tries))
        lines.append(tf("carte.lignes", self._rel(task.source_file), task.line_start, task.line_end))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        frame = self._text_frame("\n".join(lines))
        outer.append(frame)
        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        btn_explain = Gtk.Button(icon_name="help-about-symbolic", css_classes=["flat"])
        btn_explain.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:474:38"))
        btn_explain.connect("clicked", lambda _b, t=task: open_explain_dialog(
            self, t.name, "celery_task",
            read_code_slice(t.source_file, t.line_start, t.line_end),
            self.ai_engine, log=self.log))
        btn_row.append(btn_explain)
        btn_use = Gtk.Button(icon_name="view-grid-symbolic", css_classes=["flat"])
        btn_use.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:481:34"))
        btn_use.connect("clicked", lambda _b, t=task: use_and_copy(
            self, f"{t.name}.delay", [(p, "") for p in t.parameters], self.log,
            source_file=t.source_file))
        btn_row.append(btn_use)
        btn_logic = Gtk.Button(icon_name="applications-development-symbolic", css_classes=["flat"])
        btn_logic.set_tooltip_text(
            t("widgets/django_middleware_celery_dialog.py:g:489:12"))
        btn_logic.connect("clicked", lambda _b, t=task: self._open_task_logic(t))
        btn_row.append(btn_logic)
        outer.append(btn_row)
        return build_node_row("⚡", outer, on_delete=lambda t=task: self._on_remove_task(t),
                               delete_tooltip=t("widgets/django_middleware_celery_dialog.py:r:491:46"))

    def _on_add_task(self, _btn):
        name = self._task_name_entry.get_text().strip()
        owner_raw = self._task_owner_entry.get_text().strip()
        if not name or not name.isidentifier():
            self.log(t("widgets/django_middleware_celery_dialog.py:r:497:21"))
            return
        idx = self._task_file_dd.get_selected()
        rel_path = self._task_files[idx] if 0 <= idx < len(self._task_files) else self._task_files[0]
        target_file = self.project_root / rel_path
        # owner_raw peut être le nom de variable Celery (ex. "app") — sinon shared_task
        owner = owner_raw if owner_raw else ""

        # Écriture du squelette PUIS find_tasks() (reparcourt tout le projet) :
        # exécutés sur un thread d'arrière-plan (async_utils.run_async).
        def _work():
            append_task_skeleton(target_file, name, owner=owner)
            return find_tasks(self.project_root)

        def _on_done(tasks):
            self.tasks = tasks
            self._task_name_entry.set_text("")
            self._render_tasks()
            self._refresh_status()
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:516:21", name, rel_path))

        def _on_error(exc):
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:519:21", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_remove_task(self, task: TaskSchema):
        # Suppression PUIS find_tasks() (reparcourt tout le projet) : sur un
        # thread d'arrière-plan (async_utils.run_async).
        def _work():
            remove_task(task)
            return find_tasks(self.project_root)

        def _on_done(tasks):
            self.tasks = tasks
            self._render_tasks()
            self._refresh_status()
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:534:21", task.name))

        def _on_error(exc):
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:537:21", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ── Celery Beat : ajout / édition / suppression ─────────────────────────
    def _render_beat(self):
        child = self._beat_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._beat_box.remove(child)
            child = nxt
        if not self.beat_entries:
            self._beat_box.append(Gtk.Label(
                label=t("widgets/django_middleware_celery_dialog.py:552:23"),
                xalign=0, css_classes=["dim-label"]))
        self._beat_widgets: list[dict] = getattr(self, "_beat_widgets", [])
        self._beat_widgets = []
        for entry in self.beat_entries:
            self._beat_box.append(bound_width(self._render_beat_row(entry)))

    def _render_beat_row(self, entry: BeatScheduleEntry) -> Gtk.Widget:
        # §uniformisation (17/09/2026) : Frame + colonne maison remplacés
        # par build_node_row (icône ⏰, contenu formulaire inchangé, 🗑
        # dans les contrôles standard).
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)

        row1 = Gtk.Box(spacing=6)
        key_e = Gtk.Entry(text=entry.key, placeholder_text=t("widgets/django_middleware_celery_dialog.py:566:60"))
        task_e = Gtk.Entry(text=entry.task, placeholder_text=t('widgets/django_middleware_celery_dialog.py:567:62'), hexpand=True)
        row1.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:568:37")))
        row1.append(key_e)
        row1.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:570:37")))
        row1.append(task_e)
        inner.append(row1)

        row2 = Gtk.Box(spacing=6)
        sched_e = Gtk.Entry(text=entry.schedule, placeholder_text=t("widgets/django_middleware_celery_dialog.py:575:67"), hexpand=True)
        args_e = Gtk.Entry(text=entry.args, placeholder_text=t("widgets/django_middleware_celery_dialog.py:576:62"))
        kwargs_e = Gtk.Entry(text=entry.kwargs, placeholder_text=t("widgets/django_middleware_celery_dialog.py:577:66"))
        row2.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:578:37")))
        row2.append(sched_e)
        row2.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:580:37")))
        row2.append(args_e)
        row2.append(Gtk.Label(label=t("widgets/django_middleware_celery_dialog.py:582:37")))
        row2.append(kwargs_e)
        inner.append(row2)

        w = {"entry": entry, "key": key_e, "task": task_e, "schedule": sched_e, "args": args_e, "kwargs": kwargs_e}
        self._beat_widgets.append(w)

        def _remove():
            self.beat_entries.remove(entry)
            self._beat_widgets.remove(w)
            self._render_beat()

        return build_node_row("⏰", inner, on_delete=_remove, delete_tooltip=t("widgets/django_middleware_celery_dialog.py:r:592:78"))

    def _on_add_beat_entry(self):
        new_entry = BeatScheduleEntry(key="nouvelle-planification", task='""', schedule="3600.0")
        self.beat_entries.append(new_entry)
        self._render_beat()

    def _on_save_beat(self, _btn):
        # Relit les widgets vers les entrées avant écriture.
        updated: list[BeatScheduleEntry] = []
        for w in self._beat_widgets:
            k = w["key"].get_text().strip()
            if not k:
                continue
            updated.append(BeatScheduleEntry(
                key=k,
                task=w["task"].get_text().strip(),
                schedule=w["schedule"].get_text().strip(),
                args=w["args"].get_text().strip(),
                kwargs=w["kwargs"].get_text().strip(),
            ))
        # Cible : le fichier où le dict a déjà été trouvé, sinon settings.py.
        target = self.beat_entries[0].source_file if self.beat_entries and self.beat_entries[0].source_file else self.settings_path
        if target is None:
            self.log(t("widgets/django_middleware_celery_dialog.py:r:616:21"))
            return

        # Écriture du dict CELERY_BEAT_SCHEDULE PUIS find_beat_schedule()
        # (reparcourt le projet) : sur un thread d'arrière-plan
        # (async_utils.run_async).
        def _work():
            write_beat_schedule(target, updated)
            return find_beat_schedule(self.project_root)

        def _on_done(beat_entries):
            self.beat_entries = beat_entries
            self._render_beat()
            self._refresh_status()
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:630:21", self._rel(target)))

        def _on_error(exc):
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:633:21", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ── Logique (corps existant) : hooks de middleware + tâches Celery ──────
    # Point d'entrée générique, réutilisé par les deux (§4 : un seul
    # fenêtrage GTK pour l'éditeur de logique dans ce dialogue, même
    # LogicEditorWidget que les autres constructeurs — voir docstring de
    # module). `save_fn` fait l'écriture réelle (rewrite_method_body pour
    # un hook, rewrite_function_body pour une tâche) ; `on_saved` rafraîchit
    # l'affichage de la ligne concernée après coup.

    def _open_logic_dialog(self, *, title: str, nodes: list, source_file: Path,
                            save_fn, on_saved=None) -> None:
        dlg = Gtk.Window()
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_middleware_celery_dialog.py:659:18"),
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
                save_fn(editor.get_nodes())
            except Exception as exc:
                status_lbl.set_label(tf("widgets/django_middleware_celery_dialog.py:682:39", type(exc).__name__, exc))
                return
            rel = self._rel(source_file)
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:681:21", rel))
            if editor.pending_imports:
                try:
                    added = ensure_imports_in_file(source_file, editor.pending_imports)
                except Exception as exc:
                    self.log(tf("widgets/django_middleware_celery_dialog.py:r:686:29", type(exc).__name__, exc, ', '.join(editor.pending_imports)))
                else:
                    if added:
                        self.log(tf("widgets/django_middleware_celery_dialog.py:r:690:33", rel, ', '.join(added)))
                    editor.pending_imports.clear()
            if on_saved:
                on_saved()
            dlg.close()

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:702:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_middleware_celery_dialog.py:705:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _open_middleware_hook_logic(self, mw: MiddlewareSchema, hook_label: str) -> None:
        """Édite le corps RÉEL d'un hook existant d'un middleware CLASSE
        (__call__, process_request, process_response, une méthode CUSTOM
        listée dans mw.hooks...) — hors périmètre jusqu'ici (voir docstring
        de module). `hook_label` peut porter le suffixe d'affichage
        « (CUSTOM) » ajouté par l'analyseur ; on ne garde que le vrai nom
        de méthode pour la lecture/écriture."""
        method_name = hook_label.split(" (")[0]
        try:
            nodes = get_method_body_nodes(mw, method_name)
        except Exception as exc:
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:723:21", mw.name, method_name, exc))
            return

        def _save(new_nodes):
            rewrite_method_body(mw, method_name, new_nodes)

        def _refresh():
            updated = analyze_middleware_entry(self.project_root, mw.dotted_path, mw.order)
            if 0 <= mw.order < len(self.middlewares):
                self.middlewares[mw.order] = updated
            self._render_all_middleware_rows()

        self._open_logic_dialog(
            title=tf("widgets/django_middleware_celery_dialog.py:740:20", mw.name, method_name),
            nodes=nodes, source_file=mw.source_file, save_fn=_save, on_saved=_refresh)

    def _open_task_logic(self, task: TaskSchema) -> None:
        """Édite le corps RÉEL d'une tâche Celery existante (au-delà du
        squelette @shared_task/@app.task généré par append_task_skeleton)
        — hors périmètre jusqu'ici (voir docstring de module). Une tâche
        est une fonction top-level : réutilise TEL QUEL
        logic_module_analyzer.get_function_body_nodes/rewrite_function_body
        (même localisateur name/class_name que pour un module de logique
        classique), via un FunctionSchema minimal construit depuis
        TaskSchema — jamais une seconde implémentation de ce localisateur."""
        fn = FunctionSchema(
            name=task.name, source_file=task.source_file,
            line_start=task.line_start, line_end=task.line_end, class_name=None,
        )
        try:
            nodes = get_function_body_nodes(fn)
        except Exception as exc:
            self.log(tf("widgets/django_middleware_celery_dialog.py:r:755:21", task.name, exc))
            return

        def _save(new_nodes):
            rewrite_function_body(fn, new_nodes)

        def _refresh():
            self.tasks = find_tasks(self.project_root)
            self._render_tasks()
            self._refresh_status()

        self._open_logic_dialog(
            title=tf("widgets/django_middleware_celery_dialog.py:771:20", task.name),
            nodes=nodes, source_file=task.source_file, save_fn=_save, on_saved=_refresh)

    # ── Aides ────────────────────────────────────────────────────────────────
    def _text_frame(self, text: str) -> Gtk.Widget:
        tv = Gtk.TextView(editable=False, monospace=True, cursor_visible=False, wrap_mode=Gtk.WrapMode.WORD)
        tv.get_buffer().set_text(text)
        frame = Gtk.Frame(); frame.set_child(tv)
        return frame

    def _rel(self, path: Path) -> str:
        if not path:
            return "?"
        try:
            return str(path.relative_to(self.project_root))
        except Exception:
            return str(path)
