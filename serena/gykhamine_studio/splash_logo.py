"""splash_logo.py — Animation de démarrage de Serena : le logo s'affiche en grand, zoome vers l'avant, puis disparaît.

NON BLOQUANTE : c'est un calque posé par-dessus la fenêtre (Gtk.Overlay), qui ne reçoit aucun clic ni aucune touche
(can_target = False) ; l'interface se construit et reste utilisable dessous, les automatisations démarrent comme d'habitude.
Jouée une seule fois par lancement. Toute erreur (logo absent, GTK incomplet) la saute en silence : jamais d'écran bloqué.

La chronologie (etat) est de la logique pure, sans GTK : voir tests/test_splash_logo.py. GTK n'est importé qu'à l'utilisation.
"""
from __future__ import annotations
from .erreurs import journaliser_erreur

T_APPARITION = 2000   # ms : le logo apparaît (fondu + légère mise à l'échelle)
T_MAINTIEN = 5000     # ms : le logo reste en grand, à peine plus grand
T_ZOOM = 8000         # ms : zoom avant, le logo et le fond s'effacent
DUREE = T_APPARITION + T_MAINTIEN + T_ZOOM
ECHELLE_MAINTIEN = 1.06
ECHELLE_FIN = 4.5
TAILLE_RELATIVE = 0.55   # côté du logo = cette part du plus petit côté de la fenêtre
NOM = "Serena"           # nom affiché sous le logo, avec lui (même fondu, même zoom)
TAILLE_NOM = 0.16        # hauteur du texte = cette part du côté du logo

_deja_jouee = False


def _sortie(x: float) -> float:        # ralentit vers la fin
    return 1 - (1 - x) ** 3


def _entree(x: float) -> float:        # accélère : l'effet « le logo vient vers nous »
    return x ** 3


def etat(ms: float):
    """(échelle, opacité du logo, opacité du fond) à l'instant ms depuis le début ; None quand l'animation est finie."""
    if ms >= DUREE:
        return None
    ms = max(0.0, ms)
    if ms < T_APPARITION:
        p = _sortie(ms / T_APPARITION)
        return 0.92 + 0.08 * p, p, 1.0
    if ms < T_APPARITION + T_MAINTIEN:
        p = (ms - T_APPARITION) / T_MAINTIEN
        return 1.0 + (ECHELLE_MAINTIEN - 1.0) * p, 1.0, 1.0
    p = (ms - T_APPARITION - T_MAINTIEN) / T_ZOOM
    return ECHELLE_MAINTIEN + (ECHELLE_FIN - ECHELLE_MAINTIEN) * _entree(p), 1.0 - p ** 2, 1.0 - _sortie(p)


_classe = None


def _calque_classe():
    global _classe
    if _classe is not None:
        return _classe
    import gi
    gi.require_version("Gtk", "4.0")
    gi.require_version("Graphene", "1.0")
    gi.require_version("Pango", "1.0")
    from gi.repository import Gtk, Gdk, Graphene, Pango

    class CalqueSerena(Gtk.Widget):
        __gtype_name__ = "SerenaSplashLogo"

        def __init__(self, texture, apres):
            super().__init__(hexpand=True, vexpand=True, can_target=False, can_focus=False)
            self._texture, self._apres, self._t0, self._etat = texture, apres, None, (0.92, 0.0, 1.0)
            self._nom = (None, 0)   # (Pango.Layout du nom, côté du logo pour lequel il a été dimensionné)
            self.add_tick_callback(self._tick)

        def _tick(self, _w, horloge):
            try:
                t = horloge.get_frame_time() / 1000.0
                if self._t0 is None:
                    self._t0 = t
                e = etat(t - self._t0)
                if e is None:
                    self._apres(self)
                    return False
                self._etat = e
                self.queue_draw()
                return True
            except Exception:
                journaliser_erreur()
                self._apres(self)
                return False

        def do_measure(self, orientation, for_size):
            return 0, 0, -1, -1

        def do_snapshot(self, snapshot):
            w, h = self.get_width(), self.get_height()
            echelle, op_logo, op_fond = self._etat
            if w <= 0 or h <= 0:
                return
            if op_fond > 0:
                snapshot.append_color(Gdk.RGBA(red=1.0, green=1.0, blue=1.0, alpha=op_fond), Graphene.Rect().init(0, 0, w, h))
            if op_logo > 0:
                cote = min(w, h) * TAILLE_RELATIVE
                snapshot.save()
                snapshot.translate(Graphene.Point().init(w / 2, h / 2))
                snapshot.scale(echelle, echelle)
                snapshot.push_opacity(op_logo)
                snapshot.append_texture(self._texture, Graphene.Rect().init(-cote / 2, -cote / 2, cote, cote))
                if self._nom[1] != cote:   # nom sous le logo : Pango.Layout recréé seulement si la taille de la fenêtre change
                    lay = self.create_pango_layout(NOM)
                    fonte = Pango.FontDescription()
                    fonte.set_family("sans")
                    fonte.set_weight(Pango.Weight.BOLD)
                    fonte.set_absolute_size(max(cote * TAILLE_NOM, 1.0) * Pango.SCALE)
                    lay.set_font_description(fonte)
                    self._nom = (lay, cote)
                lw, _lh = self._nom[0].get_pixel_size()
                snapshot.save()
                snapshot.translate(Graphene.Point().init(-lw / 2, cote / 2 + cote * 0.04))
                snapshot.append_layout(self._nom[0], Gdk.RGBA(red=0.12, green=0.37, blue=0.60, alpha=1.0))
                snapshot.restore()
                snapshot.pop()
                snapshot.restore()

    _classe = CalqueSerena
    return _classe


def envelopper(contenu, chemin_logo):
    """Contenu de la fenêtre avec, par-dessus, l'animation de démarrage (une seule fois par lancement).
    Sans logo, sans GTK complet ou déjà jouée : `contenu` revient tel quel (cas sans animation, rien d'autre ne change)."""
    global _deja_jouee
    if _deja_jouee:
        return contenu
    try:
        if not chemin_logo or not chemin_logo.exists():
            return contenu
        from gi.repository import Gtk, Gdk
        texture = Gdk.Texture.new_from_filename(str(chemin_logo))
        recouvrement = Gtk.Overlay(hexpand=True, vexpand=True)
        recouvrement.set_child(contenu)

        def _retirer(calque):
            try:
                recouvrement.remove_overlay(calque)
            except Exception:
                journaliser_erreur()
        recouvrement.add_overlay(_calque_classe()(texture, _retirer))
        _deja_jouee = True
        return recouvrement
    except Exception:
        journaliser_erreur()
        return contenu
