"""projects — ouverture, chargement, oubli, création et clonage de projets.

Extrait de `app.py` (scission par scripts/scinder_module.py, 1000 lignes maximum par fichier)."""
from ..erreurs import signaler_erreur
import sys, subprocess, threading, re, shutil
from pathlib import Path
from ..i18n import t, tf
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, Gio, Gdk
from ..config import set_margins, global_log, enable_window_controls, get_projects_root, work_subdir, GS_ROOT_DIR
from ..database import save_config, add_recent_project
from ..widgets.django_project_utils import is_django_project
from .. import gyboard
from .. import remote_fetch
from .. import rpm_support
from ..async_utils import run_async

# Racine du CODE SOURCE (dossier gykhamine_studio/), à ne pas confondre avec
# GS_ROOT_DIR (dossier d'installation EXTERNE, à côté de GS.py — voir
# config._compute_gs_root_dir, un dossier au-dessus de gykhamine_studio/) :
# base_projects/agentgy est livré DANS le code source lui-même, donc résolu
# via __file__ de ce module, jamais via GS_ROOT_DIR (même pattern pour toute ressource livrée avec le code).
_SOURCE_ROOT = Path(__file__).resolve().parent.parent


class ProjectsMixin:
    """Méthodes de GykhamineStudioApp : ouverture, chargement, oubli, création et clonage de projets."""

    def _on_project_selected(self, dialog, result):
        try:
            folder = dialog.select_folder_finish(result)
            if folder: self._open_project_path(Path(folder.get_path()))
        except Exception as e:
            global_log(tf("app/projects.py:log:33:23", type(e).__name__, e))

    def _open_workdir_project_dialog(self, *_):
        """Ouvrir un projet déjà présent dans <dossier de travail>/projects : le sélecteur s'ouvre directement dedans
        (le projet est dans le dossier de travail : ouvert tel quel, sans question ni copie)."""
        root = get_projects_root(self.config.get("work_dir"))
        try:
            root.mkdir(parents=True, exist_ok=True)
        except Exception:
            signaler_erreur()
        dlg = Gtk.FileDialog(title=t("app/projects.py:workdir_open:title"))
        try:
            dlg.set_initial_folder(Gio.File.new_for_path(str(root)))
        except Exception:
            signaler_erreur()
        dlg.select_folder(self.win, None, self._on_project_selected)

    # ── Paquet RPM ouvert comme projet (rpm_support.py) : extrait dans <dossier de travail>/projects, spec en place, maintenance ─
    def _open_rpm_dialog(self, *_):
        """Sélecteur de .rpm / .src.rpm ouvert sur le dossier des paquets téléchargés par DNF (<dossier de travail>/downloads/dnf)."""
        dlg = Gtk.FileDialog(title=t("app/projects.py:rpm_open:title"))
        filtre = Gtk.FileFilter(); filtre.set_name(t("app/projects.py:rpm_open:filter")); filtre.add_pattern("*.rpm")
        liste = Gio.ListStore.new(Gtk.FileFilter); liste.append(filtre); dlg.set_filters(liste)
        try:
            dlg.set_initial_folder(Gio.File.new_for_path(str(work_subdir("downloads", "dnf"))))
        except Exception:
            signaler_erreur()
        def _choisi(d, res):
            try:
                f = d.open_finish(res)
            except Exception:
                return
            if f: self._open_rpm_path(Path(f.get_path()))
        dlg.open(self.win, None, _choisi)

    def _open_rpm_path(self, rpm: Path, parent=None):
        """Extrait le paquet dans le dossier des projets, l'ouvre, affiche son spec dans l'éditeur et la fenêtre de maintenance."""
        self._show_toast(tf("app/projects.py:rpm_open:extract", rpm.name))
        racine = get_projects_root(self.config.get("work_dir"))
        def _ok(proj):
            if not self._load_project(proj): return
            self.file_panel.stack.set_visible_child_name("files")
            specs = rpm_support.specs(proj)
            if specs: self._open_in_ide(specs[0])
            self._open_rpm_maintenance()
        run_async(lambda: rpm_support.ouvrir(rpm, racine, parent), _ok,
                  lambda e: (self._show_toast(tf("app/projects.py:rpm_open:error", rpm.name, rpm_support.libelle(e, tf))), global_log(tf("app/projects.py:rpm_open:log", rpm, type(e).__name__, rpm_support.libelle(e, tf)))))

    def _open_rpm_maintenance(self, *_):
        """Fenêtre de maintenance du projet ouvert, s'il vient d'un paquet RPM (marqueur .gscode_rpm.json)."""
        if not self.project_root or not rpm_support.marqueur(self.project_root):
            self._show_toast(t("app/projects.py:rpm_open:not_rpm")); return
        from ..widgets.rpm_dialog import RpmDialog
        self._rpm_dialog = RpmDialog(self.win, self.project_root, get_projects_root(self.config.get("work_dir")), work_subdir("downloads", "dnf"),
                                     self._open_project_path, self._open_rpm_path, self._open_in_ide, self._show_toast)
        self._rpm_dialog.present()

    # ── Interface GTK du projet (projet_gtk.py) : point d'entrée IMPORTÉ, fenêtre construite dans le stack principal ─────
    def _open_projet_gtk_config(self, *_):
        """Réglage permanent du projet ouvert : point d'entrée, lancement automatique, plein écran."""
        if not self.project_root:
            self._show_toast(t("app/projects.py:projet_gtk:no_project")); return
        from ..widgets.projet_gtk_dialog import ProjetGtkDialog
        self._projet_gtk_conf_dlg = ProjetGtkDialog(self.win, self.project_root, self._projet_gtk_refresh_button, self._projet_gtk_lancer, self._projet_gtk_lancer_separe)
        self._projet_gtk_conf_dlg.present()

    def _projet_gtk_vivante(self):
        """Fenêtre de l'interface du projet si sa page existe encore dans le stack (sinon None)."""
        win = getattr(self, "_projet_gtk_win", None)
        slot = getattr(win, "_gy_stack_slot", None) if win is not None else None
        if slot is None:
            return None  # pas (encore) routée dans le stack : la fenêtre mémorisée est conservée
        if slot.get_parent() is not self._main_stack:
            self._projet_gtk_win = None  # page fermée
            return None
        return win

    def _projet_gtk_lancer(self, *_):
        """Interface du projet : déjà construite → ramenée devant ; sinon le point d'entrée est importé (jamais lancé en
        second processus) et sa fenêtre construite dans le stack, avec la boucle GTK de gscode."""
        if not self.project_root:
            return False
        from .. import projet_gtk
        if self._projet_gtk_vivante() is not None:
            return self._projet_gtk_montrer()
        if projet_gtk.contient_gscode(self.project_root):   # gscode ouvert comme projet : jamais intégré à sa propre fenêtre (plantage)
            self._show_toast(t("app/projects.py:projet_gtk:gscode_lui_meme")); return False
        conf = projet_gtk.lire(self.project_root)
        if not conf["entree"]:
            self._open_projet_gtk_config(); return False
        classe, _nom, err = projet_gtk.charger(self.project_root, conf["entree"])  # import = définitions seulement, sur le fil GTK (widgets)
        try:
            if err or classe is None:
                raise RuntimeError(err or "?")
            win = classe(**projet_gtk.arguments(classe, self.win, global_log, self._open_in_ide, self))
        except Exception as e:
            global_log(tf("app/projects.py:projet_gtk:err", conf["entree"], type(e).__name__, e))
            self._show_toast(tf("app/projects.py:projet_gtk:err", conf["entree"], type(e).__name__, e)); return False
        self._projet_gtk_win = win
        win.present()  # routé dans le stack comme un plugin (config._defer_native_show)
        from ..extensions import annoncer_fenetre
        annoncer_fenetre(win, "projet_gtk", Path(self.project_root).name)   # atteignable par les extensions (api.on_window), comme un plugin
        return self._projet_gtk_montrer()

    def _projet_gtk_lancer_separe(self, *_):
        """Interface du projet lancée À PART : le point d'entrée tourne comme un programme normal dans son propre processus
        (session graphique réelle si gscode est root), visible dans le gestionnaire de processus. Un plantage du projet
        n'arrête pas gscode : sa sortie est lue et l'erreur affichée."""
        if not self.project_root:
            self._show_toast(t("app/projects.py:projet_gtk:no_project")); return False
        import tempfile
        from .. import projet_gtk
        from ..config import as_session_user
        from ..process_registry import REGISTRY
        conf = projet_gtk.lire(self.project_root)
        cmd = projet_gtk.commande_separee(self.project_root, conf["entree"])
        if cmd is None:
            self._open_projet_gtk_config(); return False
        argv, dossier = cmd
        try:
            journal = tempfile.NamedTemporaryFile(prefix="gscode_projet_gtk_", suffix=".log", delete=False)
            proc = subprocess.Popen(as_session_user(argv), cwd=dossier, stdout=journal, stderr=subprocess.STDOUT, start_new_session=True)
            journal.close()
        except Exception as e:
            global_log(tf("app/projects.py:projet_gtk:sep_err", f"{type(e).__name__}: {e}"))
            self._show_toast(tf("app/projects.py:projet_gtk:sep_err", f"{type(e).__name__}: {e}")); return False
        REGISTRY.add(proc, conf["entree"], kind="projet_gtk")
        global_log(tf("app/projects.py:projet_gtk:sep_ok", conf["entree"]))
        self._show_toast(tf("app/projects.py:projet_gtk:sep_ok", conf["entree"]))

        def _attendre():
            code = proc.wait()
            try:
                fin = Path(journal.name).read_text(encoding="utf-8", errors="replace").strip().splitlines()[-6:]
            except Exception:
                fin = []
            return code, "\n".join(fin)

        def _fini(res):
            code, fin = res
            REGISTRY.finish(proc)
            if code not in (0, -15, -9):  # arrêt normal ou demandé : pas une erreur
                self._show_toast(tf("app/projects.py:projet_gtk:sep_crash", code, fin or "—"))
        run_async(_attendre, _fini)
        return True

    def _projet_gtk_montrer(self):
        """Ramène l'interface du projet devant (restaurée de la barre des réduits si besoin) ; plein écran si le réglage le demande."""
        win = self._projet_gtk_vivante()
        if win is None:
            return False
        from .. import dialog_manager, projet_gtk
        reduit = next((e for e in dialog_manager.list_minimized() if e["window"] is win), None)
        if reduit is not None:
            dialog_manager.restore(reduit)  # retire aussi l'entrée de la barre des réduits
        else:
            win.present()
        self._projet_gtk_plein_ecran(projet_gtk.lire(self.project_root)["plein_ecran"])
        return True

    def _projet_gtk_fermer(self):
        """Projet quitté : son interface est fermée (page retirée), son code sort de sys.path / sys.modules."""
        win = self._projet_gtk_vivante()
        if win is not None:
            from ..config import close_routed
            close_routed(win)
        self._projet_gtk_win = None
        if getattr(self, "_projet_gtk_racine", None):
            from .. import projet_gtk
            projet_gtk.oublier(self._projet_gtk_racine)
        self._projet_gtk_racine = None

    def _projet_gtk_refresh_button(self):
        """Bouton d'en-tête visible si le projet ouvert a un point d'entrée valide (lecture hors boucle GTK)."""
        from .. import projet_gtk
        racine = self.project_root
        def _calcul():
            return bool(racine) and projet_gtk.entree_valide(racine, projet_gtk.lire(racine)["entree"]) is not None
        def _affiche(ok):
            self._btn_projet_gtk.set_visible(bool(ok) or self._projet_gtk_vivante() is not None)
            self._btn_projet_gtk_sep.set_visible(bool(ok))
        run_async(_calcul, _affiche)

    def _projet_gtk_apres_ouverture(self, path, essais=30):
        """Après l'ouverture d'un projet : bouton d'en-tête à jour ; lancement automatique si le réglage le demande
        (on attend que le stack soit prêt : au démarrage, la fenêtre se construit encore)."""
        from .. import projet_gtk
        from ..config import _STACK_HOST
        self._projet_gtk_racine = path
        self._projet_gtk_refresh_button()
        def _suite(conf):
            if not (conf["auto"] and conf["entree"]):
                return
            def _essai():
                nonlocal essais
                if self.project_root != path:
                    return False  # un autre projet a été ouvert entre-temps
                if self._projet_gtk_attend(path):
                    return False  # lancé à la première connexion (_projet_gtk_liberer)
                if not _STACK_HOST.get("make_slot") and essais > 0:
                    essais -= 1
                    return True
                self._projet_gtk_lancer()
                return False
            GLib.timeout_add(300, _essai)
        run_async(lambda: projet_gtk.lire(path), _suite)

    def _projet_gtk_attend(self, racine) -> bool:
        """Vrai tant que le projet rouvert au démarrage attend la première connexion à l'interface web."""
        return bool(racine) and getattr(self, "_projet_gtk_retenu", None) == racine

    def _projet_gtk_liberer(self):
        """Première connexion web : l'interface GTK retenue est lancée (les connexions suivantes ne font rien)."""
        retenu, self._projet_gtk_retenu = getattr(self, "_projet_gtk_retenu", None), None
        if retenu and self.project_root == retenu:
            self._projet_gtk_verifier_demarrage()
        return False

    def _projet_gtk_verifier_demarrage(self, essais=20):
        """Au DÉMARRAGE de l'interface : si le projet rouvert est un projet GTK à lancement automatique et que son interface n'est
        pas là, elle est lancée (même règle que l'ouverture manuelle ; filet de sécurité, jamais un second lancement)."""
        from .. import projet_gtk
        def _verifier():
            nonlocal essais
            racine = self.project_root
            if not racine:
                essais -= 1
                return essais > 0   # projet pas encore rouvert : on réessaie un moment
            def _suite(conf):
                if conf["auto"] and conf["entree"] and self.project_root == racine and getattr(self, "_projet_gtk_win", None) is None:
                    if self._projet_gtk_attend(racine):
                        global_log(tf("app/projects.py:projet_gtk:attente", racine.name)); return
                    global_log(tf("app/projects.py:projet_gtk:auto_demarrage", racine.name))
                    self._projet_gtk_lancer()
            run_async(lambda: projet_gtk.lire(racine), _suite)
            return False
        GLib.timeout_add(1500, _verifier)

    # ── RÈGLE : un projet hors du dossier de travail s'ouvre sur place OU par copie (choix) ─
    # (work_dir/projects/<nom>, voir config.get_projects_root). Ouvert depuis un autre
    # emplacement du disque, il est copié SEULEMENT si la personne le choisit (_ask_open_mode) —
    # l'original n'est jamais modifié ni supprimé ; sans choix (redémarrage), ouverture sur place. Si ce
    # même original a déjà été importé une fois (marqueur .gscode_origin
    # dans la copie), on réutilise la copie existante telle quelle (pas de
    # re-copie qui écraserait le travail déjà fait dedans depuis).
    _ORIGIN_MARKER = ".gscode_origin"

    def _open_project_path(self, src: Path, silent: bool = False):
        # N'importe quel dossier peut être ouvert comme projet (pas seulement
        # Django) — voir _load_project pour la détection du mode Django.
        projects_root = get_projects_root(self.config.get("work_dir"))
        try:
            src_resolved = src.resolve()
        except Exception:
            src_resolved = src
        try:
            already_inside = projects_root.resolve() in src_resolved.parents or src_resolved == projects_root.resolve()
        except Exception:
            already_inside = False
        # Dossiers livrés avec l'application (Formation, Agent Gy, racine de l'appli) : ouverts sur
        # place, JAMAIS copiés — y compris au redémarrage / depuis « Récents » (last_project).
        try:
            if (_SOURCE_ROOT in src_resolved.parents or src_resolved == _SOURCE_ROOT
                    or src_resolved == Path(GS_ROOT_DIR).resolve()):
                already_inside = True
        except Exception:
            signaler_erreur()
        if already_inside:
            # Déjà une copie de travail (ou un sous-dossier dedans) : on l'ouvre telle quelle.
            if self._load_project(src):
                self.file_panel.stack.set_visible_child_name("files")
            return

        dest = projects_root / src.name
        marker = dest / self._ORIGIN_MARKER
        if dest.exists():
            # Déjà importé depuis cette même source (copie « nom » OU « nom_2 », « nom_3 »…) : on
            # rouvre la copie existante, sans la re-copier (préserve le travail fait depuis).
            for d in sorted(projects_root.glob(src.name + "*")):
                try:
                    if (d / self._ORIGIN_MARKER).read_text(encoding="utf-8").strip() == str(src_resolved):
                        if self._load_project(d):
                            self.file_panel.stack.set_visible_child_name("files")
                        return
                except Exception:
                    signaler_erreur()
            # Nom déjà pris par un AUTRE projet (ou une copie sans marqueur reconnu) :
            # on choisit un nom voisin disponible plutôt que d'écraser autre chose.
            n = 2
            candidate = projects_root / f"{src.name}_{n}"
            while candidate.exists():
                n += 1
                candidate = projects_root / f"{src.name}_{n}"
            dest = candidate
            marker = dest / self._ORIGIN_MARKER

        def _open_in_place():
            if self._load_project(src):
                self.file_panel.stack.set_visible_child_name("files")

        def _copy_then_open():
            self._show_toast(tf("app/projects.py:81:31", src.name))

            def _thread():
                try:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(src, dest)
                    marker.write_text(str(src_resolved), encoding="utf-8")
                except Exception as e:
                    GLib.idle_add(self._show_toast, tf("app/projects.py:r:102:48", e))
                    global_log(tf("app/projects.py:log:107:31", type(e).__name__, e))
                    return
                def _finish():
                    if self._load_project(dest):
                        self.file_panel.stack.set_visible_child_name("files")
                    else:
                        shutil.rmtree(dest, ignore_errors=True)
                GLib.idle_add(_finish)

            threading.Thread(target=_thread, daemon=True).start()

        if silent:  # redémarrage / argument de lancement : jamais de copie ni de question (une copie déjà faite est rouverte plus haut)
            _open_in_place()
            return
        self._ask_open_mode(src.name, _copy_then_open, _open_in_place)

    def _ask_open_mode(self, name: str, on_copy, on_place):
        """Un projet hors du dossier de travail : copier (l'original reste intact) ou ouvrir sur place. Annuler n'ouvre rien."""
        dlg = Gtk.AlertDialog()
        dlg.set_message(tf("app/projects.py:open_choice:title", name))
        dlg.set_detail(t("app/projects.py:open_choice:body"))
        dlg.set_buttons([t("app/projects.py:open_choice:cancel"), t("app/projects.py:open_choice:inplace"), t("app/projects.py:open_choice:copy")])
        dlg.set_cancel_button(0)
        dlg.set_default_button(1)

        def _resp(d, res):
            try:
                idx = d.choose_finish(res)
            except Exception:
                return
            if idx == 1:
                on_place()
            elif idx == 2:
                on_copy()

        dlg.choose(self.win, None, _resp)

    def _open_recent_entry(self, path: Path, silent: bool = False):
        """Point d'entrée UNIQUE pour rouvrir quelque chose depuis la liste "Récents"
        ou depuis le filet de sécurité au démarrage (_load_startup_project) : peu
        importe le type d'entrée (dossier de projet ou fichier .gyboard), elle est
        rechargée correctement sans que l'utilisateur ait à savoir/se souvenir de
        quoi il s'agissait."""
        if path.is_file() and path.suffix == gyboard.GYBOARD_EXT:
            self._open_gyboard_file(path, silent=silent)
        elif path.is_dir():
            self._open_project_path(path, silent=silent)

    def _load_project(self, path: Path, is_gyboard_workdir: bool = False) -> bool:
        """Point d'entrée UNIQUE où un projet devient réellement « le » projet
        chargé (project_root, UI, config, Récents) — quel que soit le chemin
        par lequel on y arrive (dossier ouvert, .gyboard décompressé, clone
        git, django-admin startproject...). N'importe quel type de dossier
        est accepté ; le mode Django (fonctionnalités no-code Django) est
        simplement activé automatiquement si le dossier est un projet Django
        (manage.py ou settings.py présent), voir self.project_is_django.
        Retourne False si le chargement a été refusé (l'appelant est alors
        responsable de nettoyer ce qu'il a préparé : copie, clone, extraction)."""
        self.project_is_django = is_django_project(path)
        global_log(
            tf("app/projects.py:log:167:12", path.name,
               t("app/projects.py:log:mode_django") if self.project_is_django else t("app/projects.py:log:mode_generique"))
        )
        self._projet_gtk_fermer()  # l'interface d'un autre projet ne reste jamais affichée
        self.project_root = path
        self._sync_control_panel_project()  # session/ports/navigateur de test suivent ce projet (serveurs des autres projets laissés allumés)
        # Un dossier "réel" devient le prochain projet auto-rouvert au démarrage.
        # Un dossier temporaire d'extraction .gyboard (RAM/tmp) NE DOIT JAMAIS être
        # mémorisé comme last_project, ni ajouté à "Récents" : il est détruit à la
        # fermeture/au redémarrage, donc au lancement suivant Path(last).exists()
        # était False et rien ne se rouvrait automatiquement (voir _load_startup_project
        # / _open_gyboard_file, qui mémorisent séparément le vrai fichier .gyboard
        # dans last_gyboard_path ET dans "Récents").
        if not is_gyboard_workdir:
            self.config["last_project"] = str(path)
            self.config["last_gyboard_path"] = ""
            add_recent_project(str(path), self.config)
            from .. import etat_session
            etat_session.noter_projet(path)
        save_config(self.config)
        self.file_panel.load_project(path, self.config)
        self.win.set_title(tf("app.py:1406:29", path.name))
        self.status_project.set_text(f"📂 {path.name}")
        self.status_project.full_text = str(path)  # clic : chemin complet du projet
        self._show_toast(tf("app/projects.py:143:27", path.name))
        self._projet_gtk_apres_ouverture(path)
        self._maybe_autorun_capsule(path)
        self.event_bus.emit("project.opened", {"path": str(path), "name": path.name})
        return True

    def _sync_control_panel_project(self):
        """Recale le Control Panel sur le projet ouvert ; le navigateur de test, s'il affiche un serveur local, bascule
        sur le serveur de CE projet (jamais une page externe)."""
        cp = getattr(self, "control_panel", None)
        if not cp: return
        try: cp._sync_session_to_project()
        except Exception as e: global_log(tf("app/projects.py:log:199:42", type(e).__name__, e))
        br = getattr(self, "embedded_browser", None)
        if br and self.project_root and re.match(r"https?://(127\.0\.0\.1|localhost)[:/]", br._url_entry.get_text()):
            url = br._project_url()
            if url: br.navigate_to(url)

    def _forget_project(self, *_):
        """Bouton ⏏️ « Oublier le projet » (barre de navigation du panneau
        fichiers) : décharge le projet actuellement ouvert (arbre de
        fichiers, onglets de l'éditeur, titre de fenêtre, project_root) —
        et si c'est une copie de travail (marqueur .gscode_origin, voir
        _open_project_path), la supprime AUSSI du dossier de travail.
        L'original hors du dossier de travail (le cas échéant) n'est
        jamais touché : seule la copie l'est, jamais la source."""
        if not self.project_root:
            self._show_toast(t("app/projects.py:157:30"))
            GLib.idle_add(lambda: self._retract_origin("filepanel") and False)   # pas de projet : le bouton se termine quand même, explorateur replié
            return
        root = self.project_root
        is_work_copy = (root / self._ORIGIN_MARKER).exists()

        dialog = Gtk.Dialog(title=t("app/projects.py:162:35"), transient_for=self.win)
        dialog.add_css_class("rounded-dialog"); dialog.set_default_size(400, 180)
        enable_window_controls(dialog, t("app/projects.py:r:191:39"))
        content = dialog.get_content_area(); content.set_spacing(8); set_margins(content, 12)
        if is_work_copy:
            msg = tf("app/projects.py:r:194:18", root.name)
            sub = t("app/projects.py:r:195:18")
        else:
            msg = tf("app/projects.py:r:197:18", root.name)
            sub = t("app/projects.py:r:198:18")
        content.append(Gtk.Label(label=msg, xalign=0, wrap=True, margin_bottom=6))
        content.append(Gtk.Label(label=sub, xalign=0, wrap=True, css_classes=["dim-label"]))
        btn_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("app/projects.py:176:37"))
        btn_confirm = Gtk.Button( icon_name="user-trash-symbolic")
        btn_confirm.set_tooltip_text(t("app/projects.py:178:38") if is_work_copy else t("app/projects.py:forget_tip"))
        if is_work_copy:
            btn_confirm.add_css_class("destructive-action")
        btn_box.append(btn_cancel); btn_box.append(btn_confirm); content.append(btn_box)

        def _on_confirm(*_a):
            self._fin(dialog, retract_files=True)
            self.editor_view.close_all_tabs(root)
            self._projet_gtk_fermer(); self._projet_gtk_refresh_button()
            self.file_panel.unload_project()
            self.project_root = None
            self._sync_control_panel_project()
            self.project_is_django = False
            self.win.set_title(t("app.py:67:28"))
            self.status_project.set_text(t("app.py:410:47"))
            self._show_toast(tf("app/projects.py:191:31", root.name))
            self.event_bus.emit("project.closed", {"path": str(root)})
            if is_work_copy:
                def _thread():
                    try:
                        shutil.rmtree(root)
                        GLib.idle_add(self._show_toast, tf("app/projects.py:r:225:56", root.name))
                    except Exception as e:
                        GLib.idle_add(self._show_toast, tf("app/projects.py:r:227:56", e))
                        global_log(tf("app/projects.py:log:258:35", root, type(e).__name__, e))
                threading.Thread(target=_thread, daemon=True).start()

        btn_confirm.connect("clicked", _on_confirm)
        btn_cancel.connect("clicked", lambda *_: self._fin(dialog, retract_files=True))
        from ..widgets.file_panel.retract import retracter_a_la_fermeture
        retracter_a_la_fermeture(dialog)   # fermé par la croix ou Échap : l'explorateur se replie aussi
        dialog.present()

    def _maybe_autorun_capsule(self, path: Path):
        """Lance automatiquement la capsule /2/gy.py si l'option est activée dans Settings."""
        if not self.config.get("gy_capsule_autorun", False):
            return
        rel_path = self.config.get("gy_capsule_path_2", "Gykhamine/2/gy.py")
        gy_path = path / rel_path
        if not gy_path.exists():
            global_log(tf("app/projects.py:log:272:23", gy_path))
            return
        self.control_panel._run_gy(rel_path, sudo=False)

    def _install_agentgy(self, *_):
        """Bouton « Agent Gy » de la famille de maintenance : se comporte
        EXACTEMENT comme _open_app_root (racine de l'application) et
        _open_official_docs (formation) — aucune copie, aucune installation,
        aucun dialogue. Ouvre directement le dossier base_projects/agentgy
        DU CODE SOURCE (_SOURCE_ROOT, résolu via __file__ de ce module — pas
        GS_ROOT_DIR, qui pointe à côté de GS.py, un dossier au-dessus du code
        source), et non une copie sous work_dir/projects/agentgy."""
        dest = _SOURCE_ROOT / "base_projects" / "agentgy"
        if not dest.is_dir():
            self._show_toast(tf("app/projects.py:g:235:29", dest))
            return
        if self._load_project(dest):
            self.file_panel.stack.set_visible_child_name("files")

    def _open_new_project_dialog(self, *_):
        """Dialog « Nouveau projet Django » — crée le dossier, exécute
        `django-admin startproject` dedans puis l'ouvre automatiquement
        (self._load_project), sans jamais nécessiter qu'un projet soit déjà
        ouvert au préalable (contrairement au bouton 🆕 startproject du panneau
        de contrôle, qui lui crée le projet DANS le dossier déjà ouvert)."""
        dlg = Gtk.Dialog(title=t("app/projects.py:267:32"), transient_for=self.win)
        dlg.set_default_size(480, 240)
        enable_window_controls(dlg, t("app/projects.py:r:269:36"))
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 14)

        # Nom du projet
        box.append(Gtk.Label(label=t("app/projects.py:273:36"), xalign=0))
        entry_name = Gtk.Entry(placeholder_text="mon_projet")
        entry_name.set_hexpand(True)
        box.append(entry_name)

        # Dossier parent de destination : toujours work_dir/projects (voir
        # config.get_projects_root) — plus de choix libre ailleurs sur le
        # disque, conformément à la règle « toute installation se fait dans
        # le dossier de travail ». Affiché en lecture seule, juste pour
        # information.
        dst = str(get_projects_root(self.config.get("work_dir")))
        box.append(Gtk.Label(label=t("app/projects.py:284:36"), xalign=0))
        lbl_dst = Gtk.Label(label=dst, xalign=0, wrap=True)
        lbl_dst.add_css_class("dim-label")
        box.append(lbl_dst)

        # Projet déjà ouvert sans manage.py (ex. dépôt vide cloné) : Django peut y être créé directement, sans déplacement manuel.
        open_root = self.project_root if self.project_root and Path(self.project_root).is_dir() and not (Path(self.project_root) / "manage.py").exists() else None
        chk_here = None
        if open_root:
            chk_here = Gtk.CheckButton(label=tf("app/projects.py:dans_ouvert", open_root.name), active=(open_root / ".git").exists())  # dépôt : tout à la racine (manage.py à côté de .git) ; sinon nouveau dossier
            box.append(chk_here)

        # Barre de progression + statut
        progress = Gtk.ProgressBar(); progress.set_visible(False)
        box.append(progress)
        status_lbl = Gtk.Label(label="", xalign=0); status_lbl.set_wrap(True)
        box.append(status_lbl)

        # Boutons
        btn_row = Gtk.Box(spacing=8); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("app/projects.py:298:37"))
        btn_cancel.connect("clicked", lambda *_: self._fin(dlg))
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="list-add-symbolic")
        btn_ok.set_tooltip_text(t("app/projects.py:301:33"))
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)

        def _pulse():
            if progress.get_visible():
                progress.pulse()
                return True
            return False

        def _do_create(*_):
            name = entry_name.get_text().strip()
            if not name:
                status_lbl.set_text(t("app/projects.py:314:37"))
                return
            if not re.match(r'^[a-zA-Z_]\w*$', name):
                status_lbl.set_text(t("app/projects.py:317:37"))
                return
            here = bool(chk_here and chk_here.get_active())
            target_dir = Path(open_root) if here else Path(dst) / name
            if here and (target_dir / name).exists():
                status_lbl.set_text(tf("app/projects.py:321:38", target_dir / name))
                return
            if not here and target_dir.exists() and any(target_dir.iterdir()):
                status_lbl.set_text(tf("app/projects.py:321:38", target_dir))
                return

            self._fin(dlg)  # se rétracte dès la validation ; la création continue en arrière-plan, le projet s'ouvre à la fin

            def _thread():
                try:
                    target_dir.mkdir(parents=True, exist_ok=True)
                    result = subprocess.run(
                        [sys.executable, "-m", "django", "startproject", name, "."],
                        cwd=str(target_dir), capture_output=True, text=True, timeout=60
                    )
                    if result.returncode != 0:
                        err = (result.stderr or result.stdout or t("ui2.037")).strip()
                        GLib.idle_add(_on_error, err)
                    else:
                        GLib.idle_add(_on_success, target_dir)
                except subprocess.TimeoutExpired:
                    GLib.idle_add(_on_error, t("app/projects.py:r:343:45"))
                except Exception as e:
                    GLib.idle_add(_on_error, str(e))

            def _on_success(path):
                if self._load_project(path):
                    self._ajouter_auteur(path)
                    self.file_panel.stack.set_visible_child_name("files")
                    self._show_toast(tf("app/projects.py:352:39", name))

            def _on_error(msg):
                self._show_toast(msg)  # le dialogue est déjà rétracté : l'erreur se dit par notification

            threading.Thread(target=_thread, daemon=True).start()

        btn_ok.connect("clicked", _do_create)
        entry_name.connect("activate", _do_create)
        dlg.present()

    def _ajouter_auteur(self, path):
        """Projet CRÉÉ par Serena : fiche de l'auteur dans Authors/ (facultatif, voir authors.py), puis arbre rafraîchi."""
        from .. import authors
        if authors.ajouter_au_projet(path):
            self.file_panel._refresh_tree()

    def _maj_avatar(self):
        """Photo (à défaut, initiales) de « Mon profil » dans la barre du haut."""
        from .. import authors
        p = authors.charger()
        self._avatar.set_text(authors.nom_complet(p) or authors.identifiant())
        try:
            image = Gdk.Texture.new_from_filename(p["photo"]) if p["photo"] else None
        except GLib.Error:
            image = None      # image illisible : les initiales restent
        self._avatar.set_custom_image(image)

    def _open_profil(self, *_):
        """Dialog « Mon profil » ; voir widgets/profil_dialog.py."""
        from ..widgets import profil_dialog
        profil_dialog.open_dialog(self)

    def _preparer_deploy_hub(self, *_):
        """Menu « Préparer le déploiement Serena Hub » : dossier deploy/ du projet ouvert (même action que dans l'explorateur)."""
        if not self.project_root:
            return self._show_toast(t("widgets/file_panel/panel.py:213:30"))
        self.file_panel.stack.set_visible_child_name("files")
        self.file_panel._ajouter_deploy_hub()

    def _open_new_folder_project_dialog(self, *_):
        """Dialog « Créer un projet » : crée seulement un dossier vide dans le dossier des projets (aucune structure, contrairement
        au projet Django) puis l'ouvre comme projet."""
        P = "app/projects.py:dossier_"
        dlg = Gtk.Dialog(title=t(P + "titre"), transient_for=self.win)
        dlg.set_default_size(480, 200)
        enable_window_controls(dlg, t(P + "titre"))
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 14)
        box.append(Gtk.Label(label=t(P + "nom"), xalign=0))
        entry = Gtk.Entry(placeholder_text=t(P + "ex_nom"), hexpand=True); box.append(entry)
        root = get_projects_root(self.config.get("work_dir"))
        box.append(Gtk.Label(label=str(root), xalign=0, wrap=True, css_classes=["dim-label"]))
        status_lbl = Gtk.Label(label="", xalign=0, wrap=True); box.append(status_lbl)
        btn_row = Gtk.Box(spacing=8); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.set_tooltip_text(t("app/projects.py:298:37"))
        btn_cancel.connect("clicked", lambda *_: self._fin(dlg))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="list-add-symbolic"); btn_ok.set_tooltip_text(t("app/projects.py:301:33"))
        btn_row.append(btn_cancel); btn_row.append(btn_ok); box.append(btn_row)

        def _do_create(*_):
            name = entry.get_text().strip()
            if not name or name in (".", "..") or any(c in name for c in "/\\\0"):
                return status_lbl.set_text(t(P + "err_nom"))
            path = Path(root) / name
            if path.exists():
                return status_lbl.set_text(tf(P + "err_existe", path))
            try:
                path.mkdir(parents=True)
            except OSError as e:
                return status_lbl.set_text(str(e))
            self._fin(dlg)
            if self._load_project(path):
                self.file_panel.stack.set_visible_child_name("files")
                self._ajouter_auteur(path)
                self._show_toast(tf(P + "ok", name))

        btn_ok.connect("clicked", _do_create)
        entry.connect("activate", _do_create)
        dlg.present()

    def _open_new_extension_dialog(self, *_):
        """Dialog « Nouvelle extension GNOME Shell » : crée <projets>/<uuid>/ (metadata.json, extension.js, prefs.js,
        stylesheet.css + GNOME_SHELL.md, le dictionnaire copié depuis extension_template/) puis l'ouvre comme projet. Voir widgets/gnome_extension_creator.py."""
        from ..widgets import gnome_extension_creator as gec
        P = "app/projects.py:ext_"
        dlg = Gtk.Dialog(title=t(P + "titre"), transient_for=self.win)
        dlg.set_default_size(480, 300)
        enable_window_controls(dlg, t(P + "titre"))
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 14)
        fields = {}
        for key, hold in (("nom", t(P + "ex_nom")), ("uuid", "mon-extension@exemple.org"), ("desc", "")):
            box.append(Gtk.Label(label=t(P + key), xalign=0))
            fields[key] = Gtk.Entry(placeholder_text=hold, hexpand=True); box.append(fields[key])
        # Projet déjà ouvert sans metadata.json (ex. dépôt Git vide cloné) : l'extension peut y être créée directement, à la racine.
        open_root = self.project_root if self.project_root and Path(self.project_root).is_dir() and not (Path(self.project_root) / "metadata.json").exists() else None
        chk_here = None
        if open_root:
            chk_here = Gtk.CheckButton(label=tf("app/projects.py:dans_ouvert", Path(open_root).name), active=(Path(open_root) / ".git").exists())  # dépôt : tout à la racine, à côté de .git ; sinon nouveau dossier
            box.append(chk_here)
        status_lbl = Gtk.Label(label="", xalign=0, wrap=True); box.append(status_lbl)
        btn_row = Gtk.Box(spacing=8); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic"); btn_cancel.set_tooltip_text(t("app/projects.py:298:37"))
        btn_cancel.connect("clicked", lambda *_: self._fin(dlg))
        btn_ok = Gtk.Button(css_classes=["suggested-action"], icon_name="list-add-symbolic"); btn_ok.set_tooltip_text(t("app/projects.py:301:33"))
        btn_row.append(btn_cancel); btn_row.append(btn_ok); box.append(btn_row)

        def _do_create(*_):
            nom, uuid = fields["nom"].get_text().strip(), fields["uuid"].get_text().strip()
            if not nom:
                return status_lbl.set_text(t(P + "err_nom"))
            if not gec.uuid_valide(uuid):
                return status_lbl.set_text(t(P + "err_uuid"))
            try:
                here = bool(chk_here and chk_here.get_active())
                path = gec.creer(Path(open_root) if here else get_projects_root(self.config.get("work_dir")), uuid, nom, fields["desc"].get_text().strip(), ici=here)
            except FileExistsError as e:
                return status_lbl.set_text(tf(P + "err_existe", e))
            except OSError as e:
                return status_lbl.set_text(str(e))
            self._fin(dlg)
            if self._load_project(path):
                self.file_panel.stack.set_visible_child_name("files")
                self._ajouter_auteur(path)
                self._show_toast(tf(P + "ok", nom))

        btn_ok.connect("clicked", _do_create)
        fields["desc"].connect("activate", _do_create)
        dlg.present()

    def _open_new_plugin_dialog(self, *_):
        """Dialog « Créer un plugin » (assisté) : plugin complet prêt à exécuter + README de l'API ; voir widgets/plugin_creator.py."""
        from ..widgets import plugin_creator
        plugin_creator.open_dialog(self)

    def _open_new_mobile_dialog(self, *_):
        """Dialog « Créer une application mobile » ; voir widgets/mobile_creator.py."""
        from ..widgets import mobile_creator
        mobile_creator.open_dialog(self)

    def _open_new_serena_extension_dialog(self, *_):
        """Dialog « Créer une extension Serena » (assisté) : extension complète prête à exécuter (journal de session) + README du contrat des extensions ;
        voir widgets/extension_creator.py. (Les extensions GNOME Shell ont leur propre dialogue : _open_new_extension_dialog.)"""
        from ..widgets import extension_creator
        extension_creator.open_dialog(self)

    def _open_manage_serena_extensions_dialog(self, *_):
        """Dialog « Gérer les extensions Serena » : activer, désactiver, recharger à chaud, désinstaller, ordre de priorité ; voir widgets/extension_manager_dialog.py."""
        from ..widgets import extension_manager_dialog
        extension_manager_dialog.open_dialog(self)

    def _open_install_serena_extension_dialog(self, *_):
        """Dialog « Installer une extension Serena » : fichier .py, zip, dossier, adresse distante ou dépôt GitHub (avec ou sans git) ;
        voir widgets/extension_install_dialog.py."""
        from ..widgets import extension_install_dialog
        extension_install_dialog.open_dialog(self)

    def _open_addon_update_dialog(self, *_):
        """Dialog « Mettre à jour les plugins et les extensions » : même processus que la mise à jour de Serena, depuis la source mémorisée à l'installation ;
        voir widgets/addon_update_dialog.py."""
        from ..widgets import addon_update_dialog
        addon_update_dialog.open_dialog(self)

    def _open_clone_dialog(self, *_):
        """Dialog de clonage — à défaut d'un dépôt git (GitHub ou une autre
        forge), la source peut aussi être une archive ZIP (téléchargée via
        wget si présent, sinon en pur Python), le tout pouvant passer par
        Tor (torpy, sans dépendance système) si la source est un .onion ou
        si l'utilisateur le demande explicitement."""
        dlg = Gtk.Dialog(title=t("app.py:1500:32"), transient_for=self.win)
        dlg.set_default_size(480, 320)
        enable_window_controls(dlg, t("app/projects.py:r:373:36"))
        box = dlg.get_content_area(); box.set_spacing(8); set_margins(box, 14)

        # Type de source
        row_source = Gtk.Box(spacing=8)
        row_source.append(Gtk.Label(label=t("app/projects.py:378:43")))
        combo_source = Gtk.ComboBoxText()
        combo_source.append("git", t("app/projects.py:v:380:35"))
        combo_source.append("zip", t("ui3.016"))
        combo_source.set_active_id("git")
        combo_source.set_hexpand(True)
        row_source.append(combo_source)
        box.append(row_source)

        # URL
        box.append(Gtk.Label(label=t("app.py:1506:36"), xalign=0))
        entry_url = Gtk.Entry(placeholder_text=t("app.py:1507:48"))
        entry_url.set_hexpand(True)
        box.append(entry_url)

        # Branche (uniquement pertinent en mode git)
        row_branch = Gtk.Box(spacing=8)
        row_branch.append(Gtk.Label(label=t("app.py:1513:43")))
        entry_branch = Gtk.Entry(text="main"); entry_branch.set_hexpand(True)
        row_branch.append(entry_branch)
        box.append(row_branch)

        # Via Tor — coché automatiquement pour un .onion, mais l'utilisateur
        # peut aussi l'activer sur une URL clearnet pour l'anonymiser.
        check_tor = Gtk.CheckButton(label=t("app/projects.py:402:43"))
        box.append(check_tor)
        lbl_tor_hint = Gtk.Label(xalign=0, wrap=True)
        lbl_tor_hint.add_css_class("dim-label")
        lbl_tor_hint.set_text(
            t("app/projects.py:407:12")
        )
        box.append(lbl_tor_hint)

        # Dossier parent de destination : toujours work_dir/projects (voir
        # config.get_projects_root), même règle que « Nouveau projet Django ».
        clone_parent = str(get_projects_root(self.config.get("work_dir")))
        box.append(Gtk.Label(label=t("app/projects.py:416:36"), xalign=0))
        lbl_dst = Gtk.Label(label=clone_parent, xalign=0, wrap=True)
        lbl_dst.add_css_class("dim-label")
        box.append(lbl_dst)

        # Message de validation seulement (URL vide) : après validation le dialogue se rétracte, plus de progression ici
        status_lbl = Gtk.Label(label="", xalign=0); status_lbl.set_wrap(True)
        box.append(status_lbl)

        # Boutons
        btn_row = Gtk.Box(spacing=8); btn_row.set_halign(Gtk.Align.END)
        btn_cancel = Gtk.Button(icon_name="window-close-symbolic")
        btn_cancel.set_tooltip_text(t("app.py:1545:39"))
        btn_cancel.connect("clicked", lambda *_: self._fin(dlg))
        btn_ok = Gtk.Button( css_classes=["suggested-action"], icon_name="emblem-ok-symbolic")
        btn_ok.set_tooltip_text(t("app.py:1547:35"))
        btn_row.append(btn_cancel); btn_row.append(btn_ok)
        box.append(btn_row)

        def _sync_mode(*_):
            is_git = combo_source.get_active_id() == "git"
            row_branch.set_visible(is_git)

        def _sync_tor_from_url(*_):
            # Auto-coche (sans jamais décocher tout seul) dès qu'une adresse
            # .onion est saisie — l'utilisateur reste libre de la décocher.
            if remote_fetch.is_onion_url(entry_url.get_text().strip()):
                check_tor.set_active(True)

        combo_source.connect("changed", _sync_mode)
        entry_url.connect("changed", _sync_tor_from_url)
        _sync_mode()

        def _do_clone(*_):
            url     = entry_url.get_text().strip()
            branch  = entry_branch.get_text().strip() or "main"
            mode    = combo_source.get_active_id()
            via_tor = check_tor.get_active()
            dst     = clone_parent
            if not url:
                status_lbl.set_text(t("app.py:1562:37"))
                return
            import shutil, subprocess, threading

            # Nom de dossier = dernier segment de l'URL, sans .git ni .zip
            repo_name = url.rstrip("/").split("/")[-1].removesuffix(".git").removesuffix(".zip") or "projet"
            clone_dir = Path(dst) / repo_name

            self._fin(dlg)  # se rétracte dès la validation (comme « Nouveau projet Django ») ; le clonage continue en arrière-plan
            self._show_toast(tf("app/projects.py:clone:started", repo_name))

            def _on_success(path):
                if self._load_project(path):
                    self.file_panel.stack.set_visible_child_name("files")
                    self._show_toast(tf("app/projects.py:482:39", repo_name))
                else:
                    shutil.rmtree(path, ignore_errors=True)

            def _on_error(msg):
                global_log(tf("app/projects.py:log:495:27", repo_name, msg))  # la notification disparaît vite : le détail reste au journal
                self._show_toast(tf("app/projects.py:clone:failed", msg))  # dialogue déjà rétracté : l'erreur se dit par notification

            def _thread_git():
                git = shutil.which("git")
                if not git:
                    GLib.idle_add(_on_error, t("app.py:1572:37")); return
                cmd = [git]
                try:
                    from .. import git_support  # même environnement que le Control Panel : fenêtre d'identifiants au lieu d'un terminal absent
                    env = git_support.clone_env(git, self.config.get("git_clone_ask_credentials", True))
                    if via_tor:
                        args, env = remote_fetch.git_tor(git, url, env)
                        cmd += args
                    cmd += ["clone", "--branch", branch, "--depth", "1", url, str(clone_dir)]
                    result = subprocess.run(cmd, capture_output=True, text=True, timeout=300, env=env)
                    if result.returncode != 0:
                        err = (result.stderr or result.stdout or t("ui2.038")).strip()
                        GLib.idle_add(_on_error, err)
                    else:
                        GLib.idle_add(_on_success, clone_dir)
                except subprocess.TimeoutExpired:
                    GLib.idle_add(_on_error, t("app/projects.py:r:508:45"))
                except Exception as e:
                    GLib.idle_add(_on_error, str(e))

            def _thread_zip():
                zip_path = Path(dst) / f".__download_{repo_name}.zip"
                try:
                    if via_tor:
                        remote_fetch.download_zip_via_torpy(url, zip_path)
                    else:
                        remote_fetch.download_zip_plain(url, zip_path)
                    final_dir = remote_fetch.extract_zip_as_project(zip_path, Path(dst), repo_name)
                    GLib.idle_add(_on_success, final_dir)
                except Exception as e:
                    GLib.idle_add(_on_error, str(e))
                finally:
                    zip_path.unlink(missing_ok=True)

            threading.Thread(target=_thread_git if mode == "git" else _thread_zip, daemon=True).start()

        btn_ok.connect("clicked", _do_clone)
        entry_url.connect("activate", _do_clone)
        dlg.present()
