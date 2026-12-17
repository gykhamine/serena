"""Éléments présents dans le dossier mis à jour mais absents de la source : liste à deux cases, commune aux deux mises à jour
(Serena : widgets/serena_update_dialog.py ; projet : widgets/update_dialog.py). Logique : maj_choix.py.

Une ligne par entrée : un dossier absent de la source est UNE ligne (le dossier entier), pas un fichier par ligne.
  • « Supprimer » : retire l'élément du dossier mis à jour (copie d'abord dans .gyboard_corbeille/<date>/ ; pour un dossier, seuls ses
    fichiers supprimables partent — jamais le code .py/.html ni les données et secrets — et le dossier disparaît s'il devient vide).
  • « Omettre » : oublié volontairement. Ni supprimé, ni écrasé, et le contenu de même chemin de la source n'y entre jamais ;
    mémorisé pour ce dossier mis à jour, jusqu'à ce qu'il soit retiré de la liste des éléments omis (bouton dédié).
Par défaut les deux cases sont décochées : rien n'est touché sans choix explicite. Les deux cases s'excluent."""
from __future__ import annotations
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Pango

from .. import maj_choix
from ..config import enable_window_controls, set_margins
from ..database import save_config
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from ..ui_icons import tab_label_box

_K = "widgets/orphan_choice.py:"


def sauver_omis(config: dict, cible, omis) -> None:
    """Mémorise les éléments omis de ce dossier mis à jour (config « update_omis », base de données centrale)."""
    valeur = maj_choix.avec_omis(config, cible, set(omis))
    config[maj_choix.CLE_CONFIG] = valeur
    try:
        db = config.get("db_path")
        save_config({maj_choix.CLE_CONFIG: valeur, **({"db_path": db} if db else {})})
    except Exception:
        signaler_erreur()


def confirmer_suppression(parent, titre: str, detail: str, annuler: str, ok: str, suite) -> None:
    """Boîte de confirmation avant suppression ; `suite()` n'est appelée que sur confirmation."""
    boite = Gtk.AlertDialog(message=titre, detail=detail, buttons=[annuler, ok], cancel_button=0, default_button=0)

    def repondu(d, res):
        try:
            choix = d.choose_finish(res)
        except GLib.Error:
            return   # fenêtre fermée
        if choix == 1:
            suite()

    boite.choose(parent, None, repondu)


class OrphanChoice(Gtk.Box):
    """Liste à cocher des entrées absentes de la source (cachée tant qu'il n'y en a pas)."""

    def __init__(self, corbeille: str, *, vexpand: bool = True, hauteur: int = 160, on_change=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6, visible=False)
        self._lignes, self._filtres = [], [None]
        self.on_change = on_change   # rappelé après chaque vider()/remplir() (compteur de l'onglet)
        self.append(Gtk.Label(label=t(_K + "title"), xalign=0, wrap=True, css_classes=["heading"]))
        self.append(Gtk.Label(label=tf(_K + "hint", corbeille), xalign=0, wrap=True, css_classes=["dim-label"]))
        self.filtre = Gtk.DropDown.new_from_strings([t(_K + "filter_all")])
        self.filtre.set_hexpand(True)
        self.btn_tout = Gtk.Button(label=t(_K + "delete_all"))
        self.btn_aucun = Gtk.Button(label=t(_K + "reset_all"))
        barre = Gtk.Box(spacing=6)
        for w in (self.filtre, self.btn_tout, self.btn_aucun):
            barre.append(w)
        self.append(barre)
        self.liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.append(Gtk.ScrolledWindow(child=self.liste, vexpand=vexpand, min_content_height=hauteur, has_frame=True))
        self.filtre.connect("notify::selected", self._filtrer)
        self.btn_tout.connect("clicked", lambda *_: self._cocher_visibles(True))
        self.btn_aucun.connect("clicked", lambda *_: self._cocher_visibles(False))

    # ── contenu ──────────────────────────────────────────────────────────────
    def vider(self) -> None:
        self._lignes = []
        while (ligne := self.liste.get_first_child()) is not None:
            self.liste.remove(ligne)
        self.set_visible(False)
        if self.on_change:
            self.on_change()

    def nombre(self) -> int:
        """Nombre d'entrées à trier (une ligne par entrée ; un dossier = une ligne)."""
        return len(self._lignes)

    @staticmethod
    def _cle_filtre(entree) -> str:
        return "/" if entree.dossier else Path(entree.cle).suffix.lower()

    def remplir(self, entrees) -> None:
        """Une ligne par entrée, deux cases décochées : rien n'est touché sans choix explicite."""
        self.vider()
        if not entrees:
            return
        cles = sorted({self._cle_filtre(e) for e in entrees}, key=lambda c: (c != "/", c))
        self._filtres = [None, *cles]
        noms = [t(_K + "filter_folders") if c == "/" else (c or t(_K + "no_ext")) for c in cles]
        self.filtre.set_model(Gtk.StringList.new([t(_K + "filter_all"), *noms]))
        self.filtre.set_selected(0)
        for e in entrees:
            icone = Gtk.Image.new_from_icon_name("folder-symbolic" if e.dossier else "text-x-generic-symbolic")
            texte = tf(_K + "folder_fmt", e.cle, len(e.fichiers)) if e.dossier else e.cle
            nom = Gtk.Label(label=texte, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE, tooltip_text=e.cle)
            suppr = Gtk.CheckButton(label=t(_K + "col_delete"))
            omis = Gtk.CheckButton(label=t(_K + "col_omit"))
            suppr.connect("toggled", lambda c, autre=omis: c.get_active() and autre.set_active(False))
            omis.connect("toggled", lambda c, autre=suppr: c.get_active() and autre.set_active(False))
            rangee = Gtk.Box(spacing=10, margin_start=6, margin_end=6, margin_top=2, margin_bottom=2)
            for w in (icone, nom, suppr, omis):
                rangee.append(w)
            ligne = Gtk.ListBoxRow(child=rangee, activatable=False)
            self.liste.append(ligne)
            self._lignes.append((e, suppr, omis, ligne))
        self.set_visible(True)
        if self.on_change:
            self.on_change()

    def _filtrer(self, *_):
        i = self.filtre.get_selected()
        cle = self._filtres[i] if 0 <= i < len(self._filtres) else None
        for e, _s, _o, ligne in self._lignes:
            ligne.set_visible(cle is None or self._cle_filtre(e) == cle)

    def _cocher_visibles(self, supprimer: bool) -> None:
        """« Tout supprimer » coche Supprimer ; « Tout décocher » décoche les deux cases. Seules les lignes affichées sont touchées."""
        for _e, suppr, omis, ligne in self._lignes:
            if ligne.get_visible():
                suppr.set_active(supprimer)
                if not supprimer:
                    omis.set_active(False)

    # ── choix ────────────────────────────────────────────────────────────────
    def choix(self):
        """(clés cochées « Supprimer », clés cochées « Omettre »)."""
        return ({e.cle for e, s, _o, _l in self._lignes if s.get_active()},
                {e.cle for e, _s, o, _l in self._lignes if o.get_active()})

    def choix_fichiers(self):
        """(fichiers à supprimer, clés à omettre) : un dossier coché « Supprimer » = ses fichiers supprimables."""
        suppr, omis = self.choix()
        fichiers = sorted(f for e, _s, _o, _l in self._lignes if e.cle in suppr and e.cle not in omis for f in e.fichiers)
        return fichiers, omis


def monter_onglet(notebook: Gtk.Notebook, orph: OrphanChoice, *, basculer: bool = False) -> Gtk.Box:
    """Met la liste « absents de la source » dans SON onglet (toute la place disponible) au lieu de l'écraser sous une autre vue.
    Le titre de l'onglet porte le nombre d'entrées à trier ; `basculer=True` ouvre l'onglet dès qu'il y en a (choix obligatoire
    avant d'appliquer). Rend la page ajoutée."""
    page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    set_margins(page, 8)
    vide = Gtk.Label(label=t(_K + "tab_empty"), xalign=0, wrap=True, css_classes=["dim-label"])
    page.append(vide)
    orph.set_vexpand(True)
    page.append(orph)
    entete = tab_label_box("user-trash-symbolic", t(_K + "tab_title"))
    texte = entete.get_last_child()

    def maj_onglet():
        n = orph.nombre()
        texte.set_label(tf(_K + "tab_title_n", n) if n else t(_K + "tab_title"))
        vide.set_visible(n == 0)
        if n and basculer:
            notebook.set_current_page(notebook.page_num(page))

    orph.on_change = maj_onglet
    notebook.append_page(page, entete)
    maj_onglet()
    return page


class OmisDialog(Gtk.Window):
    """Éléments omis mémorisés pour un dossier mis à jour : décocher un élément le fait de nouveau prendre en compte."""

    def __init__(self, parent, config: dict, cible, on_change=None):
        super().__init__()
        self.config, self.cible, self.on_change = config, Path(cible).expanduser(), on_change
        racine = parent.get_root() if parent is not None else None
        if racine is not None:
            self.set_transient_for(racine)
        self.set_modal(True)
        self.set_default_size(520, 420)
        enable_window_controls(self, t(_K + "omis_title"))
        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(boite, 12)
        omis = sorted(maj_choix.omis_de(config, self.cible))
        boite.append(Gtk.Label(label=tf(_K + "omis_hint", str(self.cible)), xalign=0, wrap=True, css_classes=["dim-label"]))
        self._cases = []
        liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        for cle in omis:
            case = Gtk.CheckButton(label=cle, active=True)
            liste.append(case)
            self._cases.append((cle, case))
        if not omis:
            liste.append(Gtk.Label(label=t(_K + "omis_empty"), xalign=0))
        boite.append(Gtk.ScrolledWindow(child=liste, vexpand=True, has_frame=True))
        self.btn_ok = Gtk.Button(label=t(_K + "omis_save"), css_classes=["suggested-action"], halign=Gtk.Align.END, sensitive=bool(omis))
        self.btn_ok.connect("clicked", self._enregistrer)
        boite.append(self.btn_ok)
        self.set_child(boite)

    def _enregistrer(self, *_):
        sauver_omis(self.config, self.cible, {cle for cle, case in self._cases if case.get_active()})
        if self.on_change:
            self.on_change()
        self.close()


def bouton_omis(parent, config: dict, cible_getter) -> Gtk.Button:
    """Bouton « Éléments omis » : ouvre la liste des éléments omis du dossier mis à jour (`cible_getter()` donne ce dossier)."""
    btn = Gtk.Button(icon_name="view-list-symbolic", tooltip_text=t(_K + "omis_button"))
    btn.connect("clicked", lambda *_: OmisDialog(parent, config, cible_getter()).present())
    return btn
