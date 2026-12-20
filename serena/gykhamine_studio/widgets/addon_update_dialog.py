"""Fenêtre « Mettre à jour les plugins et les extensions » : même processus que la mise à jour de Serena (comparaison sha256, aperçu, éléments absents de la
source à trier « Supprimer » / « Omettre », corbeille), appliqué au dossier d'un plugin ou d'une extension depuis la source mémorisée à son installation
(widgets/addon_update.py). Un élément à la fois (Analyser, Appliquer) ou tout d'un coup (Tout mettre à jour : ce qui reste à trier n'est jamais appliqué seul)."""
from __future__ import annotations

from pathlib import Path

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from .. import maj_choix, serena_update as maj
from ..async_utils import run_async
from ..config import enable_window_controls, global_log, set_margins
from ..database import save_config
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from . import addon_update as au
from .orphan_choice import OrphanChoice, bouton_omis, confirmer_suppression, sauver_omis
from .plugin_loader import get_plugins_dir

_K = "widgets/addon_update_dialog.py:"
_CLE_CONSERVES = "addon_update_conserves"   # {dossier mis à jour: [clés gardées]} : ni supprimées ni omises, plus jamais proposées


class AddonUpdateDialog(Gtk.Window):
    def __init__(self, app):
        super().__init__()
        self.app, self.mise, self._occupe, self.addons = app, None, False, []
        self.set_default_size(680, 560)
        if app.win:
            self.set_transient_for(app.win)
        enable_window_controls(self, t(_K + "title"))
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(root, 12)
        root.append(Gtk.Label(label=t(_K + "intro"), xalign=0, wrap=True, css_classes=["dim-label"]))
        self.choix = Gtk.DropDown(hexpand=True)
        self.lbl_source = Gtk.Label(xalign=0, wrap=True, selectable=True, css_classes=["dim-label"])
        self.chk_tor = Gtk.CheckButton(label=t(_K + "tor"))
        for w in (self.choix, self.lbl_source, self.chk_tor):
            root.append(w)
        self.etat = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.apercu = Gtk.TextView(editable=False, monospace=True)
        self.orph = OrphanChoice(maj.CORBEILLE)
        for w in (self.etat, Gtk.ScrolledWindow(child=self.apercu, vexpand=True, min_content_height=140), self.orph):
            root.append(w)
        boutons = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        self.btn_analyse = Gtk.Button(label=t(_K + "analyze"))
        self.btn_maj = Gtk.Button(label=t(_K + "apply"), css_classes=["suggested-action"], sensitive=False)
        self.btn_tout = Gtk.Button(label=t(_K + "update_all"))
        boutons.append(bouton_omis(self, app.config, lambda: self._addon().dossier if self._addon() else Path.home()))
        for b in (self.btn_analyse, self.btn_maj, self.btn_tout):
            boutons.append(b)
        root.append(boutons)
        self.set_child(root)
        self.choix.connect("notify::selected", self._changer)
        self.btn_analyse.connect("clicked", self._analyser)
        self.btn_maj.connect("clicked", self._appliquer)
        self.btn_tout.connect("clicked", self._tout)
        self.connect("close-request", self._fermer)
        self._recharger()

    # ── liste des plugins et extensions installés ────────────────────────────────────────────────────────────────────────
    def _recharger(self):
        pd = get_plugins_dir(self.app.config or {})   # dossier créé automatiquement s'il manque
        ed = self.app.extensions.root()
        self.addons = au.lister(pd, ed)
        noms = [tf(_K + ("kind_plugin" if a.kind == au.PLUGIN else "kind_extension"), a.ident) for a in self.addons]
        self.choix.set_model(Gtk.StringList.new(noms or [t(_K + "none")]))
        self.choix.set_selected(next((i for i, a in enumerate(self.addons) if a.origine), 0))
        self.btn_analyse.set_sensitive(bool(self.addons))
        self.btn_tout.set_sensitive(any(a.origine for a in self.addons))
        self._changer()

    def _addon(self):
        i = self.choix.get_selected()
        return self.addons[i] if 0 <= i < len(self.addons) else None

    def _changer(self, *_):
        self._perimer()
        a = self._addon()
        o = a.origine if a else None
        self.lbl_source.set_text(tf(_K + "source", t(_K + "genre_" + o["genre"]), o["valeur"]) if o else (t(_K + "no_source") if a else ""))
        self.btn_analyse.set_sensitive(bool(o) and not self._occupe)

    def _perimer(self, *_):
        if self.mise:
            self.mise.nettoyer()
            self.mise = None
        self.btn_maj.set_sensitive(False)
        self.apercu.get_buffer().set_text("")
        self.etat.set_text("")
        self.orph.vider()

    # ── tâche hors du thread GTK ───────────────────────────────────────────────────────────────────────────────────────────
    def _travail(self, message: str, fonction, suite):
        def figer(oui):
            self._occupe = oui
            for w in (self.choix, self.chk_tor, self.btn_analyse, self.btn_tout):
                w.set_sensitive(not oui)

        def travail():
            try:
                return fonction(), None
            except Exception as e:   # noqa: BLE001 — l'erreur est affichée et journalisée
                signaler_erreur()
                return None, str(e) or type(e).__name__

        def fini(res):
            figer(False)
            self._changer_bouton_tout()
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

    def _changer_bouton_tout(self):
        a = self._addon()
        self.btn_analyse.set_sensitive(bool(a and a.origine))
        self.btn_tout.set_sensitive(any(x.origine for x in self.addons))

    # ── réglages mémorisés par dossier mis à jour ─────────────────────────────────────────────────────────────────────────
    def _conserves(self, cible) -> list:
        return list(((self.app.config or {}).get(_CLE_CONSERVES) or {}).get(str(cible), ()))

    def _retenir_choix(self, mise):
        """Mémorise le choix (comme la mise à jour de Serena) : les éléments omis ne sont plus jamais pris en compte, ceux ni supprimés ni omis sont gardés."""
        plan, cible = mise.plan, mise.addon.dossier
        if not plan.entrees:
            return
        if plan.a_omettre:
            sauver_omis(self.app.config, cible, plan.omis | plan.a_omettre)
        tout = dict(self.app.config.get(_CLE_CONSERVES) or {})
        tout[str(cible)] = sorted(set(self._conserves(cible)) | {e.cle for e in plan.entrees if e.cle not in plan.a_supprimer and e.cle not in plan.a_omettre})
        try:
            self.app.config[_CLE_CONSERVES] = tout
            db = self.app.config.get("db_path")
            save_config({_CLE_CONSERVES: tout, **({"db_path": db} if db else {})})
        except Exception:
            signaler_erreur()

    def _apres(self, addon):
        """Prise en compte à chaud : extension active rechargée ; un plugin est ré-importé à chaque ouverture (plugin_loader) : on rafraîchit seulement la barre."""
        try:
            if addon.kind == au.EXTENSION:
                ext = self.app.extensions.exts.get(addon.ident)
                if ext is not None and ext.state == "active" and (self.app.config or {}).get("extensions_enabled", True) is not False:
                    self.app.extensions.load(addon.ident)
            else:
                self.app.control_panel._refresh_plugins()
        except Exception:
            signaler_erreur()

    # ── un élément : analyser puis appliquer ─────────────────────────────────────────────────────────────────────────────
    def _analyser(self, *_):
        a = self._addon()
        if not a or not a.origine:
            return
        self._perimer()
        omis = maj_choix.omis_de(self.app.config, a.dossier)
        tor = self.chk_tor.get_active()
        ask = (self.app.config or {}).get("git_clone_ask_credentials", True)
        self._travail(t(_K + "analyzing"), lambda: au.analyser(a, self._conserves(a.dossier), omis, tor, ask), self._montrer)

    def _montrer(self, mise):
        self.mise, plan = mise, mise.plan
        lignes = [f"+ {r}" for r in plan.nouveaux] + [f"~ {r}" for r in plan.modifies] + [f"- {r}" for r in plan.supprimes]
        self.apercu.get_buffer().set_text("\n".join(lignes))
        self.orph.remplir(plan.entrees)
        if plan.entrees:
            self.etat.set_text(tf(_K + "summary_orph", len(plan.nouveaux), len(plan.modifies), len(plan.supprimes), plan.identiques, len(plan.entrees)))
        else:
            self.etat.set_text(t(_K + "up_to_date") if plan.vide else tf(_K + "summary", len(plan.nouveaux), len(plan.modifies), len(plan.supprimes), plan.identiques))
        self.btn_maj.set_sensitive(not plan.vide or bool(plan.entrees))

    def _appliquer(self, *_):
        mise = self.mise
        if mise is None:
            return
        mise.plan.a_supprimer, mise.plan.a_omettre = self.orph.choix()   # cases cochées ; par défaut aucune : rien n'est touché sans choix
        suppr = mise.plan.a_supprimer_orphelins
        if not suppr:
            self._lancer(mise)
            return
        confirmer_suppression(self, tf(_K + "orph_confirm_title", len(suppr)), tf(_K + "orph_confirm_detail", maj.CORBEILLE),
                              t(_K + "orph_confirm_cancel"), t(_K + "orph_confirm_ok"),
                              lambda: self._lancer(mise) if self.mise is mise else None)

    def _lancer(self, mise):
        def fini(_):
            self._retenir_choix(mise)
            self.etat.set_text(tf(_K + "done", mise.addon.ident))
            self.mise = None
            self.orph.vider()
            self.apercu.get_buffer().set_text("")
            self._apres(mise.addon)

        self._travail(t(_K + "applying"), lambda: au.appliquer(mise), fini)

    # ── tout d'un coup ───────────────────────────────────────────────────────────────────────────────────────────────────
    def _tout(self, *_):
        self._perimer()
        addons = [a for a in self.addons if a.origine]
        tor = self.chk_tor.get_active()
        ask = (self.app.config or {}).get("git_clone_ask_credentials", True)
        cfg = self.app.config

        def travail():
            faits, a_trier, a_jour, erreurs = [], [], [], []
            for a in addons:
                try:
                    mise = au.analyser(a, self._conserves(a.dossier), maj_choix.omis_de(cfg, a.dossier), tor, ask)
                except Exception as e:   # noqa: BLE001 — un élément en échec n'arrête pas les autres
                    signaler_erreur()
                    erreurs.append(f"{a.ident} : {e}")
                    continue
                if mise.plan.entrees:      # des éléments à trier : jamais appliqué seul, l'utilisateur choisit d'abord
                    a_trier.append(a.ident)
                    mise.nettoyer()
                elif mise.plan.vide:
                    a_jour.append(a.ident)
                    mise.nettoyer()
                else:
                    try:
                        au.appliquer(mise)
                        faits.append(a)
                    except Exception as e:   # noqa: BLE001
                        signaler_erreur()
                        erreurs.append(f"{a.ident} : {e}")
            return faits, a_trier, a_jour, erreurs

        def suite(res):
            faits, a_trier, a_jour, erreurs = res
            for a in faits:
                self._apres(a)
            lignes = [tf(_K + "all_done", len(faits), ", ".join(a.ident for a in faits) or "—"), tf(_K + "all_uptodate", len(a_jour))]
            if a_trier:
                lignes.append(tf(_K + "all_sort", ", ".join(a_trier)))
            lignes += [tf(_K + "error", e) for e in erreurs]
            self.etat.set_text("\n".join(lignes))

        self._travail(t(_K + "analyzing"), travail, suite)

    def _fermer(self, *_):
        if self._occupe:
            return True   # pas de fermeture pendant une écriture
        self._perimer()
        return False


def open_dialog(app) -> None:
    AddonUpdateDialog(app).present()
