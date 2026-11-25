"""Éditeur visuel de settings.py — Serena
=====================================================
Ce panneau connecte directement les services gérés par le Panneau de
contrôle (PostgreSQL, Redis) au fichier settings.py du projet Django
ouvert : quand on lance PostgreSQL, l'adresse, le port et les identifiants
de connexion déjà réglés (Settings / Panneau de contrôle) sont réutilisés
tels quels dans DATABASES, sans ressaisie. Idem pour Redis (CACHES).

Un éditeur visuel liste toutes les sections de configuration possibles
(base de données + répartition lecture/écriture, cache, fichiers
statiques/médias, email, sécurité, authentification, journalisation) :
l'utilisateur coche ce qu'il veut, ajuste les champs si besoin, et
« Appliquer » écrit directement dans settings.py — seulement si un projet
Django est ouvert (détection via manage.py / settings.py, voir
django_project_utils.py).

Écriture idempotente : chaque section est un bloc marqué (GYSTUDIO:<CLE>)
inséré/replacé dans le fichier — le reste de settings.py (code déjà écrit
par le développeur) n'est jamais touché, et une sauvegarde .bak est faite
avant chaque écriture.
"""
from __future__ import annotations
from ..i18n import t, tf
from ..autoclose import installer as _installer_autoclose
import ast
import json
import re
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib

from ..config import global_log, set_margins, enable_window_controls
from ..async_utils import run_async, StaleGuard
from .. import cluster_reseau as _cr
from ..ui_icons import icon_button
from .django_project_utils import (
    find_settings_py, apply_block, remove_block, is_django_project,
    read_settings_assignments, write_settings_assignments, _NO_LITERAL,
)


def _b(val: bool) -> str:
    return "True" if val else "False"


def _esc(text):
    """Texte inséré entre guillemets doubles dans le settings.py généré : \\ et " échappés
    (un mot de passe contenant un guillemet cassait sinon tout le fichier)."""
    return text.replace("\\", "\\\\").replace('"', '\\"') if isinstance(text, str) else text


# Réglage Django -> (section, clé du champ, type) pour préremplir les champs avec ce que le fichier
# contient vraiment. Types : s texte/nombre, b booléen, l liste (virgules), c liste déroulante,
# m octets affichés en Mo, r chemin relatif au projet. Tout le reste du fichier est listé tel quel.
_FIELDS = {
    "STATIC_URL": ("STATIC_MEDIA", "static_url", "s"), "MEDIA_URL": ("STATIC_MEDIA", "media_url", "s"),
    "STATIC_ROOT": ("STATIC_MEDIA", "static_root", "r"), "MEDIA_ROOT": ("STATIC_MEDIA", "media_root", "r"),
    "EMAIL_HOST": ("EMAIL", "email_host", "s"), "EMAIL_PORT": ("EMAIL", "email_port", "s"),
    "EMAIL_HOST_USER": ("EMAIL", "email_user", "s"), "EMAIL_HOST_PASSWORD": ("EMAIL", "email_password", "s"),
    "EMAIL_USE_TLS": ("EMAIL", "email_tls", "b"), "EMAIL_USE_SSL": ("EMAIL", "email_ssl", "b"),
    "DEFAULT_FROM_EMAIL": ("EMAIL", "email_from", "s"),
    "DEBUG": ("SECURITY", "sec_debug", "b"), "ALLOWED_HOSTS": ("SECURITY", "sec_allowed_hosts", "l"),
    "CSRF_TRUSTED_ORIGINS": ("SECURITY", "sec_csrf_origins", "l"),
    "SECURE_SSL_REDIRECT": ("SECURITY", "sec_ssl_redirect", "b"),
    "SESSION_COOKIE_SECURE": ("SECURITY", "sec_session_secure", "b"),
    "CSRF_COOKIE_SECURE": ("SECURITY", "sec_csrf_secure", "b"),
    "SECURE_HSTS_SECONDS": ("SECURITY", "sec_hsts", "s"), "X_FRAME_OPTIONS": ("SECURITY", "sec_xfo", "c"),
    "LOGIN_URL": ("AUTH", "auth_login_url", "s"), "LOGIN_REDIRECT_URL": ("AUTH", "auth_login_redirect", "s"),
    "LOGOUT_REDIRECT_URL": ("AUTH", "auth_logout_redirect", "s"),
    "SESSION_COOKIE_AGE": ("SESSIONS_UPLOADS", "session_cookie_age", "s"),
    "SESSION_EXPIRE_AT_BROWSER_CLOSE": ("SESSIONS_UPLOADS", "session_expire_browser", "b"),
    "SESSION_SAVE_EVERY_REQUEST": ("SESSIONS_UPLOADS", "session_save_every", "b"),
    "FILE_UPLOAD_MAX_MEMORY_SIZE": ("SESSIONS_UPLOADS", "upload_max_memory_mb", "m"),
    "DATA_UPLOAD_MAX_MEMORY_SIZE": ("SESSIONS_UPLOADS", "data_upload_max_mb", "m"),
    "FILE_UPLOAD_PERMISSIONS": ("SESSIONS_UPLOADS", "upload_permissions", "s"),
    "LANGUAGE_CODE": ("I18N", "i18n_language", "c"), "TIME_ZONE": ("I18N", "i18n_timezone", "s"),
    "USE_I18N": ("I18N", "i18n_use_i18n", "b"), "USE_TZ": ("I18N", "i18n_use_tz", "b"),
    "CORS_ALLOW_ALL_ORIGINS": ("CORS", "cors_allow_all", "b"), "CORS_ALLOWED_ORIGINS": ("CORS", "cors_origins", "l"),
    "CORS_ALLOW_CREDENTIALS": ("CORS", "cors_credentials", "b"),
}
# Réglages composites que les sections génèrent : leur présence hors bloc géré décoche la section.
_COMPOSITES = {"DATABASES": "DATABASES", "CACHES": "CACHES", "LOGGING": "LOGGING",
               "REST_FRAMEWORK": "DRF", "AUTH_PASSWORD_VALIDATORS": "AUTH"}


def _display(kind: str, rec: dict):
    """Valeur du fichier telle qu'on l'affiche dans le champ, ou None si elle n'est pas affichable
    (appel, os.environ, calcul...) : le réglage reste alors dans la liste « autres réglages »."""
    v, src = rec["value"], rec["source"]
    if kind == "r":
        m = re.fullmatch(r"""(?:BASE_DIR\s*/\s*|Path\()?(["'])([^"']*)\1\)?""", src.strip())
        return m.group(2) if m else None
    num = isinstance(v, (int, float)) and not isinstance(v, bool)
    if v is _NO_LITERAL:
        return None
    if kind == "b":
        return v if isinstance(v, bool) else None
    if kind == "l":
        return ", ".join(v) if isinstance(v, (list, tuple)) and all(isinstance(x, str) for x in v) else None
    if kind == "m":
        return f"{v / 1048576:g}" if num else None
    if isinstance(v, str):
        return v
    return src if kind == "s" and num else None


def _to_source(kind: str, val, rec: dict) -> str:
    """Inverse de _display : expression Python à réécrire à la place de l'ancienne valeur."""
    if kind == "b":
        return _b(val)
    if kind == "l":
        return json.dumps([x.strip() for x in val.split(",") if x.strip()], ensure_ascii=False)
    if kind == "m":
        return str(int(float(val) * 1048576))
    if kind == "r":  # garde la forme d'origine (BASE_DIR / "x", Path("x"), "x")
        return re.sub(r"""(["'])[^"']*\1""", lambda _m: json.dumps(val, ensure_ascii=False), rec["source"], count=1)
    if kind == "s" and not isinstance(rec["value"], str):  # nombre d'origine : reste un nombre
        return val if re.fullmatch(r"-?\d+(\.\d+)?|0[oxb][0-9a-fA-F]+", val) else json.dumps(val)
    return json.dumps(val, ensure_ascii=False)


class DjangoSettingsEditorDialog(Gtk.Window):
    """Éditeur visuel de settings.py."""

    def __init__(self, parent, project_root: Path | None, get_config, log_callback=None):
        super().__init__()
        self.set_default_size(980, 760)
        if parent:
            self.set_transient_for(parent)
        enable_window_controls(self, t("widgets/django_settings_dialog.py:r:131:37"))

        self.log = log_callback or global_log
        self.project_root = project_root
        self.get_config = get_config
        self.settings_path = None
        self._settings_scan_guard: StaleGuard | None = None
        self._file_fields: dict[str, dict] = {}   # clé de champ -> réglage du fichier qui l'a rempli
        self._generic_rows: dict[tuple, dict] = {}  # (nom, ligne) -> ligne « autre réglage »

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.set_child(root)

        # ── Bandeau d'état : projet détecté ou non ──────────────────────────
        self.status_label = Gtk.Label(xalign=0)
        self.status_label.set_margin_start(12); self.status_label.set_margin_end(12)
        self.status_label.set_margin_top(10); self.status_label.set_margin_bottom(4)
        self._refresh_status_label()
        root.append(self.status_label)

        # find_settings_py() peut faire un rglob() sur tout le projet
        # (recherche directe de settings.py si manage.py ne donne pas de
        # piste) — potentiellement coûteux sur un gros projet : lancé sur
        # un thread d'arrière-plan (async_utils.run_async) pour ne jamais
        # geler l'interface pendant l'ouverture du dialogue. Le reste de
        # l'UI (sections ci-dessous) ne dépend pas de settings_path — seul
        # le bandeau d'état est mis à jour une fois le scan terminé.
        if project_root:
            prev_guard = getattr(self, "_settings_scan_guard", None)
            if prev_guard is not None:
                prev_guard.invalidate()  # un scan précédent encore en vol devient obsolète
            guard = self._settings_scan_guard = StaleGuard()

            def _work():
                path = find_settings_py(project_root)
                rows, err = [], None
                if path:
                    try:
                        rows = read_settings_assignments(path)
                    except Exception as exc:  # SyntaxError, fichier illisible...
                        err = exc
                return path, rows, err

            def _on_done(result, _g=guard):
                if _g.stale:
                    return
                self.settings_path = result[0]
                self._refresh_status_label()
                if result[2]:
                    self.status_line.set_label(tf("widgets/django_settings_dialog.py:detecte:erreur_lecture", result[2]))
                else:
                    self._load_file_values(result[1])

            run_async(_work, on_done=_on_done, log=self.log)

        if not project_root:
            root.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:65:41"), xalign=0, margin_start=12))
            return

        scroller = Gtk.ScrolledWindow(); scroller.set_vexpand(True)
        root.append(scroller)
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(content, 12)
        scroller.set_child(content)

        cfg = get_config()
        self._rows: dict[str, Gtk.Widget] = {}
        self._section_switches: dict[str, Gtk.Switch] = {}

        self._build_database_section(content, cfg)
        self._build_cache_section(content, cfg)
        self._build_static_media_section(content)
        self._build_email_section(content)
        self._build_security_section(content)
        self._build_auth_section(content)
        self._build_sessions_uploads_section(content)
        self._build_i18n_section(content)
        self._build_cors_section(content)
        self._build_drf_section(content)
        self._build_logging_section(content)
        self._build_generic_section(content)

        # ── Application ──────────────────────────────────────────────────────
        sep = Gtk.Separator(); sep.set_margin_top(6); sep.set_margin_bottom(6); root.append(sep)
        apply_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(apply_box, 12)

        btn_row = Gtk.Box(spacing=8)
        btn_reload = icon_button("refresh")
        btn_reload.connect("clicked", self._reload)
        btn_row.append(btn_reload)
        btn_cluster = Gtk.Button(icon_name="network-workgroup-symbolic")
        btn_cluster.set_tooltip_text(t("widgets/django_settings_dialog.py:cluster:t_bouton"))
        btn_cluster.connect("clicked", self._use_cluster)
        btn_row.append(btn_cluster)
        btn_apply = Gtk.Button(icon_name="emblem-ok-symbolic")
        btn_apply.set_tooltip_text(t("widgets/django_settings_dialog.py:117:38"))
        btn_apply.add_css_class("suggested-action")
        btn_apply.connect("clicked", self._on_apply)
        btn_row.append(btn_apply)
        apply_box.append(btn_row)

        self.status_line = Gtk.Label(label="", xalign=0)
        apply_box.append(self.status_line)
        root.append(apply_box)

    def _refresh_status_label(self):
        if self.project_root and self.settings_path:
            self.status_label.set_label(tf("widgets/django_settings_dialog.py:133:42", self.settings_path))
        elif self.project_root:
            self.status_label.set_label(t("widgets/django_settings_dialog.py:134:41"))
        else:
            self.status_label.set_label(t("widgets/django_settings_dialog.py:136:41"))

    # ── Sections ─────────────────────────────────────────────────────────────

    def _section_header(self, container: Gtk.Box, key: str, title: str, default_on: bool = True) -> Gtk.Box:
        frame = Gtk.Frame(label=title)
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(inner, 10)
        frame.set_child(inner)
        container.append(frame)

        row = Gtk.Box(spacing=8)
        sw = Gtk.Switch(active=default_on); sw.set_valign(Gtk.Align.CENTER)
        row.append(sw)
        row.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:150:36")))
        inner.append(row)
        self._section_switches[key] = sw
        return inner

    def _entry(self, parent: Gtk.Box, key: str, label: str, value: str, password: bool = False) -> Gtk.Entry:
        row = Gtk.Box(spacing=8)
        lbl = Gtk.Label(label=label, xalign=0); lbl.set_size_request(220, -1)
        row.append(lbl)
        entry = Gtk.PasswordEntry() if password else Gtk.Entry()
        if password:
            entry.set_show_peek_icon(True)
            entry.set_text(value)
        else:
            entry.set_text(value)
        entry.set_hexpand(True)
        row.append(entry)
        parent.append(row)
        self._rows[key] = entry
        return entry

    def _switch(self, parent: Gtk.Box, key: str, label: str, value: bool) -> Gtk.Switch:
        row = Gtk.Box(spacing=8)
        sw = Gtk.Switch(active=value); sw.set_valign(Gtk.Align.CENTER)
        row.append(sw); row.append(Gtk.Label(label=label))
        parent.append(row)
        self._rows[key] = sw
        return sw

    def _combo(self, parent: Gtk.Box, key: str, label: str, options: list[str], selected: int = 0) -> Gtk.DropDown:
        row = Gtk.Box(spacing=8)
        lbl = Gtk.Label(label=label, xalign=0); lbl.set_size_request(220, -1)
        row.append(lbl)
        dd = Gtk.DropDown.new_from_strings(options)
        dd.set_selected(selected)
        row.append(dd)
        parent.append(row)
        self._rows[key] = dd
        return dd

    def _val(self, key: str):
        """Valeur du champ prête à être insérée entre guillemets dans le code généré."""
        return _esc(self._raw(key))

    def _raw(self, key: str):
        w = self._rows[key]
        if isinstance(w, Gtk.PasswordEntry):
            return w.get_text()
        if isinstance(w, Gtk.Entry):
            return w.get_text()
        if isinstance(w, Gtk.Switch):
            return w.get_active()
        if isinstance(w, Gtk.DropDown):
            model = w.get_model()
            return model.get_string(w.get_selected())
        return ""

    def _build_database_section(self, content: Gtk.Box, cfg: dict):
        inner = self._section_header(content, "DATABASES", t("widgets/django_settings_dialog.py:r:311:59"))
        sync = self._switch(inner, "pg_sync", t("widgets/django_settings_dialog.py:r:312:46"), True)
        sync.connect("state-set", lambda s, state: self._toggle_pg_sync(state))

        host_default = cfg.get("pg_bind_ip", "") or "127.0.0.1"
        if host_default == "0.0.0.0":
            host_default = "127.0.0.1"  # l'app se connecte toujours en local, "0.0.0.0" n'est qu'une adresse d'écoute
        self._entry(inner, "pg_host", t("widgets/django_settings_dialog.py:r:318:38"), host_default)
        self._entry(inner, "pg_port", "Port", "5432")
        self._entry(inner, "pg_name", t("widgets/django_settings_dialog.py:r:320:38"), cfg.get("pg_db_name", "") or "ma_base")
        self._entry(inner, "pg_user", "Utilisateur", cfg.get("pg_db_user", "") or "mon_user")
        self._entry(inner, "pg_password", t("widgets/django_settings_dialog.py:r:322:42"), cfg.get("pg_db_password", "") or "", password=True)
        self._entry(inner, "pg_conn_max_age", "CONN_MAX_AGE (secondes)", "60")
        self._combo(inner, "pg_sslmode", "Mode SSL", ["prefer", "require", "disable", "allow"], 0)
        self._switch(inner, "pg_atomic_requests", t("widgets/django_settings_dialog.py:r:325:50"), False)
        self._switch(inner, "pg_conn_health_checks", "CONN_HEALTH_CHECKS", True)

        sep = Gtk.Separator(); sep.set_margin_top(6); sep.set_margin_bottom(2); inner.append(sep)
        inner.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:226:38"), xalign=0))
        split = self._switch(inner, "pg_split", t("widgets/django_settings_dialog.py:r:330:48"), False)
        split.connect("state-set", lambda s, state: self._toggle_pg_split(state))
        self._entry(inner, "pg_replica_hosts", t("widgets/django_settings_dialog.py:r:332:47"), cfg.get("pg_primary_host", "") or "")
        self._entry(inner, "pg_replica_port", t("widgets/django_settings_dialog.py:r:333:46"), cfg.get("pg_primary_port", "5432") or "5432")

        # Les deux bascules ne sont appliquées qu'une fois TOUTES les lignes de
        # la section construites : _toggle_pg_sync()/_toggle_pg_split() lisent
        # déjà "pg_split" (et les champs réplica) — les appeler plus tôt lève
        # un KeyError sur une ligne pas encore créée.
        self._toggle_pg_sync(True)
        self._toggle_pg_split(False)

    def _toggle_pg_sync(self, state: bool):
        for k in ("pg_host", "pg_port", "pg_name", "pg_user", "pg_password"):
            self._rows[k].set_sensitive(not state)

    def _toggle_pg_split(self, state: bool):
        self._rows["pg_replica_hosts"].set_sensitive(state)
        self._rows["pg_replica_port"].set_sensitive(state)

    def _build_cache_section(self, content: Gtk.Box, cfg: dict):
        inner = self._section_header(content, "CACHES", "🔴 Cache / Redis", default_on=True)
        sync = self._switch(inner, "redis_sync", t("widgets/django_settings_dialog.py:r:352:49"), True)
        sync.connect("state-set", lambda s, state: self._toggle_redis_sync(state))
        self._entry(inner, "redis_host", t("widgets/django_settings_dialog.py:r:354:41"), cfg.get("redis_ip", "") or "127.0.0.1")
        self._entry(inner, "redis_port", "Port", str(cfg.get("redis_port", "") or "6379"))
        self._switch(inner, "redis_tls", t("widgets/django_settings_dialog.py:redis_tls"), False)
        self._entry(inner, "redis_timeout", "TIMEOUT (secondes)", "300")
        self._entry(inner, "redis_key_prefix", "KEY_PREFIX", "")
        self._switch(inner, "redis_sessions", t("widgets/django_settings_dialog.py:r:358:46"), False)
        self._switch(inner, "redis_channels", "Configurer CHANNEL_LAYERS (Django Channels / WebSocket)", False)

        sep = Gtk.Separator(); sep.set_margin_top(6); sep.set_margin_bottom(2); inner.append(sep)
        inner.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:261:38"), xalign=0))
        r_split = self._switch(inner, "redis_split", t("widgets/django_settings_dialog.py:r:363:53"), False)
        r_split.connect("state-set", lambda s, state: self._toggle_redis_split(state))
        self._entry(inner, "redis_replica_hosts", t("widgets/django_settings_dialog.py:r:365:50"), "")
        self._entry(inner, "redis_replica_port", t("widgets/django_settings_dialog.py:r:366:49"), "6379")
        self._toggle_redis_split(False)

        self._toggle_redis_sync(True)

    def _toggle_redis_split(self, state: bool):
        self._rows["redis_replica_hosts"].set_sensitive(state)
        self._rows["redis_replica_port"].set_sensitive(state)

    def _toggle_redis_sync(self, state: bool):
        self._rows["redis_host"].set_sensitive(not state)
        self._rows["redis_port"].set_sensitive(not state)

    def _build_static_media_section(self, content: Gtk.Box):
        inner = self._section_header(content, "STATIC_MEDIA", t("widgets/django_settings_dialog.py:r:380:62"), default_on=True)
        self._entry(inner, "static_url", "STATIC_URL", "/static/")
        self._entry(inner, "media_url", "MEDIA_URL", "/media/")
        nfs = self._switch(inner, "nfs_storage", t("widgets/django_settings_dialog.py:r:383:49"), False)
        nfs.connect("state-set", lambda s, state: self._toggle_nfs(state))
        self._entry(inner, "static_root", t("widgets/django_settings_dialog.py:r:385:42"), "staticfiles")
        self._entry(inner, "media_root", t("widgets/django_settings_dialog.py:r:386:41"), "media")
        self._toggle_nfs(False)

    def _toggle_nfs(self, state: bool):
        static_row = self._rows["static_root"]
        media_row = self._rows["media_root"]
        if state:
            if static_row.get_text() in ("staticfiles", ""):
                static_row.set_text(t("widgets/django_settings_dialog.py:295:37"))
            if media_row.get_text() in ("media", ""):
                media_row.set_text(t("widgets/django_settings_dialog.py:297:36"))
        else:
            if static_row.get_text().startswith("/"):
                static_row.set_text("staticfiles")
            if media_row.get_text().startswith("/"):
                media_row.set_text("media")

    def _build_email_section(self, content: Gtk.Box):
        inner = self._section_header(content, "EMAIL", "📧 Email (SMTP)", default_on=False)
        self._entry(inner, "email_host", "EMAIL_HOST", "smtp.example.com")
        self._entry(inner, "email_port", "EMAIL_PORT", "587")
        self._entry(inner, "email_user", "EMAIL_HOST_USER", "")
        self._entry(inner, "email_password", "EMAIL_HOST_PASSWORD", "", password=True)
        self._switch(inner, "email_tls", "EMAIL_USE_TLS", True)
        self._switch(inner, "email_ssl", "EMAIL_USE_SSL", False)
        self._entry(inner, "email_from", "DEFAULT_FROM_EMAIL", "")

    def _build_security_section(self, content: Gtk.Box):
        inner = self._section_header(content, "SECURITY", t("widgets/django_settings_dialog.py:r:414:58"), default_on=True)
        self._switch(inner, "sec_debug", t("widgets/django_settings_dialog.py:r:415:41"), False)
        self._entry(inner, "sec_allowed_hosts", t("widgets/django_settings_dialog.py:r:416:48"), "127.0.0.1,localhost,[::1]")
        self._entry(inner, "sec_csrf_origins", t("widgets/django_settings_dialog.py:r:417:47"), "")
        self._switch(inner, "sec_ssl_redirect", "SECURE_SSL_REDIRECT", False)
        self._switch(inner, "sec_session_secure", "SESSION_COOKIE_SECURE", False)
        self._switch(inner, "sec_csrf_secure", "CSRF_COOKIE_SECURE", False)
        self._entry(inner, "sec_hsts", t("widgets/django_settings_dialog.py:r:421:39"), "0")
        self._combo(inner, "sec_xfo", "X_FRAME_OPTIONS", ["DENY", "SAMEORIGIN"], 0)

    def _build_auth_section(self, content: Gtk.Box):
        inner = self._section_header(content, "AUTH", "🔑 Authentification", default_on=True)
        self._switch(inner, "auth_validators", t("widgets/django_settings_dialog.py:r:426:47"), True)
        self._entry(inner, "auth_login_url", "LOGIN_URL", "/connexion/")
        self._entry(inner, "auth_login_redirect", "LOGIN_REDIRECT_URL", "/")
        self._entry(inner, "auth_logout_redirect", "LOGOUT_REDIRECT_URL", "/")

    def _build_logging_section(self, content: Gtk.Box):
        inner = self._section_header(content, "LOGGING", "📝 Journalisation (logging)", default_on=False)
        self._entry(inner, "log_dir", t("widgets/django_settings_dialog.py:r:433:38"), "logs")
        self._combo(inner, "log_level", "Niveau", ["DEBUG", "INFO", "WARNING", "ERROR"], 1)

    def _build_sessions_uploads_section(self, content: Gtk.Box):
        inner = self._section_header(content, "SESSIONS_UPLOADS", t("widgets/django_settings_dialog.py:r:437:66"), default_on=False)
        self._entry(inner, "session_cookie_age", "SESSION_COOKIE_AGE (secondes)", "1209600")
        self._switch(inner, "session_expire_browser", "SESSION_EXPIRE_AT_BROWSER_CLOSE", False)
        self._switch(inner, "session_save_every", "SESSION_SAVE_EVERY_REQUEST", False)
        self._entry(inner, "upload_max_memory_mb", "FILE_UPLOAD_MAX_MEMORY_SIZE (Mo)", "2.5")
        self._entry(inner, "data_upload_max_mb", "DATA_UPLOAD_MAX_MEMORY_SIZE (Mo)", "2.5")
        self._entry(inner, "upload_permissions", "FILE_UPLOAD_PERMISSIONS (octal)", "0o644")

    def _build_i18n_section(self, content: Gtk.Box):
        inner = self._section_header(content, "I18N", "🌍 Internationalisation", default_on=True)
        self._combo(inner, "i18n_language", "LANGUAGE_CODE", ["fr-fr", "en-us", "es-es", "de-de"], 0)
        self._entry(inner, "i18n_timezone", "TIME_ZONE", "Europe/Paris")
        self._switch(inner, "i18n_use_i18n", "USE_I18N", True)
        self._switch(inner, "i18n_use_tz", "USE_TZ", True)

    def _build_cors_section(self, content: Gtk.Box):
        inner = self._section_header(content, "CORS", "🌐 CORS (django-cors-headers)", default_on=False)
        inner.append(Gtk.Label(
            label=t("widgets/django_settings_dialog.py:357:19"),
            xalign=0, wrap=True, css_classes=["dim-label"]))
        allow_all = self._switch(inner, "cors_allow_all", "CORS_ALLOW_ALL_ORIGINS", False)
        allow_all.connect("state-set", lambda s, state: self._toggle_cors_all(state))
        self._entry(inner, "cors_origins", t("widgets/django_settings_dialog.py:r:459:43"), "http://localhost:3000")
        self._switch(inner, "cors_credentials", "CORS_ALLOW_CREDENTIALS", False)
        self._toggle_cors_all(False)

    def _toggle_cors_all(self, state: bool):
        self._rows["cors_origins"].set_sensitive(not state)

    def _build_drf_section(self, content: Gtk.Box):
        inner = self._section_header(content, "DRF", "🧩 Django REST Framework", default_on=False)
        inner.append(Gtk.Label(
            label=t("widgets/django_settings_dialog.py:372:19"),
            xalign=0, wrap=True, css_classes=["dim-label"]))
        self._combo(inner, "drf_auth", t("widgets/django_settings_dialog.py:r:471:39"),
                    ["SessionAuthentication", "TokenAuthentication", "Session + Token"], 0)
        self._combo(inner, "drf_permission", t("widgets/django_settings_dialog.py:r:473:45"),
                    ["AllowAny", "IsAuthenticated", "IsAuthenticatedOrReadOnly"], 2)
        self._entry(inner, "drf_page_size", "PAGE_SIZE", "20")

    # ── Reflet du fichier réel ───────────────────────────────────────────────

    def _reload(self, *_):
        """Relit settings.py (après Appliquer, ou à la demande) et remet les champs à jour."""
        if not self.settings_path:
            return
        path = self.settings_path
        run_async(lambda: read_settings_assignments(path), on_done=self._load_file_values,
                  on_error=lambda exc: self.status_line.set_label(
                      tf("widgets/django_settings_dialog.py:detecte:erreur_lecture", exc)), log=self.log)

    def _use_cluster(self, *_):
        """Règle base, réplica et Redis sur les noms de rôle du cluster (db-ecriture, db-lecture, redis) ; à vérifier puis Appliquer."""
        cfg = self.get_config()
        r = _cr.reglages_django({**_cr.DEFAUTS, **(cfg.get("cluster_dns") or {})}, cfg.get("cluster_noeuds") or [], cfg)
        if not r:
            return self.status_line.set_label(t("widgets/django_settings_dialog.py:cluster:aucun"))
        for cle, section in (("pg_sync", "DATABASES"), ("redis_sync", "CACHES")):
            if cle in r and section in self._section_switches:
                self._section_switches[section].set_active(True)
        for cle, val in r.items():
            self._set_widget(cle, val)
        self.status_line.set_label(tf("widgets/django_settings_dialog.py:cluster:applique", len(r)))

    def _set_widget(self, key: str, disp):
        w = self._rows[key]
        if isinstance(w, Gtk.Switch):
            w.set_active(disp)
        elif isinstance(w, Gtk.DropDown):
            model = w.get_model()
            names = [model.get_string(i) for i in range(model.get_n_items())]
            if disp not in names:  # valeur du fichier absente de la liste proposée : on l'ajoute
                model.append(disp)
                names.append(disp)
            w.set_selected(names.index(disp))
        else:
            w.set_text(disp)

    def _load_file_values(self, rows: list):
        """Reflète settings.py : champs préremplis avec les vraies valeurs, sections décochées quand le
        développeur a déjà écrit ces réglages à la main, et liste de tout le reste."""
        self._file_fields = {}
        blocks = {r["block"] for r in rows if r["block"]}
        last = {r["name"]: r for r in rows if r["top"]}  # la dernière assignation l'emporte
        shown = set()
        for name, (section, key, kind) in _FIELDS.items():
            rec = last.get(name)
            disp = _display(kind, rec) if rec else None
            if disp is None:
                continue
            self._set_widget(key, disp)
            shown.add((name, rec["line"]))
            self._file_fields[key] = {"name": name, "line": rec["line"], "kind": kind, "rec": rec,
                                      "section": section, "managed": bool(rec["block"])}
        if any(k in self._file_fields for k in ("static_root", "media_root")):
            self._rows["nfs_storage"].set_active(any(self._raw(k).startswith("/") for k in ("static_root", "media_root")))
        for f_key, f in self._file_fields.items():
            f["orig"] = self._raw(f_key)  # lu après coup : une bascule a pu ajuster le champ
        owned = {n: v[0] for n, v in _FIELDS.items()} | _COMPOSITES
        for section, sw in self._section_switches.items():
            if section in blocks:
                sw.set_active(True)
            elif any(owned.get(r["name"]) == section and not r["block"] for r in rows):
                sw.set_active(False)  # déjà écrit à la main dans le fichier : ne pas l'écraser par des valeurs par défaut
        self._fill_generic(rows, shown)

    # ── Autres réglages : tout ce que le fichier contient en plus ────────────

    def _build_generic_section(self, content: Gtk.Box):
        frame = Gtk.Frame(label=t("widgets/django_settings_dialog.py:detecte:titre"))
        inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(inner, 10)
        frame.set_child(inner)
        content.append(frame)
        inner.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:detecte:aide"),
                               xalign=0, wrap=True, css_classes=["dim-label"]))
        self._generic_list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        inner.append(self._generic_list)

    def _fill_generic(self, rows: list, shown: set):
        while (child := self._generic_list.get_first_child()) is not None:
            self._generic_list.remove(child)
        self._generic_rows = {}
        todo = [r for r in rows if r["name"].isupper() and not r["block"] and (r["name"], r["line"]) not in shown]
        for r in todo:
            dup = sum(1 for o in todo if o["name"] == r["name"]) > 1
            self._add_generic_row(r, f"{r['name']} ({r['line']})" if dup else r["name"])
        if not todo:
            self._generic_list.append(Gtk.Label(label=t("widgets/django_settings_dialog.py:detecte:vide"),
                                                xalign=0, css_classes=["dim-label"]))

    def _add_generic_row(self, rec: dict, label: str):
        v, name = rec["value"], rec["name"]
        row = Gtk.Box(spacing=8)
        lbl = Gtk.Label(label=label, xalign=0, yalign=0, selectable=True)
        lbl.set_size_request(220, -1)
        row.append(lbl)
        if isinstance(v, bool):
            w = Gtk.Switch(active=v, valign=Gtk.Align.START)
            get, orig, kind = w.get_active, v, "b"
        else:
            is_str = isinstance(v, str) and "\n" not in v
            text = v if is_str else (rec["source"] or "")
            if "\n" in text or len(text) > 90:
                tv = Gtk.TextView(monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
                _installer_autoclose(tv, "python")
                buf = tv.get_buffer()
                buf.set_text(text)
                w = Gtk.ScrolledWindow(hexpand=True, min_content_height=70, max_content_height=220,
                                       propagate_natural_height=True)
                w.set_child(tv)
                get = lambda b=buf: b.get_text(b.get_start_iter(), b.get_end_iter(), False)
            else:
                secret = is_str and any(k in name for k in ("PASSWORD", "SECRET", "TOKEN", "KEY"))
                w = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry()
                w.set_text(text)
                w.set_hexpand(True)
                get = w.get_text
            orig, kind = text, ("s" if is_str else "x")
        row.append(w)
        self._generic_list.append(row)
        self._generic_rows[(name, rec["line"])] = {"kind": kind, "orig": orig, "get": get}

    def _file_changes(self) -> dict:
        """{(nom, ligne): expression} des seuls réglages du fichier modifiés dans l'éditeur. Les champs
        d'une section cochée passent par son bloc ; ici, uniquement ceux écrits à la main dans le fichier."""
        changes = {}
        for key, f in self._file_fields.items():
            if f["managed"] or self._section_switches[f["section"]].get_active() or self._raw(key) == f["orig"]:
                continue
            try:
                changes[(f["name"], f["line"])] = _to_source(f["kind"], self._raw(key), f["rec"])
            except ValueError:
                raise ValueError(tf("widgets/django_settings_dialog.py:detecte:erreur_valeur", f["name"])) from None
        for (name, line), g in self._generic_rows.items():
            cur = g["get"]()
            if cur == g["orig"]:
                continue
            if g["kind"] == "b":
                changes[(name, line)] = _b(cur)
            elif g["kind"] == "s":
                changes[(name, line)] = json.dumps(cur, ensure_ascii=False)
            else:
                try:
                    ast.parse(cur.strip(), mode="eval")
                except SyntaxError:
                    raise ValueError(tf("widgets/django_settings_dialog.py:detecte:erreur_valeur", name)) from None
                changes[(name, line)] = cur.strip()
        return changes

    # ── Génération des blocs ─────────────────────────────────────────────────

    def _gen_database(self) -> str:
        if self._val("pg_sync"):
            cfg = self.get_config()
            host = cfg.get("pg_bind_ip", "") or "127.0.0.1"
            if host == "0.0.0.0":
                host = "127.0.0.1"
            host = _esc(host)
            port, name, user, pwd = "5432", _esc(cfg.get("pg_db_name", "")), _esc(cfg.get("pg_db_user", "")), _esc(cfg.get("pg_db_password", ""))
        else:
            host, port, name, user, pwd = (self._val("pg_host"), self._val("pg_port"),
                                            self._val("pg_name"), self._val("pg_user"), self._val("pg_password"))
        conn_max_age = self._val("pg_conn_max_age") or "60"
        sslmode = self._val("pg_sslmode")
        lines = [
            "DATABASES = {",
            '    "default": {',
            '        "ENGINE": "django.db.backends.postgresql",',
            f'        "NAME": "{name}",',
            f'        "USER": "{user}",',
            f'        "PASSWORD": "{pwd}",',
            f'        "HOST": "{host}",',
            f'        "PORT": "{port}",',
            f'        "CONN_MAX_AGE": {conn_max_age or 0},',
            f'        "CONN_HEALTH_CHECKS": {_b(self._val("pg_conn_health_checks"))},',
            f'        "ATOMIC_REQUESTS": {_b(self._val("pg_atomic_requests"))},',
            f'        "OPTIONS": {{"sslmode": "{sslmode}"}},',
            "    },",
        ]
        replica_names = []
        if self._val("pg_split"):
            cfg = self.get_config()
            raw_hosts = self._val("pg_replica_hosts") or (cfg.get("pg_primary_host", "") or host)
            r_hosts = [h.strip() for h in raw_hosts.split(",") if h.strip()]
            r_port = self._val("pg_replica_port") or "5432"
            for i, r_host in enumerate(r_hosts):
                alias = "replica" if len(r_hosts) == 1 else f"replica{i}"
                replica_names.append(alias)
                lines += [
                    f'    "{alias}": {{',
                    '        "ENGINE": "django.db.backends.postgresql",',
                    f'        "NAME": "{name}",',
                    f'        "USER": "{user}",',
                    f'        "PASSWORD": "{pwd}",',
                    f'        "HOST": "{r_host}",',
                    f'        "PORT": "{r_port}",',
                    f'        "CONN_MAX_AGE": {conn_max_age or 0},',
                    "    },",
                ]
        lines.append("}")
        if replica_names:
            lines += [
                "",
                "# Répartition : écriture toujours sur ce PC (\"default\"), lecture répartie",
                "# au hasard entre les réplicas ci-dessus (un PC lecteur = un réplica).",
                "# Voir db_router.py, généré à côté de settings.py.",
                f"DATABASE_REPLICAS = {replica_names!r}",
                'DATABASE_ROUTERS = ["' + self._router_module() + '.PrimaryReplicaRouter"]',
            ]
        return "\n".join(lines)

    def _router_module(self) -> str:
        """Nom de module Python pour db_router.py, déduit du package de settings.py."""
        if self.settings_path:
            return self.settings_path.parent.name + ".db_router"
        return "db_router"

    def _gen_cache(self) -> str:
        if self._val("redis_sync"):
            cfg = self.get_config()
            host = cfg.get("redis_ip", "") or "127.0.0.1"
            port = str(cfg.get("redis_port", "") or "6379")
        else:
            host, port = self._val("redis_host"), self._val("redis_port")
        timeout = self._val("redis_timeout") or "300"
        key_prefix = self._val("redis_key_prefix")

        def _cache_entry(alias: str, h: str, p: str) -> list[str]:
            entry = [f'    "{alias}": {{', '        "BACKEND": "django_redis.cache.RedisCache",',
                      f'        "LOCATION": "redis{"s" if self._val("redis_tls") else ""}://{h}:{p}/1",', f'        "TIMEOUT": {timeout},']
            if key_prefix:
                entry.append(f'        "KEY_PREFIX": "{key_prefix}",')
            tls = ', "CONNECTION_POOL_KWARGS": {"ssl_cert_reqs": None}' if self._val("redis_tls") else ""
            entry += [f'        "OPTIONS": {{"CLIENT_CLASS": "django_redis.client.DefaultClient"{tls}}},', "    },"]
            return entry

        lines = ["CACHES = {"] + _cache_entry("default", host, port)

        read_aliases = []
        if self._val("redis_split"):
            r_hosts = [h.strip() for h in self._val("redis_replica_hosts").split(",") if h.strip()]
            r_port = self._val("redis_replica_port") or "6379"
            for i, r_host in enumerate(r_hosts):
                alias = "read" if len(r_hosts) == 1 else f"read{i}"
                read_aliases.append(alias)
                lines += _cache_entry(alias, r_host, r_port)
        lines.append("}")
        if read_aliases:
            read_list = ", ".join(f"CACHES['{a}']" for a in read_aliases)
            lines += [
                "",
                f"# CACHES['default'] sert à écrire (ce PC) ; {read_list} à lire",
                "# depuis les réplicas — à utiliser explicitement (caches['read'].get(...)) là où",
                "# seule la lecture est nécessaire.",
            ]
        if self._val("redis_sessions"):
            lines += ["", 'SESSION_ENGINE = "django.contrib.sessions.backends.cache"', 'SESSION_CACHE_ALIAS = "default"']
        if self._val("redis_channels"):
            hote = (f'{{"address": "rediss://{host}:{port}", "ssl_cert_reqs": None}}' if self._val("redis_tls")
                    else f'("{host}", {port})')
            lines += [
                "",
                "CHANNEL_LAYERS = {",
                '    "default": {',
                '        "BACKEND": "channels_redis.core.RedisChannelLayer",',
                f'        "CONFIG": {{"hosts": [{hote}]}},',
                "    },",
                "}",
            ]
        return "\n".join(lines)

    def _gen_static_media(self) -> str:
        static_url, media_url = self._val("static_url"), self._val("media_url")
        static_root, media_root = self._val("static_root"), self._val("media_root")
        nfs = self._val("nfs_storage")
        static_expr = f'Path("{static_root}")' if nfs else f'BASE_DIR / "{static_root}"'
        media_expr = f'Path("{media_root}")' if nfs else f'BASE_DIR / "{media_root}"'
        return "\n".join([
            f'STATIC_URL = "{static_url}"',
            f"STATIC_ROOT = {static_expr}",
            f'MEDIA_URL = "{media_url}"',
            f"MEDIA_ROOT = {media_expr}",
        ])

    def _gen_email(self) -> str:
        return "\n".join([
            'EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"',
            f'EMAIL_HOST = "{self._val("email_host")}"',
            f'EMAIL_PORT = {self._val("email_port") or 587}',
            f'EMAIL_USE_TLS = {_b(self._val("email_tls"))}',
            f'EMAIL_USE_SSL = {_b(self._val("email_ssl"))}',
            f'EMAIL_HOST_USER = "{self._val("email_user")}"',
            f'EMAIL_HOST_PASSWORD = "{self._val("email_password")}"',
            f'DEFAULT_FROM_EMAIL = "{self._val("email_from")}"',
        ])

    def _gen_security(self) -> str:
        hosts = [h.strip() for h in self._val("sec_allowed_hosts").split(",") if h.strip()]
        origins = [o.strip() for o in self._val("sec_csrf_origins").split(",") if o.strip()]
        hsts = self._val("sec_hsts") or "0"
        hsts_on = _b(int(hsts or 0) > 0)
        return "\n".join([
            f'DEBUG = {_b(self._val("sec_debug"))}',
            "ALLOWED_HOSTS = [" + ", ".join(f'"{h}"' for h in hosts) + "]",
            "CSRF_TRUSTED_ORIGINS = [" + ", ".join(f'"{o}"' for o in origins) + "]",
            f'SECURE_SSL_REDIRECT = {_b(self._val("sec_ssl_redirect"))}',
            f'SESSION_COOKIE_SECURE = {_b(self._val("sec_session_secure"))}',
            f'CSRF_COOKIE_SECURE = {_b(self._val("sec_csrf_secure"))}',
            f'SECURE_HSTS_SECONDS = {hsts}',
            f'SECURE_HSTS_INCLUDE_SUBDOMAINS = {hsts_on}',
            f'SECURE_HSTS_PRELOAD = {hsts_on}',
            f'X_FRAME_OPTIONS = "{self._val("sec_xfo")}"',
            "SECURE_CONTENT_TYPE_NOSNIFF = True",
        ])

    def _gen_auth(self) -> str:
        lines = []
        if self._val("auth_validators"):
            lines += [
                "AUTH_PASSWORD_VALIDATORS = [",
                '    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},',
                '    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 10}},',
                '    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},',
                '    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},',
                "]",
                "",
            ]
        lines += [
            f'LOGIN_URL = "{self._val("auth_login_url")}"',
            f'LOGIN_REDIRECT_URL = "{self._val("auth_login_redirect")}"',
            f'LOGOUT_REDIRECT_URL = "{self._val("auth_logout_redirect")}"',
        ]
        return "\n".join(lines)

    def _gen_logging(self) -> str:
        log_dir = self._val("log_dir") or "logs"
        level = self._val("log_level")
        return "\n".join([
            f'(BASE_DIR / "{log_dir}").mkdir(parents=True, exist_ok=True)',
            "LOGGING = {",
            '    "version": 1,',
            '    "disable_existing_loggers": False,',
            '    "formatters": {"verbose": {"format": "[{asctime}] {levelname} {name}: {message}", "style": "{"}},',
            '    "handlers": {',
            '        "console": {"class": "logging.StreamHandler", "formatter": "verbose"},',
            '        "file": {',
            '            "class": "logging.handlers.RotatingFileHandler",',
            f'            "filename": str(BASE_DIR / "{log_dir}" / "django.log"),',
            '            "maxBytes": 10 * 1024 * 1024,',
            '            "backupCount": 5,',
            '            "formatter": "verbose",',
            "        },",
            "    },",
            f'    "root": {{"handlers": ["console", "file"], "level": "{level}"}},',
            "}",
        ])

    def _gen_sessions_uploads(self) -> str:
        max_mem = self._val("upload_max_memory_mb") or "2.5"
        data_mem = self._val("data_upload_max_mb") or "2.5"
        perms = self._val("upload_permissions") or "0o644"
        return "\n".join([
            f'SESSION_COOKIE_AGE = {self._val("session_cookie_age") or 1209600}',
            f'SESSION_EXPIRE_AT_BROWSER_CLOSE = {_b(self._val("session_expire_browser"))}',
            f'SESSION_SAVE_EVERY_REQUEST = {_b(self._val("session_save_every"))}',
            f'FILE_UPLOAD_MAX_MEMORY_SIZE = {int(float(max_mem) * 1024 * 1024)}',
            f'DATA_UPLOAD_MAX_MEMORY_SIZE = {int(float(data_mem) * 1024 * 1024)}',
            f'FILE_UPLOAD_PERMISSIONS = {perms}',
        ])

    def _gen_i18n(self) -> str:
        return "\n".join([
            f'LANGUAGE_CODE = "{self._val("i18n_language")}"',
            f'TIME_ZONE = "{self._val("i18n_timezone") or "Europe/Paris"}"',
            f'USE_I18N = {_b(self._val("i18n_use_i18n"))}',
            f'USE_TZ = {_b(self._val("i18n_use_tz"))}',
        ])

    def _gen_cors(self) -> str:
        allow_all = self._val("cors_allow_all")
        lines = [
            "# Nécessite : pip install django-cors-headers, puis ajouter \"corsheaders\" à",
            "# INSTALLED_APPS et \"corsheaders.middleware.CorsMiddleware\" à MIDDLEWARE.",
            f'CORS_ALLOW_ALL_ORIGINS = {_b(allow_all)}',
        ]
        if not allow_all:
            origins = [o.strip() for o in self._val("cors_origins").split(",") if o.strip()]
            lines.append("CORS_ALLOWED_ORIGINS = [" + ", ".join(f'"{o}"' for o in origins) + "]")
        lines.append(f'CORS_ALLOW_CREDENTIALS = {_b(self._val("cors_credentials"))}')
        return "\n".join(lines)

    def _gen_drf(self) -> str:
        auth_map = {
            "SessionAuthentication": ['"rest_framework.authentication.SessionAuthentication"'],
            "TokenAuthentication": ['"rest_framework.authentication.TokenAuthentication"'],
            "Session + Token": [
                '"rest_framework.authentication.SessionAuthentication"',
                '"rest_framework.authentication.TokenAuthentication"',
            ],
        }
        auth_classes = auth_map.get(self._val("drf_auth"), auth_map["SessionAuthentication"])
        permission = self._val("drf_permission")
        page_size = self._val("drf_page_size") or "20"
        lines = [
            "# Nécessite : pip install djangorestframework, puis ajouter \"rest_framework\" à INSTALLED_APPS.",
            "REST_FRAMEWORK = {",
            '    "DEFAULT_AUTHENTICATION_CLASSES": [',
        ]
        lines += [f"        {c}," for c in auth_classes]
        lines += [
            "    ],",
            f'    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.{permission}"],',
            '    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",',
            f'    "PAGE_SIZE": {page_size},',
            "}",
        ]
        return "\n".join(lines)

    _SECTIONS = [
        ("DATABASES", "🐘 DATABASES", "_gen_database"),
        ("CACHES", "🔴 CACHES", "_gen_cache"),
        ("STATIC_MEDIA", "🗂 STATIC / MEDIA", "_gen_static_media"),
        ("EMAIL", "📧 EMAIL", "_gen_email"),
        ("SECURITY", "🔒 SÉCURITÉ", "_gen_security"),
        ("AUTH", "🔑 AUTH", "_gen_auth"),
        ("SESSIONS_UPLOADS", "📦 SESSIONS & UPLOADS", "_gen_sessions_uploads"),
        ("I18N", "🌍 I18N", "_gen_i18n"),
        ("CORS", "🌐 CORS", "_gen_cors"),
        ("DRF", "🧩 DRF", "_gen_drf"),
        ("LOGGING", "📝 LOGGING", "_gen_logging"),
    ]

    def _on_apply(self, *_):
        if not self.settings_path:
            self.status_line.set_label(t("widgets/django_settings_dialog.py:672:40"))
            return
        settings_path = self.settings_path

        # Lecture des widgets (get_text/get_active/...) faite ICI, sur le
        # thread principal — génère le contenu de chaque bloc actif tout de
        # suite ; seule l'ÉCRITURE DISQUE est ensuite déportée sur un thread
        # d'arrière-plan (async_utils.run_async). Toute valeur invalide
        # (nombre mal saisi, expression non Python) est signalée AVANT la
        # moindre écriture : rien n'est écrit à moitié.
        actions = []  # [("apply", key, body) | ("remove", key)]
        try:
            for key, title, gen_name in self._SECTIONS:
                if self._section_switches[key].get_active():
                    body = getattr(self, gen_name)()
                    ast.parse(body)
                    actions.append(("apply", key, body))
                else:
                    actions.append(("remove", key, None))
            changes = self._file_changes()
        except Exception as exc:
            self.status_line.set_label(tf("widgets/django_settings_dialog.py:688:41", exc))
            return
        write_router = self._val("pg_split")
        router_content = self._db_router_content() if write_router else None

        def _work():
            # Une seule sauvegarde .bak, AVANT la première écriture : chaque écriture la réécrivait
            # et elle ne gardait que l'état précédant la dernière. Les remplacements sur place passent
            # en premier (numéros de ligne lus avant que les blocs ne décalent le fichier).
            settings_path.with_suffix(settings_path.suffix + ".bak").write_text(
                settings_path.read_text(encoding="utf-8"), encoding="utf-8")
            if changes:
                write_settings_assignments(settings_path, changes, make_backup=False)
            for kind, key, body in actions:
                if kind == "apply":
                    apply_block(settings_path, key, body, make_backup=False)
                else:
                    remove_block(settings_path, key)
            if write_router:
                router_path = settings_path.parent / "db_router.py"
                router_path.write_text(router_content, encoding="utf-8")

        def _on_done(_result):
            self.status_line.set_label(tf("widgets/django_settings_dialog.py:685:41", settings_path.name))
            self.log(tf("widgets/django_settings_dialog.py:r:940:21", settings_path))
            self._reload()

        def _on_error(exc):
            self.status_line.set_label(tf("widgets/django_settings_dialog.py:688:41", exc))
            self.log(tf("widgets/django_settings_dialog.py:r:945:21", type(exc).__name__, exc))

        run_async(_work, on_done=_on_done, on_error=_on_error, log=self.log)

    def _db_router_content(self) -> str:
        """Génère le contenu de db_router.py à côté de settings.py pour la
        répartition lecture/écriture (pure génération de texte — sans I/O)."""
        return (
            '"""Généré par Serena : écriture toujours sur ce PC ("default"),\n'
            'lecture répartie au hasard entre les réplicas (DATABASE_REPLICAS,\n'
            'défini dans settings.py) — un réplica par PC lecteur."""\n'
            "import random\n"
            "from django.conf import settings\n\n"
            "class PrimaryReplicaRouter:\n"
            "    def db_for_read(self, model, **hints):\n"
            '        replicas = getattr(settings, "DATABASE_REPLICAS", None)\n'
            '        return random.choice(replicas) if replicas else "default"\n\n'
            "    def db_for_write(self, model, **hints):\n"
            '        return "default"\n\n'
            "    def allow_relation(self, obj1, obj2, **hints):\n"
            '        return True\n\n'
            "    def allow_migrate(self, db, app_label, model_name=None, **hints):\n"
            '        return db == "default"\n'
        )
