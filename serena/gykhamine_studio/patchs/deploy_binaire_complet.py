#!/usr/bin/env python3
"""Déployer : option « Binaire complet » — tout le projet (Django, ou dossier de fichiers Python) compilé en UN exécutable
avec ses dépendances (Nuitka --onefile) ou en dossier autonome (--standalone). Modifie scripts/compiler_vers_so.py,
widgets/deploy_compile_dialog.py et i18n_defaults/{fr,en}.json. Idempotent. Usage : python3 patchs/deploy_binaire_complet.py [--simuler]"""
import ast, json, sys
from pathlib import Path

RACINE = Path(__file__).resolve().parent.parent
K = "widgets/deploy_compile_dialog.py:deploy:"

# ── scripts/compiler_vers_so.py ────────────────────────────────────────────
SCRIPT = "scripts/compiler_vers_so.py"
FONCTIONS = '''
# --------------------------------------------------------------------------
# Binaire complet : tout le projet en UN exécutable (Nuitka --onefile) ou en dossier autonome (--standalone)
# --------------------------------------------------------------------------
ENTREES_BINAIRE = ("manage.py", "main.py", "__main__.py", "app.py", "run.py")   # points d'entrée cherchés à la racine, dans cet ordre
DONNEES_PAR_DEFAUT = {"templates", "static", "staticfiles", "locale", "fixtures", "assets", "data"}   # dossiers de données de 1er niveau embarqués


def args_nuitka_communs(args) -> list[str]:
    """Durcissement (LTO, docstrings) + arguments Nuitka libres : le même pour les .so et pour le binaire complet."""
    a = [] if args.no_lto else ["--lto=yes"]
    if not args.keep_docstrings:
        a.append("--python-flag=no_docstrings")
    return a + args.nuitka_arg


def entree_binaire(racine: Path, choisie: str = "") -> Path | None:
    """Point d'entrée du binaire : celui choisi (à l'intérieur du projet), sinon le premier connu à la racine."""
    if choisie:
        p = (racine / choisie).resolve()
        return p if p.is_file() and racine in p.parents else None
    return next((racine / n for n in ENTREES_BINAIRE if (racine / n).is_file()), None)


def paquets_projet(racine: Path) -> list[str]:
    """Paquets Python de 1er niveau du projet (dossier avec __init__.py) : tous embarqués, importés ou non."""
    return sorted(d.name for d in racine.iterdir()
                  if d.is_dir() and not doit_ignorer_dossier(d.name) and d.name.isidentifier() and (d / "__init__.py").is_file())


def modules_dynamiques_django(racine: Path, entree: Path) -> set[str]:
    """Django importe applications, intergiciels et classes par leur NOM (chaîne de caractères) : Nuitka ne les voit pas.
    On lit le fichier de réglages (DJANGO_SETTINGS_MODULE de manage.py) et on rend les paquets installés qu'il nomme."""
    m = re.search(r"DJANGO_SETTINGS_MODULE['\\"],\\s*['\\"]([\\w.]+)['\\"]", entree.read_text(encoding="utf-8", errors="replace"))
    if not m:
        return set()
    base = racine / m.group(1).replace(".", "/")
    fichier = base.with_suffix(".py") if base.with_suffix(".py").is_file() else base / "__init__.py"
    if not fichier.is_file():
        return set()
    noms = {x.split(".")[0] for x in re.findall(r"['\\"]([A-Za-z_]\\w*(?:\\.\\w+)+)['\\"]", fichier.read_text(encoding="utf-8", errors="replace"))}
    trouves = set()
    for n in noms - set(sys.stdlib_module_names) - {"django"}:
        try:
            if importlib.util.find_spec(n):
                trouves.add(n)
        except (ImportError, ValueError):   # nom qui n'est pas un module (adresse, extension…) : ignoré
            continue
    return trouves


def commande_binaire(racine: Path, entree: Path, tmp: Path, nom: str, args) -> list[str]:
    """Ligne de commande Nuitka du binaire complet. Un projet Django (entrée manage.py) embarque Django en entier et les paquets de ses réglages."""
    cmd = [args.python, "-m", "nuitka", "--standalone" if args.binaire_dossier else "--onefile", "--remove-output",
           f"--jobs={args.jobs}", f"--output-dir={tmp}", f"--output-filename={nom}"]
    paquets = set(paquets_projet(racine))
    if entree.name == "manage.py":
        paquets |= {"django"} | modules_dynamiques_django(racine, entree)
    for p in sorted(paquets):
        cmd += [f"--include-package={p}", f"--include-package-data={p}"]
    cmd += [f"--include-module={f.stem}" for f in sorted(racine.glob("*.py"))
            if f != entree and f.stem.isidentifier() and not f.stem.startswith("test") and f.stem not in ("setup", "conftest")]
    cmd += [f"--include-data-dir={racine / d.name}={d.name}" for d in sorted(racine.iterdir()) if d.is_dir() and d.name in DONNEES_PAR_DEFAUT]
    return cmd + args_nuitka_communs(args) + [str(entree)]


def construire_binaire_complet(racine: Path, sortie: Path, args) -> int:
    """Compile TOUT le projet à partir de son point d'entrée et livre l'exécutable (ou le dossier autonome) dans `sortie`.
    Le projet source n'est jamais modifié : Nuitka travaille dans un dossier temporaire (TMPDIR = dossier de travail)."""
    entree = entree_binaire(racine, args.binaire_entree)
    if entree is None:
        evt("err_bin_entree")
        return 2
    if subprocess.run([args.python, "-m", "nuitka", "--version"], capture_output=True, text=True).returncode != 0:
        evt("err_nuitka")
        return 3
    nom = args.binaire_nom or racine.name
    evt("bin_debut", entree.relative_to(racine), "v_dossier" if args.binaire_dossier else "v_unique")
    tmp = Path(tempfile.mkdtemp(prefix="gy_bin_"))
    try:
        cmd = commande_binaire(racine, entree, tmp, nom, args)
        inclus = [c.split("=", 1)[1] for c in cmd if c.startswith("--include-package=")]
        evt("bin_inclus", len(inclus), ", ".join(inclus) or "-", sum(c.startswith("--include-data-dir=") for c in cmd))
        code = subprocess.run(cmd, cwd=str(racine)).returncode   # sortie de Nuitka lue en direct par l'appelant
        produit = tmp / f"{entree.stem}.dist" if args.binaire_dossier else tmp / nom
        if code != 0:
            evt("err_bin_echec", code)
            return 2
        if not ((produit / nom).is_file() if args.binaire_dossier else produit.is_file()):   # vérification finale : le binaire existe
            evt("err_bin_absent")
            return 2
        sortie.mkdir(parents=True, exist_ok=True)
        final, n = sortie / nom, 0
        while final.exists():   # jamais d'écrasement d'un binaire déjà livré
            n += 1
            final = sortie / f"{nom}_{n}"
        shutil.move(str(produit), str(final))
        evt("bin_pret", final / nom if args.binaire_dossier else final)
        return 0
    finally:
        try:
            shutil.rmtree(tmp)
        except OSError as exc:
            print(exc, file=sys.stderr)

'''
MSG = '''    "bin_debut": "Binaire complet : point d'entrée « {0} », mode {1}.",
    "v_unique": "un seul fichier",
    "v_dossier": "dossier avec ses dépendances",
    "bin_inclus": "Inclus : {0} paquet(s) ({1}), {2} dossier(s) de données.",
    "bin_pret": "Binaire livré : {0}",
    "err_bin_entree": "Erreur : aucun point d'entrée (manage.py, main.py, __main__.py, app.py, run.py) ou point d'entrée choisi introuvable dans le projet.",
    "err_bin_echec": "Erreur : la compilation du binaire a échoué (code {0}).",
    "err_bin_absent": "Erreur : Nuitka a terminé mais le binaire est introuvable.",
'''
EDITS_SCRIPT = [
    ("import hashlib\nimport json\n", "import hashlib\nimport importlib.util\nimport json\n", "import importlib.util"),
    ("import sys\nimport time\nimport zipfile\n", "import sys\nimport tempfile\nimport time\nimport zipfile\n", "import tempfile"),
    ("\n\n# --------------------------------------------------------------------------\n# Cache de déploiement : signature",
     "\n" + FONCTIONS + "\n# --------------------------------------------------------------------------\n# Cache de déploiement : signature", "def construire_binaire_complet"),
    ('_MSG_EVT = {   # texte français (usage en ligne de commande) ; le dialogue GTK reçoit le code et le traduit (i18n)\n',
     '_MSG_EVT = {   # texte français (usage en ligne de commande) ; le dialogue GTK reçoit le code et le traduit (i18n)\n' + MSG, '"bin_debut":'),
    ('    parser.add_argument("--etat-json", action="store_true",',
     '    parser.add_argument("--binaire-complet", action="store_true",\n'
     '                         help="Compile TOUT le projet en un exécutable avec ses dépendances (Nuitka --onefile) à partir de son point d\'entrée, "\n'
     '                              "livré dans --output-dir. Django (manage.py) : Django et les paquets de ses réglages sont embarqués.")\n'
     '    parser.add_argument("--binaire-dossier", action="store_true",\n'
     '                         help="Avec --binaire-complet : dossier autonome (Nuitka --standalone) au lieu d\'un seul fichier.")\n'
     '    parser.add_argument("--binaire-entree", default="",\n'
     '                         help="Avec --binaire-complet : point d\'entrée relatif à la racine (défaut : manage.py, main.py, __main__.py, app.py ou run.py).")\n'
     '    parser.add_argument("--binaire-nom", default="",\n'
     '                         help="Avec --binaire-complet : nom du binaire (défaut : nom du projet).")\n'
     '    parser.add_argument("--etat-json", action="store_true",', '"--binaire-complet"'),
    ('    if sortie == racine:\n        evt("err_sortie_identique")\n        return 2\n',
     '    if sortie == racine:\n        evt("err_sortie_identique")\n        return 2\n'
     '    if args.binaire_complet:\n        return construire_binaire_complet(racine, sortie, args)\n', "construire_binaire_complet(racine, sortie, args)"),
    ('    args_durcissement = []\n    if not args.no_lto:\n        args_durcissement.append("--lto=yes")\n'
     '    if not args.keep_docstrings:\n        args_durcissement.append("--python-flag=no_docstrings")\n'
     '    args_nuitka_combines = args_durcissement + args.nuitka_arg\n',
     '    args_nuitka_combines = args_nuitka_communs(args)\n', "args_nuitka_combines = args_nuitka_communs(args)"),
    # bug trouvé : en ligne de commande (sans GY_EVT), les valeurs « v_on », « v_oui »… s'affichaient telles quelles
    ('        print(_MSG_EVT[code].format(*a), file=flux, flush=True)\n',
     '        print(_MSG_EVT[code].format(*[_MSG_EVT.get(x, x) if str(x).startswith("v_") else x for x in a]), file=flux, flush=True)\n', 'if str(x).startswith("v_")'),
    # annulation : SIGTERM laisse le « finally » nettoyer le dossier temporaire de Nuitka
    ("import shutil\nimport subprocess\nimport sys\nimport tempfile\n", "import shutil\nimport signal\nimport subprocess\nimport sys\nimport tempfile\n", "\nimport signal\n"),
    ('    tmp = Path(tempfile.mkdtemp(prefix="gy_bin_"))\n    try:\n        cmd = commande_binaire',
     '    tmp = Path(tempfile.mkdtemp(prefix="gy_bin_"))\n    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))   # annulation : le « finally » ci-dessous nettoie\n    try:\n        cmd = commande_binaire', "signal.signal(signal.SIGTERM"),
]

# ── widgets/deploy_compile_dialog.py ───────────────────────────────────────
DIALOG = "widgets/deploy_compile_dialog.py"
OPTIONS_UI = '''
        # Options du binaire complet (visibles seulement dans ce mode) : tout le projet en un exécutable avec ses dépendances.
        self.bin_entree = Gtk.Entry(placeholder_text=t(_K + "bin_entree_ph"), tooltip_text=t(_K + "bin_entree_tip"))
        self.bin_nom = Gtk.Entry(placeholder_text=t(_K + "bin_nom_ph"))
        self.bin_unique = Gtk.CheckButton(label=t(_K + "bin_unique"), tooltip_text=t(_K + "bin_unique_tip"), active=True)
        self.bin_lto = Gtk.CheckButton(label=t(_K + "bin_lto"))
        self.bin_docs = Gtk.CheckButton(label=t(_K + "bin_docs"), tooltip_text=t(_K + "bin_docs_tip"))
        self.bin_extra = Gtk.Entry(placeholder_text=t(_K + "bin_extra_ph"), tooltip_text=t(_K + "bin_extra_tip"))
        opts = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        set_margins(opts, 8)
        for w in (self.bin_entree, self.bin_nom, self.bin_unique, self.bin_lto, self.bin_docs, self.bin_extra):
            opts.append(w)
        self.bin_exp = Gtk.Expander(label=t(_K + "bin_options"), expanded=True, visible=False)
        self.bin_exp.set_child(opts)
        root.append(self.bin_exp)
'''
METHODES = '''
    def _binaire(self) -> bool:
        return self.mode_binaire.get_active()

    def _direct(self) -> bool:
        """Sortie sans zip ni cache : projet compilé en dossier, ou binaire complet, directement dans le dossier de travail."""
        return self.mode_dossier.get_active() or self.mode_binaire.get_active()

    def _args_binaire(self) -> list[str] | None:
        """Arguments du mode binaire complet, lus ICI (fil principal) : jamais un widget depuis le thread de compilation."""
        a = ["--binaire-complet"]
        if not self.bin_unique.get_active():
            a.append("--binaire-dossier")
        if not self.bin_lto.get_active():
            a.append("--no-lto")
        if not self.bin_docs.get_active():
            a.append("--keep-docstrings")
        for opt, champ in (("--binaire-entree", self.bin_entree), ("--binaire-nom", self.bin_nom)):
            if champ.get_text().strip():
                a += [opt, champ.get_text().strip()]
        try:
            for x in shlex.split(self.bin_extra.get_text()):
                a += ["--nuitka-arg", x]
        except ValueError:
            self._log(t(_K + "extra_invalide"))
            return None
        return a
'''
EDITS_DIALOG = [
    ("import re\nimport shutil\n", "import re\nimport shlex\nimport shutil\n", "import shlex"),
    ("        self._dossier_pret: Path | None = None\n\n        root =",
     "        self._dossier_pret: Path | None = None\n        self._bin_pret: Path | None = None        # binaire complet livré (événement « bin_pret » du script)\n"
     "        self._args_bin: list[str] = []\n        self._pulse = 0                            # animation de la barre pendant un binaire complet (durée inconnue)\n\n        root =", "self._bin_pret: Path | None = None"),
    ('        mode_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)\n',
     '        mode_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)\n', "mode_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL"),
    ('        mode_box.append(self.mode_zip); mode_box.append(self.mode_dossier)\n        root.append(mode_box)\n',
     '        self.mode_binaire = Gtk.CheckButton(label=t(_K + "mode_binaire"), group=self.mode_zip, tooltip_text=t(_K + "mode_binaire_tip"))\n'
     '        self.mode_binaire.connect("toggled", self._on_mode)\n'
     '        mode_box.append(self.mode_zip); mode_box.append(self.mode_dossier); mode_box.append(self.mode_binaire)\n        root.append(mode_box)\n' + OPTIONS_UI,
     "self.mode_binaire = Gtk.CheckButton"),
    ('    def _dossier(self) -> bool:\n        return self.mode_dossier.get_active()\n',
     '    def _dossier(self) -> bool:\n        return self.mode_dossier.get_active()\n' + METHODES, "def _direct(self)"),
    ('            self._dest_dir = _work_root() if self._dossier() else self.project_root.parent\n',
     '            self._dest_dir = _work_root() if self._direct() else self.project_root.parent\n', "_work_root() if self._direct()"),
    ('t(_K + "dest_dossier_label") if self._dossier() else',
     't(_K + "dest_dossier_label") if self._direct() else', 'dest_dossier_label") if self._direct()'),
    ('        self._maj_bouton()\n\n    # ── Choix du dossier de destination du .zip',
     '        self.bin_exp.set_visible(self._binaire())\n        self._maj_bouton()\n\n    # ── Choix du dossier de destination du .zip', "self.bin_exp.set_visible(self._binaire())"),
    ('        a_faire = self._dossier() or self._etat.get("mode") == "complet"',
     '        a_faire = self._direct() or self._etat.get("mode") == "complet"', "a_faire = self._direct()"),
    ('(self._dossier() or bool(self._etat)) and a_faire', '(self._direct() or bool(self._etat)) and a_faire', "(self._direct() or bool(self._etat))"),
    ('        self._dossier_pret = None\n        if self._dossier():   # projet compilé directement dans <dossier de travail>/<nom>_so : jamais à l\'intérieur du projet source\n'
     '            cible = self._dest_dir / f"{self.project_root.name}_so"\n',
     '        self._dossier_pret = None\n        self._bin_pret = None\n'
     '        if self._direct():   # projet compilé en dossier (<dossier de travail>/<nom>_so) ou binaire complet : jamais à l\'intérieur du projet source\n'
     '            cible = self._dest_dir if self._binaire() else self._dest_dir / f"{self.project_root.name}_so"\n', "self._bin_pret = None\n        if self._direct()"),
    ('            self._cible_dossier = cible\n        self._en_cours = True\n',
     '            self._cible_dossier = cible\n'
     '        self._args_bin = []\n'
     '        if self._binaire():\n            self._args_bin = self._args_binaire()\n            if self._args_bin is None:\n                self._args_bin = []\n                return\n'
     '        self._en_cours = True\n', "self._args_bin = self._args_binaire()"),
    ('        for w in (self.btn_zip, self.btn_zip_clear, self.btn_add_file, self.mode_zip, self.mode_dossier):\n            w.set_sensitive(False)\n',
     '        for w in (self.btn_zip, self.btn_zip_clear, self.btn_add_file, self.mode_zip, self.mode_dossier, self.mode_binaire, self.bin_exp):\n            w.set_sensitive(False)\n', "self.mode_binaire, self.bin_exp):"),
    ('        self._log(tf("widgets/deploy_compile_dialog.py:142:17", self.project_root.name))\n',
     '        self._log(tf("widgets/deploy_compile_dialog.py:142:17", self.project_root.name))\n'
     '        if self._binaire():   # durée inconnue : la barre s\'anime jusqu\'à la fin\n'
     '            self._pulse = GLib.timeout_add(300, lambda: (self.progress.pulse(), True)[1])\n', "self._pulse = GLib.timeout_add"),
    ('            cmd += ["--output-dir", str(self._cible_dossier)]\n',
     '            cmd += ["--output-dir", str(self._cible_dossier), *self._args_bin]\n', "*self._args_bin]"),
    ('        elif code == "durcissement":\n', '        elif code in ("durcissement", "bin_debut"):\n', 'code in ("durcissement", "bin_debut")'),
    ('        if code == "a_compiler" and args:\n            self._total_a_compiler = int(args[0])\n',
     '        if code == "bin_pret":\n            self._bin_pret = Path(args[0])\n'
     '        if code == "a_compiler" and args:\n            self._total_a_compiler = int(args[0])\n', 'if code == "bin_pret"'),
    ('        self._en_cours = False\n        self.mode_zip.set_sensitive(True); self.mode_dossier.set_sensitive(True)\n',
     '        self._en_cours = False\n        if self._pulse:\n            GLib.source_remove(self._pulse)\n            self._pulse = 0\n'
     '        self.mode_zip.set_sensitive(True); self.mode_dossier.set_sensitive(True)\n        self.mode_binaire.set_sensitive(True); self.bin_exp.set_sensitive(True)\n', "self.mode_binaire.set_sensitive(True)"),
    ('        if self._cible_dossier:   # sortie dossier : le projet compilé est déjà en place\n',
     '        if self._binaire():   # binaire complet : livré par le script (événement « bin_pret »), rien d\'autre à finaliser\n'
     '            if not self._bin_pret:\n                self._log(t("widgets/deploy_compile_dialog.py:195:17"))\n                self._fin_de_traitement()\n                return False\n'
     '            self.progress.set_fraction(1.0)\n            self.progress.set_text(t("widgets/deploy_compile_dialog.py:228:17"))\n'
     '            self._dossier_pret = self._bin_pret.parent   # « ouvrir le dossier » montre l\'endroit de livraison\n'
     '            self.btn_open_dest.set_sensitive(True)\n            self._fin_de_traitement()\n            return False\n'
     '        if self._cible_dossier:   # sortie dossier : le projet compilé est déjà en place\n', "binaire complet : livré par le script"),
    # bug trouvé : Annuler n'arrêtait que le script, Nuitka et gcc (ses enfants) continuaient à compiler en arrière-plan
    ("import re\nimport shlex\nimport shutil\n", "import re\nimport shlex\nimport shutil\nimport signal\n", "\nimport signal\n"),
    ("stderr=subprocess.STDOUT, text=True, bufsize=1,\n", "stderr=subprocess.STDOUT, text=True, bufsize=1, start_new_session=True,\n", "start_new_session=True"),
    ("            self._proc.terminate()\n            self._log(",
     "            try:\n                os.killpg(self._proc.pid, signal.SIGTERM)   # tout le groupe : le script ET Nuitka/gcc qu'il a lancés\n"
     "            except ProcessLookupError:   # terminé entre-temps : rien à arrêter\n                self._proc.terminate()\n            self._log(", "os.killpg(self._proc.pid"),
]

CLES = {
    "mode_binaire": ("Binaire complet (un exécutable avec ses dépendances)", "Complete binary (one executable with its dependencies)"),
    "mode_binaire_tip": ("Compile tout le projet (Django, ou dossier de fichiers Python) en un seul exécutable, dépendances comprises.",
                         "Compiles the whole project (Django, or a folder of Python files) into one executable, dependencies included."),
    "bin_options": ("Options du binaire complet", "Complete binary options"),
    "bin_entree_ph": ("Point d'entrée, relatif au projet (vide : manage.py, main.py, __main__.py, app.py ou run.py)",
                      "Entry point, relative to the project (empty: manage.py, main.py, __main__.py, app.py or run.py)"),
    "bin_entree_tip": ("Fichier Python qui démarre le programme. Avec manage.py (Django), Django et les paquets nommés dans les réglages sont inclus.",
                       "Python file that starts the program. With manage.py (Django), Django and the packages named in the settings are included."),
    "bin_nom_ph": ("Nom du binaire (vide : nom du projet)", "Binary name (empty: project name)"),
    "bin_unique": ("Un seul fichier (dépendances comprises)", "Single file (dependencies included)"),
    "bin_unique_tip": ("Décoché : un dossier contenant l'exécutable et ses dépendances, qui démarre plus vite.",
                       "Unchecked: a folder holding the executable and its dependencies, which starts faster."),
    "bin_lto": ("Optimisation LTO (compilation bien plus longue)", "LTO optimization (much longer build)"),
    "bin_docs": ("Retirer les docstrings", "Remove docstrings"),
    "bin_docs_tip": ("Décoché (conseillé) : certaines bibliothèques lisent leurs docstrings.", "Unchecked (recommended): some libraries read their docstrings."),
    "bin_extra_ph": ("Arguments Nuitka supplémentaires", "Additional Nuitka arguments"),
    "bin_extra_tip": ("Lus comme une ligne de commande, par exemple --include-package=mon_module",
                      "Read like a command line, for example --include-package=my_module"),
    "extra_invalide": ("Arguments Nuitka invalides : guillemet non fermé.", "Invalid Nuitka arguments: unclosed quote."),
    "evt_bin_debut": ("Binaire complet : point d'entrée « {0} », mode {1}.", "Complete binary: entry point \"{0}\", mode {1}."),
    "evt_v_unique": ("un seul fichier", "single file"),
    "evt_v_dossier": ("dossier avec ses dépendances", "folder with its dependencies"),
    "evt_bin_inclus": ("Inclus : {0} paquet(s) ({1}), {2} dossier(s) de données.", "Included: {0} package(s) ({1}), {2} data folder(s)."),
    "evt_bin_pret": ("Binaire livré : {0}", "Binary delivered: {0}"),
    "evt_err_bin_entree": ("Erreur : aucun point d'entrée (manage.py, main.py, __main__.py, app.py, run.py) ou point d'entrée choisi introuvable dans le projet.",
                           "Error: no entry point (manage.py, main.py, __main__.py, app.py, run.py) or the chosen entry point is not in the project."),
    "evt_err_bin_echec": ("Erreur : la compilation du binaire a échoué (code {0}).", "Error: the binary build failed (code {0})."),
    "evt_err_bin_absent": ("Erreur : Nuitka a terminé mais le binaire est introuvable.", "Error: Nuitka finished but the binary was not found."),
}

# ── widgets/django_settings_dialog.py : libellé TLS resté en français dans le code (relevé par scripts/verifier_i18n_regex.py) ──
REGLAGES = "widgets/django_settings_dialog.py"
EDITS_REGLAGES = [('"TLS (rediss://, certificat auto-signé du cluster)"', 't("widgets/django_settings_dialog.py:redis_tls")', 'django_settings_dialog.py:redis_tls")')]
SSH = "cluster_ssh.py"   # message d'erreur remonté à l'écran par les appelants (module pur : import tardif de t)
EDITS_SSH = [('        raise ValueError("utilisateur ou port invalide")\n',
              '        from .i18n import t   # import tardif : module pur, la langue n\'est chargée qu\'à l\'erreur\n        raise ValueError(t("cluster_ssh.py:err_utilisateur_port"))\n',
              'cluster_ssh.py:err_utilisateur_port")')]
CLES_COMPLETES = {
    "cluster_ssh.py:err_utilisateur_port": ("utilisateur ou port invalide", "invalid user or port"),"widgets/django_settings_dialog.py:redis_tls": ("TLS (rediss://, certificat auto-signé du cluster)", "TLS (rediss://, self-signed cluster certificate)")}


def appliquer(chemin, edits, simuler):
    src = chemin.read_text(encoding="utf-8")
    n = 0
    for ancre, nouveau, marque in edits:
        if marque in src:
            continue
        if src.count(ancre) != 1:
            sys.exit(f"{chemin.name} : ancre introuvable ou ambiguë ({src.count(ancre)}) : {ancre[:70]!r}")
        src, n = src.replace(ancre, nouveau), n + 1
    ast.parse(src)
    if n and not simuler:
        chemin.write_text(src, encoding="utf-8")
    print(f"{chemin.name} : {n} modification(s)")


def main():
    simuler = "--simuler" in sys.argv
    appliquer(RACINE / SCRIPT, EDITS_SCRIPT, simuler)
    appliquer(RACINE / DIALOG, EDITS_DIALOG, simuler)
    appliquer(RACINE / REGLAGES, EDITS_REGLAGES, simuler)
    appliquer(RACINE / SSH, EDITS_SSH, simuler)
    for i, langue in enumerate(("fr", "en")):
        p = RACINE / "i18n_defaults" / f"{langue}.json"
        d = json.loads(p.read_text(encoding="utf-8"))
        neuf = {**{K + c: v[i] for c, v in CLES.items()}, **{c: v[i] for c, v in CLES_COMPLETES.items()}}
        neuf = {c: v for c, v in neuf.items() if c not in d}
        d.update(neuf)
        if neuf and not simuler:
            p.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"{langue}.json : {len(neuf)} clé(s) ajoutée(s)")


if __name__ == "__main__":
    main()
