"""Fenêtres du serveur Git local (git_server.py) : comptes et jetons, dépôts et collaborateurs, publication du projet ouvert, réglages.

Toute la logique (comptes, droits, dépôts) est dans git_server.Store, lue et écrite directement dans le dossier de données : le serveur, qui relit
ce dossier à chaque requête, voit les changements sans redémarrage. Ce module ne fait que l'affichage ; tout texte passe par t()/tf()
(clés « widgets/git_server_dialog.py:… »). Appelé par widgets/control_panel/git_server_panel.py (rangée Git du Control Panel)."""
from __future__ import annotations
import os
import threading

import gi
from ..spinner_pct import SpinnerPct
gi.require_version("Gtk", "4.0")
from gi.repository import GLib, Gtk

from ..config import enable_window_controls, set_margins
from ..erreurs import signaler_erreur
from ..i18n import t, tf
from .. import git_support as gs

_P = "widgets/git_server_dialog.py:"


def _dialog(parent, title, arm=None, width=460):
    dlg = Gtk.Dialog(title=title, transient_for=parent)
    if arm:
        try:
            arm(dlg)
        except Exception:
            signaler_erreur()
    dlg.set_default_size(width, -1)
    enable_window_controls(dlg, title)
    box = dlg.get_content_area()
    box.set_spacing(8)
    set_margins(box, 12)
    return dlg, box


def _hint(text):
    return Gtk.Label(label=text, xalign=0, wrap=True, max_width_chars=52, css_classes=["dim-label"])


def _icon_btn(icon, tip, cb, css=None):
    b = Gtk.Button(icon_name=icon, tooltip_text=tip, css_classes=css or [])
    b.connect("clicked", lambda *_: cb())
    return b


def _scroll(child, height=240):
    sw = Gtk.ScrolledWindow(vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
    sw.set_min_content_height(height)
    sw.set_child(child)
    return sw


def _error_text(code):
    key = _P + "err_" + str(code)
    txt = t(key)
    return txt if txt != key else t(_P + "err_other")


def ask_text(parent, title, label, on_ok, secret=False, text="", arm=None, icon="emblem-ok-symbolic"):
    """Petite saisie : un champ (mot de passe masqué si `secret`), OK / annuler. `on_ok(texte)` renvoie une erreur (str) pour garder la fenêtre."""
    dlg, box = _dialog(parent, title, arm, 380)
    box.append(Gtk.Label(label=label, xalign=0, wrap=True, max_width_chars=44))
    entry = Gtk.PasswordEntry(show_peek_icon=True, hexpand=True) if secret else Gtk.Entry(hexpand=True, text=text)
    box.append(entry)
    status = Gtk.Label(xalign=0, wrap=True, css_classes=["error"])
    box.append(status)
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    row.append(_icon_btn("window-close-symbolic", t(_P + "annuler"), dlg.close))

    def go(*_):
        err = on_ok(entry.get_text().strip())
        if err:
            status.set_text(err)
        else:
            dlg.close()
    ok = Gtk.Button(icon_name=icon, css_classes=["suggested-action"], tooltip_text=t(_P + "ok"))
    ok.connect("clicked", go)
    entry.connect("activate", go)
    row.append(ok)
    box.append(row)
    dlg.present()
    entry.grab_focus()
    return dlg


def ask_confirm(parent, title, label, on_ok, arm=None):
    dlg, box = _dialog(parent, title, arm, 380)
    box.append(Gtk.Label(label=label, xalign=0, wrap=True, max_width_chars=44))
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    row.append(_icon_btn("window-close-symbolic", t(_P + "annuler"), dlg.close))

    def go():
        dlg.close()
        on_ok()
    row.append(_icon_btn("emblem-ok-symbolic", t(_P + "ok"), go, ["destructive-action"]))
    box.append(row)
    dlg.present()
    return dlg


def show_secret(parent, title, label, secret, arm=None):
    """Affiche un jeton (une seule fois) dans un champ à copier."""
    dlg, box = _dialog(parent, title, arm, 420)
    box.append(Gtk.Label(label=label, xalign=0, wrap=True, max_width_chars=48))
    entry = Gtk.Entry(text=secret, editable=False, hexpand=True)
    box.append(entry)
    box.append(_hint(t(_P + "secret_once")))
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    row.append(_icon_btn("edit-copy-symbolic", t(_P + "copier"), lambda: entry.get_clipboard().set(secret)))
    row.append(_icon_btn("window-close-symbolic", t(_P + "fermer"), dlg.close))
    box.append(row)
    dlg.present()
    entry.select_region(0, -1)
    return dlg


# ───────────────────────────── comptes et jetons ─────────────────────────────
def show_users_dialog(parent, store, arm=None, toast=lambda _m: None):
    dlg, box = _dialog(parent, t(_P + "users_titre"), arm, 460)
    box.append(_hint(t(_P + "users_aide")))
    listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.append(_scroll(listing, 160))
    status = Gtk.Label(xalign=0, wrap=True, max_width_chars=52)
    box.append(status)

    def say(msg, err=False):
        status.set_text(msg)
        (status.add_css_class if err else status.remove_css_class)("error")

    def new_token(name):
        try:
            token, _ = store.new_token(name, t(_P + "token_label"))
        except ValueError as e:
            return say(_error_text(e), True)
        show_secret(dlg, tf(_P + "token_titre", name), t(_P + "token_aide"), token, arm)

    def reset_pw(name):
        def ok(txt):
            try:
                store.set_password(name, txt)
            except ValueError as e:
                return _error_text(e)
            say(tf(_P + "pw_ok", name))
        ask_text(dlg, tf(_P + "pw_titre", name), t(_P + "pw_label"), ok, secret=True, arm=arm)

    def delete(name):
        def go():
            try:
                store.delete_user(name)
            except ValueError as e:
                return say(_error_text(e), True)
            refresh()
        ask_confirm(dlg, t(_P + "user_suppr"), tf(_P + "user_suppr_q", name), go, arm)

    def refresh():
        child = listing.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            listing.remove(child)
            child = nxt
        for name, admin in store.users():
            row = Gtk.Box(spacing=6)
            row.append(Gtk.Label(label=name + (" · " + t(_P + "admin") if admin else ""), xalign=0, hexpand=True))
            row.append(_icon_btn("dialog-password-symbolic", t(_P + "token_tip"), lambda n=name: new_token(n)))
            row.append(_icon_btn("document-edit-symbolic", t(_P + "pw_tip"), lambda n=name: reset_pw(n)))
            row.append(_icon_btn("user-trash-symbolic", t(_P + "user_suppr"), lambda n=name: delete(n)))
            listing.append(row)

    box.append(Gtk.Label(label=t(_P + "user_new"), xalign=0, css_classes=["dim-label"]))
    name = Gtk.Entry(placeholder_text=t(_P + "f_user"), hexpand=True)
    pw = Gtk.PasswordEntry(show_peek_icon=True, placeholder_text=t(_P + "f_password"), hexpand=True)
    adm = Gtk.CheckButton(label=t(_P + "f_admin"))
    for w in (name, pw, adm):
        box.append(w)

    def add(*_):
        try:
            store.add_user(name.get_text(), pw.get_text(), adm.get_active())
        except ValueError as e:
            return say(_error_text(e), True)
        say(tf(_P + "user_ok", name.get_text().strip()))
        name.set_text("")
        pw.set_text("")
        adm.set_active(False)
        refresh()
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    row.append(_icon_btn("window-close-symbolic", t(_P + "fermer"), dlg.close))
    row.append(_icon_btn("list-add-symbolic", t(_P + "user_add"), add, ["suggested-action"]))
    box.append(row)
    pw.connect("activate", add)
    refresh()
    dlg.present()
    return dlg


# ───────────────────────────── dépôts ─────────────────────────────
def _collab_dialog(parent, store, key, arm=None):
    dlg, box = _dialog(parent, tf(_P + "collab_titre", key), arm, 400)
    box.append(_hint(t(_P + "collab_aide")))
    listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.append(_scroll(listing, 120))
    status = Gtk.Label(xalign=0, wrap=True, css_classes=["error"])
    box.append(status)
    levels = ("read", "write", "admin")
    users = [u for u, _a in store.users() if u != key.split("/")[0]]

    def refresh():
        child = listing.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            listing.remove(child)
            child = nxt
        meta = store.repo(key) or {"collaborators": {}}
        if not meta["collaborators"]:
            listing.append(Gtk.Label(label=t(_P + "collab_aucun"), xalign=0, css_classes=["dim-label"]))
        for u, lv in meta["collaborators"].items():
            row = Gtk.Box(spacing=6)
            row.append(Gtk.Label(label=f"{u} · {t(_P + 'lv_' + lv)}", xalign=0, hexpand=True))
            row.append(_icon_btn("list-remove-symbolic", t(_P + "retirer"), lambda x=u: (store.set_collab(key, x, None), refresh())))
            listing.append(row)
    refresh()
    if users:
        who = Gtk.DropDown.new_from_strings(users)
        lvl = Gtk.DropDown.new_from_strings([t(_P + "lv_" + k) for k in levels])
        lvl.set_selected(1)
        line = Gtk.Box(spacing=6)
        line.append(who)
        line.append(lvl)

        def add():
            try:
                store.set_collab(key, users[who.get_selected()], levels[lvl.get_selected()])
                status.set_text("")
            except ValueError as e:
                status.set_text(_error_text(e))
            refresh()
        line.append(_icon_btn("list-add-symbolic", t(_P + "collab_add"), add, ["suggested-action"]))
        box.append(line)
    else:
        box.append(_hint(t(_P + "collab_pas_de_compte")))
    box.append(_icon_btn("window-close-symbolic", t(_P + "fermer"), dlg.close))
    dlg.present()
    return dlg


def show_repos_dialog(parent, store, base_url, open_url, arm=None):
    """`base_url()` : adresse du serveur vue d'ici (http://ip:port) ; `open_url(url)` : ouvre dans le navigateur."""
    dlg, box = _dialog(parent, t(_P + "repos_titre"), arm, 520)
    box.append(_hint(t(_P + "repos_aide")))
    listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
    box.append(_scroll(listing, 200))
    status = Gtk.Label(xalign=0, wrap=True, max_width_chars=56)
    box.append(status)

    def say(msg, err=False):
        status.set_text(msg)
        (status.add_css_class if err else status.remove_css_class)("error")

    def toggle(key):
        meta = store.repo(key)
        if meta:
            store.update_repo(key, private=not meta["private"])
        refresh()

    def delete(key):
        def go():
            try:
                store.delete_repo(key)
            except ValueError as e:
                say(_error_text(e), True)
            refresh()
        ask_confirm(dlg, t(_P + "repo_suppr"), tf(_P + "repo_suppr_q", key), go, arm)

    def refresh():
        child = listing.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            listing.remove(child)
            child = nxt
        repos = sorted(store.load()["repos"].items())
        if not repos:
            listing.append(Gtk.Label(label=t(_P + "repos_aucun"), xalign=0, css_classes=["dim-label"]))
        for key, meta in repos:
            row = Gtk.Box(spacing=4)
            row.append(Gtk.Label(label=key, xalign=0, hexpand=True))
            row.append(Gtk.Label(label=t(_P + ("prive" if meta["private"] else "public")), css_classes=["dim-label"]))
            url = f"{base_url()}/{key}.git"
            row.append(_icon_btn("edit-copy-symbolic", t(_P + "copier_url"), lambda u=url, w=row: w.get_clipboard().set(u)))
            row.append(_icon_btn("web-browser-symbolic", t(_P + "ouvrir_web"), lambda k=key: open_url(f"{base_url()}/{k}")))
            row.append(_icon_btn("changes-prevent-symbolic", t(_P + "visibilite_tip"), lambda k=key: toggle(k)))
            row.append(_icon_btn("system-users-symbolic", t(_P + "collab_tip"), lambda k=key: _collab_dialog(dlg, store, k, arm)))
            row.append(_icon_btn("user-trash-symbolic", t(_P + "repo_suppr"), lambda k=key: delete(k)))
            listing.append(row)

    box.append(Gtk.Label(label=t(_P + "repo_new"), xalign=0, css_classes=["dim-label"]))
    owners = [u for u, _a in store.users()] or [""]
    line = Gtk.Box(spacing=6)
    owner = Gtk.DropDown.new_from_strings(owners)
    name = Gtk.Entry(placeholder_text=t(_P + "f_repo"), hexpand=True)
    line.append(owner)
    line.append(name)
    box.append(line)
    private = Gtk.CheckButton(label=t(_P + "prive"), active=True)
    box.append(private)

    def create(*_):
        try:
            key = store.create_repo(owners[owner.get_selected()], name.get_text(), private.get_active())
        except ValueError as e:
            return say(_error_text(e), True)
        name.set_text("")
        say(tf(_P + "repo_ok", key, f"{base_url()}/{key}.git"))
        refresh()
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    row.append(_icon_btn("window-close-symbolic", t(_P + "fermer"), dlg.close))
    row.append(_icon_btn("list-add-symbolic", t(_P + "repo_add"), create, ["suggested-action"]))
    box.append(row)
    name.connect("activate", create)
    refresh()
    dlg.present()
    return dlg


# ───────────────────────────── publier le projet ouvert ─────────────────────────────
def show_publish_dialog(parent, store, git, cwd, remote_url, creds, log, on_done=None, arm=None):
    """Crée (ou réutilise) un dépôt du serveur pour le projet `cwd`, le relie en `origin` et envoie la branche.
    `remote_url(key)` : adresse HTTP du dépôt vue de cette machine ; `creds()` : prépare le jeton de cette machine (rend True si prêt)."""
    import re
    dlg, box = _dialog(parent, t(_P + "pub_titre"), arm, 420)
    box.append(_hint(t(_P + "pub_aide")))
    owners = [u for u, _a in store.users()]
    if not owners:
        box.append(_hint(t(_P + "pub_pas_de_compte")))
        box.append(_icon_btn("window-close-symbolic", t(_P + "fermer"), dlg.close))
        dlg.present()
        return dlg
    owner = Gtk.DropDown.new_from_strings(owners)
    base = re.sub(r"[^A-Za-z0-9._-]+", "-", os.path.basename(str(cwd).rstrip("/"))).strip("-.") or "projet"
    name = Gtk.Entry(text=base, placeholder_text=t(_P + "f_repo"), hexpand=True)
    private = Gtk.CheckButton(label=t(_P + "prive"), active=True)
    for w in (owner, name, private):
        box.append(w)
    status = Gtk.Label(xalign=0, wrap=True, max_width_chars=48)
    box.append(status)
    spin = SpinnerPct()
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    ok = Gtk.Button(css_classes=["suggested-action"], tooltip_text=t(_P + "pub_tip"))
    inner = Gtk.Box(spacing=6)
    inner.append(Gtk.Image(icon_name="document-send-symbolic"))
    inner.append(Gtk.Label(label=t(_P + "pub_go")))
    ok.set_child(inner)
    for w in (spin, _icon_btn("window-close-symbolic", t(_P + "annuler"), dlg.close), ok):
        row.append(w)
    box.append(row)

    def fin(success, text, close):
        spin.stop()
        ok.set_sensitive(True)
        if close:
            dlg.close()
            log(text)
            if on_done:
                on_done(success, text)
        else:
            status.set_text(text)
            status.add_css_class("error")
        return False

    def go(*_):
        who, nm, prv = owners[owner.get_selected()], name.get_text().strip(), private.get_active()
        ok.set_sensitive(False)
        spin.start()
        status.set_text("")

        def work():
            if not creds():
                return GLib.idle_add(fin, False, t(_P + "err_creds"), False)
            key = f"{who}/{nm}"
            try:
                if store.repo(key) is None:
                    store.create_repo(who, nm, prv)
                    log(tf(_P + "pub_cree", key))
            except ValueError as e:
                return GLib.idle_add(fin, False, _error_text(e), False)
            url = remote_url(key)
            code, out, sent = gs.attach_remote(git, cwd, url, log)
            if code:
                first = next((x for x in out.splitlines() if x.strip()), "")
                return GLib.idle_add(fin, False, tf(_P + "pub_err_liaison", url, first), True)
            GLib.idle_add(fin, True, tf(_P + ("pub_ok_envoye" if sent else "pub_ok_relie"), url), True)

        def guard():
            try:
                work()
            except Exception:
                signaler_erreur()
                GLib.idle_add(fin, False, t(_P + "err_other"), False)
        threading.Thread(target=guard, daemon=True).start()
    ok.connect("clicked", go)
    name.connect("activate", go)
    dlg.present()
    name.grab_focus()
    return dlg


# ───────────────────────────── réglages ─────────────────────────────
def show_settings_dialog(parent, port, lan, folder, running, on_save, arm=None):
    """`on_save(port, lan)` enregistre ; `running` : le serveur tourne (un message prévient qu'il faut le redémarrer)."""
    dlg, box = _dialog(parent, t(_P + "set_titre"), arm, 420)
    box.append(_hint(t(_P + "set_aide")))
    line = Gtk.Box(spacing=8)
    line.append(Gtk.Label(label=t(_P + "set_port"), xalign=0, hexpand=True))
    spin = Gtk.SpinButton.new_with_range(1024, 65535, 1)
    spin.set_value(port)
    line.append(spin)
    box.append(line)
    lan_chk = Gtk.CheckButton(label=t(_P + "set_lan"), active=bool(lan))
    box.append(lan_chk)
    box.append(_hint(t(_P + "set_lan_aide")))
    box.append(Gtk.Label(label=tf(_P + "set_dossier", folder), xalign=0, wrap=True, selectable=True, max_width_chars=48))
    if running:
        box.append(_hint(t(_P + "set_redemarrer")))
    row = Gtk.Box(spacing=6, halign=Gtk.Align.END)
    row.append(_icon_btn("window-close-symbolic", t(_P + "annuler"), dlg.close))

    def save():
        on_save(int(spin.get_value()), lan_chk.get_active())
        dlg.close()
    row.append(_icon_btn("emblem-ok-symbolic", t(_P + "ok"), save, ["suggested-action"]))
    box.append(row)
    dlg.present()
    return dlg
