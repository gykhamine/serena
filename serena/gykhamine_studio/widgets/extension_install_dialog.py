"""extension_install_dialog — « Installer une extension Serena » : fichier .py, zip, dossier, adresse distante ou dépôt GitHub (logique : extension_install.py)."""
from __future__ import annotations

import shutil
import tempfile
import threading
import time
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, GLib, Gtk

from .. import remote_fetch
from ..config import enable_window_controls, set_margins
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from . import extension_install

K = "widgets/extension_install_dialog.py:"


def open_dialog(app) -> None:
    dlg = Gtk.Dialog(title=t(K + "titre"), transient_for=app.win)
    dlg.set_default_size(520, -1)
    enable_window_controls(dlg, t(K + "titre"))
    box = dlg.get_content_area()
    box.set_spacing(8)
    set_margins(box, 14)
    box.append(Gtk.Label(label=t(K + "intro"), xalign=0, wrap=True, css_classes=["dim-label"]))

    local = Gtk.Box(spacing=8, homogeneous=True)
    btn_fichiers = Gtk.Button(child=Adw.ButtonContent(icon_name="text-x-generic-symbolic", label=t(K + "btn_fichiers")))
    btn_dossier = Gtk.Button(child=Adw.ButtonContent(icon_name="folder-symbolic", label=t(K + "btn_dossier")))
    local.append(btn_fichiers)
    local.append(btn_dossier)
    box.append(local)
    box.append(Gtk.Separator())

    box.append(Gtk.Label(label=t(K + "distant"), xalign=0))
    combo = Gtk.ComboBoxText()
    for cid in ("github", "zip", "py"):
        combo.append(cid, t(K + "type_" + cid))
    combo.set_active_id("github")
    box.append(combo)
    entry = Gtk.Entry(hexpand=True, placeholder_text=t(K + "ph_github"))
    box.append(entry)
    chk_tor = Gtk.CheckButton(label=t(K + "tor"))
    chk_activer = Gtk.CheckButton(label=t(K + "activer"))
    box.append(chk_tor)
    box.append(chk_activer)
    box.append(Gtk.Label(label=t(K + "avertissement"), xalign=0, wrap=True, css_classes=["dim-label"]))
    progress = Gtk.ProgressBar(visible=False)
    etat = Gtk.Label(label="", xalign=0, wrap=True)
    box.append(progress)
    box.append(etat)
    row = Gtk.Box(spacing=8, halign=Gtk.Align.END)
    btn_fermer = Gtk.Button(icon_name="window-close-symbolic", tooltip_text=t(K + "fermer"))
    btn_ok = Gtk.Button(icon_name="object-select-symbolic", tooltip_text=t(K + "installer"), css_classes=["suggested-action"])
    row.append(btn_fermer)
    row.append(btn_ok)
    box.append(row)
    btn_fermer.connect("clicked", lambda *_: app._fin(dlg))

    def _maj_type(*_):
        entry.set_placeholder_text(t(K + "ph_" + (combo.get_active_id() or "github")))
        chk_tor.set_visible(True)
        if remote_fetch.is_onion_url(entry.get_text().strip()):
            chk_tor.set_active(True)
    combo.connect("changed", _maj_type)
    entry.connect("changed", _maj_type)

    busy = {"on": False}

    def _pulse():
        if progress.get_visible():
            progress.pulse()
            return True
        return False

    def _set_busy(on: bool):
        busy["on"] = on
        for w in (btn_fichiers, btn_dossier, btn_ok, combo, entry):
            w.set_sensitive(not on)
        progress.set_visible(on)
        if on:
            GLib.timeout_add(120, _pulse)

    def _fini(res, err):
        _set_busy(False)
        if err:
            signaler_erreur()
            etat.set_text(tf(K + "erreur", err))
            return False
        installed, conflits = res
        lignes = []
        if installed:
            lignes.append(tf(K + "ok", ", ".join(installed)))
            app._show_toast(tf(K + "ok", ", ".join(installed)))
            if chk_activer.get_active():
                if (app.config or {}).get("extensions_enabled", True) is False:
                    lignes.append(t(K + "desactivees"))
                else:
                    for ident in installed:
                        app.extensions.set_enabled(ident, True)   # rechargement à chaud : l'ancienne version est remplacée sans redémarrer
                    lignes.append(tf(K + "active", ", ".join(installed)))
        if conflits:
            lignes.append(tf(K + "conflit", ", ".join(conflits)))
        etat.set_text("\n".join(lignes) if lignes else t(K + "aucune"))
        return False

    def _lancer(travail):
        """Travail (installation, éventuellement téléchargement) hors du thread GTK."""
        _set_busy(True)
        etat.set_text("")

        def _thread():
            try:
                GLib.idle_add(_fini, travail(), None)
            except Exception as e:   # noqa: BLE001 — l'erreur est affichée dans le dialogue
                GLib.idle_add(_fini, None, e)
        threading.Thread(target=_thread, daemon=True).start()

    def _racine():
        return app.extensions.root()   # le dossier que l'hôte lit (réglage plugins_dir compris) ; créé automatiquement s'il manque

    def _locales(sources):
        _lancer(lambda: extension_install.install_sources(_racine(), sources))

    def _choisir(dossier: bool):
        fd = Gtk.FileDialog(title=t(K + ("choix_dossier" if dossier else "choix_fichiers")))
        if not dossier:
            f = Gtk.FileFilter()
            f.set_name(t(K + "filtre"))
            f.add_suffix("py")
            f.add_suffix("zip")
            fd.set_default_filter(f)

        def _pris(d, res):
            try:
                if dossier:
                    chemins = [d.select_folder_finish(res).get_path()]
                else:
                    m = d.open_multiple_finish(res)
                    chemins = [m.get_item(i).get_path() for i in range(m.get_n_items())]
            except GLib.Error:
                return   # sélection annulée
            _locales([Path(c) for c in chemins if c])
        (fd.select_folder if dossier else fd.open_multiple)(dlg, None, _pris)
    btn_fichiers.connect("clicked", lambda *_: _choisir(False))
    btn_dossier.connect("clicked", lambda *_: _choisir(True))

    def _distant(*_):
        url, kind, via_tor = entry.get_text().strip(), combo.get_active_id(), chk_tor.get_active()
        if not url:
            etat.set_text(t(K + "url_vide"))
            return
        ask = (app.config or {}).get("git_clone_ask_credentials", True)

        def _travail():
            racine = _racine()
            if kind == "github":
                return extension_install.install_from_github(racine, url, via_tor=via_tor, ask_credentials=ask)
            tmp = Path(tempfile.mkdtemp(dir=_creer(racine), prefix=".__download_"))
            try:
                nom = url.rstrip("/").split("/")[-1].split("?")[0] or "extension"
                nom += "" if nom.lower().endswith("." + kind) else "." + kind
                dest = tmp / nom
                (remote_fetch.download_file_via_torpy if via_tor else remote_fetch.download_file_plain)(url, dest)
                res = extension_install.install_sources(racine, [dest])
                extension_install.noter(racine, res[0], "url", url)   # source mémorisée = l'adresse (mise à jour), pas le fichier temporaire
                return res
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
        _lancer(_travail)

    def _creer(p):
        Path(p).mkdir(parents=True, exist_ok=True)   # dossier des extensions manquant : créé automatiquement
        return p
    btn_ok.connect("clicked", _distant)
    entry.connect("activate", _distant)
    dlg.present()
