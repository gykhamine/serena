"""gnome_shell_commands — commandes GNOME Shell du Control Panel (même principe que docker_commands.py : _run_cmd, cartes de boutons).

Extensions : gnome-extensions (liste, détail, activer, désactiver, préférences, empaqueter, installer, désinstaller, réinitialiser),
lien de développement du projet ouvert dans ~/.local/share/gnome-shell/extensions, compilation des schémas, journal du Shell et
session de test imbriquée (le Shell s'y relance sans fermer la session). L'uuid vient du metadata.json du projet ouvert (extension créée
par « Créer une extension »), sinon il est demandé.
"""
import os
import pwd
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ...config import set_margins, enable_window_controls, get_graphical_session_user
from ... import gjs_support
from ..responsive import buttons_as_list

_P = "widgets/control_panel/gnome_shell_commands.py:"


def _dossier_extensions() -> Path:
    """Dossier des extensions de l'utilisateur de la session (pas celui de root quand l'application tourne en root)."""
    home = Path.home()
    if os.geteuid() == 0:
        nom = get_graphical_session_user()[1]
        if nom:
            home = Path(pwd.getpwnam(nom).pw_dir)
    return home / ".local/share/gnome-shell/extensions"


# clé : (icône symbolique, besoin) — besoin : "" aucun, "uuid" extension visée, "zip" archive .shell-extension.zip
_CMDS = {
    "version": ("help-about-symbolic", ""), "list": ("view-list-symbolic", ""), "enabled": ("emblem-ok-symbolic", ""),
    "logs": ("utilities-terminal-symbolic", ""), "nested": ("video-display-symbolic", ""),
    "info": ("dialog-information-symbolic", "uuid"), "enable": ("media-playback-start-symbolic", "uuid"),
    "disable": ("media-playback-stop-symbolic", "uuid"), "prefs": ("emblem-system-symbolic", "uuid"),
    "reset": ("edit-undo-symbolic", "uuid"), "uninstall": ("user-trash-symbolic", "uuid"),
    "link": ("insert-link-symbolic", "uuid"), "pack": ("package-x-generic-symbolic", "uuid"),
    "schemas": ("applications-engineering-symbolic", ""), "install": ("document-save-symbolic", "zip"),
}
_GROUPS = (("sub:shell", ("version", "logs", "nested")), ("sub:extensions", ("list", "enabled", "info", "enable", "disable", "prefs", "reset")),
           ("sub:projet", ("link", "pack", "schemas", "install", "uninstall")))


class GnomeShellCommandsMixin:
    """Méthodes de ControlPanel : commandes GNOME Shell et extensions (GJS)."""

    def _build_gnome_shell_section(self):
        """Une carte « GNOME Shell » (titre `.control-section-title`, comme toutes les sections du panneau)."""
        sep = Gtk.Separator(); sep.set_margin_top(8); sep.set_margin_bottom(4); self.append(sep)
        lbl = Gtk.Label(label=t(_P + "titre")); lbl.add_css_class("control-section-title"); lbl.set_xalign(0); self.append(lbl)
        for sub, keys in _GROUPS:
            lbl_sub = Gtk.Label(label=t(_P + sub)); lbl_sub.add_css_class("dim-label"); lbl_sub.set_xalign(0); lbl_sub.set_margin_top(6); self.append(lbl_sub)
            grid = Gtk.Grid(); grid.set_column_spacing(6); grid.set_row_spacing(6)
            for idx, key in enumerate(keys):
                btn = Gtk.Button(icon_name=_CMDS[key][0], css_classes=["ctrl-btn"]); btn.set_tooltip_text(t(_P + "tip:" + key))
                btn.connect("clicked", lambda _, k=key: self._run_gnome_shell(k))
                grid.attach(btn, idx % 3, idx // 3, 1, 1)
            self.append(grid)

    def _run_gnome_shell(self, key):
        need = _CMDS[key][1]
        if need:
            root = self.get_project_root()
            uuid = gjs_support.uuid_projet(root) if (root and need == "uuid") else ""
            if not uuid:
                return self._ask_gnome_target(key, need)
            return self._gnome_exec(key, uuid)
        self._gnome_exec(key, "")

    def _gnome_exec(self, key, target):
        """Construit la commande de `key` pour `target` (uuid ou archive) et la lance par _run_cmd."""
        root = self.get_project_root()
        ge = ["gnome-extensions"]
        if key == "version":
            return self._run_cmd(["gnome-shell", "--version"])
        if key in ("list", "enabled"):
            return self._run_cmd(ge + ["list", "--details"] if key == "list" else ge + ["list", "--enabled"])
        if key == "logs":
            return self._run_cmd(["journalctl", "--no-pager", "-n", "200", "-o", "cat", "/usr/bin/gnome-shell"])
        if key == "nested":  # GNOME 49+ : --devkit ; avant : --nested
            mode = "--devkit" if gjs_support.version_shell() >= 49 else "--nested"
            return self._run_cmd(["dbus-run-session", "gnome-shell", mode, "--wayland"])
        if key == "schemas":
            d = Path(root or ".") / "schemas"
            if not d.is_dir():
                return self.terminal._log(tf(_P + "pas_schemas", d))
            return self._run_cmd(["glib-compile-schemas", str(d)])
        if key == "install":
            return self._run_cmd(ge + ["install", "--force", target])
        if key == "link":  # le dossier du projet devient l'extension installée : on édite, on relance le Shell, c'est pris en compte
            if not root:
                return
            return self._run_cmd(["sh", "-c", 'mkdir -p "$1" && ln -sfT "$2" "$1/$3"', "sh",
                                  str(_dossier_extensions()), str(root), target], session=True)
        if key == "pack":
            if not root:
                return
            return self._run_cmd(ge + ["pack", "--force", "--out-dir", str(Path(root) / "dist"), str(root)])
        self._run_cmd(ge + [key, target])

    def _ask_gnome_target(self, key, need):
        """uuid de l'extension (ou chemin de l'archive) demandé avant de lancer, quand le projet ouvert n'est pas une extension."""
        title = tf(_P + "ask_titre", t(_P + "tip:" + key))
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t(_P + "ask_" + need), xalign=0, wrap=True))
        entry = Gtk.Entry(); entry.set_hexpand(True)
        box.append(entry)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))

        def _do(*_):
            target = entry.get_text().strip()
            if not target or target.startswith("-") or (need == "uuid" and len(target.split()) != 1):  # jamais une option
                entry.grab_focus(); return
            dlg.close()
            self._gnome_exec(key, os.path.expanduser(target))
        btn_ok.connect("clicked", _do)
        entry.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()
