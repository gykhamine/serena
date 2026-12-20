"""extension_manager_dialog — « Gérer les extensions Serena » : activer, désactiver, recharger à chaud, désinstaller, ordre de priorité.

Même rôle pour les extensions que la barre des plugins pour les plugins, sans redémarrer l'interface. Toute la logique est dans extensions.ExtensionHost
(set_enabled, load, reload_all, uninstall, move, refresh, status) : ce dialogue n'affiche que l'état et appelle ces méthodes. Texte seul, aucune icône."""
from __future__ import annotations

import json

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from ..config import enable_window_controls, set_margins
from ..i18n import t, tf

K = "widgets/extension_manager_dialog.py:"
_ACTIVABLE = ("disabled", "idle")      # états où l'on propose « Activer » (sinon « Désactiver »)
_RECHARGEABLE = ("active", "failed")   # états où « Recharger » a un sens (relit le disque, remet les compteurs à zéro)


def open_dialog(app) -> None:
    host = app.extensions
    host.refresh()   # installations faites depuis le démarrage
    dlg = Gtk.Window(transient_for=app.win)
    dlg.set_default_size(680, 560)
    enable_window_controls(dlg, t(K + "titre"))
    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    set_margins(root, 12)
    dlg.set_child(root)
    root.append(Gtk.Label(label=t(K + "intro"), xalign=0, wrap=True, css_classes=["dim-label"]))
    if (app.config or {}).get("extensions_enabled", True) is False:
        root.append(Gtk.Label(label=t(K + "desactivees"), xalign=0, wrap=True))
    liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    root.append(Gtk.ScrolledWindow(child=liste, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER))
    fenetres = Gtk.Label(xalign=0, wrap=True, css_classes=["dim-label"])
    root.append(fenetres)
    bas = Gtk.Box(spacing=8, halign=Gtk.Align.END)
    for cle, action in (("actualiser", host.refresh), ("tout_recharger", host.reload_all), ("fermer", None)):
        b = Gtk.Button(label=t(K + cle))
        b.connect("clicked", (lambda *_, a=action: (a(), maj())) if action else (lambda *_: app._fin(dlg)))
        bas.append(b)
    root.append(bas)

    vu = {"cle": None}

    def bouton(row, cle, cb, css=None, actif=True):
        b = Gtk.Button(label=t(K + cle), sensitive=actif, css_classes=[css] if css else [])
        b.connect("clicked", lambda *_: (cb(), maj()))
        row.append(b)

    def desinstaller(e):
        al = Gtk.AlertDialog()
        al.set_message(tf(K + "confirm", e["name"]))
        al.set_detail(t(K + "confirm_detail"))
        al.set_buttons([t(K + "annuler"), t(K + "desinstaller")])
        al.set_cancel_button(0)
        al.set_default_button(0)

        def _rep(d, res):
            try:
                if d.choose_finish(res) == 1:
                    app._show_toast(tf(K + ("ok_desinstall" if host.uninstall(e["id"]) else "ko_desinstall"), e["name"]))
                    maj()
            except GLib.Error:
                pass   # fermée sans choix
        al.choose(dlg, None, _rep)

    def ligne(e, dernier):
        row = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        set_margins(row, 8)
        tete = Gtk.Box(spacing=8)
        tete.append(Gtk.Label(label=f"{e['rank']}. {e['name']}", xalign=0, css_classes=["heading"]))
        tete.append(Gtk.Label(label=e["version"], css_classes=["dim-label"]))
        tete.append(Gtk.Label(label=t(K + "etat_" + e["state"]), hexpand=True, xalign=1))
        row.append(tete)
        notes = [tf(K + "echecs", e["attempts"], host_max()) if e["state"] in ("found", "loading", "failed") and e["attempts"] else "",
                 e["reason"], t(K + "modifiee") if e["modifiee"] else "",
                 *[tf(K + "conflit", t("extensions.py:kind_" + c["kind"]), c["target"],
                      ", ".join(t("extensions.py:kind_app") if x == "app" else x for x in c["with"])) for c in e["conflicts"]]]
        if any(notes):
            row.append(Gtk.Label(label="\n".join(n for n in notes if n), xalign=0, wrap=True, selectable=True, css_classes=["dim-label"]))
        acts = Gtk.Box(spacing=6)
        bouton(acts, "monter", lambda: host.move(e["id"], -1), actif=e["rank"] > 1)
        bouton(acts, "descendre", lambda: host.move(e["id"], 1), actif=not dernier)
        bouton(acts, "activer" if e["state"] in _ACTIVABLE else "desactiver", lambda: host.set_enabled(e["id"], e["state"] in _ACTIVABLE))
        bouton(acts, "recharger", lambda: host.load(e["id"]), actif=e["state"] in _RECHARGEABLE)
        bouton(acts, "desinstaller", lambda: desinstaller(e), css="destructive-action")
        row.append(acts)
        return Gtk.Frame(child=row)

    def host_max():
        from .. import extensions
        return extensions.MAX_ATTEMPTS

    def maj():
        """Redessine seulement si l'état a changé (ni clignotement, ni perte de focus)."""
        st = host.status()
        noms = ", ".join(f"{w['name']} ({w['kind']})" for w in host.windows()) or t(K + "aucune_fenetre")
        cle = json.dumps([st, noms])
        if cle == vu["cle"]:
            return
        vu["cle"] = cle
        while (c := liste.get_first_child()) is not None:
            liste.remove(c)
        for n, e in enumerate(st):
            liste.append(ligne(e, n == len(st) - 1))
        if not st:
            liste.append(Gtk.Label(label=t(K + "vide"), xalign=0))
        fenetres.set_text(tf(K + "fenetres", noms))

    def tick():
        if not host.ouverte(dlg):   # fermée : la surveillance s'arrête
            return False
        maj()
        return True

    maj()
    dlg.present()
    GLib.timeout_add(1000, tick)   # le chargement est asynchrone : « chargement » devient « active » sans action de l'utilisateur
