"""Bouton « Black Ops » de la barre du haut, juste après le logo : Lancer, Configurer, Redémarrer, Arrêter.
Le serveur (API Django du modèle de l'utilisateur) est géré à part (blackops.py) : jamais lié au projet ouvert, aucun éditeur ni autre zone.
Configurer : dossier du projet, port, démarrage automatique avec Serena, et installation / mise à jour par les sources habituelles
(.gyboard, .zip, GitHub : UpdateDialog en mode projet sur ce dossier)."""
from __future__ import annotations

from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

from .. import blackops, ports_reserves
from ..async_utils import run_async
from ..config import set_margins, enable_window_controls, start_in_work_dir
from ..database import save_config
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from ..popover_borne import borner_popover

P = blackops.P


class BlackOpsMenu:
    def __init__(self, get_parent, get_config, show_toast):
        self._parent, self._cfg, self._toast = get_parent, get_config, show_toast
        pop = Gtk.Popover()
        borner_popover(pop)   # ne dépasse jamais la fenêtre, se ferme au clic à côté
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        for icone, cle, cb in (("media-playback-start-symbolic", "lancer", self.lancer),
                               ("emblem-system-symbolic", "configurer", self.configurer),
                               ("view-refresh-symbolic", "redemarrer", self.redemarrer),
                               ("media-playback-stop-symbolic", "arreter", self.arreter)):
            rb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            rb.append(Gtk.Image.new_from_icon_name(icone))
            rb.append(Gtk.Label(label=t(P + cle), xalign=0, hexpand=True))
            b = Gtk.Button(css_classes=["flat"]); b.set_child(rb)
            b.connect("clicked", lambda _b, c=cb: (pop.popdown(), c())); col.append(b)
        pop.set_child(col)
        self.button = Gtk.MenuButton(popover=pop, icon_name="network-server-symbolic", css_classes=["flat"])
        blackops.connecter(self._etat)
        self._etat(blackops.en_marche(), None)

    # ── État ──
    def _etat(self, marche: bool, code):
        (self.button.add_css_class if marche else self.button.remove_css_class)("success")   # icône verte tant que le serveur tourne
        self.button.set_tooltip_text(t(P + ("tip_marche" if marche else "tip_arrete")))
        if not marche and code not in (None, 0, -15, -9):   # arrêt inattendu : on le dit, la raison est dans le journal
            self._toast(tf(P + "plante", code))

    def _dire(self, res):
        if res:
            ok, cle, args = res
            self._toast(tf(cle, *args) if args else t(cle))

    def _en_fond(self, travail):
        run_async(travail, on_done=self._dire, on_error=lambda e: self._toast(tf(P + "erreur", f"{type(e).__name__}: {e}")))

    # ── Actions ──
    def lancer(self):
        cfg = self._cfg(); self._en_fond(lambda: blackops.lancer(cfg))

    def arreter(self):
        self._en_fond(blackops.arreter)

    def redemarrer(self):
        cfg = self._cfg(); self._en_fond(lambda: blackops.redemarrer(cfg))

    def demarrage_auto(self):
        cfg = self._cfg(); self._en_fond(lambda: blackops.demarrage_auto(cfg))

    # ── Configuration ──
    def configurer(self):
        cfg = self._cfg()
        dlg = Gtk.Dialog(title=t(P + "configurer"), transient_for=self._parent())
        dlg.set_default_size(560, -1)
        enable_window_controls(dlg, t(P + "configurer"))
        box = dlg.get_content_area(); box.set_spacing(10); set_margins(box, 14)
        aide = Gtk.Label(label=t(P + "aide"), xalign=0, wrap=True); aide.add_css_class("dim-label"); box.append(aide)

        # Dossier d'installation : imposé, toujours dans le dossier de travail (non modifiable). On choisit la SOURCE à l'installation.
        lbl_dir = Gtk.Label(label=tf(P + "dossier_fixe", str(blackops.dossier(cfg))), xalign=0, wrap=True, selectable=True)
        lbl_dir.add_css_class("dim-label"); box.append(lbl_dir)

        row = Gtk.Box(spacing=8)
        row.append(Gtk.Label(label=t(P + "port"), xalign=0, width_chars=14))
        e_port = Gtk.Entry(hexpand=True); e_port.set_text(str(blackops.port(cfg))); row.append(e_port)
        box.append(row)

        row = Gtk.Box(spacing=8)
        row.append(Gtk.Label(label=t(P + "auto"), xalign=0, hexpand=True))
        sw = Gtk.Switch(valign=Gtk.Align.CENTER); sw.set_active(bool(cfg.get(blackops.CLE_AUTO, True))); row.append(sw)
        box.append(row)

        row = Gtk.Box(spacing=8)
        row.append(Gtk.Label(label=t(P + "ia"), xalign=0, hexpand=True, wrap=True))
        sw_ia = Gtk.Switch(valign=Gtk.Align.CENTER); sw_ia.set_active(bool(cfg.get(blackops.CLE_IA, False))); row.append(sw_ia)
        box.append(row)
        lbl_url = Gtk.Label(xalign=0, selectable=True); lbl_url.add_css_class("dim-label"); box.append(lbl_url)
        def _maj_url(*_):
            try: lbl_url.set_text(blackops.url_api(int(e_port.get_text().strip())))
            except ValueError: lbl_url.set_text("")
        e_port.connect("changed", _maj_url); _maj_url()

        def _installer(*_):
            d = blackops.dossier(cfg)
            try:
                d.mkdir(parents=True, exist_ok=True)   # installation initiale : le dossier cible doit exister
            except OSError as e:
                self._toast(tf(P + "erreur", e)); return
            from .update_dialog import UpdateDialog   # mêmes sources que tout projet : .gyboard, .zip, GitHub
            UpdateDialog(parent=self._parent(), config=self._cfg(), on_installed=lambda _d: self._toast(t(P + "installe")), target_dir=d)
        b_inst = Gtk.Button(icon_name="software-update-available-symbolic", halign=Gtk.Align.START)
        b_inst.set_tooltip_text(t(P + "installer")); b_inst.connect("clicked", _installer); box.append(b_inst)

        bar = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        b_non = Gtk.Button(icon_name="window-close-symbolic"); b_non.set_tooltip_text(t(P + "annuler"))
        b_ok = Gtk.Button(icon_name="document-save-symbolic", css_classes=["suggested-action"]); b_ok.set_tooltip_text(t(P + "enregistrer"))
        bar.append(b_non); bar.append(b_ok); box.append(bar)

        def _enregistrer(*_):
            try:
                p = int(e_port.get_text().strip())
                if not 1 <= p <= 65535:
                    raise ValueError
            except ValueError:
                self._toast(t(P + "port_invalide")); return
            c = self._cfg()
            autre = ports_reserves.proprietaire(c, p, blackops.CLE_PORT)
            if autre:
                self._toast(tf("ports.reserve", p, autre)); return
            ancienne = blackops.url_api(blackops.port(c)).rstrip("/")   # avant de changer le port
            c[blackops.CLE_PORT] = p
            c[blackops.CLE_AUTO] = sw.get_active()
            c[blackops.CLE_IA] = sw_ia.get_active()
            if sw_ia.get_active():   # un seul réglage : l'URL de l'IA de Serena suit le port
                c["llama_url_externe"] = blackops.url_api(p)
            elif (c.get("llama_url_externe") or "").rstrip("/") == ancienne:   # désactivé : on retire seulement l'URL posée par Black Ops
                c["llama_url_externe"] = ""
            save_config(c)
            self._toast(t(P + "enregistre"))
            dlg.destroy()
        b_ok.connect("clicked", _enregistrer); b_non.connect("clicked", lambda *_: dlg.destroy())
        dlg.present()
