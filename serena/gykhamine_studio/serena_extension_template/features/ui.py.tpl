"""Interface : un bouton dans la barre d'outils de l'éditeur (zone « editor.toolbar »). Seul module qui importe GTK.

Si GTK est absent (tests) ou si la zone n'existe pas, extension.py continue sans bouton : le journal et les commandes fonctionnent quand même.
Le clic passe par api.run_command : l'appel est protégé (une exception ne remonte jamais dans l'application).
"""
from __future__ import annotations

import time

CSS = """
.jsession-btn { font-variant-numeric: tabular-nums; opacity: .8; }
.jsession-btn.jsession-hot { opacity: 1; font-weight: 700; }
"""
HOT_SECONDES = 3.0   # le bouton « s'allume » quelques secondes après un événement


def attach(api, journal, t):
    """Renvoie (refresh, tick) : refresh(hot=False) met le libellé à jour ; tick() éteint le bouton au bout de HOT_SECONDES."""
    from gi.repository import Gtk   # importé ici : le reste de l'extension reste importable sans GTK

    btn = Gtk.Button(label=t("btn.label", 0), css_classes=["flat", "toolbar-btn", "jsession-btn"])
    btn.connect("clicked", lambda *_: api.run_command("summary"))
    api.add_widget("editor.toolbar", btn)   # False (zone introuvable) : journalisé par l'hôte, on continue
    api.add_css(CSS)
    etat = {"hot_until": 0.0}

    def refresh(hot: bool = False) -> None:
        n = journal.current.total
        btn.set_label(t("btn.label", n))
        btn.set_tooltip_text(t("btn.tooltip", n))
        if hot:
            etat["hot_until"] = time.monotonic() + HOT_SECONDES
            btn.add_css_class("jsession-hot")

    def tick() -> None:
        if etat["hot_until"] and time.monotonic() >= etat["hot_until"]:
            etat["hot_until"] = 0.0
            btn.remove_css_class("jsession-hot")

    refresh()
    return refresh, tick
