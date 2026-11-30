#!/usr/bin/env python3
"""git_askpass — invite graphique appelée par git (GIT_ASKPASS) et par ssh (SSH_ASKPASS) quand un identifiant, un jeton ou une phrase
secrète est demandé : sans elle, git échouerait faute de terminal. Le texte de la question est celui de git/ssh (déjà dans la langue du
système) ; la réponse est écrite sur la sortie standard, code de sortie 1 si l'utilisateur annule. Aucun emoji, boutons à icône."""
import os
import re
import sys
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio

prompt = " ".join(sys.argv[1:]).strip()
low = prompt.lower()
# « Username for 'https://github.com/spinoza' » ne doit jamais être masqué (l'ancien test cherchait « pin » n'importe où, même dans l'URL) :
# une demande d'identifiant est en clair ; le reste (mot de passe, jeton, phrase secrète, code PIN de clé) est masqué.
secret = not re.match(r"^\s*(username|user name|nom d.utilisateur|identifiant)\b", low) and bool(
    re.search(r"password|passphrase|token|mot de passe|phrase secr|\bpin\b|jeton", low))
host = "github" if "github" in low else "gitlab" if "gitlab" in low else ""
fr = (os.environ.get("LC_ALL") or os.environ.get("LC_MESSAGES") or os.environ.get("LANG") or "").lower().startswith("fr")
HINT = {"github": ("GitHub n'accepte plus le mot de passe du compte : saisir un jeton d'accès personnel (droit « repo »).",
                   "GitHub no longer accepts the account password: enter a personal access token (\"repo\" scope)."),
        "gitlab": ("GitLab : saisir un jeton d'accès personnel (droits read_repository / write_repository) si l'authentification à deux facteurs est active.",
                   "GitLab: enter a personal access token (read_repository / write_repository) if two-factor authentication is on.")}
answer = {"v": None}


def _on_activate(app):
    win = Gtk.ApplicationWindow(application=app, title="Git", resizable=False)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
    for m in ("top", "bottom", "start", "end"):
        getattr(box, f"set_margin_{m}")(12)
    box.append(Gtk.Label(label=prompt, xalign=0, wrap=True, max_width_chars=48))
    if secret and host:
        box.append(Gtk.Label(label=HINT[host][0 if fr else 1], xalign=0, wrap=True, max_width_chars=48, css_classes=["dim-label"]))
    entry = Gtk.PasswordEntry(show_peek_icon=True) if secret else Gtk.Entry()
    entry.set_hexpand(True)
    box.append(entry)
    row = Gtk.Box(spacing=6); row.set_halign(Gtk.Align.END)
    cancel = Gtk.Button(icon_name="window-close-symbolic", tooltip_text="Annuler" if fr else "Cancel")
    ok = Gtk.Button(icon_name="emblem-ok-symbolic", css_classes=["suggested-action"], tooltip_text="Valider" if fr else "Confirm")

    def _done(*_):
        answer["v"] = entry.get_text()
        win.close()
    cancel.connect("clicked", lambda *_: win.close())
    ok.connect("clicked", _done)
    entry.connect("activate", _done)
    row.append(cancel); row.append(ok); box.append(row)
    win.set_child(box); win.present(); entry.grab_focus()


app = Gtk.Application(application_id=None, flags=Gio.ApplicationFlags.NON_UNIQUE)
app.connect("activate", _on_activate)
app.run([sys.argv[0]])
if answer["v"] is None:
    sys.exit(1)
sys.stdout.write(answer["v"] + "\n")
