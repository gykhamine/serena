"""project_generator — Mode Projet IA.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
import re, threading
from ..ui_icons import tab_label_box
from pathlib import Path
import gi
from ..i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, GtkSource, Gio
from ..config import (
    set_margins, apply_dark_source_scheme, bind_window_close_controls, _install_failsafe_close_bar,
)
from ..async_utils import run_async

from .inference import _moteur_inference_appel
from .chat_view import _ChatView


# ═══════════════════════════════════════════════════════════════════════

# ═══════════════════════════════════════════════════════════════════════
#  MODE PROJET — Générateur multi-fichiers IA
# ═══════════════════════════════════════════════════════════════════════

class ProjectGeneratorDialog(Gtk.Window):
    """
    Mode Projet : l'IA génère une réponse contenant PLUSIEURS fichiers.
    Chaque fichier est délimité par un en-tête de la forme :
        ### chemin/vers/fichier.py
    suivi d'un bloc de code entre ``` ... ```.

    On parse la réponse, on liste les fichiers détectés, l'utilisateur
    confirme, et on crée les fichiers dans le dossier de destination.
    """

    _VALID_EXTENSIONS = {
        '.py', '.html', '.js', '.jsx', '.ts', '.tsx', '.css', '.scss',
        '.sh', '.bash', '.c', '.cpp', '.h', '.hpp', '.json', '.yaml',
        '.yml', '.txt', '.md', '.env', '.cfg', '.ini', '.sql',
        'Makefile', 'Dockerfile', '.gitignore', '.htaccess',
    }

    # Patterns pour détecter les en-têtes de fichiers dans la réponse IA
    _FILENAME_PATTERNS = [
        re.compile(r'^#{1,3}\s+([^\s`*\n][^\n]*)$', re.MULTILINE),
        re.compile(
            r'^\*{1,2}([^*\n]+\.(?:py|html|js|jsx|ts|tsx|css|scss|sh|bash|c|cpp|h|hpp|json|yaml|yml|txt|md|env|cfg|ini|sql))\*{1,2}',
            re.MULTILINE | re.IGNORECASE,
        ),
        re.compile(
            r'^`([^`\n]+\.(?:py|html|js|jsx|ts|tsx|css|scss|sh|bash|c|cpp|h|hpp|json|yaml|yml|txt|md|env|cfg|ini|sql))`',
            re.MULTILINE | re.IGNORECASE,
        ),
        re.compile(r'^(?:Fichier|File|fichier|file)\s*:\s*([^\s\n][^\n]*)$', re.MULTILINE | re.IGNORECASE),
    ]

    def __init__(self, parent, ai_engine, log_callback, project_root=None):
        super().__init__()
        self.set_title(t("ai_engine.py:2963:24"))
        self.set_transient_for(parent)
        self.set_default_size(1100, 820)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.ai_engine = ai_engine
        self.log_callback = log_callback
        self.project_root = project_root
        self._last_raw_response = ""
        self._parsed_files = []
        self._import_dialog = None  # Pour gérer les imports de fichiers

        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)

        # ── 3 onglets : Interface IA | Fichiers détectés | Aperçu (comme les autres interfaces IA) ──
        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        notebook.set_hexpand(True)
        notebook.set_tab_pos(Gtk.PositionType.TOP)
        self._nb = notebook

        # ── Zone haute : fil de chat + sélecteur de destination ──
        top_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(top_box, 12)

        # En-tête
        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lbl_title = Gtk.Label(label=t("ai_engine.py:2999:37"), xalign=0)
        lbl_title.add_css_class("heading")
        hdr.append(lbl_title)
        hdr.append(Gtk.Box(hexpand=True))

        lbl_dest = Gtk.Label(label=t("ai_engine.py:3004:36"), xalign=1)
        lbl_dest.add_css_class("dim-label")
        self.entry_dest = Gtk.Entry()
        self.entry_dest.set_placeholder_text(t("ai_engine.py:3007:46"))
        self.entry_dest.set_width_chars(32)
        if project_root:
            self.entry_dest.set_text(str(project_root))
        btn_browse = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse.set_tooltip_text(t("ai_engine.py:3012:37"))
        btn_browse.connect("clicked", self._browse_dest)
        hdr.append(lbl_dest)
        hdr.append(self.entry_dest)
        hdr.append(btn_browse)
        top_box.append(hdr)
        top_box.append(Gtk.Separator())

        self.chat = _ChatView(
            placeholder=t("ai_engine/project_generator.py:r:119:24"),
            on_send=self._on_generate,
        )
        self.chat.set_vexpand(True)
        top_box.append(self.chat)
        # Deeper mode multi (20/09/2026, ordre explicite) : plusieurs sélections/copies
        # faites sur une IA web deviennent chacune un fichier potentiel du Mode Projet.
        # Améliorations (20/09/2026 extension) : support complet du Mode Projet avec fichiers
        # du projet, zipage, et import avec détection du type de mise à jour.
        self.chat.set_deeper(lambda: [(f["path"], f["code"]) for f in self._parsed_files],
                              self._on_deeper_files, self.ai_engine, multi=True,
                              project_root=lambda: self.entry_dest.get_text().strip() or None,  # dossier de destination courant
                              get_project_files=lambda: [(f["path"], f["code"]) for f in self._parsed_files] if self._parsed_files else [],
                              on_download_project=self._handle_project_download,
                              on_open_file=self._open_in_editor)
        self.chat.add_message(
            t("ai_engine/project_generator.py:g:135:12"),
            sender="ai", label=t("ai_engine.py:3032:32"),
        )

        notebook.append_page(top_box, tab_label_box("user-available-symbolic", "Interface IA"))
        notebook.set_current_page(0)  # ouvrir sur l'interface IA par défaut

        # ── Zone basse : liste + prévisualisation ──
        bottom_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(bottom_box, 12)

        lbl_files = Gtk.Label(label=t("ai_engine.py:3042:37"), xalign=0)
        lbl_files.add_css_class("dim-label")
        bottom_box.append(lbl_files)

        # Liste (cases à cocher)
        list_scroll = Gtk.ScrolledWindow()
        list_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        list_scroll.set_vexpand(True)
        self._files_list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(self._files_list_box, 6)
        list_scroll.set_child(self._files_list_box)
        bottom_box.append(list_scroll)
        notebook.append_page(bottom_box, tab_label_box("folder-symbolic", t("ai_engine/project_generator.py:g:162:74")))

        # Prévisualisation / édition
        preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self._preview_label = Gtk.Label(label=t("ai_engine.py:3062:47"), xalign=0)
        self._preview_label.add_css_class("dim-label")
        preview_box.append(self._preview_label)

        preview_scroll = Gtk.ScrolledWindow()
        preview_scroll.set_vexpand(True)
        preview_scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        self._preview_view = GtkSource.View()
        self._preview_view.set_editable(True)
        self._preview_view.set_monospace(True)
        self._preview_view.set_show_line_numbers(True)
        self._preview_view.set_highlight_current_line(True)
        self._preview_buf = GtkSource.Buffer()
        apply_dark_source_scheme(self._preview_buf)
        self._preview_view.set_buffer(self._preview_buf)
        self._active_preview_idx = -1
        # Connecte le signal changed pour sync le code édité vers _parsed_files
        self._preview_buf.connect("changed", self._on_preview_edited)
        preview_scroll.set_child(self._preview_view)
        preview_box.append(preview_scroll)

        notebook.append_page(preview_box, tab_label_box("document-edit-symbolic", t("ai_engine/project_generator.py:g:187:82")))
        content.append(notebook)

        # Barre d'actions
        action_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        action_bar.set_margin_top(8)

        self._lbl_count = Gtk.Label(label=t("ai_engine.py:3092:43"))
        self._lbl_count.add_css_class("dim-label")
        self._lbl_count.set_hexpand(True)
        self._lbl_count.set_xalign(0)
        action_bar.append(self._lbl_count)

        btn_sel_all = Gtk.Button(icon_name="edit-select-all-symbolic")
        btn_sel_all.set_tooltip_text(t("ai_engine.py:3098:40"))
        btn_sel_all.add_css_class("ctrl-btn")
        btn_sel_all.connect("clicked", lambda *_: self._toggle_all(True))
        action_bar.append(btn_sel_all)

        btn_desel_all = Gtk.Button(icon_name="edit-clear-all-symbolic")
        btn_desel_all.set_tooltip_text(t("ai_engine.py:3103:42"))
        btn_desel_all.add_css_class("ctrl-btn")
        btn_desel_all.connect("clicked", lambda *_: self._toggle_all(False))
        action_bar.append(btn_desel_all)

        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("ai_engine.py:3108:39"))
        btn_cancel.connect("clicked", lambda *_: self.destroy())
        action_bar.append(btn_cancel)

        self.btn_write = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=t("ai_engine.py:3112:43"))
        self.btn_write.add_css_class("suggested-action")
        self.btn_write.set_sensitive(False)
        self.btn_write.connect("clicked", self._on_write_files)
        action_bar.append(self.btn_write)

        set_margins(action_bar, 12)
        content.append(action_bar)  # sous les onglets : toujours visible

    # ── Navigation dossier ────────────────────────────────────────────
    def _browse_dest(self, *_):
        Gtk.FileDialog(title=t("ai_engine.py:3124:30")).select_folder(
            self.get_root(), None, self._on_dest_selected
        )

    def _on_dest_selected(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
            if folder:
                self.entry_dest.set_text(folder.get_path())
        except Exception:
            signaler_erreur()

    # ── Génération IA ─────────────────────────────────────────────────
    def _on_generate(self, description: str):
        description = description.strip()
        if not description:
            return

        self.chat.add_message(description, sender="user")
        self.chat.set_busy(True)
        self._clear_file_list()

        system_prompt = (
            "Tu es un générateur de projet complet. "
            "Pour CHAQUE fichier du projet, tu DOIS écrire une ligne d'en-tête de la forme :\n"
            "### chemin/relatif/au/projet/fichier.ext\n"
            "immédiatement suivi d'un bloc de code :\n"
            "```lang\n<code complet du fichier>\n```\n"
            "Ne mets AUCUN texte entre le nom de fichier et le bloc de code. "
            "Génère tous les fichiers nécessaires pour un projet fonctionnel."
        )

        def _thread():
            cfg = self.ai_engine.get_config()
            payload = {
                "model": "qwen2.5-coder",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": description},
                ],
                "temperature": 0.2,
                "repeat_penalty": 1.15,
                "frequency_penalty": 0.3,
                "presence_penalty": 0.2,
                "top_p": 0.9,
                "max_tokens": 8192,
                "stream": False,
            }
            try:
                GLib.idle_add(self.log_callback, t("ai_engine/project_generator.py:r:273:49"))
                resp = _moteur_inference_appel(cfg, payload)
                if resp.status_code == 200:
                    raw = resp.json()["choices"][0]["message"]["content"]
                    raw = self.ai_engine._collapse_repetitions(raw)
                    GLib.idle_add(self._on_response_received, raw)
                else:
                    GLib.idle_add(self.log_callback, tf("ai_engine/project_generator.py:r:280:53", resp.status_code))
                    GLib.idle_add(lambda: self.chat.add_message(t("ai_engine/project_generator.py:g:285:64"), "ai", t("ai_engine/project_generator.py:g:281:116")))
                    GLib.idle_add(lambda: self.chat.set_busy(False))
            except Exception as e:
                GLib.idle_add(self.log_callback, f"❌ Exception IA : {e}")
                GLib.idle_add(lambda: self.chat.add_message(f"❌ Exception : {e}", "ai", t("ai_engine/project_generator.py:g:285:90")))
                GLib.idle_add(lambda: self.chat.set_busy(False))

        threading.Thread(target=_thread, daemon=True).start()

    # ── Parsing ───────────────────────────────────────────────────────
    def _parse_project_response(self, text: str) -> list:
        """
        Extrait tous les blocs de code de la réponse IA.
        - Les paths sont OPTIONNELS : si un en-tête de fichier précède un bloc,
          il est utilisé comme nom. Sinon, un nom est généré automatiquement
          depuis le langage du bloc (ex: fichier_1.py, fichier_2.js).
        - Tous les blocs ``` sont récupérés, avec ou sans en-tête.
        """
        results = []

        # Étape 1 : collecter tous les en-têtes de fichiers avec leur position
        header_map = {}  # pos_fin_header -> fname
        for pat in self._FILENAME_PATTERNS:
            for m in pat.finditer(text):
                raw_name = m.group(1).strip().strip('`*').strip()
                suffix = Path(raw_name).suffix.lower() or Path(raw_name).name
                if suffix not in self._VALID_EXTENSIONS and Path(raw_name).name not in self._VALID_EXTENSIONS:
                    continue
                if len(raw_name) > 200 or '\n' in raw_name:
                    continue
                header_map[m.end()] = (m.start(), raw_name)

        # Étape 2 : collecter tous les blocs de code ```lang\n...```
        lang_to_ext = {
            "python": ".py", "py": ".py",
            "javascript": ".js", "js": ".js",
            "typescript": ".ts", "ts": ".ts",
            "html": ".html", "css": ".css",
            "bash": ".sh", "sh": ".sh",
            "sql": ".sql", "json": ".json",
            "yaml": ".yaml", "yml": ".yaml",
            "c": ".c", "cpp": ".cpp", "rust": ".rs",
            "go": ".go", "java": ".java", "php": ".php",
            "ruby": ".rb", "lua": ".lua", "swift": ".swift",
        }
        lang_counters = {}

        for m in re.finditer(r'```([a-zA-Z0-9+\-]*)[ \t]*\n([\s\S]*?)```', text):
            lang = m.group(1).strip().lower()
            code = m.group(2).strip()
            if not code:
                continue

            block_start = m.start()

            # Chercher si un en-tête précède ce bloc (dans les 300 chars avant)
            fname = None
            best_dist = 300
            for hend, (hstart, hname) in header_map.items():
                if hend <= block_start:
                    dist = block_start - hend
                    if dist < best_dist:
                        best_dist = dist
                        fname = hname

            if fname is None:
                # Générer un nom automatique depuis le langage
                ext = lang_to_ext.get(lang, ".txt" if not lang else f".{lang}")
                lang_counters[ext] = lang_counters.get(ext, 0) + 1
                n = lang_counters[ext]
                fname = f"fichier_{n}{ext}"

            results.append({"path": fname.lstrip('/'), "code": code})

        return results

    # ── Mise à jour UI ────────────────────────────────────────────────
    def _on_response_received(self, raw: str):
        self._last_raw_response = raw
        self.chat.set_busy(False)

        files = self._parse_project_response(raw)

        if files:
            n = len(files)
            self.chat.add_message(
                tf("ai_engine/project_generator.py:g:367:16", n),
                sender="ai", label=t("ai_engine.py:3268:36"),
            )
            self.log_callback(tf("ai_engine/project_generator.py:r:370:30", n))
            self._populate_file_list(files)
            self.btn_write.set_sensitive(True)
            self._nb.set_current_page(1)  # onglet Fichiers dès que la réponse est parsée
        else:
            self.chat.add_message(
                t("ai_engine/project_generator.py:g:380:16"),
                sender="ai", label=t("ai_engine.py:3280:36"),
            )
            self.log_callback(t("ai_engine/project_generator.py:r:379:30"))
            preview = raw[:600] + ("…" if len(raw) > 600 else "")
            self.chat.add_message(preview, sender="ai", label=t("ai_engine.py:3284:63"))

    # ── Deeper (mode multi) ──────────────────────────────────────────
    def _on_deeper_files(self, texts: list):
        """Captures Deeper (IA web) accumulées, envoyées en une fois : chaque texte est
        reparsé comme une réponse Mode Projet (### en-tête optionnel + ```code```, sinon
        nom auto) — réutilise _parse_project_response, jamais une seconde logique."""
        added = []
        for txt in texts:
            found = self._parse_project_response(txt)
            added += found or [{"path": f"deeper_{len(self._parsed_files) + len(added) + 1}.txt", "code": txt}]
        if added:
            self._populate_file_list(self._parsed_files + added)
            self.btn_write.set_sensitive(True)
            self._nb.set_current_page(1)
            self.log_callback(tf("ai_engine/project_generator.py:r:396:30", len(added)))

    # ── Liste de fichiers ─────────────────────────────────────────────
    def _clear_file_list(self):
        child = self._files_list_box.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self._files_list_box.remove(child)
            child = nxt
        self._parsed_files = []
        self._active_preview_idx = -1
        self._lbl_count.set_label(t("ai_engine.py:3295:35"))
        self.btn_write.set_sensitive(False)
        self._preview_buf.set_text("")
        self._preview_label.set_label(t("ai_engine.py:3298:39"))

    def _populate_file_list(self, files: list):
        self._clear_file_list()
        self._parsed_files = files
        self._lbl_count.set_label(tf("ai_engine.py:3304:36", len(files)))

        for idx, f in enumerate(files):
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            row.set_margin_top(2)
            row.set_margin_bottom(2)

            chk = Gtk.CheckButton()
            chk.set_active(True)
            f["check_btn"] = chk
            row.append(chk)

            btn_lbl = Gtk.Button(label=f["path"])
            btn_lbl.add_css_class("flat")
            btn_lbl.set_hexpand(True)
            btn_lbl.set_halign(Gtk.Align.START)
            btn_lbl.set_tooltip_text(f["path"])
            btn_lbl.connect("clicked", lambda _, i=idx: (self._preview_file(i), self._nb.set_current_page(2)))
            row.append(btn_lbl)

            self._files_list_box.append(row)

        if files:
            self._preview_file(0)

    def _preview_file(self, idx: int):
        # Sauvegarde le code édité dans le preview avant de changer de fichier
        if self._active_preview_idx >= 0 and self._active_preview_idx < len(self._parsed_files):
            buf = self._preview_buf
            self._parsed_files[self._active_preview_idx]["code"] = buf.get_text(
                buf.get_start_iter(), buf.get_end_iter(), True
            )

        if idx >= len(self._parsed_files):
            return
        self._active_preview_idx = idx
        f = self._parsed_files[idx]
        self._preview_label.set_label(f"📄 {f['path']}")

        lang_mgr = GtkSource.LanguageManager.get_default()
        ext_to_lang = {
            ".py": "python", ".html": "html", ".js": "js", ".jsx": "js",
            ".ts": "js", ".tsx": "js", ".css": "css", ".sh": "sh",
            ".bash": "sh", ".c": "c", ".cpp": "cpp", ".h": "c",
            ".hpp": "cpp", ".json": "json", ".yaml": "yaml", ".yml": "yaml",
            ".sql": "sql", ".md": "markdown",
        }
        ext = Path(f["path"]).suffix.lower()
        lang_id = ext_to_lang.get(ext)
        if lang_id:
            lang = lang_mgr.get_language(lang_id)
            if lang:
                self._preview_buf.set_language(lang)
        # Bloque le signal changed pendant le chargement pour éviter une boucle
        self._preview_buf.handler_block_by_func(self._on_preview_edited)
        self._preview_buf.set_text(f["code"])
        self._preview_buf.handler_unblock_by_func(self._on_preview_edited)

    def _on_preview_edited(self, buf):
        """Synchronise le code édité dans le preview vers _parsed_files en temps réel."""
        if self._active_preview_idx >= 0 and self._active_preview_idx < len(self._parsed_files):
            self._parsed_files[self._active_preview_idx]["code"] = buf.get_text(
                buf.get_start_iter(), buf.get_end_iter(), True
            )

    def _toggle_all(self, state: bool):
        for f in self._parsed_files:
            if "check_btn" in f:
                f["check_btn"].set_active(state)

    # ── Écriture sur disque ───────────────────────────────────────────
    def _on_write_files(self, *_):
        # Sauvegarde le preview courant avant d'écrire (touche des widgets
        # GTK : reste sur le thread principal, avant le lancement du thread
        # d'arrière-plan ci-dessous).
        if self._active_preview_idx >= 0 and self._active_preview_idx < len(self._parsed_files):
            buf = self._preview_buf
            self._parsed_files[self._active_preview_idx]["code"] = buf.get_text(
                buf.get_start_iter(), buf.get_end_iter(), True
            )

        dest_str = self.entry_dest.get_text().strip()
        if not dest_str:
            self.chat.add_message(
                t("ai_engine/project_generator.py:g:507:16"),
                sender="ai", label=t("ai_engine.py:3386:36"),
            )
            return

        dest_root = Path(dest_str)
        selected = [f for f in self._parsed_files if f.get("check_btn") and f["check_btn"].get_active()]
        if not selected:
            self.chat.add_message(t("ai_engine/project_generator.py:g:515:34"), sender="ai", label=t("ai_engine.py:3393:87"))
            return

        # Écriture sur disque (mkdir + éventuel renommage .bak + write_text
        # pour CHAQUE fichier sélectionné) — potentiellement lent sur un
        # "Mode Projet" à nombreux fichiers ou un disque réseau/lent : lancée
        # sur un thread d'arrière-plan (async_utils.run_async) pour ne
        # jamais geler l'interface, au lieu de l'ancienne boucle synchrone
        # directement dans ce gestionnaire de clic. `_snapshot` ne contient
        # que des données simples (chemins/texte), jamais de widget GTK.
        _snapshot = [{"path": f["path"], "code": f["code"]} for f in selected]
        self.btn_write.set_sensitive(False)
        self.log_callback(tf("ai_engine/project_generator.py:r:519:26", len(_snapshot)))

        def _work():
            created, replaced, errors = [], [], []
            for f in _snapshot:
                file_path = dest_root / f["path"]
                try:
                    file_path.parent.mkdir(parents=True, exist_ok=True)
                    if file_path.exists():
                        bak = file_path.with_suffix(file_path.suffix + ".bak")
                        file_path.rename(bak)
                        replaced.append(f["path"])
                    file_path.write_text(f["code"], encoding="utf-8")
                    created.append(f["path"])
                except Exception as e:
                    errors.append(f"{f['path']} : {e}")
            return created, replaced, errors

        def _on_done(result):
            created, replaced, errors = result
            self.btn_write.set_sensitive(True)

            lines = []
            if created:
                lines.append(tf("ai_engine/project_generator.py:r:543:29", len(created)))
                lines += [f"   • {p}" for p in created]
            if replaced:
                lines.append(tf("ai_engine/project_generator.py:r:546:29", len(replaced)))
                lines += [f"   • {p}" for p in replaced]
            if errors:
                lines.append(tf("ai_engine/project_generator.py:r:549:29", len(errors)))
                lines += [f"   • {e}" for e in errors]

            self.chat.add_message("\n".join(lines), sender="ai", label=t("ai_engine.py:3421:68"))
            self.log_callback(tf("ai_engine/project_generator.py:r:553:30", len(created), len(errors)))

        def _on_error(exc):
            self.btn_write.set_sensitive(True)
            self.chat.add_message(tf("ai_engine/project_generator.py:g:557:34", exc), sender="ai", label=t("ai_engine.py:3421:68"))
            self.log_callback(tf("ai_engine/project_generator.py:r:558:30", exc))

        run_async(_work, on_done=_on_done, on_error=_on_error)

    # ── Import de fichiers (Mode Projet étendu, Deeper web) ────────────
    def import_files_from_web(self, files_data: dict):
        """
        Importe des fichiers reçus d'une IA web (via Deeper Mode Projet).
        files_data : {"type": "complete"|"single", "name": str, "files": [(path, code), ...]}
        
        - type="complete" : remplacer tout le projet avec les fichiers fournis
        - type="single" : ajouter/remplacer UN fichier spécifique
        """
        if not self.project_root or not files_data:
            return
        
        import_type = files_data.get("type", "single")
        files_list = files_data.get("files", [])
        
        if import_type == "complete":
            self._import_complete_project(files_list)
        else:
            self._import_single_file(files_list)
    
    def _import_complete_project(self, files: list):
        """Importe une mise à jour complète du projet."""
        dest_root = Path(self.project_root)
        
        # Confirmation — non bloquante (Adw.MessageDialog + signal "response"),
        # comme le reste du projet (voir widgets/control_panel/postgres.py) :
        # aucun .run() (retiré de GTK4), le dialogue se ferme puis on revient
        # à l'interface principale, qui reste active pendant tout ce temps.
        dialog = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("ai_engine/project_generator.py:605:18"),
            body=tf("ai_engine/project_generator.py:g:593:17", len(files), dest_root),
        )
        dialog.add_response("cancel", t("ai_engine/project_generator.py:g:595:38"))
        dialog.add_response("import", "Importer")
        dialog.set_response_appearance("import", Adw.ResponseAppearance.DESTRUCTIVE)
        dialog.set_default_response("cancel")
        dialog.set_close_response("cancel")

        def _on_resp(d, response):
            d.close()
            if response != "import":
                self.log_callback(t("ai_engine/project_generator.py:r:604:34"))
                return

            # Écriture
            def _work():
                created, replaced, errors = [], [], []
                for fpath, code in files:
                    try:
                        full_path = dest_root / fpath
                        full_path.parent.mkdir(parents=True, exist_ok=True)
                        if full_path.exists():
                            bak = full_path.with_suffix(full_path.suffix + ".bak")
                            full_path.rename(bak)
                            replaced.append(fpath)
                        full_path.write_text(code, encoding="utf-8")
                        created.append(fpath)
                    except Exception as e:
                        errors.append(f"{fpath} : {e}")
                return created, replaced, errors

            def _on_done(result):
                created, replaced, errors = result
                msg = tf("ai_engine/project_generator.py:r:626:22", len(created))
                if replaced:
                    msg += tf("ai_engine/project_generator.py:v:628:27", len(replaced))
                if errors:
                    msg += tf("ai_engine/project_generator.py:v:630:27", len(errors))
                self.log_callback(msg)
                self.chat.add_message(msg, sender="ai", label=t("ai_engine/project_generator.py:643:59"))

            def _on_error(exc):
                self.log_callback(tf("ai_engine/project_generator.py:r:635:34", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        dialog.connect("response", _on_resp)
        dialog.present()
    
    def _import_single_file(self, files: list):
        """Importe ou crée UN fichier spécifique, avec détection de la destination."""
        if not files:
            return
        
        fpath, code = files[0]
        dest_root = Path(self.project_root)
        full_path = dest_root / fpath
        
        # Boîte de dialogue pour sélectionner le fichier cible
        file_dialog = Gtk.FileDialog(title=t("ai_engine/project_generator.py:660:44"))
        
        def _on_file_selected(dialog, result):
            try:
                target_file = dialog.open_finish(result)
                if target_file:
                    target_path = Path(target_file.get_path())
                    self._write_imported_file(target_path, code, fpath)
            except Exception:
                signaler_erreur()
        
        # Proposer le chemin détecté par défaut
        if full_path.exists():
            parent_file = Gio.File.new_for_path(str(full_path.parent))
            file_dialog.set_initial_folder(parent_file)
        else:
            parent_file = Gio.File.new_for_path(str(dest_root))
            file_dialog.set_initial_folder(parent_file)
        
        file_dialog.open(self.get_root(), None, _on_file_selected)
    
    def _write_imported_file(self, target_path: Path, code: str, original_name: str):
        """Écrit le fichier importé et gère le renommage si nécessaire."""
        def _work():
            try:
                target_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Renommer l'ancien fichier s'il existe
                if target_path.exists():
                    bak = target_path.with_suffix(target_path.suffix + ".bak")
                    if bak.exists():
                        bak.unlink()
                    target_path.rename(bak)
                    replaced = str(target_path.relative_to(self.project_root))
                else:
                    replaced = None
                
                # Écrire le nouveau contenu
                target_path.write_text(code, encoding="utf-8")
                return str(target_path.relative_to(self.project_root)), replaced
            except Exception as e:
                raise e
        
        def _on_done(result):
            written_path, replaced = result
            msg = tf("ai_engine/project_generator.py:r:697:18", written_path)
            if replaced:
                msg += f" (ancien → .bak)"
            self.log_callback(msg)
            self.chat.add_message(msg, sender="ai", label=t("ai_engine/project_generator.py:709:59"))
        
        def _on_error(exc):
            self.log_callback(tf("ai_engine/project_generator.py:r:704:30", exc))
        
        run_async(_work, on_done=_on_done, on_error=_on_error)
    
    def _handle_project_download(self, zip_data: bytes, filename: str):
        """Gère le téléchargement d'un projet zippé depuis Deeper web."""
        # Proposer une boîte de dialogue de sauvegarde
        file_dialog = Gtk.FileDialog(title=t("ai_engine/project_generator.py:719:44"))
        file_dialog.set_initial_name(filename)
        
        def _on_save_as(dialog, result):
            try:
                file = dialog.save_finish(result)
                if file:
                    save_path = Path(file.get_path())
                    save_path.write_bytes(zip_data)
                    self.log_callback(tf("ai_engine/project_generator.py:r:720:38", save_path))
                    self.chat.add_message(
                        tf("ai_engine/project_generator.py:g:723:24", len(zip_data) / 1024, save_path),
                        sender="ai", label=t("ai_engine/project_generator.py:731:44")
                    )
            except Exception as e:
                self.log_callback(tf("ai_engine/project_generator.py:r:726:34", e))
        
        file_dialog.save(self.get_root(), None, _on_save_as)

    def _open_in_editor(self, path):
        """Deeper (arbre du Mode Projet) : ouvre un fichier dans l'éditeur de blocs de la fenêtre source
        (self.get_transient_for() = fenêtre de app.py, dont l'Adw.Application porte editor_view)."""
        win = self.get_transient_for()
        app = win.get_application() if win else None
        if app is not None and hasattr(app, "editor_view"):
            app._open_in_ide(Path(path))  # charge puis bascule sur l'IDE
        else:
            self.log_callback(tf("ai_engine/project_generator.py:r:738:30", path))
