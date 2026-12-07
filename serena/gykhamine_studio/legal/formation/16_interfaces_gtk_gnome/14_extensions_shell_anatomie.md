# 14 — Extensions GNOME Shell : anatomie

## Ce qu'est une extension
Une extension est un **petit programme JavaScript chargé dans GNOME Shell lui-même**. Elle peut modifier le comportement ou l'apparence du bureau : ajouter un indicateur dans la barre, un bouton dans les *Quick Settings* (réglages rapides), changer l'aperçu des activités, réagir aux fenêtres…

C'est puissant, et **risqué** :
- l'extension **s'exécute dans le processus du Shell**. Une erreur grave peut ralentir ou faire planter la session ;
- l'API interne du Shell **n'est pas stable** : elle change à chaque version de GNOME. Il faut **tester et porter** (README 16) ;
- elle n'utilise **pas GTK** : le Shell dessine avec **St** (« Shell Toolkit ») et **Clutter** (README 15). GTK n'est utilisé que dans `prefs.js`, qui tourne dans un **autre processus**.

## Les fichiers
```
bonjour@exemple.org/                 ← le nom du dossier = l'UUID
├── metadata.json       (obligatoire)  identité et versions de Shell supportées
├── extension.js        (obligatoire)  code exécuté dans GNOME Shell
├── prefs.js            (facultatif)   fenêtre de préférences (GTK 4 + libadwaita)
├── stylesheet.css      (facultatif)   style pour le Shell (chargé automatiquement)
├── schemas/            (facultatif)   schéma GSettings
└── locale/             (facultatif)   traductions
```
Emplacement pour le développement :
```
~/.local/share/gnome-shell/extensions/<uuid>/
```

## `metadata.json`
```json
{
  "uuid": "bonjour@exemple.org",
  "name": "Bonjour",
  "description": "Ajoute un bouton dans la barre supérieure.",
  "shell-version": ["50", "51"],
  "url": "https://exemple.org/bonjour",
  "settings-schema": "org.gnome.shell.extensions.bonjour",
  "gettext-domain": "bonjour@exemple.org"
}
```
- **`uuid`** : `nom@domaine`, **identique** au nom du dossier ;
- **`shell-version`** : liste des **versions majeures** de GNOME Shell supportées (`"51"`, pas `"51.1"`). Le Shell **refuse de charger** une extension qui n'indique pas sa version : après une mise à jour de GNOME, beaucoup d'extensions « cassent » simplement parce que leur liste n'a pas été mise à jour ;
- `settings-schema` : identifiant du schéma GSettings, si tu en utilises (README 16) ;
- `session-modes` (facultatif) : par défaut `["user"]` ; ajoute `"unlock-dialog"` seulement si l'extension doit fonctionner sur l'écran de verrouillage.

## `extension.js` : une classe avec `enable` et `disable`
Depuis **GNOME 45**, les extensions sont des **modules ES** : `import` standard, une classe exportée par **`export default`** qui hérite de `Extension`.

```js
import GObject from 'gi://GObject';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const Indicateur = GObject.registerClass(
class Indicateur extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Bonjour');

        this.add_child(new St.Icon({
            icon_name: 'face-smile-symbolic',
            style_class: 'system-status-icon',
        }));

        const item = new PopupMenu.PopupMenuItem('Dire bonjour');
        item.connect('activate', () => Main.notify('Bonjour', 'Salut depuis GNOME Shell !'));
        this.menu.addMenuItem(item);
    }
});

export default class BonjourExtension extends Extension {
    enable() {
        this._indicateur = new Indicateur();
        Main.panel.addToStatusArea(this.uuid, this._indicateur);
    }

    disable() {
        this._indicateur?.destroy();
        this._indicateur = null;
    }
}
```

### Les règles d'or du cycle de vie
1. **`enable()` crée, `disable()` détruit** — **tout** : widgets, signaux, minuteries, moniteurs de fichiers, ajouts au Shell. L'extension peut être activée/désactivée à tout moment (verrouillage de l'écran, bouton Extensions…).
2. **Ne crée rien** dans le constructeur ni à l'import du module : le constructeur sert à stocker, pas à agir.
3. **`disable()` ne doit pas être asynchrone** : depuis GNOME 51, déclarer `async disable()` provoque une erreur.
4. **Pas de GTK, Gdk ni Adw** dans `extension.js` : ils ne sont pas chargés dans le Shell (utilise St, Clutter, Meta, Shell, Gio, GLib…). Ils sont réservés à `prefs.js`.
5. Pas de variable globale qui garde un état entre `enable` et `disable` : mets l'état dans l'instance.

### L'objet `Extension`
Dans ta classe :

| Membre | Sens |
|---|---|
| `this.uuid` | identifiant |
| `this.path`, `this.dir` | dossier de l'extension (chaîne / `Gio.File`) |
| `this.metadata` | contenu de `metadata.json` |
| `this.getSettings()` | `Gio.Settings` du schéma déclaré |
| `this.openPreferences()` | ouvre `prefs.js` |
| `this.gettext(…)` | traduction |

## Importer les modules du Shell
Les modules internes du Shell ont des URI `resource:///org/gnome/shell/…` :
```js
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as QuickSettings from 'resource:///org/gnome/shell/ui/quickSettings.js';
import {Extension, gettext as _} from 'resource:///org/gnome/shell/extensions/extension.js';
```
Pour tes **propres** fichiers : `import {Monstuff} from './utils.js';`.

> Avant GNOME 45, les extensions utilisaient `imports.gi…` et `ExtensionUtils`. Ces anciennes extensions **ne fonctionnent plus** telles quelles. Beaucoup de tutoriels sont obsolètes.

## Installer, activer, tester
```bash
# créer un squelette interactif
gnome-extensions create --interactive

# empaqueter puis installer
gnome-extensions pack bonjour@exemple.org
gnome-extensions install --force bonjour@exemple.org.shell-extension.zip

gnome-extensions list                     # toutes les extensions
gnome-extensions enable  bonjour@exemple.org
gnome-extensions disable bonjour@exemple.org
gnome-extensions info    bonjour@exemple.org    # état, erreurs
gnome-extensions prefs   bonjour@exemple.org    # ouvre les préférences
```
Sous **Wayland**, une extension **nouvellement installée** n'est pas détectée avant la prochaine session, et le Shell ne peut pas être relancé en direct. Le moyen de test confortable est une **session imbriquée** (README 16).

## Le piège de la version
Une extension déclare `shell-version`, mais l'API change : une extension qui s'annonce compatible avec 51 sans avoir été essayée peut simplement échouer. Consulte les **guides de portage** pour chaque version sur `gjs.guide` (README 16).

## Extension vs. application : récapitulatif

| | Application (README 03–12) | Extension (14–16) |
|---|---|---|
| Point d'entrée | `Gtk.Application` / `Adw.Application` | classe `Extension` (`enable`/`disable`) |
| Widgets | `Gtk.*`, `Adw.*` | `St.*`, `Clutter.*`, `PanelMenu`, `PopupMenu` |
| Durée de vie | de l'ouverture à la fermeture | activée/désactivée par le Shell |
| Imports | `gi://Gtk`, `gi://Adw` | `gi://St`, `resource:///org/gnome/shell/…` |
| Réglages | `Gio.Settings` | `this.getSettings()` (même GSettings) |
| Erreur grave | l'application plante | le Shell peut être perturbé |

## À retenir
Un dossier nommé par l'UUID, `metadata.json` + `extension.js`. Classe `export default` héritant de `Extension`. **`enable` crée, `disable` détruit tout**, sans `async`. Pas de GTK dans le Shell. Déclarer les versions de Shell et tester à chaque version.

## Exercices
1. Crée l'extension « Bonjour » ci-dessus, empaquette-la et installe-la.
2. Change l'icône (`St.Icon`) et le texte de la notification.
3. Vérifie dans `gnome-extensions info` que l'extension est bien « Activée », puis désactive-la : l'indicateur doit disparaître.
