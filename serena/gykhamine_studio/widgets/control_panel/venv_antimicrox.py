"""venv_antimicrox — environnements virtuels et manettes AntiMicroX.

Extrait de `widgets/control_panel.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
import time
import traceback
from ...erreurs import signaler_erreur
from ...i18n import t, tf
import sys, re, subprocess, threading, shutil
from ... import venv_projet
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib
from ...config import global_log, set_margins, enable_window_controls, _STACK_HOST
from ..responsive import buttons_as_list
from ...terminal_tty import NativeTtyTerminal
from ...database import get_manette_profiles, save_manette_profile


class VenvAntimicroxMixin:
    """Méthodes de ControlPanel : environnements virtuels et manettes AntiMicroX."""

    def _run_venv_create(self, *_):
        try:
            self._run_venv_create_impl()
        except Exception as e:   # une exception dans un handler GTK est avalée : on la montre dans le terminal du panneau
            signaler_erreur()
            self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:38:54", f"{type(e).__name__}: {e}"))
            self.show_toast(t("widgets/control_panel/venv_antimicrox.py:r:39:51"))

    @staticmethod
    def _venv_complet(venv_path):
        """Vrai si le dossier contient un environnement virtuel utilisable (pyvenv.cfg + interpréteur)."""
        return venv_projet.est_complet(venv_path)

    # Le venv du projet ÉTEND l'environnement du système (--system-site-packages) : voir venv_projet.py.
    def _venv_dir(self):
        """<projet>/<venv_name>, ou None sans projet ouvert."""
        root = self.get_project_root()
        return venv_projet.dossier_venv(root, self.get_config()) if root else None

    def _py_projet(self) -> str:
        """Interpréteur du projet : son venv s'il est complet, sinon celui de Serena."""
        return venv_projet.python_projet(self.get_project_root(), self.get_config())

    def _outil_projet(self, nom: str) -> list:
        """Commande d'un outil Python (gunicorn, uvicorn) pour le projet : venv d'abord, PATH en repli."""
        return venv_projet.outil_projet(self.get_project_root(), self.get_config(), nom)

    def _outil_dispo(self, nom: str) -> bool:
        return venv_projet.outil_disponible(self.get_project_root(), self.get_config(), nom)

    def _run_venv_create_impl(self):
        root = self.get_project_root()
        if not root: return self.show_toast(t("widgets/control_panel/venv_antimicrox.py:22:45"))
        cfg = self.get_config()
        venv_path = venv_projet.dossier_venv(root, cfg)
        venv_name = venv_path.name

        def _do_create():
            self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:29:31", venv_name))
            def _thread():
                try:
                    GLib.idle_add(self.terminal._log, f"python3 -m venv --system-site-packages {venv_name}")
                    py = venv_projet.python_base()   # gscode compilé (Nuitka) : sys.executable relancerait gscode, pas Python
                    clear = ["--clear"] if (venv_path.exists() and root.resolve() in venv_path.resolve().parents) else []   # jamais hors du projet, jamais le projet lui-même
                    for extra in (clear, ["--copies", *clear]):   # partition sans liens symboliques (FAT, exFAT, NTFS) : 2e essai avec des copies
                        r = subprocess.run(venv_projet.commande_creation(py, venv_path, *extra), capture_output=True, text=True)   # étend le système : on n'installe que ce qui manque
                        if r.returncode == 0:
                            break
                    else:
                        raise RuntimeError((r.stderr or r.stdout).strip()[-400:] or f"code {r.returncode}")   # la vraie raison s'affiche dans le terminal
                    GLib.idle_add(self._set_dot, "venv_create", True)
                    GLib.idle_add(self._pip_env_refresh, True)   # la page Pip propose aussitôt ce venv
                    GLib.idle_add(self.show_toast, tf("widgets/control_panel/venv_antimicrox.py:r:35:51", venv_name))
                    GLib.idle_add(self.terminal._log, "=== OK ===")
                except Exception as e:
                    GLib.idle_add(self.terminal._log, tf("widgets/control_panel/venv_antimicrox.py:r:38:54", e))
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/venv_antimicrox.py:r:39:51"))
            threading.Thread(target=_thread, daemon=True).start()

        if not venv_path.exists() or not self._venv_complet(venv_path):   # absent ou resté à moitié créé après un échec : pas de confirmation
            _do_create()
            return

        # Confirmation non bloquante (Adw.MessageDialog + signal "response") :
        # pas de .run() (retiré de GTK4) — l'interface principale reste
        # active pendant la confirmation, puis on y revient une fois le
        # dialogue fermé.
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel.py:5547:149"),
            body=tf("widgets/control_panel/venv_antimicrox.py:g:53:17", venv_name),
        )
        dlg.add_response("cancel", t("widgets/control_panel/venv_antimicrox.py:g:55:35"))
        dlg.add_response("recreate", t("widgets/control_panel/venv_antimicrox.py:g:56:37"))
        dlg.set_response_appearance("recreate", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")
        self._arm_dialog(dlg)

        def _on_resp(d, response):
            d.close()
            if response == "recreate":
                _do_create()

        dlg.connect("response", _on_resp)
        dlg.present()

    def _show_venv_install_dialog(self, *_):
        root = self.get_project_root()
        if not root: return self.show_toast(t("widgets/control_panel/venv_antimicrox.py:44:45"))
        cfg = self.get_config()
        venv_path = venv_projet.dossier_venv(root, cfg)
        venv_name = venv_path.name
        if not self._venv_complet(venv_path):   # absent ou resté à moitié créé
            return self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:50:37", venv_name))
        venv_projet.etendre_systeme(venv_path)   # venv d'avant : on le rend extension du système
        dialog = Gtk.Dialog(title=t("widgets/control_panel.py:5570:35"), transient_for=self.get_root())
        self._arm_dialog(dialog)
        enable_window_controls(dialog, t("widgets/control_panel/venv_antimicrox.py:v:80:39"))
        dialog.add_css_class("rounded-dialog")
        dialog.set_resizable(False)
        dialog.set_default_size(-1, -1)
        content = dialog.get_content_area()
        content.set_spacing(10)
        set_margins(content, 16)
        content.append(Gtk.Label(label=tf("widgets/control_panel.py:5578:41", venv_name), xalign=0, css_classes=["dim-label"]))
        entry_pkg = Gtk.Entry(); entry_pkg.set_placeholder_text(t("widgets/control_panel.py:5578:65")); content.append(entry_pkg)
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6, halign=Gtk.Align.END, margin_top=12)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("widgets/control_panel.py:5580:39"))
        btn_install = Gtk.Button( css_classes=["suggested-action"], icon_name="system-software-install-symbolic")
        btn_install.set_tooltip_text(t("widgets/control_panel.py:5581:40"))
        btn_box.append(btn_cancel); btn_box.append(btn_install); content.append(btn_box)
        def on_install(*_):
            pkg = entry_pkg.get_text().strip()
            if not pkg: return
            self.terminal._log(tf("ui.078", pkg))
            cmd = venv_projet.commande_installation(venv_path, pkg)   # chemins et arguments protégés (espaces, >=, <…)
            NativeTtyTerminal(self.get_root(), f"Pip Install: {pkg}", cmd, cwd=str(root))
            dialog.destroy()
        btn_install.connect("clicked", on_install)
        btn_cancel.connect("clicked", lambda *_: dialog.destroy())
        buttons_as_list(content)
        dialog.present()

    # ── OUTILS EXTERNES : AntiMicroX & pip install depuis un dossier ──
    # Plusieurs fichiers de profil peuvent être déposés dans ce dossier (un
    # par style de manette/joueur) : chaque manette détectée choisit
    # désormais le sien indépendamment des autres (voir
    # _show_antimicrox_dialog) — ce n'est plus un profil unique partagé de
    # force par toutes les manettes connectées.
    ANTIMICROX_PROFILE_DIR = Path("/usr/share/Gykhamine/controleur")

    def _list_antimicrox_profiles(self):
        """Liste tous les fichiers de profil .amgp disponibles dans le dossier
        Gykhamine (repli sur tout fichier présent si aucun .amgp trouvé, cas
        d'un dossier avec un seul profil sans extension standard)."""
        try:
            if not self.ANTIMICROX_PROFILE_DIR.is_dir():
                return []
            files = sorted(self.ANTIMICROX_PROFILE_DIR.glob("*.amgp"))
            if not files:
                files = sorted(p for p in self.ANTIMICROX_PROFILE_DIR.iterdir() if p.is_file())
            return [str(p) for p in files]
        except Exception as e:
            global_log(tf("widgets/control_panel/venv_antimicrox.py:log:129:23", type(e).__name__, e))
            return []

    def _list_connected_joysticks(self):
        """Interroge `antimicrox --list` pour connaître les manettes actuellement
        détectées par SDL : [{"index":str, "name":str, "guid":str}, ...].
        Le format exact de cette sortie n'est pas garanti d'une version
        d'AntiMicroX à l'autre : analyse tolérante ligne par ligne (clé:
        valeur) plutôt qu'un format figé, pour ne jamais planter dessus —
        au pire on retombe sur une liste vide (voir _show_antimicrox_dialog,
        qui invite alors à rafraîchir)."""
        if not shutil.which("antimicrox"):
            return []
        try:
            out = subprocess.run(["antimicrox", "--list"], capture_output=True, text=True, timeout=8).stdout or ""
        except Exception as e:
            global_log(tf("widgets/control_panel/venv_antimicrox.py:log:145:23", type(e).__name__, e))
            return []

        joysticks, current = [], {}

        def _flush():
            if current.get("guid") or current.get("name"):
                current.setdefault("index", str(len(joysticks)))
                joysticks.append(dict(current))
            current.clear()

        for line in out.splitlines():
            line = line.strip()
            if not line:
                continue
            m = re.match(r"(?i)^(?:index|id)\s*[:=]\s*(\S+)", line)
            if m:
                _flush()
                current["index"] = m.group(1)
                continue
            m = re.match(r"(?i)^name\s*[:=]\s*(.+)$", line)
            if m:
                current["name"] = m.group(1).strip()
                continue
            m = re.match(r"(?i)^guid\s*[:=]\s*(\S+)", line)
            if m:
                current["guid"] = m.group(1).strip()
                continue
        _flush()
        return [j for j in joysticks if j.get("name") or j.get("guid")]

    @staticmethod
    def _joystick_id(joy: dict) -> str:
        """Identifiant stable d'une manette pour la mémorisation de son profil :
        le GUID SDL en priorité (survit à un débranchement/rebranchement du
        même appareil physique), sinon le nom, sinon son index de session
        (le moins stable des trois, seulement en dernier recours)."""
        return joy.get("guid") or (f"name:{joy['name']}" if joy.get("name") else f"index:{joy.get('index', '0')}")

    def _show_antimicrox_dialog(self, *_):
        """Affiche (ou réaffiche) la fenêtre de gestion des manettes AntiMicroX :
        une ligne par manette actuellement détectée, chacune avec son propre
        sélecteur de profil (dossier Gykhamine) et son propre bouton
        Appliquer — indépendants les uns des autres."""
        if self._antimicrox_dialog is not None:
            try:
                self._antimicrox_dialog.present()
                return
            except Exception:
                self._antimicrox_dialog = None  # fenêtre détruite entre-temps

        profiles = self._list_antimicrox_profiles()
        if not profiles:
            self.show_toast(tf("widgets/control_panel.py:antimicrox_dialog:no_profiles", str(self.ANTIMICROX_PROFILE_DIR)))
            self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:199:31", self.ANTIMICROX_PROFILE_DIR))
            return

        dialog = Adw.Window(transient_for=self.get_root(), modal=False)
        dialog.set_title(t("widgets/control_panel.py:antimicrox_dialog:title"))
        dialog.set_resizable(False)
        dialog.set_default_size(-1, -1)
        # Plein écran, comme toutes les autres fenêtres de l'app (en était
        # dépourvue — incohérence signalée).
        dialog.maximize()
        toolbar = Adw.ToolbarView()
        from ...config import bind_window_close_controls
        bind_window_close_controls(dialog)
        dialog.connect("destroy", lambda *_: self._retract_panel())  # fenêtre native hors stack : sa fin rétracte le panneau

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        set_margins(box, 16)
        # Filet de sécurité : bouton fermer garanti visible, dans le
        # contenu même de la fenêtre (Adw.Window ne passe pas par
        # _install_failsafe_close_bar comme les Gtk.Window classiques,
        # d'où cet ajout manuel ici) — même si la barre de titre custom
        # devient inatteignable une fois la fenêtre en plein écran.
        failsafe_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        failsafe_row.set_halign(Gtk.Align.END)
        from ...dialog_manager import install_minimize_button
        install_minimize_button(dialog, failsafe_row)  # Réduire seul : la fermeture passe par le gestionnaire de contexte
        box.append(failsafe_row)
        # Action descendue sous la barre de titre (et non plus dedans) :
        # toutes les fenêtres de l'app suivent désormais la même
        # disposition, avec un bouton fermer systématiquement seul dans
        # la barre de titre (voir bind_window_close_controls).
        actions_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        actions_row.set_halign(Gtk.Align.END)
        btn_refresh = Gtk.Button(icon_name="view-refresh-symbolic")
        btn_refresh.set_tooltip_text(t("widgets/control_panel.py:antimicrox_dialog:refresh"))
        actions_row.append(btn_refresh)
        box.append(actions_row)
        rows_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.append(rows_box)
        toolbar.set_content(box)
        dialog.set_content(toolbar)

        saved_profiles = get_manette_profiles(self.get_config())

        def _rebuild_rows():
            child = rows_box.get_first_child()
            while child:
                nxt = child.get_next_sibling()
                rows_box.remove(child)
                child = nxt

            joysticks = self._list_connected_joysticks()
            if not joysticks:
                rows_box.append(Gtk.Label(
                    label=t("widgets/control_panel.py:antimicrox_dialog:none_detected"),
                    xalign=0, wrap=True, css_classes=["dim-label"]))
                return

            for joy in joysticks:
                controller_id = self._joystick_id(joy)
                row = Gtk.Box(spacing=8)
                name_lbl = Gtk.Label(label=f"🎮 {joy.get('name') or controller_id}", xalign=0)
                name_lbl.set_hexpand(True)
                row.append(name_lbl)

                combo = Gtk.ComboBoxText()
                for p in profiles:
                    combo.append(p, Path(p).name)
                previous = saved_profiles.get(controller_id, {}).get("profile_path")
                combo.set_active_id(previous if previous in profiles else profiles[0])
                row.append(combo)

                btn_apply = Gtk.Button(icon_name="emblem-ok-symbolic")
                btn_apply.set_tooltip_text(t("widgets/control_panel.py:antimicrox_dialog:apply"))
                btn_apply.add_css_class("suggested-action")

                def _on_apply(*_a, joy=joy, controller_id=controller_id, combo=combo):
                    chosen = combo.get_active_id() or profiles[0]
                    save_manette_profile(self.get_config(), controller_id, joy.get("name", ""), chosen)
                    self._run_antimicrox_for_controller(joy, chosen)

                btn_apply.connect("clicked", _on_apply)
                row.append(btn_apply)
                rows_box.append(row)

        btn_refresh.connect("clicked", lambda *_a: _rebuild_rows())
        _rebuild_rows()

        def _on_close(*_a):
            self._antimicrox_dialog = None
            return False
        dialog.connect("close-request", _on_close)

        self._antimicrox_dialog = dialog
        dialog.present()

    def _run_antimicrox_for_controller(self, joy: dict, profile_path: str):
        """(Re)lance AntiMicroX pour UNE SEULE manette, restreint à elle via
        --profile-controller — les autres manettes déjà lancées avec leur
        propre profil ne sont pas affectées. Si une instance tournait déjà
        pour cette même manette (profil changé), on la coupe d'abord."""
        if not shutil.which("antimicrox"):
            self.show_toast(t("widgets/control_panel/venv_antimicrox.py:281:29"))
            self.terminal._log(t("widgets/control_panel/venv_antimicrox.py:r:302:31"))
            return

        controller_id = self._joystick_id(joy)
        old_proc = self._antimicrox_procs.pop(controller_id, None)
        if old_proc is not None and old_proc.poll() is None:
            try:
                old_proc.terminate()
                old_proc.wait(timeout=3)
            except Exception:
                try:
                    old_proc.kill()
                except Exception:
                    signaler_erreur()

        controller_ref = joy.get("guid") or joy.get("index", "0")
        cmd = ["antimicrox", "--hidden", "--profile-controller", controller_ref, "--profile", profile_path]
        self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:log:319:27", ' '.join(cmd)))
        try:
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            self._antimicrox_procs[controller_id] = proc
            label = joy.get("name") or controller_id
            self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:305:30", label, Path(profile_path).name))
        except Exception as e:
            self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:326:31", e))
            self.show_toast(t("widgets/control_panel/venv_antimicrox.py:307:29"))

    def _close_antimicrox(self, *_):
        """Tue tous les processus AntiMicroX (manettes) en cours — que l'app en
        ait ou non le suivi (utile si un antimicrox tournait déjà avant le
        lancement de Gykhamine, ou survit à un redémarrage de l'app) — pour
        repasse en mode clavier/souris PC."""
        self._retour_terminal()
        killed_any = False

        # 1. Processus qu'on a nous-mêmes lancés (un par manette, Popen suivis)
        for controller_id, proc in list(self._antimicrox_procs.items()):
            try:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                    killed_any = True
            except Exception as e:
                self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:348:35", controller_id, e))
        self._antimicrox_procs = {cid: p for cid, p in self._antimicrox_procs.items() if p.poll() is None}

        # 2. Filet de sécurité : tout processus 'antimicrox' encore en vie
        # (lancé hors de l'app, ou depuis une session précédente).
        if shutil.which("pkill"):
            try:
                result = subprocess.run(["pkill", "-x", "antimicrox"],
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                if result.returncode == 0:
                    killed_any = True
            except Exception as e:
                self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:360:35", e))

        if killed_any:
            self.terminal._log(t("widgets/control_panel/venv_antimicrox.py:r:363:31"))
            self.show_toast(t("widgets/control_panel/venv_antimicrox.py:343:29"))
        else:
            self.terminal._log(t("widgets/control_panel/venv_antimicrox.py:r:366:31"))
            self.show_toast(t("widgets/control_panel/venv_antimicrox.py:346:29"))

    def _show_pip_install_folder_dialog(self, *_):
        """Choisit un dossier contenant des paquets (.whl/.tar.gz/.zip) et les installe tous
        via pip — pratique pour une installation hors-ligne depuis une clé USB Gykhamine."""
        file_dialog = Gtk.FileDialog(title=t("widgets/control_panel.py:5745:44"))
        file_dialog.select_folder(self.get_root(), None, self._retracting(self._on_pip_folder_chosen))

    def _on_pip_folder_chosen(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
            if not folder:
                return
            folder_path = Path(folder.get_path())
        except Exception as e:
            global_log(tf("widgets/control_panel/venv_antimicrox.py:log:382:23", type(e).__name__, e))
            return
        self._run_pip_install_from_folder(folder_path)

    def _run_pip_install_from_folder(self, folder_path: Path):
        packages = sorted(
            list(folder_path.glob("*.whl")) + list(folder_path.glob("*.tar.gz")) + list(folder_path.glob("*.zip"))
        )
        if not packages:
            self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:371:30", folder_path.name))
            return

        # Utilise le pip du venv du projet s'il existe, sinon celui de l'interpréteur courant
        pip_cmd = [self._py_projet(), "-m", "pip"]   # venv du projet s'il est complet (il étend le système), sinon Serena

        self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:407:25", len(packages), folder_path))
        self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:387:26", len(packages)))

        def _thread():
            try:
                cmd = pip_cmd + ["install"] + [str(p) for p in packages]
                result = subprocess.run(cmd, capture_output=True, text=True)
                GLib.idle_add(self.terminal._log, result.stdout)
                if result.returncode != 0:
                    GLib.idle_add(self.terminal._log, f"❌ {result.stderr}")
                    GLib.idle_add(self.show_toast, t("widgets/control_panel/venv_antimicrox.py:r:416:51"))
                else:
                    GLib.idle_add(self.show_toast, tf("widgets/control_panel/venv_antimicrox.py:r:418:51", len(packages)))
            except Exception as e:
                GLib.idle_add(self.terminal._log, tf("widgets/control_panel/venv_antimicrox.py:r:420:50", e))
                GLib.idle_add(self.show_toast, t("widgets/control_panel/venv_antimicrox.py:r:421:47"))

        threading.Thread(target=_thread, daemon=True).start()

    def _run_venv_delete(self, *_):
        root = self.get_project_root()
        if not root: return self.show_toast(t("widgets/control_panel/venv_antimicrox.py:406:45"))
        cfg = self.get_config()
        venv_path = venv_projet.dossier_venv(root, cfg)
        venv_name = venv_path.name
        if not venv_path.exists():
            return self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:412:37", venv_name))

        # Confirmation non bloquante (Adw.MessageDialog + signal "response") :
        # pas de .run() (retiré de GTK4) — l'interface principale reste
        # active pendant la confirmation, puis on y revient une fois le
        # dialogue fermé.
        dlg = Adw.MessageDialog(
            transient_for=self.get_root(),
            heading=t("widgets/control_panel.py:5806:145"),
            body=tf("widgets/control_panel/venv_antimicrox.py:g:440:17", venv_name),
        )
        dlg.add_response("cancel", t("widgets/control_panel/venv_antimicrox.py:g:442:35"))
        dlg.add_response("delete", t("widgets/control_panel/venv_antimicrox.py:g:443:35"))
        dlg.set_response_appearance("delete", Adw.ResponseAppearance.DESTRUCTIVE)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")
        self._arm_dialog(dlg)

        def _on_resp(d, response):
            d.close()
            if response != "delete":
                return
            self.terminal._log(tf("ui.079", venv_name))
            try:
                venv_path.unlink() if venv_path.is_symlink() else shutil.rmtree(venv_path)   # lien symbolique : on retire le lien, jamais sa cible
                self._pip_env_refresh()
                self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:418:30", venv_name))
                self.terminal._log("=== OK ===")
            except Exception as e:
                self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:460:35", e))

        dlg.connect("response", _on_resp)
        dlg.present()

    def _run_venv_activate(self, *_):
        root = self.get_project_root()
        if not root: return self.show_toast(t("widgets/control_panel/venv_antimicrox.py:424:45"))
        cfg = self.get_config()
        venv_path = venv_projet.dossier_venv(root, cfg)
        venv_name = venv_path.name
        if not self._venv_complet(venv_path) or not (venv_path / "bin" / "activate").exists():   # absent, à moitié créé ou sans script d'activation
            return self.show_toast(tf("widgets/control_panel/venv_antimicrox.py:430:37", venv_name))
        vivant = getattr(self, "_venv_term", None)
        if vivant is not None and getattr(vivant, "is_running", False):   # shell déjà ouvert : on y revient tel qu'il était
            from ... import dialog_manager as _dm
            from ...config import bring_stack_dialog_to_front
            entree = next((e for e in _dm.list_minimized() if e["window"] is vivant), None)
            if entree is not None: _dm.restore(entree)
            elif not bring_stack_dialog_to_front(vivant): vivant.present()
            return
        venv_projet.etendre_systeme(venv_path)
        self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:log:473:27", venv_name))
        cmd = venv_projet.commande_activation(venv_path)   # .bashrc conservé, chemins protégés
        # Diagnostic : ouverture, échec et fermeture du shell sont écrits dans le terminal du bas
        # (self.terminal._term : écriture directe, sans retour automatique vers l'écran principal)
        ecrire, debut = self.terminal._term._log, time.monotonic()
        _STACK_HOST.pop("derniere_erreur", None)
        try:
            term = NativeTtyTerminal(self.get_root(), tf("widgets/control_panel/venv_antimicrox.py:v:478:61", venv_name), cmd, cwd=str(root))
        except Exception:
            ecrire("[venv] ÉCHEC à l'ouverture du shell :\n" + traceback.format_exc())
            signaler_erreur()
            return
        term.keep_on_close = True   # ✕ / Échap réduisent le TTY au lieu de le tuer ; seul « éteindre » l'arrête
        self._venv_term = term
        self._set_dot("venv_activate", True)   # veilleuse allumée tant que le shell du venv tourne
        ecrire(f"[venv] shell lancé (PID {term.pid}), commande : {cmd}")
        # Canal principal ou fenêtre séparée ? (et pourquoi)
        if getattr(term, "_gy_stack_slot", None) is not None:
            ecrire("[venv] affichage : page de la fenêtre principale")
        else:
            ecrire("[venv] affichage : FENÊTRE SÉPARÉE. Canal principal disponible : "
                   f"{bool(_STACK_HOST.get('make_slot'))}. Erreur : {_STACK_HOST.get('derniere_erreur', 'aucune signalée')}")

        def _eteindre(ferme, *_):   # éteinte à la fermeture, sauf si un shell plus récent a pris la place
            try:
                code = getattr(getattr(ferme, "_reg", None), "returncode", None)
                texte = ferme.buf.get_text(ferme.buf.get_start_iter(), ferme.buf.get_end_iter(), False).strip()
                ecrire(f"[venv] shell fermé après {time.monotonic() - debut:.1f} s, code {code}. Dernières lignes :\n{texte[-800:]}")
            except Exception:
                signaler_erreur()
            if getattr(self, "_venv_term", None) in (None, ferme):
                self._venv_term = None
                self._set_dot("venv_activate", False)
        term.connect("destroy", _eteindre)

    def _run_venv_deactivate_dummy(self, *_):
        term = getattr(self, "_venv_term", None)
        if term is not None:
            try:
                # Gtk.Window.close() est ignoré sur la fenêtre native masquée d'une page du stack : le shell ne s'arrêtait donc jamais.
                from ...config import close_routed
                from ... import dialog_manager as _dm
                term._gy_force_close = True
                for e in [e for e in _dm.list_minimized() if e["window"] is term]: _dm.discard(e)
                if term.is_running: close_routed(term)   # close-request -> _close_terminal() : SIGKILL du shell, destroy -> veilleuse éteinte
                self._venv_term = None; self._set_dot("venv_activate", False)
                self.terminal._log(t("widgets/control_panel/venv_antimicrox.py:r:485:35")); self.show_toast(t("widgets/control_panel/venv_antimicrox.py:r:485:81")); return
            except Exception as exc:
                self.terminal._log(tf("widgets/control_panel/venv_antimicrox.py:r:487:35", type(exc).__name__, exc))
        self.terminal._log(t("widgets/control_panel/venv_antimicrox.py:r:488:27"))
        self.show_toast(t("widgets/control_panel/venv_antimicrox.py:439:25"))
