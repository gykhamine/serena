#!/usr/bin/env python3
"""Interface GTK d'un projet intégrée à la fenêtre principale, en plein écran comme le navigateur.
Modifie config.py, app/core.py, app/shell.py, app/projects.py, plugin_api_server.py et i18n_defaults/{fr,en}.json
(projet_gtk.py et widgets/projet_gtk_dialog.py sont de nouveaux fichiers, déjà en place). Idempotent.
Usage : python3 patchs/projet_gtk_plein_ecran.py [--simuler]"""
import json, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
SIMULER = "--simuler" in sys.argv
MARQUE = "projet_gtk"


def remplacer(fichier, ancre, nouveau, apres=False):
    """Insère `nouveau` avant (ou après) `ancre` — l'ancre doit exister EXACTEMENT une fois ; déjà appliqué = rien."""
    p = RACINE / fichier
    s = p.read_text(encoding="utf-8")
    if nouveau.strip() in s:
        print(f"= {fichier} : déjà appliqué ({nouveau.strip().splitlines()[0][:50]}…)")
        return
    if s.count(ancre) != 1:
        sys.exit(f"✗ {fichier} : ancre trouvée {s.count(ancre)} fois (attendu 1) : {ancre[:60]!r}")
    s = s.replace(ancre, ancre + nouveau if apres else nouveau + ancre)
    if not SIMULER:
        p.write_text(s, encoding="utf-8")
    print(f"+ {fichier}")


# ── config.py : la barre ✕/🗕 d'un dialogue routé est retrouvable (masquée en plein écran) ──────────────
remplacer("config.py", "        bar = build_window_bar()\n", "        window._gy_close_bar = bar\n", apres=True)

# ── app/core.py : bouton d'en-tête, bouton flottant plein écran, entrée du panneau ──────────────────────
remplacer("app/core.py", "        header.pack_start(btn_web)\n", '''        # Interface GTK du projet (projet_gtk.py) : visible seulement si le projet en a une ; même bascule que le navigateur.
        self._btn_projet_gtk = Gtk.Button(icon_name="video-display-symbolic", css_classes=["flat"], visible=False)
        self._btn_projet_gtk.set_tooltip_text(t("app/core.py:projet_gtk_btn")); self._btn_projet_gtk.connect("clicked", self._projet_gtk_bouton)
        header.pack_start(self._btn_projet_gtk)
''', apres=True)
_p = RACINE / "app/core.py"; _s = _p.read_text(encoding="utf-8")
_L = '''            ("applications-engineering-symbolic", "app/core.py:maintenance_rpm", self._open_rpm_maintenance, None)):\n'''
if "app/core.py:projet_gtk\"," in _s:
    print("= app/core.py : entrée du panneau déjà appliquée")
else:
    if _s.count(_L) != 1:
        sys.exit("✗ app/core.py : ligne maintenance_rpm introuvable")
    if not SIMULER:
        _p.write_text(_s.replace(_L, _L.replace("None)):", "None),") + '''            ("video-display-symbolic", "app/core.py:projet_gtk", self._open_projet_gtk_config, None)):\n'''), encoding="utf-8")
    print("+ app/core.py : entrée du panneau")
remplacer("app/core.py", "        main_box.append(_stack_wrap)\n", '''        # Bouton flottant plein écran (coin bas-droite, marges à 0) de l'interface GTK du projet : discret, au fond du coin.
        _stack_overlay = Gtk.Overlay(hexpand=True, vexpand=True); _stack_overlay.set_child(_stack_wrap)
        self._btn_gtk_fs = Gtk.Button(icon_name="view-fullscreen-symbolic", css_classes=["osd", "circular"], halign=Gtk.Align.END,
                                      valign=Gtk.Align.END, margin_top=0, margin_bottom=0, margin_start=0, margin_end=0, visible=False)
        self._btn_gtk_fs.connect("clicked", self._projet_gtk_bascule_fs)
        _stack_overlay.add_overlay(self._btn_gtk_fs)
        self._main_stack.connect("notify::visible-child-name", self._projet_gtk_sync)
        main_box.append(_stack_overlay)
''', apres=False)
# l'ancienne ligne main_box.append(_stack_wrap) est remplacée (le wrap est maintenant dans l'overlay)
p = RACINE / "app/core.py"; s = p.read_text(encoding="utf-8")
if "        main_box.append(_stack_wrap)\n" in s and not SIMULER:
    p.write_text(s.replace("        main_box.append(_stack_wrap)\n", "", 1), encoding="utf-8"); print("- app/core.py : ancien append du stack retiré")

# ── app/shell.py : plein écran de l'interface du projet (comme le navigateur) ───────────────────────────
remplacer("app/shell.py", "    def _open_embedded_browser(self, *_):\n", '''    # ── Interface GTK du projet (projet_gtk.py) : page du stack principal, plein écran comme le navigateur ──
    def _projet_gtk_page(self):
        """Nom de la page du stack qui porte l'interface du projet (None si elle n'existe plus)."""
        win = self._projet_gtk_vivante()
        return None if win is None else self._main_stack.get_page(win._gy_stack_slot).get_name()

    def _projet_gtk_plein_ecran(self, on: bool):
        """Plein écran : en-tête, bandeau et barre de statut masqués (comme le navigateur), barre ✕/🗕 du dialogue masquée aussi ;
        la fenêtre n'est jamais mise en fullscreen(). Hors de la page du projet, jamais d'en-tête masqué."""
        page = self._projet_gtk_page()
        on = bool(on) and page is not None and page == self._main_stack.get_visible_child_name()
        if on != getattr(self, "_gtk_fs", False):
            self._gtk_fs = on
            self._on_browser_fullscreen(on)
            bar = getattr(self._projet_gtk_vivante(), "_gy_close_bar", None)
            if bar is not None:
                bar.set_visible(not on)
        self._projet_gtk_sync()

    def _projet_gtk_bascule_fs(self, *_):
        self._projet_gtk_plein_ecran(not getattr(self, "_gtk_fs", False))

    def _projet_gtk_sync(self, *_):
        """Bouton flottant : visible seulement sur la page du projet, icône selon l'état (plein écran ou non)."""
        btn = getattr(self, "_btn_gtk_fs", None)
        if btn is None:
            return
        page = self._projet_gtk_page()
        fs = getattr(self, "_gtk_fs", False)
        btn.set_visible(page is not None and page == self._main_stack.get_visible_child_name())
        btn.set_icon_name("view-restore-symbolic" if fs else "view-fullscreen-symbolic")
        btn.set_tooltip_text(t("app/shell.py:projet_gtk:fs_exit") if fs else t("app/shell.py:projet_gtk:fs_enter"))

    def _projet_gtk_bouton(self, *_):
        """Bouton d'en-tête : depuis l'interface du projet → retour à l'interface principale (page conservée, retrouvable) ;
        ailleurs → l'interface du projet (lancée si besoin), en plein écran si le réglage le demande."""
        if self._projet_gtk_page() is not None and self._projet_gtk_page() == self._main_stack.get_visible_child_name():
            self._projet_gtk_plein_ecran(False)
            self._go_home()
        else:
            self._projet_gtk_lancer()

''')
p = RACINE / "app/shell.py"; s = p.read_text(encoding="utf-8")
ancre = "            self.embedded_browser.set_page_fullscreen(False)  # jamais d'en-tête masqué hors du navigateur\n"
ajout = "        if name != self._projet_gtk_page():\n            self._projet_gtk_plein_ecran(False)  # idem hors de l'interface du projet\n"
if ajout not in s:
    if s.count(ancre) != 1:
        sys.exit("✗ app/shell.py : ancre _stack_show introuvable")
    if not SIMULER:
        p.write_text(s.replace(ancre, ancre + ajout, 1), encoding="utf-8")
    print("+ app/shell.py : _stack_show")

# ── app/projects.py : réglage, lancement, fermeture, lancement automatique ──────────────────────────────
remplacer("app/projects.py", "    # ── RÈGLE : un projet hors du dossier de travail s'ouvre sur place OU par copie (choix)", '''    # ── Interface GTK du projet (projet_gtk.py) : point d'entrée IMPORTÉ, fenêtre construite dans le stack principal ─────
    def _open_projet_gtk_config(self, *_):
        """Réglage permanent du projet ouvert : point d'entrée, lancement automatique, plein écran."""
        if not self.project_root:
            self._show_toast(t("app/projects.py:projet_gtk:no_project")); return
        from ..widgets.projet_gtk_dialog import ProjetGtkDialog
        self._projet_gtk_conf_dlg = ProjetGtkDialog(self.win, self.project_root, self._projet_gtk_refresh_button, self._projet_gtk_lancer)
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
        return self._projet_gtk_montrer()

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
        self._projet_gtk_plein_ecran(False)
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
        run_async(_calcul, lambda ok: self._btn_projet_gtk.set_visible(bool(ok) or self._projet_gtk_vivante() is not None))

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
                if not _STACK_HOST.get("make_slot") and essais > 0:
                    essais -= 1
                    return True
                self._projet_gtk_lancer()
                return False
            GLib.timeout_add(300, _essai)
        run_async(lambda: projet_gtk.lire(path), _suite)

''')
remplacer("app/projects.py", "        self.project_root = path\n        self._sync_control_panel_project()", "        self._projet_gtk_fermer()  # l'interface d'un autre projet ne reste jamais affichée\n")
remplacer("app/projects.py", "        self._maybe_autorun_capsule(path)\n        self.event_bus.emit(\"project.opened\"", "        self._projet_gtk_apres_ouverture(path)\n")
remplacer("app/projects.py", "            self.file_panel.unload_project()\n", "            self._projet_gtk_fermer(); self._projet_gtk_refresh_button()\n")

# ── plugin_api_server.py ────────────────────────────────────────────────────────────────────────────
remplacer("plugin_api_server.py", "  POST /ui/toggle_left\n", "  POST /ui/open_projet_gtk       (interface GTK du projet : lancée ou ramenée devant)\n  POST /ui/projet_gtk_config     (réglage : point d'entrée, automatique, plein écran)\n")
remplacer("plugin_api_server.py", '            "/ui/open_rpm_maintenance": lambda: a._open_rpm_maintenance(),\n',
          '            "/ui/open_projet_gtk":      lambda: a._projet_gtk_lancer(),\n            "/ui/projet_gtk_config":    lambda: a._open_projet_gtk_config(),\n', apres=True)

# ── i18n ─────────────────────────────────────────────────────────────────────────────────────────────
D = "widgets/projet_gtk_dialog.py:"
CLES = {
    "app/core.py:projet_gtk": ("Interface GTK du projet (point d'entrée, plein écran)", "Project GTK interface (entry point, full screen)"),
    "app/core.py:projet_gtk_btn": ("Interface du projet (bascule avec l'interface principale)", "Project interface (switch with the main interface)"),
    "app/shell.py:projet_gtk:fs_enter": ("Plein écran", "Full screen"),
    "app/shell.py:projet_gtk:fs_exit": ("Quitter le plein écran", "Exit full screen"),
    "app/projects.py:projet_gtk:no_project": ("Ouvrez d'abord un projet.", "Open a project first."),
    "app/projects.py:projet_gtk:err": ("Interface du projet « {0} » impossible : {1} — {2}", "Project interface \"{0}\" failed: {1} — {2}"),
    D + "title": ("Interface GTK du projet", "Project GTK interface"),
    D + "intro": ("Le point d'entrée est un fichier .py du projet qui définit une fenêtre GTK. Il est importé et construit dans la fenêtre principale (même boucle GTK), jamais lancé à part. Réglage permanent, propre à ce projet.",
                  "The entry point is a project .py file that defines a GTK window. It is imported and built inside the main window (same GTK loop), never started separately. Permanent setting, specific to this project."),
    D + "entree": ("Point d'entrée", "Entry point"),
    D + "entree_ph": ("Chemin relatif au projet, ex. interface/main.py (vide : aucune interface)", "Path relative to the project, e.g. interface/main.py (empty: no interface)"),
    D + "auto": ("Lancer automatiquement à l'ouverture du projet", "Start automatically when the project opens"),
    D + "plein": ("Plein écran (comme le navigateur : tout l'écran à l'interface)", "Full screen (like the browser: the whole screen for the interface)"),
    D + "enregistrer": ("Enregistrer", "Save"),
    D + "lancer": ("Enregistrer et lancer", "Save and start"),
    D + "aucune": ("Aucune fenêtre GTK trouvée dans le projet : saisissez le chemin à la main.", "No GTK window found in the project: type the path by hand."),
    D + "enregistre": ("Réglage enregistré.", "Setting saved."),
    D + "err_entree_invalide": ("Point d'entrée introuvable ou hors du projet.", "Entry point not found or outside the project."),
    D + "err_ecriture": ("Écriture du réglage impossible.", "Could not write the setting."),
}
for i, langue in enumerate(("fr", "en")):
    p = RACINE / "i18n_defaults" / f"{langue}.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    neuf = {k: v[i] for k, v in CLES.items() if k not in d}
    if neuf and not SIMULER:
        d.update(neuf)
        p.write_text(json.dumps(d, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"i18n {langue} : {len(neuf)} clé(s) ajoutée(s)")
