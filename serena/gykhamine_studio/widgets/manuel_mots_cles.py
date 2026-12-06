"""Onglet « Mots-clés » du manuel système — dictionnaire des mots-clés de Python, JavaScript, C et C++ (lecture seule).

Ajouté à côté des onglets « Manuel » et « Paquets système » (widgets/manuel_systeme.py), dans la même interface. Un tableau par langage :
mot-clé, signification, cas d'usage et correspondance (le mot équivalent dans les trois autres langages). Les listes et correspondances
viennent de mots_cles.py (module pur) ; signification et cas d'usage vivent dans le catalogue de langue, comme tout texte.
Comme le reste du manuel : chaque ligne a son bouton « Traduire par IA » (signification + cas d'usage vers la langue indiquée),
« Traduire tout » ne traduit que les lignes affichées, et un même texte dans la même langue n'est jamais redemandé."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Pango", "1.0")
from gi.repository import Gtk, GLib, Pango

from .. import mots_cles as mc
from ..async_utils import run_async
from ..config import set_margins
from ..i18n import t, tf, current_language
from ..ui_icons import icon_button

_K = "widgets/manuel_mots_cles.py:"
_M = "widgets/manuel_systeme.py:"     # libellés de traduction déjà traduits dans l'onglet « Manuel » (réutilisés tels quels)


def _label(texte="", **kw):
    return Gtk.Label(label=texte, xalign=0, yalign=0, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, selectable=True, hexpand=True, **kw)


class MotsClesPage(Gtk.Box):
    def __init__(self, ai_engine=None):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(self, 8)
        from . import manuel_systeme as ms          # import tardif : manuel_systeme importe déjà cette page
        self._ai, self._cache, self._gen, self._cartes = ai_engine, {}, 0, []
        self._choix = Gtk.DropDown.new_from_strings([mc.NOMS[l] for l in mc.LANGAGES])
        self._choix.connect("notify::selected", lambda *_: self._remplir())
        self._recherche = Gtk.SearchEntry(hexpand=True, placeholder_text=t(_K + "search_ph"))
        self._recherche.connect("search-changed", lambda *_: self._remplir())
        self._langue = Gtk.Entry(hexpand=True, placeholder_text=t(_M + "lang_ph"),
                                 text=ms._derniere_langue or ms._NOMS.get(current_language(), current_language()))
        tout = Gtk.Button(label=t(_M + "translate_all"), tooltip_text=t(_M + "translate_all_tip"), css_classes=["suggested-action"])
        tout.connect("clicked", lambda *_: self._traduire(list(self._cartes)))
        self._etat = Gtk.Label(label=t(_K + "hint"), xalign=0, wrap=True, css_classes=["dim-label"])
        self._grille = Gtk.Grid(column_spacing=12, row_spacing=6)
        lignes = [(Gtk.Label(label=t(_K + "lang")), self._choix, self._recherche),
                  (Gtk.Label(label=t(_M + "lang")), self._langue, tout)]
        for ligne in lignes:
            boite = Gtk.Box(spacing=6)
            for w in ligne:
                boite.append(w)
            self.append(boite)
        self.append(self._etat)
        self.append(Gtk.ScrolledWindow(child=self._grille, vexpand=True))
        self._remplir()

    def _remplir(self):
        """(Re)construit le tableau d'après le langage choisi et la recherche (mot, signification ou cas d'usage)."""
        self._gen += 1
        self._cartes = []
        while (c := self._grille.get_first_child()):
            self._grille.remove(c)
        lg = mc.LANGAGES[self._choix.get_selected()]
        texte = self._recherche.get_text().strip().casefold()
        tous = mc.MOTS[lg]
        vus = [(k, t(mc.cle(lg, k, "meaning")), t(mc.cle(lg, k, "usage"))) for k in tous]
        vus = [v for v in vus if not texte or any(texte in s.casefold() for s in v)]
        self._etat.set_label(tf(_K + "count", len(vus), len(tous)) if vus else t(_K + "none"))
        if not vus:
            return
        for i, cle in enumerate(("col_kw", "col_meaning", "col_usage", "col_equiv")):
            self._grille.attach(Gtk.Label(label=t(_K + cle), xalign=0, hexpand=cle != "col_kw", css_classes=["heading"]), i, 0, 1, 1)
        for n, (mot, sens, usage) in enumerate(vus):
            r = 1 + 2 * n
            kw = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, valign=Gtk.Align.START)
            kw.append(Gtk.Label(label=mot, xalign=0, selectable=True, css_classes=["monospace", "heading"]))
            if mot in mc.CONTEXTUELS.get(lg, ()):
                kw.append(Gtk.Label(label=t(_K + "soft"), xalign=0, css_classes=["dim-label", "caption"]))
            eq = "\n".join(f"{mc.NOMS[l]} : {v}" for l, v in mc.equivalents(lg, mot)) or t(_K + "no_equiv")
            btn = icon_button("translate_ai", css_classes=["flat"])
            btn.set_valign(Gtk.Align.START)
            trad = _label(visible=False, css_classes=["accent"])
            for col, w in enumerate((kw, _label(sens), _label(usage), _label(eq, css_classes=["monospace"]), btn)):
                self._grille.attach(w, col, r, 1, 1)
            self._grille.attach(trad, 0, r + 1, 5, 1)
            entree = (f"{sens}\n{usage}", trad, btn)
            self._cartes.append(entree)
            btn.connect("clicked", lambda *_, e=entree: self._traduire([e]))

    # ── traduction par IA, ligne par ligne (même mécanisme que l'onglet « Manuel ») ───────────────────────────
    def _traduire(self, cartes):
        from . import manuel_systeme as ms
        langue = self._langue.get_text().strip()
        if not self._ai:
            return self._etat.set_label(t(_M + "no_ai"))
        if not langue:
            return self._langue.grab_focus()
        ms._derniere_langue, gen = langue, self._gen
        for _corps, trad, btn in cartes:
            btn.set_sensitive(False)
            trad.set_visible(True)
            trad.set_label(t(_M + "busy"))

        def travail():
            for corps, trad, btn in cartes:
                if gen != self._gen:        # tableau reconstruit entre-temps (autre langage, recherche) : on arrête d'interroger l'IA
                    return
                try:
                    cle = (langue.lower(), corps)
                    if cle not in self._cache:
                        rep = self._ai.process_modification("other", "", corps, mode="business_process", custom_role=ms._ROLE.format(langue=langue))
                        if not rep:
                            raise RuntimeError(t(_M + "failed"))
                        self._cache[cle] = rep.strip()
                    res = self._cache[cle]
                except Exception as exc:
                    res = f"⚠ {exc}"
                GLib.idle_add(self._poser, gen, trad, btn, res)
        run_async(travail)

    def _poser(self, gen, trad, btn, res):
        if gen == self._gen:
            trad.set_label(res)
            btn.set_sensitive(True)
