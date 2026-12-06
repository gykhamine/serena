"""Réglage permanent de l'interface GTK du projet (projet_gtk.py) : point d'entrée, lancement automatique, plein écran."""
from __future__ import annotations
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from .. import projet_gtk as pg
from ..i18n import t
from ..config import set_margins, enable_window_controls
from ..async_utils import run_async

K = "widgets/projet_gtk_dialog.py:"


class ProjetGtkDialog(Gtk.Window):
    """`enregistre()` est appelé après l'écriture du réglage ; `lancer()` ouvre l'interface avec le réglage enregistré."""
    def __init__(self, parent, racine, enregistre, lancer, lancer_separe):
        super().__init__(transient_for=parent)
        self.racine, self.enregistre, self.lancer, self.lancer_separe = Path(racine), enregistre, lancer, lancer_separe
        conf = pg.lire(self.racine)
        self.set_default_size(560, 380)
        enable_window_controls(self, t(K + "title"))
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8); set_margins(box, 12); self.set_child(box)
        box.append(Gtk.Label(label=t(K + "intro"), xalign=0, wrap=True, css_classes=["dim-label"]))
        box.append(Gtk.Label(label=t(K + "entree"), xalign=0, css_classes=["heading"]))
        self.propositions = Gtk.StringList()
        self.liste = Gtk.DropDown(model=self.propositions, hexpand=True)
        self.liste.connect("notify::selected", self._choisie)
        box.append(self.liste)
        self.champ = Gtk.Entry(hexpand=True, text=conf["entree"], placeholder_text=t(K + "entree_ph"))
        box.append(self.champ)
        self.auto = Gtk.CheckButton(label=t(K + "auto"), active=conf["auto"])
        self.plein = Gtk.CheckButton(label=t(K + "plein"), active=conf["plein_ecran"])
        box.append(self.auto); box.append(self.plein)
        for case in (self.auto, self.plein):
            case.connect("toggled", lambda *_: self._enregistrer())   # le choix est gardé tout de suite, sans devoir cliquer « Enregistrer »
        self.connect("close-request", self._a_la_fermeture)
        self.etat = Gtk.Label(xalign=0, wrap=True)
        box.append(self.etat)
        rangee = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8); box.append(rangee)
        for cle, cb, css in (("enregistrer", self._enregistrer, "suggested-action"), ("lancer", self._lancer, None), ("lancer_separe", self._lancer_separe, None)):
            b = Gtk.Button(label=t(K + cle), css_classes=[css] if css else [])
            b.connect("clicked", cb); rangee.append(b)
        self._propositions_chargees = []
        run_async(lambda: pg.detecter(self.racine), self._propositions)  # analyse des fichiers hors boucle GTK

    def _propositions(self, trouves):
        """Rappel de run_async : les fichiers du projet qui définissent une fenêtre GTK."""
        self._propositions_chargees = ["—"] + list(trouves or [])
        self.propositions.splice(0, self.propositions.get_n_items(), self._propositions_chargees)
        courant = self.champ.get_text().strip()
        if courant in self._propositions_chargees:
            self.liste.set_selected(self._propositions_chargees.index(courant))
        if not trouves:
            self.etat.set_label(t(K + "aucune"))

    def _choisie(self, *_):
        i = self.liste.get_selected()
        if 0 < i < len(self._propositions_chargees):
            self.champ.set_text(self._propositions_chargees[i])

    def _enregistrer(self, *_) -> bool:
        err = pg.ecrire(self.racine, self.champ.get_text(), self.auto.get_active(), self.plein.get_active())
        self.etat.set_label(t(K + "err_" + err) if err else t(K + "enregistre"))
        if not err:
            self.enregistre()
        return err is None

    def _a_la_fermeture(self, *_) -> bool:
        """Fermer la fenêtre garde aussi le réglage (point d'entrée compris) ; un point d'entrée invalide n'écrit rien et le dit."""
        self._enregistrer()
        return False

    def _lancer(self, *_):
        if self._enregistrer():
            self.lancer()

    def _lancer_separe(self, *_):
        if self._enregistrer():
            self.lancer_separe()
