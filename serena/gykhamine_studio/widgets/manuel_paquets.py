"""Onglet « Paquets système » du manuel système — les paquets RPM installés (dnf / rpm), en lecture seule.

Ajouté à côté de l'onglet « Manuel » (widgets/manuel_systeme.py), sans rien remplacer. Les commandes vivent dans rpm_systeme.py (module pur) :
  • liste des paquets installés : `dnf list --installed` (repli `rpm -qa`) — lue seulement quand on clique sur le bouton de lecture ;
  • choisir un paquet affiche : ses explications (`rpm -qi`), sa documentation (`rpm -qd`) et la liste de ses fichiers installés
    (`rpm -q --qf`) avec droits, propriétaire, groupe, taille, date, type, indicateurs, cible de lien et chemin.
Les explications (rpm -qi) ont leur bouton « Traduire par IA » (même moteur, même langue cible que l'onglet « Manuel »).
Les listes sont affichées par pages (un paquet peut contenir des milliers de fichiers) ; chaque lecture se fait hors du thread GTK.
Tout texte passe par le catalogue de langue (widgets/manuel_paquets.py:*, rpm_systeme.py:err:*)."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, Pango

from .. import rpm_systeme as rpm
from ..async_utils import run_async
from ..config import set_margins
from ..i18n import t, tf, current_language
from ..ui_icons import icon_button

PAGE_PAQUETS = 200      # paquets affichés d'un coup dans la liste
PAGE_FICHIERS = 200     # fichiers affichés d'un coup (un seul libellé par page : léger même pour des milliers de lignes)
_K = "widgets/manuel_paquets.py:"


class PaquetsSystemePage(Gtk.Box):
    def __init__(self, ai_engine=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self._ai, self._cache, self._info_brut = ai_engine, {}, ""
        set_margins(self, 8)
        self._gen, self._gen_pkg = 0, 0                     # lectures obsolètes (liste / paquet) ignorées à leur retour
        self._paquets, self._rows, self._reste_liste = [], {}, []
        self._fichiers, self._lignes_fichiers = [], []

        # ── en-tête : recherche + bouton de lecture ──
        self._recherche = Gtk.SearchEntry(hexpand=True, placeholder_text=t(_K + "search_ph"))
        self._recherche.connect("search-changed", lambda *_: self._remplir())
        self._btn_lire = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=t(_K + "read_tip"), css_classes=["suggested-action"])
        self._btn_lire.connect("clicked", self._lister)
        tete = Gtk.Box(spacing=6)
        tete.append(self._recherche)
        tete.append(self._btn_lire)
        self._etat = Gtk.Label(label=t(_K + "hint"), xalign=0, wrap=True, css_classes=["dim-label"])

        # ── liste des paquets (gauche) ──
        self._liste = Gtk.ListBox(selection_mode=Gtk.SelectionMode.SINGLE, css_classes=["navigation-sidebar"])
        self._liste.connect("row-selected", self._choisi)
        self._btn_plus_liste = Gtk.Button(label="", css_classes=["flat"], visible=False)
        self._btn_plus_liste.connect("clicked", lambda *_: self._page_liste())
        gauche = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        gauche.append(Gtk.ScrolledWindow(child=self._liste, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
        gauche.append(self._btn_plus_liste)

        # ── détail du paquet (droite) ──
        self._titre = Gtk.Label(xalign=0, wrap=True, selectable=True, css_classes=["title-3"])
        self._txt_info = self._texte()
        self._txt_docs = self._texte(mono=True)
        from . import manuel_systeme as ms      # import tardif : manuel_systeme importe déjà cette page
        self._langue = Gtk.Entry(hexpand=True, placeholder_text=t("widgets/manuel_systeme.py:lang_ph"),
                                 text=ms._derniere_langue or ms._NOMS.get(current_language(), current_language()))
        self._btn_trad = icon_button("translate_ai", css_classes=["flat"])
        self._btn_trad.connect("clicked", self._traduire_info)
        self._ligne_trad = Gtk.Box(spacing=6, visible=False)
        for w in (Gtk.Label(label=t("widgets/manuel_systeme.py:lang")), self._langue, self._btn_trad):
            self._ligne_trad.append(w)
        self._trad_info = Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, visible=False, css_classes=["accent"])
        self._resume_fichiers = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
        self._legende = Gtk.Label(label=t(_K + "legend"), xalign=0, wrap=True, css_classes=["dim-label"], visible=False)
        self._filtre = Gtk.SearchEntry(placeholder_text=t(_K + "files_filter_ph"), visible=False)
        self._filtre.connect("search-changed", lambda *_: self._afficher_fichiers())
        self._entete = Gtk.Label(xalign=0, selectable=True, css_classes=["monospace", "heading"], visible=False)
        self._zone_fichiers = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self._btn_plus_fichiers = Gtk.Button(label="", css_classes=["flat"], visible=False)
        self._btn_plus_fichiers.connect("clicked", lambda *_: self._page_fichiers())
        self._detail = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(self._detail, 8)
        for w in (self._titre, self._section("sec_info"), self._txt_info, self._ligne_trad, self._trad_info, self._section("sec_docs"), self._txt_docs,
                  self._section("sec_files"), self._resume_fichiers, self._legende, self._filtre, self._entete,
                  self._zone_fichiers, self._btn_plus_fichiers):
            self._detail.append(w)
        droite = Gtk.ScrolledWindow(child=self._detail, hexpand=True, vexpand=True)

        corps = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, vexpand=True)
        corps.set_start_child(gauche)
        corps.set_end_child(droite)
        corps.set_position(300)
        corps.set_resize_start_child(False)
        corps.set_shrink_start_child(False)
        for w in (tete, self._etat, corps):
            self.append(w)

    # ── petits constructeurs ───────────────────────────────────────────────────────────────────────────────────

    def _section(self, cle):
        return Gtk.Label(label=t(_K + cle), xalign=0, css_classes=["heading"], margin_top=8)

    def _texte(self, mono=False):
        return Gtk.Label(xalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, css_classes=["monospace"] if mono else [])

    # ── liste des paquets : `dnf list --installed` ─────────────────────────────────────────────────────────────

    def _lister(self, *_):
        """Geste explicite : lit les paquets installés (dnf list, repli rpm -qa) hors du thread GTK."""
        self._gen += 1
        gen = self._gen
        self._btn_lire.set_sensitive(False)
        self._etat.set_label(t(_K + "loading_list"))
        run_async(rpm.lister_installes, lambda r: self._liste_prete(gen, r), lambda e: self._liste_erreur(gen, e))

    def _liste_prete(self, gen, paquets):
        if gen != self._gen:
            return
        self._btn_lire.set_sensitive(True)
        self._paquets = paquets
        self._remplir()

    def _liste_erreur(self, gen, exc):
        if gen != self._gen:
            return
        self._btn_lire.set_sensitive(True)
        self._etat.set_label(tf(_K + "err", rpm.libelle(exc, tf)))

    def _remplir(self):
        """(Re)construit la liste d'après la recherche (nom ou version contenant le texte)."""
        texte = self._recherche.get_text().strip().casefold()
        correspond = [p for p in self._paquets if texte in p["nevra"].casefold()]
        while (c := self._liste.get_first_child()):
            self._liste.remove(c)
        self._rows, self._reste_liste = {}, list(correspond)
        if not self._paquets:
            self._etat.set_label(t(_K + "hint"))
        else:
            self._etat.set_label(tf(_K + "count", len(correspond), len(self._paquets)) if correspond else t(_K + "none"))
        self._page_liste()

    def _page_liste(self):
        for p in self._reste_liste[:PAGE_PAQUETS]:
            boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
            set_margins(boite, 4)
            boite.append(Gtk.Label(label=p["nom"], xalign=0, ellipsize=Pango.EllipsizeMode.END))
            sous = f"{p['epoch'] + ':' if p['epoch'] else ''}{p['version']}-{p['release']}.{p['arch']}" if p["release"] else p["version"]
            boite.append(Gtk.Label(label=sous, xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=["dim-label", "caption"]))
            row = Gtk.ListBoxRow(child=boite)
            self._rows[row] = p
            self._liste.append(row)
        self._reste_liste = self._reste_liste[PAGE_PAQUETS:]
        self._btn_plus_liste.set_visible(bool(self._reste_liste))
        if self._reste_liste:
            self._btn_plus_liste.set_label(tf(_K + "more_pkg", len(self._reste_liste)))

    # ── un paquet : rpm -qi, rpm -qd, rpm -q --qf ──────────────────────────────────────────────────────────────

    def _choisi(self, _liste, row):
        p = self._rows.get(row) if row is not None else None
        if p is None:
            return
        self._gen_pkg += 1
        gen = self._gen_pkg
        self._vider_fichiers()
        self._info_brut = ""
        self._ligne_trad.set_visible(False)
        self._trad_info.set_visible(False)
        self._titre.set_label(p["nevra"])
        self._txt_info.set_label(t(_K + "loading"))
        self._txt_docs.set_label(t(_K + "loading"))
        self._resume_fichiers.set_label(t(_K + "loading"))

        def travail():
            r = {}
            for cle, lire in (("info", rpm.explications), ("docs", rpm.documents), ("fichiers", rpm.fichiers)):
                try:
                    r[cle] = lire(p)
                except Exception as exc:       # une lecture qui échoue n'empêche pas les deux autres
                    r[cle] = exc
            return r
        run_async(travail, lambda r: self._detail_pret(gen, r))

    def _detail_pret(self, gen, r):
        if gen != self._gen_pkg:
            return
        self._poser(self._txt_info, r["info"], t(_K + "no_info"), lambda v: v)
        if isinstance(r["info"], str) and r["info"].strip():
            self._info_brut = r["info"]
            self._ligne_trad.set_visible(True)
        self._poser(self._txt_docs, r["docs"], t(_K + "no_docs"), "\n".join)
        fich = r["fichiers"]
        if isinstance(fich, Exception):
            self._resume_fichiers.set_label(tf(_K + "err", rpm.libelle(fich, tf)))
        elif not fich:
            self._resume_fichiers.set_label(t(_K + "no_files"))
        else:
            self._fichiers = fich
            self._legende.set_visible(True)
            self._filtre.set_visible(True)
            self._afficher_fichiers()

    def _traduire_info(self, *_):
        """Traduit par IA les explications du paquet (rpm -qi) vers la langue indiquée ; même paquet, même langue : jamais redemandé."""
        from . import manuel_systeme as ms
        langue, corps, gen = self._langue.get_text().strip(), self._info_brut, self._gen_pkg
        if not self._ai:
            return self._etat.set_label(t("widgets/manuel_systeme.py:no_ai"))
        if not langue or not corps:
            return self._langue.grab_focus()
        ms._derniere_langue = langue
        self._btn_trad.set_sensitive(False)
        self._trad_info.set_visible(True)
        self._trad_info.set_label(t("widgets/manuel_systeme.py:busy"))

        def travail():
            cle = (langue.lower(), corps)
            if cle not in self._cache:
                rep = self._ai.process_modification("other", "", corps, mode="business_process", custom_role=ms._ROLE.format(langue=langue))
                if not rep:
                    raise RuntimeError(t("widgets/manuel_systeme.py:failed"))
                self._cache[cle] = rep.strip()
            return self._cache[cle]

        def fini(res):
            if gen == self._gen_pkg:       # l'utilisateur a changé de paquet entre-temps : résultat ignoré
                self._trad_info.set_label(res if isinstance(res, str) else f"⚠ {res}")
                self._btn_trad.set_sensitive(True)
        run_async(travail, fini, fini)

    def _poser(self, label, valeur, vide, assembler):
        if isinstance(valeur, Exception):
            label.set_label(tf(_K + "err", rpm.libelle(valeur, tf)))
        else:
            label.set_label(assembler(valeur) if valeur else vide)

    # ── fichiers installés : tableau en texte à chasse fixe, par pages ─────────────────────────────────────────

    def _vider_fichiers(self):
        self._fichiers, self._lignes_fichiers = [], []
        while (c := self._zone_fichiers.get_first_child()):
            self._zone_fichiers.remove(c)
        self._filtre.set_text("")
        for w in (self._legende, self._filtre, self._entete, self._btn_plus_fichiers):
            w.set_visible(False)

    def _afficher_fichiers(self):
        """Applique le filtre de chemin, aligne les colonnes sur TOUTE la sélection (pas seulement la 1re page), affiche la 1re page."""
        if not self._fichiers:      # signal différé du champ de filtre vidé en changeant de paquet : rien à refaire
            return
        texte = self._filtre.get_text().strip().casefold()
        vus = [f for f in self._fichiers if texte in f["chemin"].casefold()] if texte else list(self._fichiers)
        while (c := self._zone_fichiers.get_first_child()):
            self._zone_fichiers.remove(c)
        total = sum(f["taille"] for f in vus if f["type"] != "dir")
        self._resume_fichiers.set_label(tf(_K + "files_summary", len(vus), len(self._fichiers), rpm.taille_lisible(total)))
        if not vus:
            self._entete.set_visible(False)
            self._btn_plus_fichiers.set_visible(False)
            return
        lignes = [(f["droits"], f["user"], f["groupe"], rpm.taille_lisible(f["taille"]), f["date"], t(_K + "type_" + f["type"]),
                   f["indicateurs"], f["chemin"] + (f" → {f['lien']}" if f["lien"] else "")) for f in vus]
        titres = tuple(t(_K + c) for c in ("col_perms", "col_owner", "col_group", "col_size", "col_date", "col_type", "col_flags", "col_path"))
        larg = [max(len(titres[i]), *(len(l[i]) for l in lignes)) for i in range(7)]

        def formater(c):
            return "  ".join([c[i].rjust(larg[i]) if i == 3 else c[i].ljust(larg[i]) for i in range(7)] + [c[7]])
        self._entete.set_label(formater(titres))
        self._entete.set_visible(True)
        self._lignes_fichiers = [formater(l) for l in lignes]
        self._page_fichiers()

    def _page_fichiers(self):
        """Ajoute les PAGE_FICHIERS lignes suivantes (un libellé sélectionnable par page)."""
        bloc = self._lignes_fichiers[:PAGE_FICHIERS]
        self._lignes_fichiers = self._lignes_fichiers[PAGE_FICHIERS:]
        if bloc:
            self._zone_fichiers.append(Gtk.Label(label="\n".join(bloc), xalign=0, selectable=True, css_classes=["monospace"]))
        self._btn_plus_fichiers.set_visible(bool(self._lignes_fichiers))
        if self._lignes_fichiers:
            self._btn_plus_fichiers.set_label(tf(_K + "more_files", len(self._lignes_fichiers)))
