"""Spinner accompagné d'une barre de progression en %. Même usage que Gtk.Spinner (start, stop, set_size_request).

set_fraction(p) affiche un pourcentage mesuré ; sans mesure, le pourcentage est ESTIMÉ (« ≈ ») d'après la durée
de la dernière attente du même endroit, et ne dépasse jamais 95 %."""
import math, sys, time
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

_DUREES = {}   # « fichier:ligne » du spinner -> durée de la dernière attente (s), le temps de la session
DEFAUT = 10.0


def estimation(ecoule, prevu):
    return min(0.95, 1 - math.exp(-2 * ecoule / max(prevu, 0.5)))


class SpinnerPct(Gtk.Box):
    def __init__(self, spinning=False):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        appelant = sys._getframe(1)
        self._cle = f"{appelant.f_code.co_filename}:{appelant.f_lineno}"
        self._tic, self._debut, self._mesure = 0, 0.0, None
        self._rond = Gtk.Spinner(halign=Gtk.Align.CENTER)
        self._barre = Gtk.ProgressBar(show_text=True, visible=False)
        self._barre.set_size_request(90, -1)
        self.append(self._rond)
        self.append(self._barre)
        self.connect("unmap", lambda *_: self._arreter_tic())
        self.connect("map", lambda *_: self._rond.get_spinning() and self._lancer_tic())
        if spinning:
            self.start()

    def set_size_request(self, largeur, hauteur):
        self._rond.set_size_request(largeur, hauteur)

    def start(self):
        if not self._rond.get_spinning():
            self._debut, self._mesure = time.monotonic(), None
        self._rond.start()
        self._barre.set_visible(True)
        self._lancer_tic()

    def stop(self):
        if self._rond.get_spinning():
            _DUREES[self._cle] = time.monotonic() - self._debut
        self._rond.stop()
        self._barre.set_visible(False)
        self._arreter_tic()

    def set_spinning(self, actif):
        self.start() if actif else self.stop()

    def set_fraction(self, p):
        self._mesure = max(0.0, min(1.0, p))
        self._peindre()

    def _lancer_tic(self):
        self._peindre()
        if not self._tic:
            self._tic = GLib.timeout_add(300, self._peindre)

    def _arreter_tic(self):
        if self._tic:
            GLib.source_remove(self._tic)
            self._tic = 0

    def _peindre(self):
        p = self._mesure
        if p is None:
            p = estimation(time.monotonic() - self._debut, _DUREES.get(self._cle, DEFAUT))
        self._barre.set_fraction(p)
        self._barre.set_text(("≈ " if self._mesure is None else "") + f"{int(p * 100)} %")
        return True
