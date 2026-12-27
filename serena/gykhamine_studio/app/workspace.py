"""workspace — fichiers, dossier de travail, réglages, reconstruction de l'UI, thème.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..i18n import t, tf
import os, sys, subprocess, threading, shutil, shlex
from pathlib import Path
from .. import i18n
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio
from ..config import as_session_user, env_graphique_sans_vulkan, global_log, apply_work_dir, GS_ROOT_DIR, sync_env_file
from ..async_utils import run_async
from ..process_registry import REGISTRY
from ..process_registry import REGISTRY
from ..database import load_config, save_config, get_last_work_dir, save_last_work_dir, carry_token_usage, get_recent_projects
from .. import etat_session
from ..config import get_projects_root
from ..widgets.live_web_editor import LiveWebEditorDialog
from ..widgets.conf_dialog import ConfDialog
from ..widgets.parametres_dialog import demander_parametres
from ..parametres_script import analyser


class WorkspaceMixin:
    """Méthodes de GykhamineStudioApp : fichiers, dossier de travail, réglages, reconstruction de l'UI, thème."""

    # Les fichiers .html/.htm/.css/.js peuvent s'ouvrir dans LiveWebEditorDialog (édition à gauche, aperçu à droite, voir
    # widgets/live_web_editor.py) OU dans l'éditeur principal. Jamais automatiquement (21/11/2026, ordre explicite de
    # l'utilisateur) : on DEMANDE à chaque ouverture. Tout le reste (py/c/...) va directement dans self.editor_view.
    _LIVE_EDIT_EXTENSIONS = (".html", ".htm", ".css", ".js")

    def _open_file_for_edit(self, path: Path, mode=None):
        """mode : None = demander (fichier .html/.css/.js) ; "main" = éditeur principal ; "preview" = éditeur avec aperçu."""
        if path.suffix.lower() in (".gspres", ".pptx"):  # présentation : studio natif (widgets/presentation_studio.py)
            return self._open_presentations(path)
        if path.suffix.lower() in (".csv", ".tsv", ".xlsx", ".xlsm") and mode != "main":  # dataset : visionneuse en lecture seule (widgets/dataset_viewer.py)
            from ..widgets.dataset_viewer import open_dataset
            return open_dataset(self.win, path)
        if path.suffix.lower() == ".ipynb":  # notebook Jupyter : interface native (widgets/notebook_view.py), jamais le texte JSON brut
            from ..widgets.notebook_launcher import open_native
            return open_native(self, path)
        if path.suffix.lower() not in self._LIVE_EDIT_EXTENSIONS or mode == "main":
            self.editor_view.load_file(path)
        elif mode == "preview":
            self._open_in_live_editor(path)
        else:
            self._ask_editor_mode(path)

    def _ask_editor_mode(self, path: Path):
        """Éditeur principal ou éditeur avec aperçu ? Annuler n'ouvre rien."""
        dlg = Gtk.AlertDialog()
        dlg.set_message(tf("app/workspace.py:editor_choice:title", path.name))
        dlg.set_detail(t("app/workspace.py:editor_choice:body"))
        dlg.set_buttons([t("app/workspace.py:editor_choice:cancel"), t("app/workspace.py:editor_choice:main"), t("app/workspace.py:editor_choice:preview")])
        dlg.set_cancel_button(0)
        dlg.set_default_button(1)

        def _resp(d, res):
            try:
                idx = d.choose_finish(res)
            except Exception:
                return
            if idx == 1:
                self.editor_view.load_file(path)
            elif idx == 2:
                self._open_in_live_editor(path)

        dlg.choose(self.win, None, _resp)

    def _open_in_live_editor(self, path: Path):
        dlg = LiveWebEditorDialog(
            self.win, path,
            get_project_root_cb=lambda: self.project_root,
            ai_engine=self.ai_engine,
            control_panel=self.control_panel,
            toast_cb=self._show_toast,
            get_config_cb=lambda: self.config,
            refresh_explorer_cb=lambda: self.file_panel._refresh_tree_idle(),
            # même source que le navigateur principal : l'aperçu s'aligne sur son serveur, il n'en lance aucun
            get_active_urls_cb=lambda: self.control_panel._detect_active_urls() if hasattr(self, "control_panel") else [],
        )
        dlg.present()

    def _open_in_ide(self, path: Path, line: int = 0):
        """« Ouvrir dans l'éditeur » depuis un dialogue/constructeur : charge le fichier PUIS bascule sur l'IDE (dialogue réduit,
        page conservée — voir _go_home) au lieu de laisser l'utilisateur chercher l'éditeur. Un .ipynb va au notebook natif (comme
        _open_file_for_edit), jamais au texte JSON brut de l'éditeur."""
        if path.suffix.lower() in (".gspres", ".pptx"):
            return self._open_presentations(path)
        if path.suffix.lower() in (".csv", ".tsv", ".xlsx", ".xlsm"):
            from ..widgets.dataset_viewer import open_dataset
            return open_dataset(self.win, path)
        if path.suffix.lower() == ".ipynb":
            from ..widgets.notebook_launcher import open_native
            return open_native(self, path)
        self.editor_view.load_file(path, line)
        self._go_home()

    # -- reprise de session (etat_session.py) ------------------------------------------------------------------------------------------
    def _preparer_reprise(self, last_gyboard: str, last: str):
        """Fige l'état de la session précédente. Si le dernier travail est la mise à jour ou l'installation d'un PROJET, c'est lui qu'on rouvre."""
        self._reprise = etat_session.lire()
        travail = etat_session.travail_recent(self._reprise)
        if travail:
            cible = Path(travail["cible"])
            projets = get_projects_root(self.config.get("work_dir")).resolve()
            if cible.is_dir() and (str(cible) in get_recent_projects(self.config) or cible.resolve().parent == projets):
                return "", str(cible)
        return last_gyboard, last

    def _reprendre_fichier(self, cle, racine=None):
        """Rouvre le dernier fichier du projet `cle`, une seule fois, pendant la reprise du démarrage."""
        etat = getattr(self, "_reprise", None)
        if not etat:
            return
        chemin = etat_session.fichier_du_projet(etat, cle, racine)
        if chemin:
            self._reprise = None
            self.editor_view.load_file(chemin)
            self._update_status_bar(str(chemin))

    def _terminer_reprise(self):
        etat = getattr(self, "_reprise", None)
        if not etat:
            return
        travail = etat_session.travail_recent(etat)
        if travail:
            cle = "etat_session.py:maj" if travail.get("genre") == "maj" else "etat_session.py:installation"
            from ..serena_update import est_installation_courante
            nom = "Serena" if est_installation_courante(travail["cible"]) else Path(travail["cible"]).name
            self._show_toast(tf(cle, nom))
        if self.project_root and not self.config.get("last_gyboard_path"):   # un .gyboard se décompresse en thread : repris dans gyboard.py
            self._reprendre_fichier(self.project_root)
            self._reprise = None

    def _on_file_selected(self, path: Path):
        self._open_file_for_edit(path)
        self._update_status_bar(str(path))

    def _on_file_created(self, path: Path):
        self._show_toast(tf("app/workspace.py:57:27", path.name))
        self._open_file_for_edit(path)

    def _on_file_imported(self, path: Path):
        self._show_toast(tf("app/workspace.py:61:27", path.name))
        self._open_file_for_edit(path)

    def _run_python_file(self, path: Path, args=None):
        """Exécute le script dans le VRAI terminal intégré (pty) : sortie affichée en direct (python -u) et
        input() / mots de passe / invites reçoivent la saisie de la barre du terminal. Sous-shell : le dossier
        courant et les variables de l'onglet ne sont pas modifiés ; dossier de travail = dossier du script."""
        if not path: return
        if args is None:   # le script attend des paramètres : formulaire d'abord, qui rappelle cette méthode
            infos = analyser(path)
            if infos:
                self._show_ide()
                return demander_parametres(self.win, path, infos, lambda a: self._run_python_file(path, a))
        self._show_toast(tf("app/workspace.py:66:27", path.name))
        from .. import venv_projet   # interpréteur du projet : son venv (qui étend le système) s'il existe
        lancement = f"{shlex.quote(venv_projet.python_projet(getattr(self, 'project_root', None), self.config))} -u {shlex.quote(str(path))}"
        if args:
            lancement += " " + shlex.join(args)
        if os.geteuid() != 0:
            # Toujours en ROOT (demande explicite) : sudo (mot de passe saisi dans la barre du terminal si besoin). sudo nettoie
            # l'environnement : l'affichage et le marqueur d'instance gscode (pas de reboot d'une instance imbriquée) sont transmis.
            transmis = " ".join(f"{k}={shlex.quote(os.environ[k])}" for k in ("GSC_INSTANCE_PID", "WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS", "GDK_BACKEND", "WEBKIT_DISABLE_DMABUF_RENDERER", "WEBKIT_DISABLE_COMPOSITING_MODE") if os.environ.get(k))
            transmis += " " + " ".join(shlex.quote(x) for x in env_graphique_sans_vulkan())   # sudo efface l'environnement : Vulkan reste interdit
            lancement = f"sudo env {transmis} {lancement}"
        cmd = f"( cd -- {shlex.quote(str(path.parent))} && exec {lancement} )"
        self._show_ide()  # le script peut être lancé depuis un dialogue/une autre vue : retour à l'IDE
        if not self.terminal_visible: self._toggle_terminal_panel()  # terminal ouvert d'office, sans geste manuel
        self.terminal_panel._run_custom_command_text(cmd, as_root=True)   # le script est TOUJOURS lancé avec les droits root

    def _ask_tool_mode(self, cmd):
        """Boutons « système » de la barre d'outils (à côté de ceux de maintenance) : demande d'abord le mode d'ouverture,
        UTILISATEUR (session de l'utilisateur) ou SUDO (administrateur), puis lance `cmd` dans ce mode. Valable pour tous ces boutons."""
        # Adw.AlertDialog (libadwaita ≥ 1.5) : surcouche DANS la fenêtre principale, donc centrée par construction. Un Adw.MessageDialog est une
        # fenêtre native à part : sous Wayland une appli ne choisit pas sa position, c'est le compositeur qui la place (ici : coin haut-gauche).
        alerte = getattr(Adw, "AlertDialog", None)
        titre, corps = tf("app/workspace.py:toolmode:title", cmd), t("app/workspace.py:toolmode:body")
        if alerte is not None:
            dlg = alerte(heading=titre, body=corps)
            try:   # le patch global d'Adw.Dialog (config.py) force 100000×100000 pour les dialogues plein cadre : pas pour une simple question
                dlg.set_content_width(-1); dlg.set_content_height(-1); dlg.set_follows_content_size(True)
            except Exception:
                from ..erreurs import signaler_erreur
                signaler_erreur()
        else:   # libadwaita plus ancienne : ancienne fenêtre transitoire
            dlg = Adw.MessageDialog(transient_for=self.win, heading=titre, body=corps)
        dlg.add_response("cancel", t("app/workspace.py:toolmode:cancel"))
        dlg.add_response("user", t("app/workspace.py:toolmode:user"))
        dlg.add_response("sudo", t("app/workspace.py:toolmode:sudo"))
        dlg.set_response_appearance("sudo", Adw.ResponseAppearance.DESTRUCTIVE)   # root : à choisir en connaissance de cause
        dlg.set_default_response("user")   # Entrée = le mode le moins dangereux
        dlg.set_close_response("cancel")

        def _reponse(d, r):
            if alerte is None:
                d.close()   # (l'Adw.AlertDialog se ferme tout seul après la réponse)
            if r in ("user", "sudo"):
                self._run_system_tool(cmd, r)
        dlg.connect("response", _reponse)
        dlg.present(self.win) if alerte is not None else dlg.present()

    @staticmethod
    def _commande_root_graphique(cmd):
        """Commande pour lancer l'outil graphique `cmd` en ROOT. Déjà root : tel quel. Sinon `sudo -n` si une règle sans mot de passe
        existe, sinon `pkexec` (fenêtre d'authentification) ; l'affichage et le bus de session sont transmis (sudo/pkexec nettoient l'environnement)."""
        if os.geteuid() == 0:
            return [cmd]
        env = [f"{k}={os.environ[k]}" for k in ("WAYLAND_DISPLAY", "XDG_RUNTIME_DIR", "DBUS_SESSION_BUS_ADDRESS", "GDK_BACKEND", "WEBKIT_DISABLE_DMABUF_RENDERER", "WEBKIT_DISABLE_COMPOSITING_MODE") if os.environ.get(k)]
        env += env_graphique_sans_vulkan()   # sudo/pkexec effacent l'environnement : Vulkan reste interdit dans l'outil lancé
        try:
            sans_mdp = subprocess.run(["sudo", "-n", "true"], capture_output=True, timeout=3).returncode == 0
        except Exception:  # noqa: BLE001
            sans_mdp = False
        return (["sudo", "-n"] if sans_mdp else ["pkexec"]) + ["env", *env, cmd]

    def _run_system_tool(self, cmd, mode="user"):
        """Outils système (barre de statut) : exécute la commande `cmd` TELLE QUELLE (aucun candidat de repli,
        aucun argument). mode « user » : dans la session graphique réelle si l'appli tourne en root (as_session_user) ;
        mode « sudo » : en administrateur (_commande_root_graphique)."""
        if not shutil.which(cmd):
            global_log(tf("app/workspace.py:log:89:23", cmd))
            return self._show_toast(tf("app/workspace.py:r:87:36", cmd))
        try:
            subprocess.Popen(self._commande_root_graphique(cmd) if mode == "sudo" else as_session_user([cmd]), start_new_session=True)
        except Exception as e:
            global_log(tf("app/workspace.py:log:94:23", cmd, type(e).__name__, e))
            return self._show_toast(f"❌ {cmd} : {e}")
        global_log(tf("app/workspace.py:log:96:19", cmd))

    def _open_app_root(self, *_):
        """Maintenance : la racine de l'application devient le projet ouvert (édition directe, sans copie sous le dossier de travail)."""
        if self._load_project(Path(GS_ROOT_DIR)):
            self.file_panel.stack.set_visible_child_name("files")

    def _open_conf_dialog(self, *_):
        """Maintenance : modal d'édition de .conf (défauts de config.py, chargés au démarrage)."""
        ConfDialog(self.win, self._show_toast).present()

    def _sync_lid_button(self):
        """Maintenance : cale l'interrupteur capot sur l'état RÉEL de logind (lecture hors fil UI ; grisé si logind absent)."""
        def _read():
            from .. import lid_switch
            ok = lid_switch.available()
            GLib.idle_add(self._apply_lid_state, ok, lid_switch.is_ignored() if ok else None)
        threading.Thread(target=_read, daemon=True).start()

    def _apply_lid_state(self, available, state):
        self._lid_sync = True  # garde : set_active ne doit pas relancer pkexec
        self._btn_lid.set_active(bool(state)); self._btn_lid.set_sensitive(available and state is not None)
        self._lid_sync = False
        return False

    def _on_lid_toggled(self, btn):
        """Maintenance : « Ignorer la fermeture du capot » — un seul pkexec, état relu depuis logind au retour (succès ou échec)."""
        if getattr(self, "_lid_sync", False):
            return
        want = btn.get_active(); btn.set_sensitive(False)
        def _run():
            from .. import lid_switch
            ok, err = lid_switch.set_ignored(want)
            GLib.idle_add(self._lid_done, want, ok, err)
        threading.Thread(target=_run, daemon=True).start()

    def _lid_done(self, want, ok, err):
        if ok:
            self._show_toast(t("app/workspace.py:lid:on") if want else t("app/workspace.py:lid:off"))
            self.terminal_panel._log(t("app/workspace.py:lid:log_on") if want else t("app/workspace.py:lid:log_off"))
        else:
            self._show_toast(t("app/workspace.py:lid:error"))
            self.terminal_panel._log(tf("app/workspace.py:lid:log_error", err))
        self._sync_lid_button()  # l'interrupteur reflète toujours la configuration réelle
        return False

    def _run_maintenance_cleanup(self, *_):
        """Maintenance : efface les traces d'utilisation (liste prédéfinie + <dossier de travail>/conf/cleanup_custom_list.txt)."""
        from .. import maintenance_cleanup
        cleared, errors = maintenance_cleanup.run_cleanup()
        msg = tf("app/workspace.py:r:166:14", cleared)
        if errors:
            msg += tf("app/workspace.py:v:168:19", len(errors))
            global_log("\n".join(tf("app/workspace.py:log:nettoyage", e) for e in errors))
        self._show_toast(msg)

    def _confirm_services_reset(self, *_):
        """Maintenance : confirmation Oui/Non avant la remise à zéro de PostgreSQL, Redis et NFS."""
        dlg = Adw.MessageDialog(transient_for=self.win, heading=t("app/workspace.py:reset:title"), body=t("app/workspace.py:reset:body"))
        dlg.add_response("no", t("app/workspace.py:reset:no")); dlg.add_response("yes", t("app/workspace.py:reset:yes"))
        dlg.set_response_appearance("yes", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("no"); dlg.set_close_response("no")
        dlg.connect("response", lambda _d, r: r == "yes" and self._run_services_reset())
        dlg.present()

    def _run_services_reset(self):
        """Maintenance : arrête PostgreSQL/Redis/NFS et supprime leurs résidus (maintenance_cleanup.run_services_reset), hors fil UI."""
        cfg = dict(self.config or {})
        def _go():
            from .. import maintenance_cleanup
            GLib.idle_add(self._services_reset_done, *maintenance_cleanup.run_services_reset(cfg))
        threading.Thread(target=_go, daemon=True).start()

    def _services_reset_done(self, count, errors):
        self._show_toast(t("app/workspace.py:reset:error") if errors else tf("app/workspace.py:reset:done", count))
        for e in errors:
            self.terminal_panel._log(tf("app/workspace.py:reset:log_error", e))
        return False

    def _open_cleanup_list_editor(self, *_):
        """Maintenance : édite <dossier de travail>/conf/cleanup_custom_list.txt (un chemin par ligne, en plus de la liste prédéfinie)."""
        from .. import maintenance_cleanup
        from ..widgets.text_file_editor_dialog import TextFileEditorDialog
        TextFileEditorDialog(self.win, maintenance_cleanup.custom_list_path(),
                              t("app/workspace.py:g:200:30"), self._show_toast).present()

    def _open_nuitka_exclude_editor(self, *_):
        """Maintenance : édite DIRECTEMENT /etc/penguins-eggs-legacy.d/exclude.list (penguins-eggs, ne passe pas par conf/)."""
        from ..widgets.text_file_editor_dialog import TextFileEditorDialog
        TextFileEditorDialog(self.win, Path("/etc/penguins-eggs-legacy.d/exclude.list"),
                              "Exclude-list penguins-eggs", self._show_toast).present()

    def _open_sudoers_editor(self, *_):
        """Maintenance : édite DIRECTEMENT /etc/sudoers.d/gykhamine — un
        drop-in DÉDIÉ à l'appli, jamais /etc/sudoers lui-même : une erreur
        de syntaxe dans le fichier maître casse sudo pour TOUT le système,
        sans le filet de validation de `visudo` ; un drop-in isolé (même
        principe que /etc/penguins-eggs-legacy.d/exclude.list ci-dessus)
        limite les dégâts d'une faute de frappe à ce seul fichier."""
        from ..widgets.text_file_editor_dialog import TextFileEditorDialog
        TextFileEditorDialog(self.win, Path("/etc/sudoers.d/gykhamine"),
                              t("app/workspace.py:g:226:30"), self._show_toast,
                              allow_path_change=True).present()

    def _open_polkit_editor(self, *_):
        """Maintenance : édite DIRECTEMENT /etc/polkit-1/rules.d/49-gykhamine.rules —
        fichier de règles polkit DÉDIÉ à l'appli (même principe que le
        drop-in sudoers ci-dessus : jamais un fichier générique/partagé du
        système). Préfixe « 49- » : ordre de chargement polkit standard,
        avant les règles par défaut (souvent « 50-* »)."""
        from ..widgets.text_file_editor_dialog import TextFileEditorDialog
        TextFileEditorDialog(self.win, Path("/etc/polkit-1/rules.d/49-gykhamine.rules"),
                              t("app/workspace.py:g:237:30"), self._show_toast,
                              allow_path_change=True).present()

    def _open_selinux_editor(self, *_):
        """Maintenance : édite DIRECTEMENT /etc/selinux/config — SELinux n'a
        pas d'équivalent .d/ pour ce fichier (SELINUX=enforcing/permissive/
        disabled, SELINUXTYPE=...) : contrairement à sudoers/polkit ci-dessus,
        c'est le fichier système lui-même, il n'y a rien d'autre à éditer pour
        changer le mode. allow_path_change=True (même flexibilité que les 2
        autres) pour éditer n'importe quel autre fichier lié (un module de
        policy .te/.fc, un fcontext personnalisé...) sans changer de bouton."""
        from ..widgets.text_file_editor_dialog import TextFileEditorDialog
        TextFileEditorDialog(self.win, Path("/etc/selinux/config"),
                              "SELinux — configuration (/etc/selinux/config)", self._show_toast,
                              allow_path_change=True).present()

    def _open_i18n_translations_editor(self, *_):
        """Maintenance : édite graphiquement les traductions de l'appli
        elle-même (i18n_defaults/fr.json et en.json — voir i18n.py) via un
        formulaire no-code clé/valeur, clés en LECTURE SEULE (contrairement
        à sudoers/polkit/SELinux ci-dessus, ce ne sont pas des fichiers
        système Linux mais les deux fichiers de langue embarqués dans
        l'appli : pas de champ de chemin ici, les deux fichiers sont fixes,
        et la liste des clés elle-même ne se modifie jamais à la main, seul
        i18n_extract.py la régénère à partir du code source)."""
        from ..widgets.i18n_translations_editor import I18nTranslationsEditorDialog
        I18nTranslationsEditorDialog(self.win, self._show_toast).present()

    def _open_automation_editor(self, *_):
        """Outils : éditeur no-code des automatisations de démarrage (automation.py)."""
        from ..widgets.automation_editor import AutomationEditorDialog
        AutomationEditorDialog(self.win, self._show_toast, self).present()

    def _open_disk_mounter(self, *_):
        """Barre système : monteur de disques (partitions nommées, un clic monte ou démonte ; widgets/partition_picker_row.py)."""
        from ..widgets.partition_picker_row import DiskMountDialog
        DiskMountDialog(self.win, self._show_toast).present(self.win)

    def _open_native_notebook(self, *_):
        """Barre d'activité (après le terminal) : notebook natif (widgets/notebook_view.py), même ouverture que le bouton système."""
        from ..widgets.notebook_launcher import open_native
        open_native(self)

    def _open_presentations(self, path=None, *_):
        """Barre d'activité : studio de présentations et de motion design (widgets/presentation_studio.py), fichiers .gspres."""
        from ..widgets.presentation_studio import open_studio
        if not isinstance(path, (str, os.PathLike)): path = None  # clic sur le bouton : GTK passe le bouton lui-même, pas un chemin
        open_studio(self, path)

    def _open_autonomy(self, *_):
        """Barre d'activité : autonomie complète, conversation avec une IA qui agit sur l'ordinateur (widgets/autonomy_window.py)."""
        from ..widgets.autonomy_window import open_autonomy
        open_autonomy(self)

    def _open_manuel(self, *_):
        """Barre d'activité : manuel système — docstrings Python (`__doc__`) et pages man/help, traduction IA par bloc (widgets/manuel_systeme.py)."""
        from ..widgets.manuel_systeme import open_manuel_systeme
        open_manuel_systeme(self.win, self.project_root, log_callback=global_log, ai_engine=self.ai_engine)

    def _open_serena_update(self, *_):
        """Panneau à côté du logo (⋯, avec la création de projet ; visible pour tous) : met à jour Serena en un clic depuis la source réglée, puis la relance ; zip/dossier/Git en options avancées (widgets/serena_update_dialog.py)."""
        from ..widgets.serena_update_dialog import SerenaUpdateDialog
        SerenaUpdateDialog(self).present()

    def _open_serena_hub(self, *_):
        """Panneau à côté du logo : Serena Hub — dépôts publics de gykhamine à explorer avant d'installer (widgets/serena_hub_dialog.py)."""
        from ..widgets import serena_hub_dialog
        serena_hub_dialog.open_dialog(self)

    def _veille_serena_signal(self, resume):
        """Appelé par serena_veille.Veille (thread d'arrière-plan) quand le dépôt GitHub de Serena diffère du code installé : revient sur le thread GTK."""
        GLib.idle_add(self._veille_serena_afficher, resume)

    def _veille_serena_afficher(self, resume):
        """Signale la mise à jour (notification système + bouton qui ouvre la fenêtre de mise à jour de Serena) ; l'installation reste au choix de l'utilisateur."""
        from ..notifications import notifier
        msg = tf("serena_veille.py:disponible", resume["nouveaux"], resume["modifies"], resume["supprimes"])
        if resume.get("auto"):
            msg += " " + t("serena_veille.py:annonce_force")
        global_log(msg)
        notifier(msg, bouton=t("serena_veille.py:voir"), cb=self._open_serena_update)
        return False

    def _serena_non_enregistre(self) -> str:
        """Thread GTK : "non_enregistre" si l'éditeur ou un dialogue a des modifications à perdre, sinon ""."""
        ev = getattr(self, "editor_view", None)
        if ev is not None and (ev._modified or (ev._mono_mode and hasattr(ev, "_mono_buf") and ev._mono_buf.get_modified())):
            return "non_enregistre"
        for w in Gtk.Window.list_toplevels():
            check = getattr(w, "has_unsaved_changes", None)
            if w.get_visible() and callable(check) and check():
                return "non_enregistre"
        return ""

    def _veille_serena_occupe(self) -> str:
        """Appelé depuis le thread de veille. Sans réponse de l'interface, on attend."""
        from ..project_update_server import _glib_call
        reponse = _glib_call(self._serena_non_enregistre)
        return "non_enregistre" if reponse is None else reponse

    def _veille_serena_forcee(self, cible):
        """Mise à jour forcée installée (thread de veille) : redémarrage si c'est l'installation en cours."""
        def suite():
            from ..notifications import notifier
            from ..serena_update import est_installation_courante
            redemarrer = est_installation_courante(cible) and not self._serena_non_enregistre()
            msg = t("serena_veille.py:installee_redemarre" if redemarrer else "serena_veille.py:installee")
            global_log(msg)
            notifier(msg)
            if redemarrer:
                from ..widgets.serena_update_dialog import redemarrer_serena
                GLib.timeout_add_seconds(3, lambda: redemarrer_serena(self))
            return False
        GLib.idle_add(suite)

    def _open_env_mount(self, *_):
        """Barre système : éditeur du dossier de travail et de la partition du .env de démarrage (widgets/env_mount_dialog.py)."""
        from ..widgets.env_mount_dialog import EnvMountDialog
        EnvMountDialog(self.win, self._show_toast).present()

    def _open_module_finder(self, *_):
        """Barre système : chercheur de module Python / commande Linux (widgets/module_finder_dialog.py)."""
        from ..widgets.module_finder_dialog import ModuleFinderDialog
        ModuleFinderDialog(self.win, self.ai_engine, global_log, project_root=self.project_root).present()

    def _open_eggs_produce(self, *_):
        """Maintenance : compile l'ISO (penguins-eggs) — une confirmation
        Oui/Non (avec délai de suppression configurable), puis tout est
        piloté seul : suppression différée de la liste, lancement, barre
        de progression. Voir widgets/eggs_produce_dialog.py."""
        from ..widgets.eggs_produce_dialog import open_confirm
        open_confirm(self.win, self._show_toast)

    def _open_gnome_extensions_installer(self, *_):
        """Maintenance : extensions GNOME pour tout le système (migration de ~/.local, zip ou dossier de zips).
        Voir widgets/gnome_extensions.py."""
        from ..widgets.gnome_extensions import open_dialog
        open_dialog(self.win, self._show_toast)

    def _open_eggs_delete_list_editor(self, *_):
        """Maintenance : édite <dossier de travail>/conf/eggs_delete_list.txt (un chemin par ligne,
        supprimé au lancement de « compiler l'ISO » après le délai configurable)."""
        from .. import maintenance_cleanup
        from ..widgets.text_file_editor_dialog import TextFileEditorDialog
        TextFileEditorDialog(self.win, maintenance_cleanup.eggs_delete_list_path(),
                              "Liste de suppression avant compilation ISO", self._show_toast).present()

    def _open_official_docs(self, *_):
        """Bouton 📚, coin bas droit de la barre de statut : ouvre le
        dossier des cours (Markdown) livré avec l'application, legal/formation/
        à côté des conditions d'utilisation — indépendant du projet ouvert."""
        from ..legal import FORMATION_DIR as folder
        if not folder.is_dir():
            self._show_toast(tf("app/workspace.py:g:375:29", folder))
            return
        if self._load_project(folder):
            self.file_panel.stack.set_visible_child_name("files")

    def _change_work_dir(self, *_):
        """Bouton 📂 de la barre de statut : choisir un nouveau dossier de travail."""
        dlg = Gtk.FileDialog(title=t("app/workspace.py:164:36"))
        cur = (self.config.get("work_dir") or get_last_work_dir() or "").strip()
        if cur and Path(cur).is_dir():
            dlg.set_initial_folder(Gio.File.new_for_path(cur))
        dlg.select_folder(self.win, None, self._on_work_dir_selected)

    def _on_work_dir_selected(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
        except Exception as e:
            return global_log(tf("app/workspace.py:log:424:30", type(e).__name__, e))
        new_wd = folder.get_path() if folder else ""
        if new_wd and Path(new_wd) != Path(self.config.get("work_dir") or get_last_work_dir() or "/"):
            self._switch_work_dir(new_wd)

    def _switch_work_dir(self, new_wd: str):
        """Point UNIQUE de changement de dossier de travail à chaud (bouton de la
        barre de statut ET Paramètres ⚙) : mémorise le choix puis reconstruit
        l'interface en place (_rebuild_ui), sans redémarrer le processus."""
        if not save_last_work_dir(new_wd):   # verrou lecture seule impossible à lever : on reste sur le dossier actuel
            return self._show_toast(tf("gy_machine.py:log:unlock_fail", new_wd))
        self._show_toast(t("app/workspace.py:184:26"))
        global_log(tf("app/workspace.py:log:435:19", new_wd))
        GLib.timeout_add(150, self._rebuild_ui, new_wd)

    def _on_settings_saved(self, new_config):
        ancien_plugins_dir = self.config.get("plugins_dir")
        ancien_work_dir = self.config.get("work_dir") or get_last_work_dir()
        ancienne_config = self.config
        self.config = new_config; save_config(new_config); carry_token_usage(ancienne_config.get("db_path"), new_config.get("db_path")); self._apply_theme(); self._show_toast(t("app/workspace.py:191:98"))
        # .env présent : il l'emporte au démarrage, donc on y reporte aussi ce qui vient d'être modifié ici
        # (seulement les réglages réellement changés, pour ne pas écraser une édition faite dans l'éditeur du .env).
        try:
            modifies = {k for k, v in new_config.items() if ancienne_config.get(k) != v}
            sync_env_file(new_config, modifies)
        except OSError as e:
            global_log(tf("app/workspace.py:env:sync_error", e))
        # Dossier de travail modifié depuis les Paramètres (1er champ,
        # widgets/settings_dialog.py) : on mémorise le choix (save_last_work_dir),
        # puis on redémarre VRAIMENT le processus (os.execv, même mécanisme que
        # widgets/language_dialog.py) au lieu de se contenter d'un toast qui
        # demandait à l'utilisateur de relancer lui-même — nécessaire pour que
        # tout ce qui est déjà chargé en mémoire (base ouverte, projet, plugins,
        # terminal…) reflète réellement le nouveau dossier. apply_work_dir()
        # n'a donc plus besoin d'être appelé ici : le prochain lancement le
        # refera proprement dès _on_activate. (i18n_defaults/ ne dépend de
        # toute façon plus du dossier de travail.)
        nouveau_work_dir = new_config.get("work_dir", "").strip()
        if nouveau_work_dir and nouveau_work_dir != ancien_work_dir:
            self._switch_work_dir(nouveau_work_dir)
            return
        if self.project_root: self.file_panel.load_project(self.project_root, self.config)
        # Rescan automatique du dossier plugins : dès que le chemin a changé (ou
        # au premier enregistrement), on relit le nouveau dossier tout de suite
        # sans que l'utilisateur ait besoin de cliquer sur « 🔄 Rescanner ».
        if new_config.get("plugins_dir") != ancien_plugins_dir:
            try:
                self.control_panel._refresh_plugins()
            except Exception as e:
                global_log(tf("app/workspace.py:log:464:27", type(e).__name__, e))

    def _rebuild_ui(self, new_work_dir: str | None = None):
        """Reconstruit la fenêtre principale EN PLACE (nouvelle fenêtre puis
        destruction de l'ancienne), utilisé par le changement de langue
        (widgets/language_dialog.py) et de dossier de travail
        (_on_settings_saved ci-dessus), à la place de l'ancien mécanisme
        os.execv qui redémarrait tout le processus.

        Remplacer le PROCESSUS (execv) revenait, sur système live, à fermer
        l'application aux yeux de GApplication — ce qui déclenche le reboot
        de sécurité de _on_app_shutdown (cf. son
        commentaire : "quelle qu'en soit la cause"). Chaque changement de
        langue ou de dossier de travail redémarrait donc en réalité toute la
        machine. self.hold()/self.release() encadrent la fenêtre de temps où
        l'ancienne fenêtre est détruite et la nouvelle pas encore présentée,
        pour que GApplication ne voie jamais "plus aucune fenêtre" entre les
        deux et ne déclenche jamais "shutdown" par erreur pendant cette
        reconstruction.

        Ne renvoie jamais False : appelé une seule fois via
        GLib.timeout_add(délai, self._rebuild_ui, ...) pour laisser le temps
        au toast de s'afficher avant reconstruction, pas de source répétée à
        arrêter."""
        self.hold()
        try:
            old_win = getattr(self, "win", None)
            if new_work_dir:
                ancienne_db = self.config.get("db_path")
                apply_work_dir(new_work_dir)
                self.config = load_config()
                carry_token_usage(ancienne_db, self.config.get("db_path"))
            else:
                # La base fait foi : le dialogue de langue y écrit AVANT la
                # reconstruction. On relit donc langue/clés depuis la base, quel
                # que soit l'état de la config en mémoire.
                _db = load_config()
                self.config["language"] = _db.get("language", i18n.AUTO_LANGUAGE)
                self.config["i18n_show_keys"] = _db.get("i18n_show_keys", False)
            i18n.load_language(self.config.get("language", i18n.AUTO_LANGUAGE))
            i18n.set_show_keys(self.config.get("i18n_show_keys", False))
            self._build_main_window(self)
            if self.project_root:
                self.file_panel.load_project(self.project_root, self.config)
            if old_win is not None:
                old_win.destroy()
            global_log(t("app/workspace.py:log:508:23"))
        except Exception as e:
            global_log(tf("app/workspace.py:log:510:23", type(e).__name__, e))
        finally:
            self.release()
        return False

    def _apply_theme(self):
        if self.config.get("theme", "dark") == "light": self.win.add_css_class("theme-light")
        else: self.win.remove_css_class("theme-light")

    def _show_toast(self, msg: str):
        from ..notifications import notifier
        notifier(msg, self.toast_overlay)
