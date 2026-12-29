"""postgres — PostgreSQL : init, sauvegarde, restauration, replication.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ...erreurs import signaler_erreur
from ...i18n import t
from ...i18n import t, tf
from ...ip_auto import est_auto, ip_disponible, reseau_24
import os, subprocess, threading, zipfile, tempfile, time
from pathlib import Path
from datetime import datetime
import gi
from ...i18n import t
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib
from ...database import save_config


class PostgresMixin:
    """Méthodes de ControlPanel : PostgreSQL : init, sauvegarde, restauration, replication."""

    # ... (Les méthodes PostgreSQL, Redis, NFS, Nginx, SSH, Venv restent inchangées pour la brièveté, mais sont incluses dans le fichier final) ...
    def _run_pg_initdb(self, *_):
        cfg = self.get_config()
        device = cfg.get("pg_device", "")
        mount_point = cfg.get("pg_mount_point", "/var/lib/pgsql/data")

        self.terminal._log(t("ui.045"))
        self.terminal._log(tf("ui.046", mount_point))

        def _thread():
            try:
                # 1. Création du dossier avec SUDO pour éviter les erreurs de permission
                GLib.idle_add(self.terminal._log, f"▶ sudo mkdir -p {mount_point}")
                self._sudo_run(["sudo", "mkdir", "-p", mount_point], check=True)
                
                # 2. Vérification du montage
                mount_check = subprocess.run(["mountpoint", "-q", mount_point], capture_output=True)
                if mount_check.returncode != 0:
                    if device:
                        GLib.idle_add(self.terminal._log, tf("ui2.080", device, mount_point))
                        self._sudo_run(["sudo", "mount", device, mount_point], check=True)
                    else:
                         GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:43:59"))
                else: 
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:45:54"))

                # 3. Initialisation si nécessaire
                pg_version_path = Path(mount_point) / "PG_VERSION"
                if not pg_version_path.exists():
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:50:54"))
                    # Donner les droits à postgres avec SUDO
                    self._sudo_run(["sudo", "chown", "-R", "postgres:postgres", mount_point], check=True)
                    self._sudo_run(["sudo", "chmod", "700", mount_point], check=True)
                    
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:55:54"))
                    self._sudo_run(["sudo", "-u", "postgres", "initdb", "-D", mount_point], check=True)
                else: 
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:58:54"))
                    # S'assurer que les droits sont bons même si déjà init
                    self._sudo_run(["sudo", "chown", "-R", "postgres:postgres", mount_point], check=True)

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:62:50"))
                status = self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", mount_point, "status"], capture_output=True)
                if status.returncode != 0:
                    self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", mount_point, "-l", str(Path(mount_point) / "pg_ctl.log"), "start"], check=True)
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:66:54"))
                else: 
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:68:54"))
                
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:70:47"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
                
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:74:50", e))
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:75:50"))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:76:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        
        threading.Thread(target=_thread, daemon=True).start()

    def _run_pg_creatdb(self, *_):
        cfg = self.get_config()
        db_name = cfg.get("pg_db_name", "ma_base")
        db_user = cfg.get("pg_db_user", "mon_user")
        db_password = cfg.get("pg_db_password", "mot_de_passe").replace("'", "''")
        self.terminal._log(t("widgets/control_panel/postgres.py:r:87:27"))
        
        def _thread():
            try:
                # Vérification utilisateur avec SUDO
                check_user = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", f"SELECT 1 FROM pg_roles WHERE rolname='{db_user}'"], capture_output=True, text=True).stdout.strip()
                
                if check_user != "1":
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:95:54", db_user))
                    self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", f"CREATE USER {db_user} WITH PASSWORD '{db_password}';"], check=True)
                else: 
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:98:54"))

                # Vérification base avec SUDO
                check_db = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", f"SELECT 1 FROM pg_database WHERE datname='{db_name}'"], capture_output=True, text=True).stdout.strip()
                
                if check_db != "1":
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:104:54", db_name))
                    self._sudo_run(["sudo", "-u", "postgres", "createdb", "-O", db_user, db_name], check=True)
                else: 
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:107:54"))

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:109:50"))
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", f"GRANT ALL PRIVILEGES ON DATABASE {db_name} TO {db_user};"], check=True)
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-d", db_name, "-c", f"GRANT USAGE, CREATE ON SCHEMA public TO {db_user};"], check=True)
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-d", db_name, "-c", f"ALTER SCHEMA public OWNER TO {db_user};"], check=True)
                
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:114:47"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
                
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:118:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:119:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        
        threading.Thread(target=_thread, daemon=True).start()

    def _run_pg_rundb(self, *_):
        cfg = self.get_config()
        device = cfg.get("pg_device", "")
        pgdata = cfg.get("pg_mount_point", "/var/lib/pgsql/data")
        bind_ip = cfg.get("pg_bind_ip", "")
        auto_ip = est_auto(bind_ip)   # défaut : suit l'adresse IP disponible (la valeur saisie à la main prime)
        ip_auto_val = ip_disponible() if auto_ip else ""
        # "*" = toutes les adresses IPv4 ET IPv6 ; "localhost" = 127.0.0.1 ET ::1.
        listen_addr = (f"localhost,{ip_auto_val}" if auto_ip else
                       "*" if bind_ip == "0.0.0.0" else ("localhost" if bind_ip == "127.0.0.1" else bind_ip))

        self.terminal._log(t("widgets/control_panel/postgres.py:r:136:27"))
        
        def _thread():
            try:
                # 1. Création du dossier avec SUDO (Correction du bug mkdir)
                GLib.idle_add(self.terminal._log, f"▶ sudo mkdir -p {pgdata}")
                self._sudo_run(["sudo", "mkdir", "-p", pgdata], check=True)
                
                # 2. Montage — uniquement si un périphérique dédié est explicitement
                # renseigné (système persistant : /var est déjà un dossier local, pas
                # besoin de montage par défaut).
                mount_check = subprocess.run(["mountpoint", "-q", pgdata], capture_output=True)
                if mount_check.returncode != 0:
                    if device:
                        GLib.idle_add(self.terminal._log, tf("ui2.081", device, pgdata))
                        self._sudo_run(["sudo", "mount", device, pgdata], check=True)
                    else:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:153:58"))
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:155:54"))

                # 3. Démarrage PostgreSQL
                status = self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "status"], capture_output=True)
                is_running = (status.returncode == 0)
                
                if not is_running:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:162:54"))
                    self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "-l", str(Path(pgdata) / "pg_ctl.log"), "start"], check=True)
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:165:54"))

                # 4. Configuration IP
                GLib.idle_add(self.terminal._log, tf("ui2.078", listen_addr))
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", f"ALTER SYSTEM SET listen_addresses = '{listen_addr}';"], check=True)
                
                if bind_ip == "0.0.0.0":
                    pg_hba_path = Path(pgdata) / "pg_hba.conf"
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:173:54"))
                    
                    # Lecture et modification sécurisée via sudo tee
                    hba_content = self._sudo_run(["sudo", "cat", str(pg_hba_path)], capture_output=True, text=True).stdout
                    
                    # Une règle par famille d'adresses : IPv4 (0.0.0.0/0) et IPv6 (::/0).
                    new_rules = []
                    if "0.0.0.0/0" not in hba_content:
                        new_rules.append("host    all             all             0.0.0.0/0               scram-sha-256")
                    if "::/0" not in hba_content:
                        new_rules.append("host    all             all             ::/0                    scram-sha-256")
                    if new_rules:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:185:58"))
                        rule = "\n# --- Ajouté automatiquement par Serena ---\n" + "\n".join(new_rules) + "\n"
                        self._sudo_run(["sudo", "tee", "-a", str(pg_hba_path)], input=rule, text=True, check=True)
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:188:58"))
                    else:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:190:58"))
                    
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:192:54"))
                    self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "-l", str(Path(pgdata) / "pg_ctl.log"), "restart", "-m", "fast"], check=True)
                
                elif auto_ip and not ip_auto_val.startswith("127."):
                    # Mode automatique : accès limité au réseau /24 de l'adresse disponible (jamais ouvert à tout Internet).
                    pg_hba_path = Path(pgdata) / "pg_hba.conf"
                    reseau = reseau_24(ip_auto_val)
                    hba_content = self._sudo_run(["sudo", "cat", str(pg_hba_path)], capture_output=True, text=True).stdout
                    if reseau not in hba_content:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:201:58", ip_auto_val, reseau))
                        rule = f"\n# --- Ajouté automatiquement par Serena (suit l'IP) ---\nhost    all             all             {reseau}               scram-sha-256\n"
                        self._sudo_run(["sudo", "tee", "-a", str(pg_hba_path)], input=rule, text=True, check=True)
                    self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "-l", str(Path(pgdata) / "pg_ctl.log"), "restart", "-m", "fast"], check=True)

                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:206:47"))
                GLib.idle_add(self.terminal._log, "=== READY ===")
                GLib.idle_add(self._set_dot, "postgresql", True)
                
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:211:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:212:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        
        fil = threading.Thread(target=_thread, daemon=True)
        fil.start()
        return fil

    def _run_pg_stopdb(self, *_):
        cfg = self.get_config()
        pgdata = cfg.get("pg_mount_point", "/var/lib/pgsql/data")
        self.terminal._log(t("widgets/control_panel/postgres.py:r:221:27"))
        def _thread():
            try:
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:224:50"))
                r = self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "stop", "-m", "fast"], capture_output=True, text=True, timeout=60)  # sudo -n puis pkexec --user postgres
                alive = self._pgrep_alive("-x", "postgres")
                GLib.idle_add(self._set_dot, "postgresql", alive)
                if alive:
                    GLib.idle_add(self.terminal._log, f"❌ PostgreSQL toujours actif : {(r.stderr or r.stdout or '').strip()[-300:]}")
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:230:51"))
                else:
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:232:51"))
                    GLib.idle_add(self.terminal._log, "=== STOPPED ===")
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:235:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:236:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")
        fil = threading.Thread(target=_thread, daemon=True)
        fil.start()
        return fil

    def _run_pg_backup(self, *_):
        cfg = self.get_config()
        db_name = cfg.get("pg_db_name", "ma_base")
        configured = (cfg.get("pg_backup_dir") or "").strip()
        from ...config import work_subdir
        backups_dir = Path(configured) if configured else work_subdir("backups", "postgres")
        self.terminal._log(tf("widgets/control_panel/postgres.py:r:246:27", db_name, backups_dir))

        def _thread():
            try:
                backups_dir.mkdir(parents=True, exist_ok=True)
                stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                sql_path = backups_dir / f"{db_name}_{stamp}.sql"
                zip_path = backups_dir / f"{db_name}_{stamp}.zip"

                GLib.idle_add(self.terminal._log, f"▶ pg_dump de « {db_name} »...")
                # sudo -u postgres : même utilisateur système que les autres
                # commandes PostgreSQL de ce panneau (Init, Créer DB, ...).
                result = self._sudo_run(
                    ["sudo", "-u", "postgres", "pg_dump", db_name],
                    capture_output=True, text=True,
                )
                if result.returncode != 0:
                    raise RuntimeError(result.stderr.strip() or t("widgets/control_panel/postgres.py:r:263:64"))
                sql_path.write_text(result.stdout, encoding="utf-8")

                GLib.idle_add(self.terminal._log, "▶ Compression en .zip...")
                with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                    zf.write(sql_path, arcname=sql_path.name)
                sql_path.unlink()  # on ne garde que le .zip, pas le .sql brut à côté

                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:271:50", zip_path))
                GLib.idle_add(self.show_toast, tf("widgets/control_panel/postgres.py:r:272:47", zip_path.name))
            except Exception as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:274:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:275:47"))

        threading.Thread(target=_thread, daemon=True).start()

    def _on_pg_backup_dir_changed(self, entry):
        cfg = self.get_config()
        cfg["pg_backup_dir"] = entry.get_text().strip()
        save_config(cfg)

    def _browse_pg_backup_dir(self, *_):
        Gtk.FileDialog(title=t("widgets/control_panel.py:3551:30")).select_folder(
            self.get_root(), None, self._retracting(self._on_pg_backup_dir_selected))

    def _on_pg_backup_dir_selected(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
        except Exception:
            return
        if not folder:
            return
        path = folder.get_path()
        self.entry_pg_backup_dir.set_text(path)  # déclenche _on_pg_backup_dir_changed via "changed"

    def _on_pg_auto_backup_toggled(self, switch, state):
        cfg = self.get_config()
        cfg["pg_auto_backup_enabled"] = state
        save_config(cfg)
        self._pg_last_auto_backup = time.time()  # repart de zéro à l'activation
        return False  # laisse GTK appliquer l'état visuel du switch normalement

    def _on_pg_auto_backup_interval_changed(self, spin):
        cfg = self.get_config()
        cfg["pg_auto_backup_interval_min"] = int(spin.get_value())
        save_config(cfg)

    def _pg_auto_backup_tick(self):
        """Rappelée par GLib toutes les 60s (voir __init__). Ne bloque jamais :
        se contente de vérifier l'horloge, et _run_pg_backup() lance elle-même
        son propre thread pour le pg_dump + la compression .zip."""
        cfg = self.get_config()
        if cfg.get("pg_auto_backup_enabled", False):
            interval_s = max(1, int(cfg.get("pg_auto_backup_interval_min", 60))) * 60
            if time.time() - self._pg_last_auto_backup >= interval_s:
                self._pg_last_auto_backup = time.time()
                self.terminal._log(t("ui.052"))
                self._run_pg_backup()
        return True  # continue de se réarmer indéfiniment

    def _run_pg_restore(self, *_):
        Gtk.FileDialog(title=t("widgets/control_panel.py:3590:30")).open(self.get_root(), None, self._retracting(self._on_pg_restore_selected))

    def _on_pg_restore_selected(self, dialog, result):
        try:
            file = dialog.open_finish(result)
        except Exception as e:
            self.terminal._log(tf("widgets/control_panel/postgres.py:r:330:31", e))
            return
        if not file:
            return
        archive_path = Path(file.get_path())

        cfg = self.get_config()
        db_name = cfg.get("pg_db_name", "ma_base")

        # Restaurer écrase les données existantes : confirmation obligatoire,
        # même schéma que pour "Tuer un processus" plus haut dans ce fichier.
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=tf("widgets/control_panel/postgres.py:315:22", db_name),
            body=tf("widgets/control_panel/postgres.py:g:339:17", db_name, archive_path.name),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/postgres.py:g:342:35"))
        dlg.add_response("restore", t("ui.047"))
        dlg.set_response_appearance("restore", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "restore":
                self._do_pg_restore(archive_path, db_name)

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_pg_restore(self, archive_path: Path, db_name: str):
        cfg = self.get_config()
        db_user = cfg.get("pg_db_user", "mon_user")
        self.terminal._log(tf("ui.048", db_name, archive_path.name))

        def _thread():
            try:
                with tempfile.TemporaryDirectory() as tmp_dir:
                    GLib.idle_add(self.terminal._log, "▶ Extraction de l'archive...")
                    with zipfile.ZipFile(archive_path, "r") as zf:
                        sql_names = [n for n in zf.namelist() if n.endswith(".sql")]
                        if not sql_names:
                            raise RuntimeError(t("widgets/control_panel/postgres.py:r:373:47"))
                        zf.extractall(path=tmp_dir)
                        sql_file = Path(tmp_dir) / sql_names[0]

                    # On repart d'une base vide avant de rejouer le dump, pour
                    # éviter les conflits avec les données déjà présentes.
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:379:54", db_name))
                    self._sudo_run(["sudo", "-u", "postgres", "dropdb", "--if-exists", db_name], check=True)
                    self._sudo_run(["sudo", "-u", "postgres", "createdb", "-O", db_user, db_name], check=True)

                    GLib.idle_add(self.terminal._log, t("ui2.079"))
                    result = self._sudo_run(
                        ["sudo", "-u", "postgres", "psql", "-d", db_name, "-f", str(sql_file)],
                        capture_output=True, text=True,
                    )
                    if result.returncode != 0:
                        raise RuntimeError(result.stderr.strip() or t("widgets/control_panel/postgres.py:r:389:68"))

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:391:50"))
                GLib.idle_add(self.show_toast, tf("widgets/control_panel/postgres.py:r:392:47", db_name))
            except Exception as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:394:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:395:47"))

        threading.Thread(target=_thread, daemon=True).start()

    def _run_pg_reset(self, *_):
        cfg = self.get_config()
        db_name = cfg.get("pg_db_name", "ma_base")

        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=tf("widgets/control_panel/postgres.py:377:22", db_name),
            body=tf("widgets/control_panel/postgres.py:g:402:17", db_name),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/postgres.py:g:404:35"))
        dlg.add_response("reset", t("widgets/control_panel/postgres.py:g:408:34"))
        dlg.set_response_appearance("reset", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "reset":
                self._do_pg_reset(db_name)

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_pg_reset(self, db_name: str):
        cfg = self.get_config()
        db_user = cfg.get("pg_db_user", "mon_user")
        self.terminal._log(tf("widgets/control_panel/postgres.py:r:426:27", db_name))

        def _thread():
            try:
                GLib.idle_add(self.terminal._log, f"▶ Suppression de « {db_name} »...")
                self._sudo_run(["sudo", "-u", "postgres", "dropdb", "--if-exists", db_name], check=True)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:432:50", db_name))
                self._sudo_run(["sudo", "-u", "postgres", "createdb", "-O", db_user, db_name], check=True)
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:434:50"))
                GLib.idle_add(self.show_toast, tf("widgets/control_panel/postgres.py:r:435:47", db_name))
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:437:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:438:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _run_pg_setup_primary(self, *_):
        """Configure CE serveur PostgreSQL comme serveur principal pour la réplication
        continue en streaming : archive_mode/archive_command, rôle et slot de
        réplication, règle pg_hba.conf si le mode réseau est actif, puis redémarre
        (archive_mode/wal_level ne s'appliquent qu'au redémarrage)."""
        cfg = self.get_config()
        pgdata = cfg.get("pg_mount_point", "/var/lib/pgsql/data")
        archive_dir = cfg.get("pg_wal_archive_dir", "/var/lib/pgsql/wal_archive")
        repl_user = cfg.get("pg_repl_user", "replicator")
        repl_password = cfg.get("pg_repl_password", "").replace("'", "''")
        repl_slot = cfg.get("pg_repl_slot", "gscode_slot")
        bind_ip = cfg.get("pg_bind_ip", "127.0.0.1")

        self.terminal._log(t("widgets/control_panel/postgres.py:r:457:27"))

        def _thread():
            try:
                GLib.idle_add(self.terminal._log, f"▶ sudo mkdir -p {archive_dir}")
                self._sudo_run(["sudo", "mkdir", "-p", archive_dir], check=True)
                self._sudo_run(["sudo", "chown", "-R", "postgres:postgres", archive_dir], check=True)

                GLib.idle_add(self.terminal._log, "▶ Activation de wal_level / archive_mode / archive_command...")
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", "ALTER SYSTEM SET wal_level = 'replica';"], check=True)
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", "ALTER SYSTEM SET archive_mode = 'on';"], check=True)
                archive_cmd = f"test ! -f {archive_dir}/%f && cp %p {archive_dir}/%f"
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", f"ALTER SYSTEM SET archive_command = '{archive_cmd}';"], check=True)
                self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", "ALTER SYSTEM SET max_wal_senders = 10;"], check=True)

                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:472:50", repl_user))
                check_user = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", f"SELECT 1 FROM pg_roles WHERE rolname='{repl_user}'"], capture_output=True, text=True).stdout.strip()
                if check_user != "1":
                    self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", f"CREATE ROLE {repl_user} WITH REPLICATION LOGIN PASSWORD '{repl_password}';"], check=True)
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:477:54"))
                    self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", f"ALTER ROLE {repl_user} WITH REPLICATION LOGIN PASSWORD '{repl_password}';"], check=True)

                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:480:50", repl_slot))
                check_slot = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", f"SELECT 1 FROM pg_replication_slots WHERE slot_name='{repl_slot}'"], capture_output=True, text=True).stdout.strip()
                if check_slot != "1":
                    self._sudo_run(["sudo", "-u", "postgres", "psql", "-c", f"SELECT pg_create_physical_replication_slot('{repl_slot}');"], check=True)
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:485:54"))

                if bind_ip == "0.0.0.0":
                    pg_hba_path = Path(pgdata) / "pg_hba.conf"
                    hba_content = self._sudo_run(["sudo", "cat", str(pg_hba_path)], capture_output=True, text=True).stdout
                    if "replication" not in hba_content:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:491:58"))
                        rule = f"\n# --- Réplication ajoutée automatiquement par Serena ---\nhost    replication     {repl_user}     0.0.0.0/0               scram-sha-256\nhost    replication     {repl_user}     ::/0                    scram-sha-256\n"
                        self._sudo_run(["sudo", "tee", "-a", str(pg_hba_path)], input=rule, text=True, check=True)
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:494:58"))
                    else:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:496:58"))

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:498:50"))
                self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "-l", str(Path(pgdata) / "pg_ctl.log"), "restart", "-m", "fast"], check=True)

                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:501:47"))
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:502:50"))
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:504:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:505:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _run_pg_setup_standby(self, *_):
        """Transforme CE serveur en serveur redondant (standby) : efface le dossier
        de données local, exécute pg_basebackup depuis le serveur principal, écrit
        standby.signal + primary_conninfo, puis démarre l'instance en réplication."""
        cfg = self.get_config()
        pgdata = cfg.get("pg_mount_point", "/var/lib/pgsql/data")
        primary_host = cfg.get("pg_primary_host", "")
        if not primary_host:
            self.show_toast(t("widgets/control_panel/postgres.py:491:29"))
            return

        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel/postgres.py:496:21"),
            body=tf("widgets/control_panel/postgres.py:g:523:17", pgdata, primary_host),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/postgres.py:g:523:35"))
        dlg.add_response("standby", t("ui.049"))
        dlg.set_response_appearance("standby", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "standby":
                self._do_pg_setup_standby()

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_pg_setup_standby(self):
        cfg = self.get_config()
        pgdata = cfg.get("pg_mount_point", "/var/lib/pgsql/data")
        primary_host = cfg.get("pg_primary_host", "")
        primary_port = cfg.get("pg_primary_port", "5432")
        repl_user = cfg.get("pg_repl_user", "replicator")
        repl_password = cfg.get("pg_repl_password", "")
        repl_slot = cfg.get("pg_repl_slot", "gscode_slot")

        self.terminal._log(tf("widgets/control_panel/postgres.py:r:551:27", primary_host))

        def _thread():
            try:
                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:555:50"))
                self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "stop", "-m", "fast"], capture_output=True)

                GLib.idle_add(self.terminal._log, f"▶ Nettoyage de {pgdata}...")
                self._sudo_run(["sudo", "rm", "-rf", pgdata], check=True)
                self._sudo_run(["sudo", "mkdir", "-p", pgdata], check=True)
                self._sudo_run(["sudo", "chown", "-R", "postgres:postgres", pgdata], check=True)
                self._sudo_run(["sudo", "chmod", "700", pgdata], check=True)

                GLib.idle_add(self.terminal._log, f"▶ pg_basebackup depuis {primary_host}:{primary_port} (slot « {repl_slot} »)...")
                env = os.environ.copy()
                env["PGPASSWORD"] = repl_password
                self._sudo_run(
                    ["sudo", "-u", "postgres", "env", f"PGPASSWORD={repl_password}",
                     "pg_basebackup", "-h", primary_host, "-p", str(primary_port), "-U", repl_user,
                     "-D", pgdata, "-Fp", "-Xs", "-P", "--slot", repl_slot],
                    check=True, capture_output=True, text=True,
                )

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:574:50"))
                conninfo = (f"host={primary_host} port={primary_port} user={repl_user} "
                            f"password={repl_password} application_name=gscode_standby")
                extra_conf = f"primary_conninfo = '{conninfo}'\nprimary_slot_name = '{repl_slot}'\n"
                self._sudo_run(["sudo", "tee", "-a", str(Path(pgdata) / "postgresql.auto.conf")], input=extra_conf, text=True, check=True)
                self._sudo_run(["sudo", "-u", "postgres", "touch", str(Path(pgdata) / "standby.signal")], check=True)
                self._sudo_run(["sudo", "chown", "-R", "postgres:postgres", pgdata], check=True)

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:582:50"))
                self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "-l", str(Path(pgdata) / "pg_ctl.log"), "start"], check=True)

                check = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", "SELECT pg_is_in_recovery();"], capture_output=True, text=True).stdout.strip()
                if check == "t":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:587:54"))
                else:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:589:54", check))

                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:591:47"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
                GLib.idle_add(self._set_dot, "postgresql", True)
            except subprocess.CalledProcessError as e:
                err = getattr(e, "stderr", None) or str(e)
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:596:50", err))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:597:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _run_pg_promote(self, *_):
        """Bascule manuelle (failover) : promeut CE serveur standby en nouveau
        serveur principal. Aucune bascule automatique n'est faite par l'app —
        c'est à l'utilisateur de déclencher ce bouton quand le principal tombe,
        puis de rediriger les autres standbys/applications vers ce serveur."""
        cfg = self.get_config()
        pgdata = cfg.get("pg_mount_point", "/var/lib/pgsql/data")

        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel/postgres.py:586:21"),
            body=t("widgets/control_panel/postgres.py:588:17"),
        )
        self._arm_dialog(dlg)
        dlg.add_response("cancel", t("widgets/control_panel/postgres.py:g:612:35"))
        dlg.add_response("promote", t("ui.050"))
        dlg.set_response_appearance("promote", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")

        def on_resp(d, response):
            d.close()
            if response == "promote":
                self._do_pg_promote(pgdata)

        dlg.connect("response", on_resp)
        dlg.present()

    def _do_pg_promote(self, pgdata: str):
        self.terminal._log(t("widgets/control_panel/postgres.py:r:632:27"))

        def _thread():
            try:
                check = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", "SELECT pg_is_in_recovery();"], capture_output=True, text=True).stdout.strip()
                if check != "t":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:638:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:639:51"))
                    return

                GLib.idle_add(self.terminal._log, "▶ pg_ctl promote...")
                self._sudo_run(["sudo", "-u", "postgres", "pg_ctl", "-D", pgdata, "promote"], check=True)

                GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:645:50"))
                for _ in range(20):
                    time.sleep(1)
                    still = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", "SELECT pg_is_in_recovery();"], capture_output=True, text=True).stdout.strip()
                    if still == "f":
                        break

                final = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", "SELECT pg_is_in_recovery();"], capture_output=True, text=True).stdout.strip()
                if final == "f":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:654:54"))
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:655:54"))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:656:51"))
                    GLib.idle_add(self._set_dot, "postgresql", True)
                else:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:659:54", final))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:660:51"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
            except subprocess.CalledProcessError as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:663:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/postgres.py:r:664:47"))
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()

    def _show_pg_connection_info(self, *_):
        """Affiche dans le terminal les informations de connexion réplication
        PostgreSQL actuellement configurées (Settings → PostgreSQL / Réplication
        continue) : l'adresse d'écoute de CETTE instance (à communiquer à un
        serveur redondant) et l'hôte principal que CETTE instance utiliserait
        si elle est elle-même configurée en standby. Ces champs acceptent
        n'importe quel serveur PostgreSQL réel (protocole streaming standard :
        pg_basebackup + réplication physique) — IP, nom de domaine, port non
        standard — pas nécessairement une autre installation de Gykhamine
        Studio."""
        cfg = self.get_config()
        bind_ip = cfg.get("pg_bind_ip", "127.0.0.1") or "127.0.0.1"
        own_addr = t("widgets/control_panel/postgres.py:r:682:19") if bind_ip == "0.0.0.0" else bind_ip
        repl_user = cfg.get("pg_repl_user", "replicator") or "replicator"
        repl_slot = cfg.get("pg_repl_slot", "gscode_slot") or "gscode_slot"
        primary_host = (cfg.get("pg_primary_host", "") or "").strip() or t("widgets/control_panel/postgres.py:r:685:73")
        primary_port = cfg.get("pg_primary_port", "5432") or "5432"
        self.terminal._log(t("ui.051"))
        self.terminal._log(tf("widgets/control_panel/postgres.py:r:688:27", own_addr))
        self.terminal._log(tf("widgets/control_panel/postgres.py:r:689:27", repl_user, repl_slot))
        self.terminal._log(tf("widgets/control_panel/postgres.py:r:690:27", primary_host, primary_port))
        self.terminal._log(t("widgets/control_panel/postgres.py:r:691:27"))
        self.terminal._log("=== OK ===")

    def _run_pg_repl_status(self, *_):
        """État de réplication à la demande (pas de sonde en tâche de fond) :
        indique si CE serveur est principal ou standby, avec un statut résumé
        coloré (🟢/🟠/🔴/⚠️), et le détail (retard, standbys connectés, slots).
        Important : pg_is_in_recovery() = false signifie seulement « pas en
        recovery » — après une promotion ce n'est PAS à lui seul la preuve
        d'un principal sain (pas de vérification de split-brain possible
        depuis ce seul serveur), c'est pourquoi le statut principal se base
        aussi sur l'état réel des slots/standbys connectés."""
        LAG_WARN_SECONDS = 10  # au-delà, on affiche 🟠 (retard) plutôt que 🟢 (OK)
        self.terminal._log(t("widgets/control_panel/postgres.py:r:704:27"))

        def _thread():
            try:
                mode = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", "SELECT pg_is_in_recovery();"], capture_output=True, text=True).stdout.strip()
                if mode == "t":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:710:54"))

                    receiver = self._sudo_run(
                        ["sudo", "-u", "postgres", "psql", "-tAc", "SELECT count(*) FROM pg_stat_wal_receiver;"],
                        capture_output=True, text=True,
                    ).stdout.strip()
                    connected = receiver not in ("", "0")

                    lag_raw = self._sudo_run(
                        ["sudo", "-u", "postgres", "psql", "-tAc",
                         "SELECT COALESCE(EXTRACT(EPOCH FROM (now() - pg_last_xact_replay_timestamp()))::int, -1);"],
                        capture_output=True, text=True,
                    ).stdout.strip()
                    try:
                        lag = int(lag_raw)
                    except ValueError:
                        lag = -1

                    if not connected:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:729:58"))
                    elif lag < 0:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:731:58"))
                    elif lag > LAG_WARN_SECONDS:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:733:58", lag))
                    else:
                        GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:735:58", lag))

                    recv = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", "SELECT pg_last_wal_receive_lsn();"], capture_output=True, text=True).stdout.strip()
                    replay = self._sudo_run(["sudo", "-u", "postgres", "psql", "-tAc", "SELECT pg_last_wal_replay_lsn();"], capture_output=True, text=True).stdout.strip()
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:739:54", recv, replay))

                elif mode == "f":
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:742:54"))

                    repl = self._sudo_run(
                        ["sudo", "-u", "postgres", "psql", "-tAc",
                         "SELECT application_name || '|' || state || '|' || COALESCE(pg_wal_lsn_diff(sent_lsn, replay_lsn),0) || '|' || COALESCE(EXTRACT(EPOCH FROM replay_lag)::int, -1) FROM pg_stat_replication;"],
                        capture_output=True, text=True,
                    ).stdout.strip()
                    slots = self._sudo_run(
                        ["sudo", "-u", "postgres", "psql", "-tAc", "SELECT slot_name || '|' || active FROM pg_replication_slots;"],
                        capture_output=True, text=True,
                    ).stdout.strip()

                    if not slots:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:755:58"))
                    elif not repl:
                        GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:757:58"))
                    else:
                        worst_lag = -1
                        for line in repl.splitlines():
                            parts = line.strip().split("|")
                            app, state, byte_lag = (parts + ["?", "?", "?"])[:3]
                            time_lag = parts[3] if len(parts) > 3 else "-1"
                            try:
                                worst_lag = max(worst_lag, int(time_lag))
                            except ValueError:
                                signaler_erreur()
                            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:768:62", app, state, byte_lag, time_lag))
                        if worst_lag > LAG_WARN_SECONDS:
                            GLib.idle_add(self.terminal._log, tf("widgets/control_panel/postgres.py:r:770:62", worst_lag))
                        else:
                            GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:772:62"))

                    if slots:
                        for line in slots.splitlines():
                            name, active = (line.strip().split("|") + ["?"])[:2]
                            icon = "✅" if active == "t" else "💤"
                            GLib.idle_add(self.terminal._log, f"🎰 Slot « {name} » — {icon} actif={active}")
                else:
                    GLib.idle_add(self.terminal._log, t("widgets/control_panel/postgres.py:r:780:54"))
                GLib.idle_add(self.terminal._log, "=== OK ===")
            except Exception as e:
                GLib.idle_add(self.terminal._log, f"❌ Exception: {e}")

        threading.Thread(target=_thread, daemon=True).start()
