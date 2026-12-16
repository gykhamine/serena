"""coin_discret — bouton flottant (sortie du plein écran…) collé au bord GAUCHE, déplaçable seulement de haut en bas.

Le bouton est MASQUÉ : il ne reste de lui que son border-right rouge, un seul trait collé au bord de l'écran, pour savoir où le retrouver.
Il apparaît au survol (souris). Au tactile, il n'y a pas de survol : un premier toucher sur le trait (ou à côté) le fait apparaître,
un second toucher l'actionne ; il se remasque seul après DELAI_MASQUE_MS sans contact.
Le trait est fin : la zone de saisie (clic, toucher, glissement) est élargie de ZONE_SAISIE_PX à droite du trait.

Pourquoi : un bouton fixe dans le coin bas-droite recouvrait ce qu'il y a dessous (ex. bouton PayPal), et le rendre invisible ne
règle rien (il garde les clics). Ici le bouton est toujours visible, mais on le place où il ne gêne pas : on le fait glisser (souris
ou doigt) le long du bord gauche. Il ne bouge QUE verticalement, toujours contre le bord gauche, et reste dans le conteneur.
Un simple clic / toucher, sans glisser, l'actionne. La position est mémorisée (partagée par tous les boutons flottants de l'appli).

Le glissement est suivi sur le conteneur (Gtk.Overlay) en phase CAPTURE, pas sur le bouton : le bouton se déplace pendant le geste,
ses propres coordonnées bougeraient avec lui et feraient trembler le geste ; celles du conteneur, elles, sont stables."""
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gdk, GLib

SEUIL_GLISSE_PX = 6        # déplacement vertical à partir duquel un appui devient un glissement (en deçà : c'est un clic)

DELAI_MASQUE_MS = 3000     # tactile : délai sans contact avant de remasquer le bouton révélé
ZONE_SAISIE_PX = 18        # largeur (px) de la zone où l'on peut saisir le trait, depuis le bord gauche (le trait seul serait trop fin au doigt)

COULEUR_TRAIT = "#e01b24"
_CSS = ("button.coin-discret { background: none; background-image: none; box-shadow: none; outline: none; border: none;"
        " border-right: 4px solid %s; border-radius: 0; padding: 0; margin: 0; min-width: 0; min-height: 56px; }"
        " button.coin-discret:hover, button.coin-discret:active, button.coin-discret:focus { background: none; background-image: none;"
        " box-shadow: none; outline: none; }"
        " button.coin-discret.coin-montre, button.coin-discret.coin-montre:hover, button.coin-discret.coin-montre:active,"
        " button.coin-discret.coin-montre:focus { background-color: rgba(36,36,36,0.92); color: #ffffff; border-radius: 0 8px 8px 0;"
        " padding: 8px 12px; min-width: 40px; }" % COULEUR_TRAIT)
_css_charge = [False]

_position = [None]         # marge haute mémorisée (px), partagée ; None = pas encore choisie (le bouton démarre à mi-hauteur)


def _charger_css():
    if _css_charge[0]:
        return
    ecran = Gdk.Display.get_default()
    if ecran is None:
        return
    fournisseur = Gtk.CssProvider()
    fournisseur.load_from_string(_CSS) if hasattr(fournisseur, "load_from_string") else fournisseur.load_from_data(_CSS.encode())
    Gtk.StyleContext.add_provider_for_display(ecran, fournisseur, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION + 1)
    _css_charge[0] = True


def rendre_discret(btn, zone=None):
    """Rend `btn` flottant sur le bord gauche de `zone` (par défaut le parent du bouton, donc l'Overlay où il flotte)."""
    zone = zone or btn.get_parent() or btn
    etat = {"actif": False, "glisse": False, "depart": 0, "hors": False, "cache_au_debut": False, "minuteur": 0}
    icone = btn.get_icon_name() or "view-fullscreen-symbolic"

    _charger_css()
    for classe in ("osd", "circular", "suggested-action", "pill", "flat"):   # ces styles redonneraient un fond et une taille au bouton
        btn.remove_css_class(classe)
    btn.add_css_class("coin-discret")

    def annuler_minuteur():
        if etat["minuteur"]:
            GLib.source_remove(etat["minuteur"])
            etat["minuteur"] = 0

    def cacher(*_):
        etat["minuteur"] = 0
        btn.remove_css_class("coin-montre")
        btn.set_child(Gtk.Box())    # masqué : plus d'icône, seul le trait rouge se voit (l'info-bulle reste)
        return False

    def montrer(masquer_apres=False):
        annuler_minuteur()
        if not btn.has_css_class("coin-montre"):
            btn.add_css_class("coin-montre")
            btn.set_child(Gtk.Image.new_from_icon_name(icone))
        if masquer_apres:   # tactile : pas d'évènement « sortie » du survol, on remasque après un délai
            etat["minuteur"] = GLib.timeout_add(DELAI_MASQUE_MS, cacher)

    cacher()

    btn.set_halign(Gtk.Align.START)      # toujours contre le bord gauche
    btn.set_valign(Gtk.Align.START)      # la hauteur se règle par la marge haute
    btn.set_margin_start(0)
    btn.set_margin_end(0)
    btn.set_margin_bottom(0)
    btn.set_opacity(1.0)

    def limites():
        """Marge haute maximale : le bouton ne sort jamais du conteneur."""
        return max(0, zone.get_height() - btn.get_height())

    def placer(marge):
        marge = int(max(0, min(limites(), marge)))
        _position[0] = marge
        btn.set_margin_top(marge)

    def au_affichage(*_):
        if not btn.get_visible():
            return
        if _position[0] is None:   # première fois : à mi-hauteur, loin des coins
            GLib.idle_add(lambda: (placer(limites() // 2), False)[1])   # idle : le conteneur doit d'abord avoir sa taille
        else:
            GLib.idle_add(lambda: (placer(_position[0]), False)[1])     # redonne la position mémorisée, ramenée dans le conteneur

    def sur_bouton(x, y, marge=0):
        ok, r = btn.compute_bounds(zone)
        return bool(ok) and r.get_x() <= x <= r.get_x() + r.get_width() + marge and r.get_y() <= y <= r.get_y() + r.get_height()

    def debut(geste, x, y):
        etat["glisse"] = False
        visible = bool(btn.get_visible())
        etat["cache_au_debut"] = not btn.has_css_class("coin-montre")
        etat["actif"] = visible and sur_bouton(x, y, ZONE_SAISIE_PX)   # on ne suit que les gestes qui commencent sur le trait ou à côté
        etat["hors"] = etat["actif"] and not sur_bouton(x, y)           # saisi à côté du trait : le bouton ne recevra pas le clic lui-même
        if etat["actif"] and etat["cache_au_debut"]:
            geste.set_state(Gtk.EventSequenceState.CLAIMED)   # bouton masqué : ce toucher le révèle seulement, il ne l'actionne pas
            montrer(masquer_apres=True)
        elif etat["actif"]:
            annuler_minuteur()
        etat["depart"] = btn.get_margin_top()

    def maj(geste, dx, dy):
        if not etat["actif"]:
            return
        if not etat["glisse"] and abs(dy) >= SEUIL_GLISSE_PX:
            etat["glisse"] = True
            geste.set_state(Gtk.EventSequenceState.CLAIMED)   # c'est un glissement : le bouton ne recevra pas de clic au relâchement
        if etat["glisse"]:
            annuler_minuteur()
            placer(etat["depart"] + dy)   # seul dy compte : jamais de déplacement horizontal

    def fin(geste, dx, dy):
        if etat["actif"] and etat["hors"] and not etat["glisse"] and not etat["cache_au_debut"]:
            btn.emit("clicked")   # simple clic dans la zone élargie, hors du trait : on actionne le bouton à sa place
        etat["actif"] = False
        etat["glisse"] = False
        etat["hors"] = False
        if btn.has_css_class("coin-montre"):
            annuler_minuteur()
            etat["minuteur"] = GLib.timeout_add(DELAI_MASQUE_MS, cacher)   # remasque après le geste si plus rien ne se passe

    glisse = Gtk.GestureDrag()
    glisse.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    glisse.connect("drag-begin", debut)
    glisse.connect("drag-update", maj)
    glisse.connect("drag-end", fin)
    zone.add_controller(glisse)

    survol = Gtk.EventControllerMotion()    # souris : apparaît au survol du trait ou de sa zone élargie, se masque en sortant
    survol.set_propagation_phase(Gtk.PropagationPhase.CAPTURE)
    survol.connect("motion", lambda c, x, y: montrer() if btn.get_visible() and sur_bouton(x, y, ZONE_SAISIE_PX) else
                   (None if etat["actif"] else cacher()))
    survol.connect("leave", lambda c: None if etat["actif"] else cacher())
    zone.add_controller(survol)

    btn.connect("notify::visible", au_affichage)
    au_affichage()


rendre_flottant_gauche = rendre_discret   # nom explicite, même fonction
