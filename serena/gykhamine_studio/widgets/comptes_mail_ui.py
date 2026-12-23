"""comptes_mail_ui — onglet « Comptes mail » de « Mon profil » (logique : comptes_mail.py, sessions : profils_navigateur.py)."""
from __future__ import annotations

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Pango

from .. import authors, comptes_mail as cm, profils_navigateur as pn
from ..config import set_margins
from ..i18n import t

K = "widgets/comptes_mail_ui.py:"


def construire(app, fenetre):
    from .embedded_browser import _work_browser
    base, dossier = _work_browser(), authors.dossier_profil()
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    set_margins(box, 14)
    box.append(Gtk.Label(label=t(K + "note"), xalign=0, wrap=True, css_classes=["dim-label"]))
    liste = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    box.append(liste)

    def ouvrir(compte, gestion=False):
        if not pn.activer(base, compte["session"]):
            return etat.set_text(t(K + "session_absente"))
        fenetre.close()
        if gestion:
            app.open_url_in_browser(compte["gestion"])
        else:
            from .deeper import open_mail_account
            open_mail_account(app.win, compte["url"])

    def retirer(compte):
        cm.retirer(dossier, compte["id"])
        rafraichir()

    def rafraichir():
        while (c := liste.get_first_child()):
            liste.remove(c)
        comptes = cm.lister(dossier)
        if not comptes:
            liste.append(Gtk.Label(label=t(K + "aucun"), xalign=0, css_classes=["dim-label"]))
        for c in comptes:
            carte = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4, css_classes=["card"])
            actif = pn.actif(base) == c["session"]
            titre = f"{cm.FOURNISSEURS[c['fournisseur']][0]} · {c['adresse']}" + (f" ({t(K + 'actif')})" if actif else "")
            etiquette = Gtk.Label(label=titre, xalign=0, ellipsize=Pango.EllipsizeMode.END, css_classes=["heading"])
            set_margins(etiquette, 8)
            carte.append(etiquette)
            rang = Gtk.Box(spacing=6)
            set_margins(rang, 8)
            for cle, action in (("boite", ouvrir), ("gerer", lambda x: ouvrir(x, True)), ("retirer", retirer)):
                b = Gtk.Button(label=t(K + cle))
                b.connect("clicked", lambda _b, a=action, x=c: a(x))
                rang.append(b)
            carte.append(rang)
            liste.append(carte)

    box.append(Gtk.Separator())
    box.append(Gtk.Label(label=t(K + "ajouter_titre"), xalign=0, css_classes=["heading"]))
    cles = list(cm.FOURNISSEURS)
    genre = Gtk.DropDown.new_from_strings([cm.FOURNISSEURS[k][0] for k in cles])
    adresse = Gtk.Entry(placeholder_text=t(K + "adresse"), input_purpose=Gtk.InputPurpose.EMAIL)
    url = Gtk.Entry(placeholder_text=t(K + "url"), visible=False)
    genre.connect("notify::selected", lambda d, _p: url.set_visible(cles[d.get_selected()] == "autre"))
    sessions = pn.lister(base)
    session = Gtk.DropDown.new_from_strings([t(K + "nouvelle_session")] + [nom or t("profils.defaut") for _s, nom in sessions])
    etat = Gtk.Label(xalign=0, wrap=True)
    bouton = Gtk.Button(label=t(K + "ajouter"), css_classes=["suggested-action"], halign=Gtk.Align.END)

    def ajouter(*_):
        nonlocal sessions
        cle = cles[genre.get_selected()]
        try:
            propre, _boite = cm.verifier(cle, adresse.get_text(), url.get_text())     # avant de créer une session
            if any(c["adresse"].lower() == propre.lower() and c["fournisseur"] == cle for c in cm.lister(dossier)):
                raise ValueError("existe")
            i = session.get_selected()
            slug = sessions[i - 1][0] if i else pn.creer(base, f"{cm.FOURNISSEURS[cle][0]} {propre}")
            cm.ajouter(dossier, cle, propre, slug, url.get_text())
        except (OSError, ValueError) as e:
            return etat.set_text(t(K + "erreur_" + str(e)) if str(e) in ("adresse", "url", "existe") else str(e))
        adresse.set_text("")
        etat.set_text("")
        sessions = pn.lister(base)
        session.set_model(Gtk.StringList.new([t(K + "nouvelle_session")] + [nom or t("profils.defaut") for _s, nom in sessions]))
        rafraichir()

    bouton.connect("clicked", ajouter)
    adresse.connect("activate", ajouter)
    for w in (genre, adresse, url, Gtk.Label(label=t(K + "session"), xalign=0), session, etat, bouton):
        box.append(w)
    rafraichir()
    return Gtk.ScrolledWindow(child=box, hscrollbar_policy=Gtk.PolicyType.NEVER)
