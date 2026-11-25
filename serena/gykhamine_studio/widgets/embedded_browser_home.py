"""embedded_browser_home.py — Page par défaut des NOUVEAUX ONGLETS du navigateur intégré.

Sans réglage, un nouvel onglet ouvre le serveur actif du projet, sinon le site GCI embarqué (fichier HTML du paquet).
Ici l'utilisateur choisit sa propre page : il tape une adresse (URL ou chemin de fichier) dans un champ qui lui montre le chemin
actuel, OU il sélectionne le fichier directement (sélecteur de fichiers). Mémorisé dans la config (clé « browser_home_url ») ;
« Par défaut » efface le réglage et rend la main au comportement d'origine. Tous les textes passent par i18n (clés K + …)."""
from __future__ import annotations

from ..erreurs import signaler_erreur
import urllib.parse
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib

from ..i18n import t
from ..config import set_margins

K = "widgets/embedded_browser.py:"
CLE_CONFIG = "browser_home_url"


def url_en_texte(url: str) -> str:
    """URL mémorisée -> texte montré à l'utilisateur : chemin du fichier pour file://, sinon l'URL telle quelle."""
    if url.startswith("file://"):
        return urllib.parse.unquote(urllib.parse.urlparse(url).path)
    return url


def normaliser(texte: str, dossier_travail: str | None, test_url) -> str:
    """Saisie (chemin absolu, ~/…, chemin relatif au dossier de travail, URL, nom de site) -> URL à mémoriser.
    Fichier existant -> file:// ; sinon même règle que la barre d'adresse (`test_url`). Vide -> '' (= réglage d'origine)."""
    texte = (texte or "").strip()
    if not texte:
        return ""
    if texte.startswith("file://"):
        return texte
    candidats = [Path(texte).expanduser()]
    if dossier_travail and not Path(texte).expanduser().is_absolute():
        candidats.append(Path(dossier_travail) / texte)
    for c in candidats:
        try:
            if c.is_file():
                return c.resolve().as_uri()
        except OSError:
            signaler_erreur()
    return test_url(texte)


class BrowserHomeMixin:
    """Bouton « Page par défaut des nouveaux onglets » (popover : champ + choisir un fichier + enregistrer + par défaut)."""

    def home_url_perso(self) -> str:
        """Page choisie par l'utilisateur pour les nouveaux onglets ('' = comportement d'origine)."""
        return str((self._get_config() or {}).get(CLE_CONFIG) or "").strip()

    def _home_texte_actuel(self) -> str:
        """Ce que le champ montre : la page choisie, sinon le fichier réellement ouvert par défaut (chemin du site embarqué)."""
        perso = self.home_url_perso()
        if perso:
            return url_en_texte(perso)
        from .embedded_browser import _gci_home_url
        return url_en_texte(_gci_home_url())

    def _build_home_button(self) -> Gtk.MenuButton:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(box, 10)
        box.append(Gtk.Label(label=t(K + "home_title"), xalign=0, css_classes=["heading"]))
        aide = Gtk.Label(label=t(K + "home_help"), xalign=0, wrap=True, max_width_chars=48, css_classes=["dim-label"])
        box.append(aide)
        ligne = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        self._home_entry = Gtk.Entry(hexpand=True, placeholder_text=t(K + "home_placeholder"), width_chars=38)
        btn_choisir = Gtk.Button(icon_name="document-open-symbolic", tooltip_text=t(K + "home_choose"), css_classes=["flat"])
        ligne.append(self._home_entry)
        ligne.append(btn_choisir)
        box.append(ligne)
        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END)
        btn_defaut = Gtk.Button(label=t(K + "home_reset"))
        btn_ok = Gtk.Button(label=t(K + "home_save"), css_classes=["suggested-action"])
        actions.append(btn_defaut)
        actions.append(btn_ok)
        box.append(actions)

        pop = Gtk.Popover()
        sc = Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_width=True,
                                propagate_natural_height=True, max_content_height=360)   # règle « POPOVERS GTK » : jamais de carré vide
        pop.set_child(sc)
        # le champ montre toujours l'état réel à l'ouverture (chemin du fichier par défaut ou page déjà choisie)
        pop.connect("show", lambda *_: self._home_entry.set_text(self._home_texte_actuel()))

        def _enregistrer(*_):
            from .embedded_browser import test_url, _gci_home_url
            wd = (self._get_config() or {}).get("work_dir")
            url = normaliser(self._home_entry.get_text(), wd, test_url)
            if url == _gci_home_url():
                url = ""   # c'est déjà la page d'origine : on ne la fige pas (elle suit la langue de l'appli)
            self._home_sauver(url)
            pop.popdown()
            self._bm_toast(K + ("home_saved" if url else "home_reset_done"))

        def _par_defaut(*_):
            self._home_sauver("")
            pop.popdown()
            self._bm_toast(K + "home_reset_done")

        def _choisir(*_):
            dlg = Gtk.FileDialog(title=t(K + "home_file_title"))
            wd = (self._get_config() or {}).get("work_dir")
            actuel = self._home_entry.get_text().strip()
            try:   # le sélecteur s'ouvre dans le dossier du fichier actuel, sinon dans le dossier de travail
                if actuel and Path(actuel).expanduser().is_file():
                    dlg.set_initial_file(Gio.File.new_for_path(str(Path(actuel).expanduser())))
                elif wd and Path(wd).is_dir():
                    dlg.set_initial_folder(Gio.File.new_for_path(wd))
            except Exception:  # noqa: BLE001 — jamais bloquer le sélecteur pour un dossier initial
                signaler_erreur()

            def _fini(d, res):
                try:
                    f = d.open_finish(res)
                except GLib.Error:
                    return   # annulé
                if f and f.get_path():
                    self._home_entry.set_text(f.get_path())   # le chemin reste modifiable, puis « Enregistrer »
            dlg.open(self.get_root(), None, _fini)

        self._home_entry.connect("activate", _enregistrer)
        btn_ok.connect("clicked", _enregistrer)
        btn_defaut.connect("clicked", _par_defaut)
        btn_choisir.connect("clicked", _choisir)
        return Gtk.MenuButton(icon_name="go-home-symbolic", popover=pop, css_classes=["flat"], tooltip_text=t(K + "home_btn_tip"))

    def _home_sauver(self, url: str) -> None:
        from ..database import save_config
        cfg = self._get_config()
        cfg[CLE_CONFIG] = url   # '' = réglage d'origine (la ligne reste en base, vide : INSERT OR REPLACE ne supprime pas)
        save_config(cfg)
