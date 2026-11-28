"""Bouton système « Notebook » : lance `jupyter notebook` dans le terminal intégré (même chemin que la commande
tapée à la main), dans le dossier de travail choisi par l'utilisateur, sans friction sur les droits."""
import os, shlex, shutil, subprocess, threading
from pathlib import Path
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, GLib, Gio
from ..i18n import t, tf
from ..config import global_log, GS_ROOT_DIR, work_subdir
from ..database import load_config, save_config

_SYSTEM_ROOTS = {"/", "/etc", "/usr", "/bin", "/sbin", "/lib", "/lib64", "/boot", "/var", "/proc", "/sys", "/dev", "/root", "/home"}


def open_notebook(app, *_):
    """Choix du dossier (proposé d'office : le projet ouvert, sinon le dossier de travail), puis lancement."""
    if not shutil.which("jupyter"):
        global_log(t("widgets/notebook_launcher.py:missing_log"))
        return app._show_toast(t("widgets/notebook_launcher.py:missing"))
    last = str(app.project_root or load_config().get("work_dir") or GS_ROOT_DIR)
    dlg = Gtk.FileDialog(title=t("widgets/notebook_launcher.py:pick_title"))
    if Path(last).is_dir():
        dlg.set_initial_folder(Gio.File.new_for_path(last))
    def _done(d, res):
        try:
            f = d.select_folder_finish(res)
        except GLib.Error:
            return  # annulé : rien à faire
        if f and f.get_path():
            _check_and_start(app, f.get_path())
    dlg.select_folder(app.win, None, _done)


def open_native(app, path=None, *_):
    """Notebook natif (widgets/notebook_view.py) : mêmes fichiers .ipynb que Jupyter, sans serveur ; dossier proposé = projet ouvert, sinon dossier de travail."""
    from .notebook_view import NotebookDialog
    start = lambda: app.project_root or load_config().get("work_dir") or GS_ROOT_DIR
    NotebookDialog(app.win, Path(path) if path else None, app._show_toast, start).present()


def _check_and_start(app, path):
    readable = os.access(path, os.R_OK | os.X_OK)
    writable = readable and os.access(path, os.W_OK)
    if os.geteuid() == 0 or writable:  # root écrit partout ; un autre utilisateur de session : non vérifiable ici
        return _start(app, path)
    fixable = _fix_allowed(path)
    dlg = Adw.MessageDialog(transient_for=app.win, heading=t("widgets/notebook_launcher.py:ro_title"),
                            body=tf("widgets/notebook_launcher.py:ro_body" if readable else "widgets/notebook_launcher.py:prot_body", path))
    dlg.add_response("cancel", t("widgets/notebook_launcher.py:cancel"))
    if readable: dlg.add_response("open", t("widgets/notebook_launcher.py:ro_open"))
    if fixable: dlg.add_response("fix", t("widgets/notebook_launcher.py:ro_fix"))
    dlg.add_response("admin", t("widgets/notebook_launcher.py:ro_admin"))  # dossier protégé : Jupyter lancé avec les droits administrateur
    dlg.set_response_appearance("fix" if fixable else "admin", Adw.ResponseAppearance.SUGGESTED)
    dlg.set_default_response("fix" if fixable else "admin"); dlg.set_close_response("cancel")
    def _resp(_d, r):
        if r == "open": _start(app, path)
        elif r == "fix": _fix_then_start(app, path)
        elif r == "admin": _start(app, path, admin=True)
    dlg.connect("response", _resp); dlg.present()


def _fix_allowed(path):
    """Jamais de chown récursif sur un dossier système : seulement sous le dossier personnel, /mnt, /media, /opt, /srv, ou le dossier de l'appli."""
    p = str(Path(path).resolve())
    return p not in _SYSTEM_ROOTS and any(p == b or p.startswith(b + "/") for b in (str(Path.home()), "/mnt", "/media", "/opt", "/srv", str(GS_ROOT_DIR)))


def _fix_then_start(app, path):
    """Une seule demande d'autorisation (pkexec) : le dossier devient propriété de l'utilisateur courant."""
    user = os.environ.get("SUDO_USER") or os.environ.get("USER") or str(os.getuid())
    def _run():
        try:
            ok = subprocess.run(["pkexec", "chown", "-R", user, "--", path]).returncode == 0
        except OSError:
            ok = False
        GLib.idle_add(_fixed, app, path, ok)
    threading.Thread(target=_run, daemon=True).start()


def _fixed(app, path, ok):
    app._show_toast(t("widgets/notebook_launcher.py:fix_ok") if ok else t("widgets/notebook_launcher.py:fix_fail"))
    if ok: _start(app, path)
    return False


def _start(app, path, admin=False):
    q = shlex.quote(path)
    if admin:  # une seule autorisation (pkexec) ; serveur local protégé par son token, dossier d'exécution propre à root
        exe = shlex.quote(shutil.which("jupyter"))
        global_log(tf("widgets/notebook_launcher.py:log_start", path))
        return app.terminal_panel._run_custom_command_text(f"pkexec env JUPYTER_RUNTIME_DIR={shlex.quote(str(work_subdir("notebook", "runtime-root")))} {exe} notebook --allow-root --notebook-dir={q}")
    cmd = f"cd {q} && "
    rt = Path.home() / ".local/share/jupyter"
    if not os.access(rt if rt.exists() else rt.parent if rt.parent.exists() else Path.home(), os.W_OK):
        cmd += f"JUPYTER_RUNTIME_DIR={shlex.quote(str(work_subdir('notebook', 'runtime')))} "  # dossier d'exécution de Jupyter non inscriptible : repli dans le dossier de travail
    cmd += f"jupyter notebook --notebook-dir={q}"
    if os.geteuid() == 0 and app.terminal_panel._run_as_root:
        cmd += " --allow-root"  # Jupyter refuse de démarrer en root sans cet indicateur
    global_log(tf("widgets/notebook_launcher.py:log_start", path))
    app.terminal_panel._run_custom_command_text(cmd)
