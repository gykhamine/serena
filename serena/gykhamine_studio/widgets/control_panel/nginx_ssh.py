"""nginx_ssh — Nginx et SSH.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t
import os, re, subprocess, threading, shutil
import gi
from ...i18n import t
from ...i18n import tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import set_margins, enable_window_controls
from ..responsive import buttons_as_list
from ...terminal_tty import NativeTtyTerminal
from ...database import save_config, is_port_in_use
from . import nginx_shared


class NginxSshMixin:
    """Méthodes de ControlPanel : Nginx et SSH."""

    def _show_nginx_config_dialog(self, *_):
        cfg = self.get_config()
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:5199:35"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t("widgets/control_panel/nginx_ssh.py:r:25:39"))
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(600, 700)
        content = dialog.get_content_area()
        content.set_spacing(10)
        set_margins(content, 16)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        grid = Gtk.Grid()
        grid.set_row_spacing(8)
        grid.set_column_spacing(8)
        row = 0
        lbl_sec1 = Gtk.Label(label=t("widgets/control_panel.py:5213:36"), css_classes=["control-section-title"], xalign=0, margin_bottom=4)
        grid.attach(lbl_sec1, 0, row, 2, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5215:37"), xalign=0), 0, row, 1, 1)
        combo_mode = Gtk.ComboBoxText()
        combo_mode.append_text("Reverse Proxy (Simple)")
        combo_mode.append_text(t("widgets/control_panel/nginx_ssh.py:g:42:31"))
        combo_mode.set_active(0 if cfg.get("nginx_mode") == "reverse_proxy" else 1)
        grid.attach(combo_mode, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5221:37"), xalign=0), 0, row, 1, 1)
        entry_name = Gtk.Entry(); entry_name.set_text(cfg.get("nginx_server_name", "localhost")); grid.attach(entry_name, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5223:37"), xalign=0), 0, row, 1, 1)
        entry_port = Gtk.Entry(); entry_port.set_text(cfg.get("nginx_listen_port", "443")); grid.attach(entry_port, 1, row, 1, 1); row += 1
        row_force = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        row_force.append(Gtk.Label(label=t("widgets/control_panel.py:5226:42"), xalign=0))
        sw_force = Gtk.Switch(); sw_force.set_active(cfg.get("nginx_force_https", True)); row_force.append(sw_force)
        grid.attach(row_force, 0, row, 2, 1); row += 1
        lbl_sec2 = Gtk.Label(label=t("widgets/control_panel.py:5229:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
        grid.attach(lbl_sec2, 0, row, 2, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5231:37"), xalign=0), 0, row, 1, 1)
        entry_upstream = Gtk.Entry(); entry_upstream.set_text(cfg.get("nginx_upstream_servers", "127.0.0.1:8000, 127.0.0.1:8001"))
        entry_upstream.set_tooltip_text(t("widgets/control_panel.py:5233:41"))
        grid.attach(entry_upstream, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5235:37"), xalign=0), 0, row, 1, 1)
        entry_proxy = Gtk.Entry(); entry_proxy.set_text(cfg.get("nginx_proxy_pass", "http://gunicorn")); grid.attach(entry_proxy, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5237:37"), xalign=0), 0, row, 2, 1); row += 1
        txt_redirects = Gtk.TextView(); txt_redirects.set_wrap_mode(Gtk.WrapMode.WORD)
        txt_redirects.get_buffer().set_text(cfg.get("nginx_custom_redirects", ""))
        scroll_redirects = Gtk.ScrolledWindow(); scroll_redirects.set_size_request(-1, 60); scroll_redirects.set_child(txt_redirects)
        grid.attach(scroll_redirects, 0, row, 2, 1); row += 1
        lbl_sec3 = Gtk.Label(label=t("widgets/control_panel.py:5242:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
        grid.attach(lbl_sec3, 0, row, 2, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5244:37"), xalign=0), 0, row, 1, 1)
        entry_s_url = Gtk.Entry(); entry_s_url.set_text(cfg.get("nginx_static_url", "/static/")); grid.attach(entry_s_url, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5246:37"), xalign=0), 0, row, 1, 1)
        entry_s_path = Gtk.Entry(); entry_s_path.set_text(cfg.get("nginx_static_path", "/chemin/vers/ton/projet/static/")); grid.attach(entry_s_path, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5248:37"), xalign=0), 0, row, 1, 1)
        entry_m_url = Gtk.Entry(); entry_m_url.set_text(cfg.get("nginx_media_url", "/media/")); grid.attach(entry_m_url, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5250:37"), xalign=0), 0, row, 1, 1)
        entry_m_path = Gtk.Entry(); entry_m_path.set_text(cfg.get("nginx_media_path", "/chemin/vers/ton/projet/media/")); grid.attach(entry_m_path, 1, row, 1, 1); row += 1
        lbl_sec4 = Gtk.Label(label=t("widgets/control_panel.py:5252:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
        grid.attach(lbl_sec4, 0, row, 2, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5254:37"), xalign=0), 0, row, 1, 1)
        entry_cert = Gtk.Entry(); entry_cert.set_text(cfg.get("nginx_ssl_cert", "/etc/pki/nginx/server.crt")); entry_cert.set_editable(False); entry_cert.add_css_class("dim-label"); grid.attach(entry_cert, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5256:37"), xalign=0), 0, row, 1, 1)
        entry_key = Gtk.Entry(); entry_key.set_text(cfg.get("nginx_ssl_key", "/etc/pki/nginx/private/server.key")); entry_key.set_editable(False); entry_key.add_css_class("dim-label"); grid.attach(entry_key, 1, row, 1, 1); row += 1
        row_sec = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        sw_headers = Gtk.Switch(); sw_headers.set_active(cfg.get("nginx_security_headers", True))
        row_sec.append(Gtk.Label(label=t("widgets/control_panel.py:5260:40"))); row_sec.append(sw_headers)
        sw_buffer = Gtk.Switch(); sw_buffer.set_active(cfg.get("nginx_proxy_buffering", True))
        row_sec.append(Gtk.Label(label=t("widgets/control_panel.py:5262:40"))); row_sec.append(sw_buffer)
        grid.attach(row_sec, 0, row, 2, 1); row += 1
        lbl_sec5 = Gtk.Label(label=t("widgets/control_panel.py:5264:36"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
        grid.attach(lbl_sec5, 0, row, 2, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5266:37"), xalign=0), 0, row, 1, 1)
        entry_max_body = Gtk.Entry(); entry_max_body.set_text(cfg.get("nginx_max_body", "20M")); grid.attach(entry_max_body, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5268:37"), xalign=0), 0, row, 1, 1)
        entry_conn_to = Gtk.Entry(); entry_conn_to.set_text(cfg.get("nginx_connect_timeout", "60s")); grid.attach(entry_conn_to, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5270:37"), xalign=0), 0, row, 1, 1)
        entry_read_to = Gtk.Entry(); entry_read_to.set_text(cfg.get("nginx_read_timeout", "60s")); grid.attach(entry_read_to, 1, row, 1, 1); row += 1
        scroll.set_child(grid)
        content.append(scroll)
        info_lbl = Gtk.Label(label=t("widgets/control_panel.py:5274:36"), css_classes=["dim-label"], margin_top=8, xalign=0)
        content.append(info_lbl)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:5277:39"))
        btn_save = Gtk.Button( css_classes=["suggested-action"], icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/control_panel.py:5278:37"))
        btn_box.append(btn_cancel); btn_box.append(btn_save); content.append(btn_box)
        def on_save(*_):
            mode = "reverse_proxy" if combo_mode.get_active() == 0 else "load_balancer"
            new_cfg = {
                "nginx_mode": mode, "nginx_server_name": entry_name.get_text().strip(), "nginx_listen_port": entry_port.get_text().strip(),
                "nginx_force_https": sw_force.get_active(), "nginx_upstream_servers": entry_upstream.get_text().strip(),
                "nginx_proxy_pass": entry_proxy.get_text().strip(),
                "nginx_custom_redirects": txt_redirects.get_buffer().get_text(txt_redirects.get_buffer().get_start_iter(), txt_redirects.get_buffer().get_end_iter(), True).strip(),
                "nginx_static_url": entry_s_url.get_text().strip(), "nginx_static_path": entry_s_path.get_text().strip(),
                "nginx_media_url": entry_m_url.get_text().strip(), "nginx_media_path": entry_m_path.get_text().strip(),
                "nginx_ssl_cert": entry_cert.get_text().strip(), "nginx_ssl_key": entry_key.get_text().strip(),
                "nginx_security_headers": sw_headers.get_active(), "nginx_proxy_buffering": sw_buffer.get_active(),
                "nginx_max_body": entry_max_body.get_text().strip(), "nginx_connect_timeout": entry_conn_to.get_text().strip(),
                "nginx_read_timeout": entry_read_to.get_text().strip(),
            }
            cfg.update(new_cfg)
            save_config(cfg)
            if self._update_nginx_conf():
                self.show_toast(t("widgets/control_panel/nginx_ssh.py:120:29"))
            else:
                self.show_toast(t("widgets/control_panel/nginx_ssh.py:save:failed_toast"))
            dialog.destroy()
        btn_save.connect("clicked", on_save)
        btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        buttons_as_list(content)
        dialog.present()

    def _update_nginx_conf(self, *_):
        """Délègue au moteur partagé (nginx_shared.py) : même logique de
        rendu/écriture que le pont Tor, un seul pool `upstream` réel pour
        les deux, et validation `nginx -t` avant de considérer l'écriture
        réussie. Retourne True/False pour que le démarrage/redémarrage de
        Nginx (ci-dessous) n'agisse jamais sur une configuration invalide."""
        cfg = self.get_config()
        return nginx_shared.apply_nginx_config(cfg, self.terminal._log)

    def _run_nginx_start(self, *_):
        self.terminal._log(t("widgets/control_panel/nginx_ssh.py:r:142:27"))
        def _thread():
            try:
                if not self._update_nginx_conf():
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nginx_ssh.py:start:aborted"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:start:aborted_toast"))
                    return
                self.terminal._log("▶ sudo systemctl start nginx")
                self._sudo_run(["sudo", "systemctl", "start", "nginx"], check=True)
                GLib.idle_add(self._set_dot, "nginx", True)
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:r:153:47"))
                GLib.idle_add(self.terminal._log, "=== Nginx READY ===")
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self._set_dot, "nginx", False)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nginx_ssh.py:r:157:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:r:158:47"))
            except Exception as e:
                GLib.idle_add(self._set_dot, "nginx", False)
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()

    def _run_nginx_stop(self, *_):
        self.terminal._log(t("widgets/control_panel/nginx_ssh.py:r:164:27"))
        def _thread():
            try:
                r = self._priv(["systemctl", "stop", "nginx"])
                alive = self._pgrep_alive("-x", "nginx")
                GLib.idle_add(self._set_dot, "nginx", alive)
                if alive:
                    GLib.idle_add(self.terminal._log, f"❌ Nginx toujours actif : {(r.stderr or r.stdout or '').strip()[-300:]}")
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:r:173:51"))
                else:
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:r:175:51"))
                    GLib.idle_add(self.terminal._log, "=== Nginx STOPPED ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()

    def _run_nginx_restart(self, *_):
        self.terminal._log(t("widgets/control_panel/nginx_ssh.py:r:181:27"))
        def _thread():
            try:
                if not self._update_nginx_conf():
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nginx_ssh.py:restart:aborted"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:restart:aborted_toast"))
                    return
                _r = self._priv(["systemctl", "restart", "nginx"])
                if _r.returncode != 0: raise RuntimeError((_r.stderr or _r.stdout or t("widgets/control_panel/nginx_ssh.py:restart:failed")).strip()[-300:])
                GLib.idle_add(self._set_dot, "nginx", True)
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:r:192:47"))
                GLib.idle_add(self.terminal._log, "=== Nginx RESTARTED ===")
            except Exception as e:
                GLib.idle_add(self._set_dot, "nginx", False)
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:r:197:47"))
        threading.Thread(target=_thread, daemon=True).start()

    def _show_ssh_config_dialog(self, *_):
        cfg = self.get_config()
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:5442:35"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, "⚙ Configuration SSH")
        dialog.add_css_class("rounded-dialog")
        dialog.set_resizable(False)
        dialog.set_default_size(-1, -1)
        content = dialog.get_content_area()
        content.set_spacing(10)
        set_margins(content, 16)
        grid = Gtk.Grid()
        grid.set_row_spacing(8)
        grid.set_column_spacing(8)
        row = 0
        lbl_srv = Gtk.Label(label=t("widgets/control_panel.py:5453:35"), css_classes=["control-section-title"], xalign=0, margin_bottom=4)
        grid.attach(lbl_srv, 0, row, 2, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5455:37"), xalign=0), 0, row, 1, 1)
        entry_srv_port = Gtk.Entry(); entry_srv_port.set_text(str(cfg.get("ssh_server_port", "22"))); grid.attach(entry_srv_port, 1, row, 1, 1); row += 1
        lbl_cli = Gtk.Label(label=t("widgets/control_panel.py:5457:35"), css_classes=["control-section-title"], xalign=0, margin_top=8, margin_bottom=4)
        grid.attach(lbl_cli, 0, row, 2, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5459:37"), xalign=0), 0, row, 1, 1)
        entry_host = Gtk.Entry(); entry_host.set_text(cfg.get("ssh_client_host", "192.168.1.10")); grid.attach(entry_host, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5461:37"), xalign=0), 0, row, 1, 1)
        entry_port = Gtk.Entry(); entry_port.set_text(str(cfg.get("ssh_client_port", "22"))); grid.attach(entry_port, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5463:37"), xalign=0), 0, row, 1, 1)
        entry_user = Gtk.Entry(); entry_user.set_text(cfg.get("ssh_client_user", "root")); grid.attach(entry_user, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5465:37"), xalign=0), 0, row, 1, 1)
        combo_auth = Gtk.ComboBoxText()
        combo_auth.append_text(t("widgets/control_panel/nginx_ssh.py:g:222:31"))
        combo_auth.append_text(t("widgets/control_panel/nginx_ssh.py:g:223:31"))
        combo_auth.set_active(0 if cfg.get("ssh_client_auth_mode", "key") == "key" else 1)
        grid.attach(combo_auth, 1, row, 1, 1); row += 1
        grid.attach(Gtk.Label(label=t("widgets/control_panel.py:5471:37"), xalign=0), 0, row, 1, 1)
        entry_key = Gtk.Entry(); entry_key.set_text(cfg.get("ssh_client_key", "~/.ssh/id_rsa")); entry_key.set_tooltip_text(t("widgets/control_panel.py:5472:125")); grid.attach(entry_key, 1, row, 1, 1); row += 1
        content.append(grid)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:5475:39"))
        btn_save = Gtk.Button( css_classes=["suggested-action"], icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/control_panel.py:5476:37"))
        btn_box.append(btn_cancel); btn_box.append(btn_save); content.append(btn_box)
        def on_save(*_):
            auth_mode = "key" if combo_auth.get_active() == 0 else "password"
            new_cfg = {
                "ssh_server_port": entry_srv_port.get_text().strip(), "ssh_client_host": entry_host.get_text().strip(),
                "ssh_client_port": entry_port.get_text().strip(), "ssh_client_user": entry_user.get_text().strip(),
                "ssh_client_auth_mode": auth_mode, "ssh_client_key": entry_key.get_text().strip(),
            }
            cfg.update(new_cfg)
            save_config(cfg)
            self.show_toast(t("widgets/control_panel/nginx_ssh.py:314:29"))
            dialog.destroy()
        btn_save.connect("clicked", on_save)
        btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        buttons_as_list(content)
        dialog.present()

    def _run_ssh_server_start(self, *_):
        cfg = self.get_config()
        port = cfg.get("ssh_server_port", "22")
        self.terminal._log(tf("widgets/control_panel/nginx_ssh.py:r:260:27", port))
        def _thread():
            try:
                if not shutil.which("sshd"):
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nginx_ssh.py:r:265:54"))
                    GLib.idle_add(self.show_toast, "❌ sshd manquant")
                    return
                GLib.idle_add(self.terminal._log, "▶ sudo systemctl restart sshd")
                self._sudo_run(["sudo", "systemctl", "restart", "sshd"], check=True)
                if is_port_in_use(int(port)):
                    GLib.idle_add(self._set_dot, "ssh_server", True)
                    GLib.idle_add(self.show_toast, tf("widgets/control_panel/nginx_ssh.py:r:272:51", port))
                    GLib.idle_add(self.terminal._log, f"=== READY : Port {port} ===")
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/nginx_ssh.py:r:275:54"))
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/nginx_ssh.py:r:277:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/nginx_ssh.py:r:278:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        threading.Thread(target=_thread, daemon=True).start()

    def _run_ssh_client_connect(self, *_):
        cfg = self.get_config()
        host = cfg.get("ssh_client_host", "192.168.1.10")
        port = cfg.get("ssh_client_port", "22")
        user = cfg.get("ssh_client_user", "root")
        auth_mode = cfg.get("ssh_client_auth_mode", "key")
        key_path = cfg.get("ssh_client_key", "")
        self.terminal._log(f"🔗 === Connexion SSH vers {user}@{host}:{port} ===")
        cmd_parts = ["ssh"]
        if port != "22": cmd_parts.extend(["-p", str(port)])
        if auth_mode == "key" and key_path:
            expanded_key = os.path.expanduser(key_path)
            cmd_parts.extend(["-i", expanded_key])
            cmd_parts.extend(["-o", "PasswordAuthentication=no"])
        cmd_parts.append(f"{user}@{host}")
        final_cmd = " ".join(cmd_parts)
        self._ssh_term = NativeTtyTerminal(self.get_root(), f"SSH: {user}@{host}", final_cmd)

    def _run_ssh_client_disconnect_dummy(self, *_):
        term = getattr(self, "_ssh_term", None)
        if term is not None:
            try:
                term.close(); self._ssh_term = None  # close-request -> _close_terminal : tue le process ssh
                self.terminal._log(t("widgets/control_panel/nginx_ssh.py:r:305:35")); self.show_toast(t("widgets/control_panel/nginx_ssh.py:r:305:80")); return
            except Exception as exc:
                self.terminal._log(tf("widgets/control_panel/nginx_ssh.py:r:307:35", type(exc).__name__, exc))
        self.terminal._log(t("widgets/control_panel/nginx_ssh.py:r:308:27"))
        self.show_toast(t("widgets/control_panel/nginx_ssh.py:366:25"))
