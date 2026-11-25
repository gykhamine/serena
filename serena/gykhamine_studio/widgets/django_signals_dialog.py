"""Constructeur visuel des signaux Django — Serena
================================================================================
Même patron que DjangoAdminBuilderDialog / DjangoViewsBuilderDialog : analyse
en lecture seule des récepteurs déjà présents (django_signals_analyzer.py),
plus création no-code d'un nouveau récepteur (@receiver squelette, câblage
automatique dans AppConfig.ready()). L'édition du CORPS d'un récepteur
existant (style @receiver) se fait via un éditeur de logique imbriquée
(LogicEditorWidget, IR partagé logic_ir.py) — un récepteur étant une
simple fonction top-level, on réutilise TEL QUEL le localisateur générique
logic_module_analyzer.FunctionSchema/get_function_body_nodes/
rewrite_function_body (même chemin que pour une tâche Celery, voir
django_middleware_celery_dialog._open_task_logic) : aucun second
localisateur, aucun second moteur de compréhension du code — seule
l'interaction change (formulaire plutôt que texte).

NOTE i18n : ce fichier est nouveau (labels en anglais, langue par défaut de
l'app — voir les autres notes du projet sur la conversion progressive vers
t()/i18n_extract.py) ; il pourra être passé dans le même pipeline i18n que
le reste des dialogues secondaires lors d'une prochaine itération.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..async_utils import run_async, StaleGuard
from ..config import global_log, set_margins, enable_window_controls
from .nocode import builder_layout
from .django_project_utils import find_local_apps
from .django_signals_analyzer import (
    BUILTIN_SIGNALS, find_signals_files, analyze_signals_file,
    get_receiver_source, is_signals_imported_in_ready,
    ensure_signals_imported_in_ready, create_signal_receiver,
    ReceiverSchema,
)
from .logic_module_analyzer import FunctionSchema, get_function_body_nodes, rewrite_function_body
from .logic_editor_widget import LogicEditorWidget
from .universal_builder_dialog import open_dependency_picker
from ..graph_compiler import ensure_imports_in_file

_STYLE_LABEL = {"decorator": "@receiver", "connect_call": ".connect()"}


class DjangoSignalsBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des signaux Django : un récepteur par
    fonction décorée @receiver (ou détectée via .connect() explicite, en
    lecture seule), avec création no-code de nouveaux récepteurs."""

    def __init__(self, parent, project_root: Path | None, log_callback=None,
                 on_open_in_editor=None, ai_engine=None):
        super().__init__()
        self.set_default_size(1040, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "🔔 Signals Builder")

        self.log = log_callback or global_log
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        self.ai_engine = ai_engine
        # Peuplés par le scan asynchrone (_refresh_all) — vides tant qu'il
        # n'a pas terminé, pour que "New receiver" reste sans effet plutôt
        # que de lever une AttributeError si cliqué trop tôt.
        self.apps: list[dict] = []
        self._by_app: dict[str, dict] = {}

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        self.status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self.status, 10)
        root.append(self.status)

        if not project_root:
            self.status.set_label(t("widgets/django_signals_dialog.py:78:35"))
            return

        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        set_margins(header_row, 10)
        btn_new = Gtk.Button( icon_name="list-add-symbolic")
        btn_new.set_tooltip_text(t("widgets/django_signals_dialog.py:84:34"))
        btn_new.add_css_class("suggested-action")
        btn_new.connect("clicked", lambda *_: self._open_new_receiver_form())
        header_row.append(btn_new)
        root.append(header_row)

        banner = Adw.Banner(
            title=t("widgets/django_signals_dialog.py:92:18"),
            revealed=True,
        )
        root.append(banner)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        from .responsive import adaptive_paned; adaptive_paned(paned)  # empilé en portrait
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

        self.status.set_label(t("widgets/django_signals_dialog.py:120:31"))
        self._refresh_all()
        self._show_placeholder("⟵ Select a receiver to see its details.")

    # ── Analyse (par app) ─────────────────────────────────────────────────
    def _refresh_all(self):
        """Scan (recherche des apps + fichiers signals.py/handlers.py, lecture
        et parsing AST de chacun) — coûteux sur un gros projet Django : lancé
        sur un thread d'arrière-plan (async_utils.run_async), jamais sur le
        thread GTK. StaleGuard : un rescan plus récent (nouveau récepteur
        créé, câblage ready(), fermeture du dialogue) invalide celui encore
        en vol."""
        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._scan_guard = guard
        root_path = self.project_root

        def _work():
            apps = find_local_apps(root_path)
            by_app: dict[str, dict] = {}
            n_receivers = 0
            for app in apps:
                app_path: Path = app["path"]
                receivers: list[ReceiverSchema] = []
                for f in find_signals_files(app_path):
                    receivers.extend(analyze_signals_file(f, app_name=app["name"]))
                if not receivers:
                    continue
                wired = is_signals_imported_in_ready(app_path)
                by_app[app["name"]] = {"path": app_path, "receivers": receivers, "wired": wired}
                n_receivers += len(receivers)
            return apps, by_app, n_receivers

        def _on_done(result):
            if guard.stale or self.project_root != root_path:
                return
            apps, by_app, n_receivers = result
            self.apps = apps
            self._by_app = by_app

            self.status.set_label(
                f"🔔 {n_receivers} receiver(s) detected in {len(self._by_app)} app(s) "
                f"— read-only analysis, creation via \"New receiver\"."
            )

            child = self._left_box.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                self._left_box.remove(child)
                child = nxt

            if not self._by_app:
                self._left_box.append(Gtk.Label(
                    label=t("widgets/django_signals_dialog.py:175:27"),
                    xalign=0, wrap=True, css_classes=["dim-label"]))

            for app_name in sorted(self._by_app):
                data = self._by_app[app_name]
                title = f"📦 {app_name}"
                if not data["wired"]:
                    title += "  ⚠️ not imported in ready()"
                self._left_box.append(Gtk.Label(label=title, xalign=0, css_classes=["control-section-title"]))
                _blk = builder_layout.group_block(self._left_box)
                for rec in data["receivers"]:
                    btn = Gtk.Button()
                    btn.set_has_frame(False)
                    style_tag = _STYLE_LABEL.get(rec.style, rec.style)
                    label_txt = f"{style_tag}  {rec.signal_expr} -> {rec.name}"
                    if rec.sender_expr:
                        label_txt += f"  (sender={rec.sender_expr})"
                    inner = Gtk.Label(label=label_txt, xalign=0)
                    inner.set_ellipsize(3)
                    btn.set_child(inner)
                    btn.connect("clicked", self._on_select_receiver, app_name, rec)
                    builder_layout.style_item_button(btn); _blk.append(btn)

        def _on_error(exc):
            if guard.stale:
                return
            self.status.set_label(tf("widgets/django_signals_dialog.py:202:36", type(exc).__name__, exc))
            self.log(f"❌ Error scanning Django signals: {exc}")

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _show_placeholder(self, text: str):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt
        self._detail_box.append(Gtk.Label(label=text, xalign=0, css_classes=["dim-label"]))

    # ── Détail d'un récepteur ─────────────────────────────────────────────
    def _on_select_receiver(self, _btn, app_name: str, rec: ReceiverSchema):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        box = self._detail_box
        box.append(Gtk.Label(label=f"🔔 {rec.name}", xalign=0, css_classes=["title-2"]))

        grid = Gtk.Grid(row_spacing=6, column_spacing=10)
        r = 0
        for label, value in (
            ("Signal", rec.signal_expr),
            ("dispatch_uid", rec.dispatch_uid or "—"),
            ("Style", _STYLE_LABEL.get(rec.style, rec.style)),
            ("App", app_name),
            ("File", str(rec.source_file.relative_to(self.project_root))
                if self.project_root and rec.source_file else str(rec.source_file)),
        ):
            grid.attach(Gtk.Label(label=label, xalign=0, css_classes=["dim-label"]), 0, r, 1, 1)
            grid.attach(Gtk.Label(label=str(value), xalign=0, wrap=True), 1, r, 1, 1)
            r += 1
        box.append(grid)

        # ── Sender (§ « gérer le concept Signal à 100% ») — jusqu'ici un
        # simple texte, sans aucun moyen d'ouvrir le modèle concerné. Le
        # dernier segment pointillé de l'expression EST le nom du modèle
        # dans l'immense majorité des cas (Name simple "Order" ou attribut
        # "myapp.models.Order") ; open_and_select_model reste sans effet
        # si aucun modèle de ce nom n'existe (jamais d'erreur bloquante).
        sender_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        sender_row.append(Gtk.Label(label=t("widgets/django_signals_dialog.py:247:43"), xalign=0, css_classes=["dim-label"]))
        sender_row.append(Gtk.Label(label=rec.sender_expr or "—", xalign=0, wrap=True))
        if rec.sender_expr:
            candidate = rec.sender_expr.strip("'\" ").rsplit(".", 1)[-1]
            if candidate.isidentifier():
                btn_sender = Gtk.Button(icon_name="insert-link-symbolic")
                btn_sender.set_tooltip_text(tf("widgets/django_signals_dialog.py:254:46", candidate))
                btn_sender.connect(
                    "clicked",
                    lambda *_, n=candidate, a=app_name: self._open_sender_model(n, a))
                sender_row.append(btn_sender)
        box.append(sender_row)

        data = self._by_app.get(app_name, {})
        if not data.get("wired", True):
            warn = Gtk.Label(
                xalign=0, wrap=True, css_classes=["dim-label"],
                label=t("widgets/django_signals_dialog.py:265:22"),
            )
            box.append(warn)
            btn_wire = Gtk.Button( icon_name="emblem-system-symbolic")
            btn_wire.set_tooltip_text(t("widgets/django_signals_dialog.py:269:39"))
            btn_wire.connect("clicked", lambda b: self._on_wire_ready(app_name, rec, b))
            btn_wire.set_halign(Gtk.Align.START)
            box.append(btn_wire)

        if rec.style == "decorator":
            src = get_receiver_source(rec)
            if src:
                view = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.NONE)
                view.get_buffer().set_text(src)
                frame = Gtk.Frame(child=view)
                box.append(frame)
            btn_logic = Gtk.Button( icon_name="applications-development-symbolic")
            btn_logic.set_tooltip_text(t("widgets/django_signals_dialog.py:282:40"))
            btn_logic.add_css_class("suggested-action")
            btn_logic.set_halign(Gtk.Align.START)
            btn_logic.connect("clicked", lambda *_: self._open_receiver_logic_editor(rec))
            box.append(btn_logic)

        if self.on_open_in_editor and rec.source_file:
            btn_open = Gtk.Button( icon_name="text-editor-symbolic")
            btn_open.set_tooltip_text(t("widgets/django_signals_dialog.py:290:39"))
            btn_open.set_halign(Gtk.Align.START)
            btn_open.connect("clicked", lambda *_: self.on_open_in_editor(rec.source_file))
            box.append(btn_open)
        elif rec.style == "connect_call":
            box.append(Gtk.Label(
                xalign=0, wrap=True, css_classes=["dim-label"],
                label=t("widgets/django_signals_dialog.py:298:22"),
            ))

    def _open_sender_model(self, model_name: str, app_hint: str | None = None):
        from .django_models_dialog import open_and_select_model
        open_and_select_model(self.get_root(), self.project_root, self.log, model_name, app_hint)

    def _open_receiver_logic_editor(self, rec: ReceiverSchema):
        """Éditeur de logique imbriquée sur le CORPS RÉEL du récepteur — un
        récepteur est une fonction top-level : réutilise TEL QUEL
        logic_module_analyzer.get_function_body_nodes/rewrite_function_body
        (même localisateur name/class_name que pour une tâche Celery), via
        un FunctionSchema minimal construit depuis ReceiverSchema — jamais
        une seconde implémentation de ce localisateur."""
        fn = FunctionSchema(
            name=rec.name, source_file=rec.source_file,
            line_start=rec.lineno, line_end=rec.end_lineno, class_name=None,
        )

        # Lecture disque + ast.parse du fichier source — lancé en
        # arrière-plan (async_utils.run_async) pour ne pas geler l'interface
        # avant même l'ouverture de l'éditeur de logique.
        def _work():
            return get_function_body_nodes(fn)

        def _on_done(nodes):
            self._build_receiver_logic_dialog(fn, rec, nodes)

        def _on_error(exc):
            self.log(f"❌ Cannot open {rec.name}: {exc}")

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _build_receiver_logic_dialog(self, fn: FunctionSchema, rec: ReceiverSchema, nodes: list):
        """Construit la fenêtre d'édition de logique une fois `nodes` chargés
        (voir _open_receiver_logic_editor) — séparé pour garder le
        chargement disque hors du thread GTK."""
        dlg = Gtk.Window()
        title = tf("widgets/django_signals_dialog.py:337:18", rec.name)
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/django_signals_dialog.py:346:18"),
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
            node_list = editor.get_nodes()
            pending_imports = list(editor.pending_imports)
            rel = rec.source_file.relative_to(self.project_root) if self.project_root else rec.source_file

            # Réécriture du fichier (backup .bak + re-parse AST) puis, le
            # cas échéant, ajout des imports en attente — les deux touchent
            # le disque, lancés en arrière-plan (async_utils.run_async).
            btn_save.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_signals_dialog.py:373:34"))

            def _work():
                rewrite_function_body(fn, node_list)
                added = None
                import_error = None
                if pending_imports:
                    try:
                        added = ensure_imports_in_file(rec.source_file, pending_imports)
                    except Exception as exc:
                        import_error = exc
                return added, import_error

            def _on_done(result):
                added, import_error = result
                self.log(f"🧬 Logic of {rec.name} updated in {rel} (backup .bak created).")
                if pending_imports:
                    if import_error is not None:
                        self.log(f"⚠️ Imports not written ({type(import_error).__name__} — "
                                  f"{import_error}): {', '.join(pending_imports)} — add manually.")
                    elif added:
                        self.log(f"➕ Import(s) added to {rel}: {', '.join(added)}.")
                self._refresh_all()
                dlg.close()

            def _on_error(exc):
                btn_save.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_signals_dialog.py:401:39", type(exc).__name__, exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_signals_dialog.py:407:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/django_signals_dialog.py:410:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _on_wire_ready(self, app_name: str, rec: ReceiverSchema, btn: Gtk.Button | None = None):
        data = self._by_app.get(app_name)
        if not data:
            return
        app_path = data["path"]
        signals_module = rec.source_file.stem if rec.source_file else "signals"
        if rec.source_file:
            try:  # fichier dans un sous-dossier (package signals/) : `from . import signals`, pas `_part_001`
                _rel = rec.source_file.relative_to(app_path)
                if len(_rel.parts) > 1:
                    signals_module = _rel.parts[0]
            except ValueError:
                signaler_erreur()

        # Écriture disque (patch de AppConfig.ready()) en arrière-plan
        # (async_utils.run_async).
        if btn is not None:
            btn.set_sensitive(False)

        def _work():
            ensure_signals_imported_in_ready(app_path, signals_module)

        def _on_done(_result):
            self.log(f"🔧 {app_name}: `from . import {signals_module}` added to AppConfig.ready().")
            self._refresh_all()

        def _on_error(exc):
            if btn is not None:
                btn.set_sensitive(True)
            self.log(f"❌ Error: {type(exc).__name__} — {exc}")

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ── Création d'un nouveau récepteur ───────────────────────────────────
    def _open_new_receiver_form(self):
        if not self.apps:
            self.log("⚠️ No app detected to create a receiver.")
            return

        dlg = Gtk.Window()
        dlg.set_title(t("widgets/django_signals_dialog.py:453:23"))
        dlg.set_default_size(480, 420)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, "➕ New signal receiver")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=8, column_spacing=10)
        outer.append(grid)
        r = 0

        app_names = [a["name"] for a in self.apps]
        app_dd = Gtk.DropDown.new_from_strings(app_names)
        grid.attach(Gtk.Label(label=t("widgets/django_signals_dialog.py:468:37"), xalign=0), 0, r, 1, 1)
        grid.attach(app_dd, 1, r, 1, 1); r += 1

        builtin_names = sorted(BUILTIN_SIGNALS.keys()) + ["Custom import path…"]
        signal_dd = Gtk.DropDown.new_from_strings(builtin_names)
        grid.attach(Gtk.Label(label=t("widgets/django_signals_dialog.py:473:37"), xalign=0), 0, r, 1, 1)
        grid.attach(signal_dd, 1, r, 1, 1); r += 1

        custom_signal_entry = Gtk.Entry(
            placeholder_text=t("widgets/django_signals_dialog.py:477:30"), hexpand=True, sensitive=False)
        grid.attach(Gtk.Label(label=t("widgets/django_signals_dialog.py:478:37"), xalign=0), 0, r, 1, 1)
        grid.attach(custom_signal_entry, 1, r, 1, 1); r += 1

        def _on_signal_changed(*_):
            is_custom = signal_dd.get_selected() == len(builtin_names) - 1
            custom_signal_entry.set_sensitive(is_custom)
        signal_dd.connect("notify::selected", _on_signal_changed)

        sender_entry = Gtk.Entry(placeholder_text=t("widgets/django_signals_dialog.py:486:51"), hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_signals_dialog.py:487:37"), xalign=0), 0, r, 1, 1)
        grid.attach(sender_entry, 1, r, 1, 1); r += 1

        func_entry = Gtk.Entry(placeholder_text="my_receiver_function", hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_signals_dialog.py:491:37"), xalign=0), 0, r, 1, 1)
        grid.attach(func_entry, 1, r, 1, 1); r += 1

        dispatch_entry = Gtk.Entry(placeholder_text=t("widgets/django_signals_dialog.py:494:53"), hexpand=True)
        grid.attach(Gtk.Label(label="dispatch_uid", xalign=0), 0, r, 1, 1)
        grid.attach(dispatch_entry, 1, r, 1, 1); r += 1

        filename_entry = Gtk.Entry(text="signals", hexpand=True)
        grid.attach(Gtk.Label(label=t("widgets/django_signals_dialog.py:499:37"), xalign=0), 0, r, 1, 1)
        grid.attach(filename_entry, 1, r, 1, 1); r += 1

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/django_signals_dialog.py:508:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="view-more-symbolic")
        btn_create.set_tooltip_text(t("widgets/django_signals_dialog.py:511:37"))
        btn_create.add_css_class("suggested-action")
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        def _on_create(*_):
            app_idx = app_dd.get_selected()
            if app_idx < 0 or app_idx >= len(self.apps):
                status_lbl.set_label(t("widgets/django_signals_dialog.py:520:38"))
                return
            app = self.apps[app_idx]

            sig_idx = signal_dd.get_selected()
            if sig_idx == len(builtin_names) - 1:
                signal_path = custom_signal_entry.get_text().strip()
            else:
                signal_path = BUILTIN_SIGNALS[builtin_names[sig_idx]]
            if not signal_path or "." not in signal_path:
                status_lbl.set_label(t("widgets/django_signals_dialog.py:530:38"))
                return

            function_name = func_entry.get_text().strip()
            if not function_name.isidentifier():
                status_lbl.set_label(t("widgets/django_signals_dialog.py:535:38"))
                return

            filename = filename_entry.get_text().strip() or "signals"
            sender_expr = sender_entry.get_text().strip() or None
            dispatch_uid = dispatch_entry.get_text().strip() or None

            # Création/écriture du fichier signals.py (+ câblage ready()) en
            # arrière-plan (async_utils.run_async).
            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/django_signals_dialog.py:545:34"))

            def _work():
                create_signal_receiver(
                    app["path"], signal_path, function_name,
                    sender_expr=sender_expr,
                    dispatch_uid=dispatch_uid,
                    signals_filename=filename,
                )

            def _on_done(_result):
                self.log(f"🔔 Receiver `{function_name}` created in {app['name']}/{filename}.py "
                          f"(wired into ready() automatically).")
                self._refresh_all()
                dlg.close()

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/django_signals_dialog.py:564:39", type(exc).__name__, exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_create.connect("clicked", _on_create)
        dlg.present()
