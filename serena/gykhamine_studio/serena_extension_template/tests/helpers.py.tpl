"""Charge l'extension EXACTEMENT comme extensions.py (ExtensionHost._import) : dossier chargé comme paquet, imports relatifs possibles."""
import importlib.util
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
NOM = "gscode_ext_exemple"   # nom du module de test (l'hôte, lui, utilise « gscode_ext_<id> »)


def charger():
    for n in [n for n in sys.modules if n == NOM or n.startswith(NOM + ".")]:
        del sys.modules[n]
    spec = importlib.util.spec_from_file_location(NOM, RACINE / "extension.py", submodule_search_locations=[str(RACINE)])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[NOM] = mod
    spec.loader.exec_module(mod)
    return mod


class FauxStockage:
    def __init__(self, d=None):
        self.d = dict(d or {})

    def get(self, k, defaut=None):
        return self.d.get(k, defaut)

    def set(self, k, v):
        self.d[k] = v


class FausseAPI:
    """Enregistre ce que l'extension demande ; permet de rejouer événements, commandes et minuteries sans Serena."""
    CANCEL = object()
    version = 1

    def __init__(self, dossier=None, config=None, app=None, stockage=None):
        self.path = Path(dossier or RACINE)
        self.config = config or {"language": "fr"}
        self.app = app or type("App", (), {"project_root": None})()
        self.storage = stockage or FauxStockage()
        self.handlers, self.commandes, self.timers, self.toasts, self.logs, self.apres = [], {}, [], [], [], []

    def on(self, motif, cb):
        self.handlers.append((motif, cb))
        return lambda: None

    def add_command(self, cid, titre, cb, accel=None):
        self.commandes[cid] = (titre, cb, accel)
        return lambda: None

    def run_command(self, cid, *a):
        return self.commandes[cid][1](*a)

    def add_widget(self, zone, widget):
        return False

    def add_css(self, css):
        return lambda: None

    def conflicts(self):
        return []

    def timeout(self, ms, cb):
        self.timers.append((ms, cb))
        return lambda: None

    def run_async(self, work, on_done=None, on_error=None):   # synchrone dans les tests
        try:
            r = work()
        except Exception as e:
            return on_error and on_error(e)
        return on_done and on_done(r)

    def after(self, obj, nom, cb):
        self.apres.append((obj, nom, cb))
        return lambda: None

    def toast(self, texte):
        self.toasts.append(texte)

    def log(self, texte):
        self.logs.append(texte)

    def emettre(self, type_, data=None, ts=None):
        import fnmatch
        for motif, cb in self.handlers:
            if fnmatch.fnmatchcase(type_, motif):
                cb({"type": type_, "data": data or {}, "ts": ts})
