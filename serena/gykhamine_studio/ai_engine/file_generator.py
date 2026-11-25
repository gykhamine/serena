"""file_generator — génération de fichier par l'IA.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import threading
from ..ui_icons import tab_label_box
from pathlib import Path
import gi
from ..i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, GtkSource
from ..config import (
    set_margins, apply_dark_source_scheme, bind_window_close_controls, _install_failsafe_close_bar,
)

from .inference import _moteur_inference_appel
from .chat_view import _ChatView


# ═══════════════════════════════════════════════════════════════════════
#  GÉNÉRATEUR FICHIER ENTIER — Mode mono-fichier IA
# ═══════════════════════════════════════════════════════════════════════

class FileAIGeneratorDialog(Gtk.Window):
    """
    Génération IA pour un fichier entier (indépendant du mode projet).
    L'IA reçoit le contenu actuel du fichier + une instruction, et
    retourne le fichier entier modifié/généré. Le résultat est parsé
    en blocs via parse_blocks() et remplace les blocs existants dans
    l'éditeur — exactement comme le fait _finish_exit_mono.

    Callback on_apply(new_content: str) : appelé avec le code brut
    retourné par l'IA pour que l'éditeur le reparse et l'applique.
    """

    def __init__(self, parent, ai_engine, log_callback,
                 current_file_path=None, current_content="", on_apply=None):
        title = tf("ai_engine.py:3444:18", Path(current_file_path).name if current_file_path else 'fichier')
        super().__init__()
        self.set_title(title)
        self.set_transient_for(parent)
        self.set_default_size(920, 700)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.ai_engine = ai_engine
        self.log_callback = log_callback
        self.current_file_path = current_file_path
        self.current_content = current_content
        self.on_apply = on_apply
        self._generated_content = None

        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)

        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        notebook.set_tab_pos(Gtk.PositionType.TOP)
        self._file_notebook = notebook

        # ── Zone haute : chat ──────────────────────────────────────────
        top_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(top_box, 12)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        lbl = Gtk.Label(xalign=0)
        fname = Path(current_file_path).name if current_file_path else "fichier"
        lbl.set_markup(tf("ai_engine.py:3483:25", fname))
        hdr.append(lbl)
        hdr.append(Gtk.Box(hexpand=True))

        # Switch "Inclure le code actuel" : utile pour retravailler un
        # fichier existant ; désactiver pour une génération ex nihilo.
        self.switch_include = Gtk.Switch()
        self.switch_include.set_active(bool(current_content.strip()))
        self.switch_include.set_tooltip_text(
            t("ai_engine/file_generator.py:g:84:12")
        )
        lbl_inc = Gtk.Label(label=t("ai_engine.py:3493:35"), css_classes=["dim-label"])
        inc_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5)
        inc_box.append(lbl_inc)
        inc_box.append(self.switch_include)
        hdr.append(inc_box)
        top_box.append(hdr)
        top_box.append(Gtk.Separator())

        self.chat = _ChatView(
            placeholder=t("ai_engine/file_generator.py:r:95:24"),
            on_send=self._on_generate,
        )
        self.chat.set_vexpand(True)
        self.chat.set_deeper(lambda: [(f"Fichier {fname}", self.current_content)] if self.current_content.strip() else [],
                             self._on_deeper_back, ai_engine)
        top_box.append(self.chat)

        msg_init = (
            f"Fichier : {fname}\n"
            "Décrivez ce que vous voulez générer ou modifier. "
            "L'IA produira le fichier entier que vous pourrez prévisualiser avant d'appliquer."
        )
        if not current_content.strip():
            msg_init += t("ai_engine/file_generator.py:v:109:24")
        self.chat.add_message(msg_init, sender="ai", label=t("ai_engine.py:3515:60"))

        notebook.append_page(top_box, tab_label_box("user-available-symbolic", "Interface IA"))

        # ── Zone basse : prévisualisation du résultat ──────────────────
        preview_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(preview_box, 12)

        self._preview_label = Gtk.Label(label=t("ai_engine.py:3524:47"), xalign=0)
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

        # Coloration syntaxique selon l'extension
        if current_file_path:
            ext = Path(current_file_path).suffix.lower()
            ext_to_lang = {
                ".py": "python", ".html": "html", ".js": "js", ".jsx": "js",
                ".ts": "js", ".tsx": "js", ".css": "css", ".sh": "sh",
                ".c": "c", ".cpp": "cpp", ".h": "c", ".hpp": "cpp",
                ".json": "json", ".yaml": "yaml", ".yml": "yaml",
                ".sql": "sql", ".md": "markdown",
            }
            lang_id = ext_to_lang.get(ext)
            if lang_id:
                lang = GtkSource.LanguageManager.get_default().get_language(lang_id)
                if lang:
                    self._preview_buf.set_language(lang)

        self._preview_view.set_buffer(self._preview_buf)
        self._preview_buf.set_text(t("ai_engine.py:3557:36"))
        preview_scroll.set_child(self._preview_view)
        preview_box.append(preview_scroll)

        # Boutons d'action
        action_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        action_bar.set_margin_top(8)
        action_bar.set_halign(Gtk.Align.END)

        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("ai_engine.py:3566:39"))
        btn_cancel.connect("clicked", lambda *_: self.destroy())
        action_bar.append(btn_cancel)

        self.btn_apply = Gtk.Button(icon_name="emblem-ok-symbolic", tooltip_text=t("ai_engine.py:3570:43"))
        self.btn_apply.add_css_class("suggested-action")
        self.btn_apply.set_sensitive(False)
        self.btn_apply.connect("clicked", self._on_apply)
        action_bar.append(self.btn_apply)

        preview_box.append(action_bar)
        notebook.append_page(preview_box, tab_label_box("view-reveal-symbolic", t("ai_engine/file_generator.py:g:172:80")))
        notebook.set_current_page(0)
        content.append(notebook)

    def _on_deeper_back(self, code: str):
        """Texte ramené depuis Deeper (IA web) : même chemin qu'une réponse de l'IA locale."""
        self._file_notebook.set_current_page(1)
        self._on_result(code)

    # ── Génération IA ─────────────────────────────────────────────────
    def _on_generate(self, instruction: str):
        instruction = instruction.strip()
        if not instruction:
            return

        self.chat.add_message(instruction, sender="user")
        self.chat.set_busy(True)
        self.btn_apply.set_sensitive(False)
        self._preview_buf.set_text(t("ai_engine.py:3589:36"))

        fname = Path(self.current_file_path).name if self.current_file_path else "fichier"
        ext = Path(self.current_file_path).suffix.lstrip('.') if self.current_file_path else "txt"

        include_current = self.switch_include.get_active() and bool(self.current_content.strip())

        if include_current:
            context_block = (
                f"CONTENU ACTUEL DU FICHIER `{fname}` :\n"
                f"```{ext}\n{self.current_content}\n```\n\n"
            )
        else:
            context_block = ""

        system_prompt = (
            f"Tu es un générateur de code expert. "
            f"Tu génères le contenu COMPLET du fichier `{fname}`. "
            f"RÈGLE ABSOLUE : réponds UNIQUEMENT avec un seul bloc de code entre ``` et ```. "
            f"Pas de texte avant, pas de texte après. Pas d'explication. "
            f"Le bloc doit contenir la totalité du fichier, prêt à être sauvegardé."
        )

        user_message = f"{context_block}INSTRUCTION : {instruction}"

        def _thread():
            cfg = self.ai_engine.get_config()
            payload = {
                "model": "qwen2.5-coder",
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_message},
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
                GLib.idle_add(self.log_callback, tf("ai_engine/file_generator.py:r:232:49", fname))
                resp = _moteur_inference_appel(cfg, payload)
                if resp.status_code == 200:
                    raw = resp.json()["choices"][0]["message"]["content"]
                    raw = self.ai_engine._collapse_repetitions(raw)
                    # Extraction du code entre les backticks
                    code = self.ai_engine._clean_code_output(raw, ext)
                    # Si le nettoyeur signale un format invalide, on tente le texte brut
                    if code.startswith("FORMAT NON AUTORISÉ"):
                        code = raw.strip()
                    GLib.idle_add(self._on_result, code)
                else:
                    GLib.idle_add(self.log_callback, tf("ai_engine/file_generator.py:r:244:53", resp.status_code))
                    GLib.idle_add(self._on_error, tf("ai_engine/file_generator.py:r:245:50", resp.status_code))
            except Exception as e:
                GLib.idle_add(self.log_callback, f"❌ Exception IA : {e}")
                GLib.idle_add(self._on_error, str(e))

        threading.Thread(target=_thread, daemon=True).start()

    def _on_result(self, code: str):
        self.chat.set_busy(False)
        self._generated_content = code

        lines = code.count('\n') + 1
        self.chat.add_message(
            tf("ai_engine/file_generator.py:g:258:12", lines),
            sender="ai", label=t("ai_engine.py:3659:32"),
        )
        self._preview_buf.set_text(code)
        self.btn_apply.set_sensitive(True)
        self.log_callback(tf("ai_engine/file_generator.py:r:263:26", lines))

    def _on_error(self, msg: str):
        self.chat.set_busy(False)
        self.chat.add_message(tf("ai_engine/file_generator.py:g:268:30", msg), sender="ai", label=t("ai_engine.py:3667:70"))
        self._preview_buf.set_text(tf("ai_engine.py:3669:37", msg))

    # ── Application dans l'éditeur ────────────────────────────────────
    def _on_apply(self, *_):
        # Récupère le code tel qu'édité dans le preview (pas la version brute)
        buf = self._preview_buf
        final_code = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        if self.on_apply and final_code.strip():
            self.on_apply(final_code)
            self.destroy()
