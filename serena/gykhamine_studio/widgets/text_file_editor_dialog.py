"""text_file_editor_dialog.py — Éditeur de fichier texte brut générique.

Dépendance PARTAGÉE (§ « ne jamais implémenter deux fois la même
opération ») entre le bouton « liste personnalisée » (conf/cleanup_custom_list.txt,
voir maintenance_cleanup.py) et le bouton « exclusions penguins-eggs »
(/etc/penguins-eggs-legacy.d/exclude.list) de la famille de maintenance : les deux ne sont
qu'un fichier texte à lire, éditer, réenregistrer tel quel.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Gio", "2.0")
from gi.repository import Gtk, Gio

from pathlib import Path
from ..config import set_margins, enable_window_controls


class TextFileEditorDialog(Gtk.Window):
    """Charge `path` (vide si absent), édition libre, Enregistrer réécrit `path`.

    §correctif (23/09/2026, flexibilité du chemin) : `allow_path_change=True`
    ajoute un champ de chemin éditable + un bouton « Parcourir… » au-dessus
    de l'éditeur — le chemin initial reste la valeur par défaut, mais
    l'utilisateur peut le taper librement (Entrée pour recharger) ou choisir
    n'importe quel autre fichier (existant ou non) via Gtk.FileDialog ; le
    bouton Enregistrer écrit toujours vers le chemin affiché à l'instant T,
    pas le chemin d'origine. Comportement par défaut (False) inchangé pour
    les appelants existants (liste de nettoyage, exclude-list penguins-eggs)."""

    def __init__(self, parent, path, title: str, toast_cb=None, allow_path_change=False):
        super().__init__()
        self.set_default_size(640, 480)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, title)
        self._path = path
        self._toast = toast_cb or (lambda _m: None)
        self._allow_path_change = allow_path_change
        self._buffer = Gtk.TextBuffer()
        self._saved_text = ""
        view = Gtk.TextView(buffer=self._buffer, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        set_margins(view, 8)
        self._save_btn = Gtk.Button(icon_name="document-save-symbolic", css_classes=["suggested-action"],
                                     halign=Gtk.Align.END,
                                     tooltip_text=tf("widgets/text_file_editor_dialog.py:38:64", path))
        self._save_btn.connect("clicked", self._save)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        if allow_path_change:
            self._path_entry = Gtk.Entry(text=str(path), hexpand=True, css_classes=["monospace"],
                                          tooltip_text=t("widgets/text_file_editor_dialog.py:52:56"))
            self._path_entry.connect("activate", self._on_path_entry_activate)
            browse = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=t("widgets/text_file_editor_dialog.py:54:80"))
            browse.connect("clicked", self._browse_path)
            path_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
            path_row.append(self._path_entry)
            path_row.append(browse)
            set_margins(path_row, 8)
            root.append(path_row)
        root.append(Gtk.ScrolledWindow(child=view, vexpand=True))
        set_margins(self._save_btn, 8)
        root.append(self._save_btn)
        self.set_child(root)
        self._load_path(path)

    def _load_path(self, path):
        try:
            text = path.read_text(encoding="utf-8") if path.exists() else ""
        except OSError as e:
            text = ""
            self._toast(tf("widgets/text_file_editor_dialog.py:58:26", path, e))
        self._path = path
        self._buffer.set_text(text)
        self._saved_text = text
        if self._allow_path_change:
            self._path_entry.set_text(str(path))
        self._save_btn.set_tooltip_text(tf("widgets/text_file_editor_dialog.py:38:64", path))

    def _on_path_entry_activate(self, entry):
        self._load_path(Path(entry.get_text().strip()))

    def _browse_path(self, *_):
        """§correctif (26/09/2026, éditer un fichier EXISTANT) : Gtk.FileDialog.open()
        au lieu de .save() — .save() est un chooser « Enregistrer sous » (nom
        proposé, avertissement d'écrasement si le fichier existe déjà), pas
        adapté pour choisir un fichier déjà présent dans le dossier (ex.
        plusieurs *.rules dans /etc/polkit-1/rules.d/) juste pour l'ouvrir et
        l'éditer. .open() est le chooser adapté à ce cas : il liste le
        contenu du dossier et sélectionne un fichier existant sans dialogue
        d'écrasement. Taper un chemin qui n'existe pas encore dans le champ
        (Entrée) reste la façon de créer un nouveau fichier — inchangé."""
        dlg = Gtk.FileDialog(title=t("widgets/text_file_editor_dialog.py:84:36"))
        try:
            if self._path.exists():
                dlg.set_initial_file(Gio.File.new_for_path(str(self._path)))
            else:
                dlg.set_initial_folder(Gio.File.new_for_path(str(self._path.parent)))
        except Exception:
            signaler_erreur()
        dlg.open(self, None, self._on_path_chosen)

    def _on_path_chosen(self, dlg, result):
        try:
            gfile = dlg.open_finish(result)
        except Exception:
            return
        if gfile:
            self._load_path(Path(gfile.get_path()))

    def _text(self):
        return self._buffer.get_text(*self._buffer.get_bounds(), True)

    def has_unsaved_changes(self):  # opt-in lu par config._ask_unsaved avant fermeture
        return self._text() != self._saved_text

    def _save(self, *_):
        text = self._text()
        from ..gy_machine import assurer_ecriture   # dossier en lecture seule (live) : remonté automatiquement avant d'écrire
        _ok, _msg = assurer_ecriture(self._path)
        if not _ok:
            self._toast(_msg)
            return
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(text, encoding="utf-8")
        except OSError as e:
            self._toast(tf("widgets/text_file_editor_dialog.py:58:26", self._path, e))
            return
        self._saved_text = text
        self._toast(tf("widgets/text_file_editor_dialog.py:61:22", self._path))
