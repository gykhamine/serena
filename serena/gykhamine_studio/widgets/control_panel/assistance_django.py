"""assistance_django — section « Assistance Django » du Control Panel (logique : widgets/django_assistance.py, sans GTK).

Boutons : installation + configuration automatiques (WhiteNoise, DRF, Celery, CORS, Debug Toolbar, cache Redis), structure de projet
sérieux, complétion d'une application. `startapp` / `startproject` passent aussi par ici : app et projet sortent complets."""
import sys, threading
from pathlib import Path
import gi
from ...i18n import t, tf
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib
from ...config import set_margins, enable_window_controls
from ...ui_icons import icon_button
from ..responsive import buttons_as_list
from .. import django_assistance as DA

_P = "widgets/control_panel/assistance_django.py:"
_PAQUETS = (("whitenoise", "WhiteNoise"), ("drf", "DRF"), ("celery", "Celery"), ("cors", "CORS"), ("toolbar", "Debug Toolbar"), ("daphne", "Daphne"), ("redis", "Cache Redis"))


class AssistanceDjangoMixin:
    """Méthodes de ControlPanel : assistance automatique des projets Django."""

    def _assist_log(self, cle, *args):
        """Journal du terminal : clé d'étape traduite (« raw » = ligne brute d'une commande) ; sûr depuis un thread."""
        GLib.idle_add(self.terminal._log, args[0] if cle == "raw" else tf(_P + "log:" + cle, *args))

    def _assist_lancer(self, travail, apres=None):
        """Exécute travail(log) dans un thread ; `apres(ok)` revient dans GTK ; le panneau se rétracte à la fin (comme _run_cmd(retract=True))."""
        self._retour_terminal()
        def _thread():
            ok = False
            try:
                ok = bool(travail(self._assist_log))
            except Exception as e:
                self._assist_log("erreur", e)
            def _fin():
                self._retract_panel()
                if self.get_project_root() and self.on_load_project: self.on_load_project(self.get_project_root())
                if apres: apres(ok)
                return False
            GLib.idle_add(_fin)
        threading.Thread(target=_thread, daemon=True).start()

    # ── création assistée (appelées par django_commands.py) ──
    def _assist_startapp(self, mp, app_name):
        self._assist_lancer(lambda log: DA.creer_app_complete(mp, app_name, log),
                            lambda ok: self.show_toast(tf(_P + ("app_ok" if ok else "app_echec"), app_name)))

    def _assist_startproject(self, root, project_name):
        def _travail(log):
            if DA.lancer([sys.executable, "-m", "django", "startproject", project_name, "."], root, log) != 0: return False
            DA.completer_projet(root / "manage.py", log); return True
        self._assist_lancer(_travail, lambda ok: self.show_toast(tf(_P + ("projet_ok" if ok else "projet_echec"), project_name)))

    # ── boutons de la section ──
    def _build_assistance_section(self):
        lbl = Gtk.Label(label=t(_P + "titre"), xalign=0, margin_top=6); lbl.add_css_class("dim-label"); self.append(lbl)
        grid = Gtk.Grid(); grid.set_column_spacing(6); grid.set_row_spacing(6)
        boutons = [("dj_assist_projet", t(_P + "projet"), t(_P + "tip:projet"), self._assist_projet_complet),
                   ("dj_assist_app", t(_P + "app"), t(_P + "tip:app"), self._show_completer_app_dialog)]
        boutons += [("dj_assist_install", nom, t(_P + "tip:" + cle), (lambda *_, c=cle: self._assist_paquet(c))) for cle, nom in _PAQUETS]
        for i, (cle_icone, texte, tip, cb) in enumerate(boutons):
            b = icon_button(cle_icone, label=texte, css_classes=["ctrl-btn"], tooltip_override=tip); b.connect("clicked", cb)
            grid.attach(b, i % 2, i // 2, 1, 1)
        self.append(grid)

    def _assist_manage(self):
        mp = self._manage_path()
        if not mp: self.show_toast(t("widgets/control_panel/django_commands.py:434:29"))
        return mp

    def _assist_paquet(self, cle):
        mp = self._assist_manage()
        if mp: self._assist_lancer(lambda log: DA.appliquer_paquet(cle, mp, log), lambda ok: self.show_toast(tf(_P + ("paquet_ok" if ok else "paquet_echec"), cle)))

    def _assist_projet_complet(self, *_):
        mp = self._assist_manage()
        if mp: self._assist_lancer(lambda log: DA.completer_projet(mp, log) or True, lambda ok: self.show_toast(t(_P + "projet_complete")))

    def _show_completer_app_dialog(self, *_):
        mp = self._assist_manage()
        if not mp: return
        apps = DA.applications(mp)
        if not apps: return self.show_toast(t(_P + "aucune_app"))
        dlg = Gtk.Dialog(title=t(_P + "app"), transient_for=self.get_root()); self._arm_dialog(dlg)
        dlg.set_resizable(False); dlg.set_default_size(-1, -1); enable_window_controls(dlg, t(_P + "app"))
        box = dlg.get_content_area(); box.set_spacing(10); set_margins(box, 16)
        box.append(Gtk.Label(label=t(_P + "app_aide"), xalign=0, wrap=True, css_classes=["dim-label"]))
        choix = Gtk.DropDown.new_from_strings(apps); box.append(choix)
        row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
        b_non = Gtk.Button(icon_name="window-close-symbolic", tooltip_text=t("widgets/control_panel.py:1411:39"))
        b_ok = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], tooltip_text=t("widgets/control_panel.py:1412:39"))
        row.append(b_non); row.append(b_ok); box.append(row)
        def _ok(*_):
            nom = apps[choix.get_selected()]; dlg.destroy()
            self._assist_lancer(lambda log: DA.completer_app(mp, mp.parent / nom, log) or True, lambda ok: self.show_toast(tf(_P + "app_ok", nom)))
        b_ok.connect("clicked", _ok); b_non.connect("clicked", lambda *_: dlg.destroy())
        buttons_as_list(box); dlg.present()
