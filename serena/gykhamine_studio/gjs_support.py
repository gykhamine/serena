"""gjs_support — exploration GNOME (GObject Introspection) pour les extensions GNOME Shell (GJS).

Un seul point de vérité pour l'explorateur des dépendances, l'autocomplétion JavaScript et l'éditeur d'extensions :
les bibliothèques GObject installées (fichiers .typelib, dont celles privées de GNOME Shell : St, Shell, Meta, Clutter, Cogl)
et, pour chacune, les noms des objets et de leurs méthodes lus par introspection réelle (jamais une liste codée en dur).
Les noms vus par PyGObject sont ceux de GJS (snake_case). La lecture se fait dans un sous-processus : charger St/Meta/Clutter
dans l'interface GTK ferait planter l'application. Aucune dépendance nouvelle (gi est déjà requis par gscode).
"""
from __future__ import annotations

import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

_BASE = ("/usr/lib64/girepository-1.0", "/usr/lib/girepository-1.0", "/usr/lib/x86_64-linux-gnu/girepository-1.0",
         "/usr/lib/aarch64-linux-gnu/girepository-1.0")
_PRIVE = ("/usr/lib64/gnome-shell", "/usr/lib/gnome-shell", "/usr/lib/x86_64-linux-gnu/gnome-shell",
          "/usr/lib64/mutter-*", "/usr/lib/mutter-*", "/usr/lib/x86_64-linux-gnu/mutter-*")
_TYPELIB = re.compile(r"^(\w+)-([\d.]+)\.typelib$")
PRIORITE = ("GObject", "Gio", "GLib", "St", "Shell", "Meta", "Clutter", "Adw", "Gtk")   # GObject d'abord
MODULES_SHELL = (                                  # modules ESM de GNOME Shell (resource:///org/gnome/shell/…)
    "extensions/extension.js", "extensions/prefs.js", "ui/main.js", "ui/panelMenu.js", "ui/popupMenu.js",
    "ui/messageTray.js", "ui/modalDialog.js", "ui/quickSettings.js", "ui/slider.js", "ui/animation.js",
    "ui/lookingGlass.js", "misc/config.js", "misc/util.js", "misc/signals.js", "misc/fileUtils.js", "misc/extensionUtils.js")
_SCRIPT = (
    "import sys,json,inspect,gi\n"
    "gi.require_version(sys.argv[1],sys.argv[2])\n"
    "m=getattr(__import__('gi.repository',fromlist=[sys.argv[1]]),sys.argv[1])\n"
    "r={}\n"
    "for n in dir(m):\n"
    " if n.startswith('_'):continue\n"
    " try:o=getattr(m,n)\n"
    " except Exception:continue\n"
    " if inspect.ismodule(o):continue\n"
    " if inspect.isclass(o):\n"
    "  d={}\n"
    "  for x in dir(o):\n"
    "   if x.startswith('_'):continue\n"
    "   try:f=getattr(o,x)\n"
    "   except Exception:continue\n"
    "   if callable(f):d[x]=(getattr(f,'__doc__',None) or '')[:400]\n"
    "  r[n]=d\n"
    " else:r[n]=((getattr(o,'__doc__',None) or '')[:400] if callable(o) else 0)\n"
    "print(json.dumps(r))\n")
_CACHE: dict = {}


def _dossiers(prive: bool) -> list[str]:
    """Dossiers de typelibs : ceux du système et GI_TYPELIB_PATH, ou ceux, privés, de GNOME Shell et de Mutter."""
    if prive:
        return [d for p in _PRIVE for d in glob.glob(p) if os.path.isdir(d)]
    return [d for d in list(filter(None, os.environ.get("GI_TYPELIB_PATH", "").split(os.pathsep))) + list(_BASE) if os.path.isdir(d)]


def bibliotheques() -> dict:
    """{espace de noms: (version, privé)} : toutes les bibliothèques GObject installées (version la plus récente)."""
    if "bib" not in _CACHE:
        r: dict = {}
        for prive in (False, True):
            for d in _dossiers(prive):
                for f in os.listdir(d):
                    m = _TYPELIB.match(f)
                    if m:
                        cle = tuple(int(x) for x in m.group(2).split(".") if x.isdigit())
                        if m.group(1) not in r or cle > r[m.group(1)][2]:
                            r[m.group(1)] = (m.group(2), prive, cle)
        _CACHE["bib"] = {n: (v[0], v[1]) for n, v in r.items()}
    return _CACHE["bib"]


def noms() -> list[str]:
    """Espaces de noms triés : GObject et ses proches d'abord, puis l'ordre alphabétique."""
    b = bibliotheques()
    return [n for n in PRIORITE if n in b] + sorted(n for n in b if n not in PRIORITE)


def est_prive(ns: str) -> bool:
    """Bibliothèque privée de GNOME Shell/Mutter : jamais importable dans le processus de l'interface."""
    return bool(bibliotheques().get(ns, ("", False))[1])


def membres(ns: str) -> dict:
    """{nom: {méthode: signature} (classe) | signature (fonction) | 0 (constante)} de l'espace de noms, {} s'il ne se charge pas.
    La signature est celle de l'introspection : « nom(self, param:Type=défaut) -> retour » (voir parametres)."""
    if ns not in _CACHE:
        v = bibliotheques().get(ns)
        r: dict = {}
        if v:
            env = dict(os.environ)
            env["GI_TYPELIB_PATH"] = os.pathsep.join(_dossiers(True) + _dossiers(False))
            env["LD_LIBRARY_PATH"] = os.pathsep.join(_dossiers(True) + [env.get("LD_LIBRARY_PATH", "")])  # libst-14.so, libmutter…
            try:
                p = subprocess.run([sys.executable, "-c", _SCRIPT, ns, v[0]], capture_output=True, text=True, timeout=40, env=env)
                r = json.loads(p.stdout) if p.returncode == 0 else {}
            except Exception:
                r = {}
        _CACHE[ns] = r
    return _CACHE[ns]


def parametres(doc: str):
    """(paramètres, retour) d'une signature d'introspection « f(self, a:Type, b:Type=défaut) -> Retour » : paramètres =
    [(nom, type, défaut ou None)] sans self/cls ; ([], \"\") si la signature est absente ou illisible."""
    m = re.match(r"\s*[\w.]+\((.*?)\)\s*(?:->\s*(.*?))?\s*(?:\n|$)", doc or "", re.S)
    if not m:
        return [], ""
    out, depth, cur = [], 0, ""
    for c in m.group(1) + ",":
        depth += c in "([{<"
        depth -= c in ")]}>"
        if c == "," and depth <= 0:
            nom, _, reste = cur.strip().partition(":")
            typ, eg, defaut = reste.partition("=")
            if nom and nom not in ("self", "cls") and not nom.startswith(("*", "...")):
                out.append((nom.strip(), typ.strip(), defaut.strip() if eg else None))
            cur = ""
        else:
            cur += c
    return out, (m.group(2) or "").strip()


def version_shell() -> int:
    """Version majeure de GNOME Shell (0 si absent) : décide du format d'extension et de la session de test."""
    try:
        out = subprocess.run(["gnome-shell", "--version"], capture_output=True, text=True, timeout=5).stdout
        return int(re.search(r"(\d+)", out).group(1))
    except Exception:
        return 0


def uuid_projet(racine) -> str:
    """uuid du metadata.json à la racine du projet ouvert, \"\" si ce n'est pas une extension GNOME."""
    try:
        return str(json.loads(Path(racine, "metadata.json").read_text(encoding="utf-8"))["uuid"])
    except Exception:
        return ""
