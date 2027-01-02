"""chat_view — vue de conversation IA.

Extrait de `ai_engine.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
import requests, threading, traceback
from ..net_dualstack import http_url
import gi
from ..i18n import t
from ..i18n import tf
from ..i18n import speech_language
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gdk
from ..ui_icons import EMOJI_ICON_MAP as _EICON
from ..config import global_log, set_margins
from ..database import is_cache_validated, mark_cache_validated

from .stt import _ensure_whisper_server, _recognize_audio_standalone, _safe_pyaudio_new
from ..multiline_input import MultilineInput
from .inference import _hard_wrap
from .tts import speak_ai_response


class _ChatView(Gtk.Box):
    """Vue de conversation façon chatbot (bulles + barre de saisie en bas),
    dans le même esprit que le panneau Terminal : historique qui défile en
    haut, ligne de saisie + bouton d'envoi en bas. Réutilisée par l'Élaborateur
    et l'Analyseur de logs pour remplacer le formulaire figé par un vrai fil
    de conversation."""
    def __init__(self, placeholder=None, on_send=None, get_config=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        if placeholder is None:  # texte i18n résolu à la construction (un défaut d'argument est évalué avant le choix de la langue)
            placeholder = t("ai_engine/chat_view.py:r:placeholder")
        self.on_send = on_send
        self._get_config = get_config

        # Import différé pour éviter tout souci d'import circulaire avec le
        # package widgets (ai_engine est lui-même importé par block_editor_view,
        # qui fait partie du package widgets).
        from ..widgets.spectrogram_widget import SpectrogramWidget

        self.messages_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(self.messages_box, 10)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        scroll.add_css_class("chat-scroll")
        scroll.set_child(self.messages_box)
        self._scroll = scroll
        self.append(scroll)

        input_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        input_bar.add_css_class("chat-input-bar")
        self._input_bar = input_bar
        # Champ de texte long (plusieurs lignes, hauteur adaptée au texte) : Entrée envoie, Maj+Entrée = nouvelle ligne
        self.entry = MultilineInput(max_lines=10)
        self.entry.set_placeholder_text(placeholder)
        self.entry.connect("submit", self._on_send_clicked)

        self.spinner = SpinnerPct()
        self.spinner.set_visible(False)
        self.spinner.stop()

        # Bouton micro 🎙️ : Démarrer / Pause-Reprendre (toggle), + Terminer/Annuler
        # à côté, visibles uniquement pendant l'écoute — contrôle 100% manuel,
        # aucun arrêt ni envoi automatique.
        self.btn_mic = Gtk.Button()
        self.btn_mic.add_css_class("whatsapp-btn")
        self.btn_mic.set_tooltip_text(t("ai_engine.py:459:39"))
        self.btn_mic.set_icon_name("audio-input-microphone-symbolic")
        self.btn_mic.connect("clicked", self._on_mic_clicked)

        self.btn_mic_finish = Gtk.Button()
        self.btn_mic_finish.add_css_class("whatsapp-btn")
        self.btn_mic_finish.set_tooltip_text(t("ai_engine.py:465:46"))
        self.btn_mic_finish.set_icon_name("emblem-ok-symbolic")
        self.btn_mic_finish.connect("clicked", self._on_mic_finish_clicked)
        self.btn_mic_finish.set_visible(False)

        self.btn_mic_cancel = Gtk.Button()
        self.btn_mic_cancel.add_css_class("whatsapp-btn")
        self.btn_mic_cancel.set_tooltip_text(t("ai_engine.py:472:46"))
        self.btn_mic_cancel.set_icon_name("window-close-symbolic")
        self.btn_mic_cancel.connect("clicked", self._on_mic_cancel_clicked)
        self.btn_mic_cancel.set_visible(False)

        self._mic_recording = False   # True dès Démarrer jusqu'à Terminer/Annuler (englobe la pause)
        self._mic_paused = False      # True pendant une pause (capture suspendue, pas de coupure)
        self._mic_cancelled = False
        self._mic_frames = []         # tampon audio brut (frames PCM16) de la session en cours
        self._mic_frames_lock = threading.Lock()
        self._mic_stop_capture = None  # callable pour arrêter le thread de capture proprement
        self._mic_session = 0

        # Indicateur d'enregistrement façon magnétophone : point rouge qui
        # clignote + compteur de temps écoulé, visible uniquement pendant
        # l'écoute (quel que soit le moteur STT : google/sphinx/whispercpp).
        self.rec_indicator = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self.rec_indicator.add_css_class("rec-indicator")
        self.rec_dot = Gtk.Label(label="●")
        self.rec_dot.add_css_class("rec-dot")
        self.rec_time_label = Gtk.Label(label="0:00")
        self.rec_time_label.add_css_class("rec-time")
        self.rec_indicator.append(self.rec_dot)
        self.rec_indicator.append(self.rec_time_label)
        self.rec_indicator.set_visible(False)
        self._rec_blink_id = None
        self._rec_timer_id = None
        self._rec_dot_on = True
        self._rec_elapsed = 0

        # Spectrogramme temps réel : visualise le micro pendant l'écoute,
        # quel que soit le moteur STT choisi (google/sphinx/whispercpp).
        self.spectrogram = SpectrogramWidget()
        self.spectrogram.set_visible(False)

        self.btn_send = Gtk.Button()
        self.btn_send.add_css_class("whatsapp-btn")
        self.btn_send.set_tooltip_text(t("ai_engine.py:509:40"))
        self.btn_send.set_icon_name("mail-send-symbolic")
        self.btn_send.connect("clicked", self._on_send_clicked)

        input_bar.append(self.entry)
        input_bar.append(self.rec_indicator)
        input_bar.append(self.spinner)
        input_bar.append(self.btn_mic)
        input_bar.append(self.btn_mic_finish)
        input_bar.append(self.btn_mic_cancel)
        input_bar.append(self.btn_send)
        for w in (self.rec_indicator, self.spinner, self.btn_mic, self.btn_mic_finish, self.btn_mic_cancel, self.btn_send):
            w.set_valign(Gtk.Align.END)   # le champ grandit : les boutons restent alignés sur sa dernière ligne
        self.append(self.spectrogram)
        self.append(input_bar)

    # ── Indicateur d'enregistrement (magnétophone) ──────────────────────────────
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
            self.rec_dot.set_opacity(0.4)  # point fixe (non clignotant) = en pause
            return True
        self._rec_dot_on = not self._rec_dot_on
        self.rec_dot.set_opacity(1.0 if self._rec_dot_on else 0.25)
        return True

    def _tick_rec_timer(self):
        if not self._mic_recording:
            self._rec_timer_id = None
            return False
        if self._mic_paused:
            return True  # le chrono se fige pendant la pause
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

    # ── Micro / STT ───────────────────────────────────────────────────────────
    # Contrôle 100% manuel, identique pour les 3 moteurs (google/sphinx/whispercpp) :
    # un seul thread de capture audio brute (PyAudio) alimente à la fois le
    # spectrogramme et un tampon de frames ; Pause suspend juste l'ajout de
    # frames (le flux micro reste ouvert, rien n'est coupé) ; Terminer clôt la
    # capture et lance la reconnaissance sur l'audio accumulé ; Annuler jette
    # le tampon sans jamais transcrire. Dans tous les cas, le résultat n'est
    # QUE déposé dans le champ de texte pour relecture — l'envoi reste un
    # geste explicite de l'utilisateur (clic sur 📤 ou touche Entrée).
    def _stt_config(self) -> dict:
        """Lit la config STT depuis le callable fourni ou la config globale."""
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

    def _on_mic_clicked(self, *_):
        if self._mic_recording:
            # Pendant l'écoute, le bouton principal bascule Pause <-> Reprendre.
            self._toggle_mic_pause()
            return
        cfg = self._stt_config()
        if not cfg.get("stt_enabled", True):
            return
        engine = cfg.get("stt_engine", "google")
        lang = speech_language(cfg)
        sphinx_model_dir = cfg.get("sphinx_model_dir", "").strip()
        sphinx_lm_path = cfg.get("sphinx_lm_path", "").strip()
        sphinx_dict_path = cfg.get("sphinx_dict_path", "").strip()
        self._mic_recording = True
        self._mic_paused = False
        self._mic_cancelled = False
        self._mic_frames = []
        self._mic_stop_capture = None
        self._mic_session += 1
        session = self._mic_session

        self.btn_mic.add_css_class("destructive-action")
        self.btn_mic.set_icon_name("media-playback-pause-symbolic")
        self.btn_mic.set_tooltip_text(t("ai_engine.py:619:39"))
        self.btn_mic_finish.set_visible(True)
        self.btn_mic_cancel.set_visible(True)
        self._start_rec_indicator()
        global_log(tf("ai_engine/chat_view.py:log:232:19", engine, lang))

        threading.Thread(
            target=self._thread_capture_audio,
            args=(session,),
            daemon=True,
        ).start()

    def _toggle_mic_pause(self):
        self._mic_paused = not self._mic_paused
        if self._mic_paused:
            global_log(t("ai_engine/chat_view.py:log:243:23"))
            self.btn_mic.set_icon_name("media-playback-start-symbolic")
            self.btn_mic.set_tooltip_text(t("ai_engine.py:636:43"))
        else:
            global_log(t("ai_engine/chat_view.py:log:247:23"))
            self.btn_mic.set_icon_name("media-playback-pause-symbolic")
            self.btn_mic.set_tooltip_text(t("ai_engine.py:640:43"))

    def _on_mic_cancel_clicked(self, *_):
        """Annuler : jette le tampon audio, aucune transcription n'est lancée."""
        global_log(t("ai_engine/chat_view.py:log:253:19"))
        self._mic_cancelled = True
        self._end_mic_session(transcribe=False)

    def _on_mic_finish_clicked(self, *_):
        """Terminer : clôt la capture et lance la reconnaissance sur l'audio accumulé."""
        global_log(t("ai_engine/chat_view.py:log:259:19"))
        self._end_mic_session(transcribe=True)

    def _end_mic_session(self, transcribe: bool):
        session = self._mic_session
        stopper = self._mic_stop_capture
        self._mic_recording = False  # signale au thread de capture de s'arrêter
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
            self.entry.grab_focus()
            self.show_toast(t("ai_engine/chat_view.py:274:29")) if hasattr(self, "show_toast") else None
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
        self.btn_mic.set_tooltip_text(t("ai_engine.py:691:39"))
        self.btn_mic.set_icon_name("audio-input-microphone-symbolic")
        self.btn_mic_finish.set_visible(False)
        self.btn_mic_cancel.set_visible(False)

    # ── Capture audio brute unifiée (spectrogramme + tampon de frames) ─────
    def _thread_capture_audio(self, session: int):
        """Ouvre UN SEUL flux micro (PyAudio) pour toute la durée de la session
        (Démarrer → Terminer/Annuler), qu'il traverse ou non des pauses.
        Alimente le spectrogramme en continu, et n'ajoute au tampon de frames
        (utilisé ensuite pour la transcription) que lorsque la session n'est
        pas en pause — c'est ce qui rend Pause/Reprendre possible pour les
        3 moteurs (google/sphinx/whispercpp), sans dépendre de la bibliothèque
        SpeechRecognition qui ne le permet pas nativement."""
        try:
            import pyaudio
        except ImportError:
            msg = t("ai_engine/chat_view.py:r:311:18")
            global_log(tf("ai_engine/chat_view.py:log:318:23", msg))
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
            global_log(t("ai_engine/chat_view.py:log:330:23"))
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
            global_log(tf("ai_engine/chat_view.py:log:343:23", type(e).__name__, e, traceback.format_exc()))
            GLib.idle_add(self._on_capture_error, tf("ai_engine/chat_view.py:r:339:50", e), session)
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
        self.add_message(message, sender="ai", label=t("ai_engine.py:754:54"))

    # ── Reconnaissance vocale sur l'audio déjà capturé (Terminer) ──────────
    def _thread_transcribe_frames(self, frames: list, engine: str, lang: str,
                                   sphinx_model_dir: str, sphinx_lm_path: str, sphinx_dict_path: str,
                                   cfg: dict, session: int):
        """Reçoit les frames PCM16 16kHz mono accumulées pendant l'enregistrement
        et les transcrit selon le moteur choisi. Ne s'exécute qu'une fois,
        déclenché par le bouton ✅ Terminer — jamais automatiquement."""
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
                        error = tf("ai_engine/chat_view.py:r:392:32", resp.status_code, resp.text[:200])
                except requests.exceptions.RequestException as e:
                    error = tf("ai_engine/chat_view.py:r:394:28", host, port, e)
                except Exception as e:
                    error = tf("ai_engine/chat_view.py:r:396:28", e)
                    global_log(tf("ai_engine/chat_view.py:log:403:31", type(e).__name__, e, traceback.format_exc()))
        else:
            try:
                import speech_recognition as sr
                r = sr.Recognizer()
                with sr.AudioFile(io.BytesIO(wav_bytes)) as source:
                    audio = r.record(source)
                text, error = _recognize_audio_standalone(
                    r, audio, engine, lang, sphinx_model_dir, sphinx_lm_path, sphinx_dict_path, cfg)
            except Exception as e:
                error = tf("ai_engine/chat_view.py:r:407:24", type(e).__name__, e)
                global_log(tf("ai_engine/chat_view.py:log:414:27", engine, type(e).__name__, e, traceback.format_exc()))

        if text:
            global_log(tf("ai_engine/chat_view.py:log:417:23", engine, text))
        elif error:
            global_log(tf("ai_engine/chat_view.py:log:419:23", error))

        if self._mic_session == session:
            GLib.idle_add(self._on_transcription_done, text, error, session)

    def _on_transcription_done(self, text: str, error: str, session: int = 0):
        """Retour dans le thread GTK après transcription. Ne fait QUE déposer
        le texte dans le champ de saisie pour relecture — aucun envoi ni
        bulle de chat automatique : l'utilisateur valide lui-même (📤 ou Entrée)."""
        self.spinner.set_visible(False)
        self.spinner.stop()
        if session != self._mic_session:
            return
        if text:
            current = self.entry.get_text()
            sep = " " if current and not current.endswith((" ", "\n")) else ""   # le retour à la ligne se fait tout seul : plus de place sur la ligne
            self.entry.set_text(current + sep + text)
            self.entry.set_position(-1)
            self.entry.grab_focus()
        elif error:
            self.add_message(error, sender="ai", label=t("ai_engine.py:829:56"))
        else:
            self.add_message(t("ai_engine/chat_view.py:g:434:29"), sender="ai", label=t("ai_engine.py:831:98"))
    def _on_send_clicked(self, *_):
        text = self.entry.get_text().strip()
        if not text or not self.on_send:
            return
        # Vider l'entry EN PREMIER, avant d'appeler on_send : si on_send
        # prend du temps et que l'utilisateur ré-appuie sur Entrée, le 2e
        # appel verra un entry vide et sortira proprement au lieu de
        # renvoyer le même texte → cause classique de "même réponse
        # plusieurs fois" signalée par l'utilisateur. On vide aussi le
        # entry *immédiatement* (pas après l'appel), pour la même raison.
        self.entry.set_text("")
        self.on_send(text)

    def _on_send_clicked_with_text(self, text: str):
        """Envoie un message programmatique (ex: boutons rapides IA)."""
        if text and self.on_send:
            self.on_send(text)

    def add_message(self, text: str, sender: str = "ai", label: str = None,
                    intent_key: str = None, cache_type: str = None) -> Gtk.Label:
        if sender == "user":
            self.last_user_prompt = text  # repris par Deeper : prompt, puis nom du fichier, puis contenu
        bubble = Gtk.Label(label=_hard_wrap(text, width=70))
        bubble.set_wrap(True)
        bubble.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        bubble.set_xalign(0)
        bubble.set_justify(Gtk.Justification.LEFT)
        bubble.set_selectable(True)
        bubble.set_max_width_chars(64)
        # Filet de sécurité anti-débordement : max_width_chars seul ne borne
        # que la largeur "naturelle" (préférée) du label, pas sa largeur
        # minimale de calcul — avec une bulle sélectionnable (selectable),
        # GTK peut quand même redemander la largeur complète du texte et
        # pousser toute la fenêtre au-delà de l'écran (bug rapporté). On
        # pose donc en plus une largeur MAX en pixels, contrainte dure que
        # GTK doit respecter, quelle que soit la longueur du texte.
        bubble.set_size_request(480, -1)
        bubble.set_hexpand(False)
        bubble.add_css_class("chat-bubble-user" if sender == "user" else "chat-bubble-ai")

        wrapper = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        wrapper.set_halign(Gtk.Align.END if sender == "user" else Gtk.Align.START)
        wrapper.set_hexpand(False)
        if label:
            lbl = Gtk.Label(label=label)
            lbl.add_css_class("chat-bubble-sender")
            lbl.set_xalign(1 if sender == "user" else 0)
            wrapper.append(lbl)
        wrapper.append(bubble)

        # Barre d'actions sous la bulle : copier + (valider si applicable).
        # On regroupe les deux boutons dans une Gtk.Box horizontale pour
        # qu'ils restent visuellement cohérents quel que soit le sender.
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        actions.set_halign(Gtk.Align.END if sender == "user" else Gtk.Align.START)
        actions.set_hexpand(False)

        # Bouton copier individuel : chaque bulle peut être copiée seule,
        # sans dépendre du bouton global "Copier la dernière réponse". On
        # copie le texte ORIGINAL (avant le hard-wrap d'affichage) pour ne
        # jamais coller de retours à la ligne artificiels dans le résultat.
        btn_copy_msg = Gtk.Button()
        btn_copy_msg.add_css_class("block-action-btn")
        btn_copy_msg.add_css_class("chat-bubble-copy-btn")
        btn_copy_msg.set_tooltip_text(t("ai_engine.py:894:39"))
        btn_copy_msg.set_icon_name("edit-copy-symbolic")
        btn_copy_msg.connect("clicked", lambda *_: self._copy_message(text, btn_copy_msg))
        actions.append(btn_copy_msg)

        # Bouton ✅ "Valider" — visible sur TOUTES les vraies bulles IA
        # (sender="ai" + un label de rôle, ce qui exclut les messages
        # d'erreur / d'aide). C'est volontairement plus permissif que la
        # condition d'origine : on veut que l'utilisateur voie le bouton
        # systématiquement, même si la bulle n'est pas encore reliée au
        # cache (intent_key manquant). Dans ce cas, le bouton agit
        # comme un marqueur visuel mais ne touche pas la DB. Le tooltip
        # reflète l'état réel.
        is_cacheable = bool(intent_key and cache_type in ("cmd", "block", "process"))
        if sender == "ai" and label:
            btn_validate = Gtk.Button()
            btn_validate.add_css_class("block-action-btn")
            btn_validate.add_css_class("chat-bubble-validate-btn")
            if is_cacheable:
                btn_validate.set_tooltip_text(
                    t("ai_engine/chat_view.py:g:517:20")
                )
                _already_validated = is_cache_validated(intent_key, cache_type)
                self._render_validate_icon(btn_validate, _already_validated)
            else:
                # Bulle IA sans cache_type (ex: Élaborateur, Compilateur C++,
                # ou une bulle d'erreur/locale). On affiche quand même le
                # bouton pour rester cohérent, mais sans état DB.
                btn_validate.set_tooltip_text(
                    t("ai_engine/chat_view.py:g:526:20")
                )
                btn_validate.set_sensitive(False)  # gris\u00e9 pour signaler \"non applicable\"
                self._render_validate_icon(btn_validate, False)
            btn_validate.connect("clicked", lambda *_: self._on_validate_clicked(
                intent_key or "", cache_type or "", btn_validate
            ))
            actions.append(btn_validate)

        wrapper.append(actions)
        self.messages_box.append(wrapper)
        GLib.idle_add(self._scroll_to_bottom)
        # Réponse vocale automatique : si activée dans les réglages, chaque
        # bulle IA (hors messages STT internes) est lue à voix haute.
        if sender == "ai" and label != "🎤 STT":
            speak_ai_response(text, self._stt_config())
        return bubble

    @staticmethod
    def _render_validate_icon(btn: Gtk.Button, validated: bool):
        """Met à jour l'icône et la classe CSS du bouton Valider selon l'état.
        Icône ✓ (object-select-symbolic) quand validé, ☐ vide sinon
        (checkbox-symbolic). La classe CSS `validated` permet de teinter
        le bouton (vert par ex.) via le thème."""
        icon = "✅" if validated else "☐"
        btn.set_icon_name(_EICON.get(icon.strip(), "emblem-ok-symbolic"))
        if validated:
            btn.add_css_class("validated")
        else:
            btn.remove_css_class("validated")

    def _on_validate_clicked(self, intent: str, cache_type: str, btn: Gtk.Button):
        """Bascule l'état validé. Le toggle visuel se fait toujours,
        même si la mise à jour DB échoue (réponse pas encore en cache)."""
        current = is_cache_validated(intent, cache_type)
        new_state = not current
        # Toggle visuel immédiat — ne pas attendre la DB
        self._render_validate_icon(btn, new_state)
        # Tentative de persistance en DB
        ok = mark_cache_validated(intent, cache_type, new_state)
        if not ok:
            global_log(tf("ai_engine/chat_view.py:log:575:23", intent[:40]))
        if hasattr(self, "on_validation_result") and self.on_validation_result:
            try:
                self.on_validation_result(intent, cache_type, new_state if ok else None)
            except Exception as e:
                global_log(tf("ai_engine/chat_view.py:log:580:27", e))
    def _copy_message(self, text: str, btn: Gtk.Button):
        Gdk.Display.get_default().get_clipboard().set(text)
        # Petit retour visuel immédiat sur le bouton lui-même (pas besoin
        # d'un show_toast externe, _ChatView est un composant générique
        # réutilisé par plusieurs dialogues qui n'ont pas tous un toast).
        btn.set_icon_name("emblem-ok-symbolic")
        def _restore():
            btn.set_icon_name("edit-copy-symbolic")
            return False
        GLib.timeout_add(1200, _restore)

    def set_deeper(self, context, on_bring_back=None, ai_engine=None, multi=False,
                   project_root=None, get_project_files=None, on_download_project=None, on_open_file=None,
                   single_target=True):
        """Ajoute le bouton Deeper (IA web + contexte + ramener) dans la barre de saisie —
        voir widgets/deeper.py pour le contrat (import différé : circularité widgets).
        multi=True : on_bring_back reçoit une LISTE de textes (captures accumulées),
        envoyée en un seul appel via le bouton Envoyer de Deeper.

        Paramètres additionnels (mode projet dissous — gardés pour compatibilité d'appel,
        ignorés par open_deeper) : project_root, get_project_files, on_download_project, on_open_file.

        single_target=True par défaut (§correctif, demande dictée) : une _ChatView vit toujours
        dans UN dialogue de modification/explication IA à destination unique — « ramener » doit y
        revenir directement (voir on_bring_back de l'appelant), jamais proposer de choix de
        destination, même si `context` a plusieurs éléments (ex. AIModificationDialog : bloc +
        fichier entier, deux éléments de CONTEXTE pour l'IA, pas deux destinations)."""
        from ..widgets.deeper import deeper_button, LabelPrompt
        src = context

        def context():  # chaque élément porte le dernier prompt envoyé dans ce chat (s'il y en a un)
            items = list(src() if callable(src) else src)
            p = getattr(self, "last_user_prompt", "")
            return [(LabelPrompt(l, p), x) for l, x in items] if p else items
        btn = deeper_button(context, on_bring_back, ai_engine, multi,
                          project_root, get_project_files, on_download_project, on_open_file,
                          single_target)
        btn.add_css_class("whatsapp-btn")
        self.deeper_btn = btn  # déclenchable de l'extérieur (bouton Deeper des cartes de bloc)
        self._input_bar.insert_child_after(btn, self.spinner)

    def set_busy(self, busy: bool):
        self.spinner.set_visible(busy)
        if busy: self.spinner.start()
        else: self.spinner.stop()
        self.btn_send.set_sensitive(not busy)
        self.entry.set_sensitive(not busy)

    def _scroll_to_bottom(self):
        adj = self._scroll.get_vadjustment()
        if adj: adj.set_value(adj.get_upper())
        return False
