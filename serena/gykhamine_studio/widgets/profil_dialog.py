"""profil_dialog — « Mon profil » (facultatif) : photo, prénom, nom, profession, raison d'utiliser Serena, biographie (logique : authors.py)."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gio, GLib, Gtk

from .. import authors
from ..config import enable_window_controls, set_margins
from ..i18n import t
from . import comptes_mail_ui

K = "widgets/profil_dialog.py:"


class ProfilDialog(Gtk.Window):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.set_default_size(560, 640)
        if app.win:
            self.set_transient_for(app.win)
        enable_window_controls(self, t(K + "titre"))
        p = authors.charger()
        self.photo = p["photo"]
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 14)
        box.append(Gtk.Label(label=t(K + "facultatif"), xalign=0, wrap=True, css_classes=["dim-label"]))

        rang = Gtk.Box(spacing=10)
        self.apercu = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN, width_request=110, height_request=110)
        choisir = Gtk.Button(label=t(K + "choisir_photo"), valign=Gtk.Align.CENTER)
        choisir.connect("clicked", self._choisir)
        retirer = Gtk.Button(label=t(K + "retirer_photo"), valign=Gtk.Align.CENTER)
        retirer.connect("clicked", lambda *_: self._montrer(""))
        for w in (self.apercu, choisir, retirer):
            rang.append(w)
        box.append(rang)
        self._montrer(self.photo)

        self.champs = {}
        for c in ("prenom", "nom", "profession"):
            box.append(Gtk.Label(label=t("authors.py:" + c), xalign=0))
            self.champs[c] = Gtk.Entry(text=p[c])
            box.append(self.champs[c])
        for c in ("raison", "biographie"):
            box.append(Gtk.Label(label=t("authors.py:" + c), xalign=0))
            vue = Gtk.TextView(wrap_mode=Gtk.WrapMode.WORD_CHAR, left_margin=6, right_margin=6, top_margin=6, bottom_margin=6)
            vue.get_buffer().set_text(p[c])
            self.champs[c] = vue
            box.append(Gtk.ScrolledWindow(child=vue, min_content_height=90, has_frame=True))

        self.publier = Gtk.CheckButton(label=t(K + "publier"), active=p["publier"])
        self.ia = Gtk.CheckButton(label=t(K + "ia"), active=p["ia"])
        box.append(self.publier)
        box.append(self.ia)
        self.etat = Gtk.Label(xalign=0, wrap=True)
        box.append(self.etat)
        ok = Gtk.Button(label=t(K + "enregistrer"), css_classes=["suggested-action"], halign=Gtk.Align.END)
        ok.connect("clicked", self._enregistrer)
        box.append(ok)
        onglets = Gtk.Notebook()
        onglets.append_page(Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER), Gtk.Label(label=t(K + "titre")))
        onglets.append_page(comptes_mail_ui.construire(app, self), Gtk.Label(label=t("widgets/comptes_mail_ui.py:titre")))
        self.set_child(onglets)

    def _montrer(self, chemin):
        self.photo = chemin
        self.apercu.set_filename(chemin or None)

    def _choisir(self, *_):
        filtre = Gtk.FileFilter(name=t(K + "images"))
        for ext in authors.EXTENSIONS_PHOTO:
            filtre.add_suffix(ext[1:])
        liste = Gio.ListStore.new(Gtk.FileFilter)
        liste.append(filtre)
        dlg = Gtk.FileDialog(title=t(K + "choisir_photo"), filters=liste)

        def fini(d, res):
            try:
                self._montrer(d.open_finish(res).get_path())
            except GLib.Error:
                pass   # sélection annulée
        dlg.open(self, None, fini)

    def _texte(self, c):
        w = self.champs[c]
        if isinstance(w, Gtk.Entry):
            return w.get_text()
        b = w.get_buffer()
        return b.get_text(b.get_start_iter(), b.get_end_iter(), False)

    def _enregistrer(self, *_):
        p = {c: self._texte(c) for c in authors.CHAMPS}
        p.update(photo=self.photo, publier=self.publier.get_active(), ia=self.ia.get_active())
        try:
            authors.enregistrer(p)
        except (OSError, ValueError) as e:
            return self.etat.set_text(str(e))
        self.app._maj_avatar()
        self.etat.set_text(t(K + "enregistre"))


def open_dialog(app) -> None:
    ProfilDialog(app).present()
