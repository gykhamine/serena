"""network — IP / QR codes / WiFi.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
import os, subprocess, threading, socket, tempfile, re, time
from ..ui_icons import tab_label_box
from pathlib import Path
from ..i18n import t, tf
import gi
from ..net_dualstack import url_host
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio, Gdk
from ..ui_icons import set_icon_label
from ..config import set_margins, global_log, enable_window_controls, work_subdir
from ..database import save_config, get_autoconnect_wifi_network, touch_wifi_network_connected
from ..widgets.wifi_connect_dialog import connect_to_network
from ..widgets.tor_hidden_service_dialog import list_configured_onion_services
from ..async_utils import run_async, StaleGuard


class NetworkMixin:
    """Méthodes de GykhamineStudioApp : IP / QR codes / WiFi."""

    # ── IP / QR CODE / WIFI DIALOG ──────────────────────────────────
    def _show_ip_qr_dialog(self, *_):
        """Affiche la liste des IPs détectées via `hostname -I`,
        le QR code HTTPS, et le QR code WiFi. Serveur en réseau fermé :
        pas d'IP publique, tout vient de hostname -I.
        """
        dialog = Gtk.Dialog(title=t("app.py:629:35"), transient_for=self.win)
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(760, 760)
        # Bouton fermer + Échap : gérés de façon centralisée dans
        # enable_window_controls() (config.py) pour TOUTES les fenêtres de
        # l'app (le bouton natif de la barre de titre devenait
        # inatteignable une fois la fenêtre passée en plein écran).
        enable_window_controls(dialog, "IP / QR Code / WiFi")

        # Notebook 3 onglets : IP/URL | QR Codes | WiFi
        # Remplace le ScrolledWindow global : chaque onglet prend toute la hauteur,
        # éliminant la scrollbar verticale et libérant la charge visuelle.
        _notebook = Gtk.Notebook()
        _notebook.set_vexpand(True)
        _notebook.set_tab_pos(Gtk.PositionType.TOP)
        dialog.get_content_area().append(_notebook)

        # Onglet 1 : IP / URL
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        set_margins(content, 16)
        _scroll_ip = Gtk.ScrolledWindow()
        _scroll_ip.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        _scroll_ip.set_vexpand(True)
        _scroll_ip.set_child(content)
        _notebook.append_page(_scroll_ip, tab_label_box("network-wired-symbolic", "IP / URL"))

        # Onglet 2 : QR Codes
        content_qr = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        set_margins(content_qr, 16)
        _scroll_qr = Gtk.ScrolledWindow()
        _scroll_qr.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        _scroll_qr.set_vexpand(True)
        _scroll_qr.set_child(content_qr)
        _notebook.append_page(_scroll_qr, tab_label_box("camera-photo-symbolic", "QR Codes"))

        # Onglet 3 : WiFi
        content_wifi = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        set_margins(content_wifi, 16)
        _scroll_wifi = Gtk.ScrolledWindow()
        _scroll_wifi.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        _scroll_wifi.set_vexpand(True)
        _scroll_wifi.set_child(content_wifi)
        _notebook.append_page(_scroll_wifi, tab_label_box("network-wireless-symbolic", "WiFi"))

        # ── IPs via `hostname -I` (réseau fermé : pas d'IP publique) ──
        # Valeur de secours instantanée : la vraie détection (subprocess
        # `hostname -I`, potentiellement lente/absente selon l'environnement)
        # est lancée en arrière-plan juste après la construction du dialogue
        # (voir l'appel à _refresh_ips(silent=True) avant dialog.present()
        # ci-dessous) pour ne jamais retarder l'affichage de cette fenêtre.
        local_ips = ["127.0.0.1"]

        # ── SÉLECTEUR D'IP ──────────────────────────────────────────
        # Dropdown listant TOUTES les IPs renvoyées par hostname -I + option
        # "Personnalisé…" pour saisir manuellement (utile si l'utilisateur veut
        # mettre une IP statique, un hostname DNS, etc.)
        ip_selector_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ip_selector_box.append(Gtk.Label(label=t("app.py:663:48"), xalign=0, css_classes=["toolbar-label"]))

        ip_combo = Gtk.ComboBoxText()
        for ip in local_ips:
            ip_combo.append_text(ip)
        # Option "Personnalisé…" en queue
        ip_combo.append_text(t("app/network.py:g:91:29"))
        ip_combo.set_active(0)
        ip_combo.set_hexpand(True)
        ip_combo.set_tooltip_text(
            t("app/network.py:g:95:12")
            + "\n".join(f"  • {ip}" for ip in local_ips)
        )
        ip_selector_box.append(ip_combo)

        # Entry éditable pour la personnalisation (initialement caché)
        ip_custom_entry = Gtk.Entry()
        ip_custom_entry.set_placeholder_text(t("app.py:680:46"))
        ip_custom_entry.set_hexpand(True)
        ip_custom_entry.set_visible(False)
        ip_selector_box.append(ip_custom_entry)

        btn_refresh_ips = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_ips.set_tooltip_text(t("app.py:686:42"))
        btn_refresh_ips.add_css_class("flat")
        ip_selector_box.append(btn_refresh_ips)

        content.append(ip_selector_box)

        # Variable d'état : IP actuellement sélectionnée (par défaut la 1ère de hostname -I)
        # Restaurer les valeurs persistées depuis la config
        _cfg = self.config or {}
        state = {"selected_ip": local_ips[0]}

        def _on_ip_combo_changed(*_):
            idx = ip_combo.get_active()
            if idx < 0:
                return
            if idx < len(local_ips):
                # IP détectée par hostname -I
                ip_custom_entry.set_visible(False)
                state["selected_ip"] = local_ips[idx]
            else:
                # "Personnalisé…"
                ip_custom_entry.set_visible(True)
                state["selected_ip"] = ip_custom_entry.get_text().strip() or "127.0.0.1"
                ip_custom_entry.grab_focus()
            _on_url_changed()

        def _on_custom_ip_changed(*_):
            if ip_combo.get_active() == len(local_ips):
                state["selected_ip"] = ip_custom_entry.get_text().strip() or "127.0.0.1"
                _on_url_changed()

        ip_combo.connect("changed", _on_ip_combo_changed)
        ip_custom_entry.connect("changed", _on_custom_ip_changed)

        # Jeton de fraîcheur : si le dialogue est fermé (ou une nouvelle
        # détection relancée) avant qu'un appel à `hostname -I` en vol
        # n'ait fini, son résultat obsolète est ignoré plutôt que
        # d'écraser un état plus récent — même patron que
        # widgets/file_panel.py (async_utils.StaleGuard).
        ip_refresh_guard = StaleGuard()

        def _refresh_ips(*_, silent=False):
            """Détection des IPs locales (subprocess `hostname -I`) —
            lancée en arrière-plan (async_utils.run_async) pour ne jamais
            geler l'interface, que ce soit à l'ouverture du dialogue
            (silent=True, voir plus bas) ou au clic sur 🔄."""
            nonlocal local_ips, ip_refresh_guard
            ip_refresh_guard.invalidate()
            guard = StaleGuard()
            ip_refresh_guard = guard
            if not silent:
                btn_refresh_ips.set_sensitive(False)

            def _work():
                return self._get_local_ips()

            def _on_done(new_ips):
                btn_refresh_ips.set_sensitive(True)
                if guard.stale:
                    return
                nonlocal local_ips
                if not new_ips:
                    if not silent:
                        self._show_toast(t("app/network.py:171:42"))
                    return
                local_ips = new_ips
                # Reconstruire le dropdown
                ip_combo.remove_all()
                for ip in local_ips:
                    ip_combo.append_text(ip)
                ip_combo.append_text(t("app/network.py:g:178:37"))
                ip_combo.set_active(0)
                ip_custom_entry.set_visible(False)
                state["selected_ip"] = local_ips[0]
                if not silent:
                    self._show_toast(tf("app/network.py:183:39", len(local_ips)))
                _on_url_changed()

            def _on_error(exc):
                btn_refresh_ips.set_sensitive(True)
                if guard.stale:
                    return
                self._show_toast(tf("app/network.py:190:35", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_refresh_ips.connect("clicked", _refresh_ips)

        # ── PORT + SCHÈME ────────────────────────────────────────────
        scheme_port_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        scheme_port_box.append(Gtk.Label(label=t("app.py:742:48"), xalign=0, css_classes=["toolbar-label"]))
        scheme_combo = Gtk.ComboBoxText()
        scheme_combo.append_text("https://")
        scheme_combo.append_text("http://")
        # Restaurer schème sauvegardé
        _saved_scheme = _cfg.get("qr_last_scheme", "https://")
        scheme_combo.set_active(0 if _saved_scheme == "https://" else 1)
        scheme_combo.set_hexpand(False)
        scheme_port_box.append(scheme_combo)
        scheme_port_box.append(Gtk.Label(label=t("app.py:751:48"), xalign=0, css_classes=["toolbar-label"]))
        port_entry = Gtk.Entry()
        port_entry.set_text(_cfg.get("qr_last_port", "443"))
        port_entry.set_hexpand(True)
        port_entry.set_tooltip_text(t("app.py:755:37"))
        scheme_port_box.append(port_entry)
        content.append(scheme_port_box)

        # ── URL ──────────────────────────────────────────────────────
        url_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        url_box.set_margin_top(4)
        url_box.append(Gtk.Label(label=t("app.py:762:40"), xalign=0, css_classes=["toolbar-label"]))
        url_label = Gtk.Label(label=tf("app.py:769:38", state['selected_ip']))
        url_label.set_selectable(True)
        url_label.set_hexpand(True)
        url_label.set_xalign(0)
        url_label.add_css_class("mono")
        url_box.append(url_label)
        btn_copy_url = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy_url.set_tooltip_text(t("app.py:770:39"))
        btn_copy_url.add_css_class("flat")
        url_box.append(btn_copy_url)
        content.append(url_box)

        # ── BOUTON OUVRIR DANS LE NAVIGATEUR ─────────────────────────


        # ── QR CODES (onglet dédié) ──────────────────────────────────
        qr_section_title = Gtk.Label(label=t("app.py:785:44"))
        qr_section_title.add_css_class("panel-title")
        qr_section_title.set_xalign(0)
        content_qr.append(qr_section_title)

        qr_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        qr_row.set_halign(Gtk.Align.CENTER)
        content_qr.append(qr_row)

        # QR Code 1: URL HTTPS
        qr_url_frame = Gtk.Frame()
        qr_url_frame.set_label(t("app.py:796:32"))
        qr_url_frame.set_label_align(0.5)
        qr_row.append(qr_url_frame)

        qr_url_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        qr_url_box.set_margin_start(12)
        qr_url_box.set_margin_end(12)
        qr_url_box.set_margin_top(12)
        qr_url_box.set_margin_bottom(12)
        qr_url_frame.set_child(qr_url_box)

        qr_url_image = Gtk.Picture()
        qr_url_image.set_size_request(-1, -1)
        qr_url_box.append(qr_url_image)

        qr_url_caption = Gtk.Label(label=t("app.py:811:42"))
        qr_url_caption.add_css_class("dim-label")
        qr_url_box.append(qr_url_caption)

        btn_export_url = Gtk.Button(icon_name="list-add-symbolic")
        btn_export_url.add_css_class("flat")
        btn_export_url.set_tooltip_text(t("app.py:817:41"))
        qr_url_box.append(btn_export_url)

        # QR Code 2: WiFi
        qr_wifi_frame = Gtk.Frame()
        qr_wifi_frame.set_label(t("app.py:822:33"))
        qr_wifi_frame.set_label_align(0.5)
        qr_row.append(qr_wifi_frame)

        qr_wifi_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        qr_wifi_box.set_margin_start(12)
        qr_wifi_box.set_margin_end(12)
        qr_wifi_box.set_margin_top(12)
        qr_wifi_box.set_margin_bottom(12)
        qr_wifi_frame.set_child(qr_wifi_box)

        qr_wifi_image = Gtk.Picture()
        qr_wifi_image.set_size_request(-1, -1)
        qr_wifi_box.append(qr_wifi_image)

        qr_wifi_caption = Gtk.Label(label=t("app.py:837:43"))
        qr_wifi_caption.add_css_class("dim-label")
        qr_wifi_box.append(qr_wifi_caption)

        # QR Code 3: Onion (.onion)
        qr_onion_frame = Gtk.Frame()
        qr_onion_frame.set_label(t("app/network.py:293:34"))
        qr_onion_frame.set_label_align(0.5)
        qr_row.append(qr_onion_frame)

        qr_onion_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        qr_onion_box.set_margin_start(12)
        qr_onion_box.set_margin_end(12)
        qr_onion_box.set_margin_top(12)
        qr_onion_box.set_margin_bottom(12)
        qr_onion_frame.set_child(qr_onion_box)

        qr_onion_image = Gtk.Picture()
        qr_onion_image.set_size_request(-1, -1)
        qr_onion_box.append(qr_onion_image)

        onion_combo = Gtk.ComboBoxText()
        onion_combo.set_hexpand(True)
        qr_onion_box.append(onion_combo)

        qr_onion_caption = Gtk.Label(label=t("app/network.py:312:44"), wrap=True, justify=Gtk.Justification.CENTER)
        qr_onion_caption.add_css_class("dim-label")
        qr_onion_box.append(qr_onion_caption)

        onion_row_btns = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_refresh_onion = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_onion.add_css_class("flat")
        btn_refresh_onion.set_tooltip_text(t("app/network.py:319:44"))
        onion_row_btns.append(btn_refresh_onion)
        btn_export_onion = Gtk.Button(icon_name="list-add-symbolic")
        btn_export_onion.set_tooltip_text(t("app.py:815:43"))
        btn_export_onion.add_css_class("flat")
        btn_export_onion.set_hexpand(True)
        onion_row_btns.append(btn_export_onion)
        qr_onion_box.append(onion_row_btns)

        # ── CHAMPS WIFI (onglet dédié) ────────────────────────────────
        wifi_fields = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        wifi_fields.set_margin_top(8)
        content_wifi.append(wifi_fields)

        wifi_detect_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        wifi_detect_row.append(Gtk.Label(label=t("app.py:847:48"), xalign=0, css_classes=["toolbar-label"]))
        ssid_entry = Gtk.Entry()
        ssid_entry.set_placeholder_text(t("app.py:849:41"))
        ssid_entry.set_hexpand(True)
        wifi_detect_row.append(ssid_entry)
        btn_detect_wifi = Gtk.Button(icon_name="view-more-symbolic")
        btn_detect_wifi.set_tooltip_text(t("app.py:853:42"))
        wifi_detect_row.append(btn_detect_wifi)
        wifi_fields.append(wifi_detect_row)

        wifi_pass_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        wifi_pass_row.append(Gtk.Label(label=t("app.py:858:46"), xalign=0, css_classes=["toolbar-label"]))
        pass_entry = Gtk.Entry()
        pass_entry.set_placeholder_text(t("app.py:860:41"))
        pass_entry.set_hexpand(True)
        wifi_pass_row.append(pass_entry)
        wifi_fields.append(wifi_pass_row)

        wifi_type_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        wifi_type_row.append(Gtk.Label(label=t("app.py:866:46"), xalign=0, css_classes=["toolbar-label"]))
        wifi_type_combo = Gtk.ComboBoxText()
        wifi_type_combo.append_text("WPA/WPA2")
        wifi_type_combo.append_text("WEP")
        wifi_type_combo.append_text(t("app/network.py:g:357:36"))
        wifi_type_combo.set_active(0)
        wifi_type_combo.set_hexpand(True)
        wifi_type_row.append(wifi_type_combo)
        wifi_fields.append(wifi_type_row)

        # Restaurer les valeurs WiFi sauvegardées
        ssid_entry.set_text(_cfg.get("qr_last_wifi_ssid", ""))
        pass_entry.set_text(_cfg.get("qr_last_wifi_password", ""))
        wifi_type_combo.set_active(int(_cfg.get("qr_last_wifi_security", 0)))

        # ── LOGIQUE DE MISE À JOUR ───────────────────────────────────
        def _compute_url() -> str:
            scheme = scheme_combo.get_active_text() or "https://"
            port = port_entry.get_text().strip() or "443"
            ip = url_host(state["selected_ip"] or "127.0.0.1")  # IPv6 entre crochets
            # Masquer le port par défaut (80 pour http, 443 pour https)
            if (scheme == "https://" and port == "443") or (scheme == "http://" and port == "80"):
                return f"{scheme}{ip}/"
            return f"{scheme}{ip}:{port}/"

        def _update_url_display():
            u = _compute_url()
            url_label.set_text(u)
            return u

        def _update_qr_url():
            url = _compute_url()
            qr_path = self._generate_qr_code(url, fill="#6bcfff")
            if qr_path:
                state["last_qr_url_path"] = qr_path
                GLib.idle_add(qr_url_image.set_filename, qr_path)

        def _build_wifi_payload() -> str:
            ssid = ssid_entry.get_text().strip()
            pwd = pass_entry.get_text()
            sec_idx = wifi_type_combo.get_active()
            sec_map = {0: "WPA", 1: "WEP", 2: "nopass"}
            sec = sec_map.get(sec_idx, "WPA")
            if not ssid:
                return ""
            # Échapper les caractères spéciaux du SSID/mot de passe selon spec WIFI:
            # \, ;, ,, :, ", ' → \X
            def _esc(s: str) -> str:
                out = []
                for ch in s:
                    if ch in "\\;,:\"'":
                        out.append("\\" + ch)
                    else:
                        out.append(ch)
                return "".join(out)
            if sec == "nopass":
                return f"WIFI:T:nopass;S:{_esc(ssid)};;"
            return f"WIFI:T:{sec};S:{_esc(ssid)};P:{_esc(pwd)};H:false;;"

        def _update_qr_wifi():
            payload = _build_wifi_payload()
            if not payload:
                # QR code d'aide si pas de SSID
                qr_path = self._generate_qr_code(
                    t("app/network.py:r:417:20"),
                    fill="#f39c12"
                )
                if qr_path:
                    state["last_qr_wifi_path"] = qr_path
                    GLib.idle_add(qr_wifi_image.set_filename, qr_path)
                return
            qr_path = self._generate_qr_code(payload, fill="#2ecc71")
            if qr_path:
                state["last_qr_wifi_path"] = qr_path
                GLib.idle_add(qr_wifi_image.set_filename, qr_path)

        # ── QR ONION (.onion) ────────────────────────────────────────
        state["onion_services"] = []

        def _update_qr_onion():
            services = state.get("onion_services") or []
            active_id = onion_combo.get_active_id()
            svc = next((s for s in services if s["address"] == active_id), None)
            if svc is None:
                qr_path = self._generate_qr_code(
                    t("app/network.py:r:438:20"),
                    fill="#f39c12"
                )
            else:
                qr_path = self._generate_qr_code(svc["url"], fill="#9b59b6")
            if qr_path:
                state["last_qr_onion_path"] = qr_path
                GLib.idle_add(qr_onion_image.set_filename, qr_path)

        def _on_onion_combo_changed(*_):
            threading.Thread(target=_update_qr_onion, daemon=True).start()

        onion_combo.connect("changed", _on_onion_combo_changed)

        def _refresh_onion_services(*_a):
            def thread():
                services = list_configured_onion_services()
                def _apply():
                    state["onion_services"] = services
                    previous = onion_combo.get_active_id()
                    onion_combo.remove_all()
                    if not services:
                        onion_combo.append("", t("app/network.py:v:460:47"))
                        onion_combo.set_active(0)
                        onion_combo.set_sensitive(False)
                    else:
                        onion_combo.set_sensitive(True)
                        for s in services:
                            onion_combo.append(s["address"], f"🧅 {s['name']}")
                        keep = previous if previous in [s["address"] for s in services] else services[0]["address"]
                        onion_combo.set_active_id(keep)
                    threading.Thread(target=_update_qr_onion, daemon=True).start()
                GLib.idle_add(_apply)
            threading.Thread(target=thread, daemon=True).start()

        btn_refresh_onion.connect("clicked", _refresh_onion_services)
        _refresh_onion_services()

        def _save_qr_state(*_):
            """Persiste les paramètres du dialog dans la config SQLite."""
            cfg = self.config or {}
            cfg["qr_last_scheme"] = scheme_combo.get_active_text() or "https://"
            cfg["qr_last_port"] = port_entry.get_text().strip() or "443"
            cfg["qr_last_wifi_ssid"] = ssid_entry.get_text()
            cfg["qr_last_wifi_password"] = pass_entry.get_text()
            cfg["qr_last_wifi_security"] = max(0, wifi_type_combo.get_active())
            self.config = cfg
            threading.Thread(target=save_config, args=(cfg,), daemon=True).start()

        def _on_url_changed(*_):
            _update_url_display()
            threading.Thread(target=_update_qr_url, daemon=True).start()
            _save_qr_state()

        scheme_combo.connect("changed", _on_url_changed)
        port_entry.connect("changed", _on_url_changed)
        btn_copy_url.connect("clicked", lambda *_: self._copy_text(_compute_url()))

        # WiFi events
        def _on_wifi_changed(*_):
            threading.Thread(target=_update_qr_wifi, daemon=True).start()
            _save_qr_state()

        ssid_entry.connect("changed", _on_wifi_changed)
        pass_entry.connect("changed", _on_wifi_changed)
        wifi_type_combo.connect("changed", _on_wifi_changed)

        def _detect_wifi(*_):
            """Détection SSID/sécurité (nmcli puis iwgetid/iwconfig en
            repli, voir _detect_wifi_info) : jusqu'à 3 sous-processus
            chaînés avec un timeout de 3s chacun, donc potentiellement
            plusieurs secondes de blocage — lancé en arrière-plan
            (async_utils.run_async) pour ne jamais geler l'interface le
            temps de la détection. Bouton désactivé pendant l'opération
            pour éviter un double-clic qui relancerait la détection en
            parallèle."""
            btn_detect_wifi.set_sensitive(False)

            def _work():
                return self._detect_wifi_info()

            def _on_done(info):
                btn_detect_wifi.set_sensitive(True)
                if info.get("ssid"):
                    ssid_entry.set_text(info["ssid"])
                    if info.get("security"):
                        sec_map = {"WPA": 0, "WEP": 1, "nopass": 2}
                        sec_idx = sec_map.get(info["security"], 0)
                        wifi_type_combo.set_active(sec_idx)
                    self._show_toast(tf("app/network.py:527:39", info['ssid']))
                    # On ne peut pas récupérer le mot de passe via ces outils → l'utilisateur le saisit
                else:
                    self._show_toast(t("app/network.py:530:38"))

            def _on_error(exc):
                btn_detect_wifi.set_sensitive(True)
                self._show_toast(tf("app/network.py:534:35", exc))

            run_async(_work, on_done=_on_done, on_error=_on_error)

        btn_detect_wifi.connect("clicked", _detect_wifi)

        # ── EXPORT QR CODES (image combinée URL + WiFi + Onion, choix du chemin) ────
        def _export_combined(*_):
            """Fusionne les QR codes disponibles (URL, WiFi, Onion) côte à
            côte via PIL, puis ouvre un FileChooserDialog pour choisir le
            chemin de destination. Le QR Onion n'est inclus que s'il existe
            réellement (au moins un service .onion configuré) — pas de
            colonne placeholder pour lui, contrairement à URL/WiFi qui sont
            toujours présents dans le dialogue."""
            path_url   = state.get("last_qr_url_path")
            path_wifi  = state.get("last_qr_wifi_path")
            path_onion = state.get("last_qr_onion_path") if state.get("onion_services") else None

            if not path_url or not os.path.exists(path_url):
                self._show_toast(t("app/network.py:553:34"))
                return

            try:
                from PIL import Image as PilImage, ImageDraw, ImageFont

                def _open(p):
                    return PilImage.open(p).convert("RGBA") if (p and os.path.exists(p)) else None

                img_url   = _open(path_url)
                img_wifi  = _open(path_wifi)
                img_onion = _open(path_onion)

                if img_wifi is None:
                    # Placeholder sombre si pas de QR WiFi
                    img_wifi = PilImage.new("RGBA", img_url.size, (28, 42, 51, 255))

                columns = [("URL HTTPS", img_url, (107, 207, 255, 255)),
                           ("WiFi", img_wifi, (46, 204, 113, 255))]
                if img_onion is not None:
                    columns.append(("Onion", img_onion, (155, 89, 182, 255)))

                # Redimensionner pour hauteurs égales
                target_h = max(img.height for _, img, _ in columns)
                def _resize_h(im, h):
                    w = int(im.width * h / im.height)
                    return im.resize((w, h), PilImage.LANCZOS)
                columns = [(label, _resize_h(img, target_h), color) for label, img, color in columns]

                padding  = 20
                label_h  = 28
                bg_color = (11, 27, 38, 255)   # #0b1b26
                total_w  = sum(img.width for _, img, _ in columns) + padding * (len(columns) + 1)
                total_h  = target_h + padding * 2 + label_h

                # Forcer paysage
                if total_h > total_w:
                    total_w, total_h = total_h, total_w

                combined = PilImage.new("RGBA", (total_w, total_h), bg_color)
                draw = ImageDraw.Draw(combined)
                try:
                    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
                except Exception:
                    font = ImageFont.load_default()

                x = padding
                y_img = padding + label_h
                for label, img, color in columns:
                    combined.paste(img, (x, y_img), img)
                    draw.text((x, padding + 4), label, fill=color, font=font)
                    x += img.width + padding

                # Convertir en RGB pour export PNG standard
                combined_rgb = combined.convert("RGB")

                # ── FileChooserDialog pour choisir le chemin ──
                fc = Gtk.FileChooserDialog(
                    title=t("app.py:1047:27"),
                    transient_for=dialog,
                    action=Gtk.FileChooserAction.SAVE,
                )
                set_icon_label(fc.add_button(t("app/network.py:g:615:45"), Gtk.ResponseType.CANCEL), "✕", t("app/network.py:g:615:89"), xalign=0.5)
                set_icon_label(fc.add_button(t("app/network.py:g:616:45"), Gtk.ResponseType.ACCEPT), "💾", t("app/network.py:g:616:94"), xalign=0.5)
                fc.set_current_name("qr_codes.png")

                # Dossier initial : <dossier de travail>/captures
                initial_dir = work_subdir("captures", "qr")
                fc.set_current_folder(Gio.File.new_for_path(str(initial_dir)))

                png_filter = Gtk.FileFilter()
                png_filter.set_name(t("app.py:keys:filter_images_png"))
                png_filter.add_pattern("*.png")
                fc.add_filter(png_filter)

                def _on_fc_response(fc_dialog, response):
                    if response == Gtk.ResponseType.ACCEPT:
                        gfile = fc_dialog.get_file()
                        if gfile:
                            dest = Path(gfile.get_path())
                            if dest.suffix.lower() != ".png":
                                dest = dest.with_suffix(".png")
                            try:
                                combined_rgb.save(str(dest), format="PNG")
                                self._show_toast(tf("app/network.py:641:51", dest))
                            except Exception as save_err:
                                self._show_toast(tf("app/network.py:643:51", save_err))
                    fc_dialog.destroy()

                fc.connect("response", _on_fc_response)
                fc.present()

            except Exception as e:
                self._show_toast(tf("app/network.py:650:35", e))

        btn_export_url.connect("clicked", _export_combined)
        btn_export_onion.connect("clicked", _export_combined)

        # ── INITIAL DISPLAY ───────────────────────────────────────────
        # Réseau fermé : aucune IP publique à fetch, on utilise directement
        # le résultat de `hostname -I`.
        _update_url_display()
        _update_qr_url()
        _update_qr_wifi()

        dialog.present()

        # Vraie détection des IPs locales, en arrière-plan (silencieuse :
        # pas de toast pour ce premier appel automatique, contrairement au
        # clic explicite sur 🔄) — voir le commentaire sur `local_ips`
        # au début de cette méthode.
        _refresh_ips(silent=True)

    def _get_local_ips(self) -> list[str]:
        """
        Récupère toutes les IPs locales via `hostname -I`.
        Retourne une liste (peut être vide si la commande échoue).
        """
        try:
            out = subprocess.check_output(["hostname", "-I"], text=True, timeout=3).strip()
            return [ip.strip() for ip in out.split() if ip.strip()]
        except Exception:
            return []

    def _get_local_ip(self) -> str:
        """Compatibilité: renvoie la première IP locale détectée par `hostname -I`."""
        ips = self._get_local_ips()
        if ips:
            return ips[0]
        # Fallback ultime
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"

    def _detect_wifi_info(self) -> dict:
        """
        Tente de détecter le SSID WiFi actif et son type de sécurité.
        Utilise nmcli (NetworkManager) puis iwgetid / iwconfig en fallback.
        Ne récupère PAS le mot de passe (impossible sans root + libnm-devel).
        """
        # 1) nmcli -t -f active,ssid,security
        try:
            out = subprocess.check_output(
                ["nmcli", "-t", "-f", "ACTIVE,SSID,SECURITY", "dev", "wifi"],
                text=True, timeout=3
            )
            for line in out.splitlines():
                parts = line.split(":")
                if len(parts) >= 3 and parts[0].strip().lower() in ("oui", "yes", "true"):
                    ssid = parts[1].strip()
                    sec = parts[2].strip().upper()
                    if not sec or sec == "--":
                        sec = "nopass"
                    elif "WEP" in sec:
                        sec = "WEP"
                    else:
                        sec = "WPA"
                    if ssid:
                        return {"ssid": ssid, "security": sec}
        except Exception:
            signaler_erreur()

        # 2) iwgetid -r
        try:
            ssid = subprocess.check_output(["iwgetid", "-r"], text=True, timeout=3).strip()
            if ssid:
                sec = "WPA"
                # Détection sommaire du type
                try:
                    iw_out = subprocess.check_output(["iwgetid", "-p"], text=True, timeout=3).strip().upper()
                    if "WEP" in iw_out:
                        sec = "WEP"
                    elif "802-1X" in iw_out or "ESS" in iw_out:
                        sec = "WPA"
                except Exception:
                    signaler_erreur()
                return {"ssid": ssid, "security": sec}
        except Exception:
            signaler_erreur()

        # 3) iwconfig (parse ESSID)
        try:
            out = subprocess.check_output(["iwconfig"], text=True, timeout=3, stderr=subprocess.DEVNULL)
            m = re.search(r'ESSID:"([^"]+)"', out)
            if m and m.group(1) and m.group(1) != "off/any":
                return {"ssid": m.group(1), "security": "WPA"}
        except Exception:
            signaler_erreur()

        return {"ssid": "", "security": ""}

    def _generate_qr_code(self, data: str, fill: str = "#6bcfff") -> str:
        """Génère un QR code et retourne le chemin du fichier PNG.
        Les résultats sont mis en cache (data, fill) → chemin PNG pour éviter
        de régénérer le même QR code à chaque frappe clavier.
        """
        cache_key = (data, fill)
        cached = self._qr_cache.get(cache_key)
        if cached and os.path.exists(cached):
            return cached

        try:
            import qrcode
            from PIL import Image as PilImage
            qr = qrcode.QRCode(version=1, box_size=8, border=2)
            qr.add_data(data)
            qr.make(fit=True)
            img = qr.make_image(fill_color=fill, back_color="#000000")
            # make_image renvoie un PilImage wrappé — extraire via .get_image() si nécessaire
            pil_img = img.get_image() if hasattr(img, "get_image") else img
            pil_img = pil_img.convert("RGBA")
            tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
            tmp_name = tmp.name
            tmp.close()
            pil_img.save(tmp_name, format="PNG")
            self._qr_cache[cache_key] = tmp_name
            return tmp_name
        except ImportError:
            # Fallback: cv2 + texte si qrcode n'est pas installé
            try:
                import cv2
                import numpy as np

                def _hex_to_bgr(hex_color: str):
                    hex_color = hex_color.lstrip("#")
                    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
                    return (b, g, r)

                size = 220
                img = np.zeros((size, size, 3), dtype=np.uint8)
                font = cv2.FONT_HERSHEY_SIMPLEX
                scale = 0.4
                thickness = 1
                fill_bgr = _hex_to_bgr(fill)
                # Word-wrap
                lines = []
                words = data.split()
                cur = ""
                for w in words:
                    if len(cur) + len(w) + 1 > 28:
                        lines.append(cur)
                        cur = w
                    else:
                        cur = (cur + " " + w).strip()
                if cur:
                    lines.append(cur)
                line_h = 16
                y = (size - len(lines) * line_h) // 2
                for line in lines:
                    (tw, th), _ = cv2.getTextSize(line, font, scale, thickness)
                    x = (size - tw) // 2
                    cv2.putText(img, line, (x, y + th), font, scale, fill_bgr, thickness, cv2.LINE_AA)
                    y += line_h
                tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
                cv2.imwrite(tmp.name, img)
                self._qr_cache[cache_key] = tmp.name
                return tmp.name
            except Exception:
                return None
        except Exception:
            return None

    def _copy_text(self, text: str):
        Gdk.Display.get_default().get_clipboard().set(text)
        self._show_toast(t("app/network.py:826:26"))

    def _autoconnect_wifi_startup(self):
        """Reconnexion WiFi silencieuse au démarrage : compare les réseaux mémorisés (DB) à ceux réellement visibles, essaie ceux qui
        existent (⭐ d'abord, puis le plus récent) et garde le premier qui donne accès à Internet ; un réseau déjà actif avec Internet reste."""
        try:
            from ..automation import _joignable
            from ..database import get_wifi_networks
            from ..widgets.wifi_connect_dialog import scan_networks, get_active_ssid

            def _internet(essais):
                for _ in range(essais):
                    if _joignable("1.1.1.1:443"):
                        return True
                    time.sleep(2)
                return False
            if get_active_ssid() and _internet(2):
                return
            saved, cand = get_wifi_networks(self.config), []
            for _ in range(4):   # le scan de NetworkManager est asynchrone : on réessaie jusqu'à voir un réseau mémorisé
                vus = {r["ssid"] for r in scan_networks()}
                cand = sorted((n for n in saved if n["ssid"] in vus or n["hidden"]), key=lambda n: (n["ssid"] not in vus, not n["autoconnect"]))
                if cand:
                    break
                time.sleep(2)
            for net in cand:
                ok, msg = connect_to_network(net["ssid"], net["password"] or "", hidden=net["hidden"])
                if ok and _internet(5):
                    touch_wifi_network_connected(self.config, net["ssid"])
                    GLib.idle_add(self._show_toast, tf("app/network.py:r:838:48", net['ssid']))
                    return
                global_log(tf("app/network.py:log:840:27", net['ssid'], msg) if not ok else tf("app/network.py:log:wifi_sans_internet", net['ssid']))
        except Exception as e:
            global_log(tf("app/network.py:log:842:23", type(e).__name__, e))
