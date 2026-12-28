"""Visionneuse média native : image, vidéo et son affichés dans l'interface, sans WebKit ni GStreamer.

Image : OpenCV (cv2) -> texture GTK ; GIF/WebP animés via cv2.imreadanimation ; SVG et formats inconnus d'OpenCV :
décodeurs de GTK (Gdk.Texture). Vidéo : MoviePy (images) + FFmpeg en flux (son) ; images tirées sur l'horloge audio (sinon l'horloge
murale). Son : PyDub (FFmpeg) décodé en mémoire, sorti par sounddevice, forme d'onde dessinée dans l'interface.
Une bibliothèque absente n'empêche rien d'autre : la vidéo se lit sans son, et le message dit quoi installer.
"""
import shutil
import subprocess
import threading
import time
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib

from ..i18n import t, tf
from ..ui_icons import icon_button, resolve

IMAGE_EXTS = frozenset("png jpg jpeg jpe gif webp svg bmp ico avif apng tif tiff".split())
AUDIO_EXTS = frozenset("mp3 wav ogg oga opus flac m4a aac weba".split())
VIDEO_EXTS = frozenset("mp4 webm ogv m4v mov mkv avi".split())
MEDIA_EXTS = IMAGE_EXTS | AUDIO_EXTS | VIDEO_EXTS
_P = "widgets/media_viewer.py:"
_BLOCK = 2048  # images audio par écriture (≈ 46 ms à 44,1 kHz)


def media_kind(path) -> str | None:
    """'image' / 'audio' / 'video' d'après l'extension, sinon None."""
    e = Path(path).suffix.lower().lstrip(".")
    return "image" if e in IMAGE_EXTS else "audio" if e in AUDIO_EXTS else "video" if e in VIDEO_EXTS else None


def _import(name):
    """Module optionnel (None s'il manque ou si sa bibliothèque système manque : sounddevice lève OSError sans PortAudio)."""
    try:
        return __import__(name)
    except Exception:
        return None


def _moviepy():
    try:
        from moviepy import VideoFileClip      # MoviePy 2.x
    except Exception:
        try:
            from moviepy.editor import VideoFileClip   # MoviePy 1.x
        except Exception:
            return None
    return VideoFileClip


def missing_packages(kind: str) -> list[str]:
    """Paquets pip nécessaires à ce type de fichier et absents."""
    need = {"image": [("cv2", "opencv-python"), ("numpy", "numpy")],
            "video": [("numpy", "numpy"), ("moviepy", "moviepy")],
            "audio": [("numpy", "numpy"), ("pydub", "pydub"), ("sounddevice", "sounddevice")]}[kind]
    return [pip for mod, pip in need if (_moviepy() is None if mod == "moviepy" else _import(mod) is None)]


# ── fonctions pures (testables sans GTK) ─────────────────────────────
def to_rgba(arr):
    """Tableau OpenCV (gris, BGR ou BGRA, 8 ou 16 bits) -> RGBA 8 bits contigu."""
    cv2, np = _import("cv2"), _import("numpy")
    if arr.dtype != np.uint8:
        arr = (arr.astype(np.float32) * (255.0 / (65535.0 if arr.dtype == np.uint16 else max(float(arr.max()), 1.0)))).astype(np.uint8)
    if arr.ndim == 3 and arr.shape[2] == 1:
        arr = arr[:, :, 0]
    code = cv2.COLOR_GRAY2RGBA if arr.ndim == 2 else cv2.COLOR_BGR2RGBA if arr.shape[2] == 3 else cv2.COLOR_BGRA2RGBA
    return np.ascontiguousarray(cv2.cvtColor(arr, code))


def load_image(path):
    """[(RGBA, durée_ms)] : une image fixe = une entrée ; GIF/WebP animés = une entrée par image. [] si OpenCV ne sait pas lire."""
    cv2, np = _import("cv2"), _import("numpy")
    if cv2 is None or np is None:
        return []
    if Path(path).suffix.lower() in (".gif", ".webp", ".apng") and hasattr(cv2, "imreadanimation"):
        try:
            ok, anim = cv2.imreadanimation(str(path))
            if ok and len(anim.frames) > 1:
                return [(to_rgba(f), max(int(d), 20)) for f, d in zip(anim.frames, anim.durations)]
        except Exception:
            pass
    try:
        arr = cv2.imdecode(np.fromfile(str(path), dtype=np.uint8), cv2.IMREAD_UNCHANGED)  # fromfile : chemins accentués
    except Exception:
        return []
    return [] if arr is None else [(to_rgba(arr), 0)]


def waveform_peaks(samples, n=800):
    """(n, 2) min/max normalisés (-1..1) d'un tableau (frames, canaux) int16, pour la forme d'onde."""
    np = _import("numpy")
    top, bottom = samples.max(axis=1), samples.min(axis=1)       # tous canaux confondus
    size = max(len(top) // n, 1)
    cut = (len(top) // size) * size
    return np.stack([bottom[:cut].reshape(-1, size).min(axis=1), top[:cut].reshape(-1, size).max(axis=1)], axis=1) / 32768.0


def fmt_time(s: float) -> str:
    s = int(max(s, 0))
    return f"{s // 3600}:{s % 3600 // 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


# ── sortie audio ─────────────────────────────────────────────────────
class _ArraySource:
    """Son entièrement décodé (PyDub) : (frames, canaux) int16."""
    def __init__(self, samples, rate):
        self.samples, self.rate, self.channels = samples, rate, samples.shape[1]
        self.duration = len(samples) / rate

    def read(self, pos, n):
        return self.samples[pos:pos + n]


def _ffmpeg():
    """Exécutable FFmpeg : celui de MoviePy (imageio-ffmpeg) sinon celui du système."""
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return shutil.which("ffmpeg")


class _PipeSource:
    """Piste audio d'une vidéo : un FFmpeg séparé sort du PCM 16 bits stéréo 44,1 kHz en flux, relancé à chaque saut.
    Indépendant du lecteur audio de MoviePy (dont un échec rendait la vidéo muette sans rien dire)."""
    rate, channels = 44100, 2

    def __init__(self, path, duration):
        self.path, self.duration, self._p, self._at, self._closed = str(path), float(duration or 0), None, 0, False

    def _start(self, pos):
        self.close(False)
        self._p = subprocess.Popen([_ffmpeg(), "-v", "quiet", "-ss", f"{pos / self.rate:.3f}", "-i", self.path, "-vn", "-f", "s16le",
                                    "-ac", str(self.channels), "-ar", str(self.rate), "-"],
                                   stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL)
        self._at = pos

    def read(self, pos, n):
        np, step = _import("numpy"), 2 * self.channels
        if self._closed:
            return np.zeros((0, self.channels), np.int16)
        if self._p is None or pos != self._at:
            self._start(pos)
        buf = self._p.stdout.read(n * step)
        arr = np.frombuffer(buf[:len(buf) // step * step], np.int16).reshape(-1, self.channels)
        self._at += len(arr)
        return arr

    def close(self, final=True):
        self._closed = self._closed or final
        p, self._p = self._p, None
        if p is not None:
            p.kill()
            p.wait()
            p.stdout.close()


class AudioEngine:
    """Lecture par sounddevice (écriture bloquante dans un fil). position() = horloge de référence de la vidéo."""
    def __init__(self, source, volume=1.0):
        sd = _import("sounddevice")
        self.src, self.volume, self._pos, self._gen = source, volume, 0, 0
        self._play, self._stop, self.ended = threading.Event(), False, False
        self._lock = threading.Lock()
        self._sd = sd
        self._stream = sd.OutputStream(samplerate=source.rate, channels=source.channels, dtype="int16", blocksize=_BLOCK)
        self._stream.start()
        self._th = threading.Thread(target=self._run, daemon=True)
        self._th.start()

    speed = 1.0

    def _run(self):
        try:
            self._lire()
        finally:
            self._liberer()

    def _lire(self):
        while not self._stop:
            if not self._play.wait(0.2):
                continue
            if self._stop:
                break
            with self._lock:
                pos, gen = self._pos, self._gen
            try:
                v = self.speed
                chunk = self.src.read(pos, int(_BLOCK * v))
                lus = len(chunk)
                if not len(chunk):
                    self.ended = True
                    self._play.clear()
                    continue
                if v != 1.0:
                    np = _import("numpy")
                    chunk = np.ascontiguousarray(chunk[(np.arange(int(lus / v)) * v).astype(int)])
                if self.volume < 0.999:
                    chunk = (chunk.astype("float32") * self.volume).astype("int16")
                self._stream.write(chunk)
            except Exception:
                self._play.clear()
                continue
            with self._lock:
                if gen == self._gen:
                    self._pos = pos + lus

    def play(self):
        self.ended = False
        self._play.set()

    def pause(self):
        self._play.clear()

    def seek(self, seconds):
        with self._lock:
            self._pos, self._gen = max(int(seconds * self.src.rate), 0), self._gen + 1
        self.ended = False

    def position(self) -> float:
        with self._lock:
            return max(self._pos / self.src.rate - (self._stream.latency if self._play.is_set() else 0.0), 0.0)

    def close(self):
        # Ne touche pas au flux ici : le fil de lecture peut être dans write() (PortAudio planterait tout le processus).
        self._stop = True
        self._play.set()

    def _liberer(self):
        """Appelé par le fil de lecture lui-même, une fois sorti de sa boucle."""
        for fermer in (self._stream.abort, self._stream.close, getattr(self.src, "close", lambda: None)):
            try:
                fermer()
            except Exception:
                pass


# ── widget ───────────────────────────────────────────────────────────
class MediaViewer(Gtk.Box):
    """open(path) affiche l'image, la vidéo ou le son ; stop() coupe tout ; close() libère les décodeurs."""

    _ZMIN, _ZMAX = 0.1, 8.0

    def __init__(self):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_vexpand(True)
        self.set_hexpand(True)
        self._kind = self._clip = self._engine = self._peaks = None
        self._tex_anim, self._anim_i, self._anim_src, self._tick_src = [], 0, 0, 0
        self._zoom, self._fit = 1.0, True
        self._tok = 0                         # jeton : un chargement obsolète est ignoré
        self._playing, self._duration, self._pos_clock = False, 0.0, (0.0, 0.0)  # (t_mur, t_média) quand on a démarré
        self._frame_lock, self._latest, self._shown = threading.Lock(), None, None
        self._want_t = 0.0
        self._wake, self._worker_stop = threading.Event(), False

        self._pic = Gtk.Picture()
        self._pic.set_content_fit(Gtk.ContentFit.CONTAIN)
        self._pic.set_can_shrink(True)
        self._scroll = Gtk.ScrolledWindow()
        self._scroll.set_vexpand(True)
        self._scroll.set_hexpand(True)
        self._scroll.set_child(self._pic)
        wheel = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)
        wheel.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
        wheel.connect("scroll", self._on_wheel)
        self._scroll.add_controller(wheel)

        self._wave = Gtk.DrawingArea()
        self._wave.set_content_height(120)
        self._wave.set_valign(Gtk.Align.START)
        self._wave.set_hexpand(True)
        self._wave.set_draw_func(self._draw_wave)
        click = Gtk.GestureClick()
        click.connect("pressed", lambda g, n, x, y: self.seek(x / max(self._wave.get_width(), 1) * self._duration))
        self._wave.add_controller(click)

        self._msg = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER, vexpand=True, hexpand=True)
        self._msg.add_css_class("dim-label")

        self._stack = Gtk.Stack(vhomogeneous=False)
        self._stack.set_vexpand(True)
        for name, w in (("image", self._scroll), ("wave", self._wave), ("msg", self._msg)):
            self._stack.add_named(w, name)
        self.append(self._stack)

        self.set_focusable(True)      # le clavier (Espace, ←/→) agit dès l'ouverture
        self._bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for m in ("start", "end", "top", "bottom"):
            getattr(self._bar, f"set_margin_{m}")(6)
        self._btn_play = Gtk.Button(icon_name=resolve("media_play")[0], css_classes=["flat"])
        self._btn_play.set_tooltip_text(resolve("media_play")[1])
        self._btn_play.connect("clicked", lambda *_: self.toggle())
        self._seek = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.1)
        self._seek.set_hexpand(True)
        self._seek.set_draw_value(False)
        self._seek.connect("change-value", lambda s, st, v: (self.seek(v), False)[1])
        self._lbl = Gtk.Label(label="0:00 / 0:00")
        self._lbl.add_css_class("dim-label")
        self._vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 1, 0.05)
        self._vol.set_value(1.0)
        self._vol.set_draw_value(False)
        self._vol.set_size_request(90, -1)
        self._vol.connect("value-changed", self._on_volume)
        keys = Gtk.EventControllerKey()
        keys.connect("key-pressed", self._on_key)
        self.add_controller(keys)
        self._media_ctl = [self._btn_play, self._seek, self._lbl, self._vol]
        for w in self._media_ctl:
            self._bar.append(w)

        self._zoom_ctl = []
        for key, cb in (("zoom_out", lambda *_: self._set_zoom(self._zoom / 1.25)), ("zoom_in", lambda *_: self._set_zoom(self._zoom * 1.25)),
                        ("zoom_reset", lambda *_: self._set_zoom(1.0)), ("media_fit", lambda *_: self._set_fit())):
            b = icon_button(key, css_classes=["flat"])
            b.connect("clicked", cb)
            self._zoom_ctl.append(b)
            self._bar.append(b)
        self._info = Gtk.Label(xalign=0, hexpand=True)
        self._info.add_css_class("dim-label")
        self._bar.append(self._info)
        self.append(self._bar)
        self._nav = Gtk.Box(spacing=12, halign=Gtk.Align.CENTER, margin_bottom=6, visible=False)
        for icone, action in (("media-skip-backward-symbolic", lambda: self._voisin(-1)),
                              ("media-seek-backward-symbolic", lambda: self.seek(self._clock() - 10)),
                              ("media-seek-forward-symbolic", lambda: self.seek(self._clock() + 10)),
                              ("media-skip-forward-symbolic", lambda: self._voisin(1))):
            b = Gtk.Button(icon_name=icone)
            b.connect("clicked", lambda _b, a=action: a())
            self._nav.append(b)
        self._btn_speed = Gtk.Button(label="1×")
        self._btn_speed.connect("clicked", self._on_speed)
        self._nav.append(self._btn_speed)
        self.append(self._nav)

    # ── ouverture ────────────────────────────────────────────────────
    def open(self, path: Path):
        """Affiche le fichier ; ne lève jamais (un échec s'écrit dans la zone d'affichage)."""
        self.stop()
        self._release()
        self._tok += 1
        tok, self._kind = self._tok, media_kind(path)
        for w in self._media_ctl:
            w.set_visible(self._kind in ("audio", "video"))
        audio, self._path = self._kind == "audio", Path(path)
        self._nav.set_visible(audio)
        self._stack.set_vexpand(not audio)
        if audio:      # son : spectre compact, commandes juste dessous
            self.reorder_child_after(self._bar, self._stack)
            self.reorder_child_after(self._nav, self._bar)
        for w in self._zoom_ctl:
            w.set_visible(self._kind == "image")
        self._info.set_text("")
        if self._kind is None:
            return self._message(tf(_P + "unreadable", Path(path).name))
        hard = [p for p in missing_packages(self._kind) if p != "sounddevice"]   # sounddevice manquant : lecture muette, pas un blocage
        if self._kind == "image" and hard:
            return self._open_image_gtk(path)        # sans OpenCV : décodeurs de GTK
        if hard:
            return self._message(tf(_P + "missing", ", ".join(hard)))
        {"image": self._open_image, "video": self._open_video, "audio": self._open_audio}[self._kind](path, tok)
        self.grab_focus()

    def _message(self, text):
        self._msg.set_text(text)
        self._stack.set_visible_child_name("msg")
        for w in self._media_ctl + self._zoom_ctl:
            w.set_visible(False)

    # ── image ────────────────────────────────────────────────────────
    @staticmethod
    def _texture(rgba):
        h, w = rgba.shape[:2]
        return Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.R8G8B8A8, GLib.Bytes.new(rgba.tobytes()), w * 4)

    def _open_image(self, path, _tok):
        frames = load_image(path)
        if not frames:
            return self._open_image_gtk(path)   # SVG, AVIF, ICO… : OpenCV ne sait pas les lire
        self._tex_anim = [(self._texture(a), d) for a, d in frames]
        h, w = frames[0][0].shape[:2]
        self._show_image(self._tex_anim[0][0], f"{w} × {h}")
        if len(self._tex_anim) > 1:
            self._anim_i = 0
            self._anim_src = GLib.timeout_add(self._tex_anim[0][1], self._anim_step)

    def _open_image_gtk(self, path):
        try:
            tex = Gdk.Texture.new_from_filename(str(path))
        except Exception:
            return self._message(tf(_P + "unreadable", Path(path).name))
        self._show_image(tex, f"{tex.get_width()} × {tex.get_height()}")

    def _show_image(self, tex, info):
        self._pic.set_paintable(tex)
        self._info.set_text(info)
        self._zoom, self._fit = 1.0, True
        self._apply_zoom()
        self._stack.set_visible_child_name("image")

    def _anim_step(self):
        self._anim_i = (self._anim_i + 1) % len(self._tex_anim)
        tex, d = self._tex_anim[self._anim_i]
        self._pic.set_paintable(tex)
        self._anim_src = GLib.timeout_add(d, self._anim_step)
        return False

    def _apply_zoom(self):
        tex = self._pic.get_paintable()
        if self._fit or tex is None:
            self._pic.set_can_shrink(True)
            self._pic.set_size_request(-1, -1)
        else:
            self._pic.set_can_shrink(False)
            self._pic.set_size_request(int(tex.get_intrinsic_width() * self._zoom), int(tex.get_intrinsic_height() * self._zoom))

    def _set_zoom(self, z):
        self._zoom, self._fit = max(self._ZMIN, min(self._ZMAX, z)), False
        self._apply_zoom()

    def _set_fit(self):
        self._fit = True
        self._apply_zoom()

    def _on_wheel(self, ctl, _dx, dy):
        if self._kind == "image" and ctl.get_current_event_state() & Gdk.ModifierType.CONTROL_MASK:
            self._set_zoom(self._zoom * (1.1 if dy < 0 else 1 / 1.1))
            return True
        return False

    # ── vidéo ────────────────────────────────────────────────────────
    def _open_video(self, path, tok):
        VideoFileClip = _moviepy()
        if VideoFileClip is None:
            return self._message(tf(_P + "missing", "moviepy"))
        self._message(t(_P + "loading"))
        for w in self._media_ctl:
            w.set_visible(False)
        vol = self._vol.get_value()      # lu ici : un widget GTK ne se touche pas depuis le fil de chargement

        def work():
            try:
                clip = VideoFileClip(str(path))
                audio = None
                if clip.audio is not None and _import("sounddevice") is not None and _ffmpeg():
                    try:
                        audio = AudioEngine(_PipeSource(path, clip.duration), vol)
                    except Exception:
                        audio = None
                return clip, audio
            except Exception as e:
                return e

        def done(res):
            if tok != self._tok:
                if not isinstance(res, Exception):
                    res[0].close()
                    res[1] and res[1].close()
                return
            if isinstance(res, Exception):
                return self._message(tf(_P + "unreadable", f"{Path(path).name} ({res})"))
            self._clip, self._engine = res
            self._duration = float(self._clip.duration or 0)
            self._seek.set_range(0, max(self._duration, 0.1))
            for w in self._media_ctl:
                w.set_visible(True)
            self._vol.set_visible(self._engine is not None)
            self._stack.set_visible_child_name("image")
            self._pic.set_can_shrink(True)
            self._pic.set_size_request(-1, -1)
            w, h = self._clip.size
            self._info.set_text(f"{w} × {h}" + ("" if self._engine or self._clip.audio is None else " — " + t(_P + "no_sound")))
            self._worker_stop = False
            threading.Thread(target=self._video_worker, args=(tok,), daemon=True).start()
            self._want_t = 0.0
            self._wake.set()
            self._tick_src = GLib.timeout_add(33, self._video_tick)
            self.play()
        _run_thread(work, done)

    def _clock(self) -> float:
        """Instant de lecture : horloge audio si elle existe, sinon horloge murale."""
        if self._engine is not None:
            return self._engine.position()
        t0, m0 = self._pos_clock
        return m0 + (time.monotonic() - t0 if self._playing else 0.0)

    def _video_worker(self, tok):
        """Décode hors du fil GTK : ne garde que la dernière image demandée (les images en retard sont sautées)."""
        fps = float(self._clip.fps or 25)
        last, tmax = -1.0, max(self._duration - 1.0 / fps, 0.0)
        while not self._worker_stop and tok == self._tok:
            self._wake.wait(0.5)
            self._wake.clear()
            while not self._worker_stop and tok == self._tok:
                playing = self._playing
                tt = min(self._clock() if playing else self._want_t, tmax)
                if tt != last:
                    last = tt
                    try:
                        frame = self._clip.get_frame(tt)
                    except Exception:
                        frame = None
                    if frame is not None:
                        with self._frame_lock:
                            self._latest = frame
                if not playing:
                    break
                time.sleep(max(0.2 / fps, 0.005))

    def _video_tick(self):
        if self._clip is None:
            self._tick_src = 0
            return False
        with self._frame_lock:
            fr, self._latest = self._latest, None
        if fr is not None and self.get_mapped():   # onglet en arrière-plan : le son et l'horloge continuent, aucune image dessinée
            h, w = fr.shape[:2]
            self._pic.set_paintable(Gdk.MemoryTexture.new(w, h, Gdk.MemoryFormat.R8G8B8, GLib.Bytes.new(fr.tobytes()), w * 3))
        self._sync_ui(self._clock())
        if self._playing and (self._clock() >= self._duration - 0.05 or (self._engine and self._engine.ended)):
            self.pause()   # fin du clip (la piste audio peut finir un peu avant l'image)
            self._sync_ui(self._duration)
        return True

    # ── son ──────────────────────────────────────────────────────────
    def _open_audio(self, path, tok):
        self._message(t(_P + "loading"))

        def work():
            try:
                np, pydub = _import("numpy"), _import("pydub")
                seg = pydub.AudioSegment.from_file(str(path))     # FFmpeg derrière
                arr = np.array(seg.get_array_of_samples()).reshape(-1, seg.channels)
                if not len(arr):
                    raise ValueError("vide")
                if seg.sample_width != 2:
                    arr = (arr.astype(np.float32) * (32767.0 / float(1 << (8 * seg.sample_width - 1)))).astype(np.int16)
                return _ArraySource(arr.astype(np.int16), seg.frame_rate)
            except Exception as e:
                return e

        def done(res):
            if tok != self._tok:
                return
            if isinstance(res, Exception):
                return self._message(tf(_P + "unreadable", f"{Path(path).name} ({res})"))
            self._duration = res.duration
            self._peaks = waveform_peaks(res.samples)
            self._btn_speed.set_label("1×")
            self._info.set_tooltip_text(Path(path).name)
            if _import("sounddevice") is not None:
                try:
                    self._engine = AudioEngine(res, self._vol.get_value())
                except Exception:
                    self._engine = None
            self._seek.set_range(0, max(self._duration, 0.1))
            for w in self._media_ctl:
                w.set_visible(True)
            self._vol.set_visible(self._engine is not None)
            self._info.set_text(f"{res.rate} Hz — {res.channels} " + t(_P + "channels") + ("" if self._engine else " — " + t(_P + "no_output")))
            self._stack.set_visible_child_name("wave")
            self._wave.queue_draw()
            if self._engine:
                self._tick_src = GLib.timeout_add(50, self._audio_tick)
                self.play()
        _run_thread(work, done)

    def _voisin(self, pas):
        """Morceau précédent / suivant : les fichiers audio du même dossier forment la liste de lecture."""
        liste = sorted((p for p in self._path.parent.iterdir() if media_kind(p) == "audio"), key=lambda p: p.name.lower())
        i = liste.index(self._path) + pas if self._path in liste else -1
        if 0 <= i < len(liste):
            self.open(liste[i])
            return True
        return False

    def _on_speed(self, bouton):
        vitesses = (1.0, 1.25, 1.5, 2.0, 0.75)
        if self._engine:
            v = vitesses[(vitesses.index(self._engine.speed) + 1) % len(vitesses)]
            self._engine.speed = v
            bouton.set_label(f"{v:g}×")

    def _audio_tick(self):
        if self._engine is None:
            self._tick_src = 0
            return False
        self._sync_ui(self._engine.position())
        self._wave.queue_draw()
        if self._playing and self._engine.ended:
            self.pause()
            self._sync_ui(self._duration)
            self._tick_src = 0
            if self._voisin(1):      # enchaîne le morceau suivant
                return False
            self._relancer_minuteur()
            return False
        return True

    def _draw_wave(self, _a, cr, w, h):
        cr.set_source_rgba(0.5, 0.5, 0.5, 0.08)
        cr.paint()
        if self._peaks is None or not len(self._peaks):
            return
        n, mid = len(self._peaks), h / 2.0
        cur = (self._engine.position() / self._duration) if (self._engine and self._duration) else 0.0
        for i, (lo, hi) in enumerate(self._peaks):
            x = i * w / n
            done = (i / n) <= cur
            cr.set_source_rgba(*((0.29, 0.64, 0.87, 1.0) if done else (0.5, 0.5, 0.5, 0.8)))
            cr.rectangle(x, mid - hi * mid, max(w / n, 1.0), max((hi - lo) * mid, 1.0))
            cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.9)
        cr.rectangle(cur * w, 0, 2, h)
        cr.fill()

    # ── commandes communes ───────────────────────────────────────────
    def _sync_ui(self, pos):
        self._seek.set_value(min(pos, self._duration))
        self._lbl.set_text(f"{fmt_time(pos)} / {fmt_time(self._duration)}")

    def _set_play_icon(self, playing):
        icon, tip = resolve("media_pause" if playing else "media_play")
        self._btn_play.set_icon_name(icon)
        self._btn_play.set_tooltip_text(tip)

    def play(self):
        if self._kind not in ("audio", "video") or (self._engine is None and self._kind == "audio"):
            return
        if self._clock() >= self._duration - 0.05:
            self.seek(0.0)
        self._playing = True
        self._pos_clock = (time.monotonic(), self._pos_clock[1])
        if self._engine:
            self._engine.play()
        self._relancer_minuteur()   # sans minuteur l'image reste figée
        self._wake.set()
        self._set_play_icon(True)

    def _relancer_minuteur(self):
        """Recrée le minuteur d'images (vidéo) ou de forme d'onde (son) s'il manque."""
        if self._tick_src:
            return
        if self._kind == "video" and self._clip is not None:
            self._tick_src = GLib.timeout_add(33, self._video_tick)
        elif self._kind == "audio" and self._engine is not None:
            self._tick_src = GLib.timeout_add(50, self._audio_tick)

    def pause(self):
        if self._playing:
            t = self._clock()
            self._pos_clock = (time.monotonic(), t)
            self._want_t = t   # le décodeur affiche _want_t à l'arrêt : sans cela il retombait sur la dernière position demandée (la 1re image)
        self._playing = False
        if self._engine:
            self._engine.pause()
        self._wake.set()
        self._set_play_icon(False)

    def toggle(self):
        self.pause() if self._playing else self.play()

    def seek(self, seconds):
        seconds = max(0.0, min(float(seconds), self._duration))
        self._pos_clock = (time.monotonic(), seconds)
        self._want_t = seconds
        if self._engine:
            self._engine.seek(seconds)
        self._wake.set()
        self._sync_ui(seconds)
        self._wave.queue_draw()

    def _on_key(self, _c, keyval, _kc, _state):
        if self._kind not in ("audio", "video"):
            return False
        if keyval == Gdk.KEY_space:
            self.toggle()
        elif keyval in (Gdk.KEY_Left, Gdk.KEY_Right):
            self.seek(self._clock() + (5 if keyval == Gdk.KEY_Right else -5))
        else:
            return False
        return True

    def _on_volume(self, scale):
        if self._engine:
            self._engine.volume = scale.get_value()

    def stop(self):
        """Coupe son et animation (changement d'onglet, fermeture) : plus aucune sortie ni minuteur actifs."""
        if self._playing:
            self._want_t = self._clock()   # reprise au même endroit
        self._playing = False
        for attr in ("_anim_src", "_tick_src"):
            if getattr(self, attr):
                GLib.source_remove(getattr(self, attr))
                setattr(self, attr, 0)
        if self._engine:
            self._engine.pause()
        self._set_play_icon(False)

    def _release(self):
        """Libère clip FFmpeg, flux audio et textures du fichier précédent."""
        self._worker_stop = True
        self._wake.set()
        eng, clip = self._engine, self._clip
        self._engine = self._clip = self._peaks = None
        self._tex_anim, self._latest = [], None
        self._pic.set_paintable(None)
        for obj in (eng, clip):
            try:
                obj and obj.close()
            except Exception:
                pass

    def close(self):
        self._tok += 1
        self.stop()
        self._release()


def _run_thread(work, done):
    """Exécute work() hors du fil GTK puis done(résultat) dans le fil GTK."""
    def run():
        res = work()
        GLib.idle_add(lambda: done(res) and False)
    threading.Thread(target=run, daemon=True).start()
