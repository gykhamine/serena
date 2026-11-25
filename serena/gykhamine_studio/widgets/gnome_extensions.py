"""gnome_extensions — le bouton « Install » de extensions.gnome.org (sans connecteur navigateur) installe
l'extension pour tout le système : /usr/share/gnome-shell/extensions/<uuid> (un seul pkexec, ou direct si root)."""
from ..erreurs import journaliser_erreur, signaler_erreur
import json, os, re, shutil, subprocess, sys, tempfile, threading, zipfile
from pathlib import Path
from gi.repository import Gio, GLib
from ..i18n import t, tf

K = "widgets/gnome_extensions.py:"
DEST = "/usr/share/gnome-shell/extensions"
LOCAL = Path.home() / ".local/share/gnome-shell/extensions"
_UUID = re.compile(r"[\w+-][\w.@+-]*")
_PY = ("import sys,os,shutil,subprocess as s;d=sys.argv[1]\n"
       "for a in sys.argv[2:]:\n u,p=a.split('=',1);t=os.path.join(d,u);shutil.rmtree(t,ignore_errors=True);shutil.copytree(p,t)\n"
       " s.run(['chmod','-R','a+rX',t]);c=os.path.join(t,'schemas');os.path.isdir(c) and s.run(['glib-compile-schemas',c])")
_JS = ("(function(){var b=document.createElement('button');b.textContent=@B@;"
       "b.style.cssText='position:fixed;right:16px;bottom:16px;z-index:2147483647;padding:10px 16px;border:0;border-radius:8px;background:#3584e4;color:#fff;font:600 14px sans-serif;cursor:pointer;box-shadow:0 2px 8px #0006';"
       "function go(v){return fetch('/extension-info/?pk='+location.pathname.match(/\\/extension\\/(\\d+)/)[1]+v).then(function(r){return r.json()}).then(function(j){return j.download_url||''}).catch(function(){return ''})}"
       "b.onclick=function(){go('@V@').then(function(u){return u||go('')}).then(function(u){if(u)location.href=u;else alert(@E@)})};"
       "document.body.appendChild(b);setInterval(function(){b.style.display=/\\/extension\\/\\d+/.test(location.pathname)?'':'none'},700)})();")


def install_js() -> str:
    """Script injecté sur extensions.gnome.org : bouton flottant propre (le site n'a plus de bouton « Install » sans le connecteur
navigateur, seulement un interrupteur) sur chaque page /extension/<id>/ -> .shell-extension.zip de la version du Shell locale, sinon la dernière."""
    try:
        out = subprocess.run(["gnome-shell", "--version"], capture_output=True, text=True, timeout=5).stdout
        v = "&shell_version=" + re.search(r"(\d+)", out).group(1)
    except Exception:
        v = ""
    return _JS.replace("@V@", v).replace("@B@", json.dumps(t(K + "btn"))).replace("@E@", json.dumps(t(K + "js_erreur")))


def is_extension_zip(name) -> bool:
    return str(name or "").endswith(".shell-extension.zip")


def _uuid(meta):
    """uuid lu dans un metadata.json (str ou bytes), None s'il est absent, illisible ou invalide."""
    try:
        u = str(json.loads(meta)["uuid"])
        return u if _UUID.fullmatch(u) else None
    except Exception:
        return None


def _dir_sources(root):
    """[(uuid, dossier)] : extensions dépliées sous root, à n'importe quelle profondeur (la plus externe seulement)."""
    out = []
    for d, sub, files in os.walk(root, followlinks=True):
        u = _uuid(Path(d, "metadata.json").read_bytes()) if "metadata.json" in files else None
        if u:
            out.append((u, d))
            sub.clear()
    return out


def _stage_zip(zip_path, tmp):
    """Dézippe en espace utilisateur : l'extension peut être à la racine ou dans un ou plusieurs dossiers (zip GitHub)."""
    dst = tempfile.mkdtemp(dir=tmp)
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(dst)  # extractall neutralise déjà les chemins « .. » et absolus
    return _dir_sources(dst)


def collect(source, tmp):
    """source None = ~/.local ; fichier .zip ; dossier (extensions dépliées + tous ses .zip, sous-dossiers compris)."""
    src = Path(source) if source else LOCAL
    if src.is_file():
        return _stage_zip(src, tmp)
    pairs = _dir_sources(src) if src.is_dir() else []
    for z in sorted(src.rglob("*.zip")) if source and src.is_dir() else []:
        try:
            pairs += _stage_zip(z, tmp)
        except Exception:
            signaler_erreur()  # un zip illisible n'empêche pas les autres
    return pairs


def _install(pairs):
    """Un seul pkexec (ou direct si root) pour toutes les extensions. Retourne (ok, « uuid, uuid » ou message d'erreur)."""
    pairs = list(dict(pairs).items())
    if not pairs:
        return False, t(K + "aucune")
    cmd = [sys.executable, "-c", _PY, DEST] + [f"{u}={d}" for u, d in pairs]
    p = subprocess.run(cmd if os.geteuid() == 0 else ["pkexec"] + cmd, capture_output=True, text=True, timeout=900)
    return (True, ", ".join(u for u, _ in pairs)) if p.returncode == 0 else (False, (p.stderr or p.stdout).strip() or tf(K + "code_sortie", p.returncode))  # 126/127 = refus pkexec


def install_source(source=None):
    """Installe dans DEST. source : voir collect(). Depuis ~/.local c'est une migration : la copie locale est retirée
    (sinon elle masquerait celle du système). Retourne (ok, uuids ou message)."""
    try:
        with tempfile.TemporaryDirectory() as tmp:
            pairs = collect(source, tmp)
            ok, info = _install(pairs)
            if ok and not source:
                for _u, d in pairs:
                    os.unlink(d) if os.path.islink(d) else shutil.rmtree(d, ignore_errors=True)
            return ok, info
    except Exception as e:
        return False, str(e)


def zip_has_extension(path) -> bool:
    """Un zip quelconque (ex. « Download ZIP » de GitHub) qui contient une extension GNOME, où que ce soit."""
    try:
        with zipfile.ZipFile(path) as z:
            return any(n.endswith("metadata.json") and _uuid(z.read(n)) for n in z.namelist() if n.count("/") < 6)
    except Exception:
        return False


def install_zip(zip_path):
    return install_source(zip_path)


def _enable(uuid):
    """Ajoute l'extension à enabled-extensions (prise en compte au prochain démarrage du Shell)."""
    src = Gio.SettingsSchemaSource.get_default()
    if src is None or src.lookup("org.gnome.shell", True) is None:
        return
    s = Gio.Settings.new("org.gnome.shell")
    lst = list(s.get_strv("enabled-extensions"))
    if uuid not in lst:
        s.set_strv("enabled-extensions", lst + [uuid])


def install_async(zip_path, toast):
    """Installation hors du thread GTK (invite pkexec) puis notification ; le zip temporaire est supprimé."""
    def _done(ok, info):
        if ok:
            for u in info.split(", "):
                try:
                    _enable(u)
                except Exception:
                    signaler_erreur()
        toast(tf(K + ("ok" if ok else "echec"), info))
        Path(zip_path).unlink(missing_ok=True)
        return False

    def _work():
        GLib.idle_add(_done, *install_zip(zip_path))
    threading.Thread(target=_work, daemon=True).start()


def install_from(source, toast):
    """Bouton de maintenance : même installation, mais la source (zip, dossier) n'est jamais supprimée."""
    toast(t(K + "debut"))

    def _done(ok, info):
        for u in (info.split(", ") if ok else []):
            try:
                _enable(u)
            except Exception:
                signaler_erreur()
        toast(tf(K + ("ok" if ok else "echec"), info))
        return False

    threading.Thread(target=lambda: GLib.idle_add(_done, *install_source(source)), daemon=True).start()


def open_dialog(parent, toast):
    """Un choix : migrer ~/.local, installer un zip, ou installer tous les zips d'un dossier."""
    from gi.repository import Adw, Gtk
    d = Adw.MessageDialog(transient_for=parent, heading=t(K + "titre"), body=t(K + "corps"))
    for r in ("local", "zip", "dossier", "cancel"):
        d.add_response(r, t(K + "r_" + r))
    d.set_close_response("cancel")

    def _on_response(_d, r):
        if r == "local":
            return install_from(None, toast)
        if r not in ("zip", "dossier"):
            return
        fd = Gtk.FileDialog(title=t(K + "choix_" + r))
        if r == "zip":
            f = Gtk.FileFilter()
            f.set_name(t(K + "filtre_zip"))
            f.add_suffix("zip")
            fd.set_default_filter(f)

        def _picked(dlg, res):
            try:
                install_from((dlg.open_finish if r == "zip" else dlg.select_folder_finish)(res).get_path(), toast)
            except GLib.Error:
                journaliser_erreur()  # sélection annulée
        (fd.open if r == "zip" else fd.select_folder)(parent, None, _picked)

    d.connect("response", _on_response)
    d.present()
