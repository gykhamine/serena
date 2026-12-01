"""ai_services — services IA : Llama, Whisper, CrispASR (statut, arret, installation).

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...i18n import t, tf
import os, subprocess, threading, time
from gi.repository import GLib
from ...config import global_log
from ...i18n import t
from ...async_utils import run_async
from ...ai_engine import LlamaSetupDialog, WhisperSetupDialog, CrispTTSSetupDialog
from ...database import is_port_in_use, find_free_port
from ...net_dualstack import to_dual_stack_host, url_host


class AiServicesMixin:
    """Méthodes de ControlPanel : services IA : Llama, Whisper, CrispASR (statut, arret, installation)."""

    # nom du process (clé de self.processes) -> (motif pgrep/pkill -f, méthode de mise à jour du voyant, libellé)
    # Sans cette table, _stop_ai_service / _stop_all_services / la synchro des voyants levaient AttributeError
    # (avalée par GTK) : « Arrêter » ne faisait strictement rien.
    _AI_SERVICES = {
        "llama": ("llama-server", "_update_llama_status", "llama-server"),
        "whisper": ("whisper-server", "_update_whisper_status", "whisper-server"),
        "crispasr_tts": ("crispasr", "_update_crispasr_status", "crispasr"),
    }

    def _update_llama_status(self, is_running):
        if is_running:
            self.llama_lamp.set_text("🟢")
            self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:972:46"))
            self.llama_status_text.set_text(t("widgets/control_panel.py:973:45"))
            self.llama_status_text.remove_css_class("dim-label")
            self.btn_stop_llama.set_sensitive(True)
            self.btn_setup_llama.set_tooltip_text(t("widgets/control_panel.py:976:44"))
        else:
            self.llama_lamp.set_text("🔴")
            self.llama_lamp.set_tooltip_text(t("widgets/control_panel.py:979:46"))
            self.llama_status_text.set_text(t("widgets/control_panel.py:980:45"))
            self.llama_status_text.add_css_class("dim-label")
            self.btn_stop_llama.set_sensitive(False)
            self.btn_setup_llama.set_tooltip_text(t("widgets/control_panel.py:983:44"))

    def _stop_llama(self, *_):
        self._stop_ai_service("llama")

    def _ai_service_alive(self, name):
        """Process lance ici encore vivant, sinon recherche systeme (serveur lance via sudo ou ailleurs)."""
        proc = self.processes.get(name)
        if proc is not None and proc.poll() is None:
            return True
        try:
            return subprocess.run(["pgrep", "-f", self._pat(self._AI_SERVICES[name][0])], capture_output=True, timeout=3).returncode == 0
        except Exception:
            return False

    def _start_ai_services_sync(self):
        """Voyants + boutons Arreter recales toutes les 3 s sur l'etat reel (scan hors thread GTK)."""
        def _apply(states):
            for n, alive in states.items():
                try: getattr(self, self._AI_SERVICES[n][1])(alive)
                except Exception as exc: global_log(tf("widgets/control_panel/ai_services.py:log:61:52", n, type(exc).__name__, exc))
            return False
        def _scan():
            GLib.idle_add(_apply, {n: self._ai_service_alive(n) for n in self._AI_SERVICES})
        def _tick():
            threading.Thread(target=_scan, daemon=True).start()
            return True
        GLib.timeout_add_seconds(3, _tick); _tick()

    def _stop_ai_service(self, name):
        """Arret unique (llama/whisper/crispasr) : terminate, puis pkill, puis sudo -n pkill si le process resiste
        (un `sudo` root ne peut pas etre termine par une appli non root : l'ancien code levait PermissionError)."""
        pattern, upd, label = self._AI_SERVICES[name]
        proc = self.processes.pop(name, None)
        self.terminal._log(tf("widgets/control_panel/ai_services.py:r:75:27", label))
        def _work():
            try:
                if proc is not None and proc.poll() is None: self._kill_proc_tree(proc)
            except Exception:
                signaler_erreur()
            self._pkill_escalade(pattern, lambda: self._ai_service_alive(name))
            return self._ai_service_alive(name)
        def _done(still):
            getattr(self, upd)(still)
            self.terminal._log(tf("widgets/control_panel/ai_services.py:r:85:31", label, self._survivors(pattern)) if still else tf("widgets/control_panel/ai_services.py:r:85:127", label))
        def _err(exc):
            getattr(self, upd)(self._ai_service_alive(name))
            self.terminal._log(tf("widgets/control_panel/ai_services.py:r:88:31", label, type(exc).__name__, exc))
        run_async(_work, on_done=_done, on_error=_err)

    def _update_whisper_status(self, is_running):
        if is_running:
            self.whisper_lamp.set_text("🟢")
            self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:1000:48"))
            self.whisper_status_text.set_text(t("widgets/control_panel.py:1001:47"))
            self.whisper_status_text.remove_css_class("dim-label")
            self.btn_stop_whisper.set_sensitive(True)
            self.btn_setup_whisper.set_tooltip_text(t("widgets/control_panel.py:1004:46"))
        else:
            self.whisper_lamp.set_text("🔴")
            self.whisper_lamp.set_tooltip_text(t("widgets/control_panel.py:1007:48"))
            self.whisper_status_text.set_text(t("widgets/control_panel.py:1008:47"))
            self.whisper_status_text.add_css_class("dim-label")
            self.btn_stop_whisper.set_sensitive(False)
            self.btn_setup_whisper.set_tooltip_text(t("widgets/control_panel.py:1011:46"))

    def _stop_whisper(self, *_):
        self._stop_ai_service("whisper")

    def _update_crispasr_status(self, is_running):
        if is_running:
            self.crispasr_lamp.set_text("🟢")
            self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:1028:49"))
            self.crispasr_status_text.set_text(t("widgets/control_panel.py:1029:48"))
            self.crispasr_status_text.remove_css_class("dim-label")
            self.btn_stop_crispasr.set_sensitive(True)
            self.btn_setup_crispasr.set_tooltip_text(t("widgets/control_panel.py:1032:47"))
        else:
            self.crispasr_lamp.set_text("🔴")
            self.crispasr_lamp.set_tooltip_text(t("widgets/control_panel.py:1035:49"))
            self.crispasr_status_text.set_text(t("widgets/control_panel.py:1036:48"))
            self.crispasr_status_text.add_css_class("dim-label")
            self.btn_stop_crispasr.set_sensitive(False)
            self.btn_setup_crispasr.set_tooltip_text(t("widgets/control_panel.py:1039:47"))

    def _stop_crispasr(self, *_):
        self._stop_ai_service("crispasr_tts")

    def _open_llama_setup(self, *_):
        dialog = LlamaSetupDialog(self.get_root(), self.get_config(), self._start_llama_sudo)
        dialog.present()

    def _start_llama_sudo(self, server_path, model_path, port):
        self._retour_terminal()
        host = self.get_config().get("llama_host", "127.0.0.1")
        self.terminal._log(tf("widgets/control_panel/ai_services.py:log:136:27", url_host(host), port))
        self.terminal._log(tf("widgets/control_panel/ai_services.py:r:137:27", model_path))
        cmd = ["sudo", server_path, "-m", model_path, "--host", to_dual_stack_host(host), "--port", port]
        binary_dir = os.path.dirname(os.path.abspath(server_path))
        self._run_cmd(cmd, name="llama", cwd=binary_dir)

    def _open_whisper_setup(self, *_):
        dialog = WhisperSetupDialog(self.get_root(), self.get_config(), self._start_whisper_sudo)
        dialog.present()

    def _start_whisper_sudo(self, server_path, model_path, host, port):
        """Lance whisper-server comme llama.cpp (sudo), avec gestion des
        conflits de port : si le port demandé (8081 par défaut) est déjà
        occupé — par exemple par une instance orpheline ou un autre
        service — on bascule automatiquement sur un port libre voisin
        plutôt que d'échouer, exactement comme à l'inférence."""
        self._retour_terminal()
        try:
            port_int = int(port)
        except (TypeError, ValueError):
            port_int = 8081

        if is_port_in_use(port_int, host=host):
            cfg = self.get_config()
            if cfg.get("whisper_auto_port", True):
                start = int(cfg.get("whisper_port_range_start") or port_int + 1)
                end = int(cfg.get("whisper_port_range_end") or port_int + 20)
                new_port = find_free_port(start, end, host=host)
                if not new_port:
                    self.terminal._log(tf("widgets/control_panel/ai_services.py:r:165:39", port_int, start, end))
                    self.show_toast(t("widgets/control_panel/ai_services.py:170:37"))
                    return
                self.terminal._log(tf("widgets/control_panel/ai_services.py:r:168:35", port_int, new_port))
                port_int = new_port
                self.get_config()["whisper_port"] = str(new_port)
            else:
                self.terminal._log(tf("widgets/control_panel/ai_services.py:r:172:35", port_int))
                self.show_toast(tf("widgets/control_panel/ai_services.py:178:34", port_int))
                return

        self.terminal._log(tf("widgets/control_panel/ai_services.py:log:176:27", url_host(host), port_int))
        self.terminal._log(tf("widgets/control_panel/ai_services.py:r:177:27", model_path))
        cmd = ["sudo", server_path, "-m", model_path, "--host", to_dual_stack_host(host), "--port", str(port_int)]
        binary_dir = os.path.dirname(os.path.abspath(server_path))
        self._run_cmd(cmd, name="whisper", cwd=binary_dir)

    def _open_crispasr_setup(self, *_):
        dialog = CrispTTSSetupDialog(self.get_root(), self.get_config(), self._start_crispasr_sudo)
        dialog.present()

    def _start_crispasr_sudo(self, server_path, model_path, codec_path, voice_dir, backend, voice, host, port):
        """Lance crispasr en mode --server (TTS) comme llama.cpp/whisper.cpp
        (sudo), avec la même bascule automatique de port en cas de conflit."""
        self._retour_terminal()
        try:
            port_int = int(port)
        except (TypeError, ValueError):
            port_int = 8082

        if is_port_in_use(port_int, host=host):
            cfg = self.get_config()
            if cfg.get("crispasr_auto_port", True):
                start = int(cfg.get("crispasr_port_range_start") or port_int + 1)
                end = int(cfg.get("crispasr_port_range_end") or port_int + 20)
                new_port = find_free_port(start, end, host=host)
                if not new_port:
                    self.terminal._log(tf("widgets/control_panel/ai_services.py:r:202:39", port_int, start, end))
                    self.show_toast(t("widgets/control_panel/ai_services.py:206:37"))
                    return
                self.terminal._log(tf("widgets/control_panel/ai_services.py:r:205:35", port_int, new_port))
                port_int = new_port
                self.get_config()["crispasr_port"] = str(new_port)
            else:
                self.terminal._log(tf("widgets/control_panel/ai_services.py:r:209:35", port_int))
                self.show_toast(tf("widgets/control_panel/ai_services.py:214:34", port_int))
                return

        self.terminal._log(tf("widgets/control_panel/ai_services.py:log:213:27", url_host(host), port_int))
        self.terminal._log(tf("widgets/control_panel/ai_services.py:r:214:27", model_path, backend))
        cmd = ["sudo", server_path, "--server", "-m", model_path, "--backend", backend, "--host", to_dual_stack_host(host), "--port", str(port_int)]
        if codec_path:
            cmd += ["--codec-model", codec_path]
        if voice_dir:
            cmd += ["--voice-dir", voice_dir]
        if voice:
            cmd += ["--voice", voice]
        binary_dir = os.path.dirname(os.path.abspath(server_path))
        self._run_cmd(cmd, name="crispasr_tts", cwd=binary_dir)
