"""serena_hub_dialog — « Serena Hub » : les dépôts publics de la source choisie (GitHub, GitLab, Gitea, Git simple ; gykhamine par défaut) en cartes (5 par page), puis le README du dépôt choisi (logique : serena_hub.py).

Page 1 : cartes colorées selon le type (hub.json du dossier deploy/ du dépôt) avec image, version, développeur, description. Page 2 : le README rendu
par le moteur Markdown de l'app (markdown_preview). « Installer » choisit l'installateur existant d'après le type : serena -> mise à jour de Serena
(SerenaUpdateDialog pré-rempli : on compare avant d'appliquer), plugin -> plugin_install, extension -> extension_install, blackops -> son dossier,
sinon -> import comme projet. Déjà installé ? Reconnu par le CACHE (hub_installes.py), puis par les noms (source mémorisée exacte, manage.py, dossier non vide), puis — au clic sur
« Installer » seulement — par la ressemblance du contenu avec confirmation (oui/non mémorisés). Le même bouton devient « Vérifier la mise à jour » (comparaison par serena_update.analyser, comme partout : rien n'est
écrit) puis « Mettre à jour » s'il y a des différences ; nouveaux et modifiés sont copiés, rien n'est supprimé.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk, Pango

from .. import github_source, hub_cache as cache, hub_installes as hi, serena_hub as hub, serena_update as maj
from ..async_utils import run_async
from ..config import enable_window_controls, get_projects_root, set_margins, work_subdir
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from .markdown_preview import MarkdownPreviewView

K = "widgets/serena_hub_dialog.py:"


class SerenaHubDialog(Gtk.Window):
    def __init__(self, app):
        super().__init__()
        self.app, self.noms, self.page, self.affichees, self.courant, self._jeton, self._vu = app, [], 0, [], None, 0, 0
        self.set_default_size(820, 640)
        if app.win:
            self.set_transient_for(app.win)
        enable_window_controls(self, t(K + "titre_hub"))
        self.fichier_sources = work_subdir("conf") / "hub_sources.json"
        self.sources, self.choisie = hub.sources_charger(self.fichier_sources)
        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        set_margins(root, 12)
        haut = Gtk.Box(spacing=8)
        haut.append(Gtk.Label(label=t(K + "titre_hub"), xalign=0, hexpand=True, css_classes=["title-3"]))
        self.tor = Gtk.CheckButton(label=t(K + "tor"))
        btn_actu = Gtk.Button(label=t(K + "actualiser"))
        haut.append(self.tor); haut.append(btn_actu)
        self.etat = Gtk.Label(xalign=0, wrap=True, selectable=True)
        self.stack = Gtk.Stack(vexpand=True)
        self.stack.add_named(self._page_cartes(), "cartes")
        self.stack.add_named(self._page_depot(), "depot")
        for w in (haut, *self._barre_sources(), self.stack, self.etat):
            root.append(w)
        self.set_child(root)
        btn_actu.connect("clicked", lambda *_: (hub.oublier_clones(), self._charger(True)))
        self._charger()
        veille = GLib.timeout_add_seconds(5, self._veiller)
        self.connect("close-request", lambda *_: GLib.source_remove(veille) and False)

    # ── source : fournisseur et compte ──────────────────────────────────────────────────────────────────────────
    @property
    def source(self):
        return self.sources[self.choisie]

    def _barre_sources(self):
        barre = Gtk.Box(spacing=8)
        barre.append(Gtk.Label(label=t(K + "source")))
        self.liste_sources = Gtk.DropDown(model=Gtk.StringList.new([s.libelle() for s in self.sources]), hexpand=True)
        self.liste_sources.set_selected(self.choisie)
        ajouter = Gtk.ToggleButton(label=t(K + "ajouter_source"))
        self.btn_retirer = Gtk.Button(label=t(K + "retirer_source"), sensitive=self.choisie > 0)
        for w in (self.liste_sources, ajouter, self.btn_retirer):
            barre.append(w)

        saisie = Gtk.Box(spacing=8)
        genre = Gtk.DropDown.new_from_strings(["GitHub", "GitLab", "Gitea / Forgejo", t(K + "git_simple")])
        hote = Gtk.Entry(text=hub.HOTES["github"], placeholder_text=t(K + "serveur"))
        compte = Gtk.Entry(placeholder_text=t(K + "compte"), hexpand=True)
        ouvrir = Gtk.Button(label=t(K + "ouvrir"), css_classes=["suggested-action"])
        for w in (genre, hote, compte, ouvrir):
            saisie.append(w)
        volet = Gtk.Revealer(child=saisie)
        ajouter.connect("toggled", lambda b: volet.set_reveal_child(b.get_active()))

        def changer_genre(*_):
            g = hub.GENRES[genre.get_selected()]
            hote.set_text(hub.HOTES[g]); hote.set_visible(g != "git")
            compte.set_placeholder_text(t(K + ("adresses" if g == "git" else "compte")))
        genre.connect("notify::selected", changer_genre)

        def valider(*_):
            try:
                s = hub.source(hub.GENRES[genre.get_selected()], hote.get_text(), compte.get_text())
            except ValueError as e:
                return self.etat.set_text(str(e))
            if s not in self.sources:
                self.sources.append(s)
                self.liste_sources.get_model().append(s.libelle())
            ajouter.set_active(False)
            self.liste_sources.set_selected(self.sources.index(s))
        ouvrir.connect("clicked", valider)
        compte.connect("activate", valider)

        def choisir(*_):
            i = self.liste_sources.get_selected()
            if i >= len(self.sources):
                return
            self.choisie = i
            self.btn_retirer.set_sensitive(i > 0)
            hub.sources_enregistrer(self.fichier_sources, self.sources, i)
            self.stack.set_visible_child_name("cartes")
            self._charger()
        self.liste_sources.connect("notify::selected", choisir)

        def retirer(*_):
            i = self.choisie
            if i > 0:
                del self.sources[i]
                self.liste_sources.set_selected(0)
                self.liste_sources.get_model().remove(i)
                hub.sources_enregistrer(self.fichier_sources, self.sources, 0)
        self.btn_retirer.connect("clicked", retirer)
        return barre, volet

    # ── page 1 : cartes, 5 par page ─────────────────────────────────────────────────────────────────────────────
    def _page_cartes(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.cartes = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        nav = Gtk.Box(spacing=8, halign=Gtk.Align.CENTER)
        self.btn_prec = Gtk.Button(label=t(K + "precedente"))
        self.btn_suiv = Gtk.Button(label=t(K + "suivante"))
        self.lbl_page = Gtk.Label()
        for w in (self.btn_prec, self.lbl_page, self.btn_suiv):
            nav.append(w)
        self.btn_prec.connect("clicked", lambda *_: self._aller(self.page - 1))
        self.btn_suiv.connect("clicked", lambda *_: self._aller(self.page + 1))
        page.append(Gtk.ScrolledWindow(child=self.cartes, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        page.append(nav)
        return page

    def _charger(self, force=False):
        tor, jeton, src, page = self.tor.get_active(), self._nouveau_jeton(), self.source, self.page if force else 0
        if not force:
            self.noms = []
            self._afficher([])
            self.btn_prec.set_sensitive(False); self.btn_suiv.set_sensitive(False)
        self.etat.set_text(t(K + "chargement"))

        def fini(n):
            if jeton == self._jeton:
                self.noms = n
                self._aller(page, force)
        run_async(lambda: cache.depots(tor, src, force), fini, self._erreur)

    def _lot(self):
        return self.noms[self.page * hub.PAR_PAGE:(self.page + 1) * hub.PAR_PAGE]

    def _aller(self, page, force=False):
        self.page = max(0, min(page, (len(self.noms) - 1) // hub.PAR_PAGE))
        lot = self._lot()
        self.lbl_page.set_text(tf(K + "page", self.page + 1, max(1, -(-len(self.noms) // hub.PAR_PAGE))))
        self.btn_prec.set_sensitive(self.page > 0)
        self.btn_suiv.set_sensitive((self.page + 1) * hub.PAR_PAGE < len(self.noms))
        tor, jeton, src = self.tor.get_active(), self._nouveau_jeton(), self.source
        self._vu = cache.version(src)
        connues = [cache.fiche_en_cache(src, n) for n in lot]
        if not force and all(connues):
            return self._afficher(connues)   # tout est en cache : affichage immédiat
        self.etat.set_text(t(K + "chargement"))
        run_async(lambda: cache.fiches(lot, tor, src, force), lambda f: jeton == self._jeton and self._afficher(f), self._erreur)

    def _veiller(self):
        """Redessine la page seulement si la vérification en arrière-plan a changé ce qui est à l'écran."""
        src = self.source
        if self.stack.get_visible_child_name() == "cartes" and self.noms and cache.version(src) != self._vu:
            self._vu = cache.version(src)
            noms = cache.depots(self.tor.get_active(), src)
            lot = noms[self.page * hub.PAR_PAGE:(self.page + 1) * hub.PAR_PAGE]
            if noms != self.noms or [cache.fiche_en_cache(src, n) for n in lot] != self.affichees:
                self.noms = noms
                self._aller(self.page)
        return True

    def _afficher(self, fiches):
        self.affichees = fiches
        while (c := self.cartes.get_first_child()):
            self.cartes.remove(c)
        for f in fiches:
            self.cartes.append(self._carte(f))
        self.etat.set_text(tf(K + "nb_depots", len(self.noms)))

    @staticmethod
    def _poser(img, octets):
        """Met l'image (octets) dans le Gtk.Picture ; une image illisible laisse simplement l'emplacement vide."""
        try:
            octets and img.set_paintable(Gdk.Texture.new_from_bytes(GLib.Bytes.new(octets)))
        except GLib.Error:
            pass

    def _carte(self, f):
        carte = Gtk.Box(spacing=12, css_classes=["card", "hub-type-" + f["type"]])
        set_margins(carte, 10)
        img = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN, width_request=110, height_request=110)
        self._poser(img, f["logo"])
        carte.append(img)
        corps = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3, hexpand=True)
        corps.append(Gtk.Label(label=f["nom"], xalign=0, css_classes=["heading"]))
        meta = " · ".join(x for x in (f["type"], f.get("etat", ""), f["version"], f["date"], " ".join(x for x in (f["developpeur"], f["compte"]) if x)) if x)
        corps.append(Gtk.Label(label=meta, xalign=0, css_classes=["dim-label"], ellipsize=Pango.EllipsizeMode.END))
        if f["description"]:
            corps.append(Gtk.Label(label=f["description"], xalign=0, wrap=True, lines=3, ellipsize=Pango.EllipsizeMode.END))
        carte.append(corps)
        boutons = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6, valign=Gtk.Align.CENTER)
        voir = Gtk.Button(label=t(K + "explorer")); voir.connect("clicked", lambda *_: self._entrer(f))
        statut = Gtk.Label(css_classes=["dim-label"], wrap=True, max_width_chars=22)
        action = Gtk.Button(css_classes=["suggested-action"])
        self._cabler(f, statut, action)
        boutons.append(voir); boutons.append(statut); boutons.append(action)
        carte.append(boutons)
        return carte

    # ── page 2 : le README du dépôt ─────────────────────────────────────────────────────────────────────────────
    def _page_depot(self):
        page = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        barre = Gtk.Box(spacing=8)
        retour = Gtk.Button(label=t(K + "retour"))
        self.lbl_depot = Gtk.Label(xalign=0, hexpand=True, css_classes=["heading"])
        self.statut_depot = Gtk.Label(css_classes=["dim-label"])
        self.btn_inst = Gtk.Button(css_classes=["suggested-action"])
        for w in (retour, self.lbl_depot, self.statut_depot, self.btn_inst):
            barre.append(w)
        self.galerie = Gtk.Box(spacing=8)   # captures d'écran, défilement horizontal comme sur le Play Store
        self.vitrine = Gtk.ScrolledWindow(child=self.galerie, vscrollbar_policy=Gtk.PolicyType.NEVER, min_content_height=250, visible=False)
        self.md = MarkdownPreviewView(); self.md.set_vexpand(True)
        page.append(barre); page.append(self.vitrine); page.append(self.md)
        retour.connect("clicked", lambda *_: (self._nouveau_jeton(), self.stack.set_visible_child_name("cartes"), self.etat.set_text("")))
        return page

    def _entrer(self, f):
        self.courant = f
        self.lbl_depot.set_text(f"{f['nom']} — {f['depot']}")
        self.md.set_markdown("")
        self._cabler(f, self.statut_depot, self.btn_inst)
        self.vitrine.set_visible(False)
        while (c := self.galerie.get_first_child()):
            self.galerie.remove(c)
        self.stack.set_visible_child_name("depot")
        self.etat.set_text(t(K + "chargement"))
        tor, jeton = self.tor.get_active(), self._nouveau_jeton()

        def fini(txt):
            if jeton == self._jeton:
                self.md.set_markdown(txt or t(K + "sans_readme"), hub.base_brute(f["depot"], f["source"])); self.etat.set_text("")
        run_async(lambda: cache.readme(f["depot"], tor, f["source"]), fini, self._erreur)

        def montrer(images):
            if jeton != self._jeton or not images:
                return
            for octets in images:
                img = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN, height_request=230, width_request=130)
                self._poser(img, octets)
                self.galerie.append(img)
            self.vitrine.set_visible(True)
        if f["captures"]:
            run_async(lambda: cache.captures(f["depot"], f["captures"], tor, f["source"]), montrer, self._erreur)

    # ── bouton unique : Installer -> (installé) Vérifier la mise à jour -> (différences) Mettre à jour ───────────────
    def _cabler(self, f, statut, action):
        if getattr(action, "_h", None):
            action.disconnect(action._h)
        etat = {"mode": "", "mise": None}

        def regler(mode, texte="", detail=None):
            etat["mode"] = mode
            action.set_label(t(K + mode)); action.set_sensitive(True)
            statut.set_text(texte); statut.set_tooltip_text(detail)
        reprise = lambda: action.set_sensitive(True)

        def clic(*_):
            action.set_sensitive(False)
            if etat["mode"] != "verifier" and not f["source"].officielle:   # code d'un tiers : accord explicite avant d'installer ou de mettre à jour
                return self._confirmer_tiers(f, executer, reprise)
            executer()

        def executer():
            if etat["mode"] == "installer":
                fait = lambda: (self._memoriser(f), regler("verifier", t(K + "installe")))
                self._ressemblance(f, lambda: self._installer(f, fait, reprise), lambda: regler("verifier", t(K + "installe")), reprise)
            elif etat["mode"] == "verifier":
                self._verifier(f, etat, regler)
            else:
                self._appliquer(f, etat, regler)
        action._h = action.connect("clicked", clic)
        regler("verifier", t(K + "installe")) if self._local(f) is not None else regler("installer")

    def _local(self, f):
        """Ce qui est déjà installé pour ce dépôt (Addon, dossier) ou None. Rapide : aucun réseau. Ordre : cache, puis noms (voir hub_installes.py)."""
        d, ty, cfg = f["depot"], f["type"], self.app.config or {}
        if ty == "serena":
            return maj.INSTALL_DIR
        src = f["source"]
        m = hi.memorise(hub.cle(d, src), hi.chemin_cache())
        if ty in ("plugin", "extension"):
            from . import addon_update
            from .plugin_loader import get_plugins_dir
            adr = hub.adresse(d, src)
            return next((a for a in addon_update.lister(get_plugins_dir(cfg), self.app.extensions.root()) if a.kind == ty and (
                (a.origine and a.origine.get("genre") == "git" and hi.meme_depot(a.origine.get("valeur", ""), adr))
                or (m and a.dossier.resolve() == m.resolve()))), None)
        if m:
            return m
        if ty == "blackops":
            from .. import blackops
            c = blackops.dossier(cfg)
            return c if blackops.trouver_manage(c) else None
        return hi.projet_par_nom(get_projects_root(cfg.get("work_dir")), d) if src.officielle else None   # un simple nom ne prouve rien chez un tiers

    def _candidats(self, f):
        """Dossiers déjà présents qui pourraient être ce dépôt installé sous un autre nom."""
        ty, cfg = f["type"], self.app.config or {}
        if ty in ("plugin", "extension"):
            from . import addon_update
            from .plugin_loader import get_plugins_dir
            return [a.dossier for a in addon_update.lister(get_plugins_dir(cfg), self.app.extensions.root()) if a.kind == ty]
        if ty == "blackops":
            from .. import blackops
            c = blackops.dossier(cfg)
            return [c] if c.is_dir() else []
        return hi.sous_dossiers(get_projects_root(cfg.get("work_dir")))

    def _memoriser(self, f):
        """Après une installation par le hub : le dossier est mis en cache (les plugins et extensions ont déjà leur source mémorisée)."""
        ty, cfg = f["type"], self.app.config or {}
        if ty != "blackops":   # projets : mémorisés par _importer_projet (lui seul sait dans quel dossier) ; plugins, extensions : source notée
            return
        from .. import blackops
        p = blackops.dossier(cfg)
        if p.is_dir():
            hi.associer(hub.cle(f["depot"], f["source"]), ty, p, hi.chemin_cache())

    def _dossier_projet(self, f):
        """<projets>/<dépôt> ; chez un tiers, si ce nom est pris : <dépôt>-<compte>."""
        base = Path(get_projects_root(self.app.config.get("work_dir")))
        dest = base / f["depot"]
        src = f["source"]
        if not src.officielle:
            memo = hi.memorise(hub.cle(f["depot"], src), hi.chemin_cache())
            if memo:
                return memo
            if dest.is_dir() and any(dest.iterdir()):
                suffixe = "git" if src.genre == "git" else src.compte.replace("/", "-")
                dest = base / f"{f['depot']}-{suffixe}"
        return dest

    def _confirmer_tiers(self, f, oui, non):
        dlg = Adw.MessageDialog(transient_for=self, heading=t(K + "tiers_titre"), body=tf(K + "tiers_corps", hub.adresse(f["depot"], f["source"])))
        dlg.add_response("non", t(K + "meme_annuler")); dlg.add_response("oui", t(K + "tiers_oui"))
        dlg.set_default_response("non"); dlg.set_close_response("non")
        dlg.connect("response", lambda d, r: (d.close(), oui() if r == "oui" else non()))
        dlg.present()

    # ── « Installer » : d'abord, un dossier existant ressemble-t-il à ce dépôt ? ─────────────────────────────────────
    def _ressemblance(self, f, lancer, deja, reprise):
        """lancer() : installer vraiment ; deja() : c'est déjà installé (bouton -> Vérifier) ; reprise() : abandon."""
        if f["type"] == "serena":
            return lancer()
        cache, tor = hi.chemin_cache(), self.tor.get_active()
        k = hub.cle(f["depot"], f["source"])
        cands, ecarte = self._candidats(f), hi.refuses(k, cache)
        if not any(str(Path(c).resolve()) not in ecarte for c in cands):
            return lancer()
        self.etat.set_text(t(K + "ressemblance"))

        def fini(r):
            self.etat.set_text("")
            if r is None:
                return lancer()
            self._demander(f, r[0], r[1], cache, lancer, deja, reprise)
        run_async(lambda: hi.plus_ressemblant(hi.empreintes_depot(f["depot"], tor, f["source"]), cands, ecarte), fini,
                  lambda e: (self._erreur(e), reprise()))

    def _demander(self, f, dossier, n, cache, lancer, deja, reprise):
        dlg = Adw.MessageDialog(transient_for=self, heading=t(K + "meme_titre"), body=tf(K + "meme_corps", str(dossier), n))
        dlg.add_response("annuler", t(K + "meme_annuler")); dlg.add_response("non", t(K + "meme_non")); dlg.add_response("oui", t(K + "meme_oui"))
        dlg.set_response_appearance("oui", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_default_response("oui"); dlg.set_close_response("annuler")

        def rep(d, r):
            d.close()
            if r == "oui":
                hi.associer(hub.cle(f["depot"], f["source"]), f["type"], dossier, cache)
                if f["type"] in ("plugin", "extension"):   # sans source mémorisée, pas de comparaison possible : on la note
                    from . import addon_update
                    addon_update.lire_origine(dossier) or addon_update.ecrire_origine(dossier, "git", hub.adresse(f["depot"], f["source"]))
                deja()
            elif r == "non":
                hi.refuser(hub.cle(f["depot"], f["source"]), dossier, cache)
                lancer()
            else:
                reprise()
        dlg.connect("response", rep)
        dlg.present()

    def _plan(self, f, loc, tor, ask):
        """Compare le dépôt à l'installé, sans rien écrire. Renvoie un objet {plan, cible, nettoyer()}."""
        if f["type"] in ("plugin", "extension"):
            from . import addon_update
            m = addon_update.analyser(loc, via_tor=tor, ask_credentials=ask)
            m.plan.supprimes.clear()   # le hub ne supprime rien : .gyboard_delete.txt du dépôt n'est pas appliqué ici
            return SimpleNamespace(plan=m.plan, cible=loc.dossier, nettoyer=m.nettoyer, addon=m)
        tmp = Path(tempfile.mkdtemp(prefix=".__hub_maj_"))
        try:
            got = github_source.fetch(hub.adresse(f["depot"], f["source"]), tmp, via_tor=tor, ask_credentials=ask)
            plan = maj.analyser("dossier", str(got.path), "", loc, projet=f["type"] != "serena")
            if f["type"] != "serena":
                plan.supprimes.clear()   # le hub ne supprime rien (Serena : sa fenêtre trie et confirme les suppressions)
        except BaseException:
            shutil.rmtree(tmp, ignore_errors=True)
            raise
        return SimpleNamespace(plan=plan, cible=loc, nettoyer=lambda: (plan.nettoyer(), shutil.rmtree(tmp, ignore_errors=True)), addon=None)

    def _verifier(self, f, etat, regler):
        loc, tor = self._local(f), self.tor.get_active()
        if loc is None:
            return regler("installer")
        self.etat.set_text(t(K + "analyse"))

        def fini(mise):
            etat["mise"] and etat["mise"].nettoyer()
            p = mise.plan
            self.etat.set_text("")
            if p.vide:
                mise.nettoyer(); etat["mise"] = None
                return regler("verifier", t(K + "a_jour"))
            etat["mise"] = mise
            regler("appliquer", tf(K + "maj_dispo", len(p.nouveaux), len(p.modifies)), "\n".join(sorted([*p.nouveaux, *p.modifies, *p.supprimes])))
        run_async(lambda: self._plan(f, loc, tor, (self.app.config or {}).get("git_clone_ask_credentials", True)), fini,
                  lambda e: (self._erreur(e), regler("verifier", t(K + "installe"))))

    def _appliquer(self, f, etat, regler):
        mise, loc = etat["mise"], self._local(f)
        etat["mise"] = None
        if f["type"] == "serena":   # la mise à jour de Serena garde sa fenêtre (tri des éléments absents, redémarrage, partition en lecture seule)
            mise.nettoyer(); regler("verifier", t(K + "installe"))
            return self._maj_serena(f["depot"])

        def travail():
            if mise.addon:
                from . import addon_update
                addon_update.appliquer(mise.addon)   # nettoie la source temporaire
            else:
                try:
                    maj.appliquer(mise.plan, mise.cible)
                finally:
                    mise.nettoyer()

        def fini(_):
            self._apres_maj(f, loc)
            self.etat.set_text(t(K + "maj_ok"))
            regler("verifier", t(K + "a_jour"))
        run_async(travail, fini, lambda e: (self._erreur(e), regler("verifier", t(K + "installe"))))

    def _apres_maj(self, f, loc):
        if f["type"] == "blackops":
            from .. import blackops
            blackops.en_marche() and blackops.redemarrer(self.app.config)   # le serveur relit le code mis à jour
        root, dossier = getattr(self.app, "project_root", None), getattr(loc, "dossier", loc)
        if root and Path(root).resolve() == Path(dossier).resolve():   # le projet ouvert reflète les fichiers mis à jour
            self.app.file_panel.load_project(root, self.app.config)

    # ── « Installer » : l'installateur existant qui correspond au type (ok() / ko() : bouton remis en état) ────────
    def _installer(self, f, ok, ko):
        d = f["depot"]
        adr, tor, ask = hub.adresse(d, f["source"]), self.tor.get_active(), (self.app.config or {}).get("git_clone_ask_credentials", True)
        erreur = lambda e: (self._erreur(e), ko())
        if f["type"] == "serena":
            ko()
            return self._maj_serena(d)
        self.etat.set_text(t(K + "installation"))
        if f["type"] == "plugin":
            from .plugin_install import install_from_github
            from .plugin_loader import get_plugins_dir
            dossier = get_plugins_dir(self.app.config)

            def fini(n):
                self.etat.set_text(tf(K + "ok_plugin", ", ".join(n)) if n else t(K + "rien_plugin"))
                ok() if n else ko()
            return run_async(lambda: install_from_github(dossier, adr, via_tor=tor, ask_credentials=ask), fini, erreur)
        if f["type"] == "extension":
            from . import extension_install
            racine = self.app.extensions.root()

            def fini(r):
                self.etat.set_text(tf(K + "ok_extension", ", ".join(r[0])) if r[0] else t(K + "rien_extension"))
                ok() if r[0] else ko()
            return run_async(lambda: extension_install.install_from_github(racine, adr, via_tor=tor, ask_credentials=ask), fini, erreur)
        if f["type"] == "blackops":
            return self._installer_blackops(adr, tor, ask, ok, erreur)
        self._importer_projet(f, adr, tor, ask, ok, ko, erreur)   # gtk, django, api, projet : un dossier de projet ouvert dans l'éditeur

    def _installer_blackops(self, adr, tor, ask, ok, erreur):
        """Projet Django Black Ops : installé dans SON dossier (réglage « Black Ops > Configurer », défaut <dossier de travail>/blackops).
        Un dossier déjà occupé n'est jamais écrasé ici : une installation existante se met à jour par « Vérifier la mise à jour »."""
        from .. import blackops
        cible = blackops.dossier(self.app.config)

        def travail():
            if cible.is_dir() and any(cible.iterdir()):
                raise RuntimeError(tf(K + "blackops_occupe", str(cible)))
            got = github_source.fetch(adr, cible.parent, via_tor=tor, ask_credentials=ask)
            try:
                cible.mkdir(parents=True, exist_ok=True)
                for e in got.path.iterdir():
                    shutil.move(str(e), str(cible / e.name))
            finally:
                got.cleanup()
            return cible
        from .. import etat_session
        run_async(travail, lambda c: (etat_session.noter_travail("installation", c), self.etat.set_text(tf(K + "ok_blackops", str(c))), ok()), erreur)

    def _importer_projet(self, f, adr, tor, ask, ok, ko, erreur):
        parent = get_projects_root(self.app.config.get("work_dir"))

        def travail():
            got = github_source.fetch(adr, parent, via_tor=tor, ask_credentials=ask)
            try:
                dest = self._dossier_projet(f)
                if dest.is_dir() and not any(dest.iterdir()):
                    dest.rmdir()   # un dossier vide n'est pas une installation (hub_installes.projet_par_nom) : on installe dedans
                if dest.exists():
                    raise RuntimeError(tf(K + "projet_existe", str(dest)))
                shutil.move(str(got.path), str(dest))
                return dest
            finally:
                got.cleanup()

        def fini(dest):
            if self.app._load_project(dest):
                hi.associer(hub.cle(f["depot"], f["source"]), f["type"], dest, hi.chemin_cache())
                self.app.file_panel.stack.set_visible_child_name("files")
                self.etat.set_text(tf(K + "ok_projet", str(dest)))
                from .. import etat_session
                etat_session.noter_travail("installation", dest)
                ok()
            else:
                shutil.rmtree(dest, ignore_errors=True); ko()
        run_async(travail, fini, erreur)

    def _maj_serena(self, d):
        """Mise à jour de Serena avec ce dépôt comme source Git : on analyse (comparaison des fichiers) avant d'appliquer."""
        from .serena_update_dialog import SerenaUpdateDialog
        dlg = SerenaUpdateDialog(self.app)
        dlg.avance.set_expanded(True)
        dlg.genre.set_selected(2)   # « git » (_GENRES de serena_update_dialog.py)
        dlg.valeur.set_text(f"https://github.com/{hub.adresse(d)}")
        dlg.present()

    # ── commun ──────────────────────────────────────────────────────────────────────────────────────────────
    def _nouveau_jeton(self) -> int:
        self._jeton += 1   # un résultat arrivé après un changement de page est ignoré
        return self._jeton

    def _erreur(self, exc):
        signaler_erreur()
        self.etat.set_text(f"❌ {exc}")


def open_dialog(app) -> None:
    SerenaHubDialog(app).present()
