"""gnome_look — une archive téléchargée sur gnome-look.org (famille pling/opendesktop) est reconnue d'après son contenu
puis installée pour tout le système : thèmes GTK/Shell (/usr/share/themes), icônes et curseurs (/usr/share/icons),
Plymouth, GRUB, SDDM. Confirmation avant toute copie ; « Installer et activer » règle aussi la configuration
(gsettings, plymouth-set-default-theme, GRUB_THEME, SDDM). Un seul pkexec (ou direct si root).
Un dossier déjà présent qui n'a pas été posé par ce module (pas de marqueur) n'est jamais remplacé."""
from ..erreurs import signaler_erreur
import json, os, re, shutil, subprocess, sys, tarfile, tempfile, threading, zipfile
from pathlib import Path
from urllib.parse import urlparse
import gi
gi.require_version("Adw", "1")
from gi.repository import Adw, Gio, GLib
from ..i18n import t, tf

K = "widgets/gnome_look.py:"
_HOTES = ("gnome-look.org", "pling.com", "opendesktop.org", "xfce-look.org")
_EXT = (".zip", ".tar.gz", ".tgz", ".tar.xz", ".txz", ".tar.bz2", ".tbz2", ".tar")
_NOM = re.compile(r"[\w][\w .@+-]*")
_MAX_OCTETS = 1 << 30  # 1 Gio décompressé au plus
_DEST = {"theme": "/usr/share/themes", "icons": "/usr/share/icons", "cursor": "/usr/share/icons",
         "plymouth": "/usr/share/plymouth/themes",
         "grub": "/boot/grub2/themes" if os.path.isdir("/boot/grub2") else "/boot/grub/themes", "sddm": "/usr/share/sddm/themes"}

# Exécuté en root (pkexec). Entrée : un JSON {"activate": bool, "items": [{kind, name, src, wrap}]}. Sortie : une ligne par fait.
_ROOT = r'''
import sys, os, json, shutil, subprocess as s
M = ".gykhamine-look"
B = {"theme": "/usr/share/themes", "icons": "/usr/share/icons", "cursor": "/usr/share/icons",
     "plymouth": "/usr/share/plymouth/themes", "sddm": "/usr/share/sddm/themes"}
G2 = os.path.isdir("/boot/grub2")
def run(*c):
    return s.run(c, capture_output=True, text=True)
def grub(name):
    p, th = "/etc/default/grub", "%s/%s/theme.txt" % ("/boot/grub2/themes" if G2 else "/boot/grub/themes", name)
    L = open(p).read().splitlines() if os.path.exists(p) else []
    if not os.path.exists(p + ".gykhamine.bak") and L:
        shutil.copy2(p, p + ".gykhamine.bak")
    N, ok = [], False
    for l in L:
        x = l.strip()
        if x.startswith("GRUB_THEME="):
            if not ok:
                N.append('GRUB_THEME="%s"' % th)
            ok = True
        elif x.startswith("GRUB_TERMINAL_OUTPUT=") and "console" in x:
            N.append("#" + l)
        else:
            N.append(l)
    if not ok:
        N.append('GRUB_THEME="%s"' % th)
    open(p + ".tmp", "w").write("\n".join(N) + "\n")
    os.replace(p + ".tmp", p)
    os.chmod(p, 0o644)
    cfg = "/boot/grub2/grub.cfg" if G2 else "/boot/grub/grub.cfg"
    for c in (["update-grub"], ["grub2-mkconfig", "-o", cfg], ["grub-mkconfig", "-o", cfg]):
        if shutil.which(c[0]):
            r = run(*c)
            return "ACTIF grub " + name if r.returncode == 0 else "ECHEC grub " + (r.stderr or r.stdout).strip()[-200:]
    return "NOTE grub_absent"
P = json.loads(sys.argv[1])
for it in P["items"]:
    k, name, src = it["kind"], it["name"], it["src"]
    base = B.get(k) or ("/boot/grub2/themes" if G2 else "/boot/grub/themes")
    dst = os.path.join(base, name)
    if os.path.exists(dst) and not os.path.exists(os.path.join(dst, M)):
        print("EXISTE " + name)
        continue
    try:
        shutil.rmtree(dst, ignore_errors=True)
        os.makedirs(base, exist_ok=True)
        shutil.copytree(src, os.path.join(dst, it["wrap"]) if it["wrap"] else dst, symlinks=True)
        open(os.path.join(dst, M), "w").close()
        run("chmod", "-R", "u+rwX,go+rX,go-w", dst)
        if k == "icons" and shutil.which("gtk-update-icon-cache"):
            run("gtk-update-icon-cache", "-f", "-t", dst)
        print("OK " + name)
        if not P["activate"]:
            continue
        if k == "plymouth":
            if shutil.which("plymouth-set-default-theme"):
                r = run("plymouth-set-default-theme", "-R", name)
                print("ACTIF plymouth " + name if r.returncode == 0 else "ECHEC plymouth " + (r.stderr or r.stdout).strip()[-200:])
            else:
                print("NOTE plymouth_absent")
        elif k == "grub":
            print(grub(name))
        elif k == "sddm":
            if shutil.which("sddm"):
                os.makedirs("/etc/sddm.conf.d", exist_ok=True)
                open("/etc/sddm.conf.d/gykhamine-theme.conf", "w").write("[Theme]\nCurrent=%s\n" % name)
            else:
                print("NOTE sddm_absent")
    except Exception as e:
        print("ECHEC " + name + " " + str(e))
'''


def is_look_download(page_uri, file_uri, name) -> bool:
    """Archive (zip/tar) téléchargée depuis une page ou une adresse de la famille gnome-look."""
    if not str(name or "").lower().endswith(_EXT):
        return False
    for u in (page_uri, file_uri):
        h = (urlparse(str(u or "")).hostname or "").lower()
        if any(h == d or h.endswith("." + d) for d in _HOTES):
            return True
    return False


def _extraire(archive, dest):
    """Décompresse sans jamais sortir de dest (filtre « data » pour tar : liens externes et chemins absolus refusés)."""
    a = str(archive)
    if zipfile.is_zipfile(a):
        with zipfile.ZipFile(a) as z:
            if sum(i.file_size for i in z.infolist()) > _MAX_OCTETS:
                raise ValueError("taille")
            z.extractall(dest)
    else:
        with tarfile.open(a) as tf_:
            if sum(m.size for m in tf_.getmembers()) > _MAX_OCTETS:
                raise ValueError("taille")
            tf_.extractall(dest, filter="data")


def _lire_index(d):
    try:
        return (d / "index.theme").read_text(errors="replace", encoding="utf-8")
    except Exception:
        return ""


def reconnaitre(racine, defaut):
    """Parcourt l'arborescence décompressée (defaut = nom de l'archive, pour un thème posé à la racine).
    Retourne [{kind, name, src, wrap}] (au plus 20 éléments)."""
    out = []
    for cur, dirs, files in os.walk(racine):
        d, nom, kind, wrap = Path(cur), Path(cur).name, None, ""
        idx = _lire_index(d) if "index.theme" in files else ""
        if any(f.endswith(".plymouth") for f in files):
            kind, nom = "plymouth", next(f for f in files if f.endswith(".plymouth"))[:-9]
        elif "theme.txt" in files:
            kind = "grub"
        elif "metadata.desktop" in files and "Main.qml" in files:
            kind = "sddm"
        elif "[Icon Theme]" in idx and "Directories=" in idx:
            kind = "icons"
        elif "[Icon Theme]" in idx and "cursors" in dirs:
            kind = "cursor"
        elif any(s in dirs for s in ("gtk-3.0", "gtk-4.0", "gnome-shell", "metacity-1")):
            kind = "theme"
        elif "gnome-shell.css" in files:
            kind, wrap = "theme", "gnome-shell"
        if kind is None:
            continue
        nom = defaut if d == Path(racine) and kind != "plymouth" else nom
        dirs[:] = []  # un thème trouvé : on ne descend pas dedans
        if _NOM.fullmatch(nom) and len(out) < 20:
            out.append({"kind": kind, "name": nom, "src": str(d), "wrap": wrap})
    return out


def _nettoyer(archive, tmp):
    shutil.rmtree(tmp, ignore_errors=True)
    Path(archive).unlink(missing_ok=True)
    if Path(archive).parent.name.startswith("gs_look_"):
        shutil.rmtree(Path(archive).parent, ignore_errors=True)


def _installer(items, activer):
    """Lance le script root. Retourne (ok, sortie ou message d'erreur)."""
    cmd = [sys.executable, "-c", _ROOT, json.dumps({"activate": activer, "items": items})]
    try:
        p = subprocess.run(cmd if os.geteuid() == 0 else ["pkexec"] + cmd, capture_output=True, text=True, timeout=900)
    except Exception as e:
        return False, str(e)
    return (True, p.stdout) if p.returncode == 0 else (False, (p.stderr or p.stdout).strip() or f"code {p.returncode}")


def _activer_session(items):
    """Thème GTK/Shell, icônes, curseurs : réglages gsettings de la session (même garde que gnome_extensions._enable)."""
    src = Gio.SettingsSchemaSource.get_default()
    if src is None:
        return
    cles = {"theme": ("org.gnome.desktop.interface", "gtk-theme"), "icons": ("org.gnome.desktop.interface", "icon-theme"),
            "cursor": ("org.gnome.desktop.interface", "cursor-theme")}
    for it in items:
        if it["kind"] in cles and src.lookup(cles[it["kind"]][0], True) is not None:
            Gio.Settings.new(cles[it["kind"]][0]).set_string(cles[it["kind"]][1], it["name"])
        if it["kind"] == "theme" and src.lookup("org.gnome.shell.extensions.user-theme", True) is not None \
                and ((Path("/usr/share/themes") / it["name"] / "gnome-shell").is_dir()):
            Gio.Settings.new("org.gnome.shell.extensions.user-theme").set_string("name", it["name"])


def _resume(sortie):
    """Transforme les lignes du script root en phrases (catalogue i18n)."""
    ok, existe, echec, notes = [], [], [], []
    for l in sortie.splitlines():
        tete, _, reste = l.partition(" ")
        {"OK": ok, "EXISTE": existe, "ECHEC": echec, "NOTE": notes}.get(tete, []).append(reste)
    msg = []
    if ok:
        msg.append(tf(K + "ok", ", ".join(ok)))
    if existe:
        msg.append(tf(K + "existe", ", ".join(existe)))
    if echec:
        msg.append(tf(K + "echec", " ; ".join(echec)))
    msg += [t(K + "note_" + n) for n in notes if n in ("plymouth_absent", "sddm_absent", "grub_absent")]
    return " — ".join(msg)


def handle_async(archive, parent, toast, fallback_dir):
    """Archive téléchargée : reconnaissance (thread), confirmation, installation (thread), notification.
    Archive non reconnue : elle est rangée dans fallback_dir (le dossier Téléchargements), rien n'est perdu."""
    archive = Path(archive)
    if not archive.exists():  # téléchargement échoué (WebKit émet « finished » après « failed »)
        return
    tmp = tempfile.mkdtemp(prefix="gs_look_x_")

    def _fin_install(ok, info, items, activer):
        if ok and activer:
            try:
                _activer_session(items)
            except Exception:
                signaler_erreur()
        toast(_resume(info) if ok else tf(K + "echec", info))
        _nettoyer(archive, tmp)
        return False

    def _reponse(_dlg, rep, items):
        if rep not in ("seul", "actif"):
            _nettoyer(archive, tmp)
            return
        threading.Thread(target=lambda: GLib.idle_add(_fin_install, *_installer(items, rep == "actif"), items, rep == "actif"),
                         daemon=True).start()

    def _demander(items):
        if not items:
            try:
                dest = Path(fallback_dir) / archive.name
                dest.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(str(archive), str(dest))
                toast(tf(K + "inconnu", archive.name, str(dest)))
            except Exception as e:
                toast(tf(K + "echec", str(e)))
            _nettoyer(archive, tmp)
            return False
        lignes = "\n".join(tf(K + "ligne", t(K + "kind_" + i["kind"]), i["name"], _DEST[i["kind"]]) for i in items)
        avert = t(K + "avert_activation") if any(i["kind"] in ("plymouth", "grub", "sddm") for i in items) else ""
        dlg = Adw.MessageDialog(transient_for=parent, heading=t(K + "titre"), body=tf(K + "corps", lignes, avert))
        dlg.add_response("cancel", t(K + "annuler"))
        dlg.add_response("seul", t(K + "seul"))
        dlg.add_response("actif", t(K + "actif"))
        dlg.set_response_appearance("actif", Adw.ResponseAppearance.SUGGESTED)
        dlg.set_default_response("cancel")
        dlg.set_close_response("cancel")
        dlg.connect("response", _reponse, items)
        dlg.present()
        return False

    def _analyse():
        try:
            _extraire(archive, tmp)
            items = reconnaitre(tmp, re.sub(r"(\.tar)?\.[a-z0-9]+$", "", archive.name, flags=re.I))
        except Exception:
            items = []
        GLib.idle_add(_demander, items)

    threading.Thread(target=_analyse, daemon=True).start()
