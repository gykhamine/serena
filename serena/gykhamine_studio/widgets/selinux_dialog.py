"""
Gestionnaire SELinux complet — Serena.

Permet, sans jamais quitter l'app :
  - Voir et basculer le mode SELinux (Enforcing / Permissive / Disabled)
  - Consulter et modifier les booleans SELinux
  - Gérer les contextes de fichiers (getfattr, restorecon, chcon)
  - Lire les alertes AVC (audit2allow, ausearch)
  - Générer des modules de politique à partir des alertes
  - Gérer les modules de politique (semodule : liste, install, remove)
  - Consulter les ports et utilisateurs SELinux

Prérequis système :
  - policycoreutils      → semanage, restorecon, semodule
  - policycoreutils-python-utils → audit2allow, audit2why
  - setools              → seinfo, sesearch
  - audit                → ausearch
  Debian/Ubuntu : sudo apt install policycoreutils setools-console auditd
  Fedora/RHEL   : sudo dnf install policycoreutils setools-console audit
"""
from __future__ import annotations
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from ..ui_icons import tab_label_box
import re, shutil, subprocess, threading
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gdk, GtkSource

from ..config import global_log, set_margins, enable_window_controls, apply_dark_source_scheme
from ..ui_icons import glyph_button


# ── Disponibilité des outils ─────────────────────────────────────────────────

def _has(cmd: str) -> bool:
    return shutil.which(cmd) is not None

def selinux_available() -> bool:
    """Vérifie qu'au moins getenforce est disponible (SELinux présent)."""
    return _has("getenforce")


# ── Dialog principal ─────────────────────────────────────────────────────────

class SELinuxDialog(Gtk.Window):
    """Fenêtre autonome de gestion SELinux."""

    def __init__(self, parent=None, log_callback=None, on_open_in_editor=None):
        super().__init__()
        self.set_default_size(1200, 820)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, "🔒 Gestionnaire SELinux")

        self.log_callback      = log_callback or global_log
        self.on_open_in_editor = on_open_in_editor

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        if not selinux_available():
            lbl = Gtk.Label(
                label=(t("widgets/selinux_dialog.py:67:23")),
                xalign=0, wrap=True, css_classes=["dim-label"],
                margin_top=30, margin_start=20)
            root.append(lbl)
            return

        # ── Notebook principal ───────────────────────────────────────
        nb = Gtk.Notebook()
        nb.set_vexpand(True)
        _split = Gtk.Paned(orientation=Gtk.Orientation.VERTICAL)
        _split.set_vexpand(True)
        _split.set_resize_start_child(True)
        _split.set_shrink_start_child(True)
        _split.set_resize_end_child(True)
        _split.set_shrink_end_child(True)
        _split.set_start_child(nb)

        # Construire la console AVANT les onglets : certains onglets
        # (ex. Autologin) écrivent dans la console pendant leur construction.
        _console = self._build_console()

        nb.append_page(self._build_tab_etat(),     tab_label_box("office-chart-bar-symbolic", t("widgets/selinux_dialog.py:g:88:94")))
        nb.append_page(self._build_tab_booleans(), tab_label_box("preferences-other-symbolic", "Booleans"))
        nb.append_page(self._build_tab_contextes(), tab_label_box("tag-symbolic", "Contextes"))
        nb.append_page(self._build_tab_avc(),      tab_label_box("dialog-warning-symbolic", "AVC / Alertes"))
        nb.append_page(self._build_tab_modules(),  tab_label_box("package-x-generic-symbolic", "Modules"))
        nb.append_page(self._build_tab_ports(),    tab_label_box("network-wired-symbolic", "Ports"))
        nb.append_page(self._build_tab_users(),    tab_label_box("avatar-default-symbolic", "Utilisateurs"))

        # ── Barre de sortie commune ──────────────────────────────────
        _split.set_end_child(_console)
        _split.set_position(560)
        root.append(_split)

        # Chargement initial
        self._refresh_etat()

    # ════════════════════════════════════════════════════════════════════
    # Console partagée
    # ════════════════════════════════════════════════════════════════════

    def _build_console(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(box, 6)

        # barre d'actions console
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        lbl = Gtk.Label(label=t("widgets/selinux_dialog.py:117:31"), css_classes=["dim-label"])
        bar.append(lbl)
        sp = Gtk.Box(); sp.set_hexpand(True)
        bar.append(sp)

        btn_clear = Gtk.Button(icon_name="edit-clear-all-symbolic")
        btn_clear.set_tooltip_text(t("widgets/selinux_dialog.py:123:36"))
        btn_clear.connect("clicked", lambda *_: self.buf.set_text(""))
        bar.append(btn_clear)

        btn_copy = Gtk.Button(icon_name="edit-copy-symbolic")
        btn_copy.set_tooltip_text(t("widgets/selinux_dialog.py:128:35"))
        btn_copy.connect("clicked", self._on_copy)
        bar.append(btn_copy)

        btn_save = Gtk.Button(icon_name="document-save-symbolic")
        btn_save.set_tooltip_text(t("widgets/selinux_dialog.py:133:35"))
        btn_save.connect("clicked", self._on_save)
        bar.append(btn_save)

        if self.on_open_in_editor:
            btn_editor = Gtk.Button( icon_name="view-grid-symbolic")
            btn_editor.set_tooltip_text(t("widgets/selinux_dialog.py:139:41"))
            btn_editor.connect("clicked", self._on_open_in_block_editor)
            bar.append(btn_editor)

        box.append(bar)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_size_request(-1, 60)  # hauteur mini seulement — la vraie taille suit le glisseur du Paned (redimensionnable)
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
        return box

    def _append(self, text: str):
        end = self.buf.get_end_iter()
        self.buf.insert(end, text if text.endswith("\n") else text + "\n")
        self.view.scroll_mark_onscreen(self.buf.get_insert())

    def _run(self, cmd: list, titre: str, timeout: int = 30):
        """Lance une commande en thread et affiche la sortie dans la console."""
        self._append(f"\n── {titre} ──\n$ {' '.join(cmd)}\n")
        def _do():
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
                out = r.stdout or r.stderr or t("widgets/selinux_dialog.py:v:168:46")
            except subprocess.TimeoutExpired:
                out = f"❌ Timeout ({timeout}s)"
            except Exception as e:
                out = f"❌ {type(e).__name__}: {e}"
            GLib.idle_add(self._append, out)
        threading.Thread(target=_do, daemon=True).start()

    def _run_live(self, cmd: list, titre: str):
        """Lance une commande longue avec sortie ligne par ligne."""
        self._append(f"\n── {titre} ──\n$ {' '.join(cmd)}\n")
        def _do():
            try:
                proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT, text=True, bufsize=1)
                for line in proc.stdout:
                    GLib.idle_add(self._append, line.rstrip("\n"))
                proc.wait()
            except Exception as e:
                GLib.idle_add(self._append, f"❌ {type(e).__name__}: {e}")
        threading.Thread(target=_do, daemon=True).start()

    # ════════════════════════════════════════════════════════════════════
    # Onglet 1 — État global
    # ════════════════════════════════════════════════════════════════════

    def _build_tab_etat(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 12)

        # Mode actuel
        mode_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        mode_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:203:41")))
        self.lbl_mode = Gtk.Label(label="…", css_classes=["title-2"])
        mode_bar.append(self.lbl_mode)
        box.append(mode_bar)

        # Boutons bascule
        bascule_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for label, mode in [("✅ Enforcing", "1"), ("⚠️ Permissive", "0")]:
            btn = glyph_button(label)
            btn.connect("clicked", lambda _, m=mode: self._set_mode(m))
            bascule_bar.append(btn)
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh.set_tooltip_text(t("widgets/selinux_dialog.py:215:38"))
        btn_refresh.connect("clicked", lambda *_: self._refresh_etat())
        bascule_bar.append(btn_refresh)
        box.append(bascule_bar)

        sep = Gtk.Separator(); box.append(sep)

        # Infos système SELinux
        info_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        btn_sestatus = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_sestatus.set_tooltip_text(t("widgets/selinux_dialog.py:225:39"))
        btn_sestatus.connect("clicked", lambda *_: self._run(["sestatus"], "sestatus"))
        info_bar.append(btn_sestatus)

        btn_seinfo = Gtk.Button( icon_name="edit-find-symbolic")
        btn_seinfo.set_tooltip_text(t("widgets/selinux_dialog.py:230:37"))
        btn_seinfo.set_sensitive(_has("seinfo"))
        btn_seinfo.connect("clicked", lambda *_: self._run(["seinfo"], "seinfo"))
        info_bar.append(btn_seinfo)

        btn_policy = Gtk.Button( icon_name="text-x-script-symbolic")
        btn_policy.set_tooltip_text(t("widgets/selinux_dialog.py:236:37"))
        btn_policy.connect("clicked", lambda *_: self._run(
            ["sestatus", "-v"], "Politique active"))
        info_bar.append(btn_policy)

        box.append(info_bar)

        # Recherche de règles
        sep2 = Gtk.Separator(); box.append(sep2)
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:245:36"), xalign=0))

        srule_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_sesearch = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:248:58"))
        self.entry_sesearch.set_hexpand(True)
        srule_bar.append(self.entry_sesearch)

        self.combo_sesearch = Gtk.DropDown.new_from_strings(
            ["allow", "auditallow", "dontaudit", "neverallow", "type_transition"])
        srule_bar.append(self.combo_sesearch)

        btn_sesearch = Gtk.Button( icon_name="edit-find-symbolic")
        btn_sesearch.set_tooltip_text(t("widgets/selinux_dialog.py:257:39"))
        btn_sesearch.set_sensitive(_has("sesearch"))
        btn_sesearch.connect("clicked", self._on_sesearch)
        srule_bar.append(btn_sesearch)
        box.append(srule_bar)

        return box

    def _refresh_etat(self):
        def _do():
            try:
                mode = subprocess.run(["getenforce"], capture_output=True,
                                       text=True, timeout=5).stdout.strip()
            except Exception:
                mode = "Inconnu"
            GLib.idle_add(self._set_mode_label, mode)
        threading.Thread(target=_do, daemon=True).start()

    def _set_mode_label(self, mode: str):
        color = {"Enforcing": "green", "Permissive": "orange",
                 "Disabled": "red"}.get(mode, "gray")
        self.lbl_mode.set_markup(tf("widgets/selinux_dialog.py:279:35", color, mode))

    def _set_mode(self, val: str):
        # setenforce 1 = Enforcing, 0 = Permissive (persistant = semanage)
        self._run(["setenforce", val],
                  f"Bascule mode → {'Enforcing' if val=='1' else 'Permissive'}")
        GLib.timeout_add(800, self._refresh_etat)

    def _on_sesearch(self, *_):
        sujet = self.entry_sesearch.get_text().strip()
        if not sujet:
            self._append("⚠️ Entrez un type/sujet avant de rechercher.\n")
            return
        regles = ["allow", "auditallow", "dontaudit", "neverallow", "type_transition"]
        regle  = regles[self.combo_sesearch.get_selected()]
        self._run(["sesearch", f"--{regle}", "-s", sujet], f"sesearch --{regle} -s {sujet}", timeout=20)

    # ════════════════════════════════════════════════════════════════════
    # Onglet 2 — Booleans
    # ════════════════════════════════════════════════════════════════════

    def _build_tab_booleans(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        # Filtre + liste
        filt_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_bool_filter = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:305:61"))
        self.entry_bool_filter.set_hexpand(True)
        self.entry_bool_filter.connect("activate", lambda *_: self._load_booleans())
        filt_bar.append(self.entry_bool_filter)
        btn_load = Gtk.Button( icon_name="view-refresh-symbolic")
        btn_load.set_tooltip_text(t("widgets/selinux_dialog.py:310:35"))
        btn_load.connect("clicked", lambda *_: self._load_booleans())
        filt_bar.append(btn_load)
        box.append(filt_bar)

        # Liste scrollable
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_vexpand(True)
        self.bool_list = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.bool_list.add_css_class("boxed-list")
        scroll.set_child(self.bool_list)
        box.append(scroll)

        # Édition manuelle
        sep = Gtk.Separator(); box.append(sep)
        edit_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        edit_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:327:41")))
        self.entry_bool_name = Gtk.Entry(placeholder_text="nom_du_boolean")
        self.entry_bool_name.set_hexpand(True)
        edit_bar.append(self.entry_bool_name)

        for label, val in [("✅ on", "on"), ("❌ off", "off")]:
            btn = glyph_button(label)
            btn.connect("clicked", lambda _, v=val: self._set_boolean(v))
            edit_bar.append(btn)

        self.check_bool_persist = Gtk.CheckButton(label=t("widgets/selinux_dialog.py:337:57"))
        self.check_bool_persist.set_active(True)
        edit_bar.append(self.check_bool_persist)
        box.append(edit_bar)

        return box

    def _load_booleans(self):
        filtre = self.entry_bool_filter.get_text().strip().lower()
        def _do():
            try:
                out = subprocess.run(["getsebool", "-a"], capture_output=True,
                                      text=True, timeout=15).stdout
            except Exception as e:
                GLib.idle_add(self._append, f"❌ getsebool : {e}\n")
                return
            lines = [l for l in out.splitlines() if filtre in l.lower()] if filtre else out.splitlines()
            GLib.idle_add(self._populate_booleans, lines)
        threading.Thread(target=_do, daemon=True).start()

    def _populate_booleans(self, lines: list):
        # Vider
        while (child := self.bool_list.get_first_child()):
            self.bool_list.remove(child)
        for line in lines:
            # format : "nom_boolean --> on" ou "off"
            m = re.match(r"(\S+)\s*-->\s*(on|off)", line)
            if not m:
                continue
            name, state = m.group(1), m.group(2)
            row = Adw.ActionRow(title=name)
            sw = Gtk.Switch()
            sw.set_active(state == "on")
            sw.set_valign(Gtk.Align.CENTER)
            sw.connect("state-set", lambda w, s, n=name: self._toggle_boolean(n, s))
            row.add_suffix(sw)
            self.bool_list.append(row)

    def _toggle_boolean(self, name: str, state: bool):
        val = "on" if state else "off"
        cmd = ["setsebool"]
        if self.check_bool_persist.get_active():
            cmd.append("-P")
        cmd += [name, val]
        self._run(cmd, f"setsebool {name} → {val}")

    def _set_boolean(self, val: str):
        name = self.entry_bool_name.get_text().strip()
        if not name:
            self._append(t("widgets/selinux_dialog.py:r:383:25"))
            return
        self._toggle_boolean(name, val == "on")

    # ════════════════════════════════════════════════════════════════════
    # Onglet 3 — Contextes de fichiers
    # ════════════════════════════════════════════════════════════════════

    def _build_tab_contextes(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        # Chemin
        path_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        path_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:400:41")))
        self.entry_ctx_path = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:401:58"))
        self.entry_ctx_path.set_hexpand(True)
        path_bar.append(self.entry_ctx_path)
        btn_browse = Gtk.Button(icon_name="folder-symbolic")
        btn_browse.set_tooltip_text(t("widgets/selinux_dialog.py:tip_browse_ctx"))
        btn_browse.connect("clicked", self._choose_ctx_path)
        path_bar.append(btn_browse)
        box.append(path_bar)

        # Actions lecture
        read_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_ls = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_ls.set_tooltip_text(t("widgets/selinux_dialog.py:412:33"))
        btn_ls.connect("clicked", lambda *_: self._ctx_ls())
        read_bar.append(btn_ls)

        btn_stat = Gtk.Button( icon_name="edit-find-symbolic")
        btn_stat.set_tooltip_text(t("widgets/selinux_dialog.py:417:35"))
        btn_stat.connect("clicked", lambda *_: self._ctx_stat())
        read_bar.append(btn_stat)

        btn_default = Gtk.Button( icon_name="folder-open-symbolic")
        btn_default.set_tooltip_text(t("widgets/selinux_dialog.py:422:38"))
        btn_default.set_sensitive(_has("matchpathcon"))
        btn_default.connect("clicked", lambda *_: self._ctx_default())
        read_bar.append(btn_default)
        box.append(read_bar)

        # restorecon
        sep = Gtk.Separator(); box.append(sep)
        rest_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.check_restorecon_r = Gtk.CheckButton(label=t("widgets/selinux_dialog.py:431:57"))
        rest_bar.append(self.check_restorecon_r)
        self.check_restorecon_v = Gtk.CheckButton(label=t("widgets/selinux_dialog.py:433:57"))
        self.check_restorecon_v.set_active(True)
        rest_bar.append(self.check_restorecon_v)
        self.check_restorecon_n = Gtk.CheckButton(label=t("widgets/selinux_dialog.py:436:57"))
        rest_bar.append(self.check_restorecon_n)
        btn_restore = Gtk.Button( icon_name="document-revert-symbolic")
        btn_restore.set_tooltip_text(t("widgets/selinux_dialog.py:439:38"))
        btn_restore.connect("clicked", lambda *_: self._ctx_restorecon())
        rest_bar.append(btn_restore)
        box.append(rest_bar)

        # chcon manuel
        sep2 = Gtk.Separator(); box.append(sep2)
        chcon_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        chcon_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:447:42")))
        self.entry_chcon_ctx = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:448:59"))
        self.entry_chcon_ctx.set_hexpand(True)
        chcon_bar.append(self.entry_chcon_ctx)
        self.check_chcon_r = Gtk.CheckButton(label=t("widgets/selinux_dialog.py:451:52"))
        chcon_bar.append(self.check_chcon_r)
        btn_chcon = Gtk.Button( icon_name="document-edit-symbolic")
        btn_chcon.set_tooltip_text(t("widgets/selinux_dialog.py:454:36"))
        btn_chcon.connect("clicked", lambda *_: self._ctx_chcon())
        chcon_bar.append(btn_chcon)
        box.append(chcon_bar)

        # fcontext (semanage) — règle persistante
        sep3 = Gtk.Separator(); box.append(sep3)
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:461:36"), xalign=0))
        fctx_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_fctx_pattern = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:463:62"))
        self.entry_fctx_pattern.set_hexpand(True)
        fctx_bar.append(self.entry_fctx_pattern)
        self.entry_fctx_type = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:466:59"))
        self.entry_fctx_type.set_hexpand(True)
        fctx_bar.append(self.entry_fctx_type)
        btn_fctx_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_fctx_add.set_tooltip_text(t("widgets/selinux_dialog.py:470:39"))
        btn_fctx_add.connect("clicked", lambda *_: self._fctx_add())
        fctx_bar.append(btn_fctx_add)
        btn_fctx_del = Gtk.Button( icon_name="user-trash-symbolic")
        btn_fctx_del.set_tooltip_text(t("widgets/selinux_dialog.py:474:39"))
        btn_fctx_del.connect("clicked", lambda *_: self._fctx_del())
        fctx_bar.append(btn_fctx_del)
        btn_fctx_list = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_fctx_list.set_tooltip_text(t("widgets/selinux_dialog.py:478:40"))
        btn_fctx_list.connect("clicked", lambda *_: self._run(
            ["semanage", "fcontext", "-l"], "fcontext list", timeout=30))
        fctx_bar.append(btn_fctx_list)
        box.append(fctx_bar)

        return box

    def _choose_ctx_path(self, *_):
        d = Gtk.FileDialog(title=t("widgets/selinux_dialog.py:487:34"))
        def _cb(dialog, result):
            try:
                gfile = dialog.open_finish(result)
                if gfile:
                    self.entry_ctx_path.set_text(gfile.get_path())
            except Exception:
                signaler_erreur()
        d.open(self.get_root(), None, _cb)

    def _ctx_path(self) -> str | None:
        p = self.entry_ctx_path.get_text().strip()
        if not p:
            self._append("⚠️ Entrez un chemin.\n")
            return None
        return p

    def _ctx_ls(self):
        p = self._ctx_path()
        if p:
            self._run(["ls", "-Z", p], f"ls -Z {p}")

    def _ctx_stat(self):
        p = self._ctx_path()
        if p:
            self._run(["stat", "--printf", "%C\n", p], f"stat contexte {p}")

    def _ctx_default(self):
        p = self._ctx_path()
        if p:
            self._run(["matchpathcon", p], f"matchpathcon {p}")

    def _ctx_restorecon(self):
        p = self._ctx_path()
        if not p:
            return
        cmd = ["restorecon"]
        if self.check_restorecon_v.get_active():
            cmd.append("-v")
        if self.check_restorecon_r.get_active():
            cmd.append("-R")
        if self.check_restorecon_n.get_active():
            cmd.append("-n")
        cmd.append(p)
        self._run(cmd, f"restorecon {p}")

    def _ctx_chcon(self):
        p   = self._ctx_path()
        ctx = self.entry_chcon_ctx.get_text().strip()
        if not p or not ctx:
            self._append(t("widgets/selinux_dialog.py:r:534:25"))
            return
        cmd = ["chcon"]
        if self.check_chcon_r.get_active():
            cmd.append("-R")
        cmd += [ctx, p]
        self._run(cmd, f"chcon {ctx} {p}")

    def _fctx_add(self):
        pattern = self.entry_fctx_pattern.get_text().strip()
        ftype   = self.entry_fctx_type.get_text().strip()
        if not pattern or not ftype:
            self._append(t("widgets/selinux_dialog.py:r:546:25"))
            return
        self._run(["semanage", "fcontext", "-a", "-t", ftype, pattern],
                  f"semanage fcontext -a {pattern} → {ftype}")

    def _fctx_del(self):
        pattern = self.entry_fctx_pattern.get_text().strip()
        if not pattern:
            self._append(t("widgets/selinux_dialog.py:r:554:25"))
            return
        self._run(["semanage", "fcontext", "-d", pattern],
                  f"semanage fcontext -d {pattern}")

    # ════════════════════════════════════════════════════════════════════
    # Onglet 4 — AVC / Alertes
    # ════════════════════════════════════════════════════════════════════

    def _build_tab_avc(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        # ausearch
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:571:36"), xalign=0))
        aus_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_avc_comm = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:573:58"))
        self.entry_avc_comm.set_hexpand(True)
        aus_bar.append(self.entry_avc_comm)
        self.combo_avc_since = Gtk.DropDown.new_from_strings(
            ["recent", "today", "this-week", "this-month", "(toutes)"])
        aus_bar.append(self.combo_avc_since)
        btn_aus = Gtk.Button( icon_name="edit-find-symbolic")
        btn_aus.set_tooltip_text(t("widgets/selinux_dialog.py:580:34"))
        btn_aus.set_sensitive(_has("ausearch"))
        btn_aus.connect("clicked", lambda *_: self._on_ausearch())
        aus_bar.append(btn_aus)
        box.append(aus_bar)

        sep = Gtk.Separator(); box.append(sep)

        # audit2allow
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:589:36"), xalign=0))
        a2a_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_a2a_module = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:591:60"))
        self.entry_a2a_module.set_hexpand(True)
        a2a_bar.append(self.entry_a2a_module)

        btn_a2a_print = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_a2a_print.set_tooltip_text(t("widgets/selinux_dialog.py:596:40"))
        btn_a2a_print.set_sensitive(_has("audit2allow"))
        btn_a2a_print.connect("clicked", lambda *_: self._run(
            ["audit2allow", "-a"], "audit2allow -a", timeout=30))
        a2a_bar.append(btn_a2a_print)

        btn_a2a_why = Gtk.Button( icon_name="help-faq-symbolic")
        btn_a2a_why.set_tooltip_text(t("widgets/selinux_dialog.py:603:38"))
        btn_a2a_why.set_sensitive(_has("audit2why"))
        btn_a2a_why.connect("clicked", lambda *_: self._run(
            ["audit2why", "-a"], "audit2why -a", timeout=30))
        a2a_bar.append(btn_a2a_why)

        btn_a2a_build = Gtk.Button( icon_name="applications-engineering-symbolic")
        btn_a2a_build.set_sensitive(_has("audit2allow") and _has("semodule"))
        btn_a2a_build.set_tooltip_text(t("widgets/selinux_dialog.py:611:40"))
        btn_a2a_build.connect("clicked", lambda *_: self._on_audit2allow_install())
        a2a_bar.append(btn_a2a_build)
        box.append(a2a_bar)

        sep2 = Gtk.Separator(); box.append(sep2)

        # Résumé rapide
        sum_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_sum = Gtk.Button( icon_name="x-office-spreadsheet-symbolic")
        btn_sum.set_sensitive(_has("sealert"))
        btn_sum.set_tooltip_text(t("widgets/selinux_dialog.py:622:34"))
        btn_sum.connect("clicked", lambda *_: self._run_live(
            ["sealert", "-a", "/var/log/audit/audit.log"], "sealert"))
        sum_bar.append(btn_sum)
        btn_dmesg = Gtk.Button( icon_name="preferences-system-notifications-symbolic")
        btn_dmesg.set_tooltip_text(t("widgets/selinux_dialog.py:627:36"))
        btn_dmesg.connect("clicked", lambda *_: self._run(
            ["sh", "-c", "dmesg | grep -i avc"], "dmesg AVC", timeout=10))
        sum_bar.append(btn_dmesg)
        box.append(sum_bar)

        return box

    def _on_ausearch(self):
        since_map = ["recent", "today", "this-week", "this-month", None]
        since = since_map[self.combo_avc_since.get_selected()]
        comm  = self.entry_avc_comm.get_text().strip()
        cmd   = ["ausearch", "-m", "avc"]
        if since:
            cmd += ["--start", since]
        if comm:
            cmd += ["-c", comm]
        self._run(cmd, "ausearch AVC", timeout=30)

    def _on_audit2allow_install(self):
        name = self.entry_a2a_module.get_text().strip() or "gscode_module"
        import tempfile
        tmpdir = Path(tempfile.mkdtemp())
        te_file  = str(tmpdir / f"{name}.te")
        mod_file = str(tmpdir / f"{name}.mod")
        pp_file  = str(tmpdir / f"{name}.pp")
        # Génère le .te puis compile + installe
        cmd = (
            f"audit2allow -a -M {name} -o {te_file} && "
            f"checkmodule -M -m -o {mod_file} {te_file} && "
            f"semodule_package -o {pp_file} -m {mod_file} && "
            f"semodule -i {pp_file}"
        )
        self._run_live(["sh", "-c", cmd], f"Compilation + installation module « {name} »")

    # ════════════════════════════════════════════════════════════════════
    # Onglet 5 — Modules de politique
    # ════════════════════════════════════════════════════════════════════

    def _build_tab_modules(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        bar1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_list = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_list.set_tooltip_text(t("widgets/selinux_dialog.py:672:35"))
        btn_list.connect("clicked", lambda *_: self._run(
            ["semodule", "-l"], "semodule -l", timeout=20))
        bar1.append(btn_list)
        btn_list_v = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_list_v.set_tooltip_text(t("widgets/selinux_dialog.py:677:37"))
        btn_list_v.connect("clicked", lambda *_: self._run(
            ["semodule", "--list-modules=full"], "semodule --list-modules=full", timeout=20))
        bar1.append(btn_list_v)
        box.append(bar1)

        sep = Gtk.Separator(); box.append(sep)

        # Install / remove
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:686:36"), xalign=0))
        inst_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_mod_pp = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:688:56"))
        self.entry_mod_pp.set_hexpand(True)
        inst_bar.append(self.entry_mod_pp)
        btn_browse_pp = Gtk.Button(icon_name="folder-symbolic")
        btn_browse_pp.set_tooltip_text(t("widgets/selinux_dialog.py:tip_browse_pp"))
        btn_browse_pp.connect("clicked", self._choose_pp_file)
        inst_bar.append(btn_browse_pp)
        btn_install = Gtk.Button( icon_name="go-up-symbolic")
        btn_install.set_tooltip_text(t("widgets/selinux_dialog.py:695:38"))
        btn_install.connect("clicked", lambda *_: self._mod_install())
        inst_bar.append(btn_install)
        box.append(inst_bar)

        sep2 = Gtk.Separator(); box.append(sep2)
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:701:36"), xalign=0))
        del_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_mod_name = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:703:58"))
        self.entry_mod_name.set_hexpand(True)
        del_bar.append(self.entry_mod_name)
        btn_del = Gtk.Button( icon_name="user-trash-symbolic")
        btn_del.set_tooltip_text(t("widgets/selinux_dialog.py:707:34"))
        btn_del.add_css_class("destructive-action")
        btn_del.connect("clicked", lambda *_: self._mod_remove())
        del_bar.append(btn_del)
        btn_disable = Gtk.Button( icon_name="media-playback-pause-symbolic")
        btn_disable.set_tooltip_text(t("widgets/selinux_dialog.py:712:38"))
        btn_disable.connect("clicked", lambda *_: self._mod_disable())
        del_bar.append(btn_disable)
        btn_enable = Gtk.Button( icon_name="media-playback-start-symbolic")
        btn_enable.set_tooltip_text(t("widgets/selinux_dialog.py:716:37"))
        btn_enable.connect("clicked", lambda *_: self._mod_enable())
        del_bar.append(btn_enable)
        box.append(del_bar)

        sep3 = Gtk.Separator(); box.append(sep3)

        # Build depuis .te
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:724:36"), xalign=0))
        build_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.entry_mod_te = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:726:56"))
        self.entry_mod_te.set_hexpand(True)
        build_bar.append(self.entry_mod_te)
        btn_browse_te = Gtk.Button(icon_name="folder-symbolic")
        btn_browse_te.set_tooltip_text(t("widgets/selinux_dialog.py:tip_browse_te"))
        btn_browse_te.connect("clicked", self._choose_te_file)
        build_bar.append(btn_browse_te)
        btn_build = Gtk.Button( icon_name="applications-engineering-symbolic")
        btn_build.set_tooltip_text(t("widgets/selinux_dialog.py:733:36"))
        btn_build.connect("clicked", lambda *_: self._mod_build_te())
        build_bar.append(btn_build)
        box.append(build_bar)

        return box

    def _choose_pp_file(self, *_):
        d = Gtk.FileDialog(title=t("widgets/selinux_dialog.py:741:34"))
        def _cb(dialog, result):
            try:
                gfile = dialog.open_finish(result)
                if gfile:
                    self.entry_mod_pp.set_text(gfile.get_path())
            except Exception:
                signaler_erreur()
        d.open(self.get_root(), None, _cb)

    def _choose_te_file(self, *_):
        d = Gtk.FileDialog(title=t("widgets/selinux_dialog.py:752:34"))
        def _cb(dialog, result):
            try:
                gfile = dialog.open_finish(result)
                if gfile:
                    self.entry_mod_te.set_text(gfile.get_path())
            except Exception:
                signaler_erreur()
        d.open(self.get_root(), None, _cb)

    def _mod_install(self):
        pp = self.entry_mod_pp.get_text().strip()
        if not pp:
            self._append(t("widgets/selinux_dialog.py:r:762:25"))
            return
        self._run(["semodule", "-i", pp], f"semodule -i {pp}")

    def _mod_remove(self):
        name = self.entry_mod_name.get_text().strip()
        if not name:
            self._append(t("widgets/selinux_dialog.py:r:769:25"))
            return
        self._run(["semodule", "-r", name], f"semodule -r {name}")

    def _mod_disable(self):
        name = self.entry_mod_name.get_text().strip()
        if not name:
            self._append(t("widgets/selinux_dialog.py:r:776:25"))
            return
        self._run(["semodule", "--disable", name], f"semodule --disable {name}")

    def _mod_enable(self):
        name = self.entry_mod_name.get_text().strip()
        if not name:
            self._append(t("widgets/selinux_dialog.py:r:783:25"))
            return
        self._run(["semodule", "--enable", name], f"semodule --enable {name}")

    def _mod_build_te(self):
        te = self.entry_mod_te.get_text().strip()
        if not te:
            self._append(t("widgets/selinux_dialog.py:r:790:25"))
            return
        te_path  = Path(te)
        name     = te_path.stem
        mod_file = str(te_path.with_suffix(".mod"))
        pp_file  = str(te_path.with_suffix(".pp"))
        cmd = (
            f"checkmodule -M -m -o {mod_file} {te} && "
            f"semodule_package -o {pp_file} -m {mod_file} && "
            f"semodule -i {pp_file}"
        )
        self._run_live(["sh", "-c", cmd], f"Build + install « {name} »")

    # ════════════════════════════════════════════════════════════════════
    # Onglet 6 — Ports
    # ════════════════════════════════════════════════════════════════════

    def _build_tab_ports(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        bar1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_list = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_list.set_tooltip_text(t("widgets/selinux_dialog.py:816:35"))
        btn_list.connect("clicked", lambda *_: self._run(
            ["semanage", "port", "-l"], "semanage port -l", timeout=20))
        bar1.append(btn_list)

        self.entry_port_filter = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:821:61"))
        self.entry_port_filter.set_hexpand(True)
        bar1.append(self.entry_port_filter)
        btn_filter = Gtk.Button( icon_name="edit-find-symbolic")
        btn_filter.set_tooltip_text(t("widgets/selinux_dialog.py:825:37"))
        btn_filter.connect("clicked", lambda *_: self._port_filter())
        bar1.append(btn_filter)
        box.append(bar1)

        sep = Gtk.Separator(); box.append(sep)
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:831:36"), xalign=0))

        edit_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        edit_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:834:41")))
        self.entry_port_num = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:835:58"))
        self.entry_port_num.set_width_chars(14)
        edit_bar.append(self.entry_port_num)

        edit_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:839:41")))
        self.combo_port_proto = Gtk.DropDown.new_from_strings(["tcp", "udp"])
        edit_bar.append(self.combo_port_proto)

        edit_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:843:41")))
        self.entry_port_type = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:844:59"))
        self.entry_port_type.set_hexpand(True)
        edit_bar.append(self.entry_port_type)

        btn_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_add.set_tooltip_text(t("widgets/selinux_dialog.py:849:34"))
        btn_add.connect("clicked", lambda *_: self._port_add())
        edit_bar.append(btn_add)
        btn_del = Gtk.Button( icon_name="user-trash-symbolic")
        btn_del.set_tooltip_text(t("widgets/selinux_dialog.py:853:34"))
        btn_del.add_css_class("destructive-action")
        btn_del.connect("clicked", lambda *_: self._port_del())
        edit_bar.append(btn_del)
        box.append(edit_bar)

        return box

    def _port_filter(self):
        filtre = self.entry_port_filter.get_text().strip()
        cmd = ["sh", "-c", f"semanage port -l | grep -i {filtre!r}"] if filtre else \
              ["semanage", "port", "-l"]
        self._run(cmd, f"ports SELinux | {filtre}", timeout=20)

    def _port_add(self):
        port  = self.entry_port_num.get_text().strip()
        proto = ["tcp", "udp"][self.combo_port_proto.get_selected()]
        ptype = self.entry_port_type.get_text().strip()
        if not port or not ptype:
            self._append(t("widgets/selinux_dialog.py:r:869:25"))
            return
        self._run(["semanage", "port", "-a", "-t", ptype, "-p", proto, port],
                  f"semanage port -a {port}/{proto} → {ptype}")

    def _port_del(self):
        port  = self.entry_port_num.get_text().strip()
        proto = ["tcp", "udp"][self.combo_port_proto.get_selected()]
        ptype = self.entry_port_type.get_text().strip()
        if not port or not ptype:
            self._append(t("widgets/selinux_dialog.py:r:879:25"))
            return
        self._run(["semanage", "port", "-d", "-t", ptype, "-p", proto, port],
                  f"semanage port -d {port}/{proto}")

    # ════════════════════════════════════════════════════════════════════
    # Onglet 7 — Utilisateurs SELinux
    # ════════════════════════════════════════════════════════════════════

    def _build_tab_users(self) -> Gtk.Box:
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(box, 12)

        bar1 = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_list_u = Gtk.Button( icon_name="edit-copy-symbolic")
        btn_list_u.set_tooltip_text(t("widgets/selinux_dialog.py:897:37"))
        btn_list_u.connect("clicked", lambda *_: self._run(
            ["semanage", "user", "-l"], "semanage user -l", timeout=15))
        bar1.append(btn_list_u)
        btn_list_login = Gtk.Button( icon_name="insert-link-symbolic")
        btn_list_login.set_tooltip_text(t("widgets/selinux_dialog.py:902:41"))
        btn_list_login.connect("clicked", lambda *_: self._run(
            ["semanage", "login", "-l"], "semanage login -l", timeout=15))
        bar1.append(btn_list_login)
        box.append(bar1)

        sep = Gtk.Separator(); box.append(sep)
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:909:36"), xalign=0))

        map_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        map_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:912:40")))
        self.entry_user_linux = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:913:60"))
        self.entry_user_linux.set_hexpand(True)
        map_bar.append(self.entry_user_linux)
        map_bar.append(Gtk.Label(label=t("widgets/selinux_dialog.py:916:40")))
        self.entry_user_selinux = Gtk.Entry(placeholder_text=t("widgets/selinux_dialog.py:917:62"))
        self.entry_user_selinux.set_hexpand(True)
        map_bar.append(self.entry_user_selinux)
        btn_map_add = Gtk.Button( icon_name="list-add-symbolic")
        btn_map_add.set_tooltip_text(t("widgets/selinux_dialog.py:921:38"))
        btn_map_add.connect("clicked", lambda *_: self._user_map_add())
        map_bar.append(btn_map_add)
        btn_map_del = Gtk.Button( icon_name="user-trash-symbolic")
        btn_map_del.set_tooltip_text(t("widgets/selinux_dialog.py:925:38"))
        btn_map_del.add_css_class("destructive-action")
        btn_map_del.connect("clicked", lambda *_: self._user_map_del())
        map_bar.append(btn_map_del)
        box.append(map_bar)

        sep2 = Gtk.Separator(); box.append(sep2)
        box.append(Gtk.Label(label=t("widgets/selinux_dialog.py:932:36"), xalign=0))
        id_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_id = Gtk.Button( icon_name="avatar-default-symbolic")
        btn_id.set_tooltip_text(t("widgets/selinux_dialog.py:935:33"))
        btn_id.connect("clicked", lambda *_: self._run(["id", "-Z"], "id -Z"))
        id_bar.append(btn_id)
        btn_runcon = Gtk.Button( icon_name="document-properties-symbolic")
        btn_runcon.set_tooltip_text(t("widgets/selinux_dialog.py:939:37"))
        btn_runcon.connect("clicked", lambda *_: self._run(
            ["sh", "-c", "ps -eZ | head -30"], "ps -eZ (top 30)"))
        id_bar.append(btn_runcon)
        box.append(id_bar)

        return box

    def _user_map_add(self):
        linux   = self.entry_user_linux.get_text().strip()
        seuser  = self.entry_user_selinux.get_text().strip()
        if not linux or not seuser:
            self._append(t("widgets/selinux_dialog.py:r:948:25"))
            return
        self._run(["semanage", "login", "-a", "-s", seuser, linux],
                  f"semanage login -a {linux} → {seuser}")

    def _user_map_del(self):
        linux = self.entry_user_linux.get_text().strip()
        if not linux:
            self._append(t("widgets/selinux_dialog.py:r:956:25"))
            return
        self._run(["semanage", "login", "-d", linux],
                  f"semanage login -d {linux}")

    # ════════════════════════════════════════════════════════════════════
    # Console — actions communes
    # ════════════════════════════════════════════════════════════════════

    def _get_text(self) -> str:
        s, e = self.buf.get_start_iter(), self.buf.get_end_iter()
        return self.buf.get_text(s, e, True)

    def _on_copy(self, *_):
        self.get_clipboard().set(self._get_text())
        self.log_callback(t("widgets/selinux_dialog.py:r:971:26"))

    def _on_save(self, *_):
        text = self._get_text()
        d = Gtk.FileDialog(title=t("widgets/selinux_dialog.py:978:34"))
        d.set_initial_name("selinux_output.txt")
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if gfile:
                    Path(gfile.get_path()).write_text(text, encoding="utf-8")
                    self._append(tf("widgets/selinux_dialog.py:r:982:33", gfile.get_path()))
            except Exception as ex:
                self._append(f"❌ {type(ex).__name__}: {ex}\n")
        d.save(self.get_root(), None, _cb)

    def _on_open_in_block_editor(self, *_):
        if not self.on_open_in_editor:
            self._append(t("widgets/selinux_dialog.py:r:989:25"))
            return
        text = self._get_text()
        if not text.strip():
            self._append(t("widgets/selinux_dialog.py:r:993:25"))
            return
        d = Gtk.FileDialog(title=t("widgets/selinux_dialog.py:998:34"))
        d.set_initial_name("selinux_output.txt")
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if not gfile:
                    return
                path = Path(gfile.get_path())
                path.write_text(text, encoding="utf-8")
                self.on_open_in_editor(path)
                self._append(tf("widgets/selinux_dialog.py:r:1005:29", path))
            except Exception as ex:
                self._append(f"❌ {type(ex).__name__}: {ex}\n")
        d.save(self.get_root(), None, _cb)
