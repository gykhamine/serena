"""git_commands — commandes Git du Control Panel (même principe que docker_commands.py : _run_cmd, cartes de boutons, dialogue de saisie).

Un bouton par commande de git_support.SPEC (état, modifications, branches, dépôt distant, outils). Le dépôt est celui du projet ouvert ;
« clone » range le dépôt dans <dossier de travail>/projects. La connexion à GitHub (ou autre hébergeur) est celle de git (assistant
d'identifiants du système) ; ce que git demanderait sur un terminal (identifiant, jeton, phrase secrète) passe par une fenêtre
(scripts/git_askpass.py). Les dernières saisies sont retenues par projet (conf/git_contexte.json)."""
import shlex
import shutil
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk
from ...config import set_margins, enable_window_controls, work_subdir
from ... import git_support
from ..responsive import buttons_as_list

_P = "widgets/control_panel/git_commands.py:"
_ICONS = {  # une icône par commande, jamais deux fois la même (contexte propre à chaque bouton)
    "status": "dialog-information-symbolic", "log": "document-open-recent-symbolic", "diff": "edit-find-replace-symbolic",
    "diff_staged": "checkbox-checked-symbolic", "show": "document-open-symbolic", "show_commit": "document-properties-symbolic",
    "branches": "view-list-symbolic", "remotes": "network-server-symbolic", "stashes": "folder-symbolic",
    "tags": "starred-symbolic", "config_list": "emblem-system-symbolic", "reflog": "appointment-soon-symbolic",
    "blame": "system-search-symbolic", "grep": "edit-find-symbolic", "add_all": "list-add-symbolic",
    "commit": "emblem-ok-symbolic", "commit_all": "emblem-default-symbolic", "commit_amend": "document-edit-symbolic",
    "unstage": "go-previous-symbolic", "restore": "edit-undo-symbolic", "reset": "document-revert-symbolic",
    "reset_hard": "edit-delete-symbolic", "clean": "edit-clear-all-symbolic", "stash": "document-save-symbolic",
    "stash_pop": "edit-paste-symbolic", "stash_drop": "user-trash-symbolic", "switch": "go-next-symbolic",
    "branch_new": "document-new-symbolic", "branch_rename": "accessories-text-editor-symbolic", "branch_delete": "edit-cut-symbolic",
    "branch_force_delete": "dialog-error-symbolic", "merge": "view-dual-symbolic", "merge_squash": "edit-select-all-symbolic", "merge_abort": "process-stop-symbolic",
    "rebase": "media-playlist-shuffle-symbolic", "rebase_abort": "media-playback-stop-symbolic", "rebase_continue": "media-playback-start-symbolic",
    "tag_new": "bookmark-new-symbolic", "tag_delete": "list-remove-symbolic", "cherry_pick": "emblem-favorite-symbolic",
    "revert": "object-rotate-left-symbolic", "clone": "folder-download-symbolic", "init": "folder-new-symbolic",
    "create_remote": "network-workgroup-symbolic", "remote_add": "insert-link-symbolic", "remote_url": "preferences-system-network-symbolic", "remote_remove": "network-offline-symbolic",
    "fetch": "emblem-synchronizing-symbolic", "pull": "go-down-symbolic", "pull_rebase": "network-receive-symbolic",
    "pull_from": "folder-remote-symbolic", "push": "go-up-symbolic", "push_upstream": "network-transmit-symbolic",
    "push_force": "dialog-warning-symbolic", "push_tags": "go-top-symbolic", "push_to": "send-to-symbolic",
    "config_set": "preferences-system-symbolic", "token_replace": "dialog-password-symbolic", "submodule_update": "application-x-addon-symbolic", "gc": "edit-clear-symbolic",
}
_GROUPS = (
    ("sub:etat", ("status", "log", "diff", "diff_staged", "show", "show_commit", "branches", "remotes", "stashes", "tags", "reflog", "blame", "grep")),
    ("sub:modifs", ("add_all", "commit", "commit_all", "commit_amend", "unstage", "restore", "reset", "reset_hard", "clean", "stash", "stash_pop", "stash_drop")),
    ("sub:branches", ("switch", "branch_new", "branch_rename", "branch_delete", "branch_force_delete", "merge", "merge_squash", "merge_abort", "rebase", "rebase_abort",
                      "rebase_continue", "tag_new", "tag_delete", "cherry_pick", "revert")),
    ("sub:distant", ("clone", "init", "create_remote", "remote_add", "remote_url", "remote_remove", "fetch", "pull", "pull_rebase", "pull_from", "push", "push_upstream",
                     "push_force", "push_tags", "push_to")),
    ("sub:outils", ("config_list", "config_set", "submodule_update", "gc", "token_replace")),   # 5e bouton : remplacer le jeton
)


class GitCommandsMixin:
    """Méthodes de ControlPanel : commandes Git (état, modifications, branches, dépôt distant) sur le projet ouvert."""

    def _build_git_section(self):
        """Une carte « Git » (titre `.control-section-title`, comme toutes les sections du panneau)."""
        sep = Gtk.Separator(); sep.set_margin_top(8); sep.set_margin_bottom(4); self.append(sep)
        lbl = Gtk.Label(label=t(_P + "titre")); lbl.add_css_class("control-section-title"); lbl.set_xalign(0); self.append(lbl)
        vis = Gtk.Button(css_classes=["suggested-action"], tooltip_text=t(_P + "visuel_tip"))   # vue Modifications façon GitHub Desktop (les boutons ci-dessous restent)
        row = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        row.append(Gtk.Image(icon_name="view-paged-symbolic")); row.append(Gtk.Label(label=t(_P + "visuel"), wrap=True))
        vis.set_child(row); vis.connect("clicked", lambda *_: self._open_git_changes()); vis.set_margin_top(6); self.append(vis)
        for sub, keys in _GROUPS:
            lbl_sub = Gtk.Label(label=t(_P + sub)); lbl_sub.add_css_class("dim-label"); lbl_sub.set_xalign(0); lbl_sub.set_margin_top(6); self.append(lbl_sub)
            grid = Gtk.Grid(); grid.set_column_spacing(6); grid.set_row_spacing(6)
            for idx, key in enumerate(keys):
                btn = Gtk.Button(icon_name=_ICONS[key], css_classes=["ctrl-btn"]); btn.set_tooltip_text(t(_P + "tip:" + key))
                btn.connect("clicked", lambda _, k=key: self._run_git(k))
                grid.attach(btn, idx % 3, idx // 3, 1, 1)
            self.append(grid)
        self._build_git_server_row()  # serveur Git local façon GitHub (widgets/control_panel/git_server_panel.py)

    def _open_git_changes(self):
        """Fenêtre « Modifications » : fichiers modifiés, diff coloré, commit, historique, branches, connexion par jeton (widgets/git_changes.py)."""
        if not shutil.which("git"):
            return self.terminal._log(t(_P + "absent"))
        from ..git_changes import open_git_changes
        open_git_changes(self)

    def _run_git(self, key):
        if key == "create_remote":
            return self._create_remote_repo()
        if key == "config_set":
            return self._git_identity_dialog()   # nom / e-mail en champs dédiés : plus besoin de taper « user.name » soi-même
        if key == "token_replace":
            return self._git_token_dialog()
        if git_support.SPEC[key][1]:
            return self._ask_git(key)  # le texte du dialogue prévient quand la commande détruit des données (restore, branch -D)
        if key in git_support.DESTRUCTIVE:
            return self._git_dialog(t(_P + "tip:" + key), tf(_P + "confirm", t(_P + "tip:" + key)), None, lambda _t: self._git_exec(key, "", True))
        self._git_exec(key, "")

    def _create_remote_repo(self):
        """Crée le dépôt distant du projet ouvert (GitHub, GitLab, Gitea…), le relie et envoie la branche (widgets/create_remote_dialog.py)."""
        git = shutil.which("git")
        if not git:
            return self.terminal._log(t(_P + "absent"))
        root = self.get_project_root()
        if not root:
            return self.terminal._log(t(_P + "pas_projet"))
        from ..create_remote_dialog import show_create_remote_dialog
        show_create_remote_dialog(self.get_root(), git, str(root), self.terminal._log, None, self._arm_dialog)

    def _git_exec(self, key, text, retract=False):
        """Construit les commandes (git_support.build) et les lance par _run_cmd dans le dossier du projet ouvert (clone : dossier des projets).
        Dossier sans dépôt : `git init` d'abord pour les commandes qui l'acceptent (INIT_FIRST), sinon message clair."""
        git = shutil.which("git")
        if not git:
            return self.terminal._log(t(_P + "absent"))
        try:
            steps, cwd = git_support.build(key, text, str(work_subdir("projects")))
        except ValueError:
            return self.terminal._log(t(_P + "invalide"))
        if cwd is None:
            root = self.get_project_root()
            if not root:
                return self.terminal._log(t(_P + "pas_projet"))
            cwd = str(root)
            if key != "init" and not git_support.in_repo(cwd):  # le projet peut être un sous-dossier d'un dépôt
                if key not in git_support.INIT_FIRST:
                    return self.terminal._log(tf(_P + "pas_depot", cwd))
                steps.insert(0, ["init"])
                self.terminal._log(t(_P + "init_auto"))
        env = git_support.env(git, cwd)
        if "GIT_AUTHOR_NAME" in env:
            self.terminal._log(tf(_P + "identite", env["GIT_AUTHOR_NAME"], env["GIT_AUTHOR_EMAIL"]))
        if len(steps) == 1:
            return self._run_cmd([git] + steps[0], cwd=cwd, extra_env=env, retract=retract)
        cmd = " && ".join(shlex.join([git] + s) for s in steps)  # enchaînement : arrêt à la première commande qui échoue
        self.terminal._log("▶ " + cmd)
        self._run_cmd(cmd, cwd=cwd, shell=True, extra_env=env, retract=retract)

    def _git_cache_path(self):
        return str(work_subdir("conf") / "git_contexte.json")

    def _ask_git(self, key):
        """Saisie demandée avant de lancer (message, branche, url…), préremplie par la dernière saisie du projet (jamais un message de commit)."""
        need = git_support.SPEC[key][1]
        root = "" if key == "clone" else str(self.get_project_root() or "")
        path = self._git_cache_path()
        cache = git_support.load(path)

        def _go(text):
            if need == "words":
                git_support.remember(cache, path, root, key, text)
            self._git_exec(key, text, True)
        self._git_dialog(tf(_P + "ask_titre", t(_P + "tip:" + key)), t(_P + "ask:" + key),
                         git_support.remembered(cache, root, key) if need == "words" else "", _go, key)

    def _git_global(self, git, *args):
        """git avec le même HOME que le reste de l'appli (git_support) ; (ok, sortie)."""
        import os, subprocess
        try:
            r = subprocess.run([git, *args], capture_output=True, text=True, timeout=15, env={**os.environ, "HOME": str(git_support._home())})
            return r.returncode == 0, (r.stdout or r.stderr).strip()
        except (OSError, subprocess.SubprocessError) as e:
            return False, str(e)

    def _form_dialog(self, title, fields, on_ok):
        """Dialogue à plusieurs champs. fields = [(étiquette, valeur initiale, secret)] ; on_ok(valeurs) -> None si accepté (le dialogue se
        ferme), sinon True pour le garder ouvert (saisie refusée). Retourne la liste des Gtk.Entry (pour le préremplissage dynamique)."""
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False); dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        entries = []
        for label, value, secret in fields:
            box.append(Gtk.Label(label=label, xalign=0, wrap=True))
            e = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry()
            e.set_hexpand(True)
            if value: e.set_text(value)
            e.connect("changed", lambda w: w.remove_css_class("error"))
            box.append(e); entries.append(e)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))

        def _do(*_):
            if not on_ok([e.get_text().strip() for e in entries], entries):
                dlg.close()
        btn_ok.connect("clicked", _do)
        entries[-1].connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()
        return entries

    def _git_identity_dialog(self):
        """Réglages globaux de Git : l'utilisateur ne donne que son nom et son e-mail (user.name / user.email sont posés par l'appli).
        Un 3e champ facultatif garde l'ancien usage « clé valeur » pour tout autre réglage."""
        git = shutil.which("git")
        if not git:
            return self.terminal._log(t(_P + "absent"))
        nom = self._git_global(git, "config", "--global", "--get", "user.name")[1] or ""
        mail = self._git_global(git, "config", "--global", "--get", "user.email")[1] or ""

        def _ok(vals, entries):
            n, m, autre = vals
            reglages = [("user.name", n), ("user.email", m)]
            if autre:
                import shlex as _sh
                try: mots = _sh.split(autre)
                except ValueError: mots = autre.split()
                if len(mots) < 2:
                    entries[2].add_css_class("error"); return True
                reglages.append((mots[0], " ".join(mots[1:])))
            if not any(v for _k, v in reglages):
                entries[0].add_css_class("error"); return True
            for cle, val in reglages:
                if not val: continue
                ok, sortie = self._git_global(git, "config", "--global", cle, val)
                self.terminal._log(tf(_P + "identite_ok", cle, val) if ok else tf(_P + "identite_err", cle, sortie))
            return None
        self._form_dialog(t(_P + "identite_titre"), [(t(_P + "identite_nom"), nom, False), (t(_P + "identite_email"), mail, False),
                                                      (t(_P + "identite_autre"), "", False)], _ok)

    def _git_token_dialog(self):
        """Remplace le jeton d'un hôte (GitHub, GitLab…) en un seul dialogue : hôte, utilisateur (préremplis d'après la connexion déjà
        enregistrée) et nouveau jeton. Même fichier que toutes les commandes git (git_support.save_token) : prise en compte aussitôt."""
        git = shutil.which("git") or "git"
        logins = git_support.list_logins()
        host0, user0 = (logins[0] if logins else ("github.com", ""))
        entries = None

        def _ok(vals, ents):
            host, user, token = vals
            try:
                git_support.save_token(host, user, token)
            except ValueError:
                for e, v in zip(ents, vals):
                    if not v: e.add_css_class("error")
                if all(vals): ents[2].add_css_class("error")   # champs remplis mais refusés : le jeton (espaces) ou l'hôte est en cause
                self.terminal._log(t(_P + "token_invalide"))
                return True
            git_support.ensure_global_helper(git)
            self.terminal._log(tf(_P + "token_ok", user, host.lower()))
            return None
        entries = self._form_dialog(t(_P + "token_titre"), [(t(_P + "token_host"), host0, False), (t(_P + "token_user"), user0, False),
                                                            (t(_P + "token_new"), "", True)], _ok)

        def _host_change(e):   # hôte modifié : l'utilisateur déjà connu pour cet hôte est proposé
            trouve = git_support.token_for(e.get_text())
            if trouve and not entries[1].get_text().strip():
                entries[1].set_text(trouve[0])
        entries[0].connect("changed", _host_change)
        entries[2].grab_focus()   # l'essentiel : coller le nouveau jeton

    def _git_dialog(self, title, label, text, on_ok, key=None):
        """Dialogue commun : `text` None = simple confirmation, sinon un champ (prérempli par `text`). Saisie refusée par build() : champ en erreur, le dialogue reste."""
        dlg = Gtk.Dialog(title=title, transient_for=self.get_root())
        self._arm_dialog(dlg)
        dlg.set_resizable(False)
        dlg.set_default_size(-1, -1)
        enable_window_controls(dlg, title)
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 12)
        box.append(Gtk.Label(label=label, xalign=0, wrap=True))
        entry = None
        if text is not None:
            entry = Gtk.Entry(); entry.set_hexpand(True); entry.set_text(text)
            entry.connect("changed", lambda e: e.remove_css_class("error"))
            box.append(entry)
        btn_row = Gtk.Box(spacing=6); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.connect("clicked", lambda *_: dlg.close())
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:1269:39"))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("widgets/control_panel.py:1270:35"))

        def _do(*_):
            value = entry.get_text().strip() if entry is not None else ""
            if entry is not None and key:
                try:
                    git_support.build(key, value, "")
                except ValueError:
                    entry.add_css_class("error"); entry.grab_focus(); return
            dlg.close()
            on_ok(value)
        btn_ok.connect("clicked", _do)
        if entry is not None:
            entry.connect("activate", _do)
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)
        buttons_as_list(box)
        dlg.present()
