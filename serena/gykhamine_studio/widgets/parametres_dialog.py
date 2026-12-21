"""Formulaire des paramètres d'un script, généré depuis parametres_script.analyser()."""
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw

from ..i18n import t, tf
from ..parametres_script import construire

_memoire = {}   # chemin -> (valeurs, commande, extra), pour la session seulement ; jamais les secrets


def demander_parametres(parent, path, infos, on_ok):
    champs, commandes = infos["champs"], infos["commandes"]
    anciennes, ancienne_cmd, ancien_extra = _memoire.get(str(path), ({}, None, ""))
    boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)

    def titre(texte, aide=""):
        l = Gtk.Label(label=texte + (f"\n{aide}" if aide else ""), xalign=0, wrap=True)
        return l

    menu = None
    if commandes:
        boite.append(titre(t("parametres:commande")))
        menu = Gtk.DropDown.new_from_strings(commandes)
        if ancienne_cmd in commandes:
            menu.set_selected(commandes.index(ancienne_cmd))
        boite.append(menu)

    lignes, lecteurs = [], []
    for c in champs:
        ligne = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        nom = c["nom"] + (" *" if c["requis"] else "")
        ancienne = anciennes.get((c["commande"], c["nom"]))
        if c["genre"] == "drapeau":
            w = Gtk.CheckButton(label=nom)
            w.set_active(bool(ancienne))
            if c["aide"]:
                w.set_tooltip_text(c["aide"])
            lire = w.get_active
        else:
            ligne.append(titre(nom, c["aide"]))
            if c["genre"] in ("choix", "bascule"):
                valeurs = ([] if c["requis"] else [""]) + c["choix"]
                w = Gtk.DropDown.new_from_strings([v or t("parametres:defaut") for v in valeurs])
                prefere = ancienne if ancienne is not None else str(c["defaut"])
                if prefere in valeurs:
                    w.set_selected(valeurs.index(prefere))
                lire = lambda w=w, v=valeurs: v[w.get_selected()]
            else:
                if c["secret"]:
                    w = Gtk.PasswordEntry(show_peek_icon=True)
                else:
                    w = Gtk.Entry()
                    if c["defaut"] not in (None, "", []):
                        w.set_placeholder_text(tf("parametres:si_vide", c["defaut"]))
                    elif c["multiple"] or c["repeter"]:
                        w.set_placeholder_text(t("parametres:plusieurs"))
                w.set_text(ancienne or "")
                lire = w.get_text
        ligne.append(w)
        boite.append(ligne)
        lignes.append((c, ligne))
        lecteurs.append(lire)

    boite.append(titre(t("parametres:libres")))
    extra = Gtk.Entry(text=ancien_extra)
    boite.append(extra)
    erreur = Gtk.Label(xalign=0, wrap=True)
    erreur.add_css_class("error")
    boite.append(erreur)

    def commande():
        return commandes[menu.get_selected()] if menu else None

    def filtrer(*_):
        for c, ligne in lignes:
            ligne.set_visible(c["commande"] in (None, commande()))
    if menu:
        menu.connect("notify::selected", filtrer)
    filtrer()

    defile = Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER, propagate_natural_height=True,
                                max_content_height=480, min_content_width=420)
    defile.set_child(boite)

    dlg = Adw.Dialog(title=tf("parametres:titre", path.name))
    dlg.set_content_width(-1); dlg.set_content_height(-1); dlg.set_follows_content_size(True)   # pas le plein cadre forcé par config.py

    def lancer(*_):
        valeurs = [lire() for lire in lecteurs]
        try:
            args = construire(champs, valeurs, commande(), extra.get_text())
        except ValueError as e:
            code, nom = e.args[0]
            erreur.set_text(tf("parametres:" + code, nom))
            return
        _memoire[str(path)] = ({(c["commande"], c["nom"]): v for c, v in zip(champs, valeurs) if not c["secret"]},
                               commande(), extra.get_text())
        dlg.close()
        on_ok(args)

    bouton = Gtk.Button(label=t("parametres:lancer"), halign=Gtk.Align.END)
    bouton.add_css_class("suggested-action")
    bouton.connect("clicked", lancer)

    contenu = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12,
                      margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
    contenu.append(defile)
    contenu.append(bouton)
    vue = Adw.ToolbarView()
    vue.add_top_bar(Adw.HeaderBar())
    vue.set_content(contenu)
    dlg.set_child(vue)
    dlg.set_default_widget(bouton)
    extra.set_activates_default(True)
    dlg.present(parent)
