"""Retours utilisateur -> vraies notifications du système (notify-send / libnotify, GNOME).

Point de passage UNIQUE de tous les messages de retour (ex-toasts Adw). Repli sur le
toast Adw si notify-send est absent, désactivé (config "system_notifications": false)
ou en échec. Une action qui exige l'appli (Annuler, Bloquer...) garde aussi son toast.
"""
import shutil, subprocess, threading, time
from pathlib import Path
from gi.repository import Adw, GLib
from .config import _STACK_HOST, as_session_user

_NOM = "Serena"
_LOGO = Path(__file__).resolve().parent / "icon" / "serena_logo_192.png"
_dernier = ["", 0.0]


def _toast(msg, overlay=None, bouton=None, cb=None):
    ov = overlay or getattr(_STACK_HOST.get("app"), "toast_overlay", None)
    if ov is None:
        return False
    toast = Adw.Toast(title=msg, timeout=3)
    if bouton:
        toast.set_button_label(bouton)
        toast.connect("button-clicked", lambda *_: cb() if cb else None)
    ov.add_toast(toast)
    return False  # GLib.idle_add : une seule exécution


def notifier(msg, overlay=None, bouton=None, cb=None):
    """Envoie `msg` au centre de notifications ; toast Adw en repli (ou en plus si `bouton`)."""
    msg = str(msg)
    exe = shutil.which("notify-send")
    cfg = getattr(_STACK_HOST.get("app"), "config", None)
    if not exe or (isinstance(cfg, dict) and cfg.get("system_notifications") is False):
        _toast(msg, overlay, bouton, cb)
        return
    if bouton:
        _toast(msg, overlay, bouton, cb)
    maintenant = time.monotonic()
    if msg == _dernier[0] and maintenant - _dernier[1] < 1.0:
        return  # même message en rafale : une seule notification
    _dernier[:] = [msg, maintenant]
    debut = msg.lstrip()[:1]
    urgence, icone = (("critical", "dialog-error-symbolic") if debut in ("\u274c", "\U0001f6ab")
                      else ("normal", "dialog-warning-symbolic") if debut == "\u26a0"
                      else ("normal", str(_LOGO) if _LOGO.is_file() else "dialog-information-symbolic"))
    textes = [_NOM, msg]   # titre : toujours le nom de l'application
    cmd = as_session_user([exe, f"--app-name={_NOM}", f"--icon={icone}", f"--urgency={urgence}",
                           "--expire-time=5000", "--"] + [GLib.markup_escape_text(x) for x in textes])

    def _envoi():
        try:
            ok = subprocess.run(cmd, capture_output=True, timeout=5).returncode == 0
        except Exception:
            ok = False
        if not ok and not bouton:
            GLib.idle_add(_toast, msg, overlay)
    threading.Thread(target=_envoi, daemon=True).start()
