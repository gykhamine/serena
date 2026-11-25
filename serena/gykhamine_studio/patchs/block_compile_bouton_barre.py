"""Bouton « Compiler » TOUJOURS VISIBLE dans la barre de l'éditeur de blocs (fichiers .py) :
choix de la cible (.so / binaire exécutable) + options Nuitka, tout en i18n. Les boutons de carte (visibles au
survol seulement) restent. Idempotent ; recompile avant d'écrire."""
import json, sys
from pathlib import Path
R = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
K = "widgets/block_compile_options.py:opt:"
TXT = {
    "bouton": ("Compiler", "Compile"),
    "bouton_tip": ("Compiler le fichier Python ouvert en .so ou en binaire exécutable (Nuitka), avec options",
                   "Compile the open Python file to a .so or an executable binary (Nuitka), with options"),
    "cible_so": ("Module .so", ".so module"),
    "cible_so_tip": ("Module importable, le .py reste en place", "Importable module, the .py stays in place"),
    "cible_exe": ("Binaire exécutable", "Executable binary"),
    "cible_exe_tip": ("Un seul fichier exécutable autonome (onefile)", "A single standalone executable file (onefile)"),
    "en_cours": ("Compilation en cours…", "Compiling…"),
}

def sub(s, old, new):
    if new in s: return s
    if s.count(old) != 1: raise SystemExit(f"motif trouvé {s.count(old)}x : {old[:80]}")
    return s.replace(old, new)

def rw(p, fn):
    o = p.read_text(encoding="utf-8"); n = fn(o)
    if n != o:
        compile(n, str(p), "exec"); p.write_text(n, encoding="utf-8")
    print(("modifié  " if n != o else "inchangé ") + str(p.relative_to(R)))

def p_opts(s):
    s = sub(s, "def demander_options(ancre: Gtk.Widget, exe: bool, on_run) -> None:",
               "def demander_options(ancre: Gtk.Widget, exe: bool, on_run, choisir_cible: bool = False) -> None:")
    s = sub(s, "    cases = {}\n", '''    cases = {}
    radios = {}
    if choisir_cible:   # bouton de la barre : le choix .so / binaire se fait ici
        r_so = Gtk.CheckButton(label=t(_K + "cible_so"), active=not _session.get("exe", False))
        r_exe = Gtk.CheckButton(label=t(_K + "cible_exe"), active=bool(_session.get("exe", False)))
        r_exe.set_group(r_so)
        r_so.set_tooltip_text(t(_K + "cible_so_tip")); r_exe.set_tooltip_text(t(_K + "cible_exe_tip"))
        box.append(r_so); box.append(r_exe); box.append(Gtk.Separator())
        radios = {"so": r_so, "exe": r_exe}
''')
    s = sub(s, '''        if exe and cle == "saute":
            continue''', '''        if exe and cle == "saute" and not choisir_cible:
            continue''')
    s = sub(s, "        opts = {k: c.get_active() for k, c in cases.items()}\n",
               "        opts = {k: c.get_active() for k, c in cases.items()}\n        if radios:\n            opts[\"exe\"] = radios[\"exe\"].get_active()\n")
    return s

def p_view(s):
    s = sub(s, "        self.btn_compiler = btn_compiler\n", '''        self.btn_compiler = btn_compiler
        # Compiler le .py ouvert (.so / binaire) : bouton icône + texte, visible tant qu'un fichier .py est ouvert
        _cb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        _cb.append(Gtk.Image.new_from_icon_name("applications-engineering-symbolic"))
        self._lbl_compile_py = Gtk.Label(label=t("widgets/block_compile_options.py:opt:bouton"))
        _cb.append(self._lbl_compile_py)
        self.btn_compile_py = Gtk.Button(child=_cb)
        self.btn_compile_py.set_tooltip_text(t("widgets/block_compile_options.py:opt:bouton_tip"))
        self.btn_compile_py.add_css_class("ctrl-btn-warn")
        self.btn_compile_py.connect("clicked", self._on_compile_py_clicked)
        self.btn_compile_py.set_visible(False)
        bar.append(self.btn_compile_py)
''')
    s = sub(s, '''        self.file_ext = ctx["file_ext"]\n''', '''        self.file_ext = ctx["file_ext"]\n        self._maj_btn_compile_py()\n''')
    s = sub(s, "        self.file_ext = path.suffix.lower().replace('.', '')\n",
               "        self.file_ext = path.suffix.lower().replace('.', '')\n        self._maj_btn_compile_py()\n")
    s = sub(s, "    def _open_c_compiler_for_block(self, block, exe=None, anchor=None):", '''    def _maj_btn_compile_py(self):
        b = getattr(self, "btn_compile_py", None)
        if b is not None:
            b.set_visible(bool(self.current_file) and (self.file_ext or "").lower() == "py")

    def _on_compile_py_clicked(self, btn):
        """Barre d'outils : options (cible .so/binaire + Nuitka) puis compilation du fichier .py ouvert."""
        from .block_compile_options import demander_options
        demander_options(btn, False, lambda o: self._compiler_py(bool(o.get("exe")), o), choisir_cible=True)

    def _compiler_py(self, exe, o):
        import importlib.util as iu
        from pathlib import Path
        from .block_compile_options import args_nuitka
        if not self.current_file:
            return
        sp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts", "compiler_vers_so.py")
        m = iu.module_from_spec(iu.spec_from_file_location("compiler_vers_so", sp)); m.__spec__.loader.exec_module(m)
        chemin = Path(self.current_file)
        if o.get("saute") and not exe and m.so_a_jour(chemin):
            return self.toast_cb(t("widgets/block_compile_options.py:opt:deja_a_jour"))
        strip = m.strip_disponible() if o.get("strip") else None
        self.toast_cb(t("widgets/block_compile_options.py:opt:en_cours"))
        run_async(lambda: m.compiler_un_fichier(chemin, sys.executable, 1, args_nuitka(o), True, strip, exe),
                  on_done=lambda r: self.toast_cb(r[2] if r[1] else r[2][-200:]), on_error=lambda e: self.toast_cb(str(e)))

    def _open_c_compiler_for_block(self, block, exe=None, anchor=None):''')
    return s

rw(R / "widgets/block_compile_options.py", p_opts)
rw(R / "widgets/block_editor_view.py", p_view)
for lang in ("fr", "en"):
    jp = R / "i18n_defaults" / f"{lang}.json"; d = json.loads(jp.read_text(encoding="utf-8"))
    for k, (fr, en) in TXT.items(): d.setdefault(K + k, fr if lang == "fr" else en)
    jp.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
print("json ok")
