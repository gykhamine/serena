"""Fenêtre de mise à jour de Serena. Mode simple (source Git déjà réglée) : UN bouton « Mettre à jour maintenant » qui compare, applique et redémarre.
Options avancées (repliées si la source est réglée) : source (zip, dossier, dépôt Git), aperçu des fichiers touchés, application manuelle.
Éléments présents ici mais absents de la source (un dossier absent = une seule ligne) : deux cases, « Supprimer » (copie dans .gyboard_corbeille)
et « Omettre » (oublié volontairement, mémorisé : ni supprimé, ni écrasé, et le contenu de la source n'y entre jamais) — widgets/orphan_choice.py ;
tant qu'il en reste à trier, le bouton unique n'applique pas tout seul : l'utilisateur choisit d'abord."""
from __future__ import annotations
import threading
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

from .. import maj_choix, serena_update as maj
from ..async_utils import run_async
from ..config import enable_window_controls, set_margins, global_log
from ..database import save_config
from ..erreurs import signaler_erreur
from ..fermeture_terminaux import fermer_terminaux
from ..i18n import t, tf
from .orphan_choice import OrphanChoice, bouton_omis, confirmer_suppression, monter_onglet, sauver_omis
from ..ui_icons import tab_label_box

_K = "widgets/serena_update_dialog.py:"
_GENRES = ("zip", "dossier", "git")


def redemarrer_serena(app):
    """Arrête proprement les serveurs et terminaux puis relance Serena (sans fermeture de l'application, donc sans reboot)."""
    for serveur in (app.plugin_api_server, app.project_update_server):
        try:
            if serveur:
                serveur.stop()
        except Exception:
            signaler_erreur()

    def fermer_puis_relancer():
        try:
            fermer_terminaux()
        except Exception:
            signaler_erreur()  # la mise à jour est appliquée : on redémarre quand même
        GLib.idle_add(maj.redemarrer)

    threading.Thread(target=fermer_puis_relancer, daemon=True).start()
    return False


class SerenaUpdateDialog(Gtk.Window):
    def __init__(self, app):
        super().__init__()
        self.app, self.plan, self._occupe = app, None, False
        cfg0 = app.config or {}
        self.simple = cfg0.get("serena_update_source") == "git" and bool((cfg0.get("serena_update_repo") or "").strip())
        self.set_default_size(520, 300) if self.simple else self.set_default_size(720, 560)
        if app.win:
            self.set_transient_for(app.win)
        enable_window_controls(self, t(_K + "title"))
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(root, 12)
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)   # onglet « Mise à jour » ; les éléments absents de la source ont le leur

        cfg = app.config or {}
        self.genre = Gtk.DropDown.new_from_strings([t(_K + g) for g in _GENRES])
        genre = cfg.get("serena_update_source", "")
        self.genre.set_selected(_GENRES.index(genre) if genre in _GENRES else 0)
        self.valeur = Gtk.Entry(hexpand=True)
        self.parcourir = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=t(_K + "browse"))
        self.branche = Gtk.Entry(text=cfg.get("serena_update_branch", ""), placeholder_text=t(_K + "branch"))
        ligne = Gtk.Box(spacing=6)
        ligne.append(self.valeur)
        ligne.append(self.parcourir)
        # Dossier à mettre à jour : à choisir une fois, mémorisé (vide = l'installation en cours).
        self.cible = Gtk.Entry(text=cfg.get("serena_update_cible", ""), placeholder_text=str(maj.INSTALL_DIR), hexpand=True)
        self.parcourir_cible = Gtk.Button(icon_name="folder-open-symbolic", tooltip_text=t(_K + "browse"))
        ligne_cible = Gtk.Box(spacing=6)
        ligne_cible.append(self.cible)
        ligne_cible.append(self.parcourir_cible)
        tech = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        for w in (self.genre, ligne, self.branche,
                  Gtk.Label(label=tf(_K + "cible_label", str(maj.INSTALL_DIR)), xalign=0, wrap=True), ligne_cible):
            tech.append(w)

        self.apercu = Gtk.TextView(editable=False, monospace=True)
        tech.append(Gtk.ScrolledWindow(child=self.apercu, vexpand=True, min_content_height=160))
        boutons = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        self.btn_analyse = Gtk.Button(label=t(_K + "analyze"))
        self.btn_maj = Gtk.Button(label=t(_K + "apply"), css_classes=["suggested-action"], sensitive=False)
        boutons.append(bouton_omis(self, app.config, lambda: Path(self.cible.get_text().strip() or maj.INSTALL_DIR)))
        boutons.append(self.btn_analyse)
        boutons.append(self.btn_maj)
        tech.append(boutons)

        # Un seul geste pour l'utilisateur final : comparer, appliquer, redémarrer.
        self.btn_simple = Gtk.Button(label=t(_K + "simple_update"), css_classes=["suggested-action", "pill"], halign=Gtk.Align.CENTER)
        self.btn_simple.set_visible(self.simple)
        page.append(Gtk.Label(label=t(_K + "simple_hint"), xalign=0, wrap=True, visible=self.simple))
        page.append(self.btn_simple)
        self.lbl_cible = Gtk.Label(label=tf(_K + "cible_info", self._cible_texte()), xalign=0, wrap=True, selectable=True, css_classes=["dim-label"], visible=self.simple)
        page.append(self.lbl_cible)
        self.etat = Gtk.Label(xalign=0, wrap=True, selectable=True)
        page.append(self.etat)

        # Éléments présents dans le dossier mis à jour mais absents de la source : « Supprimer » / « Omettre » (dossier absent = une ligne).
        self.orph = OrphanChoice(maj.CORBEILLE)
        self.avance = Gtk.Expander(label=t(_K + "advanced"), child=tech, expanded=not self.simple)
        page.append(self.avance)
        nb = Gtk.Notebook(vexpand=True)
        nb.append_page(page, tab_label_box("software-update-available-symbolic", t(_K + "tab_update")))
        monter_onglet(nb, self.orph, basculer=True)   # choix obligatoire avant d'appliquer : l'onglet s'ouvre tout seul
        root.append(nb)
        self.set_child(root)

        self.genre.connect("notify::selected", self._changer_genre)
        self.valeur.connect("changed", self._perimer)
        self.branche.connect("changed", self._perimer)
        self.parcourir.connect("clicked", self._choisir)
        self.cible.connect("changed", self._perimer)
        self.parcourir_cible.connect("clicked", self._choisir_cible)
        self.btn_simple.connect("clicked", self._simple)
        self.btn_analyse.connect("clicked", self._analyser)
        self.btn_maj.connect("clicked", self._appliquer)
        self.connect("close-request", self._fermer)
        self._changer_genre()

    def _cible_texte(self) -> str:
        """Dossier cible réglé (ou l'installation en cours si le champ est vide)."""
        return ((self.app.config or {}).get("serena_update_cible") or "").strip() or str(maj.INSTALL_DIR)

    def _choisir_cible(self, *_):
        dlg = Gtk.FileDialog(title=t(_K + "browse"))

        def fini(d, res):
            try:
                f = d.select_folder_finish(res)
            except GLib.Error:
                return   # choix annulé
            self.cible.set_text(f.get_path() or "")

        dlg.select_folder(self, None, fini)

    def _genre(self) -> str:
        return _GENRES[self.genre.get_selected()]

    def _changer_genre(self, *_):
        git = self._genre() == "git"
        self.parcourir.set_visible(not git)
        self.branche.set_visible(git)
        self.valeur.set_placeholder_text(t(_K + "hint_" + self._genre()))
        self.valeur.set_text((self.app.config or {}).get("serena_update_repo", "") if git else "")
        self._perimer()

    def _perimer(self, *_):
        """Source modifiée : l'ancienne analyse ne vaut plus."""
        if self.plan:
            self.plan.nettoyer()
            self.plan = None
        self.btn_maj.set_sensitive(False)
        self.apercu.get_buffer().set_text("")
        self.etat.set_text("")
        self.orph.vider()

    def _choisir(self, *_):
        zip_ = self._genre() == "zip"
        dlg = Gtk.FileDialog(title=t(_K + "browse"))

        def fini(d, res):
            try:
                f = d.open_finish(res) if zip_ else d.select_folder_finish(res)
            except GLib.Error:
                return   # choix annulé
            self.valeur.set_text(f.get_path() or "")

        (dlg.open if zip_ else dlg.select_folder)(self, None, fini)

    def _travail(self, message: str, fonction, suite):
        """Exécute `fonction` hors du thread GTK, contrôles gelés pendant ce temps."""
        def figer(oui):
            self._occupe = oui
            for w in (self.genre, self.valeur, self.branche, self.parcourir, self.cible, self.parcourir_cible, self.btn_analyse, self.btn_simple):
                w.set_sensitive(not oui)

        def travail():
            try:
                return fonction(), None
            except Exception as e:
                signaler_erreur()
                return None, str(e) or type(e).__name__

        def fini(res):
            figer(False)
            valeur, erreur = res
            if erreur:
                self.etat.set_text(tf(_K + "error", erreur))
                global_log(tf(_K + "error", erreur))
            else:
                suite(valeur)

        figer(True)
        self.btn_maj.set_sensitive(False)
        self.etat.set_text(message)
        run_async(travail, on_done=fini)

    def _analyser(self, *_):
        self._perimer()
        genre, valeur, branche = self._genre(), self.valeur.get_text(), self.branche.get_text()
        cible = self.cible.get_text().strip()
        reglages = {"serena_update_source": genre, "serena_update_cible": cible}
        if genre == "git":
            reglages |= {"serena_update_repo": valeur.strip(), "serena_update_branch": branche.strip()}
        self.app.config.update(reglages)
        self.lbl_cible.set_text(tf(_K + "cible_info", self._cible_texte()))
        try:
            db = self.app.config.get("db_path")
            save_config({**reglages, **({"db_path": db} if db else {})})
        except Exception:
            signaler_erreur()
        deja = list(self.app.config.get("serena_update_conserves") or [])
        omis = maj_choix.omis_de(self.app.config, cible or maj.INSTALL_DIR)
        self._travail(t(_K + "analyzing"), lambda: maj.analyser(genre, valeur, branche, cible or maj.INSTALL_DIR, deja, omis), self._montrer)

    def _simple(self, *_):
        """Bouton unique : compare avec la source réglée ; s'il y a du nouveau, applique aussitôt puis redémarre."""
        self._perimer()
        cfg = self.app.config or {}
        depot, branche = (cfg.get("serena_update_repo") or "").strip(), (cfg.get("serena_update_branch") or "").strip()
        cible = (cfg.get("serena_update_cible") or "").strip() or maj.INSTALL_DIR

        deja = list(cfg.get("serena_update_conserves") or [])
        omis = maj_choix.omis_de(cfg, cible)

        def suite(plan):
            self._montrer(plan)
            if plan.entrees:   # des éléments à trier : on n'applique pas tout seul, l'utilisateur choisit puis lance la mise à jour
                self.avance.set_expanded(True)
            elif not plan.vide:
                self._appliquer()

        self._travail(t(_K + "analyzing"), lambda: maj.analyser("git", depot, branche, cible, deja, omis), suite)

    def _montrer(self, plan):
        self.plan = plan
        lignes = [f"+ {r}" for r in plan.nouveaux] + [f"~ {r}" for r in plan.modifies] + [f"- {r}" for r in plan.supprimes]
        self.apercu.get_buffer().set_text("\n".join(lignes))
        self.orph.remplir(plan.entrees)
        if plan.entrees:
            self.etat.set_text(tf(_K + "summary_orph", len(plan.nouveaux), len(plan.modifies), len(plan.supprimes), plan.identiques, len(plan.entrees)))
        else:
            self.etat.set_text(t(_K + "up_to_date") if plan.vide else
                               tf(_K + "summary", len(plan.nouveaux), len(plan.modifies), len(plan.supprimes), plan.identiques))
        self.btn_maj.set_sensitive(not plan.vide or bool(plan.entrees))

    def _appliquer(self, *_):
        plan = self.plan
        if plan is None:
            return
        plan.a_supprimer, plan.a_omettre = self.orph.choix()   # cases cochées ; par défaut aucune : rien n'est touché sans choix
        suppr = plan.a_supprimer_orphelins
        if not suppr:
            self._lancer(plan)
            return
        confirmer_suppression(self, tf(_K + "orph_confirm_title", len(suppr)), tf(_K + "orph_confirm_detail", maj.CORBEILLE),
                              t(_K + "orph_confirm_cancel"), t(_K + "orph_confirm_ok"),
                              lambda: self._lancer(plan) if self.plan is plan else None)

    def _retenir_choix(self, plan):
        """Mémorise le choix : les éléments omis (par dossier mis à jour, voir maj_choix.py) ne sont plus jamais pris en compte ; ceux ni supprimés
        ni omis sont gardés et ne seront plus proposés à la suppression aux prochaines mises à jour."""
        if not plan.entrees:
            return
        cible = plan.cible or maj.INSTALL_DIR
        if plan.a_omettre:
            sauver_omis(self.app.config, cible, plan.omis | plan.a_omettre)
        gardes = sorted(set(self.app.config.get("serena_update_conserves") or [])
                        | {e.cle for e in plan.entrees if e.cle not in plan.a_supprimer and e.cle not in plan.a_omettre})
        try:
            self.app.config["serena_update_conserves"] = gardes
            db = self.app.config.get("db_path")
            save_config({"serena_update_conserves": gardes, **({"db_path": db} if db else {})})
        except Exception:
            signaler_erreur()

    def _lancer(self, plan):
        def fini(_):
            self._retenir_choix(plan)
            courante = maj.est_installation_courante(plan.cible or maj.INSTALL_DIR)
            self.etat.set_text(t(_K + "restarting") if courante else tf(_K + "done_other", str(plan.cible)))
            plan.nettoyer()
            self.plan = None
            self.orph.vider()
            if courante:   # un redémarrage n'a de sens que pour l'installation en cours ; un autre dossier est simplement mis à jour
                GLib.timeout_add(1200, self._redemarrer)

        self._travail(t(_K + "applying"), lambda: maj.appliquer(plan), fini)

    def _redemarrer(self):
        return redemarrer_serena(self.app)

    def _fermer(self, *_):
        if self._occupe:
            return True   # pas de fermeture pendant une écriture
        self._perimer()
        return False
