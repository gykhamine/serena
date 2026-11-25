"""docker_commands — commandes Docker du Control Panel (même principe que django_commands.py : _run_cmd, sudo -n puis pkexec).

Chemins (exécutable, socket, daemon.json, config cliente) : réglés dans Configurations, détectés sinon (docker_support.py)."""
import os, threading
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import set_margins, enable_window_controls, global_log, _STACK_HOST
from ...ui_icons import glyph_button, icon_button
from ...docker_support import COMMANDS, TARGET_COMMANDS, resolve, build, files_dir, data_root, daemon_root, apply_data_root_argv
from ..responsive import buttons_as_list

_P = "widgets/control_panel/docker_commands.py:"


class DockerCommandsMixin:
    """Méthodes de ControlPanel : commandes Docker (inspection, conteneurs, compose du projet ouvert, service systemd)."""

    def _open_docker_manager(self, *_):
        """Import différé : un gestionnaire absent ou d'une autre version (installation mélangée) ne doit jamais empêcher le démarrage."""
        try:
            from ..docker_manager_dialog import show_docker_manager
        except ImportError as e:
            global_log(tf("widgets/control_panel/docker_commands.py:log:25:23", _P, e))
            return _STACK_HOST["app"]._show_toast(t(_P + "manager_missing"))
        show_docker_manager(self)

    def _build_docker_section(self):
        """Une carte « Docker » (titre `.control-section-title`, comme toutes les sections du panneau)."""
        sep = Gtk.Separator(); sep.set_margin_top(8); sep.set_margin_bottom(4); self.append(sep)
        lbl = Gtk.Label(label=t(_P + "titre")); lbl.add_css_class("control-section-title"); lbl.set_xalign(0); self.append(lbl)
        mgr = icon_button("docker_manager", label=t(_P + "manager"), css_classes=["ctrl-btn"]); mgr.connect("clicked", self._open_docker_manager); self.append(mgr)
        groups = [
            (t(_P + "sub:inspect"), [
                ("📄 version", "version", t(_P + "tip:version")), ("🔍 info", "info", t(_P + "tip:info")),
                ("📋 ps", "ps", t(_P + "tip:ps")), ("📋 ps -a", "ps_all", t(_P + "tip:ps_all")),
                ("📦 images", "images", t(_P + "tip:images")), ("📊 system df", "df", t(_P + "tip:df")),
            ]),
            (t(_P + "sub:containers"), [
                ("📜 logs", "logs", t(_P + "tip:logs")), ("▶ start", "start", t(_P + "tip:start")),
                ("⏹ stop", "stop", t(_P + "tip:stop")), ("🔄 restart", "restart", t(_P + "tip:restart")),
                ("🗑 rm", "rm", t(_P + "tip:rm")), ("⬇ pull", "pull", t(_P + "tip:pull")),
            ]),
            (t(_P + "sub:compose"), [
                ("📋 compose ps", "compose_ps", t(_P + "tip:compose_ps")), ("⬆ compose up -d", "compose_up", t(_P + "tip:compose_up")),
                ("⬇ compose down", "compose_down", t(_P + "tip:compose_down")), ("📊 daemon status", "daemon_status", t(_P + "tip:daemon_status")),
                ("▶ daemon start", "daemon_start", t(_P + "tip:daemon_start")), ("⏹ daemon stop", "daemon_stop", t(_P + "tip:daemon_stop")),
                ("🔄 daemon restart", "daemon_restart", t(_P + "tip:daemon_restart")), ("⚙ daemon.json", "daemon_json", t(_P + "tip:daemon_json")),
            ]),
        ]
        for sub, cmds in groups:
            lbl_sub = Gtk.Label(label=sub); lbl_sub.add_css_class("dim-label"); lbl_sub.set_xalign(0); lbl_sub.set_margin_top(6); self.append(lbl_sub)
            grid = Gtk.Grid(); grid.set_column_spacing(6); grid.set_row_spacing(6)
            for idx, (label, cmd, tip) in enumerate(cmds):
                btn = glyph_button(label, tip); btn.add_css_class("ctrl-btn")
                btn.connect("clicked", lambda _, c=cmd: self._run_docker(c))
                grid.attach(btn, idx % 3, idx // 3, 1, 1)
            self.append(grid)

    def _run_docker(self, key):
        if key in TARGET_COMMANDS:
            return self._ask_docker_target(key)
        if key == "daemon_json":
            path, found = resolve(self.get_config())["docker_daemon_json_path"]
            if not found:
                self.terminal._log(tf(_P + "file_absent", path)); return
            return self._run_cmd(["cat", path])
        if key.startswith("daemon_"):
            action = key[len("daemon_"):]
            if action == "status":
                return self._run_cmd(["systemctl", "status", "--no-pager", "docker"])
            return self._run_cmd(["sudo", "systemctl", action, "docker"])
        if key.startswith("compose_"):  # dossier des fichiers Docker (dossier de travail par défaut), sinon le projet ouvert
            root = files_dir(self.get_config()) or self.get_project_root()
            if not root: return
            return self._docker_exec(COMMANDS[key], cwd=str(root))
        self._docker_exec(COMMANDS[key])

    def _docker_exec(self, args, cwd=None, retract=False):
        built = build(self.get_config(), args)
        if built is None:
            self.terminal._log(t(_P + "absent")); return
        argv, env = built
        go = lambda: self._run_cmd(argv, cwd=cwd, extra_env=env or None, retract=retract)
        if not (args and (args[0] in ("pull", "run", "create", "build") or list(args[:2]) == ["compose", "up"])): return go()
        # Peut télécharger depuis le Docker Hub : seulement si le démon stocke dans le dossier de données configuré (jamais d'écriture directe dans le système live).
        cfg = self.get_config(); wanted = data_root(cfg)  # lus ici (fil principal), jamais dans le fil
        if not wanted: return go()
        def check():
            cur = daemon_root(cfg)
            ok = not cur or os.path.realpath(cur) == os.path.realpath(wanted)
            GLib.idle_add((lambda: go()) if ok else (lambda: self.terminal._log(tf(_P + "pull_blocked", cur, wanted))))
        threading.Thread(target=check, daemon=True).start()

    def _apply_docker_data_root(self):
        """data-root du démon = dossier de données configuré (daemon.json fusionné, démon redémarré) : sudo -n puis pkexec."""
        argv = apply_data_root_argv(self.get_config())
        if argv is None: return self.terminal._log(t(_P + "data_root_off"))
        self._run_cmd(argv)

    def _ask_docker_target(self, key):
        """logs / start / stop / restart / rm / pull : nom du conteneur (ou de l'image) demandé avant de lancer."""
        title = tf(_P + "ask_titre", key)
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t(_P + "ask_label"), xalign=0, wrap=True))
        entry = Gtk.Entry(); entry.set_hexpand(True)
        box.append(entry)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))
        def _do(*_):
            target = entry.get_text().strip()
            if not target or target.startswith("-") or len(target.split()) != 1:  # un seul nom, jamais une option
                entry.grab_focus(); return
            dlg.close()
            self._docker_exec(TARGET_COMMANDS[key] + [target], retract=True)
        btn_ok.connect("clicked", _do)
        entry.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()
