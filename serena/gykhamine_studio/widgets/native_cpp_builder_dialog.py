"""Constructeur Low-Code C/C++ Natif — Serena
==============================================================
UI du « PROMPT MAÎTRE — CONSTRUCTEUR LOW-CODE C/C++ NATIF LINUX → PYTHON →
DJANGO » (cahier des charges « Écriture »). Suit le même patron que les
autres éditeurs du Control Panel (LogicModuleBuilderDialog en particulier
— même fenêtre GTK/Adwaita, mêmes helpers set_margins/enable_window_
controls, même colonne gauche « liste groupée » / colonne droite
« détail »).

Chaîne complète (§85/§86 du cahier des charges) :

    EXISTING PROJECT → SCAN → UNDERSTAND → MODEL → VISUALIZE → EDIT
    → GENERATE REAL CODE → COMPILE → VALIDATE → REANALYZE

- SCAN/UNDERSTAND/MODEL : widgets/native_module_analyzer.py (réutilise
  parser.parse_blocks — §4, ne jamais dupliquer un composant existant).
- VISUALIZE/EDIT : carte Entrées/Calcul/Sortie (§10) + édition imbriquée
  via widgets/native_editor_widget.NativeEditorWidget (§8), backend
  native_ir.py.
- GENERATE REAL CODE : native_module_analyzer.rewrite_function_body,
  remplacement chirurgical [line_start, line_end] + sauvegarde .bak
  (§71/§93 : jamais de réécriture du fichier entier).
- COMPILE/VALIDATE : réutilise TEL QUEL widgets/c_compiler_dialog.
  CCompilerDialog (§4) — la validation de syntaxe réelle est laissée au
  compilateur gcc/g++, jamais un second vérificateur parallèle (§72).

Écriture : bouton « ➕ Nouvelle fonction native » — ajoute un SQUELETTE en
fin d'un fichier C/C++ choisi (existant ou nouveau), jamais de
remplacement du contenu existant (§56, même principe que le Constructeur
de Logique).
"""
from __future__ import annotations
from ..i18n import t, tf
from ..ui_icons import icon_button
from pathlib import Path

import gi
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from .. import native_ir
from ..config import global_log, set_margins, enable_window_controls
from ..async_utils import run_async, StaleGuard, chunked
from .nocode import builder_layout
from .native_module_analyzer import (
    find_native_files, analyze_project, get_function_body_nodes,
    rewrite_function_body, append_new_function,
    get_struct_class_node, rewrite_struct_class, append_new_struct_class,
    build_reverse_call_index,
    NativeFileSchema, NativeFunctionSchema, NativeStructClassSchema,
    ROLE_HEADER, ROLE_SOURCE, ROLE_PYTHON_BINDING, ROLE_LIBRARY,
    ROLE_EXECUTABLE, ROLE_BUILD_CONFIG, ROLE_TEST, ROLE_UNKNOWN,
)
from .native_editor_widget import NativeEditorWidget
from .native_struct_class_widget import NativeStructClassWidget
from .nocode import structure_card
from .use_dialog import use_and_copy, params_from_raw, open_explain_dialog

_ALL_ROLES = [
    ROLE_SOURCE, ROLE_HEADER, ROLE_PYTHON_BINDING, ROLE_LIBRARY,
    ROLE_EXECUTABLE, ROLE_BUILD_CONFIG, ROLE_TEST, ROLE_UNKNOWN,
]

_ROLE_ICON = {
    ROLE_SOURCE: "📄", ROLE_HEADER: "📑", ROLE_PYTHON_BINDING: "🐍",
    ROLE_LIBRARY: "📚", ROLE_EXECUTABLE: "⚙️", ROLE_BUILD_CONFIG: "🧱",
    ROLE_TEST: "🧪", ROLE_UNKNOWN: "❓",
}


class NativeCppBuilderDialog(Gtk.Window):
    """Explorateur/éditeur visuel des fonctions C/C++ natives d'un projet :
    scan → classification par rôle (§7) → fonctions en cartes Entrées/
    Calcul/Sortie (§10) → édition imbriquée (§8) via NativeEditorWidget →
    compilation (§72, réutilise CCompilerDialog)."""

    def __init__(self, parent, project_root: Path | None, get_config=None,
                 log_callback=None, on_open_in_editor=None, ai_engine=None):
        super().__init__()
        self.set_default_size(1080, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/native_cpp_builder_dialog.py:v:84:37"))

        self.log = log_callback or global_log
        self.get_config = get_config or (lambda: {})
        self.project_root = project_root
        self.on_open_in_editor = on_open_in_editor
        self.ai_engine = ai_engine
        self._files: list[NativeFileSchema] = []
        self._reverse_index: dict = {}
        self._current_fn: NativeFunctionSchema | None = None

        self.root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(self.root)

        self._status_label = Gtk.Label(xalign=0, css_classes=["dim-label"])
        set_margins(self._status_label, 10)
        self.root.append(self._status_label)

        if not project_root:
            self._status_label.set_label(t("widgets/native_cpp_builder_dialog.py:102:42"))
            return

        # analyze_project() parcourt + parse (via parser.parse_blocks) tous
        # les fichiers C/C++ du projet : lancé sur un thread d'arrière-plan
        # (async_utils.run_async) pour ne jamais geler l'ouverture de la
        # fenêtre sur un gros projet. Le reste de l'interface n'est
        # construit qu'une fois le scan terminé, dans _build_body().
        self._analysis_spinner = SpinnerPct(); self._analysis_spinner.set_size_request(-1, -1)
        self._analysis_spinner.set_halign(Gtk.Align.START)
        self._analysis_spinner.start()
        self.root.append(self._analysis_spinner)
        self._status_label.set_label(t("widgets/native_cpp_builder_dialog.py:114:38"))

        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
        guard = StaleGuard()
        self._scan_guard = guard

        def _work():
            files = analyze_project(project_root)
            return files, build_reverse_call_index(files)

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self._files, self._reverse_index = result
            self._update_scan_status()
            self.root.remove(self._analysis_spinner)
            self._build_body()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/native_cpp_builder_dialog.py:r:138:21", type(exc).__name__, exc))
            self.root.remove(self._analysis_spinner)
            self._status_label.set_label(tf("widgets/native_cpp_builder_dialog.py:140:43", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _build_body(self):
        """Construit le reste de l'interface (bannière, listes, détails) une
        fois le scan initial terminé — déjà sur le thread GTK principal
        (appelé depuis on_done)."""
        root = self.root
        banner = Adw.Banner(
            title=t("widgets/native_cpp_builder_dialog.py:150:18"),
            revealed=True,
        )
        root.append(banner)

        new_fn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(new_fn_row, 8)
        btn_numpy = Gtk.Button( icon_name="accessories-calculator-symbolic")
        btn_numpy.set_tooltip_text(
            t("widgets/native_cpp_builder_dialog.py:161:12"))
        btn_numpy.connect("clicked", lambda *_: self._open_numpy_zero_copy_form())
        new_fn_row.append(btn_numpy)
        root.append(new_fn_row)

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

        right_scroll = Gtk.ScrolledWindow()
        right_scroll.set_vexpand(True)
        self._detail_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self._detail_box, 14)
        right_scroll.set_child(self._detail_box)
        paned.set_end_child(right_scroll)

        self._detail_box.append(Gtk.Label(
            label=t("widgets/native_cpp_builder_dialog.py:192:19"),
            xalign=0, css_classes=["dim-label"]))

    # ── (Re)scan (§6) ────────────────────────────────────────────────────
    def _update_scan_status(self):
        total_fn = sum(len(f.functions) for f in self._files)
        self._status_label.set_label(
            tf("widgets/native_cpp_builder_dialog.py:g:197:12", len(self._files), total_fn))

    def _rescan_async(self, on_done=None):
        """Relance analyze_project() (parcours + parsing de tous les
        fichiers C/C++ du projet) sur un thread d'arrière-plan
        (async_utils.run_async), puis reconstruit la liste de gauche —
        utilisé après chaque écriture (nouvelle fonction/struct, édition de
        logique) pour ne jamais geler l'interface le temps du rescan."""
        project_root = self.project_root
        prev_guard = getattr(self, "_scan_guard", None)
        if prev_guard is not None:
            prev_guard.invalidate()
        guard = StaleGuard()
        self._scan_guard = guard

        def _work():
            files = analyze_project(project_root)
            return files, build_reverse_call_index(files)

        def _on_done(result, _g=guard):
            if _g.stale:
                return
            self._files, self._reverse_index = result
            self._update_scan_status()
            self._rebuild_left_list()
            if on_done:
                on_done()

        def _on_error(exc, _g=guard):
            if _g.stale:
                return
            self.log(tf("widgets/native_cpp_builder_dialog.py:r:229:21", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ── Liste (colonne gauche) ──────────────────────────────────────────────
    @chunked()
    def _rebuild_left_list(self):
        child = self._left_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._left_box.remove(child)
            child = nxt

        if not self._files:
            self._left_box.append(Gtk.Label(
                label=t("widgets/native_cpp_builder_dialog.py:244:23"),
                xalign=0, wrap=True, css_classes=["dim-label"]))
            return

        by_role: dict[str, list[NativeFileSchema]] = {}
        for f in self._files:
            by_role.setdefault(f.role, []).append(f)

        for role in _ALL_ROLES:
            files = by_role.get(role)
            if not files:
                continue
            self._left_box.append(Gtk.Label(
                label=f"{_ROLE_ICON.get(role, '▪')} {role}",
                xalign=0, css_classes=["control-section-title"]))
            for f in sorted(files, key=lambda x: str(x.path)):
                rel = f.path.relative_to(self.project_root) if self.project_root else f.path
                file_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
                file_row.append(Gtk.Label(label=f"  {rel}", xalign=0, hexpand=True, css_classes=["dim-label"]))
                btn_add_fn = Gtk.Button(icon_name="list-add-symbolic")
                btn_add_fn.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:264:45"))
                btn_add_fn.connect("clicked", lambda _, r=str(rel): self._open_new_function_form(preselect_file=r))
                file_row.append(btn_add_fn)
                btn_add_sc = Gtk.Button(icon_name="view-grid-symbolic")
                btn_add_sc.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:268:45"))
                btn_add_sc.connect("clicked", lambda _, r=str(rel): self._open_new_struct_class_form(preselect_file=r))
                file_row.append(btn_add_sc)
                _blk = builder_layout.wrap_file_row(self._left_box, file_row)
                if not f.functions and not f.struct_class_defs:
                    continue
                for fn in f.functions:
                    btn = icon_button("cpp_function_item", label=f"{fn.name}({fn.params_raw})", css_classes=["flat"])
                    btn.set_halign(Gtk.Align.START)
                    btn.connect("clicked", self._on_select_function, f, fn)
                    builder_layout.style_item_button(btn); _blk.append(btn)
                    yield
                for sc in f.struct_class_defs:
                    template_note = " (template)" if sc.is_template else ""
                    btn = icon_button(
                        "cpp_struct_item", label=f"{sc.keyword} {sc.name}",
                        css_classes=["flat"],
                        tooltip_override=tf("ui3.043", template_note))
                    btn.set_halign(Gtk.Align.START)
                    btn.connect("clicked", self._on_select_struct_class, f, sc)
                    builder_layout.style_item_button(btn); _blk.append(btn)
                    yield

    # ── Nouvelle fonction (§56) ─────────────────────────────────────────────
    def _open_new_function_form(self, preselect_file: str | None = None):
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/native_cpp_builder_dialog.py:292:23"))
        dlg.set_default_size(480, 320)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, t("widgets/native_cpp_builder_dialog.py:r:297:36"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 14)

        outer.append(Gtk.Label(label=t("widgets/native_cpp_builder_dialog.py:300:38"), xalign=0))
        entry_file = Gtk.Entry(text=preselect_file or "native/module.cpp")
        outer.append(entry_file)

        outer.append(Gtk.Label(label=t("widgets/native_cpp_builder_dialog.py:304:38"), xalign=0))
        entry_ret = Gtk.Entry(text="double")
        outer.append(entry_ret)

        outer.append(Gtk.Label(label=t("widgets/native_cpp_builder_dialog.py:308:38"), xalign=0))
        entry_name = Gtk.Entry(text="calculate")
        outer.append(entry_name)

        outer.append(Gtk.Label(label=t("widgets/native_cpp_builder_dialog.py:312:38"), xalign=0))
        entry_params = Gtk.Entry(text="")
        outer.append(entry_params)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = entry_name.get_text().strip()
            if not name or not name.replace("_", "").isalnum():
                status_lbl.set_label(t("widgets/native_cpp_builder_dialog.py:322:38"))
                return
            rel = entry_file.get_text().strip().lstrip("/")
            if not rel:
                status_lbl.set_label(t("widgets/native_cpp_builder_dialog.py:326:38"))
                return
            path = self.project_root / rel
            ret_type = entry_ret.get_text()
            params_raw = entry_params.get_text()

            # Écriture du squelette PUIS rescan du projet : sur un thread
            # d'arrière-plan (async_utils.run_async — voir _rescan_async).
            def _work():
                append_new_function(path, name, ret_type, params_raw)

            def _on_write_done(_result):
                self.log(tf("widgets/native_cpp_builder_dialog.py:r:340:25", name, rel))
                self._rescan_async()
                dlg.close()

            def _on_write_error(exc):
                status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:344:39", exc))

            run_async(_work, on_done=_on_write_done, on_error=_on_write_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:350:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:353:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── Nouveau struct/class (§14, complète Nouvelle fonction native) ──────
    def _open_new_struct_class_form(self, preselect_file: str | None = None):
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/native_cpp_builder_dialog.py:366:23"))
        dlg.set_default_size(480, 360)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, t("widgets/native_cpp_builder_dialog.py:r:371:36"))

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(outer, 14)

        outer.append(Gtk.Label(label=t("widgets/native_cpp_builder_dialog.py:374:38"), xalign=0))
        entry_file = Gtk.Entry(text=preselect_file or "native/types.hpp")
        outer.append(entry_file)

        outer.append(Gtk.Label(label=t("widgets/native_cpp_builder_dialog.py:378:38"), xalign=0))
        entry_name = Gtk.Entry(text=t("widgets/native_cpp_builder_dialog.py:379:37"))
        outer.append(entry_name)

        kw_toggle = Gtk.ToggleButton(label="class")
        kw_toggle.connect("toggled", lambda w: w.set_label("class" if w.get_active() else "struct"))
        outer.append(kw_toggle)

        template_check = Gtk.CheckButton(label=t("widgets/native_cpp_builder_dialog.py:386:48"))
        outer.append(template_check)
        entry_tpl = Gtk.Entry(text=t("widgets/native_cpp_builder_dialog.py:388:36"), sensitive=False,
                               placeholder_text=t("widgets/native_cpp_builder_dialog.py:389:49"))
        template_check.connect("toggled", lambda w: entry_tpl.set_sensitive(w.get_active()))
        outer.append(entry_tpl)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_create(*_):
            name = entry_name.get_text().strip()
            if not name or not name.replace("_", "").isalnum():
                status_lbl.set_label(t("widgets/native_cpp_builder_dialog.py:399:38"))
                return
            rel = entry_file.get_text().strip().lstrip("/")
            if not rel:
                status_lbl.set_label(t("widgets/native_cpp_builder_dialog.py:403:38"))
                return
            keyword = kw_toggle.get_label()
            node = (native_ir.new_class(name) if keyword == "class" else native_ir.new_struct(name))
            if template_check.get_active():
                node.template_params = entry_tpl.get_text().strip()
            path = self.project_root / rel

            # Écriture du squelette PUIS rescan du projet : sur un thread
            # d'arrière-plan (async_utils.run_async — voir _rescan_async).
            def _work():
                append_new_struct_class(path, node)

            def _on_write_done(_result):
                self.log(tf("widgets/native_cpp_builder_dialog.py:r:419:25", keyword, name, rel))
                self._rescan_async()
                dlg.close()

            def _on_write_error(exc):
                status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:423:39", exc))

            run_async(_work, on_done=_on_write_done, on_error=_on_write_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:429:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_create = Gtk.Button(icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:432:37"))
        btn_create.add_css_class("suggested-action")
        btn_create.connect("clicked", _on_create)
        btn_row.append(btn_cancel)
        btn_row.append(btn_create)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── Binding NumPy zero-copy (§ absent du prompt maître initial) ────────
    def _open_numpy_zero_copy_form(self):
        dlg = Gtk.Window()
        dlg.set_title(t("widgets/native_cpp_builder_dialog.py:445:23"))
        dlg.set_default_size(620, 520)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, "🔢 Binding NumPy zero-copy")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 14)
        outer.append(Gtk.Label(
            label=t("widgets/native_cpp_builder_dialog.py:454:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        grid = Gtk.Grid(row_spacing=6, column_spacing=8)
        entry_struct = Gtk.Entry(text=t("widgets/native_cpp_builder_dialog.py:460:39"), hexpand=True)
        entry_member = Gtk.Entry(text="data", hexpand=True)
        entry_type = Gtk.Entry(text="double", hexpand=True)
        entry_rows = Gtk.Entry(text=t("widgets/native_cpp_builder_dialog.py:463:37"), hexpand=True)
        entry_cols = Gtk.Entry(text=t("widgets/native_cpp_builder_dialog.py:464:37"), hexpand=True,
                                placeholder_text=t("widgets/native_cpp_builder_dialog.py:465:50"))
        for i, (label, entry) in enumerate([
            ("struct/class :", entry_struct), ("membre (pointeur) :", entry_member),
            (t("widgets/native_cpp_builder_dialog.py:v:467:13"), entry_type), (t("widgets/native_cpp_builder_dialog.py:v:467:53"), entry_rows),
            ("expression nb colonnes :", entry_cols),
        ]):
            grid.attach(Gtk.Label(label=label, xalign=0), 0, i, 1, 1)
            grid.attach(entry, 1, i, 1, 1)
        outer.append(grid)

        preview_scroller = Gtk.ScrolledWindow(min_content_height=220, vexpand=True)
        preview = Gtk.TextView(editable=False, monospace=True)
        preview_scroller.set_child(preview)
        outer.append(preview_scroller)

        def _refresh(*_):
            try:
                code = native_ir.generate_numpy_zero_copy_binding(
                    entry_struct.get_text().strip() or "Struct",
                    entry_member.get_text().strip() or "data",
                    entry_type.get_text().strip() or "double",
                    entry_rows.get_text().strip() or "self.rows",
                    entry_cols.get_text().strip(),
                )
            except Exception as exc:
                code = f"// erreur : {exc}"
            preview.get_buffer().set_text(code)

        for e in (entry_struct, entry_member, entry_type, entry_rows, entry_cols):
            e.connect("changed", _refresh)
        _refresh()


        dlg.set_child(outer)
        dlg.present()

    # ── Sélection d'un struct/class (§14) ───────────────────────────────────
    def _on_select_struct_class(self, _btn, file_schema: NativeFileSchema, sc: NativeStructClassSchema):
        child = self._detail_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._detail_box.remove(child)
            child = nxt

        tpl_mark = t("widgets/native_cpp_builder_dialog.py:r:508:19") if sc.is_template else ""
        header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions = []  # boutons intégrés à la carte de description (liste verticale)
        header.append(Gtk.Label(label=f"🧱 {sc.keyword} {sc.name}{tpl_mark}",
                                 xalign=0, css_classes=["control-section-title"]))
        if self.on_open_in_editor:
            btn_open = Gtk.Button(icon_name="document-open-symbolic")
            btn_open.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:516:39"))
            btn_open.connect("clicked", lambda *_: self.on_open_in_editor(sc.source_file))
            actions.append(btn_open)
        btn_edit = Gtk.Button( icon_name="applications-development-symbolic")
        btn_edit.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:520:35"))
        btn_edit.connect("clicked", lambda *_: self._open_struct_class_editor(sc))
        actions.append(btn_edit)
        self._detail_box.append(header)

        rel = sc.source_file.relative_to(self.project_root) if self.project_root else sc.source_file
        self._detail_box.append(Gtk.Label(
            label=tf("widgets/native_cpp_builder_dialog.py:528:20", rel, file_schema.role, sc.line_start + 1, sc.line_end + 1),
            xalign=0, css_classes=["dim-label"]))

        # §correctif « interfaces no-code unifiées » (17/09/2026) : jamais
        # de code brut ici — carte structurelle (nombre de membres), même
        # composant que Python/JS. Le code réel reste visible uniquement
        # via « Voir le code » (éditeur de bloc).
        member_count = 0
        node = get_struct_class_node(sc)
        if node is not None:
            member_count = len(node.members)
        self._detail_box.append(structure_card.build_class_card(
            sc.name, sc.keyword, "", member_count, is_template=sc.is_template, actions=actions))

    def _open_struct_class_editor(self, sc: NativeStructClassSchema):
        node = get_struct_class_node(sc)
        if node is None:
            self.log(tf("widgets/native_cpp_builder_dialog.py:r:543:21", sc.name))
            return

        dlg = Gtk.Window()
        title = f"🧬 {sc.keyword} — {sc.name}"
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)

        editor = NativeStructClassWidget(node)
        editor.set_vexpand(True)
        outer.append(editor)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_save(*_):
            new_node = editor.get_node()

            # Réécriture [line_start, line_end] PUIS rescan du projet : sur
            # un thread d'arrière-plan (async_utils.run_async).
            def _work():
                rewrite_struct_class(sc, new_node)

            def _on_write_done(_result):
                rel = sc.source_file.relative_to(self.project_root) if self.project_root else sc.source_file
                self.log(tf("widgets/native_cpp_builder_dialog.py:r:574:25", sc.keyword, sc.name, rel))
                self._rescan_async()
                dlg.close()

            def _on_write_error(exc):
                status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:581:39", type(exc).__name__, exc))

            run_async(_work, on_done=_on_write_done, on_error=_on_write_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:587:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:590:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── Sélection d'une fonction (§10) ──────────────────────────────────────
    def _on_select_function(self, _btn, file_schema: NativeFileSchema, fn: NativeFunctionSchema):
        self._current_fn = fn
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
            btn_open.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:614:39"))
            btn_open.connect("clicked", lambda *_: self.on_open_in_editor(fn.source_file))
            actions.append(btn_open)
        btn_logic = Gtk.Button( icon_name="applications-development-symbolic")
        btn_logic.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:618:36"))
        btn_logic.connect("clicked", lambda *_: self._open_native_editor_dialog(fn))
        actions.append(btn_logic)
        btn_compile = Gtk.Button( icon_name="applications-engineering-symbolic")
        btn_compile.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:622:38"))
        btn_compile.add_css_class("ctrl-btn-warn")
        btn_compile.connect("clicked", lambda *_: self._open_compiler(fn))
        actions.append(btn_compile)
        btn_explain = Gtk.Button( icon_name="help-about-symbolic")
        btn_explain.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:627:38"))
        btn_explain.connect("clicked", lambda *_: open_explain_dialog(
            self, fn.name, "c_block", fn.code, self.ai_engine, log=self.log))
        actions.append(btn_explain)
        btn_use = Gtk.Button( icon_name="view-grid-symbolic")
        btn_use.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:632:34"))
        btn_use.connect("clicked", lambda *_: use_and_copy(
            self, fn.name, params_from_raw(fn.params_raw), self.log, source_file=fn.source_file))
        actions.append(btn_use)
        self._detail_box.append(header)

        rel = fn.source_file.relative_to(self.project_root) if self.project_root else fn.source_file
        self._detail_box.append(Gtk.Label(
            label=tf("widgets/native_cpp_builder_dialog.py:641:20", rel, file_schema.role, fn.line_start + 1, fn.line_end + 1),
            xalign=0, css_classes=["dim-label"]))

        # §correctif « interfaces no-code unifiées » (17/09/2026) : carte
        # partagée avec JS (widgets/nocode/structure_card.py) — même forme
        # Entrées/Calcul/Sortie qu'avant (§10), mais plus dupliquée ici.
        params = ([p.strip() for p in fn.params_raw.split(",") if p.strip()]
                   if fn.params_raw.strip() and fn.params_raw.strip() != "void" else [])
        return_info = f"{fn.return_type or '?'}  (↔ Python : {fn.python_hint})"
        try:
            nodes = get_function_body_nodes(fn)
        except Exception:
            nodes = None
        self._detail_box.append(structure_card.build_function_card(
            fn.name, params, len(fn.code.splitlines()), return_info=return_info, nodes=nodes, actions=actions))

        callers = self._reverse_index.get(fn.name, [])
        if callers:
            names = ", ".join(sorted({c.name for _f, c in callers}))
            self._detail_box.append(Gtk.Label(
                label=tf("widgets/native_cpp_builder_dialog.py:661:24", names), xalign=0, css_classes=["dim-label"]))

    # ── Éditeur de logique imbriquée (§8, via NativeEditorWidget) ──────────
    def _open_native_editor_dialog(self, fn: NativeFunctionSchema):
        try:
            nodes = get_function_body_nodes(fn)
        except Exception as exc:
            self.log(tf("widgets/native_cpp_builder_dialog.py:r:666:21", fn.name, exc))
            return

        dlg = Gtk.Window()
        title = tf("widgets/native_cpp_builder_dialog.py:672:18", fn.name)
        dlg.set_title(title)
        dlg.set_default_size(880, 720)
        dlg.set_transient_for(self)
        enable_window_controls(dlg, title)

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(outer, 12)
        outer.append(Gtk.Label(
            label=t("widgets/native_cpp_builder_dialog.py:681:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        # §correctif « dépendance dans le contexte du code C » : le
        # bouton "🧬 Éditer en nodes" est l'éditeur natif principal — il
        # doit proposer "🧩 Appel d'une dépendance" exactement comme
        # LogicEditorWidget côté Python (voir widgets/block_card.py même
        # correctif), restreint aux en-têtes/fichiers C/C++ (vrai scan du
        # dossier via native_module_analyzer, jamais une signature devinée)
        # et aux commandes système (system(), backend C).
        def _on_open_dependency(receive):
            from .universal_builder_dialog import open_dependency_picker
            open_dependency_picker(
                dlg, self.project_root,
                log_callback=self.log, ai_engine=self.ai_engine,
                include_project_sources=True,
                on_insert_code=receive,
                target_language="c",
            )

        editor = NativeEditorWidget(nodes, params_raw=fn.params_raw,
                                     on_open_dependency=_on_open_dependency)
        editor.set_vexpand(True)
        outer.append(editor)

        status_lbl = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        outer.append(status_lbl)

        def _on_save(*_):
            new_nodes = editor.get_nodes()

            # Réécriture [line_start, line_end] PUIS rescan du projet : sur
            # un thread d'arrière-plan (async_utils.run_async).
            def _work():
                rewrite_function_body(fn, new_nodes)
                # §correctif « dépendance dans le contexte du code C » :
                # en-têtes requis par les appels de dépendance insérés via
                # 🧩 (ex. <stdlib.h> pour system()) — écrits réellement en
                # tête de CE fichier seulement à l'Enregistrement, jamais
                # avant (même garde-fou que LogicEditorWidget côté Python,
                # voir widgets/block_card.py même correctif).
                if editor.pending_imports:
                    from ..graph_compiler import ensure_includes_in_file
                    ensure_includes_in_file(fn.source_file, editor.pending_imports)

            def _on_write_done(_result):
                rel = fn.source_file.relative_to(self.project_root) if self.project_root else fn.source_file
                self.log(tf("widgets/native_cpp_builder_dialog.py:r:726:25", fn.name, rel))
                self._rescan_async()
                dlg.close()

            def _on_write_error(exc):
                status_lbl.set_label(tf("widgets/native_cpp_builder_dialog.py:735:39", type(exc).__name__, exc))

            run_async(_work, on_done=_on_write_done, on_error=_on_write_error)

        btn_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:741:37"))
        btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/native_cpp_builder_dialog.py:744:35"))
        btn_save.add_css_class("suggested-action")
        btn_save.connect("clicked", _on_save)
        btn_row.append(btn_cancel)
        btn_row.append(btn_save)
        outer.append(btn_row)

        dlg.set_child(outer)
        dlg.present()

    # ── Compilation (§72, réutilise CCompilerDialog — §4) ──────────────────
    def _open_compiler(self, fn: NativeFunctionSchema):
        from .c_compiler_dialog import CCompilerDialog
        try:
            full_code = fn.source_file.read_text(encoding="utf-8", errors="replace")
        except Exception:
            full_code = fn.code
        CCompilerDialog(
            self, get_config=self.get_config, terminal_log_cb=self.log,
            get_project_root_cb=lambda: self.project_root,
            initial_code=full_code, default_filename=fn.source_file.stem,
        ).present()
