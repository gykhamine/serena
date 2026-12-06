"""system_dns_hosts — gestion systeme : DNS, hosts, dnsmasq.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...i18n import t, tf
import re, subprocess, threading, time
from pathlib import Path
from datetime import datetime
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GLib, GtkSource
from ...config import global_log, set_margins, apply_dark_source_scheme
from ...async_utils import run_async


class SystemDnsHostsMixin:
    """Méthodes de ControlPanel : gestion systeme : DNS, hosts, dnsmasq."""

    # ═══════════════════════════════════════════════════════════════════════
    #  NOUVEAUX MODULES SYSTÈME (DNS, TOR, DNF, PIP)
    # ═══════════════════════════════════════════════════════════════════════

    # ─── 2. CONFIGURATION DNS COMPLÈTE ──────────────────────────────────────────
    def _build_dns_page(self):
        """Construit l'onglet DNS avec Formulaire, Gestion Service et Permissions Auto"""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 16)
        
        # --- Section 1: Contrôle du Service Dnsmasq (Vos boutons conservés) ---
        box.append(Gtk.Label(label=t("widgets/control_panel.py:2534:36"), xalign=0, css_classes=["heading"]))
        
        status_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.lbl_dnsmasq_status = Gtk.Label(label=t("widgets/control_panel.py:2537:51"), xalign=0, css_classes=["dim-label"])
        self.dnsmasq_lamp = Gtk.Label(label="⬤"); self.dnsmasq_lamp.add_css_class("status-dot-off"); self._register_dot("dnsmasq", self.dnsmasq_lamp)   # même point que les serveurs Django
        status_box.append(self.dnsmasq_lamp); status_box.append(self.lbl_dnsmasq_status)
        
        # Boutons de contrôle du service
        btn_start = Gtk.Button( css_classes=["ctrl-btn-start"], icon_name="media-playback-start-symbolic")
        btn_start.set_tooltip_text(t("widgets/control_panel.py:2541:38"))
        btn_start.connect("clicked", lambda *_: self._control_dnsmasq("start"))
        
        btn_stop = Gtk.Button( css_classes=["ctrl-btn-stop"], icon_name="media-playback-stop-symbolic")
        btn_stop.set_tooltip_text(t("widgets/control_panel.py:2544:37"))
        btn_stop.connect("clicked", lambda *_: self._control_dnsmasq("stop"))
        
        btn_restart = Gtk.Button( css_classes=["ctrl-btn-warn"], icon_name="view-refresh-symbolic")
        btn_restart.set_tooltip_text(t("widgets/control_panel.py:2547:40"))
        btn_restart.connect("clicked", lambda *_: self._control_dnsmasq("restart"))
        
        status_box.append(btn_start)
        status_box.append(btn_stop)
        status_box.append(btn_restart)
        box.append(status_box)
        
        box.append(Gtk.Separator(margin_top=10, margin_bottom=10))

        # --- Section 2: Configuration DNS Client (/etc/resolv.conf) ---
        box.append(Gtk.Label(label=t("widgets/control_panel.py:2558:36"), xalign=0, css_classes=["heading"]))
        grid_client = Gtk.Grid(); grid_client.set_column_spacing(10); grid_client.set_row_spacing(10)
        row = 0
        
        grid_client.attach(Gtk.Label(label=t("widgets/control_panel.py:2562:44"), xalign=0), 0, row, 1, 1)
        self.txt_current_dns = GtkSource.View()
        self.txt_current_dns.set_editable(False)
        self.txt_current_dns.set_monospace(True)
        self.txt_current_dns.set_size_request(-1, 50)
        self.txt_current_dns.set_show_line_numbers(True)
        apply_dark_source_scheme(self.txt_current_dns.get_buffer())
        s_dns = Gtk.ScrolledWindow(); s_dns.set_child(self.txt_current_dns); grid_client.attach(s_dns, 1, row, 1, 1); row += 1
        
        grid_client.attach(Gtk.Label(label=t("widgets/control_panel.py:2571:44"), xalign=0), 0, row, 1, 1)
        self.entry_new_dns = Gtk.Entry(); self.entry_new_dns.set_text("1.1.1.1 8.8.8.8"); self.entry_new_dns.set_hexpand(True)
        grid_client.attach(self.entry_new_dns, 1, row, 1, 1); row += 1
        
        btn_box_client = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        btn_apply = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_apply.set_tooltip_text(t("widgets/control_panel.py:2576:38"))
        btn_apply.connect("clicked", self._apply_dns)
        btn_restore = Gtk.Button(icon_name="document-revert-symbolic")
        btn_restore.set_tooltip_text(t("widgets/control_panel.py:2578:40"))
        btn_restore.connect("clicked", self._restore_dns_dhcp)
        btn_box_client.append(btn_apply); btn_box_client.append(btn_restore)
        grid_client.attach(btn_box_client, 1, row, 1, 1)
        
        box.append(grid_client)
        box.append(Gtk.Separator(margin_top=10, margin_bottom=10))

        # --- Section 3: Formulaire de Configuration Dnsmasq ---
        box.append(Gtk.Label(label=t("widgets/control_panel.py:2587:36"), xalign=0, css_classes=["heading"]))
        
        form_grid = Gtk.Grid()
        form_grid.set_column_spacing(10)
        form_grid.set_row_spacing(10)
        r = 0

        # Champ 1: Serveurs DNS Amont
        form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2595:42"), xalign=0), 0, r, 1, 1)
        self.entry_upstream_dns = Gtk.Entry()
        self.entry_upstream_dns.set_placeholder_text("8.8.8.8, 1.1.1.1")
        self.entry_upstream_dns.set_tooltip_text(t("widgets/control_panel.py:2598:50"))
        self.entry_upstream_dns.set_hexpand(True)
        form_grid.attach(self.entry_upstream_dns, 1, r, 1, 1)
        r += 1

        # Champ 2: Adresses Statiques Locales
        form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2604:42"), xalign=0), 0, r, 1, 1)
        self.entry_local_addr = Gtk.Entry()
        self.entry_local_addr.set_placeholder_text(t("widgets/control_panel.py:2606:52"))
        self.entry_local_addr.set_tooltip_text(t("widgets/control_panel.py:2607:48"))
        self.entry_local_addr.set_hexpand(True)
        form_grid.attach(self.entry_local_addr, 1, r, 1, 1)
        r += 1

        # Champ 3: Blocage de Domaines
        form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2613:42"), xalign=0), 0, r, 1, 1)
        self.entry_blocked = Gtk.Entry()
        self.entry_blocked.set_placeholder_text(t("widgets/control_panel.py:2615:49"))
        self.entry_blocked.set_tooltip_text(t("widgets/control_panel.py:2616:45"))
        self.entry_blocked.set_hexpand(True)
        form_grid.attach(self.entry_blocked, 1, r, 1, 1)
        r += 1

        # Champ 4: Interface
        form_grid.attach(Gtk.Label(label=t("widgets/control_panel.py:2622:42"), xalign=0), 0, r, 1, 1)
        self.entry_interface = Gtk.Entry()
        self.entry_interface.set_text(t("widgets/control_panel.py:2624:39"))
        self.entry_interface.set_hexpand(True)
        form_grid.attach(self.entry_interface, 1, r, 1, 1)
        r += 1

        box.append(form_grid)

        # Bouton Sauvegarde Configuration
        btn_save_config = Gtk.Button( css_classes=["suggested-action"], halign=Gtk.Align.END, margin_top=10, icon_name="document-save-symbolic")
        btn_save_config.set_tooltip_text(t("widgets/control_panel.py:2632:44"))
        btn_save_config.connect("clicked", self._save_dnsmasq_from_form)
        box.append(btn_save_config)

        # Chargement initial des données
        GLib.idle_add(self._read_current_dns)
        GLib.idle_add(self._check_dnsmasq_status)
        
        return box

    # ═══════════════════════════════════════════════════════════════════════
    #  ÉDITEUR /etc/hosts (champs éditables, sauvegarde via sudo tee)
    # ═══════════════════════════════════════════════════════════════════════

    def _build_hosts_page(self):
        """Construit l'onglet d'édition de /etc/hosts : une ligne de formulaire
        éditable par entrée (IP + nom(s) d'hôte + commentaire optionnel),
        ajout/suppression de lignes, application avec sauvegarde automatique
        de l'ancien fichier (même pattern que _apply_dns / resolv.conf)."""
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 16)

        box.append(Gtk.Label(label=t("widgets/control_panel/system_dns_hosts.py:155:36"), xalign=0, css_classes=["heading"]))
        box.append(Gtk.Label(
            label=t("widgets/control_panel/system_dns_hosts.py:157:19"),
            xalign=0, css_classes=["dim-label"], wrap=True,
        ))

        # Zone des lignes éditables
        self._hosts_rows = []  # liste de dicts {box, entry_ip, entry_names, entry_comment}
        self.hosts_rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        rows_scroll = Gtk.ScrolledWindow()
        rows_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        rows_scroll.set_min_content_height(300)
        rows_scroll.set_vexpand(True)
        rows_scroll.set_child(self.hosts_rows_box)
        box.append(rows_scroll)

        # Barre d'actions sur les lignes
        rows_actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_add_row = Gtk.Button( icon_name="list-add-symbolic")
        btn_add_row.set_tooltip_text(t("widgets/control_panel/system_dns_hosts.py:174:38"))
        btn_add_row.connect("clicked", lambda *_: self._hosts_add_row())
        btn_reload = Gtk.Button( icon_name="view-refresh-symbolic")
        btn_reload.set_tooltip_text(t("widgets/control_panel/system_dns_hosts.py:177:37"))
        btn_reload.connect("clicked", lambda *_: self._read_current_hosts())
        rows_actions.append(btn_add_row)
        rows_actions.append(btn_reload)
        box.append(rows_actions)

        box.append(Gtk.Separator(margin_top=6, margin_bottom=6))

        # Aperçu en lecture seule du fichier tel qu'il sera écrit
        box.append(Gtk.Label(label=t("widgets/control_panel/system_dns_hosts.py:186:36"), xalign=0, css_classes=["heading"]))
        self.txt_hosts_preview = GtkSource.View()
        self.txt_hosts_preview.set_editable(False)
        self.txt_hosts_preview.set_monospace(True)
        self.txt_hosts_preview.set_show_line_numbers(True)
        apply_dark_source_scheme(self.txt_hosts_preview.get_buffer())
        preview_scroll = Gtk.ScrolledWindow()
        preview_scroll.set_min_content_height(140)
        preview_scroll.set_child(self.txt_hosts_preview)
        box.append(preview_scroll)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10, halign=Gtk.Align.END, margin_top=10)
        btn_preview = Gtk.Button( icon_name="view-reveal-symbolic")
        btn_preview.set_tooltip_text(t("widgets/control_panel/system_dns_hosts.py:199:38"))
        btn_preview.connect("clicked", lambda *_: self._refresh_hosts_preview())
        btn_apply_hosts = Gtk.Button( icon_name="document-save-symbolic", css_classes=["suggested-action"])
        btn_apply_hosts.set_tooltip_text(t("widgets/control_panel/system_dns_hosts.py:202:42"))
        btn_apply_hosts.connect("clicked", self._apply_hosts_from_form)
        btn_box.append(btn_preview)
        btn_box.append(btn_apply_hosts)
        box.append(btn_box)

        GLib.idle_add(self._read_current_hosts)

        return box

    def _hosts_add_row(self, ip="", names="", comment=""):
        """Ajoute une ligne de formulaire éditable (IP / noms / commentaire)
        avec un bouton de suppression, sur le même principe que les lignes
        ajout/suppression de l'éditeur binaire (npy/npz/pickle)."""
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)

        entry_ip = Gtk.Entry()
        entry_ip.set_placeholder_text("127.0.0.1")
        entry_ip.set_text(ip)
        entry_ip.set_width_chars(16)
        entry_ip.connect("changed", lambda *_: self._refresh_hosts_preview())

        entry_names = Gtk.Entry()
        entry_names.set_placeholder_text(t("widgets/control_panel/system_dns_hosts.py:225:42"))
        entry_names.set_text(names)
        entry_names.set_hexpand(True)
        entry_names.connect("changed", lambda *_: self._refresh_hosts_preview())

        entry_comment = Gtk.Entry()
        entry_comment.set_placeholder_text(t("widgets/control_panel/system_dns_hosts.py:231:44"))
        entry_comment.set_text(comment)
        entry_comment.set_width_chars(18)
        entry_comment.connect("changed", lambda *_: self._refresh_hosts_preview())

        btn_delete = Gtk.Button( icon_name="user-trash-symbolic")
        btn_delete.add_css_class("ctrl-btn-stop")
        btn_delete.set_tooltip_text(t("widgets/control_panel/system_dns_hosts.py:238:37"))

        row.append(entry_ip)
        row.append(entry_names)
        row.append(entry_comment)
        row.append(btn_delete)

        entry_dict = {
            "box": row, "entry_ip": entry_ip,
            "entry_names": entry_names, "entry_comment": entry_comment,
        }
        btn_delete.connect("clicked", lambda *_, d=entry_dict: self._hosts_remove_row(d))

        self._hosts_rows.append(entry_dict)
        self.hosts_rows_box.append(row)
        self._refresh_hosts_preview()
        return entry_dict

    def _hosts_remove_row(self, entry_dict):
        if entry_dict in self._hosts_rows:
            self._hosts_rows.remove(entry_dict)
        self.hosts_rows_box.remove(entry_dict["box"])
        self._refresh_hosts_preview()

    def _read_current_hosts(self, *_):
        """Lit /etc/hosts et reconstruit le formulaire (une ligne par entrée
        IP + noms ; les lignes de commentaire pur ou vides sont ignorées
        dans le formulaire mais restent visibles via le rechargement du
        fichier réel — l'aperçu, lui, ne montre que ce que le formulaire
        générera)."""
        # Vide le formulaire actuel
        for entry_dict in list(self._hosts_rows):
            self.hosts_rows_box.remove(entry_dict["box"])
        self._hosts_rows = []

        try:
            content = Path("/etc/hosts").read_text(encoding="utf-8")
        except Exception as e:
            self.terminal._log(tf("widgets/control_panel/system_dns_hosts.py:r:278:31", e))
            content = ""

        for raw_line in content.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            comment = ""
            if "#" in line:
                line, _, comment = line.partition("#")
                line = line.strip()
                comment = comment.strip()
            parts = line.split()
            if len(parts) < 2:
                continue
            ip, names = parts[0], " ".join(parts[1:])
            self._hosts_add_row(ip=ip, names=names, comment=comment)

        if not self._hosts_rows:
            # Fichier vide/illisible : au moins une ligne de départ pratique
            self._hosts_add_row(ip="127.0.0.1", names="localhost")

        self._refresh_hosts_preview()

    def _build_hosts_content(self) -> str:
        """Construit le contenu texte de /etc/hosts à partir des lignes du
        formulaire (ignore les lignes dont l'IP ou les noms sont vides)."""
        lines = ["# Généré par Serena", ""]
        for entry_dict in self._hosts_rows:
            ip = entry_dict["entry_ip"].get_text().strip()
            names = entry_dict["entry_names"].get_text().strip()
            comment = entry_dict["entry_comment"].get_text().strip()
            if not ip or not names:
                continue
            line = f"{ip}\t{names}"
            if comment:
                line += f"  # {comment}"
            lines.append(line)
        return "\n".join(lines) + "\n"

    def _refresh_hosts_preview(self, *_):
        try:
            self.txt_hosts_preview.get_buffer().set_text(self._build_hosts_content())
        except Exception:
            signaler_erreur()

    def _apply_hosts_from_form(self, *_):
        """Écrit /etc/hosts avec sauvegarde automatique de l'ancien fichier,
        via sudo tee (même pattern que _apply_dns / resolv.conf)."""
        content = self._build_hosts_content()
        if content.strip() in ("# Généré par Gykhamine Studio", "# Généré par Serena"):
            return self.show_toast(t("widgets/control_panel/system_dns_hosts.py:327:36"))

        self.terminal._log("💾 Application de /etc/hosts...")

        def _thread():
            try:
                backup = self._sudo_run(
                    ["sudo", "cp", "/etc/hosts", f"/etc/hosts.bak.{int(time.time())}"],
                    capture_output=True, text=True,
                )
                if backup.returncode != 0:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_dns_hosts.py:r:340:61", backup.stderr)))
                proc = self._sudo_run(
                    ["sudo", "tee", "/etc/hosts"], input=content, text=True, capture_output=True,
                )
                if proc.returncode == 0:
                    self._sudo_run(["sudo", "chmod", "644", "/etc/hosts"], capture_output=True, text=True)
                    GLib.idle_add(lambda: self.terminal._log(t("widgets/control_panel/system_dns_hosts.py:r:346:61")))
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_dns_hosts.py:345:59")))
                else:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_dns_hosts.py:r:349:61", proc.stderr)))
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_dns_hosts.py:348:59")))
            except Exception as e:
                GLib.idle_add(lambda: self.terminal._log(f"❌ Exception : {e}"))

        threading.Thread(target=_thread, daemon=True).start()

    # ─── 2. CONFIGURATION DNS COMPLÈTE (VERSION CONSOLIDÉE) ──────────────────────────────────────────
    def _control_dnsmasq(self, action):
        """Gère le démarrage/arrêt/redémarrage avec sudo"""
        self.terminal._log(f"▶ Service Dnsmasq : {action}...")
        def _thread():
            try:
                proc = self._priv(["systemctl", action, "dnsmasq"])
                if proc.returncode == 0:
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_dns_hosts.py:363:60", action)))
                    GLib.idle_add(self._check_dnsmasq_status)
                else:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_dns_hosts.py:r:367:61", proc.stderr)))
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_dns_hosts.py:367:60", action)))
            except Exception as e:
                GLib.idle_add(lambda: self.terminal._log(f"❌ Exception: {e}"))
        threading.Thread(target=_thread, daemon=True).start()

    def _check_dnsmasq_status(self):
        """Vérifie l'état du service pour l'affichage (systemctl hors thread GTK)"""
        def _work():
            return subprocess.run(["systemctl", "is-active", "dnsmasq"], capture_output=True, text=True, timeout=5).stdout.strip()
        def _ui(status):
            if status == "active":
                self.lbl_dnsmasq_status.set_text(t("widgets/control_panel.py:2665:50"))
                self.lbl_dnsmasq_status.remove_css_class("dim-label"); self._set_dot("dnsmasq", True)
            else:
                self.lbl_dnsmasq_status.set_text(t("widgets/control_panel.py:2668:50"))
                self.lbl_dnsmasq_status.add_css_class("dim-label"); self._set_dot("dnsmasq", False)
        run_async(_work, on_done=_ui, on_error=lambda e: global_log(tf("widgets/control_panel/system_dns_hosts.py:log:384:68", type(e).__name__, e)))


    def _save_dnsmasq_from_form(self, *_):
        """Génère le fichier de configuration Dnsmasq à partir des champs du formulaire"""
        upstream = self.entry_upstream_dns.get_text().strip()
        local_addr = self.entry_local_addr.get_text().strip()
        blocked = self.entry_blocked.get_text().strip()
        interface = self.entry_interface.get_text().strip()

        config_lines = [
            "# Configuration générée automatiquement par Serena",
            f"# Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            ""
        ]
        if interface:
            for iface in interface.split(','):
                config_lines.append(f"interface={iface.strip()}")
            config_lines.append("bind-interfaces")
        if upstream:
            for s in re.split(r'[,\s]+', upstream):
                if s.strip(): config_lines.append(f"server={s.strip()}")
        if local_addr:
            for entry in re.split(r'\n+', local_addr):
                if '->' in entry:
                    parts = entry.split('->')
                    if len(parts) == 2:
                        config_lines.append(f"address=/{parts[0].strip()}/{parts[1].strip()}")
        if blocked:
            for d in re.split(r'[,\s]+', blocked):
                if d.strip():
                    # A → 0.0.0.0 ET AAAA → :: : sans la seconde ligne, un client IPv6 contournerait le blocage.
                    config_lines.append(f"address=/{d.strip()}/0.0.0.0")
                    config_lines.append(f"address=/{d.strip()}/::")

        final_content = "\n".join(config_lines) + "\n"
        target_file = "/etc/dnsmasq.d/local.conf"
        self.terminal._log(tf("widgets/control_panel/system_dns_hosts.py:r:421:27", target_file))

        def _thread():
            try:
                proc = self._sudo_run(["sudo", "tee", target_file], input=final_content, text=True, capture_output=True)
                if proc.returncode == 0:
                    GLib.idle_add(lambda: self.terminal._log(t("widgets/control_panel/system_dns_hosts.py:r:427:61")))
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_dns_hosts.py:423:59")))
                else:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_dns_hosts.py:r:430:61", proc.stderr)))
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_dns_hosts.py:426:59")))
            except Exception as e:
                GLib.idle_add(lambda: self.terminal._log(f"❌ Exception : {e}"))
        threading.Thread(target=_thread, daemon=True).start()

    def _apply_dns(self, *_):
        """Applique les nouveaux serveurs DNS dans /etc/resolv.conf avec sauvegarde"""
        new_dns = self.entry_new_dns.get_text().strip()
        if not new_dns:
            return self.show_toast(t("widgets/control_panel/system_dns_hosts.py:435:36"))

        dns_list = re.split(r'[,\s]+', new_dns)
        nameservers = "\n".join([f"nameserver {ip.strip()}" for ip in dns_list if ip.strip()])

        script = f"""
# Sauvegarde automatique de l'ancien fichier
sudo cp /etc/resolv.conf /etc/resolv.conf.bak.$(date +%s)
# Écriture sécurisée via sudo tee
echo '# Généré par Serena' | sudo tee /etc/resolv.conf > /dev/null
echo '{nameservers}' | sudo tee -a /etc/resolv.conf > /dev/null
chmod 644 /etc/resolv.conf
"""
        self._run_system_script(script, "Application DNS Manuelle")

    def _restore_dns_dhcp(self, *_):
        """Restaure la config DNS via DHCP"""
        script = "sudo rm -f /etc/resolv.conf && sudo systemctl restart NetworkManager"
        self._run_system_script(script, "Restauration DNS DHCP")

    def _read_current_dns(self):
        """Lit le resolv.conf actuel"""
        try:
            with open("/etc/resolv.conf", "r", encoding="utf-8") as f:
                self.txt_current_dns.get_buffer().set_text(f.read())
        except Exception as e:
            self.txt_current_dns.get_buffer().set_text(tf("widgets/control_panel.py:2845:57", e))

    # --- Méthodes de Gestion des Permissions et Services ---

    def _test_dns_connectivity(self, *_):
        self.terminal._log(t("widgets/control_panel/system_dns_hosts.py:r:471:27"))
        def thread():
            domains = ["google.com", "github.com", "torproject.org"]
            for domain in domains:
                try:
                    r = subprocess.run(["nslookup", domain], capture_output=True, text=True, timeout=5)
                    status = "✅ OK" if r.returncode == 0 else t("widgets/control_panel/system_dns_hosts.py:v:477:64")
                    GLib.idle_add(lambda s=status, d=domain: self.terminal._log(f"{s} {d}"))
                except Exception as e:
                    GLib.idle_add(lambda e=e, d=domain: self.terminal._log(f"❌ {d}: {e}"))
        threading.Thread(target=thread, daemon=True).start()
