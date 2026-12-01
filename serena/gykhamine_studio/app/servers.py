"""servers — API plugins et canal de mise à jour projet.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
from ..i18n import t, tf, t_const
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ..config import set_margins, global_log, enable_window_controls
from ..database import save_config
from ..widgets.plugin_connections_dialog import PluginConnectionsMonitorDialog
from ..widgets.tor_hidden_service_dialog import list_configured_onion_services
from ..plugin_api_server import TOKEN_HEADER, API_PREFIX, TOR_SERVICE_SLUG, API_MODES
from ..async_utils import run_async
from ..net_dualstack import http_url


class ServersMixin:
    """Méthodes de GykhamineStudioApp : API plugins et canal de mise à jour projet."""

    _PLUGIN_API_MODE_TOAST = {
        "local":   "🔒 API plugins : local uniquement (127.0.0.1)",
        "network": "🌐 API plugins : exposée sur le réseau local (HTTPS)",
        "onion":   "🧅 API plugins : service .onion indépendant en cours de configuration…",
    }

    def _save_server_config(self):
        """Persiste self.config (base de données centrale) — utilisé par les
        deux canaux serveur (API plugins ET canal de mise à jour de projet),
        chacun avec ses propres clés."""
        try:
            from ..database import save_config
            save_config(self.config)
        except Exception as exc:
            global_log(tf("app/servers.py:log:33:23", exc))

    def _toggle_plugin_api_enabled(self, switch, state, *_a):
        """Switch de la PluginActivityBar (bord droit) : active/désactive
        entièrement le serveur API plugins (indépendamment du mode
        d'exposition, qui reste tel quel en config pour la prochaine
        activation)."""
        self.config["plugin_api_enabled"] = bool(state)
        self._save_server_config()
        if state:
            if self.plugin_api_server:
                self.plugin_api_server.start(mode=self.config.get("plugin_api_mode", "local"))
            self._show_toast(t("app/servers.py:44:30"))
        else:
            if self.plugin_api_server:
                self.plugin_api_server.stop()
            self._show_toast(t("app/servers.py:48:30"))
        switch.set_state(bool(state))
        if getattr(self, "activity_bar_right", None) is not None:
            self.activity_bar_right.refresh_api_state()
        return True

    def _apply_plugin_api_mode(self, mode: str):
        """Change le type d'exposition (modale de configuration) et relance
        le serveur avec le nouveau mode — uniquement s'il est actuellement
        activé ; sinon le choix est juste persisté pour la prochaine
        activation."""
        if mode not in API_MODES:
            mode = "local"
        self.config["plugin_api_mode"] = mode
        self._save_server_config()
        if self.config.get("plugin_api_enabled", False) and self.plugin_api_server:
            self.plugin_api_server.restart(mode=mode)
        self._show_toast(t_const(self._PLUGIN_API_MODE_TOAST.get(mode, mode), "app/servers.py"))
        if getattr(self, "activity_bar_right", None) is not None:
            self.activity_bar_right.refresh_api_state()

    def _open_plugin_connections_monitor(self, *_a):
        """Bouton 👁️ de la modale « Configurer l'API plugins » : liste les
        identifiants (IP) connectés à l'API depuis le démarrage, avec
        bannissement de session ou blocage définitif par identifiant."""
        if not self.plugin_api_server:
            self._show_toast(t("app/servers.py:74:30"))
            return
        PluginConnectionsMonitorDialog(self.win, self.plugin_api_server, self._show_toast)

    def _regenerate_plugin_api_token(self, *_a):
        """Depuis la modale « Configurer l'API plugins » (PluginActivityBar) :
        régénère le jeton d'authentification de l'API plugins à la demande,
        indépendamment du mode d'exposition courant."""
        if not self.plugin_api_server:
            return
        token = self.plugin_api_server.regenerate_token()
        global_log(tf("app/servers.py:log:86:19", token))
        self._show_toast(t("app/servers.py:86:26"))
        try:
            self.win.get_clipboard().set(token)
        except Exception:
            signaler_erreur()

    def _plugin_api_onion_url(self) -> str:
        """Cherche, parmi les services .onion déjà configurés (torrc), celui
        de l'API plugins (slug TOR_SERVICE_SLUG = "plugin_api") et renvoie
        son URL complète (schème déjà résolu par list_configured_onion_services
        selon le HiddenServicePort réellement configuré — http si 80, https
        si 443) + API_PREFIX. Chaîne vide si pas encore généré."""
        try:
            for svc in list_configured_onion_services():
                if svc.get("name") == TOR_SERVICE_SLUG:
                    return f"{svc['url']}{API_PREFIX}"
        except Exception:
            signaler_erreur()
        return ""

    def _show_plugin_api_token_qr(self, *_a):
        """Depuis la modale « Configurer l'API plugins » (PluginActivityBar) :
        affiche le jeton actuel ET les liens d'accès à l'API plugins sous
        forme de QR codes — jeton (toujours), réseau local (mode 🌐, HTTPS —
        certificat Gunicorn réutilisé, voir plugin_api_server.PluginAPIServer.start)
        et .onion (mode 🧅, http/https selon le HiddenServicePort réellement
        configuré côté torrc). Réutilise TEL QUEL `_generate_qr_code` (déjà
        utilisé par le dialogue IP / QR Code / WiFi ci-dessus), aucune
        seconde implémentation de génération QR."""
        token = self.config.get("plugin_api_token", "")
        if not token:
            self._show_toast(t("app/servers.py:g:118:29"))
            return

        srv = self.plugin_api_server
        mode = srv.mode if srv else self.config.get("plugin_api_mode", "local")
        port = srv.port if srv else self.config.get("plugin_api_port", 47421)

        dialog = Gtk.Dialog(title=t("app/servers.py:125:35"), transient_for=self.win)
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(720, 520)
        enable_window_controls(dialog, "QR Code — API plugins")

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        set_margins(content, 20)
        dialog.get_content_area().append(content)

        content.append(Gtk.Label(
            label=t("app/servers.py:135:19"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        qr_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
        qr_row.set_halign(Gtk.Align.CENTER)
        content.append(qr_row)

        def _qr_panel(title_label: str) -> tuple[Gtk.Frame, Gtk.Picture, Gtk.Label]:
            frame = Gtk.Frame()
            frame.set_label(title_label)
            frame.set_label_align(0.5)
            qr_row.append(frame)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
            set_margins(box, 12)
            frame.set_child(box)
            picture = Gtk.Picture()
            picture.set_size_request(-1, -1)
            box.append(picture)
            caption = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER,
                                 css_classes=["dim-label"])
            caption.set_max_width_chars(24)
            box.append(caption)
            return frame, picture, caption

        # ── QR 1 : Jeton (toujours disponible) ────────────────────────
        _f_token, pic_token, cap_token = _qr_panel("🔑 Jeton")
        qr_path = self._generate_qr_code(token, fill="#6bcfff")
        if qr_path:
            pic_token.set_filename(qr_path)
        cap_token.set_text(tf("app/servers.py:165:29", TOKEN_HEADER))

        # ── QR 2 : Réseau local (mode 🌐, HTTPS — reflète le schème
        # réellement utilisé par le serveur, jamais deviné) ───────────
        _f_net, pic_net, cap_net = _qr_panel(t("app/servers.py:r:168:45"))
        if mode == "network":
            # self._get_local_ip() appelle `hostname -I` (subprocess,
            # timeout 3s) — lancé en arrière-plan (async_utils.run_async)
            # pour ne jamais geler l'ouverture de ce dialogue.
            cap_net.set_text(t("app/servers.py:173:30"))

            def _work_net_ip():
                return self._get_local_ip()

            def _on_net_ip_done(ip):
                if ip:
                    net_url = http_url(ip, port, API_PREFIX, "https")
                    qr_path_net = self._generate_qr_code(net_url, fill="#2ecc71")
                    if qr_path_net:
                        pic_net.set_filename(qr_path_net)
                    cap_net.set_text(tf("app/servers.py:185:39", net_url))
                else:
                    cap_net.set_text(t("app/servers.py:186:38"))

            def _on_net_ip_error(exc):
                cap_net.set_text(tf("app/servers.py:190:35", exc))

            run_async(_work_net_ip, on_done=_on_net_ip_done, on_error=_on_net_ip_error)
        else:
            cap_net.set_text(t("app/servers.py:194:29"))

        # ── QR 3 : .onion (mode 🧅 — schème déterminé par le vrai
        # HiddenServicePort configuré, jamais supposé http par défaut) ─
        _f_onion, pic_onion, cap_onion = _qr_panel("🧅 .onion")
        if mode == "onion":
            onion_url = self._plugin_api_onion_url()
            if onion_url:
                scheme_label = "HTTPS" if onion_url.startswith("https://") else "HTTP"
                qr_path_onion = self._generate_qr_code(onion_url, fill="#9b59b6")
                if qr_path_onion:
                    pic_onion.set_filename(qr_path_onion)
                cap_onion.set_text(tf("app/servers.py:207:37", onion_url, scheme_label))
            else:
                cap_onion.set_text(t("app/servers.py:209:35"))
        else:
            cap_onion.set_text(t("app/servers.py:212:31"))

        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        row.set_margin_top(8)
        token_entry = Gtk.Entry(text=token, editable=False, hexpand=True)
        row.append(token_entry)
        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("app/servers.py:219:35"))
        btn_copy.connect("clicked", lambda *_b: self.win.get_clipboard().set(token))
        row.append(btn_copy)
        content.append(row)

        dialog.present()

    _PLUGIN_API_MODE_LABELS = {
        "local":   ("🔒", "Local uniquement", "Accessible seulement depuis cette machine (127.0.0.1). Aucun jeton requis."),
        "network": ("🌐", "Réseau local (LAN)", "Exposé en HTTPS sur le réseau local — nécessite un certificat SSL Gunicorn déjà généré. Jeton requis."),
        "onion":   ("🧅", "Service .onion (Tor)", "Service caché Tor indépendant, accessible depuis l'extérieur du réseau local. Jeton requis."),
    }

    def _open_plugin_api_config_dialog(self, *_a):
        """Bouton ⚙️ de la PluginActivityBar (bord droit) : modale de
        configuration de l'API plugins — type d'exposition (local / réseau
        local / .onion) et gestion du jeton (copier / régénérer / QR code).
        Ne démarre ni n'arrête jamais le serveur elle-même : ça reste le
        rôle exclusif du toggle (_toggle_plugin_api_enabled) — cette modale
        ne fait que changer *comment* il est exposé une fois déjà activé,
        et persiste toujours en config (base de données centrale, voir
        database.save_config) que le serveur tourne ou non."""
        cur_mode = self.config.get("plugin_api_mode", "local")
        enabled = self.config.get("plugin_api_enabled", False)

        dialog = Gtk.Dialog(title=t("app/servers.py:244:35"), transient_for=self.win)
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(520, 420)
        enable_window_controls(dialog, t("app/servers.py:244:35"))

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        set_margins(content, 20)
        dialog.get_content_area().append(content)

        if not enabled:
            content.append(Gtk.Label(
                label=t("app/servers.py:256:22"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        content.append(Gtk.Label(
            label=t("app/servers.py:261:19"), xalign=0, css_classes=["heading"]))

        mode_group_lead = None
        mode_buttons: dict[str, Gtk.CheckButton] = {}
        for mode in API_MODES:
            icon, label, desc = self._PLUGIN_API_MODE_LABELS[mode]
            label = t_const(label, "app/servers.py")
            desc = t_const(desc, "app/servers.py")
            row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            radio = Gtk.CheckButton(label=f"{icon} {label}")
            if mode_group_lead is None:
                mode_group_lead = radio
            else:
                radio.set_group(mode_group_lead)
            radio.set_active(mode == cur_mode)
            mode_buttons[mode] = radio
            row.append(radio)
            desc_lbl = Gtk.Label(label=desc, xalign=0, wrap=True, css_classes=["dim-label"])
            desc_lbl.set_margin_start(28)
            row.append(desc_lbl)
            content.append(row)

        content.append(Gtk.Separator())
        content.append(Gtk.Label(
            label=t("app/servers.py:283:19"),
            xalign=0, css_classes=["heading"]))
        content.append(Gtk.Label(
            label=t("app/servers.py:286:19"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        token_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        content.append(token_row)
        token_entry = Gtk.Entry(text=self.config.get("plugin_api_token", ""),
                                 editable=False, hexpand=True)
        token_row.append(token_entry)

        def _refresh_token_entry():
            token_entry.set_text(self.config.get("plugin_api_token", ""))

        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("app/servers.py:299:35"))
        btn_copy.connect("clicked", lambda *_b: self.win.get_clipboard().set(
            self.config.get("plugin_api_token", "")))
        token_row.append(btn_copy)

        btn_qr = Gtk.Button( icon_name="phone-symbolic")
        btn_qr.set_tooltip_text(t("app/servers.py:305:33"))
        btn_qr.connect("clicked", lambda *_b: self._show_plugin_api_token_qr())
        token_row.append(btn_qr)

        btn_regen = Gtk.Button( icon_name="dialog-password-symbolic")
        btn_regen.add_css_class("destructive-action")
        btn_regen.set_tooltip_text(
            t("app/servers.py:313:12"))
        btn_regen.connect("clicked", lambda *_b: (
            self._regenerate_plugin_api_token(), _refresh_token_entry()))
        content.append(btn_regen)

        content.append(Gtk.Separator())
        btn_monitor = Gtk.Button( icon_name="view-reveal-symbolic")
        btn_monitor.set_tooltip_text(
            t("app/servers.py:322:12"))
        btn_monitor.connect("clicked", lambda *_b: self._open_plugin_connections_monitor())
        content.append(btn_monitor)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.END)
        btn_box.set_margin_top(8)
        content.append(btn_box)

        btn_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_close.set_tooltip_text(t("app/servers.py:332:36"))
        btn_close.connect("clicked", lambda *_b: dialog.close())
        btn_box.append(btn_close)

        def _on_apply(*_b):
            chosen = next((m for m, r in mode_buttons.items() if r.get_active()), cur_mode)
            self._apply_plugin_api_mode(chosen)
            dialog.close()

        btn_apply = Gtk.Button(icon_name="emblem-ok-symbolic")
        btn_apply.set_tooltip_text(t("app/servers.py:342:36"))
        btn_apply.add_css_class("suggested-action")
        btn_apply.connect("clicked", _on_apply)
        btn_box.append(btn_apply)

        dialog.present()

    # ── Canal de mise à jour de projet (project_update_server.py) ──────────
    # Serveur INDÉPENDANT de l'API plugins ci-dessus : toggle, mode
    # d'exposition et jeton séparés. Même patron d'implémentation (voir les
    # méthodes _*_plugin_api_* ci-dessus) appliqué à ce second canal.

    _PROJECT_UPDATE_MODE_TOAST = {
        "local":   "🔒 Canal de mise à jour projet : local uniquement (127.0.0.1)",
        "network": "🌐 Canal de mise à jour projet : exposé sur le réseau local (HTTPS)",
        "onion":   "🧅 Canal de mise à jour projet : service .onion indépendant en cours de configuration…",
    }

    def _toggle_project_update_enabled(self, switch, state, *_a):
        """Switch dédié de la PluginActivityBar (bord droit) : active/
        désactive entièrement le canal de mise à jour de projet —
        totalement indépendant du toggle de l'API plugins."""
        self.config["project_update_enabled"] = bool(state)
        self._save_server_config()
        if state:
            if self.project_update_server:
                self.project_update_server.start(mode=self.config.get("project_update_mode", "local"))
            self._show_toast(t("app/servers.py:369:30"))
        else:
            if self.project_update_server:
                self.project_update_server.stop()
            self._show_toast(t("app/servers.py:373:30"))
        switch.set_state(bool(state))
        if getattr(self, "activity_bar_right", None) is not None:
            self.activity_bar_right.refresh_update_state()
        return True

    def _apply_project_update_mode(self, mode: str):
        if mode not in API_MODES:
            mode = "local"
        self.config["project_update_mode"] = mode
        self._save_server_config()
        if self.config.get("project_update_enabled", False) and self.project_update_server:
            self.project_update_server.restart(mode=mode)
        self._show_toast(t_const(self._PROJECT_UPDATE_MODE_TOAST.get(mode, mode), "app/servers.py"))
        if getattr(self, "activity_bar_right", None) is not None:
            self.activity_bar_right.refresh_update_state()

    def _regenerate_project_update_token(self, *_a):
        """Depuis la modale « Configurer le canal de mise à jour de
        projet » : régénère son jeton (X-GY-Update-Token), indépendant de
        celui de l'API plugins."""
        if not self.project_update_server:
            return
        token = self.project_update_server.regenerate_token()
        global_log(tf("app/servers.py:log:392:19", token))
        self._show_toast(t("app/servers.py:398:26"))
        try:
            self.win.get_clipboard().set(token)
        except Exception:
            signaler_erreur()

    def _open_project_update_config_dialog(self, *_a):
        """Bouton 🛰️ de la PluginActivityBar (bord droit) : modale de
        configuration du canal de mise à jour de projet — type d'exposition
        (local / réseau local / .onion) et gestion de son propre jeton.
        Ne démarre/arrête jamais le serveur elle-même (rôle exclusif du
        toggle _toggle_project_update_enabled) ; persiste toujours en
        config (base de données centrale, save_config)."""
        cur_mode = self.config.get("project_update_mode", "local")
        enabled = self.config.get("project_update_enabled", False)

        dialog = Gtk.Dialog(title=t("app/servers.py:414:35"), transient_for=self.win)
        dialog.add_css_class("rounded-dialog")
        dialog.set_default_size(560, 460)
        enable_window_controls(dialog, t("app/servers.py:r:410:39"))

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        set_margins(content, 20)
        dialog.get_content_area().append(content)

        content.append(Gtk.Label(
            label=t("app/servers.py:425:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        if not enabled:
            content.append(Gtk.Label(
                label=t("app/servers.py:433:22"),
                xalign=0, wrap=True, css_classes=["dim-label"]))

        content.append(Gtk.Label(
            label=t("app/servers.py:438:19"), xalign=0, css_classes=["heading"]))

        mode_group_lead = None
        mode_buttons: dict[str, Gtk.CheckButton] = {}
        for mode in API_MODES:
            icon, label, desc = self._PLUGIN_API_MODE_LABELS[mode]
            label = t_const(label, "app/servers.py")
            desc = t_const(desc, "app/servers.py")
            row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
            radio = Gtk.CheckButton(label=f"{icon} {label}")
            if mode_group_lead is None:
                mode_group_lead = radio
            else:
                radio.set_group(mode_group_lead)
            radio.set_active(mode == cur_mode)
            mode_buttons[mode] = radio
            row.append(radio)
            desc_lbl = Gtk.Label(label=desc, xalign=0, wrap=True, css_classes=["dim-label"])
            desc_lbl.set_margin_start(28)
            row.append(desc_lbl)
            content.append(row)

        content.append(Gtk.Separator())
        content.append(Gtk.Label(
            label=t("app/servers.py:460:19"),
            xalign=0, css_classes=["heading"]))
        content.append(Gtk.Label(
            label=t("app/servers.py:464:18"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        token_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        content.append(token_row)
        token_entry = Gtk.Entry(text=self.config.get("project_update_token", ""),
                                 editable=False, hexpand=True)
        token_row.append(token_entry)

        def _refresh_token_entry():
            token_entry.set_text(self.config.get("project_update_token", ""))

        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("app/servers.py:477:35"))
        btn_copy.connect("clicked", lambda *_b: self.win.get_clipboard().set(
            self.config.get("project_update_token", "")))
        token_row.append(btn_copy)

        btn_regen = Gtk.Button( icon_name="dialog-password-symbolic")
        btn_regen.add_css_class("destructive-action")
        btn_regen.set_tooltip_text(
            t("app/servers.py:486:12"))
        btn_regen.connect("clicked", lambda *_b: (
            self._regenerate_project_update_token(), _refresh_token_entry()))
        content.append(btn_regen)

        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_box.set_halign(Gtk.Align.END)
        btn_box.set_margin_top(8)
        content.append(btn_box)

        btn_close = Gtk.Button(icon_name="window-close-symbolic")
        btn_close.set_tooltip_text(t("app/servers.py:497:36"))
        btn_close.connect("clicked", lambda *_b: dialog.close())
        btn_box.append(btn_close)

        def _on_apply(*_b):
            chosen = next((m for m, r in mode_buttons.items() if r.get_active()), cur_mode)
            self._apply_project_update_mode(chosen)
            dialog.close()

        btn_apply = Gtk.Button(icon_name="emblem-ok-symbolic")
        btn_apply.set_tooltip_text(t("app/servers.py:507:36"))
        btn_apply.add_css_class("suggested-action")
        btn_apply.connect("clicked", _on_apply)
        btn_box.append(btn_apply)

        dialog.present()
