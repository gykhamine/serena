"""Module généré automatiquement depuis widgets.py - Classe SettingsDialog"""
"""Module généré automatiquement depuis gy.py"""
import os, sys, re, subprocess, threading, shutil, json, zipfile, csv, tempfile
from pathlib import Path
from datetime import datetime
import gi
from ..i18n import t, tf
from ..notifications import notifier
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
gi.require_version("GtkSource", "5")
from gi.repository import Gtk, Adw, GLib, Gio, Gdk, Pango, GtkSource
from ..config import global_log, DEFAULT_CONFIG, VERSION, set_margins, widen_preference_clamps, derive_work_dir_paths, enable_window_controls
from ..parser import parse_blocks
from ..ai_engine import BlockAIEngine, AIModificationDialog, LlamaSetupDialog, LogAnalyzerDialog, AICmdGeneratorDialog, BusinessProcessDialog
from ..terminal_tty import NativeTtyTerminal
from ..database import load_config, save_config, memory_record, add_recent_project, get_recent_projects, is_port_in_use, find_free_port, kill_process_on_port, _get_db_path, log_to_file
from .directory_picker_row import DirectoryPickerRow
from .partition_picker_row import PartitionPickerRow
from .volume_mount_row import VolumeMountRow
from .language_dialog import LanguageDialog
from .env_dialog import EnvDialog
from ..config import env_write_path, work_subdir
from .. import i18n
from ..docker_support import resolve as docker_resolve
#  WIDGETS
# ═══════════════════════════════════════════════════════════════════════
TYPE_ICONS = {"import": "📦", "class": "🏛", "function": "⚡", "separator": "─", "comment": "💬", "other": "▪", "template": "🌐", "template_part": "🌐", "django_block": "🧩", "style": "🎨", "style_rule": "🎨", "script": "⚙️", "script_block": "⚡", "c_block": "⚙️"}



class SettingsDialog(Gtk.Window):
    def __init__(self, parent, config: dict, on_save, on_close=None):
        super().__init__()
        self.config, self.on_save, self._on_close = dict(config), on_save, on_close
        _title = t("widgets/settings_dialog.py:26:44")
        self.set_title(_title)
        if parent is not None:
            self.set_transient_for(parent)
        self.set_default_size(1440, 860)
        # Gtk.Window standard de l'app : même barre de titre (réduire/
        # agrandir), même bouton « ✕ Fermer » posé dans le contenu (jamais
        # dans la barre de titre), même plein écran par défaut que TOUTES
        # les autres fenêtres/dialogues secondaires de Serena —
        # voir config.enable_window_controls()/_install_failsafe_close_bar().
        # Cette page était auparavant un Adw.PreferencesDialog : un panneau
        # non top-level (nécessitant une fenêtre hôte dédiée côté appelant
        # et sans bouton fermer natif), ce qui la faisait trancher
        # visuellement avec le reste de l'app — d'où cette conversion.
        # Perdu au passage : la loupe de recherche native (set_search_enabled),
        # propre à Adw.PreferencesDialog et absente de Gtk.Window — aucune
        # autre fenêtre de l'app ne l'a non plus.
        enable_window_controls(self, _title)

        page = Adw.PreferencesPage()
        self._rows = {}
        # Adw.ToastOverlay : reproduit l'add_toast() natif que fournissait
        # Adw.PreferencesDialog (utilisé par VolumeMountRow plus bas pour
        # son message de confirmation de montage) — absent de Gtk.Window.
        self._toast_overlay = Adw.ToastOverlay()

        # ── 📁 Dossier de travail — PREMIER champ de la configuration ─────
        # Anciennement redemandé à chaque démarrage via un écran séparé,
        # simplifié et bloquant (StartupPathsDialog, texte en dur en
        # anglais). Ce dialogue-là a été retiré : c'est désormais
        # directement CETTE page de configuration complète (SettingsDialog)
        # qui s'affiche à CHAQUE démarrage, avant tout le reste, tant que ce
        # champ n'a pas été validé — voir app.py: _on_activate /
        # _on_startup_settings_saved. Elle reste aussi accessible à tout
        # moment ensuite depuis les Paramètres ⚙ (_open_settings), pour
        # changer ce dossier sans redémarrer.
        grp_work_dir = Adw.PreferencesGroup(
            title=t("widgets/settings_dialog.py:900:1"),
            description=t("widgets/settings_dialog.py:900:2"),
        )
        page.add(grp_work_dir)
        work_dir_row = DirectoryPickerRow(
            title=t("widgets/settings_dialog.py:900:3"),
            subtitle=t("widgets/settings_dialog.py:900:4"),
            initial_value=config.get("work_dir", DEFAULT_CONFIG.get("work_dir", "")),
            filename="",
        )
        self._rows["work_dir"] = work_dir_row
        grp_work_dir.add(work_dir_row)
        volume_mount_row = VolumeMountRow(
            on_mounted=lambda mount_point: work_dir_row.entry.set_text(mount_point),
            show_toast=lambda msg: notifier(msg, self._toast_overlay),
        )
        grp_work_dir.add(volume_mount_row)

        grp = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:29:42")); page.add(grp)
        for key, title, placeholder in [("llama_server_path", t("ui2.054"), "/bin/llama-server"), ("llama_model_path", ".gguf model path", "/models/qwen2.5-coder.gguf"), ("llama_host", "Host", "127.0.0.1"), ("llama_port", "Port", "8080")]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp.add(row)

        grp_ext = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:33:46")); page.add(grp_ext)
        self._presets_ia = {
            "Local (llama.cpp)":   ("", ""),
            "OpenAI":              ("https://api.openai.com/v1", "gpt-4o-mini"),
            "Anthropic (Claude)":  ("https://api.anthropic.com/v1", "claude-sonnet-4-6"),
            "DeepSeek":            ("https://api.deepseek.com", "deepseek-v4-pro"),
            "Qwen (DashScope)":    ("https://dashscope-intl.aliyuncs.com/compatible-mode/v1", "qwen3.8-max"),
            "GLM (Z.ai)":          ("https://api.z.ai/api/paas/v4", "glm-5.3"),
        }
        noms_ia = list(self._presets_ia.keys())
        url_actuelle = config.get("llama_url_externe", "")
        fournisseur_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:44:46"))
        fournisseur_row.set_model(Gtk.StringList.new(noms_ia))
        fournisseur_row.set_selected(next((i for i, n in enumerate(noms_ia) if self._presets_ia[n][0] == url_actuelle), 0))
        url_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:47:38")); url_row.set_text(url_actuelle)
        modele_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:48:41")); modele_row.set_text(str(config.get("llama_modele_externe", "")))
        cle_row = Adw.PasswordEntryRow(title=t("widgets/settings_dialog.py:49:46")); cle_row.set_text(str(config.get("llama_cle_api", "")))
        fournisseur_row.connect("notify::selected", lambda r, *_: (
            url_row.set_text(self._presets_ia[noms_ia[r.get_selected()]][0]),
            modele_row.set_text(self._presets_ia[noms_ia[r.get_selected()]][1])))
        self._rows["llama_url_externe"] = url_row
        self._rows["llama_modele_externe"] = modele_row
        self._rows["llama_cle_api"] = cle_row
        grp_ext.add(fournisseur_row); grp_ext.add(url_row); grp_ext.add(modele_row); grp_ext.add(cle_row)
        auto_ia_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:autonomie:title")); auto_ia_row.set_subtitle(t("widgets/settings_dialog.py:autonomie:sub"))
        auto_ia_row.set_active(config.get("ia_autonomie_complete", False)); self._rows["ia_autonomie_complete"] = auto_ia_row; grp_ext.add(auto_ia_row)
        noinst_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:autonomie:noinstall_title")); noinst_row.set_subtitle(t("widgets/settings_dialog.py:autonomie:noinstall_sub"))
        noinst_row.set_active(config.get("ia_autonomie_interdire_installation", True)); self._rows["ia_autonomie_interdire_installation"] = noinst_row; grp_ext.add(noinst_row)
        confirm_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:autonomie:confirm_title")); confirm_row.set_subtitle(t("widgets/settings_dialog.py:autonomie:confirm_sub"))
        confirm_row.set_active(config.get("ia_autonomie_demander_confirmation", True)); self._rows["ia_autonomie_demander_confirmation"] = confirm_row; grp_ext.add(confirm_row)
            
        grp_ports = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:58:48")); page.add(grp_ports)
        auto_port = Adw.SwitchRow(title=t("widgets/settings_dialog.py:59:41")); auto_port.set_active(config.get("auto_find_free_port", True)); self._rows["auto_find_free_port"] = auto_port; grp_ports.add(auto_port)
        for key, title, default in [("default_port_range_start", "Range start", 8000), ("default_port_range_end", "Range end", 8010)]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, default))); self._rows[key] = row; grp_ports.add(row)
        gunicorn_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:62:43")); gunicorn_row.set_text(str(config.get("gunicorn_bind", "0.0.0.0:8000"))); gunicorn_row.set_tooltip_text(t("widgets/settings_dialog.py:62:172"))
        self._rows["gunicorn_bind"] = gunicorn_row; grp_ports.add(gunicorn_row)
        
        grp_ac = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:ac:title")); page.add(grp_ac)
        ac_pre = Adw.SwitchRow(title=t("widgets/settings_dialog.py:ac:preload_title")); ac_pre.set_subtitle(t("widgets/settings_dialog.py:ac:preload_sub"))
        ac_pre.set_active(config.get("autocomplete_preload", True)); self._rows["autocomplete_preload"] = ac_pre; grp_ac.add(ac_pre)
        grp_git = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:git:title")); page.add(grp_git)
        git_ask = Adw.SwitchRow(title=t("widgets/settings_dialog.py:git:ask_title")); git_ask.set_subtitle(t("widgets/settings_dialog.py:git:ask_sub"))
        git_ask.set_active(config.get("git_clone_ask_credentials", True)); self._rows["git_clone_ask_credentials"] = git_ask; grp_git.add(git_ask)
        git_cred = Adw.ComboRow(title=t("widgets/settings_dialog.py:git:cred_title")); git_cred.set_subtitle(t("widgets/settings_dialog.py:git:cred_sub"))
        git_cred.set_model(Gtk.StringList.new([t("widgets/settings_dialog.py:git:cred_auto"), t("widgets/settings_dialog.py:git:cred_libsecret"),
                                               t("widgets/settings_dialog.py:git:cred_cache"), t("widgets/settings_dialog.py:git:cred_store")]))
        git_cred.set_selected({"auto": 0, "libsecret": 1, "cache": 2, "store": 3}.get(config.get("git_credential_storage", "auto"), 0))
        self._rows["git_credential_storage"] = git_cred; grp_git.add(git_cred)

        grp2 = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:65:43")); page.add(grp2)
        theme_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:67:40")); theme_row.set_model(Gtk.StringList.new(["Dark", "Light"])); theme_row.set_selected(0 if config.get("theme", "dark") == "dark" else 1); self._rows["theme"] = theme_row; grp2.add(theme_row)
        
        grp_paths = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:69:48")); page.add(grp_paths)
        log_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:70:44"), subtitle=t("widgets/settings_dialog.py:70:72"), initial_value=config.get("log_file_path", DEFAULT_CONFIG["log_file_path"]), filename="studio.log")
        self._rows["log_file_path"] = log_row; grp_paths.add(log_row)
        db_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:72:43"), subtitle=t("widgets/settings_dialog.py:72:77"), initial_value=config.get("db_path", DEFAULT_CONFIG["db_path"]), filename="gykhamine_studio.db")
        self._rows["db_path"] = db_row; grp_paths.add(db_row)
        # « filename="" » : ici on veut le dossier choisi tel quel (pas un fichier
        # dedans, contrairement à log_file_path/db_path ci-dessus).
        plugins_dir_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:134:52"), subtitle=t("widgets/settings_dialog.py:134:86"), initial_value=config.get("plugins_dir", DEFAULT_CONFIG.get("plugins_dir", "")), filename="")
        self._rows["plugins_dir"] = plugins_dir_row; grp_paths.add(plugins_dir_row)
        
        grp_pg = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:75:45"))
        page.add(grp_pg)
        pg_device_row = PartitionPickerRow(title=t("widgets/settings_dialog.py:77:50"), subtitle=t("widgets/settings_dialog.py:77:103"), initial_value=config.get("pg_device", ""))
        self._rows["pg_device"] = pg_device_row
        grp_pg.add(pg_device_row)
        pg_other_rows = [("pg_mount_point", "Point de montage", "/var/lib/pgsql/data"), ("pg_db_name", t("widgets/settings_dialog.py:v:143:103"), "ma_base"), ("pg_db_user", "Nom d'utilisateur PostgreSQL", "mon_user"), ("pg_db_password", "Mot de passe PostgreSQL", "mot_de_passe")]
        for key, title, placeholder in pg_other_rows:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_pg.add(row)
        bind_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:83:39"))
        bind_row.set_model(Gtk.StringList.new([t("widgets/settings_dialog.py:g:146:47"), t("widgets/settings_dialog.py:g:146:93"), t("widgets/settings_dialog.py:g:146:125")]))
        _pgb = str(config.get("pg_bind_ip", "") or "").strip().lower()
        bind_row.set_selected(0 if _pgb in ("", "auto") else 1 if _pgb == "127.0.0.1" else 2)
        self._rows["pg_bind_ip"] = bind_row
        grp_pg.add(bind_row)

        grp_pg_repl = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:89:50"))
        page.add(grp_pg_repl)
        pg_repl_rows = [
            ("pg_wal_archive_dir", t("widgets/settings_dialog.py:v:156:35"), "/var/lib/pgsql/wal_archive"),
            ("pg_repl_user", t("widgets/settings_dialog.py:v:157:29"), "replicator"),
            ("pg_repl_password", t("widgets/settings_dialog.py:v:158:33"), "mot_de_passe"),
            ("pg_repl_slot", t("widgets/settings_dialog.py:v:159:29"), "gscode_slot"),
            ("pg_primary_host", t("widgets/settings_dialog.py:v:160:32"), "127.0.0.1"),
            ("pg_primary_port", t("widgets/settings_dialog.py:v:161:32"), "5432"),
        ]
        for key, title, placeholder in pg_repl_rows:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_pg_repl.add(row)

        grp_redis = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:102:48"))
        page.add(grp_redis)
        redis_mode_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:104:45"))
        redis_mode_row.set_model(Gtk.StringList.new([t("widgets/settings_dialog.py:g:168:53"), t("widgets/settings_dialog.py:g:168:99"), t("widgets/settings_dialog.py:g:168:120")]))
        redis_mode_row.set_selected({"auto": 0, "": 0, "local": 1}.get(config.get("redis_mode", "auto"), 2))
        self._rows["redis_mode"] = redis_mode_row; grp_redis.add(redis_mode_row)
        for key, title, placeholder in [("redis_port", "Port", "6379"), ("redis_data_dir", t("widgets/settings_dialog.py:v:172:91"), str(work_subdir("redis", "data"))), ("redis_env_path", t("widgets/settings_dialog.py:v:172:167"), str(work_subdir("redis") / ".env"))]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_redis.add(row)
        persist_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:110:43")); persist_row.set_active(config.get("redis_use_persistence", True)); self._rows["redis_use_persistence"] = persist_row; grp_redis.add(persist_row)
        env_update_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:111:46")); env_update_row.set_active(config.get("redis_update_env", False)); env_update_row.set_subtitle(t("widgets/settings_dialog.py:111:181")); self._rows["redis_update_env"] = env_update_row; grp_redis.add(env_update_row)

        grp_redis_repl = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:113:53"))
        page.add(grp_redis_repl)
        redis_repl_rows = [
            ("redis_repl_password", t("widgets/settings_dialog.py:v:180:36"), ""),
            ("redis_primary_host", t("widgets/settings_dialog.py:v:181:35"), "127.0.0.1"),
            ("redis_primary_port", t("widgets/settings_dialog.py:v:182:35"), "6379"),
        ]
        for key, title, placeholder in redis_repl_rows:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_redis_repl.add(row)
        
        grp_turn = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:g:186:46"))
        page.add(grp_turn)
        for key, title, placeholder in [("stun_urls", "STUN (ex: stun:turn.example.com:3478)", ""),
                                        ("turn_urls", "TURN (ex: turn:turn.example.com:3478, turns:turn.example.com:5349?transport=tcp)", ""),
                                        ("turn_secret", "Secret coturn (static-auth-secret)", "")]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_turn.add(row)

        grp_nfs_s = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:123:48"))
        page.add(grp_nfs_s)
        nfs_s_mode_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:125:45"))
        nfs_s_mode_row.set_model(Gtk.StringList.new([t("widgets/settings_dialog.py:g:196:53"), t("widgets/settings_dialog.py:g:196:99"), t("widgets/settings_dialog.py:g:196:120")]))
        nfs_s_mode_row.set_selected({"auto": 0, "": 0, "local": 1}.get(config.get("nfs_server_mode", "auto"), 2))
        self._rows["nfs_server_mode"] = nfs_s_mode_row; grp_nfs_s.add(nfs_s_mode_row)
        for key, title, placeholder in [("nfs_export_dir", t("widgets/settings_dialog.py:v:200:59"), str(work_subdir("nfs", "export"))), ("nfs_lan_network", t("widgets/settings_dialog.py:v:200:139"), "192.168.1.0/24")]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_nfs_s.add(row)
            
        grp_nfs_c = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:132:48"))
        page.add(grp_nfs_c)
        for key, title, placeholder in [("nfs_client_server_ip", t("widgets/settings_dialog.py:v:205:65"), "192.168.1.10"), ("nfs_client_export_dir", t("widgets/settings_dialog.py:v:205:129"), "/srv/nfs"), ("nfs_client_mount_point", "Point de montage local", str(work_subdir("nfs", "mount")))]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_nfs_c.add(row)

        grp_nfs_repl = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:137:51"))
        page.add(grp_nfs_repl)
        nfs_repl_rows = [
            ("nfs_repl_password", t("widgets/settings_dialog.py:v:211:34"), ""),
            ("nfs_primary_host", t("widgets/settings_dialog.py:v:212:33"), "192.168.1.10"),
            ("nfs_repl_port", t("widgets/settings_dialog.py:v:213:30"), "9099"),
            ("nfs_repl_interval_sec", "Intervalle de synchronisation (secondes)", "3"),
        ]
        for key, title, placeholder in nfs_repl_rows:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_nfs_repl.add(row)
            
        grp_ssh = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:148:46"))
        page.add(grp_ssh)
        for key, title, placeholder in [("ssh_server_port", t("widgets/settings_dialog.py:v:221:60"), "22"), ("ssh_client_host", t("widgets/settings_dialog.py:v:221:103"), "192.168.1.10"), ("ssh_client_port", t("widgets/settings_dialog.py:ssh_client_port"), "22"), ("ssh_client_user", t("widgets/settings_dialog.py:ssh_client_user"), "root"), ("ssh_client_key", t("widgets/settings_dialog.py:v:221:248"), "~/.ssh/id_rsa")]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_ssh.add(row)
            
        grp_venv = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:153:47"))
        page.add(grp_venv)
        for key, title, placeholder in [("venv_name", t("widgets/settings_dialog.py:venv_name"), "venv")]:
            row = Adw.EntryRow(title=title); row.set_text(str(config.get(key, placeholder))); self._rows[key] = row; grp_venv.add(row)

        grp_docker = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:docker:group"), description=t("widgets/settings_dialog.py:docker:desc")); page.add(grp_docker)
        _docker_paths = docker_resolve(config)
        for key, title in (("docker_bin_path", t("widgets/settings_dialog.py:docker:bin")), ("docker_socket_path", t("widgets/settings_dialog.py:docker:socket")),
                           ("docker_daemon_json_path", t("widgets/settings_dialog.py:docker:daemon")), ("docker_client_config_path", t("widgets/settings_dialog.py:docker:client"))):
            path, found = _docker_paths[key]
            row = Adw.EntryRow(title=title); row.set_text(path)
            row.set_tooltip_text(tf("widgets/settings_dialog.py:docker:tip_ok" if found else "widgets/settings_dialog.py:docker:tip_ko", path))
            self._rows[key] = row; grp_docker.add(row)
        docker_dir_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:docker:files_dir"), subtitle=t("widgets/settings_dialog.py:docker:files_dir_sub"), initial_value=config.get("docker_files_dir", DEFAULT_CONFIG.get("docker_files_dir", "")), filename="")
        self._rows["docker_files_dir"] = docker_dir_row; grp_docker.add(docker_dir_row)
        docker_data_row = DirectoryPickerRow(title=t("widgets/settings_dialog.py:docker:data_root"), subtitle=t("widgets/settings_dialog.py:docker:data_root_sub"), initial_value=config.get("docker_data_root", DEFAULT_CONFIG.get("docker_data_root", "")), filename="")
        self._rows["docker_data_root"] = docker_data_row; grp_docker.add(docker_data_row)
            

        # ── 📝 Fichier .env : configurations lues au démarrage (voir env_file.py) ──────────
        grp_env = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:env:group"), description=t("widgets/settings_dialog.py:env:desc")); page.add(grp_env)
        env_row = Adw.ActionRow(title=t("widgets/settings_dialog.py:env:row_title"), subtitle=str(env_write_path())); env_row.set_icon_name("document-edit-symbolic")
        btn_env = Gtk.Button(label=t("widgets/settings_dialog.py:env:btn"), valign=Gtk.Align.CENTER, tooltip_text=t("widgets/settings_dialog.py:env:btn_tip"))
        btn_env.connect("clicked", lambda *_: EnvDialog(parent, lambda m: self._toast_overlay.add_toast(Adw.Toast(title=m))).present())
        env_row.add_suffix(btn_env); env_row.set_activatable_widget(btn_env); grp_env.add(env_row)

        # ── 🌐 Langue ────────────────────────────────────────────────
        grp_lang = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:lang:group_title")); page.add(grp_lang)
        _lang_names = {"fr": "🇫🇷 Français", "en": "🇬🇧 English", "es": "🇪🇸 Español", "de": "🇩🇪 Deutsch"}
        _current_lang = config.get("language", i18n.AUTO_LANGUAGE)
        lang_row = Adw.ActionRow(
            title=t("widgets/settings_dialog.py:lang:row_title"),
            subtitle=(t("widgets/language_dialog.py:auto:label") + " : " + _lang_names.get(i18n.current_language(), i18n.current_language()))
            if _current_lang not in _lang_names else _lang_names[_current_lang],
        )
        lang_row.set_icon_name("preferences-desktop-locale-symbolic")
        btn_lang = Gtk.Button(icon_name="list-add-symbolic")
        btn_lang.set_tooltip_text(t("widgets/settings_dialog.py:lang:change_btn"))
        btn_lang.set_valign(Gtk.Align.CENTER)
        btn_lang.connect("clicked", lambda *_: LanguageDialog(parent, self.config).present())
        lang_row.add_suffix(btn_lang)
        grp_lang.add(lang_row)

        # ── 🎙️ Speech-to-Text ─────────────────────────────────────────
        grp_stt = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:162:46"))
        page.add(grp_stt)

        stt_engine_row = Adw.ComboRow(title=t("widgets/settings_dialog.py:165:45"))
        stt_engine_row.set_subtitle(t("widgets/settings_dialog.py:166:37"))
        stt_engine_row.set_model(Gtk.StringList.new(["google", "sphinx", "whispercpp"]))
        engines = ["google", "sphinx", "whispercpp"]
        stt_sel = engines.index(config.get("stt_engine", "google")) if config.get("stt_engine", "google") in engines else 0
        stt_engine_row.set_selected(stt_sel)
        self._rows["stt_engine"] = stt_engine_row
        grp_stt.add(stt_engine_row)

        stt_lang_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:174:43"))
        stt_lang_row.set_text(i18n.speech_language(config))  # vide = langue du système (anglais si inconnue)
        stt_lang_row.set_tooltip_text(t("widgets/settings_dialog.py:176:39"))
        self._rows["stt_language"] = stt_lang_row
        grp_stt.add(stt_lang_row)

        stt_enabled_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:180:47"))
        stt_enabled_row.set_active(config.get("stt_enabled", True))
        self._rows["stt_enabled"] = stt_enabled_row
        grp_stt.add(stt_enabled_row)

        # ── Modèle Sphinx personnalisé (facultatif) ─────────────────
        sphinx_dir_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:186:45"))
        sphinx_dir_row.set_text(config.get("sphinx_model_dir", ""))
        sphinx_dir_row.set_tooltip_text(t("widgets/settings_dialog.py:188:41"))
        btn_sphinx_dir = Gtk.Button(icon_name="folder-open-symbolic"); btn_sphinx_dir.set_valign(Gtk.Align.CENTER)
        btn_sphinx_dir.set_tooltip_text(t("widgets/settings_dialog.py:190:41"))
        btn_sphinx_dir.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:191:75")).select_folder(
            self.get_root(), None, lambda d, r: self._on_sphinx_folder_selected(d, r, sphinx_dir_row)))
        sphinx_dir_row.add_suffix(btn_sphinx_dir)
        self._rows["sphinx_model_dir"] = sphinx_dir_row
        grp_stt.add(sphinx_dir_row)

        sphinx_lm_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:197:44"))
        sphinx_lm_row.set_text(config.get("sphinx_lm_path", ""))
        btn_sphinx_lm = Gtk.Button(icon_name="folder-open-symbolic"); btn_sphinx_lm.set_valign(Gtk.Align.CENTER)
        btn_sphinx_lm.set_tooltip_text(t("widgets/settings_dialog.py:200:40"))
        btn_sphinx_lm.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:201:74")).open(
            self.get_root(), None, lambda d, r: self._on_sphinx_file_selected(d, r, sphinx_lm_row)))
        sphinx_lm_row.add_suffix(btn_sphinx_lm)
        self._rows["sphinx_lm_path"] = sphinx_lm_row
        grp_stt.add(sphinx_lm_row)

        sphinx_dict_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:207:46"))
        sphinx_dict_row.set_text(config.get("sphinx_dict_path", ""))
        sphinx_dict_row.set_tooltip_text(t("widgets/settings_dialog.py:209:42"))
        btn_sphinx_dict = Gtk.Button(icon_name="folder-open-symbolic"); btn_sphinx_dict.set_valign(Gtk.Align.CENTER)
        btn_sphinx_dict.set_tooltip_text(t("widgets/settings_dialog.py:211:42"))
        btn_sphinx_dict.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:212:76")).open(
            self.get_root(), None, lambda d, r: self._on_sphinx_file_selected(d, r, sphinx_dict_row)))
        sphinx_dict_row.add_suffix(btn_sphinx_dict)
        self._rows["sphinx_dict_path"] = sphinx_dict_row
        grp_stt.add(sphinx_dict_row)

        # ── 🔊 Réponse vocale automatique (Text-to-Speech) ──────────────
        grp_tts = Adw.PreferencesGroup(title=t("widgets/settings_dialog.py:219:46"))
        page.add(grp_tts)

        tts_auto_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:222:44"))
        tts_auto_row.set_subtitle(
            t("widgets/settings_dialog.py:302:12")
        )
        tts_auto_row.set_active(config.get("tts_auto_speak", False))
        self._rows["tts_auto_speak"] = tts_auto_row
        grp_tts.add(tts_auto_row)

        # ── Serveur whisper.cpp (moteur "whispercpp") ─────────────────
        # Même principe que le serveur llama.cpp : un binaire whisper-server
        # local est lancé/réutilisé automatiquement à la volée dès qu'une
        # dictée est demandée (pas de bouton "démarrer" séparé), avec
        # bascule de port automatique si celui configuré est déjà occupé.
        whisper_bin_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:236:46"))
        whisper_bin_row.set_text(config.get("whisper_server_path", "/bin/whisper-server"))
        btn_whisper_bin = Gtk.Button(icon_name="folder-open-symbolic"); btn_whisper_bin.set_valign(Gtk.Align.CENTER)
        btn_whisper_bin.set_tooltip_text(t("widgets/settings_dialog.py:239:42"))
        btn_whisper_bin.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:240:76")).open(
            self.get_root(), None, lambda d, r: self._on_sphinx_file_selected(d, r, whisper_bin_row)))
        whisper_bin_row.add_suffix(btn_whisper_bin)
        self._rows["whisper_server_path"] = whisper_bin_row
        grp_stt.add(whisper_bin_row)

        whisper_model_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:246:48"))
        whisper_model_row.set_text(config.get("whisper_model_path", ""))
        btn_whisper_model = Gtk.Button(icon_name="folder-open-symbolic"); btn_whisper_model.set_valign(Gtk.Align.CENTER)
        btn_whisper_model.set_tooltip_text(t("widgets/settings_dialog.py:249:44"))
        btn_whisper_model.connect("clicked", lambda *_: Gtk.FileDialog(title=t("widgets/settings_dialog.py:250:78")).open(
            self.get_root(), None, lambda d, r: self._on_sphinx_file_selected(d, r, whisper_model_row)))
        whisper_model_row.add_suffix(btn_whisper_model)
        self._rows["whisper_model_path"] = whisper_model_row
        grp_stt.add(whisper_model_row)

        whisper_host_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:256:47"))
        whisper_host_row.set_text(config.get("whisper_host", "127.0.0.1"))
        self._rows["whisper_host"] = whisper_host_row
        grp_stt.add(whisper_host_row)

        whisper_port_row = Adw.EntryRow(title=t("widgets/settings_dialog.py:261:47"))
        whisper_port_row.set_text(str(config.get("whisper_port", "8081")))
        whisper_port_row.set_tooltip_text(t("widgets/settings_dialog.py:263:43"))
        self._rows["whisper_port"] = whisper_port_row
        grp_stt.add(whisper_port_row)

        whisper_auto_port_row = Adw.SwitchRow(title=t("widgets/settings_dialog.py:267:53"))
        whisper_auto_port_row.set_subtitle(t("widgets/settings_dialog.py:268:44"))
        whisper_auto_port_row.set_active(config.get("whisper_auto_port", True))
        self._rows["whisper_auto_port"] = whisper_auto_port_row
        grp_stt.add(whisper_auto_port_row)


        # ── Cohérence "dossier de travail = priorité absolue" ───────────
        # Tant que le dossier de travail n'est pas connu, aucun de ces
        # chemins (DB en tête) ne peut être déterminé — il vient donc en
        # premier dans ce dialogue (voir grp_work_dir plus haut). Et dès
        # qu'on le change ici, MÊME sans avoir encore cliqué sur
        # « Enregistrer », on suppose que tous ces enregistrements iront
        # dedans : les champs dérivés ci-dessous (DB, logs, plugins,
        # modèles IA) se mettent donc à jour EN DIRECT pour le refléter,
        # avec les mêmes règles que config.apply_work_dir() (voir
        # config.derive_work_dir_paths). Un champ redevient "manuel" (et
        # n'est plus resynchronisé) dès que l'utilisateur le retouche
        # lui-même (saisie ou bouton 📂) — pour ne pas écraser un choix
        # explicite fait après coup dans cette même session.
        self._work_dir_derived_rows = {
            "db_path": db_row,
            "log_file_path": log_row,
            "plugins_dir": plugins_dir_row,
            "docker_files_dir": docker_dir_row,
            "docker_data_root": docker_data_row,
            "llama_model_path": self._rows.get("llama_model_path"),
            "whisper_model_path": whisper_model_row,
            **{k: self._rows.get(k) for k in ("redis_data_dir", "redis_env_path", "nfs_export_dir", "nfs_client_mount_point")},
        }
        self._manual_derived_keys = set()
        self._syncing_from_work_dir = False

        def _row_entry(row):
            return row.entry if hasattr(row, "entry") else row

        def _mark_manual(key):
            def _cb(*_a):
                if not self._syncing_from_work_dir:
                    self._manual_derived_keys.add(key)
            return _cb

        for _key, _row in self._work_dir_derived_rows.items():
            if _row is not None:
                _row_entry(_row).connect("changed", _mark_manual(_key))

        def _on_work_dir_preview_changed(entry):
            new_wd = entry.get_text().strip()
            if not new_wd:
                return
            derived = derive_work_dir_paths(new_wd)
            self._syncing_from_work_dir = True
            try:
                for key, row in self._work_dir_derived_rows.items():
                    if row is None or key in self._manual_derived_keys:
                        continue
                    _row_entry(row).set_text(derived[key])
            finally:
                self._syncing_from_work_dir = False

        work_dir_row.entry.connect("changed", _on_work_dir_preview_changed)

        # Entrée dans un champ = même action que le bouton d'enregistrement du bas : enregistrer puis fermer.
        for _row in self._rows.values():
            if isinstance(_row, Adw.EntryRow):
                _row.connect("entry-activated", self._do_save)
            elif isinstance(getattr(_row, "entry", None), Gtk.Entry):
                _row.entry.connect("activate", self._do_save)  # champs dossier (DirectoryPickerRow)

        btn = Gtk.Button(label=t("widgets/settings_dialog.py:274:32")); btn.add_css_class("suggested-action"); btn.connect("clicked", self._do_save)
        btn.set_hexpand(True)
        btn_export = Gtk.Button(label=t("widgets/settings_dialog.py:btn_export")); btn_export.connect("clicked", self._do_export)
        btn_export.set_hexpand(True); btn_export.set_tooltip_text(t("widgets/settings_dialog.py:btn_export_tip"))
        btns_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12, homogeneous=True); btns_box.append(btn); btns_box.append(btn_export)
        grp_save = Adw.PreferencesGroup(); page.add(grp_save); grp_save.add(btns_box)

        # Étend tout le contenu (colonne bridée par défaut par les AdwClamp
        # internes de PreferencesGroup/Page) sur toute la largeur dispo,
        # puisque cette fenêtre est forcée à occuper tout l'écran.
        widen_preference_clamps(page)
        page.set_margin_start(16); page.set_margin_end(16)  # petite marge gauche/droite : le texte ne colle plus au bord de la fenêtre

        # Assemblage final : Adw.PreferencesPage n'est pas un top-level, il
        # doit être posé comme contenu réel de cette fenêtre. Un
        # Gtk.ScrolledWindow (comme les autres longues pages de l'app)
        # permet de défiler si le contenu dépasse la hauteur d'écran ;
        # self._toast_overlay (créé plus haut, avant la construction des
        # champs ci-dessus) l'enveloppe pour porter les éventuels toasts
        # (VolumeMountRow). set_child(...) est le seul appel — le bouton
        # « ✕ Fermer » est ajouté par-dessus automatiquement, au premier
        # "realize", par _install_failsafe_close_bar() (voir
        # enable_window_controls() plus haut).
        scrolled = Gtk.ScrolledWindow()
        scrolled.set_child(page)
        scrolled.set_vexpand(True)
        scrolled.set_hexpand(True)
        self._toast_overlay.set_child(scrolled)
        if getattr(parent, "_gy_stack_exempt", False):
            # Page de démarrage : fenêtre autonome, hors du stack principal donc hors de son Reflow -> la même réorganisation
            # portrait (rangées empilées, libellés à la ligne, champs bornés à la largeur) est branchée ici, annulée au retour en large.
            from .responsive import ResponsiveRoot, Reflow
            root = ResponsiveRoot(orientation=Gtk.Orientation.VERTICAL); root.set_hexpand(True); root.set_vexpand(True); root.append(self._toast_overlay)
            reflow = Reflow(lambda: [scrolled]); root.on_resize = lambda w, h, dc, portrait: reflow.set_narrow(portrait or dc != "desktop")
            self.set_child(root)
        else:
            self.set_child(self._toast_overlay)

    def _collect_config(self):
        for key, row in self._rows.items():
            if isinstance(row, Adw.EntryRow): self.config[key] = row.get_text()
            elif isinstance(row, Adw.SwitchRow): self.config[key] = row.get_active()
            elif isinstance(row, Adw.ComboRow):
                if key == "theme": self.config["theme"] = "dark" if row.get_selected() == 0 else "light"
                elif key == "pg_bind_ip": self.config["pg_bind_ip"] = ("auto", "127.0.0.1", "0.0.0.0")[min(row.get_selected(), 2)]
                elif key == "redis_mode":
                    self.config["redis_mode"] = ("auto", "local", "network")[min(row.get_selected(), 2)]
                    self.config["redis_ip"] = ("", "127.0.0.1", "0.0.0.0")[min(row.get_selected(), 2)]   # vide = suit l'IP
                elif key == "git_credential_storage": self.config["git_credential_storage"] = ("auto", "libsecret", "cache", "store")[min(row.get_selected(), 3)]
                elif key == "nfs_server_mode": self.config["nfs_server_mode"] = ("auto", "local", "network")[min(row.get_selected(), 2)]
                elif key == "stt_engine":
                    engines = ["google", "sphinx", "whispercpp"]
                    self.config["stt_engine"] = engines[min(row.get_selected(), len(engines)-1)]
            elif hasattr(row, "get_text"): self.config[key] = row.get_text()
        if self.config.get("stt_language", "") == i18n.speech_language({**self.config, "stt_language": ""}):
            self.config["stt_language"] = ""  # inchangée : continue de suivre le système
        try:
            self.config["default_port_range_start"] = int(self.config.get("default_port_range_start", 8000))
            self.config["default_port_range_end"] = int(self.config.get("default_port_range_end", 8010))
        except Exception as e:
            global_log(tf("widgets/settings_dialog.py:log:475:23", type(e).__name__, e))
        return self.config

    def _do_save(self, *_):
        self._collect_config()
        self.on_save(self.config)
        if self._on_close is not None:
            self._on_close()
        else:
            self.close()

    # Champs sensibles jamais écrits dans le fichier exporté (clés API, jetons, mots de passe).
    _EXPORT_EXCLUS = re.compile(r"(cle_api|api_key|password|passwd|secret|token)", re.I)

    def _do_export(self, *_):
        """Exporte la configuration affichée (valeurs du formulaire) en JSON, sans l'enregistrer ni fermer la fenêtre."""
        avant = dict(self.config)
        try:
            self._collect_config()
            export = {k: v for k, v in self.config.items() if not self._EXPORT_EXCLUS.search(str(k))}
        finally:
            self.config.clear(); self.config.update(avant)  # l'export ne modifie pas la config en mémoire

        def _fini(dialog, result):
            try:
                f = dialog.save_finish(result)
            except Exception:
                return  # annulé
            try:
                Path(f.get_path()).write_text(json.dumps(export, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
                notifier(tf("widgets/settings_dialog.py:export_ok", f.get_path()), overlay=self._toast_overlay)
            except Exception as e:
                global_log(tf("widgets/settings_dialog.py:export_err", type(e).__name__, e))
                notifier(tf("widgets/settings_dialog.py:export_err", type(e).__name__, e), overlay=self._toast_overlay)

        dlg = Gtk.FileDialog(title=t("widgets/settings_dialog.py:btn_export"))
        dlg.set_initial_name("gykhamine_config.json")
        dlg.save(self, None, _fini)

    def _on_sphinx_folder_selected(self, dialog, result, entry_row):
        try:
            folder = dialog.select_folder_finish(result)
            if folder: entry_row.set_text(folder.get_path())
        except Exception as e:
            global_log(tf("widgets/settings_dialog.py:log:487:23", type(e).__name__, e))

    def _on_sphinx_file_selected(self, dialog, result, entry_row):
        try:
            file = dialog.open_finish(result)
            if file: entry_row.set_text(file.get_path())
        except Exception as e:
            global_log(tf("widgets/settings_dialog.py:log:494:23", type(e).__name__, e))


# ═══════════════════════════════════════════════════════════════════════
#  DOCUMENTATION MASTER DJANGO & PYTHON (EXHAUSTIVE - STYLE NEO4J)
# ═══════════════════════════════════════════════════════════════════════

# ... (Previous code remains unchanged) ...


