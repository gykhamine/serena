"""Constructeur Low-Code JavaScript — Serena
===========================================================
Comble le manque signalé (« JavaScript — aucun éditeur dédié n'existe
encore »). Même patron exact que widgets/native_cpp_builder_dialog.
NativeCppBuilderDialog (§4 : ne jamais dupliquer un composant — même
structure de fenêtre, mêmes helpers set_margins/enable_window_controls,
même chaîne SCAN → VISUALIZE → EDIT → GENERATE REAL CODE) :

- SCAN     : widgets/js_module_analyzer.py (scanner dédié par comptage
  d'accolades, cf. en-tête de ce module).
- VISUALIZE/EDIT : édition imbriquée via widgets/js_editor_widget.
  JsEditorWidget (§8), backend js_ir.py.
- GENERATE REAL CODE : js_module_analyzer.rewrite_function_body,
  remplacement chirurgical [line_start, line_end] + sauvegarde .bak.

Écriture : bouton « ➕ Nouvelle fonction JS » — ajoute un SQUELETTE en fin
d'un fichier .js choisi (existant ou nouveau), jamais de remplacement du
contenu existant (§56)."""
from __future__ import annotations
from ..erreurs import journaliser_erreur
from ..i18n import t, tf
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..async_utils import run_async, StaleGuard, chunked
from ..config import global_log, set_margins, enable_window_controls
from ..ui_icons import set_icon_label
from .nocode import builder_layout
from .js_module_analyzer import (
    find_js_files, analyze_project, get_function_body_nodes,
    rewrite_function_body, append_new_function, append_new_class,
    build_reverse_call_index, JsFileSchema, JsFunctionSchema, JsClassSchema,
)
from .js_editor_widget import JsEditorWidget
from .nocode import structure_card
from .use_dialog import use_and_copy, params_from_raw, open_explain_dialog


class JsBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des fonctions et classes JavaScript d'un
    projet : scan → fonctions (déclarées/fléchées) et classes en liste →
    édition imbriquée (si/pour/for-of/for-in/tant que) via JsEditorWidget."""

    def __init__(self, parent, project_root: Path | None,
                 log_callback=None, on_open_in_editor=None, ai_engine=None):
        super().__init__()
        self.set_default_size(1080, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/js_builder_dialog.py:v:53:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        self.ai_engine = ai_engine
        self._files: list[JsFileSchema] = []
        self._reverse_index: dict = {}

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(status, 10)
        root.append(status)
        self._status_label = status

        if not project_root:
            status.set_label(t("widgets/js_builder_dialog.py:70:30"))
            return

        banner = Adw.Banner(
            title=t("widgets/js_builder_dialog.py:75:18"),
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
        left_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(left_box, 10)
        left_scroll.set_child(left_box)
        paned.set_start_child(left_scroll)
        paned.set_resize_start_child(False)
        paned.set_shrink_start_child(False)
        self._left_box = left_box

        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self._detail_box, 14)
        right_scroll.set_child(self._detail_box)
        paned.set_end_child(right_scroll)

        self._detail_box.append(Gtk.Label(
            label=t("widgets/js_builder_dialog.py:106:19"),
            xalign=0, css_classes=["dim-label"]))

        # Scan initial (potentiellement coûteux sur un gros projet — lecture
        # + regex sur chaque fichier .js) lancé en tâche de fond (async_utils.
        # run_async) pour ne jamais geler l'ouverture du dialogue.
        status.set_label(t("widgets/js_builder_dialog.py:112:26"))
        self._left_box.append(Gtk.Label(
            label=t("widgets/js_builder_dialog.py:114:19"), xalign=0, css_classes=["dim-label"]))
        self._rescan()

    def _rescan(self):
        """Scan du projet (widgets/js_module_analyzer.analyze_project) —
        lecture disque + parsing regex de chaque fichier .js, coûteux sur un
        gros projet : exécuté sur un thread d'arrière-plan (async_utils.
        run_async) pour ne jamais geler l'interface. Jeton de fraîcheur
        (StaleGuard) : un rescan plus récent (déclenché par la création
        d'une fonction/classe, ou la fermeture du dialogue) invalide le
        précédent encore en vol."""
        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._scan_guard = guard
        root = self.project_root

        def _work():
            files = analyze_project(root)
            return files, build_reverse_call_index(files)

        def _on_done(result):
            if guard.stale or self.project_root != root:
                return
            files, reverse_index = result
            self._files = files
            self._reverse_index = reverse_index
            total_fn = sum(len(f.functions) for f in files)
            total_cls = sum(len(f.classes) for f in files)
            self._status_label.set_label(
                tf("widgets/js_builder_dialog.py:g:144:16", len(self._files), total_fn, total_cls))
            self._rebuild_left_list()

        def _on_error(exc):
            if guard.stale:
                return
            self._status_label.set_label(tf("widgets/js_builder_dialog.py:152:43", exc))
            self.log(tf("widgets/js_builder_dialog.py:r:152:21", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    @chunked()
    def _rebuild_left_list(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        if not self._files:
            self._left_box.append(Gtk.Label(
                label=t("widgets/js_builder_dialog.py:165:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return

        for f in sorted(self._files, key=lambda x: str(x.path)):
            rel = f.path.relative_to(self.project_root) if self.project_root else f.path
            file_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
            file_row.append(Gtk.Label(label=f"{rel}", xalign=0, hexpand=True, css_classes=["dim-label"]))
            btn_add_fn = Gtk.Button(icon_name="list-add-symbolic")
            btn_add_fn.set_tooltip_text(t("widgets/js_builder_dialog.py:174:41"))
            btn_add_fn.connect("clicked", lambda _, r=str(rel): self._open_new_function_form(preselect_file=r))
            file_row.append(btn_add_fn)
            btn_add_cls = Gtk.Button(icon_name="view-grid-symbolic")
            btn_add_cls.set_tooltip_text(t("widgets/js_builder_dialog.py:178:42"))
            btn_add_cls.connect("clicked", lambda _, r=str(rel): self._open_new_class_form(preselect_file=r))
            file_row.append(btn_add_cls)
            _blk = builder_layout.wrap_file_row(self._left_box, file_row)
            if not f.functions and not f.classes:
                continue
            for fn in f.functions:
                icon = "🡒" if fn.kind == "arrow" else "⚡"
                btn = Gtk.Button()
                set_icon_label(btn, icon, f"{fn.name}({fn.params_raw})")
                btn.add_css_class("flat")
                btn.set_halign(Gtk.Align.START)
                btn.connect("clicked", self._on_select_function, f, fn)
                builder_layout.style_item_button(btn); _blk.append(btn)
                yield
            for cls in f.classes:
                label = tf("widgets/js_builder_dialog.py:194:26", cls.name) + (f" extends {cls.extends}" if cls.extends else "")
                btn = Gtk.Button()
                set_icon_label(btn, "🧩", label)
                btn.add_css_class("flat")
                btn.set_halign(Gtk.Align.START)
                btn.connect("clicked", self._on_select_class, f, cls)
                builder_layout.style_item_button(btn); _blk.append(btn)
                yield

    def _open_new_function_form(self, preselect_file: str | None = None):
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/js_builder_dialog.py:203:23"))
        dlg.set_default_size(480, 320)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, t("widgets/js_builder_dialog.py:r:209:36"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 14)

        outer.append(Gtk.Label(label=t("widgets/js_builder_dialog.py:211:38"), xalign=0))
        entry_file = Gtk.Entry(text=preselect_file or "static/js/module.js")
        outer.append(entry_file)

        outer.append(Gtk.Label(label=t("widgets/js_builder_dialog.py:215:38"), xalign=0))
        entry_name = Gtk.Entry(text="calculate")
        outer.append(entry_name)

        outer.append(Gtk.Label(label=t("widgets/js_builder_dialog.py:219:38"), xalign=0))
        entry_params = Gtk.Entry(text="")
        outer.append(entry_params)

        arrow_check = Gtk.CheckButton(label=t("widgets/js_builder_dialog.py:223:45"))
        outer.append(arrow_check)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = entry_name.get_text().strip()
            if not name or not name.replace("_", "").replace("$", "").isalnum():
                status_lbl.set_label(t("widgets/js_builder_dialog.py:232:38"))
                return
            rel = entry_file.get_text().strip().lstrip("/")
            if not rel:
                status_lbl.set_label(t("widgets/js_builder_dialog.py:236:38"))
                return
            target = self.project_root / rel
            params_raw = entry_params.get_text()
            arrow = arrow_check.get_active()

            # Écriture disque (création/append du fichier) en arrière-plan
            # (async_utils.run_async) — jamais geler l'interface même si le
            # fichier cible est sur un montage réseau lent.
            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/js_builder_dialog.py:246:34"))

            def _work():
                append_new_function(target, name, params_raw, arrow=arrow)

            def _on_done(_result):
                self.log(tf("widgets/js_builder_dialog.py:r:255:25", name, rel))
                self._rescan()
                dlg.close()

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/js_builder_dialog.py:259:39", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/js_builder_dialog.py:265:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/js_builder_dialog.py:268:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _open_new_class_form(self, preselect_file: str | None = None):
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/js_builder_dialog.py:280:23"))
        dlg.set_default_size(480, 280)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, t("widgets/js_builder_dialog.py:r:286:36"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 14)

        outer.append(Gtk.Label(label=t("widgets/js_builder_dialog.py:288:38"), xalign=0))
        entry_file = Gtk.Entry(text=preselect_file or "static/js/module.js")
        outer.append(entry_file)

        outer.append(Gtk.Label(label=t("widgets/js_builder_dialog.py:292:38"), xalign=0))
        entry_name = Gtk.Entry(text=t("widgets/js_builder_dialog.py:293:37"))
        outer.append(entry_name)

        outer.append(Gtk.Label(label=t("widgets/js_builder_dialog.py:296:38"), xalign=0))
        entry_extends = Gtk.Entry(text="")
        outer.append(entry_extends)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = entry_name.get_text().strip()
            if not name or not name.replace("_", "").replace("$", "").isalnum():
                status_lbl.set_label(t("widgets/js_builder_dialog.py:306:38"))
                return
            rel = entry_file.get_text().strip().lstrip("/")
            if not rel:
                status_lbl.set_label(t("widgets/js_builder_dialog.py:310:38"))
                return
            target = self.project_root / rel
            extends = entry_extends.get_text()

            # Écriture disque en arrière-plan (async_utils.run_async) — même
            # raisonnement que _open_new_function_form._on_create.
            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/js_builder_dialog.py:318:34"))

            def _work():
                append_new_class(target, name, extends)

            def _on_done(_result):
                self.log(tf("widgets/js_builder_dialog.py:r:327:25", name, rel))
                self._rescan()
                dlg.close()

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/js_builder_dialog.py:331:39", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/js_builder_dialog.py:337:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/js_builder_dialog.py:340:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    def _on_select_class(self, _btn, file_schema: JsFileSchema, cls: JsClassSchema):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions = []  # boutons intégrés à la carte de description (liste verticale)
        title = tf("widgets/js_builder_dialog.py:360:18", cls.name) + (f" extends {cls.extends}" if cls.extends else "")
        header.append(Gtk.Label(label=title, xalign=0, css_classes=["control-section-title"]))
        if self.on_open_in_editor:
            btn_open = Gtk.Button(icon_name="document-open-symbolic")
            btn_open.set_tooltip_text(t("widgets/js_builder_dialog.py:363:39"))
            btn_open.connect("clicked", lambda *_: self.on_open_in_editor(cls.source_file))
            actions.append(btn_open)
        self._detail_box.append(header)

        rel = cls.source_file.relative_to(self.project_root) if self.project_root else cls.source_file
        self._detail_box.append(Gtk.Label(
            label=tf("widgets/js_builder_dialog.py:g:369:18", rel, cls.line_start + 1, cls.line_end + 1),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        # §correctif « interfaces no-code unifiées » (17/09/2026) : jamais
        # de code brut ici, même en lecture seule — une carte structurelle
        # (nombre de membres) à la place, comme pour Python/C. Le code réel
        # reste visible uniquement via « Voir le code » (éditeur de bloc).
        member_count = 0
        try:
            from .. import js_ir
            node = js_ir.parse_class(cls.code)
            if node is not None:
                member_count = len(node.members)
        except Exception:
            journaliser_erreur()
        self._detail_box.append(structure_card.build_class_card(
            cls.name, "class", cls.extends, member_count, actions=actions))

    def _on_select_function(self, _btn, file_schema: JsFileSchema, fn: JsFunctionSchema):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions = []  # boutons intégrés à la carte de description (liste verticale)
        header.append(Gtk.Label(label=f"⚡ {fn.name}", xalign=0, css_classes=["control-section-title"]))
        if self.on_open_in_editor:
            btn_open = Gtk.Button(icon_name="document-open-symbolic")
            btn_open.set_tooltip_text(t("widgets/js_builder_dialog.py:402:39"))
            btn_open.connect("clicked", lambda *_: self.on_open_in_editor(fn.source_file))
            actions.append(btn_open)
        btn_logic = Gtk.Button( icon_name="applications-development-symbolic")
        btn_logic.set_tooltip_text(t("widgets/js_builder_dialog.py:406:36"))
        btn_logic.connect("clicked", lambda *_: self._open_js_editor_dialog(fn))
        actions.append(btn_logic)
        btn_explain = Gtk.Button( icon_name="help-about-symbolic")
        btn_explain.set_tooltip_text(t("widgets/js_builder_dialog.py:410:38"))
        btn_explain.connect("clicked", lambda *_: open_explain_dialog(
            self, fn.name, "javascript", fn.code, self.ai_engine, log=self.log))
        actions.append(btn_explain)
        btn_use = Gtk.Button( icon_name="view-grid-symbolic")
        btn_use.set_tooltip_text(t("widgets/js_builder_dialog.py:415:34"))
        btn_use.connect("clicked", lambda *_: use_and_copy(
            self, fn.name, params_from_raw(fn.params_raw), self.log, source_file=fn.source_file))
        actions.append(btn_use)
        self._detail_box.append(header)

        rel = fn.source_file.relative_to(self.project_root) if self.project_root else fn.source_file
        self._detail_box.append(Gtk.Label(
            label=f"{rel}  ({t("widgets/js_builder_dialog.py:g:422:29") if fn.kind == 'arrow' else 'function'}, "
                  f"lignes {fn.line_start + 1}–{fn.line_end + 1})",
            xalign=0, css_classes=["dim-label"]))

        # §correctif « interfaces no-code unifiées » (17/09/2026) : la
        # sélection d'une fonction JS affichait jusqu'ici son code source
        # brut en lecture seule, avant même que l'utilisateur ne demande
        # quoi que ce soit — exactement le problème signalé (« il va juste
        # prendre le code, il l'affiche, puis il te demande d'ajouter
        # quelque chose »). Remplacé par la même carte structurelle
        # (Entrées/Calcul) que le constructeur C/C++ : le code réel reste
        # visible uniquement via « Voir le code », qui bascule vers
        # l'éditeur de bloc — jamais un second aperçu dans le constructeur.
        params = [p.strip() for p in fn.params_raw.split(",") if p.strip()]
        extra = "fonction fléchée" if fn.kind == "arrow" else None
        try:
            nodes = get_function_body_nodes(fn)
        except Exception:
            nodes = None
        self._detail_box.append(structure_card.build_function_card(
            fn.name, params, len(fn.code.splitlines()), extra=extra, nodes=nodes, actions=actions))

        callers = self._reverse_index.get(fn.name, [])
        if callers:
            names = ", ".join(sorted({c.name for _f, c in callers}))
            self._detail_box.append(Gtk.Label(
                label=tf("widgets/js_builder_dialog.py:450:24", names), xalign=0, css_classes=["dim-label"]))

    def _open_js_editor_dialog(self, fn: JsFunctionSchema):
        try:
            nodes = get_function_body_nodes(fn)
        except Exception as exc:
            self.log(tf("widgets/js_builder_dialog.py:r:456:21", fn.name, exc))
            return

        dlg = Gtk.Window()
        title = tf("widgets/js_builder_dialog.py:460:18", fn.name)
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/js_builder_dialog.py:469:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        editor = JsEditorWidget(nodes, ai_engine=self.ai_engine, log=self.log,
                                 params_raw=fn.params_raw)
        editor.set_vexpand(True)
        outer.append(editor)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_save(*_):
            nodes = editor.get_nodes()

            # Régénération + réécriture du fichier (avec sauvegarde .bak) en
            # arrière-plan (async_utils.run_async) — coûteux sur un gros
            # fichier, jamais geler l'interface pendant l'enregistrement.
            btn_save.set_sensitive(False)
            status_lbl.set_label(t("widgets/js_builder_dialog.py:488:34"))

            def _work():
                rewrite_function_body(fn, nodes)

            def _on_done(_result):
                rel = fn.source_file.relative_to(self.project_root) if self.project_root else fn.source_file
                self.log(tf("widgets/js_builder_dialog.py:r:494:25", fn.name, rel))
                self._rescan()
                dlg.close()

            def _on_error(exc):
                btn_save.set_sensitive(True)
                status_lbl.set_label(tf("widgets/js_builder_dialog.py:502:39", type(exc).__name__, exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/js_builder_dialog.py:508:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/js_builder_dialog.py:511:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()
