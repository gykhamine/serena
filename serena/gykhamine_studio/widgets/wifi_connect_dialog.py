"""
Connexion WiFi — Serena
==================================
Système live : NetworkManager perd ses propres profils de connexion à
chaque redémarrage, donc sans ce module il faut ressaisir le SSID et le
mot de passe à chaque fois. Ce dialogue résout ça en gardant les réseaux
WiFi mémorisés directement dans l'unique base de données SQLite de l'app
(celle à la racine, qui elle survit au redémarrage) :

  - scan des réseaux à proximité (nmcli)
  - connexion en un clic, avec enregistrement des identifiants dans la DB
  - liste des réseaux déjà mémorisés, reconnexion en un clic
  - un réseau peut être marqué "reconnexion automatique" : l'app tente de
    s'y reconnecter toute seule à chaque démarrage (voir app.py)

Prérequis système : `nmcli` (NetworkManager, quasi toujours présent sur
les distributions avec réseau graphique).
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..ui_icons import tab_label_box
from ..i18n import t, tf
import os, shutil, subprocess, threading, re, time
from datetime import datetime

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import global_log, set_margins, enable_window_controls
from .. import database


def nmcli_available() -> bool:
    return shutil.which("nmcli") is not None


def _unescape(field: str) -> str:
    return field.replace("\\:", ":")


def _split_terse(line: str) -> list[str]:
    """Découpe une ligne `nmcli -t` en respectant les ':' échappés (\\:)."""
    return [_unescape(p) for p in re.split(r"(?<!\\):", line)]


def ensure_wifi_radio() -> None:
    """Active seule la radio WiFi (bloquée par rfkill ou `nmcli radio wifi off`) : plus d'activation manuelle
    dans le système. Idempotente (rien à faire si déjà activée), jamais d'exception ; attend que la carte soit disponible."""
    env = {**os.environ, "LC_ALL": "C"}   # sortie nmcli non traduite
    try:
        etat = subprocess.run(["nmcli", "radio", "wifi"], capture_output=True, text=True, timeout=4, env=env).stdout.strip()
        if etat == "enabled":
            return
        if shutil.which("rfkill"):
            subprocess.run(["rfkill", "unblock", "wifi"], capture_output=True, timeout=4)
        subprocess.run(["nmcli", "radio", "wifi", "on"], capture_output=True, timeout=6)
        for _ in range(10):   # NetworkManager passe la carte de « unavailable » à « disconnected » avec un court délai
            devs = subprocess.run(["nmcli", "-t", "-f", "TYPE,STATE", "dev"], capture_output=True, text=True, timeout=4, env=env).stdout
            if any(l.startswith("wifi:") and l != "wifi:unavailable" for l in devs.splitlines()):
                return
            time.sleep(0.5)
    except Exception as e:
        global_log(f"ensure_wifi_radio: {type(e).__name__}: {e}")


def get_active_ssid() -> str:
    """SSID actuellement connecté, ou chaîne vide."""
    try:
        out = subprocess.check_output(
            ["nmcli", "-t", "-f", "ACTIVE,SSID", "dev", "wifi"],
            text=True, timeout=4
        )
        for line in out.splitlines():
            parts = _split_terse(line)
            if len(parts) >= 2 and parts[0].strip().lower() in ("oui", "yes", "true"):
                return parts[1].strip()
    except Exception:
        signaler_erreur()
    return ""


def scan_networks() -> list[dict]:
    """Liste les réseaux WiFi visibles : [{"ssid":..., "signal":..., "security":...}]."""
    ensure_wifi_radio()
    try:
        subprocess.run(["nmcli", "dev", "wifi", "rescan"], capture_output=True, timeout=6)
    except Exception:
        signaler_erreur()
    results, seen = [], set()
    try:
        out = subprocess.check_output(
            ["nmcli", "-t", "-f", "SSID,SIGNAL,SECURITY", "dev", "wifi", "list"],
            text=True, timeout=8
        )
        for line in out.splitlines():
            parts = _split_terse(line)
            if len(parts) < 3:
                continue
            ssid = parts[0].strip()
            if not ssid or ssid in seen:
                continue
            seen.add(ssid)
            sec_raw = parts[2].strip().upper()
            security = "nopass" if (not sec_raw or sec_raw == "--") else ("WEP" if "WEP" in sec_raw else "WPA")
            try:
                signal = int(parts[1].strip())
            except Exception:
                signal = 0
            results.append({"ssid": ssid, "signal": signal, "security": security})
    except Exception as e:
        global_log(tf("widgets/wifi_connect_dialog.py:log:91:19", type(e).__name__, e))
    results.sort(key=lambda r: -r["signal"])
    return results


def _bssid_de(ssid: str) -> str:
    """Adresse (BSSID) du point d'accès le plus fort dont le nom est `ssid` ; \"\" si introuvable.
    Comme le système (GNOME), on vise le point d'accès lui-même et non son nom : espaces et caractères spéciaux n'ont plus d'effet."""
    try:
        out = subprocess.check_output(["nmcli", "-t", "-f", "BSSID,SSID,SIGNAL", "dev", "wifi", "list"], text=True, timeout=8)
        aps = [p for p in map(_split_terse, out.splitlines()) if len(p) >= 3 and p[1].strip() == ssid and p[2].strip().isdigit()]
        return max(aps, key=lambda p: int(p[2]))[0] if aps else ""
    except Exception:
        return ""


def _connect_via_profile(ssid: str, password: str) -> tuple[bool, str]:
    """Profil NetworkManager `hidden yes` (nmcli con add + con up) : ne dépend pas du cache de scan, NM sonde le réseau directement.
    Sert aux réseaux cachés ET de secours quand `nmcli dev wifi connect` répond « No network with SSID … found » pour un réseau visible."""
    # Nom de profil déterministe pour pouvoir le réutiliser/mettre à jour.
    con_name = f"gy-hidden-{ssid}"
    try:
        # Supprimer l'ancien profil éventuel pour éviter les conflits.
        subprocess.run(
            ["nmcli", "con", "delete", con_name],
            capture_output=True, timeout=10
        )
        # Créer le profil avec hidden yes.
        add_cmd = [
            "nmcli", "con", "add",
            "type", "wifi",
            "con-name", con_name,
            "ssid", ssid,
            "wifi-sec.key-mgmt", "wpa-psk" if password else "none",
            "802-11-wireless.hidden", "yes",
        ]
        if password:
            add_cmd += ["wifi-sec.psk", password]
        proc_add = subprocess.run(add_cmd, capture_output=True, text=True, timeout=15)
        if proc_add.returncode != 0:
            return False, (proc_add.stderr.strip() or proc_add.stdout.strip() or t("widgets/wifi_connect_dialog.py:v:130:85"))
        # Activer le profil.
        proc_up = subprocess.run(
            ["nmcli", "con", "up", con_name],
            capture_output=True, text=True, timeout=30
        )
        if proc_up.returncode == 0:
            return True, proc_up.stdout.strip() or t("widgets/wifi_connect_dialog.py:r:137:55")
        return False, (proc_up.stderr.strip() or proc_up.stdout.strip() or t("widgets/wifi_connect_dialog.py:v:138:79"))
    except subprocess.TimeoutExpired:
        return False, t("widgets/wifi_connect_dialog.py:r:140:26")
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


_VERROU = threading.Lock()   # une seule activation NetworkManager à la fois : deux demandes simultanées s'annulent (« New connection activation was enqueued »)


def connect_to_network(ssid: str, password: str = "", hidden: bool = False) -> tuple[bool, str]:
    with _VERROU:
        return _connect_to_network(ssid, password, hidden)


def _connect_to_network(ssid: str, password: str = "", hidden: bool = False) -> tuple[bool, str]:
    """Tente une connexion WiFi via nmcli. Retourne (succès, message).

    Pour les réseaux cachés (hidden=True), `nmcli dev wifi connect … hidden yes`
    échoue avec "No network with SSID found" car NetworkManager n'arrive pas à
    trouver le BSSID dans son cache de scan. On passe alors par nmcli con add
    (crée/met à jour un profil de connexion avec hidden=yes) puis nmcli con up
    (active ce profil), ce qui force NM à se connecter sans scan préalable.
    """
    if not ssid:
        return False, "SSID vide"
    ensure_wifi_radio()
    if hidden:
        return _connect_via_profile(ssid, password)

    # Réseau visible : chemin habituel.
    cmd = ["nmcli", "dev", "wifi", "connect", _bssid_de(ssid) or ssid]   # BSSID : le point d'accès lui-même, comme le système
    if password:
        cmd += ["password", password]

    def _essai():
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30)

    def _absent(pr) -> bool:   # nmcli code 10 = « n'existe pas » : réseau absent du cache de scan de NM (même s'il figure dans notre liste)
        return pr.returncode == 10 or "No network with SSID" in (pr.stderr or pr.stdout or "")
    try:
        proc = _essai()
        if proc.returncode != 0 and _absent(proc):
            subprocess.run(["nmcli", "dev", "wifi", "rescan", "ssid", ssid], capture_output=True, timeout=8)   # sonde dirigée, puis 2e essai
            time.sleep(3)
            proc = _essai()
        if proc.returncode != 0 and _absent(proc):
            global_log(f"wifi: '{ssid}' absent du cache de scan, repli sur un profil (hidden yes)")
            return _connect_via_profile(ssid, password)
        if proc.returncode == 0:
            return True, proc.stdout.strip() or t("widgets/wifi_connect_dialog.py:r:151:48")
        return False, (proc.stderr.strip() or proc.stdout.strip() or t("widgets/wifi_connect_dialog.py:v:152:69"))
    except subprocess.TimeoutExpired:
        return False, t("widgets/wifi_connect_dialog.py:r:154:22")
    except Exception as e:
        return False, f"{type(e).__name__}: {e}"


class WifiConnectDialog(Gtk.Window):
    """Fenêtre de connexion WiFi liée à la base de données unique de l'app."""

    def __init__(self, parent=None, get_config=None, show_toast=None, log_callback=None):
        super().__init__()
        self.set_default_size(640, 640)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "📶 Connexion WiFi")

        self.get_config = get_config or (lambda: {})
        self.show_toast = show_toast or (lambda msg: None)
        self.log = log_callback or global_log
        self._selected_scan_ssid = ""
        self._selected_scan_security = "WPA"

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(root, 12)
        self.set_child(root)

        if not nmcli_available():
            root.append(Gtk.Label(
                label=t("widgets/wifi_connect_dialog.py:181:22"),
                wrap=True, xalign=0, css_classes=["dim-label"]))
            return

        # ── Statut courant ──────────────────────────────────────────
        status_row = Gtk.Box(spacing=8)
        self.status_label = Gtk.Label(label="📡 …", xalign=0)
        self.status_label.set_hexpand(True)
        status_row.append(self.status_label)
        btn_refresh_status = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_status.set_tooltip_text(t("widgets/wifi_connect_dialog.py:147:45"))
        btn_refresh_status.connect("clicked", lambda *_: self._refresh_status())
        status_row.append(btn_refresh_status)
        root.append(status_row)
        root.append(Gtk.Separator())

        # ── 3 onglets : réseaux mémorisés / réseaux détectés / connexion ──
        self._notebook = Gtk.Notebook()
        self._notebook.set_vexpand(True)
        root.append(self._notebook)
        saved_page, scan_page, form_page = (Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10) for _ in range(3))
        for page, _wf_icon, title in (
                (saved_page, "starred-symbolic",           t("widgets/wifi_connect_dialog.py:v:203:59")),
                (scan_page,  "network-transmit-symbolic",  t("widgets/wifi_connect_dialog.py:v:204:59")),
                (form_page,  "channel-secure-symbolic",    "Connexion")):
            set_margins(page, 8)
            self._notebook.append_page(page, tab_label_box(_wf_icon, title))

        # ── Réseaux mémorisés (dans la DB) ──────────────────────────
        saved_page.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:154:37"), xalign=0, css_classes=["control-section-title"]))
        saved_scroll = Gtk.ScrolledWindow()
        saved_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        saved_scroll.set_min_content_height(120)
        saved_scroll.set_vexpand(True)
        self.saved_listbox = Gtk.ListBox(css_classes=["boxed-list"])
        self.saved_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        saved_scroll.set_child(self.saved_listbox)
        saved_page.append(saved_scroll)


        # ── Réseaux détectés à proximité ────────────────────────────
        scan_header = Gtk.Box(spacing=8)
        scan_header.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:168:44"), xalign=0, css_classes=["control-section-title"]))
        btn_scan = Gtk.Button(icon_name="media-playback-start-symbolic")
        btn_scan.set_tooltip_text(t("widgets/wifi_connect_dialog.py:169:37"))
        btn_scan.connect("clicked", lambda *_: self._start_scan())
        scan_header.append(btn_scan)
        scan_page.append(scan_header)

        scan_scroll = Gtk.ScrolledWindow()
        scan_scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scan_scroll.set_min_content_height(100)
        scan_scroll.set_vexpand(True)
        self.scan_listbox = Gtk.ListBox(css_classes=["boxed-list"])
        self.scan_listbox.set_selection_mode(Gtk.SelectionMode.NONE)
        scan_scroll.set_child(self.scan_listbox)
        scan_page.append(scan_scroll)


        # ── Formulaire de connexion ─────────────────────────────────
        form_page.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:186:37"), xalign=0, css_classes=["control-section-title"]))

        ssid_row = Gtk.Box(spacing=8)
        ssid_row.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:189:41"), xalign=0, width_chars=10))
        self.ssid_entry = Gtk.Entry(placeholder_text=t("widgets/wifi_connect_dialog.py:190:54"))
        self.ssid_entry.set_hexpand(True)
        ssid_row.append(self.ssid_entry)
        form_page.append(ssid_row)

        pass_row = Gtk.Box(spacing=8)
        pass_row.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:196:41"), xalign=0, width_chars=10))
        self.pass_entry = Gtk.Entry(placeholder_text=t("widgets/wifi_connect_dialog.py:197:54"))
        self.pass_entry.set_visibility(False)
        self.pass_entry.set_hexpand(True)
        pass_row.append(self.pass_entry)
        btn_show_pass = Gtk.ToggleButton(icon_name="view-reveal-symbolic", tooltip_text=t("widgets/wifi_connect_dialog.py:257:89"))
        btn_show_pass.connect("toggled", lambda b: self.pass_entry.set_visibility(b.get_active()))
        pass_row.append(btn_show_pass)
        form_page.append(pass_row)

        self.hidden_check = Gtk.CheckButton(label=t("widgets/wifi_connect_dialog.py:206:51")); form_page.append(self.hidden_check)
        sec_row = Gtk.Box(spacing=8); sec_row.append(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:207:70"), xalign=0, width_chars=10))
        self.security_combo = Gtk.ComboBoxText()
        for lbl in ("WPA/WPA2", "WEP", t("widgets/wifi_connect_dialog.py:v:264:39")): self.security_combo.append_text(lbl)
        self.security_combo.set_active(0); sec_row.append(self.security_combo); form_page.append(sec_row)

        self.autoconnect_check = Gtk.CheckButton(label=t("widgets/wifi_connect_dialog.py:212:56"))
        self.autoconnect_check.set_active(True)
        form_page.append(self.autoconnect_check)

        self.remember_check = Gtk.CheckButton(label=t("widgets/wifi_connect_dialog.py:216:53"))
        self.remember_check.set_active(True)
        form_page.append(self.remember_check)

        btn_connect = Gtk.Button(icon_name="list-add-symbolic")
        btn_connect.set_tooltip_text(t("widgets/wifi_connect_dialog.py:220:40"))
        btn_connect.add_css_class("suggested-action")
        btn_connect.connect("clicked", lambda *_: self._do_connect(self.ssid_entry.get_text().strip(), self.pass_entry.get_text()))
        form_page.append(btn_connect)

        self.connect_status_label = Gtk.Label(label="", xalign=0, wrap=True, css_classes=["dim-label"])
        form_page.append(self.connect_status_label)

        self._refresh_status()
        self._reload_saved_networks()
        GLib.idle_add(self._start_scan)

    # ── Statut ───────────────────────────────────────────────────────

    def _refresh_status(self):
        def _thread():
            ssid = get_active_ssid()
            GLib.idle_add(self._apply_status, ssid)
        threading.Thread(target=_thread, daemon=True).start()

    def _apply_status(self, ssid: str):
        self.status_label.set_text(tf("widgets/wifi_connect_dialog.py:242:37", ssid) if ssid else t("widgets/wifi_connect_dialog.py:g:297:98"))

    # ── Réseaux mémorisés (DB) ──────────────────────────────────────

    def _reload_saved_networks(self):
        child = self.saved_listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.saved_listbox.remove(child)
            child = nxt

        networks = database.get_wifi_networks(self.get_config())
        if not networks:
            row = Gtk.ListBoxRow(selectable=False)
            row.set_child(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:255:43"), xalign=0, css_classes=["dim-label"], margin_top=6, margin_bottom=6, margin_start=6))
            self.saved_listbox.append(row)
            return

        for net in networks:
            row = Gtk.ListBoxRow(selectable=False)
            box = Gtk.Box(spacing=8)
            set_margins(box, 6)
            label_txt = ("⭐ " if net["autoconnect"] else "") + ("🙈 " if net.get("hidden") else "") + net["ssid"]
            lbl = Gtk.Label(label=label_txt, xalign=0)
            lbl.set_hexpand(True); lbl.add_css_class("tbl-cell")
            box.append(lbl)

            btn_connect = Gtk.Button(icon_name="network-wireless-symbolic")
            btn_connect.set_tooltip_text(t("widgets/wifi_connect_dialog.py:268:44"))
            btn_connect.connect("clicked", lambda *_, n=net: self._do_connect(n["ssid"], n["password"] or "", remember=True, autoconnect=n["autoconnect"], hidden=n.get("hidden", False)))
            box.append(btn_connect)

            btn_delete = Gtk.Button(icon_name="user-trash-symbolic")
            btn_delete.set_tooltip_text(t("widgets/wifi_connect_dialog.py:273:41"))
            btn_delete.connect("clicked", lambda *_, n=net: self._delete_saved(n["ssid"]))
            box.append(btn_delete)

            row.set_child(box)
            self.saved_listbox.append(row)

    def _delete_saved(self, ssid: str):
        database.delete_wifi_network(self.get_config(), ssid)
        self._reload_saved_networks()
        self.show_toast(tf("widgets/wifi_connect_dialog.py:341:26", ssid))

    # ── Scan ─────────────────────────────────────────────────────────

    def _start_scan(self):
        child = self.scan_listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.scan_listbox.remove(child)
            child = nxt
        row = Gtk.ListBoxRow(selectable=False)
        row.set_child(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:294:39"), xalign=0, margin_top=6, margin_bottom=6, margin_start=6, css_classes=["dim-label"]))
        self.scan_listbox.append(row)

        def _thread():
            nets = scan_networks()
            GLib.idle_add(self._apply_scan_results, nets)
        threading.Thread(target=_thread, daemon=True).start()
        return False

    def _apply_scan_results(self, networks: list[dict]):
        child = self.scan_listbox.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.scan_listbox.remove(child)
            child = nxt

        if not networks:
            row = Gtk.ListBoxRow(selectable=False)
            row.set_child(Gtk.Label(label=t("widgets/wifi_connect_dialog.py:312:43"), xalign=0, margin_top=6, margin_bottom=6, margin_start=6, css_classes=["dim-label"]))
            self.scan_listbox.append(row)
            return

        for net in networks:
            row = Gtk.ListBoxRow(selectable=False)
            box = Gtk.Box(spacing=8)
            set_margins(box, 6)
            icon = "🔒" if net["security"] != "nopass" else "🔓"
            sec_txt = {"nopass": "ouvert", "WEP": "WEP", "WPA": "WPA/WPA2"}.get(net["security"], net["security"])
            lbl = Gtk.Label(label=f"{icon} {net['ssid']}  ({net['signal']}% · {sec_txt})", xalign=0)
            lbl.set_hexpand(True); lbl.add_css_class("tbl-cell")
            box.append(lbl)
            btn_use = Gtk.Button(icon_name="view-reveal-symbolic")
            btn_use.set_tooltip_text(t("widgets/wifi_connect_dialog.py:325:40"))
            btn_use.connect("clicked", lambda *_, n=net: self._pick_scan_result(n))
            box.append(btn_use)
            row.set_child(box)
            self.scan_listbox.append(row)

    def _pick_scan_result(self, net: dict):
        self.ssid_entry.set_text(net["ssid"])
        self._selected_scan_ssid = net["ssid"]
        self._selected_scan_security = net["security"]
        self._notebook.set_current_page(2)
        self.pass_entry.grab_focus()

    # ── Connexion ────────────────────────────────────────────────────

    def _do_connect(self, ssid: str, password: str, remember: bool = None, autoconnect: bool = None, hidden: bool = None):
        if not self._notebook.get_sensitive():   # une connexion est déjà en cours : pas de second clic
            return
        if not ssid:
            self.connect_status_label.set_text(t("widgets/wifi_connect_dialog.py:341:48"))
            return
        remember = self.remember_check.get_active() if remember is None else remember
        autoconnect = self.autoconnect_check.get_active() if autoconnect is None else autoconnect
        if ssid == self._selected_scan_ssid:
            security = self._selected_scan_security
        else:
            security = ("WPA", "WEP", "nopass")[self.security_combo.get_active()]
        # `hidden` explicite (reconnexion depuis un réseau mémorisé) prime.
        # Sinon on respecte la case à cocher — sans l'ignorer pour les SSID
        # du scan : un réseau peut être caché ET apparaître brièvement dans
        # le scan sous certains pilotes.
        if hidden is None:
            hidden = self.hidden_check.get_active()

        self.connect_status_label.set_text(tf("widgets/wifi_connect_dialog.py:352:45", ssid))
        self.status_label.set_text("⏳ " + tf("widgets/wifi_connect_dialog.py:352:45", ssid))   # statut du haut, visible depuis tous les onglets
        self._notebook.set_sensitive(False)   # onglets grisés jusqu'au résultat

        def _thread():
            ok, msg = connect_to_network(ssid, password, hidden=hidden)
            GLib.idle_add(self._on_connect_result, ssid, password, security, remember, autoconnect, hidden, ok, msg)
        threading.Thread(target=_thread, daemon=True).start()

    def _on_connect_result(self, ssid, password, security, remember, autoconnect, hidden, ok, msg):
        self._notebook.set_sensitive(True)
        if ok:
            self.connect_status_label.set_text(tf("widgets/wifi_connect_dialog.py:361:49", ssid))
            self.show_toast(tf("widgets/wifi_connect_dialog.py:426:30", ssid))
            cfg = self.get_config()
            if remember:
                database.save_wifi_network(cfg, ssid, password, security, autoconnect, hidden)
            database.touch_wifi_network_connected(cfg, ssid)
            self._reload_saved_networks()
            self._refresh_status()
        else:
            self.connect_status_label.set_text(tf("widgets/wifi_connect_dialog.py:370:49", msg))
            self.show_toast(tf("widgets/wifi_connect_dialog.py:435:30", msg))
            self.log(tf("widgets/wifi_connect_dialog.py:r:435:21", ssid, msg))
            self._refresh_status()
