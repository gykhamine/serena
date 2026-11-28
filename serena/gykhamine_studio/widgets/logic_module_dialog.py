"""Constructeur visuel de logique métier — Serena
==============================================================
UI du « PROMPT MAÎTRE — SYSTÈME DE LOGIQUE PYTHON LOW-CODE POUR DJANGO »
(cahier des charges « Écriture »). Suit le même patron que les autres
éditeurs du Control Panel (DjangoViewsBuilderDialog en particulier — même
fenêtre GTK/Adwaita, mêmes helpers set_margins/enable_window_controls,
même colonne gauche « liste groupée » / colonne droite « détail », même
navigation croisée vers DjangoModelsDialog / DjangoFormsDialog).

Éditeur de logique imbriquée : réutilise TEL QUEL widgets/logic_editor_widget
.LogicEditorWidget (§4 : ne jamais dupliquer un composant existant) — donc
la même capacité d'imbrication libre (si/pour/tant que/essayer/selon, à
profondeur illimitée) que pour le corps d'une vue.

Fonction sélectionnée = carte visuelle Entrées / Logique / Sortie (§10),
avec le rôle du module (§6, modifiable en session — §6 dernier § : la
classification ne doit jamais empêcher l'utilisateur de changer le rôle).

Écriture : bouton « ➕ Nouvelle fonction » — ajoute un SQUELETTE en fin
d'un fichier de logique choisi (existant ou nouveau, §56 : jamais de forêt
de fichiers créée sans validation explicite ici, le fichier vient d'un
choix utilisateur), jamais de remplacement du contenu existant.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..ui_icons import set_icon_label

from ..async_utils import run_async, StaleGuard, chunked
from ..config import global_log, set_margins, enable_window_controls
from .nocode import builder_layout
from .logic_module_analyzer import (
    find_logic_module_files, analyze_logic_module, build_reverse_call_index,
    get_function_body_nodes, rewrite_function_body, append_new_function, append_new_class,
    LogicModuleSchema, FunctionSchema,
    ROLE_VIEW, ROLE_MODEL, ROLE_FORM, ROLE_SERVICE, ROLE_LOGIC, ROLE_UTILITY,
    ROLE_REPOSITORY, ROLE_SELECTOR, ROLE_SERIALIZER, ROLE_TASK, ROLE_COMMAND,
    ROLE_MIXED, ROLE_UNKNOWN, ROLE_CUSTOM,
)
from .logic_editor_widget import LogicEditorWidget
from .use_dialog import use_and_copy, open_explain_dialog, read_code_slice
from .nocode import structure_card
from ..graph_compiler import ensure_imports_in_file
from .universal_builder_dialog import open_dependency_picker
from .nocode.syntax_palette import colorier_carte

_ALL_ROLES = [
    ROLE_SERVICE, ROLE_LOGIC, ROLE_UTILITY, ROLE_REPOSITORY, ROLE_SELECTOR,
    ROLE_SERIALIZER, ROLE_TASK, ROLE_COMMAND, ROLE_VIEW, ROLE_MODEL,
    ROLE_FORM, ROLE_MIXED, ROLE_CUSTOM, ROLE_UNKNOWN,
]

_ROLE_ICON = {
    ROLE_SERVICE: "🧰", ROLE_LOGIC: "🧠", ROLE_UTILITY: "🔧",
    ROLE_REPOSITORY: "🗄", ROLE_SELECTOR: "🔎", ROLE_SERIALIZER: "📦",
    ROLE_TASK: "⏱", ROLE_COMMAND: "⌨️", ROLE_VIEW: "🧩", ROLE_MODEL: "📗",
    ROLE_FORM: "📘", ROLE_MIXED: "🔀", ROLE_CUSTOM: "✳️", ROLE_UNKNOWN: "❓",
}


class LogicModuleBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des modules de logique métier d'un projet
    (services/logic/domain/business/operations/utils/... — §2/§5) : scan →
    classification (§6) → fonctions en cartes Entrées/Logique/Sortie (§10)
    → édition imbriquée (§8) via LogicEditorWidget."""

    def __init__(self, parent, project_root: Path | None, log_callback=None,
                 ai_engine=None):
        super().__init__()
        self.set_default_size(1080, 760)
        if parent:
            self.set_transient_for(parent)
        self.set_decorated(False)

        self.log = log_callback or global_log
        self.project_root = project_root
        self.ai_engine = ai_engine
        self._role_overrides: dict[Path, str] = {}   # §6 : override en session, jamais écrit sur disque
        self._modules: list[LogicModuleSchema] = []
        self._reverse_index: dict = {}
        self._current_fn: FunctionSchema | None = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        status = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(status, 10)
        root.append(status)
        self._status_label = status

        if not project_root:
            status.set_label(t("widgets/logic_module_dialog.py:96:30"))
            return

        status.set_label(t("widgets/logic_module_dialog.py:99:26"))

        banner = Adw.Banner(
            title=t("widgets/logic_module_dialog.py:103:18"),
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
        self._rebuild_left_list()
        self._rescan(on_done=self._rebuild_left_list)

        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self._detail_box, 14)
        right_scroll.set_child(self._detail_box)
        paned.set_end_child(right_scroll)

        self._detail_box.append(Gtk.Label(
            label=t("widgets/logic_module_dialog.py:136:19"),
            xalign=0, css_classes=["dim-label"]))

    # ── (Re)scan (§5) ─────────────────────────────────────────────────────
    def _rescan(self, on_done=None):
        """Scanne/parse tous les modules de logique du projet sur un thread
        d'arrière-plan (async_utils.run_async), jamais sur le thread GTK —
        StaleGuard ignore un résultat devenu obsolète si un nouveau scan est
        relancé entre-temps. `on_done` (optionnel) est rappelé APRÈS
        l'application du résultat, sur le thread GTK, pour laisser
        l'appelant enchaîner (ex. `_rebuild_left_list`)."""
        prev_guard = getattr(self, "_rescan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = self._rescan_guard = StaleGuard()
        role_overrides = self._role_overrides

        def _work():
            files = find_logic_module_files(self.project_root)
            modules = []
            total_fn = 0
            for f in files:
                try:
                    mod = analyze_logic_module(f)
                except SyntaxError:
                    continue
                if f in role_overrides:
                    mod.role = role_overrides[f]
                modules.append(mod)
                total_fn += len(mod.functions) + sum(len(c.methods) for c in mod.classes)
            reverse_index = build_reverse_call_index(modules)
            return modules, reverse_index, total_fn

        def _on_scan_done(result, _g=guard):
            if _g.stale:
                return
            modules, reverse_index, total_fn = result
            self._modules = modules
            self._reverse_index = reverse_index
            self._status_label.set_label(
                tf("widgets/logic_module_dialog.py:g:175:16", len(self._modules), total_fn))
            if on_done:
                on_done()

        def _on_scan_error(exc, _g=guard):
            if _g.stale:
                return
            self._status_label.set_label(tf("widgets/logic_module_dialog.py:184:43", type(exc).__name__, exc))

        run_async(_work, on_done=_on_scan_done, on_error=_on_scan_error)

    def _all_functions(self, mod: LogicModuleSchema) -> list[FunctionSchema]:
        return list(mod.functions) + [m for c in mod.classes for m in c.methods]

    # ── Liste (colonne gauche) ──────────────────────────────────────────────
    @chunked()
    def _rebuild_left_list(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        if not self._modules:
            self._left_box.append(Gtk.Label(
                label=t("widgets/logic_module_dialog.py:201:22"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return

        by_role: dict[str, list[LogicModuleSchema]] = {}
        for mod in self._modules:
            by_role.setdefault(mod.role, []).append(mod)

        for role in _ALL_ROLES:
            mods = by_role.get(role)
            if not mods:
                continue
            self._left_box.append(Gtk.Label(
                label=f"{_ROLE_ICON.get(role, '▪')} {role}",
                xalign=0, css_classes=["control-section-title"]))
            for mod in sorted(mods, key=lambda m: str(m.source_file)):
                rel = mod.source_file.relative_to(self.project_root) if self.project_root else mod.source_file
                file_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                file_row.append(Gtk.Label(label=str(rel), xalign=0, hexpand=True, css_classes=["dim-label"]))
                btn_add_fn = Gtk.Button(icon_name="list-add-symbolic")
                btn_add_fn.set_tooltip_text(t("widgets/logic_module_dialog.py:221:45"))
                btn_add_fn.connect("clicked", lambda _, r=str(rel): self._open_new_function_form(preselect_file=r))
                file_row.append(btn_add_fn)
                btn_add_cls = Gtk.Button(icon_name="view-grid-symbolic")
                btn_add_cls.set_tooltip_text(t("widgets/logic_module_dialog.py:225:46"))
                btn_add_cls.connect("clicked", lambda _, r=str(rel): self._open_new_class_form(preselect_file=r))
                file_row.append(btn_add_cls)
                _blk = builder_layout.wrap_file_row(self._left_box, file_row)
                for fn in self._all_functions(mod):
                    btn = Gtk.Button()
                    btn.set_has_frame(False)
                    label_txt = fn.name if fn.class_name is None else f"{fn.class_name}.{fn.name}"
                    _glyphs = ["⏱", "⚡"] if fn.is_celery_task else ["⚡"]
                    set_icon_label(btn, _glyphs, label_txt, ellipsize=True)
                    btn.connect("clicked", self._on_select_function, mod, fn)
                    builder_layout.style_item_button(btn); _blk.append(btn)
                    yield

    # ── Nouvelle fonction (§28/§56) ──────────────────────────────────────────
    def _open_new_function_form(self, preselect_file: str | None = None):
        existing_files = [m.source_file for m in self._modules]
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/logic_module_dialog.py:242:23"))
        dlg.set_default_size(480, 420)
        dlg.set_transient_for(self)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        outer.append(grid)
        r = 0

        name_entry = Gtk.Entry(placeholder_text="calculate_total")
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:254:37"), xalign=0), 0, r, 1, 1)
        grid.attach(name_entry, 1, r, 1, 1); r += 1

        file_entry = Gtk.Entry(placeholder_text=t("widgets/logic_module_dialog.py:257:49"))
        if preselect_file:
            file_entry.set_text(preselect_file)
        elif existing_files:
            file_entry.set_text(str(existing_files[0].relative_to(self.project_root)))
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:262:37"), xalign=0), 0, r, 1, 1)
        grid.attach(file_entry, 1, r, 1, 1); r += 1

        params_entry = Gtk.Entry(placeholder_text=t("widgets/logic_module_dialog.py:265:51"))
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:266:37"), xalign=0), 0, r, 1, 1)
        grid.attach(params_entry, 1, r, 1, 1); r += 1

        return_entry = Gtk.Entry(placeholder_text=t("widgets/logic_module_dialog.py:269:51"))
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:270:37"), xalign=0), 0, r, 1, 1)
        grid.attach(return_entry, 1, r, 1, 1); r += 1

        doc_entry = Gtk.Entry(placeholder_text=t("widgets/logic_module_dialog.py:273:48"))
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:274:37"), xalign=0), 0, r, 1, 1)
        grid.attach(doc_entry, 1, r, 1, 1); r += 1

        for w in (name_entry, file_entry, params_entry, return_entry, doc_entry):
            w.set_hexpand(True)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = name_entry.get_text().strip()
            rel = file_entry.get_text().strip()
            if not name or not rel:
                status_lbl.set_label(t("widgets/logic_module_dialog.py:287:38"))
                return
            target = self.project_root / rel
            params = [p.strip() for p in params_entry.get_text().split(",") if p.strip()]
            return_ann = return_entry.get_text().strip()
            docstring = doc_entry.get_text().strip()

            # Écriture (parsing + réinsertion AST) sur un thread d'arrière-
            # plan (async_utils.run_async) : jamais de disque touché sur le
            # thread GTK.
            def _work():
                append_new_function(target, name, params,
                                     return_annotation=return_ann, docstring=docstring)

            def _on_done(_result):
                self.log(tf("widgets/logic_module_dialog.py:r:303:25", name, rel))
                dlg.close()
                self._rescan(on_done=self._rebuild_left_list)

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/logic_module_dialog.py:310:39", type(exc).__name__, exc))

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/logic_module_dialog.py:312:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/logic_module_dialog.py:318:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/logic_module_dialog.py:321:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()

    # ── Nouvelle classe ───────────────────────────────────────────────────
    def _open_new_class_form(self, preselect_file: str | None = None):
        existing_files = [m.source_file for m in self._modules]
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/logic_module_dialog.py:334:23"))
        dlg.set_default_size(480, 260)
        dlg.set_transient_for(self)
        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        dlg.set_child(outer)

        grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        outer.append(grid)
        r = 0

        name_entry = Gtk.Entry(placeholder_text=t("widgets/logic_module_dialog.py:345:49"))
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:346:37"), xalign=0), 0, r, 1, 1)
        grid.attach(name_entry, 1, r, 1, 1); r += 1

        file_entry = Gtk.Entry(placeholder_text=t("widgets/logic_module_dialog.py:349:49"))
        if preselect_file:
            file_entry.set_text(preselect_file)
        elif existing_files:
            file_entry.set_text(str(existing_files[0].relative_to(self.project_root)))
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:354:37"), xalign=0), 0, r, 1, 1)
        grid.attach(file_entry, 1, r, 1, 1); r += 1

        base_entry = Gtk.Entry(placeholder_text=t("widgets/logic_module_dialog.py:357:49"))
        grid.attach(Gtk.Label(label=t("widgets/logic_module_dialog.py:358:37"), xalign=0), 0, r, 1, 1)
        grid.attach(base_entry, 1, r, 1, 1); r += 1

        for w in (name_entry, file_entry, base_entry):
            w.set_hexpand(True)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = name_entry.get_text().strip()
            rel = file_entry.get_text().strip()
            if not name or not rel:
                status_lbl.set_label(t("widgets/logic_module_dialog.py:371:38"))
                return
            base_text = base_entry.get_text()

            def _work():
                append_new_class(self.project_root / rel, name, base_text)

            def _on_done(_result):
                self.log(tf("widgets/logic_module_dialog.py:r:380:25", name, rel))
                dlg.close()
                self._rescan(on_done=self._rebuild_left_list)

            def _on_error(exc):
                btn_create.set_sensitive(True)
                status_lbl.set_label(tf("widgets/logic_module_dialog.py:387:39", type(exc).__name__, exc))

            btn_create.set_sensitive(False)
            status_lbl.set_label(t("widgets/logic_module_dialog.py:389:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/logic_module_dialog.py:395:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/logic_module_dialog.py:398:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.present()

    # ── Sélection d'une fonction (§10) ──────────────────────────────────────
    def _on_select_function(self, _btn, mod: LogicModuleSchema, fn: FunctionSchema):
        self._current_fn = fn
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        title = fn.name if fn.class_name is None else f"{fn.class_name}.{fn.name}"
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions = []  # boutons intégrés à la carte de description (liste verticale)
        header.append(Gtk.Label(label=f"⚡ {title}", xalign=0, css_classes=["control-section-title"]))
        btn_logic = Gtk.Button( icon_name="applications-development-symbolic")
        btn_logic.set_tooltip_text(t("widgets/logic_module_dialog.py:421:36"))
        btn_logic.connect("clicked", lambda *_: self._open_logic_editor_dialog(fn))
        actions.append(btn_logic)
        btn_explain = Gtk.Button( icon_name="help-about-symbolic")
        btn_explain.set_tooltip_text(t("widgets/logic_module_dialog.py:425:38"))
        btn_explain.connect("clicked", lambda *_: open_explain_dialog(
            self, title, "function",
            read_code_slice(fn.source_file, fn.line_start, fn.line_end),
            self.ai_engine, log=self.log))
        actions.append(btn_explain)
        btn_use = Gtk.Button( icon_name="view-grid-symbolic")
        btn_use.set_tooltip_text(t("widgets/logic_module_dialog.py:432:34"))
        btn_use.connect("clicked", lambda *_: use_and_copy(
            self, fn.name, [(p.name, p.default) for p in fn.parameters], self.log, source_file=fn.source_file))
        actions.append(btn_use)
        self._detail_box.append(header)

        rel = fn.source_file.relative_to(self.project_root) if self.project_root else fn.source_file
        self._detail_box.append(Gtk.Label(
            label=tf("widgets/logic_module_dialog.py:441:20", rel, fn.line_start, fn.line_end),
            xalign=0, css_classes=["dim-label"]))

        # ── Rôle du module (§6 : override manuel, jamais bloquant) ──────────
        role_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        role_row.append(Gtk.Label(label=t("widgets/logic_module_dialog.py:445:41"), xalign=0))
        role_dd = Gtk.DropDown.new_from_strings(_ALL_ROLES)
        try:
            role_dd.set_selected(_ALL_ROLES.index(mod.role))
        except ValueError:
            signaler_erreur()
        role_dd.connect("notify::selected", lambda w, _p: self._on_role_changed(mod, _ALL_ROLES[w.get_selected()]))
        role_row.append(role_dd)
        self._detail_box.append(role_row)

        if fn.status != "FULL":
            self._detail_box.append(Gtk.Label(
                label=tf("widgets/logic_module_dialog.py:g:455:22", fn.status),
                xalign=0, wrap=True, css_classes=["ctrl-btn-warn-label"]))

        tv = Gtk.TextView()
        tv.set_editable(False)
        tv.set_monospace(True)
        tv.set_cursor_visible(False)
        tv.set_wrap_mode(Gtk.WrapMode.WORD)
        tv.get_buffer().set_text(self._render_function_card(fn))
        colorier_carte(tv.get_buffer())
        frame = Gtk.Frame()
        frame.set_child(tv)
        self._detail_box.append(structure_card.attach_actions(frame, actions))

        nav = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for mname in fn.models_touched:
            btn_m = Gtk.Button( icon_name="document-open-symbolic")
            btn_m.set_tooltip_text(tf("widgets/logic_module_dialog.py:476:37", mname))
            btn_m.connect(
                "clicked",
                lambda *_, n=mname, h=fn.source_file.parent.name: self._open_models_dialog(n, h),
            )
            structure_card.attach_actions(frame, [btn_m])
        callers = self._reverse_index.get(fn.name, [])
        if callers:
            names = ", ".join(sorted({c.name for _m, c in callers}))
            nav.append(Gtk.Label(label=tf("widgets/logic_module_dialog.py:485:41", names), xalign=0, css_classes=["dim-label"]))
        if nav.get_first_child() is not None:
            self._detail_box.append(nav)

    def _on_role_changed(self, mod: LogicModuleSchema, new_role: str):
        mod.role = new_role
        self._role_overrides[mod.source_file] = new_role
        self._rebuild_left_list()

    def _render_function_card(self, fn: FunctionSchema) -> str:
        """§10 : carte visuelle Entrées / Logique / Sortie."""
        lines = [f"{fn.name}", ""]
        if fn.docstring:
            lines.append(fn.docstring.strip())
            lines.append("")
        if fn.decorators:
            lines.append(tf("widgets/logic_module_dialog.py:v:497:25", ', '.join(fn.decorators)))
        lines.append(t("widgets/logic_module_dialog.py:v:498:21"))
        if fn.parameters:
            for p in fn.parameters:
                bits = p.name
                if p.annotation:
                    bits += f" : {p.annotation}"
                if p.default:
                    bits += f" = {p.default}"
                if p.kind != "positional":
                    bits += f"  [{p.kind}]"
                lines.append(f"  ├── {bits}")
        else:
            lines.append(t("widgets/logic_module_dialog.py:v:510:25"))
        lines.append("")
        lines.append("LOGIQUE")
        lines.append(f"  SI/SINON        × {fn.conditions}")
        lines.append(f"  BOUCLES         × {fn.loops}")
        lines.append(f"  ESSAYER/EXCEPT  × {fn.tries}")
        if fn.orm_operations:
            lines.append(f"  ORM             {', '.join(fn.orm_operations)}")
        if fn.models_touched:
            lines.append(f"  MODEL(S)        {', '.join(fn.models_touched)}")
        if fn.calls:
            lines.append(f"  APPELLE         {', '.join(fn.calls)}")
        if fn.is_celery_task:
            lines.append(t("widgets/logic_module_dialog.py:v:523:25"))
        lines.append("")
        lines.append("SORTIE")
        lines.append(f"  └── {fn.return_annotation}" if fn.return_annotation else t("widgets/logic_module_dialog.py:v:526:88"))
        return "\n".join(lines)

    # ── Éditeur de logique imbriquée (§8, réutilise LogicEditorWidget) ──────
    def _open_logic_editor_dialog(self, fn: FunctionSchema):
        try:
            nodes = get_function_body_nodes(fn)
        except Exception as exc:
            self.log(tf("widgets/logic_module_dialog.py:r:536:21", fn.name, exc))
            return

        dlg = Gtk.Window()
        title = tf("widgets/logic_module_dialog.py:542:18", fn.name) if not fn.class_name else f"🧬 Logique — {fn.class_name}.{fn.name}"
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        dlg.set_decorated(False)
        dlg.maximize()

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)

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
                rewrite_function_body(fn, editor.get_nodes())
                added, imports_error = [], None
                if pending_imports:
                    try:
                        added = ensure_imports_in_file(fn.source_file, pending_imports)
                    except Exception as exc:
                        imports_error = exc
                return added, imports_error

            def _on_done(result):
                added, imports_error = result
                rel = fn.source_file.relative_to(self.project_root) if self.project_root else fn.source_file
                where = fn.name if not fn.class_name else f"{fn.class_name}.{fn.name}"
                self.log(tf("widgets/logic_module_dialog.py:r:582:25", where, rel))
                if imports_error is not None:
                    self.log(tf("widgets/logic_module_dialog.py:r:584:29", type(imports_error).__name__, imports_error, ', '.join(pending_imports)))
                elif added:
                    self.log(tf("widgets/logic_module_dialog.py:r:587:29", rel, ', '.join(added)))
                editor.pending_imports.clear()
                dlg.close()
                self._rescan(on_done=self._rebuild_left_list)

            def _on_error(exc):
                btn_save.set_sensitive(True)
                status_lbl.set_label(tf("widgets/logic_module_dialog.py:600:39", type(exc).__name__, exc))

            btn_save.set_sensitive(False)
            status_lbl.set_label(t("widgets/logic_module_dialog.py:602:34"))
            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        set_margins(btn_row, 6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/logic_module_dialog.py:608:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/logic_module_dialog.py:611:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_minimize = Gtk.Button(icon_name="window-minimize-symbolic")
        btn_minimize.set_tooltip_text(t("widgets/logic_module_dialog.py:610:39"))
        btn_minimize.connect("clicked", lambda *_: dlg.minimize())
        btn_row.append(btn_minimize)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(Gtk.Separator())
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── Navigation croisée (même principe que django_views_builder_dialog) ──
    def _open_models_dialog(self, model_name: str | None = None, app_hint: str | None = None):
        from .django_models_dialog import DjangoModelsDialog, open_and_select_model
        if model_name:
            open_and_select_model(self.get_root(), self.project_root, self.log, model_name, app_hint)
        else:
            DjangoModelsDialog(self.get_root(), self.project_root, self.log).present()
