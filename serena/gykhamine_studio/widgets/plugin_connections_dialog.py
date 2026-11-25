"""Moniteur des connexions à l'API plugins (plugin_api_server.py) : liste les
identifiants (IP) qui s'y sont connectés depuis le démarrage, avec pour
chacun un bouton Bannir (session, RAM uniquement) et un bouton Bloquer
définitivement (persisté en config, survit au redémarrage)."""
from ..i18n import t, tf
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
import time

from ..config import set_margins, enable_window_controls


class PluginConnectionsMonitorDialog(Gtk.Dialog):
    def __init__(self, parent, server, show_toast=None):
        super().__init__(title=t("widgets/plugin_connections_dialog.py:15:32"), transient_for=parent)
        self._server = server
        self._show_toast = show_toast or (lambda *_: None)
        self.add_css_class("rounded-dialog")
        self.set_default_size(560, 420)
        enable_window_controls(self, t("widgets/plugin_connections_dialog.py:r:21:37"))

        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(content, 16)
        self.get_content_area().append(content)

        content.append(Gtk.Label(
            label=t("widgets/plugin_connections_dialog.py:27:19"),
            xalign=0, wrap=True, css_classes=["dim-label"]))

        self._list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True); scroll.set_child(self._list_box)
        content.append(scroll)

        btn_refresh = Gtk.Button( icon_name="view-refresh-symbolic")
        btn_refresh.set_tooltip_text(t("widgets/plugin_connections_dialog.py:35:38"))
        btn_refresh.connect("clicked", lambda *_: self._refresh())
        content.append(btn_refresh)

        self._refresh()
        self.present()

    def _refresh(self):
        while (child := self._list_box.get_first_child()):
            self._list_box.remove(child)
        blocked = set(self._server.app.config.get("plugin_api_blocked_ips", []))
        conns = self._server.connections()
        if not conns:
            self._list_box.append(Gtk.Label(label=t("widgets/plugin_connections_dialog.py:48:51"), xalign=0, css_classes=["dim-label"]))
            return
        for c in conns:
            self._list_box.append(self._build_row(c, c["ip"] in blocked))

    def _build_row(self, c: dict, is_blocked: bool) -> Gtk.Box:
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        row.add_css_class("block-card")
        set_margins(row, 8)

        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        ip_label = tf("widgets/plugin_connections_dialog.py:r:60:19", c['ip']) if is_blocked else c["ip"]
        lbl_ip = Gtk.Label(label=ip_label, xalign=0, css_classes=["heading"]); lbl_ip.set_hexpand(True)
        head.append(lbl_ip)
        row.append(head)

        detail = (tf("widgets/plugin_connections_dialog.py:v:65:18", c['count'], c.get('last_route', '?'), int(time.time() - c['last_seen'])))
        row.append(Gtk.Label(label=detail, xalign=0, wrap=True, css_classes=["dim-label"]))

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        actions.set_margin_top(4)
        btn_ban = Gtk.Button( icon_name="action-unavailable-symbolic")
        btn_ban.add_css_class("ctrl-btn-warn")
        btn_ban.set_tooltip_text(t("widgets/plugin_connections_dialog.py:72:34"))
        btn_ban.connect("clicked", lambda *_ , ip=c["ip"]: self._on_ban(ip))
        actions.append(btn_ban)

        btn_block = Gtk.Button( icon_name="process-stop-symbolic")
        btn_block.add_css_class("destructive-action")
        btn_block.set_sensitive(not is_blocked)
        btn_block.set_tooltip_text(t("widgets/plugin_connections_dialog.py:79:36"))
        btn_block.connect("clicked", lambda *_ , ip=c["ip"]: self._on_block(ip))
        actions.append(btn_block)

        row.append(actions)
        return row

    def _on_ban(self, ip: str):
        self._server.ban_session(ip)
        self._show_toast(tf("widgets/plugin_connections_dialog.py:89:27", ip))
        self._refresh()

    def _on_block(self, ip: str):
        self._server.block_permanently(ip)
        self._show_toast(tf("widgets/plugin_connections_dialog.py:94:27", ip))
        self._refresh()
