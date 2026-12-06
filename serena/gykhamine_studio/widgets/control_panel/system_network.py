"""system_network — gestion systeme : pare-feu, reseau, systemd.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t, tf
import subprocess, threading, json
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import global_log, set_margins, enable_window_controls
from ..responsive import buttons_as_list
from ...database import _get_db_path

from .helpers import _wrap_scroll
from ...ui_icons import tab_label_box


class SystemNetworkMixin:
    """Méthodes de ControlPanel : gestion systeme : pare-feu, reseau, systemd."""

    # ═══════════════════════════════════════════════════════════════════════
    #  GESTION SYSTÈME AVANCÉE (Firewall, Réseau, Systemd LiveOS)
    # ═══════════════════════════════════════════════════════════════════════

    def _show_system_manager_dialog(self, *_):
        """Ouvre le panneau de gestion système (journalise toute exception d'ouverture au lieu de l'avaler)."""
        try:
            return self._show_system_manager_dialog_impl()
        except Exception as exc:
            import traceback
            global_log(tf("widgets/control_panel/system_network.py:log:31:23", type(exc).__name__, exc, traceback.format_exc()))
            print(traceback.format_exc(), flush=True)
            self.show_toast(tf("widgets/control_panel/system_network.py:r:33:28", type(exc).__name__, exc))

    def _show_system_manager_dialog_impl(self):
        """Construit le panneau de gestion système complet avec les anciens ET nouveaux onglets"""
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:1952:35"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t("widgets/control_panel/system_network.py:r:39:39"))
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(1200, 850) # Fenêtre plus grande pour tout voir
        
        content = dialog.get_content_area()
        content.set_spacing(0)
        set_margins(content, 0)
        
        # Notebook Principal
        notebook = Gtk.Notebook()
        notebook.set_vexpand(True)
        notebook.set_hexpand(True)
        
        # Chaque onglet est construit isolément : si l'un lève une exception, il est journalisé
        # (traceback complet dans le journal global) et remplacé par une page d'erreur, au lieu
        # d'empêcher TOUT le dialogue de s'ouvrir sans aucun message.
        import traceback
        def _add(builder, icon, label, scroll=False):
            try:
                page = builder()
                if scroll:
                    page = _wrap_scroll(page)
            except Exception as exc:
                global_log(tf("widgets/control_panel/system_network.py:log:62:27", label, type(exc).__name__, exc, traceback.format_exc()))
                page = Gtk.Label(label=f"❌ {label} : {type(exc).__name__}: {exc}", wrap=True, selectable=True)
                set_margins(page, 16)
            notebook.append_page(page, tab_label_box(icon, label))

        _add(self._build_firewall_page, "security-high-symbolic", t("widgets/control_panel.py:1967:75"))
        _add(self._build_network_page, "network-wired-symbolic", t("widgets/control_panel.py:1968:88"), scroll=True)
        _add(self._build_systemd_page, "applications-system-symbolic", t("widgets/control_panel.py:1969:74"))
        _add(self._build_dns_page, "network-server-symbolic", t("widgets/control_panel.py:1973:70"), scroll=True)
        _add(self._build_hosts_page, "network-server-symbolic", "Hosts", scroll=True)
        _add(self._build_tor_page, "network-vpn-symbolic", t("widgets/control_panel.py:1974:84"), scroll=True)
        _add(self._build_dnf_page, "system-software-install-symbolic", t("widgets/control_panel.py:1975:70"), scroll=True)
        _add(self._build_pip_page, "python3-symbolic", t("widgets/control_panel.py:1976:70"), scroll=True)
        _add(self._build_grub_page, "drive-harddisk-symbolic", "GRUB", scroll=True)
        # NOTE : l'onglet ESP32/MicroPython a été retiré d'ici — voir
        # extensions_disponibles/esp32_manager_dialog.py (extension installable).

        content.append(notebook)
        
        buttons_as_list(content)
        dialog.present()

    def _build_firewall_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 10)
        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.lbl_ufw_status = Gtk.Label(label=t("widgets/control_panel.py:1987:47"), css_classes=["heading"])
        btn_refresh_fw = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_fw.set_tooltip_text(t("widgets/control_panel.py:1988:43"))
        btn_refresh_fw.connect("clicked", lambda *_: self._refresh_ufw_status())
        self.ufw_lamp = Gtk.Label(label="⬤"); self.ufw_lamp.add_css_class("status-dot-off"); self._register_dot("ufw", self.ufw_lamp)   # même point que les serveurs Django
        status_box.append(self.ufw_lamp); status_box.append(self.lbl_ufw_status)
        status_box.append(btn_refresh_fw)
        box.append(status_box)
        action_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_enable = Gtk.Button( css_classes=["suggested-action"], icon_name="media-playback-start-symbolic")
        btn_enable.set_tooltip_text(t("widgets/control_panel.py:1994:39"))
        btn_enable.connect("clicked", lambda *_: self._run_ufw_command("start"))
        btn_disable = Gtk.Button( css_classes=["destructive-action"], icon_name="media-playback-stop-symbolic")
        btn_disable.set_tooltip_text(t("widgets/control_panel.py:1996:40"))
        btn_disable.connect("clicked", lambda *_: self._run_ufw_command("stop"))
        action_box.append(btn_enable)
        action_box.append(btn_disable)
        box.append(action_box)
        rule_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        entry_port = Gtk.Entry()
        entry_port.set_placeholder_text(t("widgets/control_panel.py:2003:41"))
        entry_port.set_hexpand(True)
        combo_proto = Gtk.ComboBoxText()
        combo_proto.append_text("tcp")
        combo_proto.append_text("udp")
        combo_proto.append_text("any")
        combo_proto.set_active(0)
        btn_allow = Gtk.Button(icon_name="emblem-ok-symbolic")
        btn_allow.set_tooltip_text(t("widgets/control_panel.py:2010:38"))
        btn_allow.connect("clicked", lambda *_: self._ufw_allow_port(entry_port.get_text(), combo_proto.get_active_text()))
        btn_deny = Gtk.Button(icon_name="process-stop-symbolic")
        btn_deny.set_tooltip_text(t("widgets/control_panel.py:2012:37"))
        btn_deny.connect("clicked", lambda *_: self._ufw_deny_port(entry_port.get_text(), combo_proto.get_active_text()))
        rule_box.append(entry_port)
        rule_box.append(combo_proto)
        rule_box.append(btn_allow)
        rule_box.append(btn_deny)
        box.append(rule_box)
        # Bouton reload firewalld
        btn_reload = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_reload.set_tooltip_text(t("widgets/control_panel.py:2020:39"))
        btn_reload.connect("clicked", lambda *_: self._run_ufw_command("reload"))
        box.append(btn_reload)
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.txt_fw_rules = Gtk.TextView()
        self.txt_fw_rules.set_editable(False)
        self.txt_fw_rules.set_monospace(True)
        self.txt_fw_rules.add_css_class("log-view")
        scroll.set_child(self.txt_fw_rules)
        box.append(scroll)
        import threading, subprocess, gi
        gi.require_version("GLib", "2.0")
        from gi.repository import GLib
        GLib.idle_add(self._refresh_ufw_status)
        return box

    def _refresh_ufw_status(self):
        def _thread():
            try:
                import subprocess, gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                # État du service firewalld
                state_proc = self._sudo_run(["sudo", "firewall-cmd", "--state"], capture_output=True, text=True)
                is_running = state_proc.returncode == 0 and "running" in state_proc.stdout.strip()
                # Règles détaillées
                list_proc = self._sudo_run(["sudo", "firewall-cmd", "--list-all"], capture_output=True, text=True)
                output = list_proc.stdout.strip() or list_proc.stderr.strip()
                GLib.idle_add(lambda: self.txt_fw_rules.get_buffer().set_text(output))
                if is_running:
                    GLib.idle_add(lambda: self.lbl_ufw_status.set_text(t("widgets/control_panel.py:2051:72")))
                    GLib.idle_add(lambda: self.lbl_ufw_status.remove_css_class("dim-label")); GLib.idle_add(self._set_dot, "ufw", True)
                else:
                    GLib.idle_add(lambda: self.lbl_ufw_status.set_text(t("widgets/control_panel.py:2054:72")))
                    GLib.idle_add(lambda: self.lbl_ufw_status.add_css_class("dim-label")); GLib.idle_add(self._set_dot, "ufw", False)
            except Exception as e:
                import gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                GLib.idle_add(lambda: self.txt_fw_rules.get_buffer().set_text(tf("widgets/control_panel.py:2061:80", e)))
        import threading
        threading.Thread(target=_thread, daemon=True).start()

    def _run_ufw_command(self, cmd):
        # cmd peut être : "start", "stop", "reload", "allow PORT/PROTO", "remove allow PORT/PROTO"
        self.terminal._log(f"▶ firewall-cmd / systemctl firewalld {cmd}")
        def _thread():
            try:
                import subprocess, gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                if cmd in ("start", "stop", "restart"):
                    proc = self._priv(["systemctl", cmd, "firewalld"])
                elif cmd == "reload":
                    proc = self._priv(["firewall-cmd", "--reload"])
                else:
                    # allow/remove allow PORT/PROTO
                    proc = self._priv(["firewall-cmd", "--permanent", f"--{cmd}"])
                    if proc.returncode == 0:
                        self._priv(["firewall-cmd", "--reload"])
                output = proc.stdout.strip() + proc.stderr.strip()
                GLib.idle_add(lambda: self.terminal._log(output))
                GLib.idle_add(self._refresh_ufw_status)
                if proc.returncode == 0:
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:167:56", cmd)))
                else:
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:r:194:58", cmd)))
            except Exception as e:
                import gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:199:57", e)))
        import threading
        threading.Thread(target=_thread, daemon=True).start()

    def _ufw_allow_port(self, port, proto):
        if not port: return self.show_toast(t("widgets/control_panel/system_network.py:176:45"))
        # firewall-cmd --permanent --add-port=PORT/PROTO
        port_spec = f"{port}/{proto}" if proto != "any" else f"{port}/tcp"
        self._run_ufw_command(f"add-port={port_spec}")

    def _ufw_deny_port(self, port, proto):
        if not port: return self.show_toast(t("widgets/control_panel/system_network.py:182:45"))
        # firewall-cmd --permanent --remove-port=PORT/PROTO
        port_spec = f"{port}/{proto}" if proto != "any" else f"{port}/tcp"
        self._run_ufw_command(f"remove-port={port_spec}")

    def _build_network_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 10)
        info_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=5)
        self._net_iface = "eth0"  # nom réel de l'interface (donnée), distinct du texte du label
        self.lbl_interface = Gtk.Label(label=t("widgets/control_panel.py:2109:46"), xalign=0, css_classes=["heading"])
        self.lbl_current_ip = Gtk.Label(label=t("widgets/control_panel.py:2110:47"), xalign=0)
        info_box.append(self.lbl_interface)
        info_box.append(self.lbl_current_ip)
        box.append(info_box)
        grid = Gtk.Grid()
        grid.set_column_spacing(10)
        grid.set_row_spacing(10)
        row = 0
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2118:37"), xalign=0), 0, row, 1, 1)
        self.combo_net_mode = Gtk.ComboBoxText()
        self.combo_net_mode.append_text(t("widgets/control_panel/system_network.py:g:205:40"))
        self.combo_net_mode.append_text(t("widgets/control_panel/system_network.py:g:206:40"))
        self.combo_net_mode.connect("changed", self._on_net_mode_changed)
        grid.attach(self.combo_net_mode, 1, row, 1, 1)
        row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2125:37"), xalign=0), 0, row, 1, 1)
        self.entry_ip = Gtk.Entry()
        self.entry_ip.set_sensitive(False)
        grid.attach(self.entry_ip, 1, row, 1, 1)
        row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2130:37"), xalign=0), 0, row, 1, 1)
        self.entry_mask = Gtk.Entry()
        self.entry_mask.set_text("24")
        self.entry_mask.set_sensitive(False)
        grid.attach(self.entry_mask, 1, row, 1, 1)
        row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2136:37"), xalign=0), 0, row, 1, 1)
        self.entry_gw = Gtk.Entry()
        self.entry_gw.set_sensitive(False)
        grid.attach(self.entry_gw, 1, row, 1, 1)
        row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2141:37"), xalign=0), 0, row, 1, 1)
        self.entry_dns = Gtk.Entry()
        self.entry_dns.set_text("8.8.8.8, 1.1.1.1")
        self.entry_dns.set_sensitive(False)
        grid.attach(self.entry_dns, 1, row, 1, 1)
        box.append(grid)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END)
        btn_detect = Gtk.Button(icon_name="edit-find-symbolic")
        btn_detect.set_tooltip_text(t("widgets/control_panel.py:2148:39"))
        btn_detect.connect("clicked", lambda *_: self._detect_network_config())
        btn_apply = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_apply.set_tooltip_text(t("widgets/control_panel.py:2150:38"))
        btn_apply.connect("clicked", lambda *_: self._apply_network_config())
        btn_box.append(btn_detect)
        btn_box.append(btn_apply)
        box.append(btn_box)
        import threading, gi
        gi.require_version("GLib", "2.0")
        from gi.repository import GLib
        GLib.idle_add(self._detect_network_config)
        return box

    def _detect_network_config(self):
        def _thread():
            try:
                import subprocess, json, gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                proc = subprocess.run(["ip", "route", "show", "default"], capture_output=True, text=True)
                iface = "eth0"
                if proc.returncode == 0 and proc.stdout:
                    parts = proc.stdout.split()
                    if "dev" in parts:
                        idx = parts.index("dev")
                        if idx + 1 < len(parts):
                            iface = parts[idx+1]
                self._net_iface = iface
                GLib.idle_add(lambda: self.lbl_interface.set_text(tf("widgets/control_panel.py:2176:68", iface)))
                proc_ip = subprocess.run(["ip", "-j", "addr", "show", iface], capture_output=True, text=True)
                ip_addr = t("widgets/control_panel/system_network.py:r:291:26")
                if proc_ip.returncode == 0:
                    data = json.loads(proc_ip.stdout)
                    if data and data[0].get("addr_info"):
                        for addr in data[0]["addr_info"]:
                            if addr["family"] == "inet":
                                ip_addr = f"{addr['local']}/{addr['prefixlen']}"
                                break
                GLib.idle_add(lambda: self.lbl_current_ip.set_text(tf("widgets/control_panel.py:2186:69", ip_addr)))
                GLib.idle_add(lambda: self.entry_ip.set_text(ip_addr.split('/')[0] if '/' in ip_addr else ""))
            except Exception as e:
                import gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:305:57", e)))
        import threading
        threading.Thread(target=_thread, daemon=True).start()

    def _on_net_mode_changed(self, combo):
        is_static = combo.get_active() == 1
        self.entry_ip.set_sensitive(is_static)
        self.entry_mask.set_sensitive(is_static)
        self.entry_gw.set_sensitive(is_static)
        self.entry_dns.set_sensitive(is_static)

    def _apply_network_config(self):
        iface = self._net_iface  # donnée stockée, jamais relue depuis le label traduit
        if self.combo_net_mode.get_active() == 0:  # 0 = DHCP (index, jamais le texte affiché : il est traduit)
            self.terminal._log(tf("widgets/control_panel/system_network.py:r:319:31", iface))
            self._run_network_script(f"dhclient -r {iface} && dhclient {iface}")
        else:
            ip = self.entry_ip.get_text().strip()
            mask = self.entry_mask.get_text().strip()
            gw = self.entry_gw.get_text().strip()
            dns = self.entry_dns.get_text().strip()
            if not ip or not gw:
                return self.show_toast(t("widgets/control_panel/system_network.py:298:40"))
            self.terminal._log(f"▶ Configuration Statique: {ip}/{mask} via {gw}")
            dns_list = [f"nameserver {d.strip()}" for d in dns.split(',')]
            dns_text = "\n".join(dns_list)
            script = f"ip addr flush dev {iface}\n"
            script += f"ip addr add {ip}/{mask} dev {iface}\n"
            script += f"ip route add default via {gw}\n"
            script += f"printf '%s\n' '{dns_text}' > /etc/resolv.conf\n"
            self._run_network_script(script)

    def _run_network_script(self, script):
        self._retour_terminal()
        def _thread():
            try:
                import subprocess, gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                proc = self._sudo_run(["sudo", "bash", "-c", script], capture_output=True, text=True)
                output = proc.stdout + proc.stderr
                GLib.idle_add(lambda: self.terminal._log(output))
                if proc.returncode == 0:
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_network.py:318:59")))
                    GLib.idle_add(self._detect_network_config)
                else:
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_network.py:321:59")))
            except Exception as e:
                import gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:356:57", e)))
        import threading
        threading.Thread(target=_thread, daemon=True).start()

    def _build_systemd_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 10)
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_svc_search = Gtk.Entry()
        self.entry_svc_search.set_placeholder_text(t("widgets/control_panel.py:2251:52"))
        self.entry_svc_search.set_hexpand(True)
        self.entry_svc_search.connect("changed", lambda *_: self._filter_services())
        btn_refresh_svc = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_svc.set_tooltip_text(t("widgets/control_panel.py:2254:44"))
        btn_refresh_svc.connect("clicked", lambda *_: self._load_systemd_services())
        search_box.append(self.entry_svc_search)
        search_box.append(btn_refresh_svc)
        box.append(search_box)
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        self.listbox_services = Gtk.ListBox()
        self.listbox_services.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll.set_child(self.listbox_services)
        box.append(scroll)
        import threading, gi
        gi.require_version("GLib", "2.0")
        from gi.repository import GLib
        GLib.idle_add(self._load_systemd_services)
        return box

    def _load_systemd_services(self):
        db_cfg = self.get_config().get("db_path")  # lu ici (thread GTK) : le thread n'appelle plus get_config
        def _thread():
            try:
                import subprocess, gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                proc = subprocess.run(["systemctl", "list-unit-files", "--type=service", "--no-pager", "--no-legend"], capture_output=True, text=True)
                services = []
                if proc.returncode == 0:
                    for line in proc.stdout.splitlines():
                        parts = line.split()
                        if len(parts) >= 2:
                            services.append((parts[0], parts[1]))
                # Etat d'auto-demarrage de TOUS les services calcule ICI, hors thread GTK : une seule lecture sqlite + l'etat
                # deja donne par `list-unit-files` (avant : sqlite + `systemctl is-enabled` PAR ligne, dans le thread GTK =
                # des centaines de sous-processus -> application figee, dialogue jamais affiche).
                saved = {}
                try:
                    import sqlite3
                    con = sqlite3.connect(str(_get_db_path(db_cfg)), timeout=2)
                    con.execute("CREATE TABLE IF NOT EXISTS liveos_services (name TEXT PRIMARY KEY, auto_start INTEGER DEFAULT 0)")
                    saved = dict(con.execute("SELECT name, auto_start FROM liveos_services").fetchall()); con.close()
                except Exception:
                    saved = {}
                self._svc_auto = {n: (bool(saved[n]) if n in saved else st not in ("disabled", "masked", "masked-runtime", "bad", "not-found")) for n, st in services}
                GLib.idle_add(lambda: self._populate_service_list(services))
            except Exception as e:
                import gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:417:57", e)))
        import threading
        threading.Thread(target=_thread, daemon=True).start()

    def _populate_service_list(self, services):
        self.all_services = services
        self._filter_services()

    def _filter_services(self):
        query = self.entry_svc_search.get_text().lower()
        self._svc_gen = getattr(self, "_svc_gen", 0) + 1  # une nouvelle saisie annule le remplissage en cours
        gen = self._svc_gen
        while child := self.listbox_services.get_first_child():
            self.listbox_services.remove(child)
        todo = iter([(n, st) for n, st in getattr(self, "all_services", []) if query in n.lower()])
        def _batch():
            if gen != self._svc_gen: return False
            for _ in range(40):  # par paquets : l'interface reste fluide meme avec des centaines de services
                item = next(todo, None)
                if item is None: return False
                self.listbox_services.append(self._create_service_row(*item))
            return True
        GLib.idle_add(_batch)


    def _create_service_row(self, name, state):
        row = Gtk.ListBoxRow()
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        set_margins(box, 8)
        info_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        info_box.append(Gtk.Label(label=name, xalign=0, css_classes=["heading"]))
        lbl_state = Gtk.Label(label=tf("widgets/control_panel.py:2312:43", state), xalign=0, css_classes=["dim-label"])
        info_box.append(lbl_state)
        info_box.set_hexpand(True); info_box.add_css_class("tbl-cell")
        box.append(info_box)
        ctrl_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=5, css_classes=["tbl-cell"])
        btn_start = Gtk.Button(icon_name="media-playback-start-symbolic"); btn_start.set_tooltip_text(t("widgets/control_panel.py:2318:71"))
        btn_start.connect("clicked", lambda *_: self._control_service(name, "start"))
        btn_stop = Gtk.Button(icon_name="media-playback-stop-symbolic"); btn_stop.set_tooltip_text(t("widgets/control_panel.py:2320:69"))
        btn_stop.connect("clicked", lambda *_: self._control_service(name, "stop"))
        btn_auto = Gtk.ToggleButton(icon_name="system-run-symbolic")
        btn_auto.set_tooltip_text(t("widgets/control_panel.py:2323:35"))
        btn_auto.set_active(self._is_service_auto_start(name))
        btn_auto.connect("toggled", lambda b: self._toggle_service_auto_start(name, b.get_active(), lbl_state))
        ctrl_box.append(btn_start)
        ctrl_box.append(btn_stop)
        ctrl_box.append(btn_auto)
        box.append(ctrl_box)
        row.set_child(box)
        return row

    def _is_service_auto_start(self, service_name):
        cache = getattr(self, "_svc_auto", None)
        if cache is not None and service_name in cache:
            return cache[service_name]  # calcule hors thread GTK par _load_systemd_services
        import sqlite3, subprocess
        db_path = _get_db_path(self.get_config().get("db_path"))
        try:
            con = sqlite3.connect(str(db_path))
            cur = con.cursor()
            cur.execute("CREATE TABLE IF NOT EXISTS liveos_services (name TEXT PRIMARY KEY, auto_start INTEGER DEFAULT 0)")
            cur.execute("SELECT auto_start FROM liveos_services WHERE name=?", (service_name,))
            res = cur.fetchone()
            con.close()
            if res: return bool(res[0])
        except Exception as e:
            global_log(tf("widgets/control_panel/system_network.py:log:483:23", type(e).__name__, e))
        try:
            return subprocess.run(["systemctl", "is-enabled", service_name], capture_output=True).returncode == 0
        except Exception: return False

    def _toggle_service_auto_start(self, service_name, enable, label_widget):
        self._retour_terminal()
        if hasattr(self, "_svc_auto"): self._svc_auto[service_name] = bool(enable)
        import sqlite3, subprocess, gi
        gi.require_version("GLib", "2.0")
        from gi.repository import GLib
        db_path = _get_db_path(self.get_config().get("db_path"))
        try:
            con = sqlite3.connect(str(db_path))
            cur = con.cursor()
            cur.execute("CREATE TABLE IF NOT EXISTS liveos_services (name TEXT PRIMARY KEY, auto_start INTEGER DEFAULT 0)")
            cur.execute("INSERT OR REPLACE INTO liveos_services (name, auto_start) VALUES (?, ?)", (service_name, 1 if enable else 0))
            con.commit()
            con.close()
            cmd = "enable" if enable else "disable"
            def _work():  # root (sudo -n / pkexec) hors thread GTK : une fenêtre d'authentification ne doit pas figer l'interface
                try:
                    r = self._sudo_run(["sudo", "systemctl", cmd, service_name], capture_output=True, text=True)
                    ok = r.returncode == 0
                    GLib.idle_add(lambda: label_widget.set_text(tf("widgets/control_panel.py:2365:58", 'activé' if enable else 'désactivé') if ok else tf("widgets/control_panel/system_network.py:r:507:154", cmd)))
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:449:52", service_name, 'activé' if enable else 'désactivé') if ok else tf("widgets/control_panel/system_network.py:r:508:176", service_name, cmd)))
                    if not ok: GLib.idle_add(lambda: self.terminal._log(f"❌ systemctl {cmd} {service_name} : {(r.stderr or '').strip()[-300:]}"))
                except Exception as exc:
                    GLib.idle_add(lambda: self.terminal._log(f"❌ systemctl {cmd} {service_name} : {type(exc).__name__}: {exc}"))
            threading.Thread(target=_work, daemon=True).start()
        except Exception as e:
            import gi
            gi.require_version("GLib", "2.0")
            from gi.repository import GLib
            GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:517:53", e)))

    # ── GRUB ─────────────────────────────────────────────────────────────────

    def _build_grub_page(self):
        """Onglet GRUB : définir un mot de passe pour protéger le menu de démarrage."""
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        set_margins(page, 12)

        # Description
        lbl_info = Gtk.Label(
            label=t("widgets/control_panel/system_network.py:g:467:18"),
            wrap=True, xalign=0, css_classes=["dim-label"]
        )
        page.append(lbl_info)

        # Champ mot de passe
        lbl_pw = Gtk.Label(label=t("widgets/control_panel/system_network.py:g:473:33"), xalign=0)
        page.append(lbl_pw)
        self._entry_grub_pw = Gtk.PasswordEntry()
        self._entry_grub_pw.set_show_peek_icon(True)
        self._entry_grub_pw.set_property("placeholder-text", t("widgets/control_panel/system_network.py:g:477:49"))
        page.append(self._entry_grub_pw)

        # Confirmation
        lbl_pw2 = Gtk.Label(label=t("widgets/control_panel/system_network.py:g:484:34"), xalign=0)
        page.append(lbl_pw2)
        self._entry_grub_pw2 = Gtk.PasswordEntry()
        self._entry_grub_pw2.set_show_peek_icon(True)
        self._entry_grub_pw2.set_property("placeholder-text", t("widgets/control_panel/system_network.py:g:488:50"))
        page.append(self._entry_grub_pw2)

        # Nom d'utilisateur GRUB (superusers)
        lbl_user = Gtk.Label(label=t("widgets/control_panel/system_network.py:g:492:35"), xalign=0)
        page.append(lbl_user)
        self._entry_grub_user = Gtk.Entry()
        self._entry_grub_user.set_placeholder_text("root")
        self._entry_grub_user.set_text("root")
        page.append(self._entry_grub_user)

        # Bouton appliquer
        btn_apply = Gtk.Button(label=t("widgets/control_panel/system_network.py:g:500:37"))
        btn_apply.add_css_class("suggested-action")
        btn_apply.connect("clicked", self._set_grub_password)
        page.append(btn_apply)

        # Bouton supprimer la protection
        btn_remove = Gtk.Button(label=t("widgets/control_panel/system_network.py:g:506:38"))
        btn_remove.add_css_class("destructive-action")
        btn_remove.connect("clicked", self._remove_grub_password)
        page.append(btn_remove)

        return page

    def _set_grub_password(self, *_):
        """Hash le mot de passe GRUB avec grub-mkpasswd-pbkdf2 et l'écrit dans 40_custom."""
        pw = self._entry_grub_pw.get_text().strip()
        pw2 = self._entry_grub_pw2.get_text().strip()
        user = self._entry_grub_user.get_text().strip() or "root"

        if not pw:
            self.show_toast(t("widgets/control_panel/system_network.py:g:520:28"))
            return
        if pw != pw2:
            self.show_toast(t("widgets/control_panel/system_network.py:g:523:28"))
            return

        self.terminal._log(t("widgets/control_panel/system_network.py:r:584:27"))

        def _thread():
            import subprocess, gi
            gi.require_version("GLib", "2.0")
            from gi.repository import GLib
            try:
                # grub-mkpasswd-pbkdf2 lit le mot de passe sur stdin (2 fois)
                proc = subprocess.run(
                    ["grub-mkpasswd-pbkdf2"],
                    input=f"{pw}\n{pw}\n",
                    capture_output=True, text=True
                )
                output = proc.stdout + proc.stderr
                # Extraire la ligne "grub.pbkdf2.sha512.…"
                hash_line = ""
                for line in output.splitlines():
                    if "grub.pbkdf2" in line:
                        hash_line = line.split("is ")[-1].strip()
                        break
                if not hash_line:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:605:61", output)))
                    return

                # Écrire dans /etc/grub.d/40_custom
                custom_path = "/etc/grub.d/40_custom"
                grub_block = (
                    f"\n# === Mot de passe GRUB (géré par Serena) ===\n"
                    f"set superusers=\"{user}\"\n"
                    f"password_pbkdf2 {user} {hash_line}\n"
                )
                # Lire le fichier existant et remplacer le bloc géré, ou l'ajouter
                try:
                    with open(custom_path, "r", encoding="utf-8") as f:
                        content = f.read()
                except FileNotFoundError:
                    content = "#!/bin/sh\nexec tail -n +3 $0\n"

                # Supprimer l'ancien bloc géré s'il existe
                import re
                content = re.sub(
                    r"\n# === Mot de passe GRUB \(géré par (?:Gykhamine Studio|Serena)\) ===.*",
                    "",
                    content,
                    flags=re.DOTALL
                )
                content = content.rstrip() + grub_block

                write_proc = self._sudo_run(
                    ["sudo", "tee", custom_path],
                    input=content, capture_output=True, text=True
                )
                if write_proc.returncode != 0:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:637:61", write_proc.stderr)))
                    return

                self._sudo_run(["sudo", "chmod", "+x", custom_path], capture_output=True)

                # Régénérer grub.cfg
                upd = self._sudo_run(["sudo", "update-grub"], capture_output=True, text=True)
                log_out = upd.stdout + upd.stderr
                GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:645:57", log_out)))
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_network.py:g:588:54")))
                # Effacer les champs
                GLib.idle_add(lambda: self._entry_grub_pw.set_text(""))
                GLib.idle_add(lambda: self._entry_grub_pw2.set_text(""))
            except Exception as e:
                GLib.idle_add(lambda: self.terminal._log(f"❌ Exception GRUB : {e}"))

        import threading
        threading.Thread(target=_thread, daemon=True).start()

    def _remove_grub_password(self, *_):
        """Supprime le bloc mot de passe GRUB de 40_custom et régénère grub.cfg."""
        self.terminal._log(t("widgets/control_panel/system_network.py:r:658:27"))

        def _thread():
            import subprocess, re, gi
            gi.require_version("GLib", "2.0")
            from gi.repository import GLib
            try:
                custom_path = "/etc/grub.d/40_custom"
                with open(custom_path, "r", encoding="utf-8") as f:
                    content = f.read()
                content = re.sub(
                    r"\n# === Mot de passe GRUB \(géré par (?:Gykhamine Studio|Serena)\) ===.*",
                    "",
                    content,
                    flags=re.DOTALL
                )
                self._sudo_run(["sudo", "tee", custom_path], input=content.rstrip() + "\n",
                                capture_output=True, text=True)
                upd = self._sudo_run(["sudo", "update-grub"], capture_output=True, text=True)
                GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:677:57", upd.stdout, upd.stderr)))
                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_network.py:g:620:54")))
            except Exception as e:
                GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:680:57", e)))

        import threading
        threading.Thread(target=_thread, daemon=True).start()

    def _control_service(self, service_name, action):
        self.terminal._log(f"▶ sudo systemctl {action} {service_name}")
        def _thread():
            try:
                import subprocess, gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                proc = self._priv(["systemctl", action, service_name])
                if proc.returncode == 0:
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:465:60", service_name, action)))
                else:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_network.py:r:696:61", proc.stderr)))
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_network.py:r:697:58", service_name, action)))
            except Exception as e:
                import gi
                gi.require_version("GLib", "2.0")
                from gi.repository import GLib
                GLib.idle_add(lambda: self.terminal._log(f"❌ Exception: {e}"))
        import threading
        threading.Thread(target=_thread, daemon=True).start()
