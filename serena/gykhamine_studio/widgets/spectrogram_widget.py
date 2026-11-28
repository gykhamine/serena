"""Widget de spectrogramme temps réel (analyseur de spectre en barres) pour
visualiser l'enregistrement du microphone pendant l'écoute (STT).

Totalement découplé du moteur de reconnaissance vocale utilisé (google /
sphinx / whispercpp) : on lui pousse simplement des paquets audio bruts PCM
16 bits mono au fil de l'eau via push_pcm16(), et il se charge du calcul de
FFT (via numpy) et du rendu (Cairo). Si numpy n'est pas installé, le widget
reste silencieusement à plat au lieu de planter — l'enregistrement/la
transcription continuent de fonctionner normalement.
"""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk


class SpectrogramWidget(Gtk.DrawingArea):
    """Analyseur de spectre en barres façon égaliseur, mis à jour en temps réel.

    Usage :
        spectro = SpectrogramWidget()
        spectro.push_pcm16(chunk_bytes)   # à chaque paquet audio reçu (thread GTK)
        spectro.reset()                    # remet les barres à plat (fin d'écoute)
    """

    N_BARS = 32                 # nombre de bandes de fréquence affichées
    DEFAULT_RATE = 16000        # taux d'échantillonnage attendu par défaut (comme le pipeline STT de l'app)
    RELEASE = 0.72               # inertie de retombée des barres (plus proche de 1 = plus lent)
    PEAK_FALL = 0.02             # vitesse de retombée du repère de crête

    def __init__(self, rate: int = DEFAULT_RATE, bar_color="#4aa3df",
                 peak_color="#6bcfff", bg_color="#000000"):
        super().__init__()
        self._rate = rate or self.DEFAULT_RATE

        self._bar_color = Gdk.RGBA()
        self._bar_color.parse(bar_color)
        self._peak_color = Gdk.RGBA()
        self._peak_color.parse(peak_color)
        self._bg_color = Gdk.RGBA()
        self._bg_color.parse(bg_color)

        self._levels = [0.0] * self.N_BARS   # hauteur courante de chaque barre (0..1)
        self._peaks = [0.0] * self.N_BARS    # petit repère de crête qui redescend lentement

        self.set_size_request(-1, 48)
        self.set_hexpand(True)
        self.set_draw_func(self._on_draw)
        self.add_css_class("spectrogram")

    def set_rate(self, rate: int):
        """À appeler si le taux d'échantillonnage réel de la capture diffère
        du défaut (n'affecte que l'étiquetage interne, pas le calcul FFT)."""
        self._rate = rate or self.DEFAULT_RATE

    def reset(self):
        """Remet toutes les barres à plat (appelé à l'arrêt de l'écoute)."""
        self._levels = [0.0] * self.N_BARS
        self._peaks = [0.0] * self.N_BARS
        self.queue_draw()

    def push_pcm16(self, chunk: bytes):
        """Reçoit un paquet audio brut PCM 16 bits mono, calcule son spectre
        par FFT et met à jour les barres à afficher.

        Doit être appelé depuis le thread principal GTK — si l'acquisition
        audio se fait dans un thread séparé (cas de l'enregistrement micro),
        appeler via GLib.idle_add(spectro.push_pcm16, chunk).

        Si numpy est indisponible ou le paquet vide/invalide, ne fait rien
        silencieusement : le spectrogramme reste à plat sans jamais
        interrompre l'enregistrement ou la transcription en cours.
        """
        if not chunk:
            return False
        try:
            import numpy as np
        except ImportError:
            return False

        try:
            samples = np.frombuffer(chunk, dtype=np.int16).astype(np.float32) / 32768.0
        except ValueError:
            return False  # paquet de taille impaire ou corrompu : on l'ignore
        if samples.size < 2:
            return False

        # Fenêtrage de Hann pour limiter les fuites spectrales, puis FFT réelle
        window = np.hanning(samples.size)
        spectrum = np.abs(np.fft.rfft(samples * window))
        n_bins = spectrum.size
        if n_bins < 2:
            return False

        # Regroupe les bins FFT en N_BARS bandes sur une échelle
        # logarithmique — plus proche de la perception humaine des
        # fréquences qu'un découpage linéaire.
        edges = np.logspace(0, np.log10(n_bins), self.N_BARS + 1).astype(int)
        edges = np.clip(edges, 0, n_bins - 1)

        new_levels = []
        for i in range(self.N_BARS):
            lo = int(edges[i])
            hi = max(int(edges[i + 1]), lo + 1)
            band = spectrum[lo:hi]
            magnitude = float(band.mean()) if band.size else 0.0
            # Compression logarithmique (dB), normalisée entre 0 et 1
            # sur une plage de -60dB à 0dB.
            db = 20.0 * np.log10(magnitude + 1e-6)
            level = (db + 60.0) / 60.0
            new_levels.append(0.0 if level < 0.0 else (1.0 if level > 1.0 else level))

        # Lissage : attaque immédiate, relâchement progressif (rendu fluide
        # façon égaliseur plutôt qu'un clignotement brut à chaque paquet).
        for i in range(self.N_BARS):
            if new_levels[i] > self._levels[i]:
                self._levels[i] = new_levels[i]
            else:
                self._levels[i] = self._levels[i] * self.RELEASE + new_levels[i] * (1 - self.RELEASE)
            if new_levels[i] >= self._peaks[i]:
                self._peaks[i] = new_levels[i]
            else:
                self._peaks[i] = max(0.0, self._peaks[i] - self.PEAK_FALL)

        self.queue_draw()
        return False  # pour un usage direct via GLib.idle_add (ne pas rappeler)

    def _on_draw(self, area, cr, width, height):
        cr.set_source_rgba(self._bg_color.red, self._bg_color.green,
                            self._bg_color.blue, self._bg_color.alpha)
        cr.paint()
        if width <= 0 or height <= 0:
            return

        n = self.N_BARS
        gap = 2
        bar_w = max(1.0, (width - gap * (n - 1)) / n)

        for i in range(n):
            x = i * (bar_w + gap)

            level = self._levels[i]
            bar_h = level * height
            cr.set_source_rgba(self._bar_color.red, self._bar_color.green,
                                self._bar_color.blue, 0.9)
            cr.rectangle(x, height - bar_h, bar_w, bar_h)
            cr.fill()

            # Repère de crête : petit trait qui redescend lentement au-dessus de la barre
            peak = self._peaks[i]
            if peak > 0.01:
                py = height - peak * height
                cr.set_source_rgba(self._peak_color.red, self._peak_color.green,
                                    self._peak_color.blue, 0.9)
                cr.rectangle(x, max(0, py - 1), bar_w, 2)
                cr.fill()
