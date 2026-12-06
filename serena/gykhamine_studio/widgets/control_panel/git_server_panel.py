"""git_server_panel — « Serveur Git local » dans la rangée Git du Control Panel.

Lance et arrête git_server.py (processus séparé : il continue de servir tant que le panneau le garde, et s'arrête avec lui), affiche son
adresse, ouvre ses pages web, gère comptes / jetons / dépôts / collaborateurs (widgets/git_server_dialog.py) et publie le projet ouvert
sur ce serveur : au lieu de GitHub ou GitLab, `origin` pointe vers une machine du réseau local.

Premier démarrage : un compte « admin » est créé (mot de passe aléatoire, affiché une fois dans le journal) et son jeton est enregistré dans
le fichier d'identifiants de git (git_support) : `git clone / push / pull` depuis cette machine ne redemandent rien. Les autres postes se
connectent avec leur propre compte (ou un jeton) créé dans la fenêtre « Comptes et jetons »."""
import shutil
import sys
from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, GLib, Gtk

from ...config import work_subdir
from ...database import save_config, is_port_in_use
from ...erreurs import signaler_erreur
from ...i18n import t, tf, current_language
from ... import git_server as gsrv
from ...net_dualstack import http_url
from ... import git_support as gs

_P = "widgets/control_panel/git_server_panel.py:"
_ICONS = {"toggle": "system-run-symbolic", "toggle_stop": "system-shutdown-symbolic", "open": "web-browser-symbolic", "copy": "edit-copy-symbolic",
          "users": "system-users-symbolic", "repos": "drive-multidisk-symbolic", "publish": "document-send-symbolic",
          "settings": "applications-system-symbolic"}
_KEYS = ("toggle", "open", "copy", "users", "repos", "publish", "settings")


class GitServerMixin:
    """Méthodes de ControlPanel : serveur Git local (démarrage, comptes, dépôts, publication du projet)."""

    # ── construction ──
    def _build_git_server_row(self):
        lbl = Gtk.Label(label=t(_P + "titre")); lbl.add_css_class("dim-label"); lbl.set_xalign(0); lbl.set_margin_top(6); self.append(lbl)
        self._gsrv_status = Gtk.Label(xalign=0, wrap=True, selectable=True, hexpand=True)
        self._gsrv_status.add_css_class("dim-label")
        self._gsrv_lamp = Gtk.Label(label="⬤"); self._gsrv_lamp.add_css_class("status-dot-off"); self._register_dot("git_server", self._gsrv_lamp)   # même point que les serveurs Django
        st_row = Gtk.Box(spacing=6); st_row.append(self._gsrv_lamp); st_row.append(self._gsrv_status); self.append(st_row)
        grid = Gtk.Grid(); grid.set_column_spacing(6); grid.set_row_spacing(6)
        actions = {"toggle": self._gsrv_toggle, "open": self._gsrv_open, "copy": self._gsrv_copy, "users": self._gsrv_users,
                   "repos": self._gsrv_repos, "publish": self._gsrv_publish, "settings": self._gsrv_settings}
        for idx, key in enumerate(_KEYS):
            btn = Gtk.Button(icon_name=_ICONS[key], css_classes=["ctrl-btn"])
            btn.set_tooltip_text(t(_P + "tip:" + key))
            btn.connect("clicked", lambda _b, k=key: actions[k]())
            grid.attach(btn, idx % 3, idx // 3, 1, 1)
            if key == "toggle":
                self._gsrv_btn = btn
        self.append(grid)
        self._gsrv_refresh()
        GLib.timeout_add_seconds(2, self._gsrv_refresh)

    # ── état ──
    def _gsrv_params(self):
        cfg = self.get_config()
        root = Path(cfg.get("git_server_dir") or work_subdir("git_server"))
        try:
            port = int(cfg.get("git_server_port") or gsrv.DEFAULT_PORT)
        except (TypeError, ValueError):
            port = gsrv.DEFAULT_PORT
        return root, port, bool(cfg.get("git_server_lan", True)), cfg

    def _gsrv_store(self):
        return gsrv.Store(self._gsrv_params()[0])

    def _gsrv_alive(self):
        p = self.processes.get("git_server")
        return p is not None and p.poll() is None

    def _gsrv_url(self, local=False):
        _root, port, lan, _cfg = self._gsrv_params()
        return http_url('localhost' if local or not lan else gsrv.lan_ip(), port)

    def _gsrv_log(self, msg):
        GLib.idle_add(self.terminal._log, msg)

    def _gsrv_refresh(self):
        try:
            alive = self._gsrv_alive()
            self._gsrv_btn.set_icon_name(_ICONS["toggle_stop" if alive else "toggle"])
            self._gsrv_btn.set_tooltip_text(t(_P + ("tip:toggle_stop" if alive else "tip:toggle")))
            self._gsrv_status.set_text(tf(_P + "etat_actif", self._gsrv_url()) if alive else t(_P + "etat_arrete"))
            self._set_dot("git_server", bool(alive))
        except Exception:
            signaler_erreur()
        return True

    # ── identifiants de cette machine ──
    def _gsrv_creds(self):
        """Crée le compte admin au premier démarrage et enregistre un jeton pour git (localhost, 127.0.0.1, adresse du réseau). True si prêt."""
        try:
            root, port, _lan, _cfg = self._gsrv_params()
            store = gsrv.Store(root)
            hosts = [f"localhost:{port}", f"127.0.0.1:{port}", f"{gsrv.lan_ip()}:{port}"]
            first = gsrv.bootstrap(store)
            if first:
                user, password, token = first
                self._gsrv_log(tf(_P + "admin_cree", user, password))
            elif all(gs.token_for(h) for h in hosts):
                return True
            else:
                user = next((u for u, adm in store.users() if adm), None)
                if not user:
                    return False
                token, _ = store.new_token(user, "gscode")
            for h in hosts:
                gs.save_token(h, user, token)
            gs.ensure_global_helper(shutil.which("git") or "git")
            return True
        except Exception:
            signaler_erreur()
            return False

    # ── actions ──
    def _gsrv_toggle(self):
        if self._gsrv_alive():
            self._stop_process_group("git_server")
            return GLib.timeout_add(600, lambda: self._gsrv_refresh() and False)
        if not shutil.which("git"):
            return self.terminal._log(t("widgets/control_panel/git_commands.py:absent"))
        root, port, lan, _cfg = self._gsrv_params()
        if is_port_in_use(port):
            return self.terminal._log(tf(_P + "port_occupe", port))
        self._gsrv_creds()
        cmd = self._gsrv_command(["serve", "--root", str(root), "--host", "0.0.0.0" if lan else "127.0.0.1", "--port", str(port),
                                  "--lang", current_language()])
        self.terminal._log(tf(_P + "demarrage", self._gsrv_url()))
        self._run_cmd(cmd, name="git_server")
        GLib.timeout_add(900, lambda: self._gsrv_refresh() and False)

    @staticmethod
    def _gsrv_command(args):
        """Commande du serveur : le script git_server.py lui-même ; si l'application est compilée (module .so, pas de .py), le module est importé par le paquet."""
        f = Path(gsrv.__file__).resolve()
        if f.suffix == ".py":
            return [sys.executable, str(f)] + list(args)
        pkg_dir = f.parent
        code = f"import sys; sys.path.insert(0, {str(pkg_dir.parent)!r}); import importlib; sys.exit(importlib.import_module({pkg_dir.name + '.git_server'!r}).main(sys.argv[1:]))"
        return [sys.executable, "-c", code] + list(args)

    def _gsrv_need_running(self):
        if self._gsrv_alive():
            return True
        self.terminal._log(t(_P + "pas_demarre"))
        self.show_toast(t(_P + "pas_demarre"))
        return False

    def _gsrv_open(self):
        if self._gsrv_need_running():
            self._open_url_in_browser(self._gsrv_url(local=True))

    def _gsrv_copy(self):
        url = self._gsrv_url()
        Gdk.Display.get_default().get_clipboard().set(url)
        self.show_toast(tf(_P + "copie", url))

    def _gsrv_users(self):
        from ..git_server_dialog import show_users_dialog
        self._gsrv_creds_once()
        show_users_dialog(self.get_root(), self._gsrv_store(), self._arm_dialog, self.show_toast)

    def _gsrv_creds_once(self):
        """Ouvrir la fenêtre des comptes sur un serveur jamais démarré crée aussitôt le compte admin (sinon la liste serait vide)."""
        if not self._gsrv_store().users():
            self._gsrv_creds()

    def _gsrv_repos(self):
        from ..git_server_dialog import show_repos_dialog
        show_repos_dialog(self.get_root(), self._gsrv_store(), self._gsrv_url, self._open_url_in_browser, self._arm_dialog)

    def _gsrv_publish(self):
        git = shutil.which("git")
        if not git:
            return self.terminal._log(t("widgets/control_panel/git_commands.py:absent"))
        root = self.get_project_root()
        if not root:
            return self.terminal._log(t("widgets/control_panel/git_commands.py:pas_projet"))
        if not self._gsrv_need_running():
            return
        from ..git_server_dialog import show_publish_dialog
        _r, port, _lan, _cfg = self._gsrv_params()
        self._gsrv_creds_once()
        show_publish_dialog(self.get_root(), self._gsrv_store(), git, str(root), lambda key: f"http://localhost:{port}/{key}.git",
                            self._gsrv_creds, self._gsrv_log, None, self._arm_dialog)

    def _gsrv_settings(self):
        from ..git_server_dialog import show_settings_dialog
        root, port, lan, cfg = self._gsrv_params()

        def save(new_port, new_lan):
            new = dict(self.get_config())
            new["git_server_port"], new["git_server_lan"] = new_port, new_lan
            save_config(new)
            self.show_toast(t(_P + "reglages_ok"))
            self._gsrv_refresh()
        show_settings_dialog(self.get_root(), port, lan, str(root), self._gsrv_alive(), save, self._arm_dialog)
