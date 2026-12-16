"""gnome_extension_creator — « Créer une extension » : squelette d'une extension GNOME Shell (GJS, modules ESM, GNOME 45+).

Structure écrite : metadata.json, extension.js (indicateur dans la barre du haut), prefs.js (fenêtre de préférences Adw),
stylesheet.css, plus le dictionnaire GNOME Shell : tous les extension_template/*.md (GNOME_SHELL.md, et GNOME_SHELL.en.md s'il existe)
sont copiés automatiquement, comme GTK.md dans un plugin. Le dossier porte l'uuid : `gnome-extensions pack` et le lien de
développement (Control Panel › GNOME Shell) le reconnaissent tels quels. Logique pure, sans GTK.
"""
import json
import re
import shutil
from pathlib import Path

from ..i18n import t
from .. import gjs_support

K = "widgets/gnome_extension_creator.py:"
TEMPLATE = Path(__file__).resolve().parent.parent / "extension_template"
UUID = re.compile(r"[\w+-][\w.+-]*@[\w.+-]+")

_EXT = """import GObject from 'gi://GObject';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import {Extension, gettext as _} from 'resource:///org/gnome/shell/extensions/extension.js';

const Indicateur = GObject.registerClass(
class Indicateur extends PanelMenu.Button {
    _init(titre) {
        super._init(0.0, titre);
        this.add_child(new St.Icon({icon_name: 'face-smile-symbolic', style_class: 'system-status-icon'}));
    }
});

export default class @CLASSE@ extends Extension {
    enable() {
        this._indicateur = new Indicateur(_(@NOM@));
        Main.panel.addToStatusArea(this.uuid, this._indicateur);
    }

    disable() {
        this._indicateur?.destroy();
        this._indicateur = null;
    }
}
"""
_PREFS = """import Adw from 'gi://Adw';
import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

export default class @CLASSE@Prefs extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const page = new Adw.PreferencesPage();
        page.add(new Adw.PreferencesGroup({title: @NOM@}));
        window.add(page);
    }
}
"""


def uuid_valide(uuid: str) -> bool:
    return bool(UUID.fullmatch(uuid or ""))


def creer(racine, uuid: str, nom: str, description: str = "", ici: bool = False) -> Path:
    """Crée <racine>/<uuid>/ avec la structure d'une extension ; FileExistsError si le dossier n'est pas vide.

    ici=True : la structure est écrite directement dans `racine` (un dépôt Git déjà présent, par exemple), sans sous-dossier :
    .git et tout fichier existant sont conservés, aucun fichier du code n'est jamais écrasé (FileExistsError sur le premier en conflit) ;
    seuls les documents .md déjà présents (README…) sont laissés tels quels."""
    dest = Path(racine) if ici else Path(racine) / uuid
    if not ici and dest.exists() and any(dest.iterdir()):
        raise FileExistsError(str(dest))
    classe = "".join(w.capitalize() for w in re.findall(r"[A-Za-z0-9]+", nom)) or "Mon"
    classe = ("X" + classe if classe[0].isdigit() else classe) + "Extension"
    meta = {"uuid": uuid, "name": nom, "description": description or nom, "version-name": "1.0"}
    meta["shell-version"] = [str(gjs_support.version_shell() or 48)]
    js_nom = json.dumps(nom, ensure_ascii=False)
    fichiers = {
        "metadata.json": json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        "extension.js": _EXT.replace("@CLASSE@", classe).replace("@NOM@", js_nom),
        "prefs.js": _PREFS.replace("@CLASSE@", classe[:-len("Extension")]).replace("@NOM@", js_nom),
        "stylesheet.css": "/* " + t(K + "css") + " */\n",
    }
    if ici:
        for nom_f in fichiers:
            if (dest / nom_f).exists():
                raise FileExistsError(str(dest / nom_f))
    dest.mkdir(parents=True, exist_ok=True)
    for nom_f, contenu in fichiers.items():
        (dest / nom_f).write_text(contenu, encoding="utf-8")
    for doc in sorted(TEMPLATE.glob("*.md")):   # dictionnaire(s) GNOME Shell : copiés tels quels dans chaque extension créée
        if not (ici and (dest / doc.name).exists()):
            shutil.copyfile(doc, dest / doc.name)
    return dest
