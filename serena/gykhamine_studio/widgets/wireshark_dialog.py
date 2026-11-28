"""
Gestion complète de Wireshark en ligne de commande (tshark) — Serena.

Permet, sans jamais quitter l'app :
  - de lister les interfaces réseau disponibles
  - de lancer/arrêter une capture live avec filtre de capture (BPF) et
    filtre d'affichage (Wireshark), avec sortie live dans une console sombre
  - d'enregistrer la capture dans un fichier .pcapng
  - de relire un fichier .pcap/.pcapng existant (avec filtre d'affichage)
  - de calculer des statistiques (hiérarchie des protocoles, conversations IP)
  - de suivre un flux TCP/UDP/HTTP/TLS et d'afficher le détail verbeux des paquets
  - de copier/sauvegarder la sortie texte, ou de l'ouvrir directement dans
    l'éditeur de blocs de l'application

Réintégré directement au Panneau de contrôle (n'est plus une extension de
extensions_disponibles/). Les contrôles, jusque-là tous empilés dans une
seule colonne, sont répartis en onglets (même pattern que file_panel.py /
db_manager_dialog.py : boutons + Gtk.Stack) ; la console de sortie reste
partagée sous les onglets, à l'identique de selinux_dialog.py, puisque
capture/relecture/statistiques/flux écrivent tous dans la même sortie.

Prérequis système : le paquet `tshark` (Wireshark CLI) doit être installé.
La capture live nécessite en général les droits root ou l'appartenance au
groupe "wireshark" (cf. `sudo dpkg-reconfigure wireshark-common` sur
Debian/Ubuntu) — contrairement à gnome-extensions, tshark n'a PAS besoin du
bus D-Bus de session : le lancer en root (si l'app tourne déjà en sudo pour
d'autres fonctions du Panneau de contrôle) fonctionne normalement.
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
import re, shutil, subprocess, threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gdk, GtkSource

from ..config import global_log, set_margins, enable_window_controls, apply_dark_source_scheme, start_in_work_dir
from ..ui_icons import icon_button


def tshark_available() -> bool:
    return shutil.which("tshark") is not None


class WiresharkDialog(Gtk.Window):
    """Fenêtre autonome de gestion Wireshark CLI (tshark)."""

    def __init__(self, parent=None, log_callback=None, on_open_in_editor=None):
        super().__init__()
        self.set_default_size(1150, 780)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "🦈 Wireshark CLI (tshark)")

        self.log_callback = log_callback or global_log
        self.on_open_in_editor = on_open_in_editor
        self._proc: subprocess.Popen | None = None
        self._capturing = False
        self._pkt_count = 0
        self._last_pcap: str | None = None

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        if not tshark_available():
            lbl = Gtk.Label(
                label=(t("widgets/wireshark_dialog.py:70:23")),
                xalign=0, wrap=True, css_classes=["dim-label"],
                margin_top=20, margin_start=10)
            root.append(lbl)
            return

        # ── Onglets (contrôles) au-dessus, console partagée en dessous ──
        split = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        split.set_vexpand(True)
        split.set_resize_start_child(True); split.set_shrink_start_child(True)
        split.set_resize_end_child(True);   split.set_shrink_end_child(True)

        nav_bar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        tab_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        set_margins(tab_bar, 8)
        self.stack = Gtk.Stack()
        self.stack.set_vexpand(True)

        tabs = [
            ("capture", "Capture",        self._build_tab_capture()),
            ("stats",   "Statistiques",   self._build_tab_stats()),
            ("flux",    t("widgets/wireshark_dialog.py:v:91:24"), self._build_tab_flux()),
        ]
        for name, label, widget in tabs:
            self.stack.add_titled(widget, name, label)
        for name, label, _widget in tabs:
            _icon = {"capture": "media-record-symbolic", "stats": "office-chart-bar-symbolic", "flux": "network-transmit-receive-symbolic"}.get(name, "view-grid-symbolic")
            btn = Gtk.Button(icon_name=_icon)
            btn.set_tooltip_text(label)
            btn.add_css_class("flat")
            btn.set_hexpand(True)
            btn.connect("clicked", lambda _b, n=name: self.stack.set_visible_child_name(n))
            tab_bar.append(btn)

        nav_bar.append(tab_bar)
        nav_bar.append(Gtk.Separator())
        nav_bar.append(self.stack)
        split.set_start_child(nav_bar)

        # ── Console de sortie partagée (live capture / relecture / stats / flux) ──
        console = self._build_console()
        split.set_end_child(console)
        split.set_position(360)

        root.append(split)

        self._load_interfaces()

    # ── Onglet 1 : capture live ──────────────────────────────────────
    def _build_tab_capture(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)

        cap_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        cap_bar.append(Gtk.Label(label=t("widgets/wireshark_dialog.py:127:40")))
        self.combo_iface = Gtk.DropDown.new_from_strings(["(chargement…)"])
        self.combo_iface.set_hexpand(True)
        cap_bar.append(self.combo_iface)
        btn_refresh_iface = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh_iface.set_tooltip_text(t("widgets/wireshark_dialog.py:132:44"))
        btn_refresh_iface.connect("clicked", lambda *_: self._load_interfaces())
        cap_bar.append(btn_refresh_iface)
        box.append(cap_bar)

        filt_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_bpf = Gtk.Entry(placeholder_text=t("widgets/wireshark_dialog.py:138:53"))
        self.entry_bpf.set_hexpand(True)
        self.entry_bpf.set_tooltip_text(t("widgets/wireshark_dialog.py:140:41"))
        filt_bar.append(self.entry_bpf)
        self.entry_display = Gtk.Entry(placeholder_text=t("widgets/wireshark_dialog.py:142:57"))
        self.entry_display.set_hexpand(True)
        self.entry_display.set_tooltip_text(t("widgets/wireshark_dialog.py:144:45"))
        filt_bar.append(self.entry_display)
        box.append(filt_bar)

        out_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        out_bar.append(Gtk.Label(label=t("widgets/wireshark_dialog.py:149:40")))
        self.entry_outfile = Gtk.Entry(placeholder_text=t("widgets/wireshark_dialog.py:150:57"))
        self.entry_outfile.set_hexpand(True)
        out_bar.append(self.entry_outfile)
        btn_browse_out = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse_out.set_tooltip_text(t("widgets/wireshark_dialog.py:154:41"))
        btn_browse_out.connect("clicked", self._choose_outfile)
        out_bar.append(btn_browse_out)
        box.append(out_bar)

        ctrl_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.btn_start = icon_button("capture_start", suggested=True)
        self.btn_start.connect("clicked", self._on_start)
        ctrl_bar.append(self.btn_start)
        self.btn_stop = icon_button("capture_stop", destructive=True)
        self.btn_stop.set_sensitive(False)
        self.btn_stop.connect("clicked", self._on_stop)
        ctrl_bar.append(self.btn_stop)
        self.lbl_status = Gtk.Label(label=t("widgets/wireshark_dialog.py:167:43"), xalign=0, css_classes=["dim-label"])
        self.lbl_status.set_hexpand(True)
        ctrl_bar.append(self.lbl_status)
        box.append(ctrl_bar)

        sep = Gtk.Separator(); box.append(sep)
        btn_open_pcap = Gtk.Button( icon_name="folder-open-symbolic")
        btn_open_pcap.set_tooltip_text(t("widgets/wireshark_dialog.py:174:40"))
        btn_open_pcap.connect("clicked", self._on_open_pcap)
        box.append(btn_open_pcap)

        return box

    # ── Onglet 2 : statistiques ──────────────────────────────────────
    def _build_tab_stats(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)
        box.append(Gtk.Label(
            label=t("widgets/wireshark_dialog.py:185:19"),
            xalign=0, css_classes=["dim-label"]))

        act_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_stats = Gtk.Button( icon_name="x-office-spreadsheet-symbolic")
        btn_stats.set_tooltip_text(t("widgets/wireshark_dialog.py:190:36"))
        btn_stats.connect("clicked", self._on_stats)
        act_bar.append(btn_stats)

        btn_conv = Gtk.Button( icon_name="insert-link-symbolic")
        btn_conv.set_tooltip_text(t("widgets/wireshark_dialog.py:195:35"))
        btn_conv.connect("clicked", self._on_conversations)
        act_bar.append(btn_conv)

        btn_endpoints = Gtk.Button( icon_name="mark-location-symbolic")
        btn_endpoints.set_tooltip_text(t("widgets/wireshark_dialog.py:200:40"))
        btn_endpoints.connect("clicked", self._on_endpoints)
        act_bar.append(btn_endpoints)
        box.append(act_bar)

        return box

    # ── Onglet 3 : suivi de flux + détails paquets ───────────────────
    def _build_tab_flux(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 10)

        box.append(Gtk.Label(label=t("widgets/wireshark_dialog.py:212:36"), xalign=0, css_classes=["dim-label"]))
        flux_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        flux_bar.append(Gtk.Label(label=t("widgets/wireshark_dialog.py:214:41")))
        self.combo_flux_proto = Gtk.DropDown.new_from_strings(["tcp", "udp", "http", "tls"])
        self.combo_flux_proto.set_tooltip_text(t("widgets/wireshark_dialog.py:216:48"))
        flux_bar.append(self.combo_flux_proto)

        self.spin_stream = Gtk.SpinButton()
        self.spin_stream.set_adjustment(Gtk.Adjustment(value=0, lower=0, upper=9999, step_increment=1))
        self.spin_stream.set_tooltip_text(t("widgets/wireshark_dialog.py:221:43"))
        self.spin_stream.set_width_chars(5)
        flux_bar.append(self.spin_stream)

        self.combo_flux_mode = Gtk.DropDown.new_from_strings(["ascii", "hex", "raw"])
        self.combo_flux_mode.set_tooltip_text(t("widgets/wireshark_dialog.py:226:47"))
        flux_bar.append(self.combo_flux_mode)

        btn_follow = Gtk.Button( icon_name="edit-find-symbolic")
        btn_follow.set_tooltip_text(t("widgets/wireshark_dialog.py:230:37"))
        btn_follow.connect("clicked", self._on_follow_stream)
        flux_bar.append(btn_follow)
        box.append(flux_bar)

        sep = Gtk.Separator(); box.append(sep)

        box.append(Gtk.Label(label=t("widgets/wireshark_dialog.py:237:36"), xalign=0, css_classes=["dim-label"]))
        verbose_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        verbose_bar.append(Gtk.Label(label=t("widgets/wireshark_dialog.py:239:44")))
        self.spin_verbose_count = Gtk.SpinButton()
        self.spin_verbose_count.set_adjustment(Gtk.Adjustment(value=10, lower=1, upper=9999, step_increment=1))
        self.spin_verbose_count.set_tooltip_text(t("widgets/wireshark_dialog.py:242:50"))
        self.spin_verbose_count.set_width_chars(5)
        verbose_bar.append(self.spin_verbose_count)

        self.entry_verbose_filter = Gtk.Entry(placeholder_text=t("widgets/wireshark_dialog.py:246:64"))
        self.entry_verbose_filter.set_hexpand(True)
        self.entry_verbose_filter.set_tooltip_text(t("widgets/wireshark_dialog.py:248:52"))
        verbose_bar.append(self.entry_verbose_filter)

        btn_verbose = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_verbose.set_tooltip_text(t("widgets/wireshark_dialog.py:252:38"))
        btn_verbose.connect("clicked", self._on_verbose_packets)
        verbose_bar.append(btn_verbose)
        box.append(verbose_bar)

        return box

    # ── Console partagée ──────────────────────────────────────────────
    def _build_console(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(box, 6)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        self.view = GtkSource.View()
        self.view.set_editable(False)
        self.view.set_monospace(True)
        self.view.set_wrap_mode(Gtk.WrapMode.NONE)
        self.view.add_css_class("log-view")
        self.buf = self.view.get_buffer()
        apply_dark_source_scheme(self.buf)
        scroll.set_child(self.view)
        box.append(scroll)

        act_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        set_margins(act_bar, 4)
        btn_clear = Gtk.Button(icon_name="edit-clear-all-symbolic")
        btn_clear.set_tooltip_text(t("widgets/wireshark_dialog.py:280:36"))
        btn_clear.connect("clicked", lambda *_: self.buf.set_text(""))
        act_bar.append(btn_clear)

        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("widgets/wireshark_dialog.py:285:35"))
        btn_copy.connect("clicked", self._on_copy)
        act_bar.append(btn_copy)

        btn_save_txt = Gtk.Button(icon_name="document-save-symbolic")
        btn_save_txt.set_tooltip_text(t("widgets/wireshark_dialog.py:290:39"))
        btn_save_txt.connect("clicked", self._on_save_text)
        act_bar.append(btn_save_txt)

        btn_open_editor = Gtk.Button( icon_name="view-grid-symbolic")
        btn_open_editor.set_tooltip_text(t("widgets/wireshark_dialog.py:295:42"))
        btn_open_editor.connect("clicked", self._on_open_in_block_editor)
        act_bar.append(btn_open_editor)

        spacer = Gtk.Box(); spacer.set_hexpand(True)
        act_bar.append(spacer)
        box.append(act_bar)

        return box

    # ── Interfaces réseau ─────────────────────────────────────────────
    def _load_interfaces(self):
        def _do():
            try:
                out = subprocess.run(["tshark", "-D"], capture_output=True, text=True, timeout=10).stdout
            except Exception as e:
                GLib.idle_add(self._append, tf("widgets/wireshark_dialog.py:r:308:44", type(e).__name__, e))
                return
            names = []
            for line in out.splitlines():
                m = re.match(r"\d+\.\s+(\S+)", line)
                if m:
                    names.append(m.group(1))
            if not names:
                names = ["any"]
            GLib.idle_add(self._set_interfaces, names)
        threading.Thread(target=_do, daemon=True).start()

    def _set_interfaces(self, names):
        self.combo_iface.set_model(Gtk.StringList.new(names))
        self.combo_iface.set_selected(0)

    def _selected_iface(self) -> str:
        item = self.combo_iface.get_selected_item()
        return item.get_string() if item else "any"

    # ── Console ──────────────────────────────────────────────────────
    def _append(self, text: str):
        end = self.buf.get_end_iter()
        self.buf.insert(end, text if text.endswith("\n") else text + "\n")
        self.view.scroll_mark_onscreen(self.buf.get_insert())

    # ── Capture live ─────────────────────────────────────────────────
    def _choose_outfile(self, *_):
        d = Gtk.FileDialog(title=t("widgets/wireshark_dialog.py:339:34"))
        d.set_initial_name("capture.pcapng"); start_in_work_dir(d, "captures", "wireshark")
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if gfile:
                    self.entry_outfile.set_text(gfile.get_path())
            except Exception:
                signaler_erreur()
        d.save(self.get_root(), None, _cb)

    def _on_start(self, *_):
        if self._capturing:
            return
        iface = self._selected_iface()
        bpf = self.entry_bpf.get_text().strip()
        disp = self.entry_display.get_text().strip()
        outfile = self.entry_outfile.get_text().strip()

        # -l : sortie ligne par ligne (indispensable pour un flux live lu au
        # fur et à mesure — sans ça, tshark bufferise et rien ne s'affiche
        # avant la fin ou l'arrêt de la capture).
        cmd = ["tshark", "-i", iface, "-l"]
        if bpf:
            cmd += ["-f", bpf]
        if disp:
            cmd += ["-Y", disp]
        if outfile:
            cmd += ["-w", outfile]
            self._last_pcap = outfile

        self.buf.set_text("")
        self._append(f"$ {' '.join(cmd)}\n")
        self._pkt_count = 0
        self.lbl_status.set_label(t("widgets/wireshark_dialog.py:373:35"))
        self.btn_start.set_sensitive(False)

        def _do():
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                         text=True, bufsize=1)
            except Exception as e:
                GLib.idle_add(self._append, tf("widgets/wireshark_dialog.py:r:378:44", type(e).__name__, e))
                GLib.idle_add(self._reset_capture_ui)
                return
            self._proc = proc
            GLib.idle_add(self._on_capture_started)
            for line in proc.stdout:
                self._pkt_count += 1
                GLib.idle_add(self._append, line.rstrip("\n"))
            proc.wait()
            GLib.idle_add(self._append, tf("widgets/wireshark_dialog.py:r:387:40", self._pkt_count))
            GLib.idle_add(self._reset_capture_ui)

        threading.Thread(target=_do, daemon=True).start()

    def _on_capture_started(self):
        self._capturing = True
        self.btn_stop.set_sensitive(True)
        iface = self._selected_iface()
        self.lbl_status.set_label(tf("widgets/wireshark_dialog.py:400:36", iface))
        self.log_callback(tf("widgets/wireshark_dialog.py:r:397:26", iface))

    def _reset_capture_ui(self):
        self._capturing = False
        self.btn_start.set_sensitive(True)
        self.btn_stop.set_sensitive(False)
        self.lbl_status.set_label(t("widgets/wireshark_dialog.py:406:35"))
        self._proc = None

    def _on_stop(self, *_):
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception as e:
                self._append(tf("widgets/wireshark_dialog.py:r:411:29", e))
        self.lbl_status.set_label(t("widgets/wireshark_dialog.py:415:35"))

    # ── Lecture d'un pcap existant ───────────────────────────────────
    def _on_open_pcap(self, *_):
        d = Gtk.FileDialog(title=t("widgets/wireshark_dialog.py:419:34"))
        def _cb(dialog, result):
            try:
                gfile = dialog.open_finish(result)
                if gfile:
                    self._read_pcap(gfile.get_path())
            except Exception as e:
                self._append(f"❌ {type(e).__name__}: {e}\n")
        d.open(self.get_root(), None, _cb)

    def _read_pcap(self, path: str):
        disp = self.entry_display.get_text().strip()
        cmd = ["tshark", "-r", path]
        if disp:
            cmd += ["-Y", disp]
        self.buf.set_text("")
        self._append(f"$ {' '.join(cmd)}\n")
        self.lbl_status.set_label(tf("widgets/wireshark_dialog.py:437:36", Path(path).name))

        def _do():
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
                out = proc.stdout or proc.stderr or t("widgets/wireshark_dialog.py:v:438:52")
            except Exception as e:
                out = f"❌ {type(e).__name__}: {e}"
            GLib.idle_add(self._append, out)
            GLib.idle_add(self.lbl_status.set_label, t("widgets/wireshark_dialog.py:r:442:53"))
            self._last_pcap = path
        threading.Thread(target=_do, daemon=True).start()

    # ── Statistiques ─────────────────────────────────────────────────
    def _require_pcap(self) -> bool:
        if not self._last_pcap:
            self._append(t("widgets/wireshark_dialog.py:r:449:25"))
            return False
        return True

    def _on_stats(self, *_):
        if self._require_pcap():
            self._run_stat_cmd(["tshark", "-r", self._last_pcap, "-q", "-z", "io,phs"], t("widgets/wireshark_dialog.py:r:455:88"))

    def _on_conversations(self, *_):
        if self._require_pcap():
            self._run_stat_cmd(["tshark", "-r", self._last_pcap, "-q", "-z", "conv,ip"], "Conversations IP")

    def _on_endpoints(self, *_):
        if self._require_pcap():
            self._run_stat_cmd(["tshark", "-r", self._last_pcap, "-q", "-z", "endpoints,ip"], "Endpoints IP")

    def _run_stat_cmd(self, cmd, title):
        self._append(f"\n── {title} ──\n$ {' '.join(cmd)}\n")
        self.lbl_status.set_label(f"⏳ {title}…")

        def _do():
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
                out = proc.stdout or proc.stderr or t("widgets/wireshark_dialog.py:v:472:52")
            except Exception as e:
                out = f"❌ {type(e).__name__}: {e}"
            GLib.idle_add(self._append, out)
            GLib.idle_add(self.lbl_status.set_label, t("widgets/wireshark_dialog.py:r:476:53"))
        threading.Thread(target=_do, daemon=True).start()

    # ── Suivi de flux ────────────────────────────────────────────────
    def _on_follow_stream(self, *_):
        if not self._require_pcap():
            return
        protos = ["tcp", "udp", "http", "tls"]
        modes  = ["ascii", "hex", "raw"]
        proto  = protos[self.combo_flux_proto.get_selected()]
        mode   = modes[self.combo_flux_mode.get_selected()]
        idx    = int(self.spin_stream.get_value())
        cmd = [
            "tshark", "-r", self._last_pcap,
            "-q", "-z", f"follow,{proto},{mode},{idx}",
        ]
        self._run_stat_cmd(cmd, f"Flux {proto.upper()} #{idx} ({mode})")

    # ── Détails verbeux de paquets ───────────────────────────────────
    def _on_verbose_packets(self, *_):
        if not self._require_pcap():
            return
        count  = int(self.spin_verbose_count.get_value())
        filtre = self.entry_verbose_filter.get_text().strip()
        cmd = ["tshark", "-r", self._last_pcap, "-V", "-c", str(count)]
        if filtre:
            cmd += ["-Y", filtre]
        self._run_stat_cmd(cmd, tf("widgets/wireshark_dialog.py:r:503:32", count) +
                           (f" | filtre : {filtre}" if filtre else ""))

    # ── Divers ───────────────────────────────────────────────────────
    def _get_text(self) -> str:
        s, e = self.buf.get_start_iter(), self.buf.get_end_iter()
        return self.buf.get_text(s, e, True)

    def _on_copy(self, *_):
        self.get_clipboard().set(self._get_text())
        self.log_callback(t("widgets/wireshark_dialog.py:r:513:26"))

    def _on_save_text(self, *_):
        text = self._get_text()
        d = Gtk.FileDialog(title=t("widgets/wireshark_dialog.py:520:34"))
        d.set_initial_name("wireshark_output.txt")
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if not gfile:
                    return
                Path(gfile.get_path()).write_text(text, encoding="utf-8")
                self._append(tf("widgets/wireshark_dialog.py:r:525:29", gfile.get_path()))
            except Exception as ex:
                self._append(f"❌ {type(ex).__name__}: {ex}\n")
        d.save(self.get_root(), None, _cb)

    def _on_open_in_block_editor(self, *_):
        """Sauvegarde la sortie tshark actuellement affichée (capture live,
        relecture pcap ou statistiques) puis l'ouvre directement dans
        l'éditeur de blocs principal de l'application."""
        if not self.on_open_in_editor:
            self._append(t("widgets/wireshark_dialog.py:r:535:25"))
            return
        text = self._get_text()
        if not text.strip():
            self._append(t("widgets/wireshark_dialog.py:r:539:25"))
            return
        d = Gtk.FileDialog(title=t("widgets/wireshark_dialog.py:544:34"))
        d.set_initial_name("wireshark_capture.txt")
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if not gfile:
                    return
                path = Path(gfile.get_path())
                path.write_text(text, encoding="utf-8")
                self.on_open_in_editor(path)
                self._append(tf("widgets/wireshark_dialog.py:r:551:29", path))
            except Exception as ex:
                self._append(f"❌ {type(ex).__name__}: {ex}\n")
        d.save(self.get_root(), None, _cb)
