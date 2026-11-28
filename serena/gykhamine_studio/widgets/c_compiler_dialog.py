"""Module généré automatiquement depuis widgets.py - Classe CCompilerDialog"""
from ..i18n import tf
"""Module généré automatiquement depuis gy.py"""
import os, sys, re, subprocess, threading, shutil, json, zipfile, csv, tempfile
from ..ui_icons import tab_label_box
from pathlib import Path
from datetime import datetime
import gi
from ..i18n import t
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GtkSource
from ..config import global_log, DEFAULT_CONFIG, VERSION, set_margins, apply_dark_source_scheme, bind_window_close_controls, _install_failsafe_close_bar
from ..async_utils import run_async
from ..parser import parse_blocks
from ..ai_engine import BlockAIEngine, AIModificationDialog, LlamaSetupDialog, LogAnalyzerDialog, AICmdGeneratorDialog, BusinessProcessDialog, _ChatView
from ..terminal_tty import NativeTtyTerminal
from ..database import load_config, save_config, memory_record, add_recent_project, get_recent_projects, is_port_in_use, find_free_port, kill_process_on_port, _get_db_path, log_to_file, get_cached_process, save_process_to_cache
from .tab_button import TabButton
from .nocode.syntax_palette import colorier_tampon

#  WIDGETS
# ═══════════════════════════════════════════════════════════════════════
TYPE_ICONS = {"import": "📦", "class": "🏛", "function": "⚡", "separator": "─", "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐", "django_block": "🧩", "style": "🎨", "style_rule": "🎨", "script": "⚙️", "script_block": "⚡", "c_block": "⚙️"}



class CCompilerDialog(Gtk.Window):
    def __init__(self, parent, get_config, terminal_log_cb, get_project_root_cb=None, initial_code=None, default_filename=None, get_c_blocks_cb=None, get_full_file_cb=None):
        super().__init__()
        self.set_title(t("widgets/c_compiler_dialog.py:27:24"))
        self.set_transient_for(parent)
        self.set_default_size(880, 800)
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        # Plein écran, comme toutes les autres fenêtres de l'app.
        self.maximize()
        self.get_config = get_config
        self.terminal_log = terminal_log_cb
        self.get_project_root_cb = get_project_root_cb
        # Callback optionnel fourni par l'éditeur de blocs : renvoie la liste
        # des blocs de type "c_block" du fichier actuellement ouvert (gardé
        # pour compatibilité, plus utilisé par le bouton "Ouvrir" ci-dessous).
        self.get_c_blocks_cb = get_c_blocks_cb
        # Callback optionnel : renvoie (code, nom_par_défaut) pour le fichier
        # ENTIER actuellement ouvert dans l'éditeur de blocs. C'est celui-ci
        # que le bouton "📂 Ouvrir" utilise — ce bouton concerne tout le
        # fichier, jamais un bloc isolé.
        self.get_full_file_cb = get_full_file_cb
        self.current_output_file = None
        self.ai_engine = BlockAIEngine(config_getter=self.get_config, log_callback=self.terminal_log)
        
        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        outer_content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        outer_content.set_vexpand(True)
        _root_box.append(outer_content)

        # ── Barre d'onglets : plusieurs sources C/C++ ouvertes en parallèle,
        # pour ne plus perdre le code en cours en en ouvrant un autre depuis
        # l'éditeur de blocs (meilleure UX).
        self._tabs = {}            # tab_id -> {"code": str, "filename": str, "btn": TabButton}
        self._active_tab_id = None
        self._next_tab_id = 1
        tabs_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        tabs_row.add_css_class("tab-bar")
        set_margins(tabs_row, 4)
        self._tab_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=2)
        self._tab_bar.set_hexpand(True)
        tabs_row.append(self._tab_bar)
        btn_new_tab = Gtk.Button(icon_name="list-add-symbolic")
        btn_new_tab.set_tooltip_text(t("widgets/c_compiler_dialog.py:73:38"))
        btn_new_tab.add_css_class("toolbar-btn")
        btn_new_tab.connect("clicked", lambda *_: self._new_tab())
        tabs_row.append(btn_new_tab)
        outer_content.append(tabs_row)
        outer_content.append(Gtk.Separator())

        # ── Onglets de vue : Éditeur / Compilateur / IA ───────────────────
        # Auparavant, l'éditeur de code, les options de compilation, la
        # sortie de compilation et le chat IA étaient tous empilés dans une
        # seule longue colonne défilante — on sépare ici en 3 sections
        # dédiées (même pattern Gtk.Notebook que widgets/crypto_dialog.py),
        # plus lisible, et où chaque section peut occuper tout l'espace
        # disponible plutôt que de se disputer une hauteur fixe.
        self.notebook = Gtk.Notebook()
        self.notebook.set_vexpand(True)
        self.notebook.set_hexpand(True)
        outer_content.append(self.notebook)

        # ── Onglet ÉDITEUR ─────────────────────────────────────────────
        page_editor = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(page_editor, 16)

        editor_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        editor_header.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:92:43"), css_classes=["heading"], xalign=0))
        btn_open = Gtk.Button(icon_name="document-edit-symbolic")
        btn_open.set_tooltip_text(t("widgets/c_compiler_dialog.py:95:35"))
        btn_open.connect("clicked", self._on_open_from_editor)
        editor_header.append(btn_open)
        page_editor.append(editor_header)

        self.scrolled = Gtk.ScrolledWindow()
        # L'éditeur a maintenant son propre onglet : il peut occuper toute la
        # hauteur disponible (plus besoin de la hauteur fixe qu'imposait
        # l'ancienne colonne unique partagée avec compilateur/log/chat IA).
        self.scrolled.set_vexpand(True)
        self.text_view = GtkSource.View()
        self.text_view.set_monospace(True)
        self.text_view.set_wrap_mode(Gtk.WrapMode.NONE)
        self.text_view.set_show_line_numbers(True)
        self.text_view.set_highlight_current_line(True)
        self.text_view.add_css_class("code-editor")

        self.buf_c = GtkSource.Buffer()
        lang_c = GtkSource.LanguageManager.get_default().get_language("c")
        if lang_c: self.buf_c.set_language(lang_c)
        apply_dark_source_scheme(self.buf_c)
        colorier_tampon(self.buf_c, "c")
        self.buf_c.set_text(initial_code if initial_code is not None else t("widgets/c_compiler_dialog.py:g:121:74"))
        self.text_view.set_buffer(self.buf_c)
        self.scrolled.set_child(self.text_view)
        page_editor.append(self.scrolled)

        self.notebook.append_page(page_editor, tab_label_box("document-edit-symbolic", t("widgets/c_compiler_dialog.py:g:126:87")))

        # ── Onglet COMPILATEUR ─────────────────────────────────────────
        page_compiler = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(page_compiler, 16)

        compile_header = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.combo_type = Gtk.ComboBoxText()
        self.combo_type.append_text("Executable (.out)")
        self.combo_type.append_text("Shared Library (.so)")
        self.combo_type.append_text("Kernel Module (.ko - gcc only)")
        self.combo_type.set_active(0)
        compile_header.append(self.combo_type)

        btn_compile = Gtk.Button( css_classes=["suggested-action"], icon_name="list-add-symbolic")
        btn_compile.set_tooltip_text(t("widgets/c_compiler_dialog.py:106:40"))
        btn_compile.connect("clicked", self._on_compile)
        compile_header.append(btn_compile)

        btn_optimize = Gtk.Button(icon_name="list-add-symbolic")
        btn_optimize.set_tooltip_text(t("widgets/c_compiler_dialog.py:110:41"))
        btn_optimize.add_css_class("ctrl-btn-warn")
        btn_optimize.connect("clicked", self._on_optimize_cpp)
        compile_header.append(btn_optimize)

        page_compiler.append(compile_header)

        # Destination : dossier (relatif au projet) + nom de fichier — valables pour
        # les deux compilateurs (gcc ou g++, choisis automatiquement selon le code).
        dest_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        dest_box.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:120:41"), xalign=0))
        self.entry_folder = Gtk.Entry()
        self.entry_folder.set_text("build_c")
        self.entry_folder.set_tooltip_text(t("widgets/c_compiler_dialog.py:123:44"))
        self.entry_folder.set_hexpand(True)
        dest_box.append(self.entry_folder)
        dest_box.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:126:41"), xalign=0))
        self.entry_filename = Gtk.Entry()
        self.entry_filename.set_text(default_filename or "gy_c")
        self.entry_filename.set_tooltip_text(t("widgets/c_compiler_dialog.py:129:46"))
        self.entry_filename.set_hexpand(True)
        dest_box.append(self.entry_filename)
        page_compiler.append(dest_box)

        # Premier onglet fichier — placé ici (après entry_filename) pour que
        # _activate_tab -> entry_filename.set_text() trouve le widget deja cree.
        self._create_tab(
            name=default_filename or "gy_c",
            code=self.buf_c.get_text(self.buf_c.get_start_iter(), self.buf_c.get_end_iter(), True),
            activate=True,
        )

        page_compiler.append(Gtk.Separator())

        page_compiler.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:169:40"), xalign=0))
        self.log_view = Gtk.TextView()
        self.log_view.set_editable(False)
        self.log_view.set_monospace(True)
        self.log_view.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self.log_view.add_css_class("log-view")
        log_scroll = Gtk.ScrolledWindow()
        # Comme pour l'éditeur : plus de hauteur fixe, ce log a maintenant
        # tout l'espace restant de son propre onglet.
        log_scroll.set_vexpand(True)
        log_scroll.set_child(self.log_view)
        page_compiler.append(log_scroll)

        self.notebook.append_page(page_compiler, tab_label_box("applications-engineering-symbolic", "Compilateur"))

        # ── Onglet IA ──────────────────────────────────────────────────
        # Assistant IA du compilateur : même fil de conversation (bulles + saisie en
        # bas) que l'Analyseur de Logs / l'Élaborateur, pour que toute interaction
        # avec l'IA — édition de bloc, logs, processus métier, C/C++ — se ressemble.
        page_ia = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(page_ia, 16)
        page_ia.append(Gtk.Label(label=t("widgets/c_compiler_dialog.py:183:40"), xalign=0, css_classes=["heading"]))
        self.ai_chat = _ChatView(
            placeholder=t("widgets/c_compiler_dialog.py:r:204:24"),
            on_send=self._on_ai_chat_send,
        )
        # Comme pour les deux autres onglets : plus de hauteur fixe, le chat
        # occupe tout l'espace disponible de son propre onglet.
        self.ai_chat.set_vexpand(True)
        _buf = self.text_view.get_buffer
        self.ai_chat.set_deeper(
            lambda: [("Code C/C++ de l'éditeur", _buf().get_text(_buf().get_start_iter(), _buf().get_end_iter(), True))],
            lambda code: _buf().set_text(code), self.ai_engine)
        page_ia.append(self.ai_chat)
        self.ai_chat.add_message(
            t("widgets/c_compiler_dialog.py:g:215:12"),
            sender="ai", label=t("widgets/c_compiler_dialog.py:194:32")
        )

        self._page_idx_ia = self.notebook.append_page(page_ia, tab_label_box("system-run-symbolic", "IA"))


    def _on_open_from_editor(self, button):
        # Ce bouton concerne TOUT LE FICHIER, jamais un bloc isolé : on charge
        # directement le contenu entier du fichier actuellement ouvert dans
        # l'éditeur de blocs (mono ou blocs concaténés), dans un nouvel onglet,
        # sans écraser les onglets déjà ouverts.
        if not self.get_full_file_cb:
            self._log(t("widgets/c_compiler_dialog.py:r:229:22"))
            return
        result = self.get_full_file_cb()
        if not result:
            self._log(t("widgets/c_compiler_dialog.py:r:233:22"))
            return
        code, name = result
        self._create_tab(name=name, code=code, activate=True)
        self._log(tf("widgets/c_compiler_dialog.py:r:237:18", name))

    # ── ONGLETS ──────────────────────────────────────────────────────
    def _sync_active_tab_from_buffer(self):
        """Recopie le contenu actuel de l'éditeur/nom de fichier dans l'onglet actif avant de basculer."""
        if self._active_tab_id is None or self._active_tab_id not in self._tabs:
            return
        tab = self._tabs[self._active_tab_id]
        tab["code"] = self.buf_c.get_text(self.buf_c.get_start_iter(), self.buf_c.get_end_iter(), True)
        tab["filename"] = self.entry_filename.get_text().strip() or tab["filename"]

    def _create_tab(self, name, code, activate=True):
        tab_id = self._next_tab_id
        self._next_tab_id += 1
        pseudo_path = f"{name}.c"
        tab_btn = TabButton(pseudo_path, self._close_tab, lambda _p, tid=tab_id: self._activate_tab(tid))
        self._tabs[tab_id] = {"code": code, "filename": name, "btn": tab_btn}
        self._tab_bar.append(tab_btn)
        if activate:
            self._activate_tab(tab_id)
        return tab_id

    def _new_tab(self, *_):
        self._sync_active_tab_from_buffer()
        self._create_tab(
            name="gy_c",
            code="// Nouveau fichier\n#include <stdio.h>\nint main() {\nprintf(\"Hello from Gykhamine!\\n\");\nreturn 0;\n}",
            activate=True,
        )

    def _activate_tab(self, tab_id):
        if tab_id == self._active_tab_id or tab_id not in self._tabs:
            return
        # Sauvegarde le contenu de l'onglet qu'on quitte avant de basculer
        self._sync_active_tab_from_buffer()
        self._active_tab_id = tab_id
        tab = self._tabs[tab_id]
        lang_key = "cpp" if any(kw in tab["code"] for kw in ["std::", "#include <iostream>", "class ", "namespace "]) else "c"
        lang = GtkSource.LanguageManager.get_default().get_language(lang_key)
        if lang:
            self.buf_c.set_language(lang)
        self.buf_c.set_text(tab["code"])
        self.entry_filename.set_text(tab["filename"])
        for tid, t in self._tabs.items():
            t["btn"].set_active(tid == tab_id)

    def _close_tab(self, pseudo_path):
        # Retrouve le tab_id correspondant au bouton fermé
        tab_id = None
        for tid, t in self._tabs.items():
            if t["btn"].file_path == pseudo_path:
                tab_id = tid
                break
        if tab_id is None:
            return
        was_active = (tab_id == self._active_tab_id)
        btn = self._tabs[tab_id]["btn"]
        self._tab_bar.remove(btn)
        del self._tabs[tab_id]
        if not self._tabs:
            # Toujours garder au moins un onglet ouvert
            self._active_tab_id = None
            self._create_tab(name="gy_c", code="", activate=True)
            return
        if was_active:
            self._active_tab_id = None
            self._activate_tab(next(iter(self._tabs)))

    def _log(self, text):
        buf = self.log_view.get_buffer()
        buf.insert(buf.get_end_iter(), f"{text}\n")
        adj = self.log_view.get_parent().get_vadjustment()
        adj.set_value(adj.get_upper())

    def _on_optimize_cpp(self, *_):
        # Le bouton "Optimiser" ne fait plus surgir de popup isolé : il bascule
        # sur l'onglet IA et ramène le focus sur le fil de conversation,
        # cohérent avec l'Analyseur de Logs / l'Élaborateur.
        code = self.text_view.get_buffer().get_text(self.text_view.get_buffer().get_start_iter(), self.text_view.get_buffer().get_end_iter(), True)
        if not code.strip():
            self._log(t("widgets/c_compiler_dialog.py:r:317:22"))
            return
        self.notebook.set_current_page(self._page_idx_ia)
        self.ai_chat.entry.grab_focus()

    def _on_ai_chat_send(self, message: str):
        buf_c = self.text_view.get_buffer()
        code = buf_c.get_text(buf_c.get_start_iter(), buf_c.get_end_iter(), True)
        if not code.strip():
            self.ai_chat.add_message(t("widgets/c_compiler_dialog.py:g:326:37"), sender="ai", label=t("widgets/c_compiler_dialog.py:301:102"))
            return

        intent = message.strip() or t("widgets/c_compiler_dialog.py:v:329:36")
        self.ai_chat.add_message(message if message.strip() else t("widgets/c_compiler_dialog.py:g:330:65"), sender="user")
        self.ai_chat.set_busy(True)
        self._log(t("widgets/c_compiler_dialog.py:r:332:18"))

        # Appel IA (potentiellement long) sur un thread d'arrière-plan
        # (async_utils.run_async) — `_work` ne touche plus aucun widget
        # directement (contrairement à l'ancien threading.Thread manuel qui
        # appelait self._log depuis le thread de fond pour la branche
        # « cache » : GTK n'est pas thread-safe, toute mise à jour se fait
        # maintenant uniquement dans on_done/on_error).
        def _work():
            # Clé de cache : les 200 premiers chars du code suffisent à
            # discriminer deux fonctions différentes, et l'intent qualifie
            # la nature de l'optimisation demandée. Comme pour l'Analyseur,
            # on évite de hasher 10k de lignes de code.
            cache_key = f"[cpp_optimize] {code[:200]}|{intent}"
            cached = get_cached_process(cache_key)
            if cached:
                return cache_key, cached["json_content"], True
            result = self.ai_engine.process_modification("c_block", code, intent, mode="cpp_optimize")
            if result:
                save_process_to_cache(cache_key, result, role_type="cpp_optimize")
            return cache_key, result, False

        def _on_done(res):
            cache_key, result, from_cache = res
            if from_cache:
                self._log(t("widgets/c_compiler_dialog.py:r:357:26"))
            elif result:
                self._log(t("widgets/c_compiler_dialog.py:r:359:26"))
            if result:
                buf_c.set_text(result)
                self.ai_chat.add_message(t("widgets/c_compiler_dialog.py:g:362:41"), sender="ai", label=t("widgets/c_compiler_dialog.py:327:119"),
                                          intent_key=cache_key, cache_type="process")
                self._log(t("widgets/c_compiler_dialog.py:r:364:26"))
            else:
                self.ai_chat.add_message(t("widgets/c_compiler_dialog.py:g:366:41"), sender="ai", label=t("widgets/c_compiler_dialog.py:334:109"))
                self._log(t("widgets/c_compiler_dialog.py:r:367:26"))
            self.ai_chat.set_busy(False)

        def _on_error(exc):
            self.ai_chat.add_message(tf("widgets/c_compiler_dialog.py:g:370:37", exc), sender="ai")
            self._log(tf("widgets/c_compiler_dialog.py:r:372:22", exc))
            self.ai_chat.set_busy(False)

        run_async(_work, on_done=_on_done, on_error=_on_error)

    def _on_compile(self, *_):
        code = self.text_view.get_buffer().get_text(self.text_view.get_buffer().get_start_iter(), self.text_view.get_buffer().get_end_iter(), True)
        if not code.strip():
            self._log(t("widgets/c_compiler_dialog.py:r:380:22"))
            return

        import tempfile

        # Détection basique du langage C++
        is_cpp = any(kw in code for kw in ["#include <iostream>", "std::", "class ", "namespace ", "#include <vector>"])

        # Si c'est du C++, on utilise .cpp, sinon .c
        suffix = ".cpp" if is_cpp else ".c"

        # Compilation directement dans le dossier choisi par l'utilisateur, à
        # l'intérieur du projet courant — plus dans /tmp : le livrable reste avec
        # le projet et l'explorateur le voit. Valable pour gcc comme pour g++.
        project_root = self.get_project_root_cb() if self.get_project_root_cb else None
        folder_name = (self.entry_folder.get_text().strip() or "build_c").strip("/")
        base_name = re.sub(r"[^a-zA-Z0-9_\-.]", "_", self.entry_filename.get_text().strip() or "gy_c")

        output_type = self.combo_type.get_active()
        out_ext = ".out"
        compiler_flags = []
        # Choix du compilateur
        compiler = "g++" if is_cpp else "gcc"

        if output_type == 1:
            out_ext = ".so"
            # -fPIC est nécessaire pour les bibliothèques partagées dans les deux langages
            compiler_flags = ["-shared", "-fPIC"]
        elif output_type == 2:
            out_ext = ".ko"
            # Les modules kernel sont généralement en C pur, mais on laisse l'option
            compiler_flags = ["-c"]
            if is_cpp:
                self._log(t("widgets/c_compiler_dialog.py:r:413:26"))

        if not project_root:
            self._log(t("widgets/c_compiler_dialog.py:r:416:22"))

        # Écriture du fichier source PUIS invocation de gcc/g++ (potentiellement
        # longue) : exécutées sur un thread d'arrière-plan (async_utils.run_async)
        # — ne doit jamais geler l'interface pendant la compilation.
        def _work():
            if project_root:
                build_dir = Path(project_root) / folder_name
                build_dir.mkdir(parents=True, exist_ok=True)
                src_path = str(build_dir / f"{base_name}{suffix}")
                with open(src_path, 'w', encoding="utf-8") as f:
                    f.write(code)
            else:
                fd, src_path = tempfile.mkstemp(prefix=f"{base_name}_", suffix=suffix)
                with os.fdopen(fd, 'w') as f:
                    f.write(code)

            # Nom du fichier de sortie
            out_path = src_path.replace(suffix, out_ext)

            cmd = [compiler] + compiler_flags + [src_path, "-o", out_path]
            # Ajout des bibliothèques standards si nécessaire
            if output_type == 1:
                cmd.append("-lm")  # Math library

            proc = subprocess.run(cmd, capture_output=True, text=True)
            return out_path, cmd, proc

        def _on_done(result):
            out_path, cmd, proc = result
            self.current_output_file = out_path
            self._log(f"▶ Compilation ({compiler}): {' '.join(cmd)}")
            if proc.returncode == 0:
                self._log(tf("widgets/c_compiler_dialog.py:r:449:26", out_path))
                if project_root:
                    self._log(tf("widgets/c_compiler_dialog.py:r:451:30", Path(out_path).name))
                else:
                    self._log(t("widgets/c_compiler_dialog.py:r:453:30"))
            else:
                self._log(t("widgets/c_compiler_dialog.py:r:455:26"))
                self._log(proc.stderr)

        def _on_error(exc):
            self._log(tf("widgets/c_compiler_dialog.py:r:459:22", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)


