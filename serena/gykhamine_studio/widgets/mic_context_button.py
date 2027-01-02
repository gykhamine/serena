"""mic_context_button — bouton micro autonome qui transcrit une dictée et livre
le texte obtenu à un callback (au lieu de le déposer dans un champ de saisie).

Réutilise TEL QUEL le pipeline STT déjà en place dans les dialogues de
modification par IA (ai_engine/chat_view.py::_ChatView) : mêmes fonctions
(_ensure_whisper_server / _recognize_audio_standalone / _safe_pyaudio_new),
même machine à états (Démarrer → Pause/Reprendre → Terminer/Annuler), même
indicateur d'enregistrement + spectrogramme temps réel, mêmes 3 moteurs
(google/sphinx/whispercpp). Contrôle 100% manuel : rien n'est envoyé
automatiquement, l'appelant décide quoi faire du texte une fois reçu.
"""
from ..erreurs import signaler_erreur
from ..popover_borne import borner_popover
import threading, traceback
import requests
from ..net_dualstack import http_url
import gi
from ..i18n import t
from ..i18n import tf
from ..i18n import speech_language
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ..config import global_log, set_margins
from .spectrogram_widget import SpectrogramWidget

from ..ai_engine.stt import _ensure_whisper_server, _recognize_audio_standalone, _safe_pyaudio_new


class MicContextButton(Gtk.MenuButton):
    """Bouton 🎙️ à popover : Démarrer/Pause/Terminer/Annuler, puis appelle
    on_result(text) une fois la transcription obtenue. N'écrit jamais dans
    un champ de texte — c'est à l'appelant de décider (ex. créer un nouveau
    contexte Deeper)."""

    def __init__(self, on_result, get_config=None, tooltip=None):
        super().__init__(icon_name="audio-input-microphone-symbolic",
                         tooltip_text=tooltip or t("widgets/mic_context_button.py:g:32:49"),
                         css_classes=["flat", "nav-icon-btn"])
        self._on_result = on_result
        self._get_config = get_config

        self._mic_recording = False
        self._mic_paused = False
        self._mic_cancelled = False
        self._mic_frames = []
        self._mic_frames_lock = threading.Lock()
        self._mic_stop_capture = None
        self._mic_session = 0
        self._rec_blink_id = None
        self._rec_timer_id = None
        self._rec_dot_on = True
        self._rec_elapsed = 0

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 8)

        self.rec_indicator = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.rec_dot = Gtk.Label(label="●", css_classes=["rec-dot"])
        self.rec_time_label = Gtk.Label(label="0:00", css_classes=["rec-time"])
        self.rec_indicator.append(self.rec_dot)
        self.rec_indicator.append(self.rec_time_label)
        self.rec_indicator.set_visible(False)
        box.append(self.rec_indicator)

        self.spectrogram = SpectrogramWidget()
        self.spectrogram.set_visible(False)
        box.append(self.spectrogram)

        self.spinner = SpinnerPct()
        self.spinner.set_visible(False)
        self.spinner.stop()

        ctl = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER)
        self.btn_mic = Gtk.Button(icon_name="audio-input-microphone-symbolic",
                                  tooltip_text=t("widgets/mic_context_button.py:g:69:47"))
        self.btn_mic.connect("clicked", self._on_mic_clicked)
        self.btn_mic_finish = Gtk.Button(icon_name="emblem-ok-symbolic",
                                         tooltip_text=t("widgets/mic_context_button.py:g:72:54"), visible=False)
        self.btn_mic_finish.connect("clicked", self._on_mic_finish_clicked)
        self.btn_mic_cancel = Gtk.Button(icon_name="window-close-symbolic",
                                         tooltip_text=t("widgets/mic_context_button.py:g:75:54"), visible=False)
        self.btn_mic_cancel.connect("clicked", self._on_mic_cancel_clicked)
        ctl.append(self.btn_mic)
        ctl.append(self.btn_mic_finish)
        ctl.append(self.btn_mic_cancel)
        ctl.append(self.spinner)
        box.append(ctl)

        pop = Gtk.Popover(autohide=False)
        borner_popover(pop)   # ne dépasse jamais la fenêtre
        pop.set_child(box)
        self.set_popover(pop)
        self._popover = pop

    # ── Config STT (même source que _ChatView : callable fourni ou config globale) ──
    def _stt_config(self) -> dict:
        if self._get_config:
            try:
                return self._get_config()
            except Exception:
                signaler_erreur()
        try:
            from ..database import load_config as _lc
            return _lc()
        except Exception:
            return {}

    # ── Indicateur d'enregistrement ──────────────────────────────────────
    def _start_rec_indicator(self):
        self.rec_indicator.set_visible(True)
        self.spectrogram.set_visible(True)
        self._rec_elapsed = 0
        self._rec_dot_on = True
        self.rec_time_label.set_label("0:00")
        self.rec_dot.set_opacity(1.0)
        self._rec_blink_id = GLib.timeout_add(500, self._tick_rec_blink)
        self._rec_timer_id = GLib.timeout_add(1000, self._tick_rec_timer)

    def _tick_rec_blink(self):
        if not self._mic_recording:
            self._rec_blink_id = None
            return False
        if self._mic_paused:
            self.rec_dot.set_opacity(0.4)
            return True
        self._rec_dot_on = not self._rec_dot_on
        self.rec_dot.set_opacity(1.0 if self._rec_dot_on else 0.25)
        return True

    def _tick_rec_timer(self):
        if not self._mic_recording:
            self._rec_timer_id = None
            return False
        if self._mic_paused:
            return True
        self._rec_elapsed += 1
        m, s = divmod(self._rec_elapsed, 60)
        self.rec_time_label.set_label(f"{m}:{s:02d}" + (" ⏸" if self._mic_paused else ""))
        return True

    def _stop_rec_indicator(self):
        self.rec_indicator.set_visible(False)
        self.spectrogram.set_visible(False)
        self.spectrogram.reset()
        if self._rec_blink_id:
            try:
                GLib.source_remove(self._rec_blink_id)
            except Exception:
                signaler_erreur()
            self._rec_blink_id = None
        if self._rec_timer_id:
            try:
                GLib.source_remove(self._rec_timer_id)
            except Exception:
                signaler_erreur()
            self._rec_timer_id = None
        self.rec_dot.set_opacity(1.0)

    # ── Micro / STT (même machine à états que _ChatView) ────────────────
    def _on_mic_clicked(self, *_):
        if self._mic_recording:
            self._toggle_mic_pause()
            return
        cfg = self._stt_config()
        if not cfg.get("stt_enabled", True):
            return
        self._mic_recording = True
        self._mic_paused = False
        self._mic_cancelled = False
        self._mic_frames = []
        self._mic_stop_capture = None
        self._mic_session += 1
        session = self._mic_session

        self.btn_mic.add_css_class("destructive-action")
        self.btn_mic.set_icon_name("media-playback-pause-symbolic")
        self.btn_mic.set_tooltip_text("Pause")
        self.btn_mic_finish.set_visible(True)
        self.btn_mic_cancel.set_visible(True)
        self._start_rec_indicator()
        engine = cfg.get("stt_engine", "google")
        lang = speech_language(cfg)
        global_log(tf("widgets/mic_context_button.py:log:178:19", engine, lang))

        threading.Thread(target=self._thread_capture_audio, args=(session,), daemon=True).start()

    def _toggle_mic_pause(self):
        self._mic_paused = not self._mic_paused
        if self._mic_paused:
            self.btn_mic.set_icon_name("media-playback-start-symbolic")
            self.btn_mic.set_tooltip_text(t("widgets/mic_context_button.py:g:184:42"))
        else:
            self.btn_mic.set_icon_name("media-playback-pause-symbolic")
            self.btn_mic.set_tooltip_text("Pause")

    def _on_mic_cancel_clicked(self, *_):
        self._mic_cancelled = True
        self._end_mic_session(transcribe=False)
        self._popover.popdown()

    def _on_mic_finish_clicked(self, *_):
        self._end_mic_session(transcribe=True)

    def _end_mic_session(self, transcribe: bool):
        session = self._mic_session
        stopper = self._mic_stop_capture
        self._mic_recording = False
        if stopper:
            try:
                stopper()
            except Exception:
                signaler_erreur()
        self._reset_mic_ui()
        if not transcribe:
            self._mic_frames = []
            return
        with self._mic_frames_lock:
            frames = list(self._mic_frames)
            self._mic_frames = []
        if not frames:
            return
        cfg = self._stt_config()
        engine = cfg.get("stt_engine", "google")
        lang = speech_language(cfg)
        sphinx_model_dir = cfg.get("sphinx_model_dir", "").strip()
        sphinx_lm_path = cfg.get("sphinx_lm_path", "").strip()
        sphinx_dict_path = cfg.get("sphinx_dict_path", "").strip()
        self.spinner.set_visible(True)
        self.spinner.start()
        threading.Thread(
            target=self._thread_transcribe_frames,
            args=(frames, engine, lang, sphinx_model_dir, sphinx_lm_path, sphinx_dict_path, cfg, session),
            daemon=True,
        ).start()

    def _reset_mic_ui(self):
        self._mic_stop_capture = None
        self._stop_rec_indicator()
        self.btn_mic.remove_css_class("destructive-action")
        self.btn_mic.set_sensitive(True)
        self.btn_mic.set_tooltip_text(t("widgets/mic_context_button.py:g:233:38"))
        self.btn_mic.set_icon_name("audio-input-microphone-symbolic")
        self.btn_mic_finish.set_visible(False)
        self.btn_mic_cancel.set_visible(False)

    def _thread_capture_audio(self, session: int):
        try:
            import pyaudio
        except ImportError:
            msg = t("widgets/mic_context_button.py:r:242:18")
            global_log(tf("widgets/mic_context_button.py:log:245:23", msg))
            GLib.idle_add(self._on_capture_error, msg, session)
            return
        RATE, CHUNK = 16000, 1024
        stop_event = threading.Event()
        self._mic_stop_capture = stop_event.set
        pa, stream = None, None
        try:
            pa = _safe_pyaudio_new()
            stream = pa.open(format=pyaudio.paInt16, channels=1, rate=RATE, input=True,
                              frames_per_buffer=CHUNK, input_device_index=pa._gscode_input_index)
            GLib.idle_add(self.spectrogram.set_rate, RATE)
            while not stop_event.is_set() and self._mic_session == session:
                try:
                    chunk = stream.read(CHUNK, exception_on_overflow=False)
                except Exception:
                    break
                if self._mic_session != session:
                    break
                GLib.idle_add(self.spectrogram.push_pcm16, chunk)
                if not self._mic_paused:
                    with self._mic_frames_lock:
                        self._mic_frames.append(chunk)
        except Exception as e:
            global_log(tf("widgets/mic_context_button.py:log:269:23", type(e).__name__, e, traceback.format_exc()))
            GLib.idle_add(self._on_capture_error, tf("widgets/mic_context_button.py:r:269:50", e), session)
        finally:
            if stream:
                try:
                    stream.stop_stream(); stream.close()
                except Exception:
                    signaler_erreur()
            if pa:
                try:
                    pa.terminate()
                except Exception:
                    signaler_erreur()

    def _on_capture_error(self, message: str, session: int):
        if session != self._mic_session:
            return
        self._mic_recording = False
        self._reset_mic_ui()
        global_log(tf("widgets/mic_context_button.py:log:289:19", message))

    def _thread_transcribe_frames(self, frames, engine, lang, sphinx_model_dir, sphinx_lm_path,
                                   sphinx_dict_path, cfg, session):
        import wave, io
        wav_buf = io.BytesIO()
        wf = wave.open(wav_buf, "wb")
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(16000)
        wf.writeframes(b"".join(frames))
        wf.close()
        wav_bytes = wav_buf.getvalue()

        text, error = "", ""
        if engine == "whispercpp":
            host, port, err = _ensure_whisper_server(cfg)
            if err:
                error = err
            else:
                try:
                    resp = requests.post(
                        http_url(host, port, "/inference"),
                        files={"file": ("audio.wav", wav_bytes, "audio/wav")},
                        data={"response_format": "text", "translate": "false", "language": (lang or "fr").split("-")[0]},
                        timeout=30,
                    )
                    if resp.ok:
                        text = resp.text.strip()
                        if not text:
                            error = t("stt:whisper_incompris")
                    else:
                        error = tf("widgets/mic_context_button.py:r:317:32", resp.status_code, resp.text[:200])
                except requests.exceptions.RequestException as e:
                    error = tf("widgets/mic_context_button.py:r:319:28", host, port, e)
                except Exception as e:
                    error = tf("widgets/mic_context_button.py:r:321:28", e)
        else:
            try:
                import speech_recognition as sr
                r = sr.Recognizer()
                with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
                    audio = r.record(source)
                text, error = _recognize_audio_standalone(
                    r, audio, engine, lang, sphinx_model_dir, sphinx_lm_path, sphinx_dict_path, cfg)
            except Exception as e:
                error = tf("widgets/mic_context_button.py:r:331:24", type(e).__name__, e)

        if text:
            global_log(tf("widgets/mic_context_button.py:log:336:23", engine, text))
        elif error:
            global_log(tf("widgets/mic_context_button.py:log:338:23", error))

        if self._mic_session == session:
            GLib.idle_add(self._on_transcription_done, text, error, session)

    def _on_transcription_done(self, text: str, error: str, session: int = 0):
        self.spinner.set_visible(False)
        self.spinner.stop()
        if session != self._mic_session:
            return
        self._popover.popdown()
        if text:
            try:
                self._on_result(text)
            except Exception:
                global_log(tf("widgets/mic_context_button.py:log:352:27", traceback.format_exc()))
        elif error:
            global_log(tf("widgets/mic_context_button.py:log:354:23", error))
