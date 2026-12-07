"""Fumée de widgets/git_changes.py SANS GTK (faux Gtk/GLib/Pango) : affichage unifié et côte à côte, cases par ligne, commit de lignes choisies,
remisage. Ce que le faux ne dit pas (rendu réel, tailles) reste à voir sous GTK. python -m unittest tests.test_git_changes_sans_gtk"""
import importlib.util, os, subprocess, sys, tempfile, types, unittest
from pathlib import Path
from unittest.mock import MagicMock

_RACINE = Path(__file__).resolve().parents[1]


class _Meta(type):
    def __getattr__(cls, name):
        return MagicMock(name=name)


class W(metaclass=_Meta):
    """Faux widget : garde ses enfants, accepte n'importe quel appel."""
    def __init__(self, *a, **k):
        self.kids, self.kw, self._parent = [], k, None

    def append(self, c):
        self.kids.append(c)
        if isinstance(c, W):
            c._parent = self

    def remove(self, c):
        self.kids.remove(c)

    def get_first_child(self):
        return self.kids[0] if self.kids else None

    def get_parent(self):
        return self._parent

    def get_active(self):
        return bool(self.kw.get("active"))

    def set_active(self, v):
        self.kw["active"] = v

    def __getattr__(self, name):
        if name.startswith("__"):
            raise AttributeError(name)
        m = self.__dict__[name] = MagicMock(name=name)   # le même faux à chaque appel : on peut relire ses appels
        return m


class LB(W):
    def get_row_at_index(self, i):
        return self.kids[i] if 0 <= i < len(self.kids) else None

    def select_row(self, r):
        self.sel = r

    def get_selected_row(self):
        return getattr(self, "sel", None)


class Row(W):
    pass


class Img(W):
    def set_from_icon_name(self, n):
        self.icon = n

    def add_controller(self, g):
        self.gesture = g


class Tog(W):
    pass


class Gest(W):
    def connect(self, sig, fn, *a):
        self.fn = fn


class Buf:
    def __init__(self):
        self.t, self.tags = "", []

    def create_tag(self, *a, **k):
        pass

    def set_text(self, x):
        self.t, self.tags = x, []

    def get_end_iter(self):
        return Itr(self, len(self.t))

    def get_iter_at_offset(self, o):
        return Itr(self, o)

    def insert(self, it, text, *_):
        self.t = self.t[:it.o] + text + self.t[it.o:]

    def insert_with_tags_by_name(self, it, text, *tags):
        self.insert(it, text)

    def create_child_anchor(self, it):
        self.insert(it, "\ufffc")
        return object()

    def apply_tag_by_name(self, name, a, b):
        self.tags.append((name, a.o, b.o))


class Itr:
    def __init__(self, b, o):
        self.b, self.o = b, o

    def get_offset(self):
        return self.o


class View(W):
    def __init__(self, *a, buffer=None, **k):
        super().__init__(*a, **k)
        self.anch = []

    def add_child_at_anchor(self, img, anchor):
        self.anch.append(img)
        img._parent = self

    def remove(self, c):
        self.anch.remove(c)

    def create_pango_layout(self, s):
        return types.SimpleNamespace(get_pixel_size=lambda: (8 * len(s), 18))


def _charger():
    gtk = types.SimpleNamespace(**{"TextBuffer": Buf, "TextView": View, "Image": Img, "GestureClick": Gest, "ToggleButton": Tog, "ListBox": LB,
                                   "ListBoxRow": Row, "Dialog": W, "Box": W})
    class G(types.ModuleType):
        def __getattr__(self, n):
            return getattr(gtk, n) if hasattr(gtk, n) else W if n[0].isupper() else MagicMock()
    Gtk = G("Gtk")
    gi = types.ModuleType("gi"); gi.require_version = lambda *a: None
    rep = types.ModuleType("gi.repository")
    rep.Gtk, rep.Gdk, rep.Pango = Gtk, MagicMock(), MagicMock()
    rep.GLib = MagicMock(); rep.GLib.markup_escape_text = lambda s: s
    gi.repository = rep
    sys.modules.update({"gi": gi, "gi.repository": rep})
    pkg = types.ModuleType("fp"); pkg.__path__ = [str(_RACINE)]
    sub = types.ModuleType("fp.widgets"); sub.__path__ = [str(_RACINE / "widgets")]
    sys.modules.update({"fp": pkg, "fp.widgets": sub})
    for nom, attrs in (("fp.erreurs", {"signaler_erreur": lambda *a, **k: None, "journaliser_erreur": lambda *a, **k: None}),
                       ("fp.config", {"enable_window_controls": lambda *a, **k: None, "set_margins": lambda *a, **k: None, "work_subdir": lambda n: Path(tempfile.gettempdir())}),
                       ("fp.i18n", {"t": lambda k: k, "tf": lambda k, *a: k})):
        m = types.ModuleType(nom); m.__dict__.update(attrs); sys.modules[nom] = m
    for nom, f in (("fp.git_support", _RACINE / "git_support.py"), ("fp.widgets.git_changes", _RACINE / "widgets" / "git_changes.py")):
        sp = importlib.util.spec_from_file_location(nom, f)
        m = importlib.util.module_from_spec(sp); sys.modules[nom] = m; sp.loader.exec_module(m)
    return sys.modules["fp.widgets.git_changes"], sys.modules["fp.git_support"]


def _git(cwd, *a):
    subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"})


class Fumee(unittest.TestCase):
    def setUp(self):
        self.gc, self.gs = _charger()
        self._t = tempfile.TemporaryDirectory()
        self.d = self._t.name
        _git(self.d, "init", "-q", "-b", "main")
        Path(self.d, "g.txt").write_text("".join(f"l{i}\n" for i in range(1, 21)))
        _git(self.d, "add", "-A"); _git(self.d, "commit", "-q", "-m", "g")
        lignes = [f"l{i}\n" for i in range(1, 21)]
        lignes[1], lignes[17] = "DEUX l2\n", "DIX-HUIT\n"
        Path(self.d, "g.txt").write_text("".join(lignes))
        self.gc.GitChanges._bg = lambda me, fn, done=None: (done(fn()) if done else fn())   # tout dans le même fil
        panel = MagicMock(); panel.get_project_root.return_value = self.d
        self.ui = self.gc.open_git_changes(panel)
        self.ui.summary = types.SimpleNamespace(get_text=lambda: "partiel", set_text=lambda x: None)
        buf = types.SimpleNamespace(get_text=lambda *a: "", get_start_iter=lambda: 0, get_end_iter=lambda: 0, set_text=lambda x: None)
        self.ui.desc = types.SimpleNamespace(get_buffer=lambda: buf)

    def tearDown(self):
        self._t.cleanup()

    def test_unifie_cases_et_commit_de_lignes(self):
        ui = self.ui
        self.assertIsNotNone(ui._cur)
        self.assertTrue(ui._edit)
        self.assertIn("DEUX", ui.buf.t)
        self.assertTrue(any(n == "addw" for n, _a, _b in ui.buf.tags))            # mots changés surlignés
        self.assertEqual(len(ui._icons), len(ui._cur["hunks"]) + len(self.gs.changeable(ui._cur)))   # une case par bloc et par ligne modifiée
        self.assertTrue(all(i.icon == "checkbox-checked-symbolic" for _v, i, _k in ui._icons))      # nouveau fichier : tout coché
        premier = next(k for _v, i, k in ui._icons if len(k) == 1 and min(k)[0] == 0)               # une ligne du 1er bloc
        for k in [k for _v, _i, k in ui._icons if min(k)[0] == 1 or min(k)[0] == 2]:                # décocher les blocs 2 et 3 (cases de bloc)
            ui._set_sel(ui._sel_now() - k)
        self.assertIn("g.txt", ui.partial)
        self.assertEqual(ui.rows["g.txt"].cb.kw.get("active"), True)
        ui._commit()
        ouvert = self.gs.run("git", self.d, ["show", "HEAD:g.txt"])[1].splitlines()
        self.assertEqual((ouvert[1], ouvert[17]), ("DEUX l2", "l18"))
        self.assertNotIn("g.txt", ui.partial)
        self.assertEqual(Path(self.d, "g.txt").read_text().splitlines()[17], "DIX-HUIT")   # disque intact

    def test_grand_diff_cases_par_bloc_sans_limite(self):
        ui, gc = self.ui, self.gc
        ancien = (gc._MAX_COCHES, gc._MAX_LIGNES)
        gc._MAX_COCHES, gc._MAX_LIGNES = 1, 6   # beaucoup de lignes modifiées ET diff coupé à l'affichage
        try:
            ui._render(ui._cur)
            self.assertTrue(ui._edit and ui._coarse)                              # plus de « tout ou rien »
            self.assertTrue(all(len(k) > 1 or len(self.gs.changeable(ui._cur)) == 1 for _v, _i, k in ui._icons))   # blocs seulement
            bloc1 = next(k for _v, _i, k in ui._icons if min(k)[0] == 0)
            ui._set_sel(ui._sel_now() - bloc1)
            self.assertIn("g.txt", ui.partial)
            ui._commit()
        finally:
            gc._MAX_COCHES, gc._MAX_LIGNES = ancien
        ouvert = self.gs.run("git", self.d, ["show", "HEAD:g.txt"])[1].splitlines()
        self.assertEqual((ouvert[1], ouvert[17]), ("l2", "DIX-HUIT"))              # 1er bloc écarté, les autres validés

    def test_cote_a_cote_aligne(self):
        ui = self.ui
        ui.btn_split.kw["active"] = True
        ui._render(ui._cur)
        self.assertEqual(ui.bufL.t.count("\n"), ui.bufR.t.count("\n"))   # même nombre de lignes des deux côtés : alignés
        self.assertIn("DEUX", ui.bufR.t)
        self.assertNotIn("DEUX", ui.bufL.t)
        self.assertEqual(ui.diff_stack.set_visible_child_name.call_args[0][0], "split")
        g = [i for v, i, k in ui._icons if v is ui.viewL]
        self.assertTrue(g)                                                 # cases du côté « ancien » seulement pour les lignes « - » et les blocs
        keys = [k for v, i, k in ui._icons if len(k) == 1 and v is ui.viewR]
        self.assertTrue(keys)

    def test_historique_sans_cases(self):
        ui = self.ui
        d = ui._cur
        ui._cur_entry = None
        ui._render(d)
        self.assertFalse(ui._edit)
        self.assertEqual(ui._icons, [])

    def test_remisage(self):
        ui = self.ui
        ui._run_steps(self.gs.stash_steps("push", msg="essai"), "ok")
        self.assertEqual(self.gs.status("git", self.d)["files"], [])
        lst = self.gs.stash_list("git", self.d)
        ui._fill_stash(MagicMock(), lst)
        self.assertEqual(len(ui.stash_rows.kids), 1)


if __name__ == "__main__":
    unittest.main()
