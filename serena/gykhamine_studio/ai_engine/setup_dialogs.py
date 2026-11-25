"""setup_dialogs — installation de Llama, Whisper, CrispTTS.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import gi
from ..i18n import t
from ..i18n import tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw
from ..config import global_log, set_margins, bind_window_close_controls, _install_failsafe_close_bar


class LlamaSetupDialog(Gtk.Window):
    def __init__(self, parent, config, on_save_and_start):
        super().__init__()
        self.set_title(t("ai_engine.py:1661:24"))
        self.set_transient_for(parent)
        self.set_default_size(500, 300)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.config = config
        self.on_save_and_start = on_save_and_start
        
        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)
        content.set_spacing(12)
        set_margins(content, 16)
        
        info = Gtk.Label(label=t("ai_engine.py:1683:32"), xalign=0, margin_bottom=10)
        info.add_css_class("dim-label")
        content.append(info)
        
        box_bin = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_bin = Gtk.Entry()
        self.entry_bin.set_text(config.get("llama_server_path", "/bin/llama-server"))
        self.entry_bin.set_hexpand(True)
        btn_bin = Gtk.Button(icon_name="user-trash-symbolic")
        btn_bin.set_tooltip_text(t("ai_engine.py:1691:36"))
        btn_bin.connect("clicked", lambda *_: self._browse_file("Binaire llama-server", self.entry_bin))
        box_bin.append(Gtk.Label(label=t("ai_engine.py:1693:40"), xalign=0, width_request=80))
        box_bin.append(self.entry_bin)
        box_bin.append(btn_bin)
        content.append(box_bin)
        
        box_model = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_model = Gtk.Entry()
        self.entry_model.set_text(config.get("llama_model_path", "/run/media/gy/GY/models/qwen2.5-coder.gguf"))
        self.entry_model.set_hexpand(True)
        btn_model = Gtk.Button(icon_name="document-open-symbolic")
        btn_model.set_tooltip_text(t("ai_engine.py:1702:38"))
        btn_model.connect("clicked", lambda *_: self._browse_file(t("ai_engine/setup_dialogs.py:r:57:66"), self.entry_model))
        box_model.append(Gtk.Label(label=t("ai_engine.py:1704:42"), xalign=0, width_request=80))
        box_model.append(self.entry_model)
        box_model.append(btn_model)
        content.append(box_model)
        
        box_port = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_port = Gtk.Entry()
        self.entry_port.set_text(str(config.get("llama_port", "8080")))
        box_port.append(Gtk.Label(label=t("ai_engine.py:1712:41"), xalign=0, width_request=80))
        box_port.append(self.entry_port)
        content.append(box_port)
        
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("ai_engine.py:1717:39"))
        btn_cancel.connect("clicked", lambda *_: self.destroy())
        btn_start = Gtk.Button( css_classes=["suggested-action"], icon_name="media-playback-start-symbolic")
        btn_start.set_tooltip_text(t("ai_engine.py:1719:38"))
        btn_start.connect("clicked", self._on_start)
        btn_box.append(btn_cancel)
        btn_box.append(btn_start)
        content.append(btn_box)

    def _browse_file(self, title, entry):
        dialog = Gtk.FileDialog(title=title)
        dialog.open(self.get_root(), None, lambda d, r: self._on_file_selected(d, r, entry))

    def _on_file_selected(self, dialog, result, entry):
        try:
            file = dialog.open_finish(result)
            if file: entry.set_text(file.get_path())
        except Exception as e:
            global_log(tf("ai_engine/setup_dialogs.py:log:90:23", type(e).__name__, e))
    def _on_start(self, *_):
        bin_path = self.entry_bin.get_text().strip()
        model_path = self.entry_model.get_text().strip()
        port = self.entry_port.get_text().strip()
        if not bin_path or not model_path:
            return self._show_error(t("ai_engine/setup_dialogs.py:r:96:36"))
        self.config["llama_server_path"] = bin_path
        self.config["llama_model_path"] = model_path
        self.config["llama_port"] = port
        self.on_save_and_start(bin_path, model_path, port)
        self.destroy()

    def _show_error(self, msg):
        dlg = Gtk.MessageDialog(transient_for=self.get_root(), flags=0, message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.OK, text=msg)
        dlg.add_css_class("rounded-dialog")
        dlg.connect("response", lambda d, _: d.destroy())
        dlg.present()


class WhisperSetupDialog(Gtk.Window):
    """Configuration & lancement du serveur whisper.cpp (whisper-server),
    en tout point calqué sur LlamaSetupDialog : binaire, modèle, host, port,
    lancement sudo. Port par défaut : 8081."""
    def __init__(self, parent, config, on_save_and_start):
        super().__init__()
        self.set_title(t("ai_engine.py:1760:24"))
        self.set_transient_for(parent)
        self.set_default_size(500, 340)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.config = config
        self.on_save_and_start = on_save_and_start

        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)
        content.set_spacing(12)
        set_margins(content, 16)

        info = Gtk.Label(label=t("ai_engine.py:1782:32"), xalign=0, margin_bottom=10)
        info.add_css_class("dim-label")
        content.append(info)

        box_bin = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_bin = Gtk.Entry()
        self.entry_bin.set_text(config.get("whisper_server_path", "/bin/whisper-server"))
        self.entry_bin.set_hexpand(True)
        btn_bin = Gtk.Button(icon_name="user-trash-symbolic")
        btn_bin.set_tooltip_text(t("ai_engine.py:1790:36"))
        btn_bin.connect("clicked", lambda *_: self._browse_file("Binaire whisper-server", self.entry_bin))
        box_bin.append(Gtk.Label(label=t("ai_engine.py:1792:40"), xalign=0, width_request=80))
        box_bin.append(self.entry_bin)
        box_bin.append(btn_bin)
        content.append(box_bin)

        box_model = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_model = Gtk.Entry()
        self.entry_model.set_text(config.get("whisper_model_path", "/run/media/gy/GY/models/ggml-base.bin"))
        self.entry_model.set_hexpand(True)
        btn_model = Gtk.Button(icon_name="document-open-symbolic")
        btn_model.set_tooltip_text(t("ai_engine.py:1801:38"))
        btn_model.connect("clicked", lambda *_: self._browse_file(t("ai_engine/setup_dialogs.py:r:158:66"), self.entry_model))
        box_model.append(Gtk.Label(label=t("ai_engine.py:1803:42"), xalign=0, width_request=80))
        box_model.append(self.entry_model)
        box_model.append(btn_model)
        content.append(box_model)

        box_host = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_host = Gtk.Entry()
        self.entry_host.set_text(str(config.get("whisper_host", "127.0.0.1")))
        box_host.append(Gtk.Label(label=t("ai_engine.py:1811:41"), xalign=0, width_request=80))
        box_host.append(self.entry_host)
        content.append(box_host)

        box_port = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_port = Gtk.Entry()
        self.entry_port.set_text(str(config.get("whisper_port", "8081")))
        box_port.append(Gtk.Label(label=t("ai_engine.py:1818:41"), xalign=0, width_request=80))
        box_port.append(self.entry_port)
        content.append(box_port)

        note_port = Gtk.Label(
            label=t("ai_engine.py:1823:19"),
            xalign=0, wrap=True, css_classes=["dim-label"])
        content.append(note_port)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("ai_engine.py:1828:39"))
        btn_cancel.connect("clicked", lambda *_: self.destroy())
        btn_start = Gtk.Button( css_classes=["suggested-action"], icon_name="media-playback-start-symbolic")
        btn_start.set_tooltip_text(t("ai_engine.py:1830:38"))
        btn_start.connect("clicked", self._on_start)
        btn_box.append(btn_cancel)
        btn_box.append(btn_start)
        content.append(btn_box)

    def _browse_file(self, title, entry):
        dialog = Gtk.FileDialog(title=title)
        dialog.open(self.get_root(), None, lambda d, r: self._on_file_selected(d, r, entry))

    def _on_file_selected(self, dialog, result, entry):
        try:
            file = dialog.open_finish(result)
            if file: entry.set_text(file.get_path())
        except Exception as e:
            global_log(tf("ai_engine/setup_dialogs.py:log:203:23", type(e).__name__, e))

    def _on_start(self, *_):
        bin_path = self.entry_bin.get_text().strip()
        model_path = self.entry_model.get_text().strip()
        host = self.entry_host.get_text().strip() or "127.0.0.1"
        port = self.entry_port.get_text().strip()
        if not bin_path or not model_path:
            return self._show_error(t("ai_engine/setup_dialogs.py:r:211:36"))
        self.config["whisper_server_path"] = bin_path
        self.config["whisper_model_path"] = model_path
        self.config["whisper_host"] = host
        self.config["whisper_port"] = port
        self.on_save_and_start(bin_path, model_path, host, port)
        self.destroy()

    def _show_error(self, msg):
        dlg = Gtk.MessageDialog(transient_for=self.get_root(), flags=0, message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.OK, text=msg)
        dlg.add_css_class("rounded-dialog")
        dlg.connect("response", lambda d, _: d.destroy())
        dlg.present()


class CrispTTSSetupDialog(Gtk.Window):
    """Configuration & lancement du serveur crispasr (binaire CrispASR,
    mode --server) pour la synthèse vocale (TTS), calqué en tout point sur
    WhisperSetupDialog/LlamaSetupDialog : binaire, modèle, backend, voix,
    host, port, lancement sudo. Contrairement à whisper.cpp/llama.cpp,
    crispasr expose 52 backends TTS différents (kokoro, qwen3-tts,
    chatterbox, piper, vibevoice-tts…) sélectionnés via --backend, et
    certains d'entre eux nécessitent un modèle compagnon optionnel
    (--codec-model : codec RVQ, BERT…) ainsi qu'un dossier de voix optionnel
    (--voice-dir). Port par défaut : 8082 (distinct de llama.cpp/8080 et
    whisper.cpp/8081)."""

    # Backends TTS les plus courants de crispasr — liste non exhaustive
    # (52 au total), présentée en dropdown pour éviter une faute de frappe ;
    # un backend absent de cette liste reste saisissable en éditant la
    # configuration JSON directement.
    BACKENDS = [
        "kokoro", "piper", "melotts", "qwen3-tts", "qwen3-tts-customvoice",
        "chatterbox", "vibevoice-tts", "orpheus", "indextts", "voxcpm2-tts",
        "cosyvoice3-tts", "csm", "dia", "zonos-tts", "bark", "speecht5",
        "fastpitch", "parler-tts", "outetts", "pocket-tts", "moss-tts",
        "moss-tts-local", "omnivoice", "tada",
    ]

    def __init__(self, parent, config, on_save_and_start):
        super().__init__()
        self.set_title(t("ai_engine.py:1894:24"))
        self.set_transient_for(parent)
        self.set_default_size(520, 460)
        self.maximize()  # fenêtre maximisée par défaut pour toutes les fenêtres de l'app
        self.set_decorated(False)
        self.set_modal(True)
        self.add_css_class("rounded-dialog")
        self.config = config
        self.on_save_and_start = on_save_and_start

        _root_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(_root_box)
        bind_window_close_controls(self)
        _install_failsafe_close_bar(self)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        content.set_vexpand(True)
        _root_box.append(content)
        content.set_spacing(12)
        set_margins(content, 16)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        scroll.set_child(inner)
        content.append(scroll)

        info = Gtk.Label(
            label=t("ai_engine/setup_dialogs.py:295:18"),
            xalign=0, wrap=True, margin_bottom=6)
        info.add_css_class("dim-label")
        inner.append(info)

        box_bin = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_bin = Gtk.Entry()
        self.entry_bin.set_text(config.get("crispasr_server_path", "/bin/crispasr"))
        self.entry_bin.set_hexpand(True)
        btn_bin = Gtk.Button(icon_name="user-trash-symbolic")
        btn_bin.set_tooltip_text(t("ai_engine.py:1934:36"))
        btn_bin.connect("clicked", lambda *_: self._browse_file("Binaire crispasr", self.entry_bin))
        box_bin.append(Gtk.Label(label=t("ai_engine.py:1936:40"), xalign=0, width_request=90))
        box_bin.append(self.entry_bin)
        box_bin.append(btn_bin)
        inner.append(box_bin)

        box_model = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_model = Gtk.Entry()
        self.entry_model.set_text(config.get("crispasr_model_path", ""))
        self.entry_model.set_hexpand(True)
        self.entry_model.set_tooltip_text(t("ai_engine.py:1945:43"))
        btn_model = Gtk.Button(icon_name="document-open-symbolic")
        btn_model.set_tooltip_text(t("ai_engine.py:1946:38"))
        btn_model.connect("clicked", lambda *_: self._browse_file(t("ai_engine/setup_dialogs.py:r:304:66"), self.entry_model))
        box_model.append(Gtk.Label(label=t("ai_engine.py:1948:42"), xalign=0, width_request=90))
        box_model.append(self.entry_model)
        box_model.append(btn_model)
        inner.append(box_model)

        box_codec = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_codec = Gtk.Entry()
        self.entry_codec.set_text(config.get("crispasr_codec_model_path", ""))
        self.entry_codec.set_hexpand(True)
        self.entry_codec.set_placeholder_text(t("ai_engine.py:1957:47"))
        btn_codec = Gtk.Button(icon_name="document-open-symbolic")
        btn_codec.set_tooltip_text(t("ai_engine.py:1958:38"))
        btn_codec.connect("clicked", lambda *_: self._browse_file(t("ai_engine/setup_dialogs.py:r:317:66"), self.entry_codec))
        box_codec.append(Gtk.Label(label=t("ai_engine.py:1960:42"), xalign=0, width_request=90))
        box_codec.append(self.entry_codec)
        box_codec.append(btn_codec)
        inner.append(box_codec)

        box_voicedir = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_voice_dir = Gtk.Entry()
        self.entry_voice_dir.set_text(config.get("crispasr_voice_dir", ""))
        self.entry_voice_dir.set_hexpand(True)
        self.entry_voice_dir.set_placeholder_text(t("ai_engine.py:1969:51"))
        btn_voicedir = Gtk.Button(icon_name="folder-symbolic")
        btn_voicedir.set_tooltip_text(t("ai_engine.py:1970:41"))
        btn_voicedir.connect("clicked", lambda *_: self._browse_folder(self.entry_voice_dir))
        box_voicedir.append(Gtk.Label(label=t("ai_engine.py:1972:45"), xalign=0, width_request=90))
        box_voicedir.append(self.entry_voice_dir)
        box_voicedir.append(btn_voicedir)
        inner.append(box_voicedir)

        box_backend = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.combo_backend = Gtk.ComboBoxText()
        self.combo_backend.set_hexpand(True)
        current_backend = config.get("crispasr_backend", "kokoro")
        for b in self.BACKENDS:
            self.combo_backend.append(b, b)
        if current_backend not in self.BACKENDS:
            self.combo_backend.append(current_backend, current_backend)
        self.combo_backend.set_active_id(current_backend)
        box_backend.append(Gtk.Label(label=t("ai_engine.py:1986:44"), xalign=0, width_request=90))
        box_backend.append(self.combo_backend)
        inner.append(box_backend)

        box_voice = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_voice = Gtk.Entry()
        self.entry_voice.set_text(config.get("crispasr_voice", ""))
        self.entry_voice.set_hexpand(True)
        self.entry_voice.set_placeholder_text(t("ai_engine.py:1994:47"))
        box_voice.append(Gtk.Label(label=t("ai_engine.py:1995:42"), xalign=0, width_request=90))
        box_voice.append(self.entry_voice)
        inner.append(box_voice)

        box_host = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_host = Gtk.Entry()
        self.entry_host.set_text(str(config.get("crispasr_host", "127.0.0.1")))
        box_host.append(Gtk.Label(label=t("ai_engine.py:2002:41"), xalign=0, width_request=90))
        box_host.append(self.entry_host)
        inner.append(box_host)

        box_port = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_port = Gtk.Entry()
        self.entry_port.set_text(str(config.get("crispasr_port", "8082")))
        box_port.append(Gtk.Label(label=t("ai_engine.py:2009:41"), xalign=0, width_request=90))
        box_port.append(self.entry_port)
        inner.append(box_port)

        note_port = Gtk.Label(
            label=t("ai_engine/setup_dialogs.py:389:18"),
            xalign=0, wrap=True, css_classes=["dim-label"])
        inner.append(note_port)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("ai_engine.py:2020:39"))
        btn_cancel.connect("clicked", lambda *_: self.destroy())
        btn_start = Gtk.Button( css_classes=["suggested-action"], icon_name="media-playback-start-symbolic")
        btn_start.set_tooltip_text(t("ai_engine.py:2022:38"))
        btn_start.connect("clicked", self._on_start)
        btn_box.append(btn_cancel)
        btn_box.append(btn_start)
        content.append(btn_box)

    def _browse_file(self, title, entry):
        dialog = Gtk.FileDialog(title=title)
        dialog.open(self.get_root(), None, lambda d, r: self._on_file_selected(d, r, entry))

    def _on_file_selected(self, dialog, result, entry):
        try:
            file = dialog.open_finish(result)
            if file: entry.set_text(file.get_path())
        except Exception as e:
            global_log(tf("ai_engine/setup_dialogs.py:log:397:23", type(e).__name__, e))

    def _browse_folder(self, entry):
        dialog = Gtk.FileDialog(title=t("ai_engine.py:2040:39"))
        dialog.select_folder(self.get_root(), None, lambda d, r: self._on_folder_selected(d, r, entry))

    def _on_folder_selected(self, dialog, result, entry):
        try:
            folder = dialog.select_folder_finish(result)
            if folder: entry.set_text(folder.get_path())
        except Exception as e:
            global_log(tf("ai_engine/setup_dialogs.py:log:408:23", type(e).__name__, e))

    def _on_start(self, *_):
        bin_path = self.entry_bin.get_text().strip()
        model_path = self.entry_model.get_text().strip()
        codec_path = self.entry_codec.get_text().strip()
        voice_dir = self.entry_voice_dir.get_text().strip()
        backend = self.combo_backend.get_active_id() or "kokoro"
        voice = self.entry_voice.get_text().strip()
        host = self.entry_host.get_text().strip() or "127.0.0.1"
        port = self.entry_port.get_text().strip()
        if not bin_path or not model_path:
            return self._show_error(t("ai_engine/setup_dialogs.py:r:420:36"))
        self.config["crispasr_server_path"] = bin_path
        self.config["crispasr_model_path"] = model_path
        self.config["crispasr_codec_model_path"] = codec_path
        self.config["crispasr_voice_dir"] = voice_dir
        self.config["crispasr_backend"] = backend
        self.config["crispasr_voice"] = voice
        self.config["crispasr_host"] = host
        self.config["crispasr_port"] = port
        self.on_save_and_start(bin_path, model_path, codec_path, voice_dir, backend, voice, host, port)
        self.destroy()

    def _show_error(self, msg):
        dlg = Gtk.MessageDialog(transient_for=self.get_root(), flags=0, message_type=Gtk.MessageType.ERROR, buttons=Gtk.ButtonsType.OK, text=msg)
        dlg.add_css_class("rounded-dialog")
        dlg.connect("response", lambda d, _: d.destroy())
        dlg.present()
