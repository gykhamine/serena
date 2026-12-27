"""Créer une « application mobile » : des scripts Python exposés en boutons (dossier skill) sur la page du serveur de fichiers."""
import html
import json
import shutil
from pathlib import Path

from ..canal import FONCTION

TEMPLATE = Path(__file__).resolve().parent.parent / "mobile_template"


def creer(projets, nom: str, description: str = "") -> Path:
    """Crée <projets>/<nom>/. ValueError : nom refusé ; FileExistsError : déjà là."""
    nom = nom.strip()
    if not nom or nom.startswith(".") or any(c in nom for c in "/\\\0"):
        raise ValueError(nom)
    dest = Path(projets) / nom
    dest.mkdir(parents=True)
    from ..i18n import current_language      # fiches et description par défaut : langue de Serena à la création
    code = "fr" if (current_language() or "fr").startswith("fr") else "en"
    textes = json.loads((TEMPLATE / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
    ctx = {"NAME": nom, "DESC": description.strip() or textes["description"]}
    try:
        for src in TEMPLATE.rglob("*"):
            if src.is_dir() or "__pycache__" in src.parts:
                continue
            cible = dest / src.relative_to(TEMPLATE).as_posix().removesuffix(".tpl")
            cible.parent.mkdir(parents=True, exist_ok=True)
            if src.suffix == ".png":      # image d'exemple : binaire, copiée telle quelle
                shutil.copyfile(src, cible)
                continue
            texte = src.read_text(encoding="utf-8")
            for cle, valeur in ctx.items():
                texte = texte.replace(f"@{cle}@", json.dumps(valeur, ensure_ascii=False)[1:-1] if cible.suffix == ".json" else html.escape(valeur) if cible.suffix == ".html" else valeur)
            if src.suffix == ".txt" and src.parent.name == "actions":
                texte = textes.get(f"info_{src.stem}", texte.strip()) + "\n"
            cible.write_text(texte, encoding="utf-8")
        (dest / "commun.py").write_text('"""Fonctions fournies par Serena à ses scripts."""\n' + FONCTION, encoding="utf-8")
    except BaseException:
        shutil.rmtree(dest, ignore_errors=True)
        raise
    return dest


def open_dialog(app):
    from gi.repository import Gtk
    from ..config import get_projects_root, set_margins
    from ..i18n import t

    dialogue = Gtk.Dialog(title=t("widgets/mobile_creator.py:titre"), transient_for=app.win)
    zone = dialogue.get_content_area(); zone.set_spacing(8); set_margins(zone, 12)
    nom = Gtk.Entry(placeholder_text=t("widgets/mobile_creator.py:nom"))
    desc = Gtk.Entry(placeholder_text=t("widgets/mobile_creator.py:desc"))
    erreur = Gtk.Label(wrap=True, xalign=0)
    bouton = Gtk.Button(label=t("widgets/mobile_creator.py:creer"), css_classes=["suggested-action"])

    def valider(*_):
        try:
            projet = creer(get_projects_root(app.config.get("work_dir")), nom.get_text(), desc.get_text())
        except (OSError, ValueError) as exc:
            erreur.set_text(f'{t("widgets/mobile_creator.py:echec")} {exc}')
            return
        dialogue.destroy()
        app._open_project_path(projet)

    bouton.connect("clicked", valider)
    nom.connect("activate", valider)
    for w in (nom, desc, erreur, bouton):
        zone.append(w)
    dialogue.present()
