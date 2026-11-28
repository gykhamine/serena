"""Enregistrement de la voix d'une diapositive au micro (PyAudio) : fenêtre modale à trois gestes — enregistrer, arrêter, utiliser. Le son brut est rendu à
l'appelant (studio), qui le convertit en WAV interne avec presentation_core.voice_save_pcm ; rien n'est écrit ici."""
from __future__ import annotations
import array, threading
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from .. import presentation_core as pc
from ..i18n import t, tf
from ..ui_icons import icon_button

P = "widgets/presentation_voice.py:"
_CHUNK = 1024


def available() -> bool:
    """PyAudio est-il installé ? (le message d'absence est celui du studio : « il manque … »)."""
    try:
        import pyaudio  # noqa: F401
    except ImportError:
        return False
    return True


class VoiceRecorder(Gtk.Window):
    """on_done(octets, fréquence) est appelé quand l'utilisateur valide ; fermer la fenêtre ou annuler n'appelle rien."""

    def __init__(self, parent, on_done):
        super().__init__(modal=True, transient_for=parent, title=t(P + "title"), default_width=360, resizable=False)
        self._done = on_done; self._chunks: list[bytes] = []; self._rate = pc.VOICE_RATE; self._stop = threading.Event(); self._thread = None
        self._level = 0.0; self._secs = 0.0; self._tick_id = 0
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_top=14, margin_bottom=14, margin_start=14, margin_end=14); self.set_child(box)
        self._info = Gtk.Label(label=t(P + "hint"), wrap=True, xalign=0); box.append(self._info)
        self._bar = Gtk.LevelBar(min_value=0, max_value=1); box.append(self._bar)
        row = Gtk.Box(spacing=6, halign=Gtk.Align.CENTER); box.append(row)
        self._rec = icon_button("pres_voice_rec", suggested=True); self._rec.connect("clicked", self._start); row.append(self._rec)
        self._halt = icon_button("pres_voice_stop"); self._halt.connect("clicked", self._finish_recording); self._halt.set_sensitive(False); row.append(self._halt)
        self._use = icon_button("pres_voice_use", suggested=True); self._use.connect("clicked", self._validate); self._use.set_sensitive(False); row.append(self._use)
        cancel = icon_button("pres_voice_cancel"); cancel.connect("clicked", lambda *_: self.close()); row.append(cancel)
        self.connect("close-request", self._on_close)

    # ── enregistrement (fil séparé : l'interface ne se fige jamais) ──────────────────────────────────────────────────────────
    def _start(self, *_):
        self._chunks = []; self._stop.clear(); self._secs = 0.0; self._level = 0.0
        self._rec.set_sensitive(False); self._halt.set_sensitive(True); self._use.set_sensitive(False)
        self._info.set_label(t(P + "recording"))
        self._thread = threading.Thread(target=self._run, daemon=True); self._thread.start()
        self._tick_id = GLib.timeout_add(100, self._tick)

    def _run(self):
        try:
            import pyaudio
            pa = pyaudio.PyAudio()
        except Exception as e:
            GLib.idle_add(self._failed, e); return
        stream = None
        try:
            for rate in (pc.VOICE_RATE, None):   # 44,1 kHz si le micro l'accepte, sinon sa fréquence native (rééchantillonnée ensuite)
                try:
                    r = rate or int(pa.get_default_input_device_info()["defaultSampleRate"])
                    stream = pa.open(format=pyaudio.paInt16, channels=1, rate=r, input=True, frames_per_buffer=_CHUNK); self._rate = r; break
                except Exception as e:
                    err = e
            if stream is None:
                GLib.idle_add(self._failed, err); return
            while not self._stop.is_set():
                data = stream.read(_CHUNK, exception_on_overflow=False); self._chunks.append(data)
                self._level = max(abs(v) for v in array.array("h", data)) / 32768 if data else 0.0
                self._secs = sum(len(c) for c in self._chunks) / 2 / self._rate
        except Exception as e:
            GLib.idle_add(self._failed, e)
        finally:
            if stream is not None:
                try: stream.stop_stream(); stream.close()
                except Exception: pass
            pa.terminate()

    def _tick(self):
        self._bar.set_value(min(1.0, self._level * 1.5))
        if not self._stop.is_set():
            self._info.set_label(f"{t(P + 'recording')}  {int(self._secs // 60):02d}:{int(self._secs % 60):02d}")
        return not self._stop.is_set()

    def _failed(self, err):
        self._stop.set(); self._rec.set_sensitive(True); self._halt.set_sensitive(False); self._info.set_label(tf(P + "error", str(err)))

    def _finish_recording(self, *_):
        self._stop.set()
        if self._thread: self._thread.join(timeout=2)
        self._bar.set_value(0); self._halt.set_sensitive(False); self._rec.set_sensitive(True)
        if self._chunks:
            self._use.set_sensitive(True); self._info.set_label(tf(P + "ready", f"{self._secs:.1f}"))

    def _validate(self, *_):
        self._finish_recording(); data = b"".join(self._chunks); rate = self._rate
        self._chunks = []; self.close()
        if data: self._done(data, rate)

    def _on_close(self, *_):
        self._stop.set()
        return False
