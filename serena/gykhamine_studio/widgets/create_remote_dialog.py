"""Fenêtre « Créer le dépôt distant » : crée un dépôt vide sur GitHub, GitLab, Gitea/Forgejo (ou un serveur du même type), le relie au projet
(`git init` si besoin, remote origin) et envoie la branche. Un seul code pour la vue Modifications (widgets/git_changes.py) et le Control Panel
(widgets/control_panel/git_commands.py). Toute la logique réseau/git est dans git_support (create_repo, attach_remote) ; tout texte passe par
t()/tf() (clés « widgets/create_remote_dialog.py:… »)."""
from __future__ import annotations
import os
import re
import threading

import gi
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from ..config import enable_window_controls, set_margins
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from .. import git_support as gs

_P = "widgets/create_remote_dialog.py:"
_KINDS = ("auto",) + gs.KINDS   # ordre de la liste déroulante


def _nom_propose(cwd):
    """Nom du dossier du projet, ramené aux caractères acceptés par les hébergeurs."""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", os.path.basename(str(cwd).rstrip("/"))).strip("-.") or "projet"


def show_create_remote_dialog(parent, git, cwd, log, on_done=None, arm=None):
    """`git` : exécutable git ; `cwd` : dossier du projet ; `log(texte)` : journal (terminal du panneau) ; `on_done(ok, texte)` : appelé à la
    fin (rafraîchir la vue) ; `arm(dialogue)` : branchement propre au panneau (facultatif)."""
    title = t(_P + "titre")
    dlg = Gtk.Dialog(title=title, transient_for=parent)
    if arm:
        try:
            arm(dlg)
        except Exception:
            signaler_erreur()
    dlg.set_resizable(False)
    dlg.set_default_size(420, -1)
    enable_window_controls(dlg, title)
    box = dlg.get_content_area()
    box.set_spacing(8)
    set_margins(box, 12)
    box.append(Gtk.Label(label=t(_P + "aide"), xalign=0, wrap=True, max_width_chars=48, css_classes=["dim-label"]))

    logins = gs.list_logins()
    host = Gtk.Entry(text=logins[0][0] if logins else "github.com", placeholder_text=t(_P + "hote"), hexpand=True)
    kind = Gtk.DropDown.new_from_strings([t(_P + "type_auto"), "GitHub", "GitLab", "Gitea / Forgejo"])
    name = Gtk.Entry(text=_nom_propose(cwd), placeholder_text=t(_P + "nom"), hexpand=True)
    desc = Gtk.Entry(placeholder_text=t(_P + "description"), hexpand=True)
    private = Gtk.CheckButton(label=t(_P + "prive"), active=True)
    for w in (host, kind, name, desc, private):
        box.append(w)

    # connexion : demandée seulement si aucun jeton n'est enregistré pour cet hôte (même fichier que le bouton clé de la vue Modifications)
    login = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
    login.append(Gtk.Label(label=t(_P + "login_aide"), xalign=0, wrap=True, max_width_chars=48, css_classes=["dim-label"]))
    user = Gtk.Entry(placeholder_text=t(_P + "login_user"), hexpand=True)
    token = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=t(_P + "login_token"), hexpand=True)
    login.append(user)
    login.append(token)
    box.append(login)

    def sync_login(*_):
        login.set_visible(gs.token_for(host.get_text()) is None)
    host.connect("changed", sync_login)

    def source_choisie(*_):   # la source choisie donne son adresse ; une adresse saisie à la main (serveur privé) est gardée
        adresses = {"github": "github.com", "gitlab": "gitlab.com", "gitea": "codeberg.org"}
        choisie = adresses.get(_KINDS[kind.get_selected()])
        if choisie and host.get_text().strip().lower() in ("", *adresses.values()):
            host.set_text(choisie)
    kind.connect("notify::selected", source_choisie)
    sync_login()

    status = Gtk.Label(xalign=0, wrap=True, max_width_chars=48)
    box.append(status)
    spin = SpinnerPct()
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    cancel = Gtk.Button(icon_name="window-close-symbolic", tooltip_text=t(_P + "annuler"))
    cancel.connect("clicked", lambda *_: dlg.close())
    ok = Gtk.Button(css_classes=["suggested-action"], tooltip_text=t(_P + "creer_tip"))
    inner = Gtk.Box(spacing=6)
    inner.append(Gtk.Image(icon_name="network-server-symbolic"))
    inner.append(Gtk.Label(label=t(_P + "creer")))
    ok.set_child(inner)
    for w in (spin, cancel, ok):
        row.append(w)
    box.append(row)

    def message(text, erreur=False):
        status.set_text(text)
        (status.add_css_class if erreur else status.remove_css_class)("error")

    def fin(succes, texte, final):
        spin.stop()
        ok.set_sensitive(True)
        if final:   # dépôt créé : la fenêtre se ferme, le résultat va dans le journal et la barre de la vue
            dlg.close()
            log(texte)
            if on_done:
                on_done(succes, texte)
        else:
            message(texte, True)
        return False

    def go(*_):
        h, n = host.get_text().strip().lower(), name.get_text().strip()
        if gs.token_for(h) is None:   # jeton saisi ici : enregistré une fois, repris ensuite par toutes les commandes git
            try:
                gs.save_token(h, user.get_text(), token.get_text())
                gs.ensure_global_helper(git or "git")
            except ValueError:
                return message(t(_P + "login_invalide"), True)
        message("")
        ok.set_sensitive(False)
        spin.start()
        k, d, p = _KINDS[kind.get_selected()], desc.get_text(), private.get_active()

        def work():
            info, err = gs.create_repo(h, n, p, d, k)
            if err:
                return GLib.idle_add(fin, False, t(_P + "err_" + err), False)
            log(tf(_P + "cree", n, info["web"] or info["url"]))
            code, out, envoye = gs.attach_remote(git, cwd, info["url"], log)
            if code:
                premiere = next((l for l in out.splitlines() if l.strip()), "")
                return GLib.idle_add(fin, False, tf(_P + "err_liaison", info["web"] or info["url"], premiere), True)
            GLib.idle_add(fin, True, tf(_P + ("ok_envoye" if envoye else "ok_relie"), info["web"] or info["url"]), True)

        def garde():
            try:
                work()
            except Exception:
                signaler_erreur()
                GLib.idle_add(fin, False, t(_P + "err_other"), False)
        threading.Thread(target=garde, daemon=True).start()

    ok.connect("clicked", go)
    for e in (name, desc, host):
        e.connect("activate", go)
    dlg.present()
    name.grab_focus()
    return dlg
