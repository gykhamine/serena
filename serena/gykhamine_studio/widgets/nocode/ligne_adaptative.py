"""Ligne no-code adaptative — Serena
=====================================
En-tête d'un bloc (icône, nom du type, champs, contenu) qui se range selon la place disponible, sans jamais déborder à droite :

  - assez large : tout sur UNE ligne, comme un Gtk.Box horizontal ;
  - trop étroit (écran partagé en deux, portrait) : en colonne — le nom du type (icône + mot-clé) en haut, puis chaque champ
    d'entrée sur sa ligne, le contenu (l'expression) tout en bas. Les petits séparateurs (« = », « : », « , ») restent en fin de
    la ligne du champ qu'ils suivent ; un mot-clé intermédiaire (« DANS », « COMME ») ouvre la ligne du champ suivant.

Le widget reste un Gtk.Box (append / remove / get_first_child inchangés : nocode.node_row.ranger_actions_sous continue de
fonctionner) ; seul son gestionnaire de disposition est remplacé. Largeur minimale annoncée = celle du plus étroit des
enfants : la zone de défilement parente n'est plus forcée plus large que l'écran.
"""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk

CONFORT = 140   # largeur minimale confortable d'un champ éditable pour rester sur une seule ligne


def _decor(w) -> bool:
    return isinstance(w, (Gtk.Image, Gtk.Label))


def _court(w) -> bool:
    return isinstance(w, Gtk.Label) and len((w.get_text() or "").strip()) <= 2


class _Disposition(Gtk.LayoutManager):
    def __init__(self, spacing: int = 6, confort: int = CONFORT):
        super().__init__()
        self.spacing, self.confort = spacing, confort

    @staticmethod
    def _enfants(widget) -> list:
        out, c = [], widget.get_first_child()
        while c is not None:
            if c.should_layout():
                out.append(c)
            c = c.get_next_sibling()
        return out

    @staticmethod
    def _mesures(enfants) -> list:
        res = []
        for c in enfants:
            mn, nat, _b1, _b2 = c.measure(Gtk.Orientation.HORIZONTAL, -1)
            res.append((c, mn, nat, c.compute_expand(Gtk.Orientation.HORIZONTAL)))
        return res

    def _lignes(self, mesures: list, largeur: int) -> list:
        """Une seule ligne si la place suffit (ou largeur inconnue), sinon des lignes : type, puis un champ par ligne."""
        if not mesures:
            return []
        besoin = sum(nat if _decor(c) else max(mn, self.confort) for c, mn, nat, _e in mesures) + self.spacing * (len(mesures) - 1)
        if largeur < 0 or largeur >= besoin:
            return [mesures]
        lignes, attente, en_tete = [[]], [], True
        for m in mesures:
            c = m[0]
            if en_tete and _decor(c):
                lignes[0].append(m)
                continue
            en_tete = False
            if _court(c):
                (attente if attente else lignes[-1]).append(m)
            elif _decor(c):
                attente.append(m)
            else:
                lignes.append(attente + [m])
                attente = []
        if attente:
            lignes.append(attente)
        return [l for l in lignes if l]

    def _largeurs(self, ligne: list, largeur: int) -> list:
        n = len(ligne)
        libre = max(0, largeur) - self.spacing * (n - 1)
        larg = [nat for _c, _mn, nat, _e in ligne]
        mins = [mn for _c, mn, _nat, _e in ligne]
        exp = [e for _c, _mn, _nat, e in ligne]
        total = sum(larg)
        if total > libre:   # trop large : on rogne d'abord les plus compressibles, jamais sous leur minimum
            manque = total - libre
            for i in sorted(range(n), key=lambda i: mins[i] - larg[i]):
                prise = min(manque, larg[i] - mins[i])
                larg[i] -= prise
                manque -= prise
                if manque <= 0:
                    break
        elif total < libre and any(exp):
            part = (libre - total) // sum(1 for e in exp if e)
            for i, e in enumerate(exp):
                if e:
                    larg[i] += part
        return larg

    def do_measure(self, widget, orientation, for_size):
        mesures = self._mesures(self._enfants(widget))
        if not mesures:
            return (0, 0, -1, -1)
        if orientation == Gtk.Orientation.HORIZONTAL:
            mini = max(mn for _c, mn, _n, _e in mesures)
            nat = sum(n for _c, _m, n, _e in mesures) + self.spacing * (len(mesures) - 1)
            return (mini, max(nat, mini), -1, -1)
        largeur = for_size if for_size >= 0 else -1
        h_min = h_nat = 0
        lignes = self._lignes(mesures, largeur)
        for k, ligne in enumerate(lignes):
            w_ref = largeur if largeur >= 0 else sum(n for _c, _m, n, _e in ligne) + self.spacing * (len(ligne) - 1)
            larg = self._largeurs(ligne, w_ref)
            mini = nat = 0
            for (c, _mn, _n, _e), w in zip(ligne, larg):
                a, b, _c1, _c2 = c.measure(Gtk.Orientation.VERTICAL, w)
                mini, nat = max(mini, a), max(nat, b)
            gap = self.spacing if k else 0
            h_min += mini + gap
            h_nat += nat + gap
        return (h_min, h_nat, -1, -1)

    def do_allocate(self, widget, width, height, baseline):
        mesures = self._mesures(self._enfants(widget))
        y = 0
        for k, ligne in enumerate(self._lignes(mesures, width)):
            larg = self._largeurs(ligne, width)
            haut = max(c.measure(Gtk.Orientation.VERTICAL, w)[1] for (c, _a, _b, _e), w in zip(ligne, larg))
            x = 0
            for (c, _a, _b, _e), w in zip(ligne, larg):
                r = Gdk.Rectangle()
                r.x, r.y, r.width, r.height = x, y, max(w, 0), haut
                c.size_allocate(r, -1)
                x += w + self.spacing
            y += haut + self.spacing


class LigneAdaptative(Gtk.Box):
    """Gtk.Box horizontal (même API) qui passe en colonne quand la largeur manque."""

    def __init__(self, spacing: int = 6, confort: int = CONFORT):
        super().__init__(orientation=Gtk.Orientation.HORIZONTAL, spacing=spacing)
        self.set_layout_manager(_Disposition(spacing, confort))
