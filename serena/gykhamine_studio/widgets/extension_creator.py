"""extension_creator — « Créer une extension Serena » : création assistée d'une extension complète, puis empaquetage, installation, activation à chaud.

Une EXTENSION (extensions.py) s'intègre à l'intérieur de l'interface (bouton dans une barre, commande, raccourci, réaction aux événements, comportement
modifié) ; un PLUGIN (plugin_creator.py) est une fenêtre ouverte depuis le Panneau de contrôle ; une extension GNOME Shell (gnome_extension_creator.py)
est un tout autre produit. Ici : l'extension de Serena.

Les fichiers Python du gabarit sont stockés en .py.tpl : ce ne sont pas des modules vivants de Serena (jamais importés ni compilés par la mise à jour)
tant qu'ils ne sont pas générés ; les @MARQUEURS@ (@NAME@, @ID@, @DESC@) y sont remplacés à la création. L'extension créée est un DOSSIER copié depuis serena_extension_template/ : un journal de session
prêt à exécuter (modèle pur Python, événements, commandes, bouton, export Markdown, réglages, i18n fr/en, tests dont un test avec le vrai chargeur de Serena)
accompagné d'un README FR/EN qui documente tout le contrat des extensions et d'un dictionnaire GTK FR/EN (GTK.md / GTK.en.md, généré par
scripts/generer_gtk_dictionnaire.py). Le code primaire n'est jamais modifié : on ajoute des fonctionnalités en écrivant des extensions.

Logique pure en haut (sans GTK, testable) ; le dialogue GTK est en bas (open_dialog).
"""
from __future__ import annotations

import json
import re
import shutil
import unicodedata
import zipfile
from pathlib import Path

from ..erreurs import signaler_erreur
from ..i18n import t, tf

K = "widgets/extension_creator.py:"
_RACINE = Path(__file__).resolve().parent.parent
TEMPLATE = _RACINE / "serena_extension_template"
ID_RE = re.compile(r"[a-z][a-z0-9_-]{1,39}")
_IGNORE = {"__pycache__", ".git", ".venv", "venv", "node_modules", "exports"}   # dossiers jamais empaquetés ni installés
_IGNORE_FICHIERS = {"state.json"}                                                # les données de l'utilisateur ne voyagent pas avec le code
_PAS_INSTALLE = shutil.ignore_patterns(*_IGNORE, *_IGNORE_FICHIERS, "*.pyc", "*.tmp", "*.zip", "install.py", "pack.py")


def id_depuis_nom(nom: str) -> str:
    """Identifiant de dossier proposé pour un nom lisible (« Mon Journal » -> mon_journal)."""
    s = unicodedata.normalize("NFKD", nom or "").encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:40].strip("_")
    return (s if s[:1].isalpha() else ("extension_" + s if s else "mon_extension"))[:40]


def id_valide(ident: str) -> bool:
    return bool(ID_RE.fullmatch(ident or ""))


def est_extension(dossier) -> bool:
    """Un dossier-extension contient extension.py (contrat de extensions.ExtensionHost.discover)."""
    d = Path(dossier)
    return d.is_dir() and (d / "extension.py").is_file()


def _subst(texte: str, ctx: dict, json_: bool) -> str:
    for k, v in ctx.items():
        texte = texte.replace(f"@{k}@", json.dumps(v, ensure_ascii=False)[1:-1] if json_ else v)
    return texte


def creer(racine, nom: str, ident: str | None = None, description: str = "", ici: bool = False) -> Path:
    """Crée <racine>/<ident>/ depuis serena_extension_template/. FileExistsError si le dossier existe et n'est pas vide, ValueError si ident invalide.

    ici=True : l'extension est écrite directement dans `racine` (un dépôt Git déjà présent, par exemple), sans sous-dossier : .git et tout fichier
    existant sont conservés, aucun fichier n'est jamais écrasé (FileExistsError sur le premier en conflit, avant toute écriture) ; seuls les documents
    .md déjà présents (README…) sont laissés tels quels. L'identifiant d'une extension étant le nom de son dossier (extensions.py), le nom du dossier
    prime alors sur `ident` s'il est valide."""
    ident = ident or id_depuis_nom(nom)
    if not id_valide(ident):
        raise ValueError(ident)
    dest = Path(racine) if ici else Path(racine) / ident
    if ici and id_valide(dest.name):
        ident = dest.name
    if not ici and dest.exists() and any(dest.iterdir()):
        raise FileExistsError(str(dest))
    ctx = {"NAME": nom.strip() or ident, "ID": ident, "DESC": description.strip() or t(K + "desc_defaut")}
    elements = []
    for src in sorted(TEMPLATE.rglob("*")):
        rel = src.relative_to(TEMPLATE)
        if set(rel.parts) & {"__pycache__"} or src.suffix == ".pyc":
            continue
        elements.append((src, dest.joinpath(*[p.removesuffix(".tpl") for p in rel.parts])))   # gabarits .py.tpl : jamais du Python « vivant » dans le code source
    if ici:   # tout conflit est détecté avant d'écrire quoi que ce soit : jamais d'extension à moitié créée dans un dépôt
        for src, cible in elements:
            if src.is_file() and cible.exists() and cible.suffix != ".md":
                raise FileExistsError(str(cible))
    dest.mkdir(parents=True, exist_ok=True)
    for src, cible in elements:
        if src.is_dir():
            cible.mkdir(parents=True, exist_ok=True)
            continue
        if ici and cible.exists():   # seul un .md déjà présent arrive ici (voir ci-dessus) : conservé
            continue
        cible.parent.mkdir(parents=True, exist_ok=True)
        cible.write_text(_subst(src.read_text(encoding="utf-8"), ctx, src.suffix == ".json"), encoding="utf-8")
        if cible.name in ("pack.py", "install.py"):
            cible.chmod(0o755)
    return dest


def empaqueter(dossier, dest_dir) -> Path:
    """<dest_dir>/<ident>.zip : dossier racine unique, sans caches ni state.json — se décompresse tel quel dans <plugins>/extensions/."""
    dossier, dest_dir = Path(dossier), Path(dest_dir)
    if not est_extension(dossier):
        raise ValueError(str(dossier))
    dest_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dest_dir / (dossier.name + ".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(dossier.rglob("*")):
            rel = f.relative_to(dossier)
            if f.is_file() and not (set(rel.parts) & _IGNORE) and f.name not in _IGNORE_FICHIERS and f.suffix not in (".pyc", ".tmp") and f != zip_path:
                z.write(f, Path(dossier.name) / rel)
    return zip_path


def installer(extensions_dir, dossier) -> Path:
    """Copie l'extension dans <extensions_dir>/<nom du dossier> en REMPLAÇANT la version déjà installée sous le même nom (state.json conservé :
    les données de l'utilisateur survivent à une mise à jour). Ne supprime jamais un dossier qui n'est pas une extension. Retourne le dossier installé."""
    dossier, extensions_dir = Path(dossier), Path(extensions_dir)
    if not est_extension(dossier):
        raise ValueError(str(dossier))
    cible = extensions_dir / dossier.name
    if (extensions_dir / (dossier.name + ".py")).is_file():   # ancienne extension d'un seul fichier du même nom : deux extensions de même id se gêneraient
        raise FileExistsError(str(extensions_dir / (dossier.name + ".py")))
    if cible.exists() and cible.resolve() != dossier.resolve():
        if not est_extension(cible):
            raise FileExistsError(str(cible))
        donnees = (cible / "state.json").read_bytes() if (cible / "state.json").is_file() else None
        shutil.rmtree(cible)
    elif cible.exists():   # le projet EST déjà le dossier installé (projet ouvert depuis <plugins>/extensions/) : rien à copier
        return cible
    else:
        donnees = None
    extensions_dir.mkdir(parents=True, exist_ok=True)
    shutil.copytree(dossier, cible, ignore=_PAS_INSTALLE)
    if donnees is not None:
        (cible / "state.json").write_bytes(donnees)
    return cible


# ── Dialogue GTK ─────────────────────────────────────────────────────────────
def open_dialog(app) -> None:
    """Dialogue « Créer une extension Serena » : formulaire de création + actions sur l'extension du projet ouvert (installer, installer et activer, empaqueter)."""
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk
    from ..config import enable_window_controls, get_projects_root, set_margins, work_subdir

    dlg = Gtk.Dialog(title=t(K + "titre"), transient_for=app.win)
    dlg.set_default_size(560, 460)
    enable_window_controls(dlg, t(K + "titre"))
    box = dlg.get_content_area()
    box.set_spacing(8)
    set_margins(box, 14)
    box.append(Gtk.Label(label=t(K + "intro"), xalign=0, wrap=True, css_classes=["dim-label"]))
    champs = {}
    for cle, hold in (("nom", t(K + "ex_nom")), ("ident", "mon_journal"), ("desc", "")):
        box.append(Gtk.Label(label=t(K + cle), xalign=0))
        champs[cle] = Gtk.Entry(placeholder_text=hold, hexpand=True)
        box.append(champs[cle])
    # Projet déjà ouvert qui n'est pas encore une extension (ex. dépôt Git vide cloné) : l'extension peut y être créée directement, à la racine.
    racine_ouverte = getattr(app, "project_root", None)
    racine_ouverte = Path(racine_ouverte) if racine_ouverte and Path(racine_ouverte).is_dir() and not est_extension(racine_ouverte) else None
    chk_ici = None
    if racine_ouverte:
        chk_ici = Gtk.CheckButton(label=tf("app/projects.py:dans_ouvert", racine_ouverte.name), active=(racine_ouverte / ".git").exists())  # dépôt : tout à la racine, à côté de .git ; sinon nouveau dossier
        box.append(chk_ici)
    etat_label = Gtk.Label(label="", xalign=0, wrap=True)
    btn_creer = Gtk.Button(label=t(K + "creer"), css_classes=["suggested-action"], halign=Gtk.Align.END)
    box.append(btn_creer)
    box.append(Gtk.Separator())
    cible_label = Gtk.Label(label="", xalign=0, wrap=True)
    box.append(cible_label)
    actions = Gtk.Box(spacing=6)
    box.append(actions)
    box.append(etat_label)
    btn_fermer = Gtk.Button(label=t(K + "fermer"), halign=Gtk.Align.END)
    btn_fermer.connect("clicked", lambda *_: app._fin(dlg))
    box.append(btn_fermer)

    cur = {"path": None, "ident_modifie": False}

    def _projet_courant():
        root = getattr(app, "project_root", None)
        return Path(root) if root and est_extension(root) else None

    def _msg(texte):
        etat_label.set_text(texte)

    def _maj_cible():
        p = cur["path"]
        cible_label.set_text(tf(K + "projet", p.name) if p else t(K + "aucun"))
        for b in sensibles:
            b.set_sensitive(p is not None)

    def _action(fn):
        def _go(*_):
            try:
                fn()
            except Exception as e:   # noqa: BLE001 — l'erreur est affichée dans le dialogue et journalisée
                signaler_erreur()
                _msg(tf(K + "err_action", e))
        return _go

    def _a_zip():
        z = empaqueter(cur["path"], work_subdir("extensions_zip"))
        _msg(tf(K + "ok_zip", z))
        app._show_toast(tf(K + "ok_zip", z.name))

    def _a_installer(activer=False):
        try:
            installee = installer(app.extensions.root(), cur["path"])   # le dossier des extensions est celui que l'hôte lit (réglage plugins_dir compris)
        except FileExistsError as e:   # un dossier ou un fichier du même nom, qui n'est pas cette extension : jamais supprimé
            return _msg(tf(K + "err_conflit", e))
        _msg(tf(K + "ok_install", installee.name))
        if activer:
            if (app.config or {}).get("extensions_enabled", True) is False:
                return _msg(t(K + "err_desactivees"))
            app.extensions.set_enabled(installee.name, True)   # rechargement à chaud : l'ancienne version est désactivée, la nouvelle activée sans redémarrer
            _msg(tf(K + "ok_active", installee.name))

    def _a_readme():
        from ..i18n import current_language
        loc = cur["path"] / f"README.{current_language()}.md"
        app.control_panel.on_open_in_editor(str(loc if loc.is_file() else cur["path"] / "README.md"))

    sensibles = []
    for cle, fn in (("installer", _a_installer), ("installer_activer", lambda: _a_installer(True)),
                    ("empaqueter", _a_zip), ("readme", _a_readme)):
        b = Gtk.Button(label=t(K + cle))
        b.connect("clicked", _action(fn))
        actions.append(b)
        sensibles.append(b)

    def _sync_ident(*_):
        if not cur["ident_modifie"]:
            champs["ident"].set_text(id_depuis_nom(champs["nom"].get_text()) if champs["nom"].get_text().strip() else "")

    def _ident_saisi(e):
        if e.has_focus():
            cur["ident_modifie"] = True

    champs["nom"].connect("changed", _sync_ident)
    champs["ident"].connect("changed", _ident_saisi)

    def _creer(*_):
        nom, ident = champs["nom"].get_text().strip(), champs["ident"].get_text().strip()
        if not nom:
            return _msg(t(K + "err_nom"))
        if not id_valide(ident):
            return _msg(t(K + "err_id"))
        try:
            ici = bool(chk_ici and chk_ici.get_active())
            path = creer(racine_ouverte if ici else get_projects_root(app.config.get("work_dir")), nom, ident, champs["desc"].get_text(), ici=ici)
        except FileExistsError as e:
            return _msg(tf(K + "err_existe", e))
        except OSError as e:
            return _msg(str(e))
        cur["path"] = path
        _maj_cible()
        _msg(tf(K + "ok_cree", nom))
        if app._load_project(path):
            app._ajouter_auteur(path)
            app.file_panel.stack.set_visible_child_name("files")
            app._show_toast(tf(K + "ok_cree", nom))

    btn_creer.connect("clicked", _creer)
    champs["desc"].connect("activate", _creer)
    cur["path"] = _projet_courant()
    _maj_cible()
    dlg.present()
