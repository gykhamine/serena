"""system_packages — gestion systeme : DNF, pip, export PDF.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...i18n import t, tf
import os, shlex, subprocess, threading, json
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, GLib, Pango, GtkSource
from ...config import global_log, set_margins, apply_dark_source_scheme, work_subdir, start_in_work_dir


class SystemPackagesMixin:
    """Méthodes de ControlPanel : gestion systeme : DNF, pip, export PDF."""

    # ─── 4. GESTION DNF AVANCÉE ────────────────────────────────────────────────
    def _build_dnf_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 16)
        
        # --- Section 1: Recherche et Installation (Existant) ---
        search_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_dnf_search = Gtk.Entry(); self.entry_dnf_search.set_placeholder_text(t("widgets/control_panel.py:2934:89")); self.entry_dnf_search.set_hexpand(True)
        self.entry_dnf_search.connect("activate", lambda *_: self._search_dnf())
        btn_search = Gtk.Button(icon_name="edit-find-symbolic"); btn_search.connect("clicked", lambda *_: self._search_dnf())
        btn_search.set_tooltip_text(t("widgets/control_panel.py:2936:39"))
        search_box.append(self.entry_dnf_search); search_box.append(btn_search)
        btn_export_dnf = Gtk.Button( icon_name="text-x-generic-symbolic"); btn_export_dnf.connect("clicked", self._export_dnf_pdf); search_box.append(btn_export_dnf)
        btn_export_dnf.set_tooltip_text(t("widgets/control_panel/system_packages.py:30:41"))
        btn_export_dnf_txt = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=t("widgets/control_panel/system_packages.py:txt:dnf")); btn_export_dnf_txt.connect("clicked", lambda *_: self._export_dnf_pdf(txt=True)); search_box.append(btn_export_dnf_txt)
        box.append(search_box)
        self.lbl_dnf_status = Gtk.Label(xalign=0, css_classes=["dim-label"]); box.append(self.lbl_dnf_status)
        dest_dnf_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_dnf_dest = Gtk.Entry(); self.entry_dnf_dest.set_hexpand(True); self.entry_dnf_dest.set_text(str(work_subdir("downloads", "dnf")))
        btn_browse_dnf = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=t("widgets/control_panel/system_packages.py:35:84"))
        btn_browse_dnf.connect("clicked", lambda *_: self._browse_folder(t("widgets/control_panel/system_packages.py:r:38:73"), self.entry_dnf_dest))
        dest_dnf_box.append(self.entry_dnf_dest); dest_dnf_box.append(btn_browse_dnf); box.append(dest_dnf_box)
        
        scroll_pkgs = Gtk.ScrolledWindow(); scroll_pkgs.set_vexpand(True); scroll_pkgs.set_size_request(-1, 200)
        self.listbox_dnf = Gtk.ListBox(); self.listbox_dnf.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll_pkgs.set_child(self.listbox_dnf)
        box.append(scroll_pkgs)
        
        box.append(Gtk.Separator(margin_top=10, margin_bottom=10))

        # --- Section 2: Configuration du Chemin des Dépôts (Nouveau) ---
        box.append(Gtk.Label(label=t("widgets/control_panel.py:2948:36"), xalign=0, css_classes=["heading"]))
        grid_path = Gtk.Grid(); grid_path.set_column_spacing(10); grid_path.set_row_spacing(10)
        
        row = 0
        grid_path.attach(Gtk.Label(label=t("widgets/control_panel.py:2952:42"), xalign=0), 0, row, 1, 1)
        self.entry_repo_dir = Gtk.Entry()
        # Par défaut, on utilise le standard, mais l'utilisateur peut changer vers /run/media/...
        self.entry_repo_dir.set_text(t("widgets/control_panel.py:2955:38")) 
        self.entry_repo_dir.set_hexpand(True)
        grid_path.attach(self.entry_repo_dir, 1, row, 1, 1)
        
        btn_browse_repo = Gtk.Button(icon_name="folder-open-symbolic")
        btn_browse_repo.set_tooltip_text(t("widgets/control_panel.py:2959:44"))
        btn_browse_repo.connect("clicked", lambda *_: self._browse_folder(t("widgets/control_panel/system_packages.py:r:62:74"), self.entry_repo_dir))
        grid_path.attach(btn_browse_repo, 2, row, 1, 1)
        row += 1
        
        info_lbl = Gtk.Label(label=t("widgets/control_panel.py:2964:36"), css_classes=["dim-label"], xalign=0, wrap=True)
        grid_path.attach(info_lbl, 1, row, 2, 1)
        
        box.append(grid_path)
        
        box.append(Gtk.Separator(margin_top=10, margin_bottom=10))

        # --- Section 3: Gestion des Dépôts (Liste) ---
        btn_list_repos = Gtk.Button(icon_name="view-list-symbolic")
        btn_list_repos.set_tooltip_text(t("widgets/control_panel.py:2972:43"))
        btn_list_repos.connect("clicked", self._list_active_repos)
        box.append(btn_list_repos)
        
        # Zone de log pour les repos
        scroll_repo_log = Gtk.ScrolledWindow(); scroll_repo_log.set_size_request(-1, 150)
        self.txt_repo_log = GtkSource.View()
        self.txt_repo_log.set_editable(False)
        self.txt_repo_log.set_monospace(True)
        self.txt_repo_log.set_show_line_numbers(True)
        apply_dark_source_scheme(self.txt_repo_log.get_buffer())
        scroll_repo_log.set_child(self.txt_repo_log)
        box.append(scroll_repo_log)
        
        return box

    def _list_active_repos(self, *_):
        repo_dir = self.entry_repo_dir.get_text().strip()
        self.terminal._log(tf("widgets/control_panel/system_packages.py:r:93:27", repo_dir))
        
        def _thread():
            try:
                # Si le chemin est différent de /etc/yum.repos.d, on utilise --repofrompath ou on liste les fichiers manuellement
                if repo_dir != "/etc/yum.repos.d":
                    # Pour une utilisation avancée, on pourrait lister les fichiers .repo dans ce dossier
                    import os
                    files = [f for f in os.listdir(repo_dir) if f.endswith('.repo')] if os.path.isdir(repo_dir) else []
                    GLib.idle_add(lambda: self.txt_repo_log.get_buffer().set_text(tf("widgets/control_panel.py:3000:84", repo_dir) + "\n".join(files)))
                else:
                    proc = subprocess.run(["dnf", "repolist", "enabled"], capture_output=True, text=True)
                    GLib.idle_add(lambda: self.txt_repo_log.get_buffer().set_text(proc.stdout))
            except Exception as e:
                GLib.idle_add(lambda: self.txt_repo_log.get_buffer().set_text(tf("widgets/control_panel.py:3005:80", e)))
                
        threading.Thread(target=_thread, daemon=True).start()

    def _search_dnf(self):
        query = self.entry_dnf_search.get_text().strip()
        if not query: return
        self.lbl_dnf_status.set_text(t("widgets/control_panel.py:3010:38"))
        while child := self.listbox_dnf.get_first_child(): self.listbox_dnf.remove(child)
        
        repo_arg = ""

        def thread():
            try:
                cmd = ["dnf", "search", query]
                if repo_arg: cmd.extend(repo_arg)
                proc = subprocess.run(cmd, capture_output=True, text=True)
                lines = proc.stdout.strip().split('\n')
                
                GLib.idle_add(lambda: self.lbl_dnf_status.set_text(tf("widgets/control_panel.py:3026:69", len(lines))))
                
                found = []
                for line in lines:
                    if ": " in line and not line.startswith("======") and not line.startswith("Nom"):
                        parts = line.split(": ", 1)
                        if len(parts) < 2: continue
                        found.append((parts[0].strip(), parts[1].strip()))
                # Widgets créés dans le thread principal uniquement (GTK n'est pas thread-safe).
                GLib.idle_add(self._fill_dnf_rows, found)

            except Exception as e:
                GLib.idle_add(lambda: self.lbl_dnf_status.set_text(tf("widgets/control_panel.py:3050:69", e)))
        threading.Thread(target=thread, daemon=True).start()

    def _fill_dnf_rows(self, found):
        """Construit les lignes de résultats DNF — appelé uniquement dans le thread principal (GLib.idle_add)."""
        while child := self.listbox_dnf.get_first_child():
            self.listbox_dnf.remove(child)
        for name, desc in found:
            row = Gtk.ListBoxRow()
            b = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10); set_margins(b, 8)

            lbl_name = Gtk.Label(label=name, xalign=0, css_classes=["heading"])
            lbl_desc = Gtk.Label(label=desc, xalign=0, css_classes=["dim-label"]); lbl_desc.set_ellipsize(Pango.EllipsizeMode.END); lbl_desc.set_max_width_chars(40)

            # Boutons d'action spécifiques
            btn_inst = Gtk.Button(icon_name="system-software-install-symbolic"); btn_inst.add_css_class("suggested-action"); btn_inst.connect("clicked", lambda _, n=name: self._dnf_action("install", n))
            btn_inst.set_tooltip_text(t("widgets/control_panel.py:3040:53"))
            btn_dl = Gtk.Button(icon_name="folder-download-symbolic"); btn_dl.add_css_class("ctrl-btn"); btn_dl.connect("clicked", lambda _, n=name: self._dnf_action("download", n))
            btn_dl.set_tooltip_text(t("widgets/control_panel.py:3041:51"))

            info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2); info.append(lbl_name); info.append(lbl_desc)
            info.set_hexpand(True); info.add_css_class("tbl-cell")
            b.append(info); b.append(Gtk.Box(spacing=6, css_classes=["tbl-cell"])); b.get_last_child().append(btn_dl); b.get_last_child().append(btn_inst)
            row.set_child(b)
            self.listbox_dnf.append(row)
        return False

    def _dnf_action(self, action, package_name):
        dest = self.entry_dnf_dest.get_text().strip()
        if action == "download" and not os.path.isdir(dest):
            return self.show_toast(t("widgets/control_panel/system_packages.py:157:36"))
            
        self.terminal._log(f"▶ DNF {action} {package_name}...")
        
        def thread():
            try:
                if action == "install":
                    # Installation standard
                    cmd = f"sudo dnf install -y {shlex.quote(package_name)}"
                elif action == "download":
                    # Téléchargement intelligent : Récupère la liste des dépendances puis télécharge tout
                    # 1. Obtenir la liste des paquets nécessaires (nom.arch)
                    resolve_cmd = f"dnf repoquery --requires --resolve {shlex.quote(package_name)} 2>/dev/null | sort -u"
                    # Ajout du paquet lui-même
                    full_resolve_cmd = f"(echo {shlex.quote(package_name)}; {resolve_cmd}) | sort -u"
                    
                    proc_resolve = subprocess.run(full_resolve_cmd, shell=True, capture_output=True, text=True)
                    if proc_resolve.returncode == 0:
                        pkg_list = " ".join(proc_resolve.stdout.strip().split('\n'))
                        if pkg_list:
                            download_cmd = f"dnf download --destdir={shlex.quote(str(dest))} {' '.join(shlex.quote(x) for x in pkg_list.split())}"
                            self.terminal._log(tf("widgets/control_panel/system_packages.py:r:189:47", len(pkg_list.split()), dest))
                            proc_dl = subprocess.run(download_cmd, shell=True, capture_output=True, text=True)
                            output = proc_dl.stderr + proc_dl.stdout
                            GLib.idle_add(lambda o=output: self.terminal._log(o))
                            if proc_dl.returncode == 0:
                                GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:184:72", dest)))
                            else:
                                GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_packages.py:185:71")))
                        else:
                            GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_packages.py:187:67")))
                    else:
                        GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_packages.py:189:63")))
                    return # Fin du cas download

                # Cas install standard
                proc = self._shell_run(cmd)
                GLib.idle_add(lambda: self.terminal._log(proc.stdout + proc.stderr))
                if proc.returncode == 0:
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:197:60", action)))
                else: 
                    GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_packages.py:198:59")))
                    
            except Exception as e: 
                GLib.idle_add(lambda: self.terminal._log(f"❌ {e}"))
        threading.Thread(target=thread, daemon=True).start()

    # ─── 5. GESTION PIP AMÉLIORÉE ──────────────────────────────────────────────
    def _build_pip_page(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 16)
        
        env_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        env_box.append(Gtk.Label(label=t("widgets/control_panel.py:3108:40"), xalign=0))
        self.combo_pip_env = Gtk.ComboBoxText()
        self._pip_env_refresh()   # « système » + le venv du projet s'il existe (il étend le système)
        env_box.append(self.combo_pip_env)
        
        btn_ref = Gtk.Button(icon_name="view-list-symbolic"); btn_ref.connect("clicked", lambda *_: self._list_pip_packages())
        btn_ref.set_tooltip_text(t("widgets/control_panel.py:3116:36"))
        env_box.append(btn_ref)
        btn_export_pip = Gtk.Button( icon_name="text-x-generic-symbolic"); btn_export_pip.connect("clicked", self._export_pip_pdf); env_box.append(btn_export_pip)
        btn_export_pip.set_tooltip_text(t("widgets/control_panel/system_packages.py:222:41"))
        btn_export_pip_txt = Gtk.Button(icon_name="document-save-symbolic", tooltip_text=t("widgets/control_panel/system_packages.py:txt:pip")); btn_export_pip_txt.connect("clicked", lambda *_: self._export_pip_pdf(txt=True)); env_box.append(btn_export_pip_txt)
        box.append(env_box)
        
        # Destination pour download
        dest_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        dest_box.append(Gtk.Label(label=t("widgets/control_panel.py:3122:41"), xalign=0))
        self.entry_pip_dest = Gtk.Entry()
        self.entry_pip_dest.set_text(str(work_subdir("downloads", "pip_packages")))
        self.entry_pip_dest.set_hexpand(True)
        btn_browse_pip = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=t("widgets/control_panel/system_packages.py:231:84")); btn_browse_pip.connect("clicked", lambda *_: self._browse_folder(t("widgets/control_panel/system_packages.py:r:243:203"), self.entry_pip_dest))
        dest_box.append(self.entry_pip_dest); dest_box.append(btn_browse_pip)
        box.append(dest_box)

        action_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.entry_pip_pkg = Gtk.Entry(); self.entry_pip_pkg.set_placeholder_text(t("widgets/control_panel.py:3131:83")); self.entry_pip_pkg.set_hexpand(True)
        
        btn_inst = Gtk.Button( css_classes=["suggested-action"], icon_name="system-software-install-symbolic"); btn_inst.connect("clicked", lambda *_: self._pip_action("install"))
        btn_inst.set_tooltip_text(t("widgets/control_panel.py:3133:37"))
        btn_dl = Gtk.Button(icon_name="folder-download-symbolic"); btn_dl.connect("clicked", lambda *_: self._pip_action("download"))
        btn_dl.set_tooltip_text(t("widgets/control_panel.py:3134:35"))
        btn_uninst = Gtk.Button( css_classes=["destructive-action"], icon_name="user-trash-symbolic"); btn_uninst.connect("clicked", lambda *_: self._pip_action("uninstall"))
        btn_uninst.set_tooltip_text(t("widgets/control_panel.py:3135:39"))
        
        action_box.append(self.entry_pip_pkg); action_box.append(btn_dl); action_box.append(btn_inst); action_box.append(btn_uninst)
        box.append(action_box)
        
        scroll = Gtk.ScrolledWindow(); scroll.set_vexpand(True)
        self.listbox_pip = Gtk.ListBox(); self.listbox_pip.set_selection_mode(Gtk.SelectionMode.NONE)
        scroll.set_child(self.listbox_pip)
        box.append(scroll)
        
        GLib.idle_add(self._list_pip_packages)
        return box

    def _pip_env_refresh(self, choisir_venv=False):
        """Entrées du sélecteur d'environnement : le système, et « Venv: <nom> » dès que le venv du projet est complet (réglage venv_name). La
        sélection est conservée ; `choisir_venv` (venv qui vient d'être créé) bascule dessus."""
        combo = getattr(self, "combo_pip_env", None)
        if combo is None: return False
        from ... import venv_projet
        d = self._venv_dir()
        present = bool(d and venv_projet.est_complet(d))
        avant = combo.get_active()
        avait_venv = len(combo.get_model()) > 1   # « système » n'est un choix de la personne que si le venv était proposé
        combo.remove_all()
        combo.append_text(t("widgets/control_panel/system_packages.py:g:214:39"))
        if present: combo.append_text(f"Venv: {d.name}")
        combo.set_active(1 if present and (choisir_venv or not avait_venv or avant == 1) else 0)
        return False

    def _list_pip_packages(self):
        """Liste les paquets pip installés"""
        self._pip_env_refresh()   # le venv a pu être créé/supprimé depuis
        # Nettoyer la liste actuelle
        while child := self.listbox_pip.get_first_child():
            self.listbox_pip.remove(child)
        
        def thread():
            try:
                # Utiliser le préfixe correct (système ou venv)
                proc = self._pip_list_json(self._get_pip_cmd_prefix())
                if proc.returncode == 0:
                    # Le thread ne fait que lire/trier les données : GTK n'est PAS thread-safe,
                    # tous les widgets sont créés dans le thread principal (_fill_pip_rows).
                    packages = sorted(json.loads(proc.stdout), key=lambda x: x['name'].lower())
                    GLib.idle_add(self._fill_pip_rows, packages)
                else:
                    GLib.idle_add(lambda: self.terminal._log(tf("widgets/control_panel/system_packages.py:r:284:61", proc.stderr)))
            except Exception as e:
                GLib.idle_add(lambda: self.terminal._log(tf("ui.068", e)))
        
        threading.Thread(target=thread, daemon=True).start()

    def _fill_pip_rows(self, packages):
        """Construit les lignes de la liste pip — appelé uniquement dans le thread principal (GLib.idle_add)."""
        while child := self.listbox_pip.get_first_child():  # évite les doublons si deux listages se chevauchent
            self.listbox_pip.remove(child)
        for pkg in packages:
            row = Gtk.ListBoxRow()
            b = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
            set_margins(b, 6)

            lbl_name = Gtk.Label(label=pkg['name'], xalign=0, css_classes=["heading"])
            lbl_ver = Gtk.Label(label=f"v{pkg['version']}", xalign=0, css_classes=["dim-label"])

            btn_up = Gtk.Button(icon_name="go-up-symbolic")
            btn_up.set_tooltip_text(t("widgets/control_panel.py:3172:51"))
            btn_up.connect("clicked", lambda _, n=pkg['name']: self._pip_action("install", n))

            btn_del = Gtk.Button(icon_name="user-trash-symbolic", tooltip_text=t("widgets/control_panel/system_packages.py:281:92"))
            btn_del.add_css_class("destructive-action")
            btn_del.connect("clicked", lambda _, n=pkg['name']: self._pip_action("uninstall", n))

            lbl_name.set_hexpand(True); lbl_name.add_css_class("tbl-cell")
            lbl_ver.set_width_chars(14); lbl_ver.add_css_class("tbl-cell")
            acts = Gtk.Box(spacing=6, css_classes=["tbl-cell"]); acts.append(btn_up); acts.append(btn_del)
            b.append(lbl_name); b.append(lbl_ver); b.append(acts)

            row.set_child(b)
            self.listbox_pip.append(row)
        return False

    def _pip_list_json(self, prefix):
        """Paquets pip installés (JSON) pour le préfixe pip donné — partagé par la liste et l'export PDF."""
        return subprocess.run(prefix + ["list", "--format=json"], capture_output=True, text=True)

    def _get_pip_cmd_prefix(self):
        """Retourne la commande pip appropriée (système ou venv)"""
        from ... import venv_projet
        d = self._venv_dir()
        if self.combo_pip_env.get_active() == 1 and d and venv_projet.est_complet(d):
            venv_projet.etendre_systeme(d)   # le venv étend le système : ses paquets s'ajoutent à ceux du système
            pip_path = venv_projet.pip_venv(d)
            if pip_path:
                return [str(pip_path)]
        return ["pip3"]

    def _pip_action(self, action, package_name=None):
        pkg = package_name or self.entry_pip_pkg.get_text().strip()
        if not pkg: return self.show_toast(t("widgets/control_panel/system_packages.py:315:44"))
        
        cmd_prefix = self._get_pip_cmd_prefix()
        dest = self.entry_pip_dest.get_text().strip()
        
        if action == "download":
            os.makedirs(dest, exist_ok=True)
            cmd = cmd_prefix + ["download", "-d", dest, pkg]
        elif action == "install":
            cmd = cmd_prefix + ["install", "--upgrade", pkg]
        else: # uninstall
            cmd = cmd_prefix + ["uninstall", "-y", pkg]
            
        self.terminal._log(f"▶ {' '.join(cmd)}")
        
        def thread():
            try:
                proc = subprocess.run(cmd, capture_output=True, text=True)
                GLib.idle_add(lambda: self.terminal._log(proc.stdout + proc.stderr))
                if proc.returncode == 0:
                    msg = tf("widgets/control_panel/system_packages.py:r:355:26", action)
                    if action == "download": msg += tf("widgets/control_panel/system_packages.py:v:356:52", dest)
                    GLib.idle_add(lambda: self.show_toast(msg))
                    if action != "download": GLib.idle_add(self._list_pip_packages)
                else: 
                    GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:341:60", proc.stderr[:100])))
            except Exception as e: 
                GLib.idle_add(lambda: self.terminal._log(f"❌ {e}"))
        threading.Thread(target=thread, daemon=True).start()

    # ─── Export PDF (DNF / pip) : un seul helper reportlab ─────────────
    def _export_pdf_report(self, title, sections, default_name):
        """sections : [(titre, en-têtes ou None, lignes)] ; choix du fichier via Gtk.FileDialog."""
        try:
            from reportlab.lib import colors, pagesizes, styles
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Table, TableStyle
            from xml.sax.saxutils import escape
        except ImportError:
            return self.show_toast(t("widgets/control_panel/system_packages.py:353:36"))
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if not gfile: return
                st = styles.getSampleStyleSheet(); story = [Paragraph(escape(title), st["Title"])]
                for heading, headers, rows in sections:
                    tbl = Table(([list(headers)] if headers else []) + [list(r) for r in rows], repeatRows=1 if headers else 0,
                                style=TableStyle([("GRID", (0, 0), (-1, -1), 0.25, colors.grey), ("FONTSIZE", (0, 0), (-1, -1), 8)]))
                    story += [Paragraph(escape(heading), st["Heading2"]), tbl]
                SimpleDocTemplate(gfile.get_path(), pagesize=pagesizes.A4).build(story)
                self.show_toast(tf("widgets/control_panel/system_packages.py:365:34", gfile.get_path()))
            except Exception as ex: self.terminal._log(tf("ui.066", ex))
        d = Gtk.FileDialog(title=t("widgets/control_panel/system_packages.py:366:34")); d.set_initial_name(default_name); start_in_work_dir(d, "exports", "rapports"); d.save(self.get_root(), None, self._retracting(_cb))

    def _export_txt_report(self, title, sections, default_name):
        """Même contenu que le PDF, en fichier texte UTF-8 (colonnes séparées par des tabulations)."""
        def _cb(dialog, result):
            try:
                gfile = dialog.save_finish(result)
                if not gfile: return
                out = [title, "=" * len(title)]
                for heading, headers, rows in sections:
                    out += ["", heading, "-" * len(heading)]
                    out += ["\t".join(r) for r in ([list(headers)] if headers else []) + [list(r) for r in rows]] if headers else [c for r in rows for c in r]
                Path(gfile.get_path()).write_text("\n".join(out) + "\n", encoding="utf-8")
                self.show_toast(tf("widgets/control_panel/system_packages.py:txt:ok", gfile.get_path()))
            except Exception as ex: self.terminal._log(tf("ui.067", ex))
        d = Gtk.FileDialog(title=t("widgets/control_panel/system_packages.py:txt:title")); d.set_initial_name(default_name); start_in_work_dir(d, "exports", "rapports"); d.save(self.get_root(), None, self._retracting(_cb))

    def _export_report(self, title, sections, base_name, txt=False):
        """Aiguille vers l'export texte ou PDF (base_name sans extension)."""
        if txt: return self._export_txt_report(title, sections, base_name + ".txt")
        return self._export_pdf_report(title, sections, base_name + ".pdf")

    def _export_dnf_pdf(self, *_, txt=False):
        """Exporte en PDF la liste complète des paquets DNF installés (installés uniquement)."""
        qf = "%{name}\t%{evr}\t%{arch}\n"
        def thread():
            for cmd in (["dnf", "repoquery", "--installed", "-q", "--qf", qf], ["rpm", "-qa", "--qf", qf]):  # rpm : repli, même base
                try: proc = subprocess.run(cmd, capture_output=True, text=True)
                except OSError: continue
                rows = sorted(l.split("\t") for l in proc.stdout.splitlines() if l.count("\t") == 2)
                if proc.returncode == 0 and rows:
                    return GLib.idle_add(lambda: self._export_report(tf("widgets/control_panel/system_packages.py:r:417:69", len(rows)),
                                         [(t("widgets/control_panel/system_packages.py:v:418:43"), ("Nom", "Version", "Arch"), rows)], "paquets_dnf_installes", txt))
            GLib.idle_add(lambda: self.show_toast(t("widgets/control_panel/system_packages.py:379:51")))
        threading.Thread(target=thread, daemon=True).start()

    def _export_pip_pdf(self, *_, txt=False):
        """Exporte en PDF : modules natifs + bibliothèque standard du Python de l'environnement choisi, et modules pip installés."""
        self._retour_terminal()
        pref = self._get_pip_cmd_prefix(); py = str(Path(pref[0]).with_name("python")) if os.sep in pref[0] else "python3"
        def thread():
            try:
                ver, builtin, stdlib = json.loads(subprocess.run([py, "-c", "import sys,json;print(json.dumps([sys.version.split()[0],sorted(sys.builtin_module_names),sorted(getattr(sys,'stdlib_module_names',()))]))"], capture_output=True, text=True, check=True).stdout)
                proc = self._pip_list_json(pref)
                if proc.returncode != 0: raise RuntimeError(proc.stderr.strip())
                pkgs = sorted(((p["name"], p["version"]) for p in json.loads(proc.stdout)), key=lambda x: x[0].lower())
                cols = lambda l: [l[i:i + 4] for i in range(0, len(l), 4)]
                sections = [(tf("widgets/control_panel/system_packages.py:v:433:29", ver), None, cols(builtin)), (tf("widgets/control_panel/system_packages.py:v:433:120", ver), None, cols([m for m in stdlib if m not in builtin])),
                            (tf("widgets/control_panel/system_packages.py:v:434:29", len(pkgs)), ("Nom", "Version"), pkgs)]
                GLib.idle_add(lambda: self._export_report(f"Python {ver} — modules", sections, "modules_python", txt))
            except Exception as e: GLib.idle_add(lambda: self.terminal._log(tf("ui.069", e)))
        threading.Thread(target=thread, daemon=True).start()

    # Helper générique pour scripts système
    def _run_system_script(self, script, label):
        self.terminal._log(f"▶ {label}...")
        def thread():
            try:
                proc = self._shell_run(script)  # `sudo` du script -> root via sudo -n / pkexec (une seule authentification)
                GLib.idle_add(lambda: self.terminal._log(proc.stdout + proc.stderr))
                if proc.returncode == 0: GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:406:81", label)))
                else: GLib.idle_add(lambda: self.show_toast(tf("widgets/control_panel/system_packages.py:407:62", label)))
            except Exception as e: GLib.idle_add(lambda: self.terminal._log(f"❌ {e}"))
        threading.Thread(target=thread, daemon=True).start()

    def _browse_folder(self, title, entry):
        Gtk.FileDialog(title=title).select_folder(self.get_root(), None, lambda d, r: self._on_folder_selected_entry(d, r, entry))

    def _on_folder_selected_entry(self, dialog, result, entry):
        try:
            folder = dialog.select_folder_finish(result)
            if folder: entry.set_text(folder.get_path())
        except Exception as e:
            global_log(tf("widgets/control_panel/system_packages.py:log:459:23", type(e).__name__, e))
