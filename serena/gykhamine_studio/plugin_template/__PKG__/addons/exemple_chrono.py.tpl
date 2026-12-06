"""Addon d'exemple : annonce chaque tour, ajoute une ligne au tableau de bord, une touche et un calque de dessin.

Copier ce fichier, le renommer, modifier register() : le plugin charge le nouvel addon au prochain lancement.
Supprimer ce fichier le désactive.
"""
from ..telemetry import format_time


def register(api):
    etat = {"records": 0}

    def sur_tour(sim, numero, temps, record):   # événement « lap »
        if record:
            etat["records"] += 1
        if api.host:
            api.host.toast(api.t("addon.lap_toast", numero, format_time(temps)))

    api.on("lap", sur_tour)
    api.add_hud_item("records", lambda: api.t("addon.records", etat["records"]))
    api.bind_key("h", lambda: api.host and api.host.toast(api.t("addon.hello")), "addon.key_hello")

    def calque(cr, view):                        # dessiné par-dessus la vue (cairo) : ici un petit repère en haut à gauche
        cr.set_source_rgba(1, 1, 1, 0.85)
        cr.select_font_face("monospace")
        cr.set_font_size(13)
        cr.move_to(12, 22)
        cr.show_text(api.t("addon.overlay"))

    api.add_overlay(calque)
