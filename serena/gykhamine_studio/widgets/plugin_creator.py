"""plugin_creator — « Créer un plugin » : création assistée d'un plugin Gykhamine complet, puis empaquetage, installation, lancement.

Les fichiers Python du gabarit sont stockés en .py.tpl (ils contiennent des @MARQUEURS@ : pas du Python valide tant qu'ils ne sont pas générés).
Le plugin créé est un DOSSIER (contrat de plugin_loader.py / plugin_install.py) copié depuis plugin_template/ : un simulateur de conduite
prêt à exécuter (physique, circuits, pilote automatique, télémétrie, addons, i18n fr/en, tests) accompagné d'un README FR/EN qui documente
toute l'API des plugins (contrat, pont en processus, API HTTP — référence générée depuis plugin_api_server.py) et d'un dictionnaire GTK
FR/EN (GTK.md / GTK.en.md, généré par scripts/generer_gtk_dictionnaire.py : tous les éléments GTK/Adw/GtkSource/WebKit -> code). Le code primaire n'est jamais
modifié : on ajoute des fonctionnalités en écrivant des plugins.

Logique pure en haut (sans GTK, testable) ; le dialogue GTK est en bas (open_dialog).
"""
from __future__ import annotations

import ast
import json
import re
import shutil
import unicodedata
import zipfile
from pathlib import Path

from ..erreurs import signaler_erreur
from ..i18n import t, tf
from . import plugin_install

K = "widgets/plugin_creator.py:"
_RACINE = Path(__file__).resolve().parent.parent
TEMPLATE = _RACINE / "plugin_template"
_SERVEUR = _RACINE / "plugin_api_server.py"
ID_RE = re.compile(r"[a-z][a-z0-9_-]{1,39}")
_IGNORE = {"__pycache__", ".git", ".venv", "venv", "node_modules", "data"}


def id_depuis_nom(nom: str) -> str:
    """Identifiant de dossier proposé pour un nom lisible (« Mon Simulateur » -> mon_simulateur)."""
    s = unicodedata.normalize("NFKD", nom or "").encode("ascii", "ignore").decode("ascii").lower()
    s = re.sub(r"[^a-z0-9]+", "_", s).strip("_")[:40].strip("_")
    return (s if s[:1].isalpha() else ("plugin_" + s if s else "mon_plugin"))[:40]


def id_valide(ident: str) -> bool:
    return bool(ID_RE.fullmatch(ident or ""))


def package_de(ident: str) -> str:
    """Nom du paquet Python de la bibliothèque du plugin : unique par plugin (deux plugins ne partagent jamais un nom de module)."""
    return re.sub(r"[^a-z0-9_]", "_", ident) + "_lib"


def reference_api() -> str:
    """Documentation des routes HTTP, lue dans le docstring du serveur (sans l'importer) : toujours à jour à la création."""
    try:
        return (ast.get_docstring(ast.parse(_SERVEUR.read_text(encoding="utf-8"))) or "").replace("```", "'''")
    except (OSError, SyntaxError):
        signaler_erreur()
        return ""


def est_plugin(dossier) -> bool:
    d = Path(dossier)
    return d.is_dir() and plugin_install.entry_of(d) is not None


def _subst(texte: str, ctx: dict, json_: bool) -> str:
    for k, v in ctx.items():
        texte = texte.replace(f"@{k}@", json.dumps(v, ensure_ascii=False)[1:-1] if json_ else v)
    return texte


def creer(racine, nom: str, ident: str | None = None, description: str = "", ici: bool = False) -> Path:
    """Crée <racine>/<ident>/ depuis plugin_template/. FileExistsError si le dossier existe et n'est pas vide, ValueError si ident invalide.

    ici=True : le plugin est écrit directement dans `racine` (un dépôt Git déjà présent, par exemple), sans sous-dossier : .git et
    tout fichier existant sont conservés, aucun fichier n'est jamais écrasé (FileExistsError sur le premier en conflit, avant toute
    écriture) ; seuls les documents .md déjà présents (README…) sont laissés tels quels. Le plugin prend alors le nom du dossier
    (identifiant d'un plugin = nom de son dossier, voir plugin_install.plugin_id)."""
    ident = ident or id_depuis_nom(nom)
    if not id_valide(ident):
        raise ValueError(ident)
    dest = Path(racine) if ici else Path(racine) / ident
    if not ici and dest.exists() and any(dest.iterdir()):
        raise FileExistsError(str(dest))
    pkg = package_de(ident)
    ctx = {"NAME": nom.strip() or ident, "ID": ident, "PKG": pkg, "DESC": description.strip() or t(K + "desc_defaut"),
           "API_REFERENCE": reference_api()}
    elements = []
    for src in sorted(TEMPLATE.rglob("*")):
        rel = src.relative_to(TEMPLATE)
        if set(rel.parts) & {"__pycache__"} or src.suffix == ".pyc":
            continue
        cible = dest.joinpath(*[pkg if p == "__PKG__" else p.removesuffix(".tpl") for p in rel.parts])   # gabarits .py.tpl : jamais du Python invalide dans le code source
        elements.append((src, cible))
    if ici:   # tout conflit est détecté avant d'écrire quoi que ce soit : jamais de plugin à moitié créé dans un dépôt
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
        if cible.name == "pack.py":
            cible.chmod(0o755)
    return dest


def empaqueter(dossier, dest_dir) -> Path:
    """<dest_dir>/<ident>.zip : dossier racine unique, sans caches ni data/ — directement acceptable par « Installer un plugin »."""
    dossier, dest_dir = Path(dossier), Path(dest_dir)
    if not est_plugin(dossier):
        raise ValueError(str(dossier))
    dest_dir.mkdir(parents=True, exist_ok=True)
    zip_path = dest_dir / (dossier.name + ".zip")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(dossier.rglob("*")):
            rel = f.relative_to(dossier)
            if f.is_file() and not (set(rel.parts) & _IGNORE) and f.suffix != ".pyc":
                z.write(f, Path(dossier.name) / rel)
    return zip_path


def installer(plugins_dir, dossier) -> Path:
    """Copie le plugin dans le dossier des plugins en REMPLAÇANT la version déjà installée sous le même nom. Retourne son point d'entrée."""
    dossier, plugins_dir = Path(dossier), Path(plugins_dir)
    if not est_plugin(dossier):
        raise ValueError(str(dossier))
    cible = plugins_dir / dossier.name
    if cible.resolve() != dossier.resolve():
        if cible.is_dir() and (cible / plugin_install.MARKER).is_file():
            shutil.rmtree(cible)
        plugins_dir.mkdir(parents=True, exist_ok=True)
        if plugin_install.install_folder(plugins_dir, dossier, dossier.name) != dossier.name:
            raise OSError(str(cible))
    return plugin_install.entry_of(cible)


# ── Dialogue GTK ─────────────────────────────────────────────────────────────
def open_dialog(app) -> None:
    """Dialogue « Créer un plugin » : formulaire de création + actions sur le plugin du projet ouvert (lancer, empaqueter, installer)."""
    import gi
    gi.require_version("Gtk", "4.0")
    from gi.repository import Gtk
    from ..config import enable_window_controls, get_projects_root, set_margins, work_subdir
    from .control_panel.plugins import get_plugins_dir

    dlg = Gtk.Dialog(title=t(K + "titre"), transient_for=app.win)
    dlg.set_default_size(560, 460)
    enable_window_controls(dlg, t(K + "titre"))
    box = dlg.get_content_area()
    box.set_spacing(8)
    set_margins(box, 14)
    box.append(Gtk.Label(label=t(K + "intro"), xalign=0, wrap=True, css_classes=["dim-label"]))
    champs = {}
    for cle, hold in (("nom", t(K + "ex_nom")), ("ident", "mon_simulateur"), ("desc", "")):
        box.append(Gtk.Label(label=t(K + cle), xalign=0))
        champs[cle] = Gtk.Entry(placeholder_text=hold, hexpand=True)
        box.append(champs[cle])
    # Projet déjà ouvert qui n'est pas encore un plugin (ex. dépôt Git vide cloné) : le plugin peut y être créé directement, à la racine.
    racine_ouverte = getattr(app, "project_root", None)
    racine_ouverte = Path(racine_ouverte) if racine_ouverte and Path(racine_ouverte).is_dir() and not est_plugin(racine_ouverte) else None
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
        return Path(root) if root and est_plugin(root) else None

    def _msg(texte):
        etat_label.set_text(texte)

    def _maj_cible():
        p = cur["path"]
        cible_label.set_text(tf(K + "projet", p.name) if p else t(K + "aucun"))
        for b in sensibles:
            b.set_sensitive(p is not None)

    def _lancer(entry):
        app.control_panel._refresh_plugins()
        app.control_panel._open_plugin_dialog(entry)

    def _action(fn):
        def _go(*_):
            try:
                fn()
            except Exception as e:   # noqa: BLE001 — l'erreur est affichée dans le dialogue et journalisée
                signaler_erreur()
                _msg(tf(K + "err_action", e))
        return _go

    def _a_lancer():
        _lancer(plugin_install.entry_of(cur["path"]))
        _msg(t(K + "ok_lancer"))

    def _a_zip():
        z = empaqueter(cur["path"], work_subdir("plugins_zip"))
        _msg(tf(K + "ok_zip", z))
        app._show_toast(tf(K + "ok_zip", z.name))

    def _a_installer(lancer=False):
        entry = installer(get_plugins_dir(app.control_panel.get_config()), cur["path"])
        app.control_panel._refresh_plugins()
        _msg(tf(K + "ok_install", entry.parent.name))
        if lancer:
            _lancer(entry)

    def _a_readme():
        from ..i18n import current_language
        loc = cur["path"] / f"README.{current_language()}.md"
        app.control_panel.on_open_in_editor(str(loc if loc.is_file() else cur["path"] / "README.md"))

    sensibles = []
    for cle, fn in (("lancer", _a_lancer), ("empaqueter", _a_zip), ("installer", _a_installer),
                    ("installer_lancer", lambda: _a_installer(True)), ("readme", _a_readme)):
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
