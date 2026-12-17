"""django_commands — commandes Django (manage.py, migrations, startapp/startproject, copie de projet).

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import journaliser_erreur
from ...i18n import t, tf
import os, sys, re, subprocess, threading
from pathlib import Path
from datetime import datetime
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import set_margins, enable_window_controls, get_projects_root
from ..responsive import buttons_as_list
from ...terminal_tty import NativeTtyTerminal
from ...net_dualstack import reachable_text, lan_urls
from ...process_registry import REGISTRY
from ...process_registry import REGISTRY
from ..django_project_generator import copy_base_project, project_already_exists


class DjangoCommandsMixin:
    """Méthodes de ControlPanel : commandes Django (manage.py, migrations, startapp/startproject, copie de projet)."""

    def _get_or_create_session(self):
        root = self.get_project_root()
        if not root: return None
        if str(root) not in self.sessions: self.sessions[str(root)] = type('ProjectSession', (), {'project_root': root, 'dev_port': None, 'gunicorn_port': None})()
        self.current_session = self.sessions[str(root)]; self.session_label.set_text(tf("widgets/control_panel.py:1058:87", root.name))
        return self.current_session

    # Programmes liés à la session graphique (bus D-Bus, réglages du Bureau) : lancés en root ils ne voient rien de la session.
    _SESSION = frozenset(("gnome-extensions", "gnome-shell", "dbus-run-session", "gsettings", "dconf", "xdg-open", "notify-send"))

    def _run_cmd(self, cmd: list, cwd=None, name=None, shell=False, extra_env=None, retract=False, session=False):
        self._retour_terminal()  # toute commande lancee depuis le panneau ramene au terminal ; un dialogue du panneau reste devant = réduit
        base = re.sub(r"_\d+$", "", name) if name else None  # gunicorn_8001 (Load Balancer) -> voyant « gunicorn »
        _run = self.processes.get(name) if name else None
        if _run is not None and _run.poll() is None:
            self.terminal._log(tf("widgets/control_panel/django_commands.py:r:33:31", name)); return
        def _thread():
            try:
                env = os.environ.copy(); env["PYTHONUNBUFFERED"] = "1"; env["PYTHONDONTWRITEBYTECODE"] = "1"; env["DJANGO_COLORS"] = "nocolor"
                if extra_env: env.update(extra_env)
                run_cmd = list(cmd) if not shell else cmd
                is_sudo = (not shell) and bool(run_cmd) and run_cmd[0] == "sudo"
                if is_sudo and run_cmd[1:2] != ["-n"]: run_cmd = ["sudo", "-n"] + run_cmd[1:]  # jamais d'invite sur un tty absent : échec immédiat -> pkexec
                if not shell and run_cmd and (session or os.path.basename(str(run_cmd[0])) in self._SESSION):
                    from ...config import as_session_user
                    run_cmd = as_session_user(run_cmd)   # comme le terminal : utilisateur de la session, sans effet hors root
                for attempt in (0, 1):
                    # groupe propre : arret = parent + enfants (sudo -n garde le groupe de l'appli ; pkexec/autres : groupe dédié, tué via _priv)
                    proc = subprocess.Popen(run_cmd, cwd=cwd, shell=shell, stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL, text=True, errors="replace", bufsize=0, env=env, **({} if (is_sudo and attempt == 0) else {"process_group": 0}))
                    if name: self.processes[name] = proc
                    REGISTRY.add(proc, str(cmd) if shell else " ".join(str(c) for c in run_cmd), "service" if name else "command", killer=self._kill_proc_tree)
                    if base: GLib.idle_add(self._set_dot, base, True)
                    if name == "llama": GLib.idle_add(self._update_llama_status, True)
                    if name == "whisper": GLib.idle_add(self._update_whisper_status, True)
                    if name == "crispasr_tts": GLib.idle_add(self._update_crispasr_status, True)
                    if not shell: GLib.idle_add(self.terminal._log, f"▶ {' '.join(str(c) for c in run_cmd)}")
                    err_lines, recu = [], []
                    def _read_stream(stream, sink=None):
                        for line in iter(stream.readline, ''):
                            if line:
                                recu.append(True)
                                if sink is not None: sink.append(line)
                                GLib.idle_add(self.terminal._log, reachable_text(line.rstrip()))
                                try:
                                    _lan = lan_urls(line)  # serveur ouvert au réseau : ses adresses LAN, cliquables aussi
                                except Exception:
                                    _lan = []
                                if _lan: GLib.idle_add(self.terminal._log, "🌐 LAN : " + "   ".join(_lan))
                        stream.close()
                    t_out = threading.Thread(target=_read_stream, args=(proc.stdout,), daemon=True)
                    t_err = threading.Thread(target=_read_stream, args=(proc.stderr, err_lines), daemon=True)
                    t_out.start(); t_err.start(); t_out.join(); t_err.join(); proc.wait(); REGISTRY.finish(proc)
                    if attempt == 0 and is_sudo and proc.returncode != 0 and self._sudo_wants_password("".join(err_lines)):
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/django_commands.py:r:61:58"))
                        if name: self.processes.pop(name, None)
                        gui_env = [f"{k}={os.environ[k]}" for k in ("DISPLAY", "WAYLAND_DISPLAY", "XAUTHORITY", "XDG_RUNTIME_DIR") if os.environ.get(k)]
                        from ...config import env_graphique_sans_vulkan
                        gui_env += env_graphique_sans_vulkan()   # pkexec efface l'environnement : Vulkan reste interdit
                        run_cmd = ["pkexec", "--keep-cwd"] + (["env"] + gui_env if gui_env else []) + run_cmd[2:]
                        continue
                    break
                if proc.returncode != 0 and err_lines:  # commande git en échec : une ligne d'aide (jeton, droits, réseau…) après le message de git
                    try:
                        import shlex
                        from ... import git_support
                        first = (shlex.split(cmd)[0] if shell and isinstance(cmd, str) else str(run_cmd[0] if run_cmd else ""))
                        k = git_support.diagnostic("".join(err_lines)) if os.path.basename(first) == "git" else None
                        if k:
                            GLib.idle_add(self.terminal._log, t("widgets/control_panel/git_commands.py:hint:" + k))
                    except Exception:
                        journaliser_erreur()
                if name: self.processes.pop(name, None)
                if base: GLib.idle_add(lambda b=base: self._set_dot(b, any(p.poll() is None for _k, p in self._service_procs(b))) and False)
                if name == "llama": GLib.idle_add(self._update_llama_status, False)
                if name == "whisper": GLib.idle_add(self._update_whisper_status, False)
                if name == "crispasr_tts": GLib.idle_add(self._update_crispasr_status, False)
                if not recu:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/django_commands.py:no_output"))
                GLib.idle_add(self.terminal._log, f"✓ Finished (code {proc.returncode})")
                if retract: GLib.idle_add(self._retract_panel)  # fin réelle de la commande lancée depuis un dialogue : le panneau se rétracte (garde « panneau affiché » dans _reveal_terminal_from_panel)
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Error: {e}")
                if retract: GLib.idle_add(self._retract_panel)
                if base: GLib.idle_add(self._set_dot, base, False)
                if name == "llama": GLib.idle_add(self._update_llama_status, False)
                if name == "whisper": GLib.idle_add(self._update_whisper_status, False)
                if name == "crispasr_tts": GLib.idle_add(self._update_crispasr_status, False)
        threading.Thread(target=_thread, daemon=True).start()

    def _manage_path(self):
        root = self.get_project_root()
        if not root: return None
        mp = root / "manage.py"
        return mp if mp.exists() else next(root.rglob("manage.py"), None)  # un seul parcours du projet (avant : deux)

    def _run_manage_command(self, command):
        if command in ("shell", "dbshell"): return self._run_interactive_command(command)
        mp = self._manage_path()
        if not mp: return
        self.terminal._log(f"▶ python {mp.name} {command}")
        self._run_cmd([sys.executable, str(mp), command], cwd=str(mp.parent))

    def _run_makemigrations_merge(self, *_):
        mp = self._manage_path()
        if not mp: return
        self.terminal._log("▶ python manage.py makemigrations --merge")
        self._run_cmd([sys.executable, str(mp), "makemigrations", "--merge", "--no-input"], cwd=str(mp.parent))

    def _run_django_special(self, cmd: str):
        mp = self._manage_path()
        if not mp: return
        mapping = {
            # makemigrations
            "makemigrations":           ([sys.executable, str(mp), "makemigrations"],                              "makemigrations"),
            "makemigrations_merge":     ([sys.executable, str(mp), "makemigrations", "--merge", "--no-input"],     "makemigrations --merge"),
            "makemigrations_check":     ([sys.executable, str(mp), "makemigrations", "--check", "--dry-run"],      "makemigrations --check"),
            "makemigrations_dryrun":    ([sys.executable, str(mp), "makemigrations", "--dry-run"],                 "makemigrations --dry-run"),
            "makemigrations_empty":     (None,                                                                      "makemigrations --empty"),  # nécessite app_label
            # migrate
            "migrate":                  ([sys.executable, str(mp), "migrate"],                                     "migrate"),
            "migrate_check":            ([sys.executable, str(mp), "migrate", "--check"],                          "migrate --check"),
            "migrate_plan":             ([sys.executable, str(mp), "migrate", "--plan"],                           "migrate --plan"),
            "migrate_fake":             (None,                                                                      "migrate --fake"),          # requiert app_label [migration]
            "migrate_fake_initial":     (None,                                                                      "migrate --fake-initial"),  # requiert app_label
            "migrate_syncdb":           ([sys.executable, str(mp), "migrate", "--run-syncdb"],                     "migrate --run-syncdb"),
            # sauvegarde & maintenance BDD
            "dumpdata":                 (None,                                                                      "dumpdata"),                # app(s) optionnel(s) + --output
            "loaddata":                 (None,                                                                      "loaddata"),                 # requiert un fichier de fixtures
            "sqlmigrate":               (None,                                                                      "sqlmigrate"),               # requiert app_label + migration
            "squashmigrations":         (None,                                                                      "squashmigrations"),         # requiert app_label + migration finale
            "inspectdb":                ([sys.executable, str(mp), "inspectdb"],                                   "inspectdb"),
            "clearsessions":            ([sys.executable, str(mp), "clearsessions"],                               "clearsessions"),
            "diffsettings":             ([sys.executable, str(mp), "diffsettings"],                                "diffsettings"),
            # tests du projet
            "test":                     (None,                                                                      "test"),                     # tests facultatifs + options -> boîte de dialogue
        }
        if cmd not in mapping: return
        args, label = mapping[cmd]
        if args is None:
            if cmd == "makemigrations_empty":
                self._show_makemigrations_empty_dialog(mp)
            elif cmd in ("migrate_fake", "migrate_fake_initial"):
                self._show_migrate_fake_dialog(mp, cmd)
            elif cmd == "dumpdata":
                self._show_dumpdata_dialog(mp)
            elif cmd == "loaddata":
                self._show_loaddata_dialog(mp)
            elif cmd == "sqlmigrate":
                self._show_sqlmigrate_dialog(mp)
            elif cmd == "squashmigrations":
                self._show_squashmigrations_dialog(mp)
            elif cmd == "test":
                self._show_test_dialog(mp)
            return
        if cmd.split("_")[0] in ("makemigrations", "migrate"):
            return self._ask_apps_then_run(mp, args, label, cmd == "migrate")
        self.terminal._log(f"▶ python {mp.name} {label}")
        self._run_cmd(args, cwd=str(mp.parent))

    @staticmethod
    def _migrate_par_application(base_args, apps):
        """`migrate` n'accepte QU'UNE application (le 2e argument est le nom d'une migration) : pour plusieurs applications,
        une commande par application, enchaînées (« && » : on s'arrête à la première erreur). Retourne (commande, shell)."""
        if len(apps) <= 1 or "migrate" not in list(base_args)[2:3]:
            return list(base_args) + list(apps), False
        import shlex
        return " && ".join(" ".join(shlex.quote(str(a)) for a in list(base_args) + [app]) for app in apps), True

    def _ask_apps_then_run(self, mp, args, label, ask_migration=False):
        """makemigrations / migrate et leurs variantes : application(s) en option (vide = toutes), migration en option pour migrate."""
        title = tf("widgets/control_panel/django_commands.py:apps_titre", label)
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("widgets/control_panel/django_commands.py:apps_label"), xalign=0, wrap=True))
        entry_apps = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48")); entry_apps.set_hexpand(True)
        box.append(entry_apps)
        entry_mig = None
        if ask_migration:
            box.append(Gtk.Label(label=t("widgets/control_panel.py:1303:40"), xalign=0))
            entry_mig = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1304:52")); entry_mig.set_hexpand(True)
            box.append(entry_mig)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))
        def _do(*_):
            extra = entry_apps.get_text().split()
            mig = entry_mig.get_text().strip() if entry_mig else ""
            if mig and len(extra) != 1:  # une migration ne se désigne qu'avec UNE application
                entry_apps.grab_focus(); return
            dlg.close()
            extra += [mig] if mig else []
            self.terminal._log(f"▶ python {mp.name} {label}" + "".join(" " + a for a in extra))
            cmd, sh = self._migrate_par_application(args, extra[:-1] if mig else extra)
            if mig and not sh:
                cmd = list(cmd) + [mig]
            self._run_cmd(cmd, cwd=str(mp.parent), shell=sh, retract=True)
        btn_ok.connect("clicked", _do)
        entry_apps.connect("activate", _do)
        if entry_mig: entry_mig.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _show_test_dialog(self, mp):
        """test — `manage.py test` : tests à lancer en option (vide = tous : application, application.tests.Classe, …) et
        options --failfast / --keepdb / --parallel. `--noinput` est TOUJOURS passé : sans lui Django demande « supprimer la base de
        test existante ? » et stdin est fermé (DEVNULL dans _run_cmd) -> la commande échouerait au lieu de tourner."""
        title = t("widgets/control_panel/django_commands.py:test_titre")
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("widgets/control_panel/django_commands.py:test_label"), xalign=0, wrap=True))
        entry_tests = Gtk.Entry(); entry_tests.set_hexpand(True)
        box.append(entry_tests)
        checks = [("--failfast", Gtk.CheckButton(label=t("widgets/control_panel/django_commands.py:test_failfast"))),
                  ("--keepdb", Gtk.CheckButton(label=t("widgets/control_panel/django_commands.py:test_keepdb"))),
                  ("--parallel", Gtk.CheckButton(label=t("widgets/control_panel/django_commands.py:test_parallel")))]
        for _flag, cb in checks:
            box.append(cb)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))
        def _do(*_):
            labels = entry_tests.get_text().split()
            flags = [f for f, cb in checks if cb.get_active()]
            dlg.close()
            self.terminal._log(f"▶ python {mp.name} test --noinput" + "".join(" " + a for a in flags + labels))
            self._run_cmd([sys.executable, str(mp), "test", "--noinput"] + flags + labels, cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry_tests.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _show_dumpdata_dialog(self, mp):
        """dumpdata — app(s)/modèle en option (vide = toute la base), fichier
        de sortie pré-rempli avec un nom horodaté pour ne jamais écraser une
        sauvegarde précédente par erreur."""
        title = t("widgets/control_panel.py:1161:17")
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1166:36"), xalign=0, wrap=True))
        entry_apps = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1167:49")); entry_apps.set_hexpand(True)
        box.append(entry_apps)
        default_name = f"backup_{datetime.now():%Y%m%d_%H%M%S}.json"
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1170:36"), xalign=0))
        entry_out = Gtk.Entry(); entry_out.set_text(default_name); entry_out.set_hexpand(True)
        box.append(entry_out)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1174:39"))
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1175:35"))
        def _do(*_):
            out_name = entry_out.get_text().strip() or default_name
            dlg.close()
            cmd_args = [sys.executable, str(mp), "dumpdata"]
            apps = entry_apps.get_text().strip().split()
            cmd_args.extend(apps)
            cmd_args.extend(["--indent", "2", "--output", out_name])
            log_parts = "dumpdata " + (" ".join(apps) + " " if apps else "") + f"--output {out_name}"
            self.terminal._log(f"▶ python {mp.name} {log_parts}")
            self._run_cmd(cmd_args, cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry_out.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _show_loaddata_dialog(self, mp):
        """loaddata — sélection obligatoire d'un fichier de fixtures via un
        sélecteur de fichiers (pas de valeur par défaut sensée ici)."""
        fc = Gtk.FileChooserDialog(
            title=t("widgets/control_panel.py:1196:19"),
            transient_for=self.get_root(),
            action=Gtk.FileChooserAction.OPEN,
        )
        fc.add_button(t("widgets/control_panel/django_commands.py:g:175:22"), Gtk.ResponseType.CANCEL)
        fc.add_button(t("ui3.052"), Gtk.ResponseType.ACCEPT)
        json_filter = Gtk.FileFilter(); json_filter.set_name(t("widgets/control_panel.py:keys:filter_fixtures"))
        for pattern in ("*.json", "*.yaml", "*.yml", "*.xml"):
            json_filter.add_pattern(pattern)
        fc.add_filter(json_filter)

        def _on_response(dlg, response):
            if response == Gtk.ResponseType.ACCEPT:
                gfile = dlg.get_file()
                path = gfile.get_path() if gfile else None
                if path:
                    self.terminal._log(f"▶ python {mp.name} loaddata {path}")
                    self._run_cmd([sys.executable, str(mp), "loaddata", path], cwd=str(mp.parent), retract=True)
            dlg.destroy()

        fc.connect("response", _on_response)
        fc.present()

    def _show_sqlmigrate_dialog(self, mp):
        """sqlmigrate — app_label ET nom de migration obligatoires tous les
        deux (contrairement à migrate --fake où la migration est optionnelle) :
        sans eux la commande Django elle-même échoue."""
        title = "sqlmigrate"
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1228:36"), xalign=0))
        entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1229:48")); entry_app.set_hexpand(True)
        box.append(entry_app)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1231:36"), xalign=0))
        entry_mig = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1232:48")); entry_mig.set_hexpand(True)
        box.append(entry_mig)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1235:39"))
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1236:35"))
        def _do(*_):
            app_label = entry_app.get_text().strip()
            migration = entry_mig.get_text().strip()
            if not app_label or not migration: return
            dlg.close()
            self.terminal._log(f"▶ python {mp.name} sqlmigrate {app_label} {migration}")
            self._run_cmd([sys.executable, str(mp), "sqlmigrate", app_label, migration], cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry_mig.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _show_squashmigrations_dialog(self, mp):
        """squashmigrations — app_label et migration finale obligatoires,
        migration de départ optionnelle (comportement natif de la commande :
        sans elle, Django compresse depuis la toute première migration)."""
        title = "squashmigrations"
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1259:36"), xalign=0))
        entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1260:48")); entry_app.set_hexpand(True)
        box.append(entry_app)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1262:36"), xalign=0))
        entry_start = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1263:50")); entry_start.set_hexpand(True)
        box.append(entry_start)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1265:36"), xalign=0))
        entry_end = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1266:48")); entry_end.set_hexpand(True)
        box.append(entry_end)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))
        def _do(*_):
            app_label = entry_app.get_text().strip()
            end_mig = entry_end.get_text().strip()
            if not app_label or not end_mig: return
            dlg.close()
            start_mig = entry_start.get_text().strip()
            cmd_args = [sys.executable, str(mp), "squashmigrations", app_label]
            if start_mig:
                cmd_args.append(start_mig)
            cmd_args.append(end_mig)
            cmd_args.append("--no-input")
            self.terminal._log(f"▶ python {mp.name} " + " ".join(cmd_args[2:]))
            self._run_cmd(cmd_args, cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry_end.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _show_migrate_fake_dialog(self, mp, cmd: str):
        is_fake_initial = cmd == "migrate_fake_initial"
        flag = "--fake-initial" if is_fake_initial else "--fake"
        title = tf("widgets/control_panel.py:1294:18", flag)
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("widgets/control_panel/django_commands.py:app_facultative"), xalign=0))
        entry_app = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48")); entry_app.set_hexpand(True)
        box.append(entry_app)
        entry_mig = None
        if not is_fake_initial:
            box.append(Gtk.Label(label=t("widgets/control_panel.py:1303:40"), xalign=0))
            entry_mig = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1304:52")); entry_mig.set_hexpand(True)
            box.append(entry_mig)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1307:39"))
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1308:35"))
        def _do(*_):
            apps = entry_app.get_text().split()
            app_label = " ".join(apps)
            mig = entry_mig.get_text().strip() if entry_mig else ""
            if mig and len(apps) != 1:  # une migration ne se désigne qu'avec UNE application
                entry_app.grab_focus(); return
            dlg.close()
            cmd_args, sh = self._migrate_par_application([sys.executable, str(mp), "migrate", flag], apps)
            log_parts = f"migrate {flag} {app_label}".rstrip()
            if mig:
                cmd_args = list(cmd_args) + [mig]
                log_parts += f" {mig}"
            self.terminal._log(f"▶ python {mp.name} {log_parts}")
            self._run_cmd(cmd_args, cwd=str(mp.parent), shell=sh, retract=True)
        btn_ok.connect("clicked", _do)
        entry_app.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _show_makemigrations_empty_dialog(self, mp):
        dlg = Gtk.Dialog(title=t("widgets/control_panel.py:1329:32"), transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, "makemigrations --empty")
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1298:36"), xalign=0))
        entry = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1299:48")); entry.set_hexpand(True)
        box.append(entry)
        box.append(Gtk.Label(label=t("widgets/control_panel.py:1333:36"), xalign=0))
        entry_name = Gtk.Entry(placeholder_text=t("widgets/control_panel.py:1334:44")); entry_name.set_hexpand(True)
        box.append(entry_name)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1337:39"))
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1338:35"))
        def _do(*_):
            app_label = entry.get_text().strip()
            if not app_label:
                entry.grab_focus(); return
            name = entry_name.get_text().strip()
            dlg.close()
            extra = ["-n", name] if name else []
            self.terminal._log(f"▶ python {mp.name} makemigrations --empty {app_label} " + " ".join(extra))
            self._run_cmd([sys.executable, str(mp), "makemigrations", "--empty", app_label] + extra, cwd=str(mp.parent), retract=True)
        btn_ok.connect("clicked", _do)
        entry.connect("activate", _do)
        entry_name.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()

    def _run_interactive_command(self, command):
        mp = self._manage_path()
        if not mp: return
        full_cmd = f"{sys.executable} {mp.name} {command}"
        self.terminal._log(tf("widgets/control_panel/django_commands.py:r:369:27", full_cmd))
        NativeTtyTerminal(self.get_root(), f"Django: {command}", full_cmd, cwd=str(mp.parent))

    def _show_createsuperuser_dialog(self, *_):
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1359:35"), transient_for=self.get_root()); dialog.add_css_class("rounded-dialog"); dialog.set_resizable(False)
        self._arm_dialog(dialog)
        dialog.set_default_size(-1, -1)
        enable_window_controls(dialog, t("widgets/control_panel/django_commands.py:r:376:39"))
        content = dialog.get_content_area(); content.set_spacing(12); set_margins(content, 16)
        grid = Gtk.Grid(); grid.set_row_spacing(8); grid.set_column_spacing(8)
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1363:37"), xalign=0), 0, 0, 1, 1)
        entry_user = Gtk.Entry(); entry_user.set_placeholder_text("admin"); grid.attach(entry_user, 1, 0, 1, 1)
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1365:37"), xalign=0), 0, 1, 1, 1)
        entry_email = Gtk.Entry(); entry_email.set_placeholder_text(t("widgets/control_panel.py:1366:69")); grid.attach(entry_email, 1, 1, 1, 1)
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1367:37"), xalign=0), 0, 2, 1, 1)
        entry_pwd = Gtk.Entry(); entry_pwd.set_visibility(False); grid.attach(entry_pwd, 1, 2, 1, 1)
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:1369:37"), xalign=0), 0, 3, 1, 1)
        entry_pwd_confirm = Gtk.Entry(); entry_pwd_confirm.set_visibility(False); grid.attach(entry_pwd_confirm, 1, 3, 1, 1)
        content.append(grid)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6); btn_box.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_create = Gtk.Button(icon_name="list-add-symbolic", tooltip_text=t("widgets/control_panel.py:1373:81"), css_classes=["suggested-action"])
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1373:39"))
        btn_box.append(btn_cancel); btn_box.append(btn_create); content.append(btn_box)
        def on_create(*_):
            username = entry_user.get_text().strip(); email = entry_email.get_text().strip(); pwd = entry_pwd.get_text(); pwd_confirm = entry_pwd_confirm.get_text()
            if not username or not pwd: self.show_toast(t("widgets/control_panel/django_commands.py:365:57")); return
            if pwd != pwd_confirm: self.show_toast(t("widgets/control_panel/django_commands.py:366:52")); return
            mp = self._manage_path()
            if not mp: return
            self.terminal._log(tf("widgets/control_panel/django_commands.py:r:398:31", username))
            extra_env = {"DJANGO_SUPERUSER_USERNAME": username, "DJANGO_SUPERUSER_EMAIL": email, "DJANGO_SUPERUSER_PASSWORD": pwd}
            self._run_cmd([sys.executable, str(mp), "createsuperuser", "--noinput"], cwd=str(mp.parent), extra_env=extra_env, retract=True)
            dialog.destroy()
        btn_create.connect("clicked", on_create); btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        buttons_as_list(content); dialog.present()

    def _show_startapp_dialog(self, *_):
        """Ouvre un dialogue pour créer une nouvelle app Django"""
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1389:35"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t("widgets/control_panel/django_commands.py:r:409:39"))
        dialog.add_css_class("rounded-dialog")
        dialog.set_resizable(False)
        dialog.set_default_size(-1, -1)
        
        content = dialog.get_content_area()
        content.set_spacing(12)
        set_margins(content, 16)
        
        # Information
        info_lbl = Gtk.Label(label=t("widgets/control_panel.py:1399:36"), xalign=0, margin_bottom=8)
        info_lbl.add_css_class("dim-label")
        content.append(info_lbl)
        
        # Champ de saisie
        entry_name = Gtk.Entry()
        entry_name.set_placeholder_text("nom_de_l_app")
        entry_name.set_activates_default(True)
        content.append(entry_name)
        
        # Boutons
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1411:39"))
        btn_create = Gtk.Button( css_classes=["suggested-action"], icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/control_panel.py:1412:39"))
        btn_box.append(btn_cancel)
        btn_box.append(btn_create)
        content.append(btn_box)
        
        def on_create(*_):
            app_name = entry_name.get_text().strip()
            if not app_name:
                self.show_toast(t("widgets/control_panel/django_commands.py:412:33"))
                return
            
            # Vérification basique du format
            if not re.match(r'^[a-zA-Z_]\w*$', app_name):
                self.show_toast(t("widgets/control_panel/django_commands.py:417:33"))
                return
                
            self._run_startapp(app_name)
            dialog.destroy()
            
        btn_create.connect("clicked", on_create)
        btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        entry_name.connect("activate", on_create)
        
        buttons_as_list(content)
        dialog.present()

    def _run_startapp(self, app_name):
        """Exécute la commande startapp"""
        mp = self._manage_path()
        if not mp:
            self.show_toast(t("widgets/control_panel/django_commands.py:434:29"))
            return
            
        self.terminal._log(tf("widgets/control_panel/django_commands.py:r:467:27", app_name))
        # Exécution de la commande
        self._assist_startapp(mp, app_name)  # startapp + tout ce qu'une vraie application attend (widgets/django_assistance.py)

    def _show_startproject_dialog(self, *_):
        """Ouvre un dialogue pour démarrer un nouveau projet Django (django-admin startproject)."""
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1458:35"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t("widgets/control_panel/django_commands.py:r:483:39"))
        dialog.add_css_class("rounded-dialog")
        dialog.set_resizable(False)
        dialog.set_default_size(-1, -1)

        content = dialog.get_content_area()
        content.set_spacing(12)
        set_margins(content, 16)

        info_lbl = Gtk.Label(label=t("widgets/control_panel.py:1467:36"), xalign=0, margin_bottom=8)
        info_lbl.add_css_class("dim-label")
        info_lbl.set_wrap(True)
        content.append(info_lbl)

        entry_name = Gtk.Entry()
        entry_name.set_placeholder_text("nom_du_projet")
        entry_name.set_activates_default(True)
        content.append(entry_name)

        # Projet indépendant : nouveau dossier dans les projets du dossier de travail, quel que soit le projet ouvert,
        # sans rien effacer ni fusionner ; le projet créé est ensuite ouvert. Coché d'office s'il n'y a aucun projet ouvert.
        P = "widgets/control_panel/django_commands.py:independant:"
        chk_indep = Gtk.CheckButton(label=t(P + "option"), active=not self.get_project_root())
        content.append(chk_indep)
        lbl_indep = Gtk.Label(label=t(P + "aide"), xalign=0, wrap=True, css_classes=["dim-label"])
        content.append(lbl_indep)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1478:39"))
        btn_create = Gtk.Button( css_classes=["suggested-action"], icon_name="list-add-symbolic")
        btn_create.set_tooltip_text(t("widgets/control_panel.py:1479:39"))
        btn_box.append(btn_cancel)
        btn_box.append(btn_create)
        content.append(btn_box)

        def on_create(*_):
            project_name = entry_name.get_text().strip()
            if not project_name:
                self.show_toast(t("widgets/control_panel/django_commands.py:483:33"))
                return
            if not re.match(r'^[a-zA-Z_]\w*$', project_name):
                self.show_toast(t("widgets/control_panel/django_commands.py:486:33"))
                return
            if chk_indep.get_active():
                self._run_startproject_independant(project_name)
            else:
                self._run_startproject(project_name)
            dialog.destroy()

        btn_create.connect("clicked", on_create)
        btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        entry_name.connect("activate", on_create)

        buttons_as_list(content)
        dialog.present()

    @staticmethod
    def _dossier_libre(parent: Path, name: str) -> Path:
        """Premier dossier inexistant parmi parent/name, parent/name_2, parent/name_3… : on ne réutilise ni n'efface
        jamais un dossier déjà présent (projet créé auparavant compris)."""
        cible, n = parent / name, 2
        while cible.exists():
            cible = parent / f"{name}_{n}"
            n += 1
        return cible

    def _run_startproject_independant(self, project_name):
        """Projet Django INDÉPENDANT : crée son propre dossier dans <dossier de travail>/projects (jamais dans le projet
        ouvert), y lance `django-admin startproject`, puis l'ouvre. Rien de ce qui existe n'est modifié ni supprimé."""
        P = "widgets/control_panel/django_commands.py:independant:"
        try:
            racine = get_projects_root((self.get_config() or {}).get("work_dir"))
            racine.mkdir(parents=True, exist_ok=True)
            cible = self._dossier_libre(racine, project_name)
            cible.mkdir(parents=False, exist_ok=False)   # refuse de toucher un dossier apparu entre-temps
        except OSError as e:
            self.show_toast(tf(P + "erreur", e))
            return
        self.terminal._log(tf(P + "lancement", cible))

        def _thread():
            try:
                res = subprocess.run([sys.executable, "-m", "django", "startproject", project_name, "."],
                                     cwd=str(cible), capture_output=True, text=True, timeout=120)
                if res.returncode != 0:
                    GLib.idle_add(self._fin_independant, None, (res.stderr or res.stdout or "").strip(), project_name)
                else:
                    from ..django_assistance import completer_projet
                    completer_projet(cible / "manage.py", self._assist_log)  # structure de projet sérieux
                    GLib.idle_add(self._fin_independant, cible, "", project_name)
            except Exception as e:
                GLib.idle_add(self._fin_independant, None, str(e), project_name)
        threading.Thread(target=_thread, daemon=True).start()

    def _fin_independant(self, cible, erreur, project_name):
        """Thread GTK : ouvre le projet indépendant créé, ou signale l'échec (le dossier vide créé n'est pas supprimé)."""
        P = "widgets/control_panel/django_commands.py:independant:"
        if cible is None:
            self.terminal._log(tf(P + "erreur", erreur))
            self.show_toast(tf(P + "erreur", erreur))
            return False
        if self.on_load_project:
            self.on_load_project(cible)
        self.show_toast(tf(P + "cree", project_name, cible))
        return False

    def _run_startproject(self, project_name):
        """Exécute django-admin startproject dans le dossier actuellement ouvert."""
        root = self.get_project_root()
        if not root:
            self.show_toast(t("widgets/control_panel/django_commands.py:502:29"))
            return

        self.terminal._log(tf("widgets/control_panel/django_commands.py:r:536:27", project_name))
        self._assist_startproject(root, project_name)  # startproject + structure de projet sérieux

    def _open_full_project_generator(self, *_):
        """Copie le projet de base embarqué (base_projects/agentgy/) vers un
        dossier de destination CHOISI PAR L'UTILISATEUR — jamais le dossier
        du projet actuellement ouvert (§correctif : copier dans le projet
        déjà ouvert fusionnait les deux projets sans que ce soit demandé —
        ce bouton crée la base d'un AUTRE projet, donc on demande où la
        mettre). Ne génère ni n'improvise rien : c'est toujours le même
        exemplaire, copié tel quel, servant de point de départ."""
        Gtk.FileDialog(title=t("widgets/control_panel/django_commands.py:523:30")).select_folder(
            self.get_root(), None, self._retracting(self._on_full_project_dest_chosen))

    def _on_full_project_dest_chosen(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
        except Exception:
            return
        if not folder:
            return
        self._start_full_project_copy(Path(folder.get_path()))

    def _start_full_project_copy(self, dest: Path, force: bool = False, update: bool = False):
        """§correctif « suppression silencieuse » : si un projet existe
        déjà dans ``dest``, on ne le supprime plus jamais automatiquement
        — confirmation explicite requise avant de forcer le remplacement,
        pour ne jamais écraser une mise à jour déjà faite sur ce projet.

        §correctif « choisir mise à jour ou installation » (19/09/2026) :
        copy_base_project supportait déjà un mode ``update=True`` (fusion
        sans suppression, dirs_exist_ok=True — les fichiers du projet de
        base sont réécrits mais rien d'autre n'est touché ni supprimé)
        mais rien dans l'interface ne le proposait jamais : la
        confirmation n'offrait que « Forcer le remplacement » (suppression
        puis recopie complète) ou « Annuler ». Ajout du vrai 3e choix
        « Mettre à jour » à ce dialogue."""
        if not force and not update and project_already_exists(dest):
            dlg = Gtk.AlertDialog()
            dlg.set_message(t("widgets/control_panel/django_commands.py:551:29"))
            dlg.set_detail(
                tf("widgets/control_panel/django_commands.py:r:584:16", dest))
            dlg.set_buttons([t("widgets/control_panel/django_commands.py:g:569:29"), t("widgets/control_panel/django_commands.py:g:569:40"), t("widgets/control_panel/django_commands.py:g:569:58")])
            dlg.set_cancel_button(0)
            dlg.set_default_button(0)

            def _resp(d, res):
                try:
                    idx = d.choose_finish(res)
                except Exception:
                    self._retract_panel()
                    return
                if idx == 1:
                    self._start_full_project_copy(dest, update=True)
                elif idx == 2:
                    self._start_full_project_copy(dest, force=True)
                self._retract_panel()

            dlg.choose(self.get_root(), None, _resp)
            return

        ok = copy_base_project(dest, self.terminal._log, self.show_toast, force=force, update=update)
        if ok and self.on_load_project:
            self.on_load_project(dest)
