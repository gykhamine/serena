# 15 — Extensions : St, Clutter, panneau et Quick Settings

## Les widgets du Shell : St et Clutter
Le Shell n'utilise pas GTK. Il dessine avec :
- **Clutter** : acteurs (`Clutter.Actor`), animations, événements ;
- **St** (*Shell Toolkit*) : widgets stylables en CSS par-dessus Clutter (`St.Label`, `St.Icon`, `St.Button`, `St.BoxLayout`, `St.Entry`, `St.ScrollView`).

| GTK 4 (applications) | St (Shell) |
|---|---|
| `Gtk.Label` | `St.Label` (propriété `text`) |
| `Gtk.Image` | `St.Icon` (`icon_name`) |
| `Gtk.Button` | `St.Button` |
| `Gtk.Box` | `St.BoxLayout` (`orientation`) |
| `css_classes` | `style_class` |
| `box.append(w)` | `box.add_child(w)` |
| `halign`/`valign` | `x_align`/`y_align` avec `Clutter.ActorAlign` |

> En GNOME 51, la propriété booléenne `vertical` des widgets St a été **supprimée** : utilise `orientation: Clutter.Orientation.VERTICAL`.

```js
import St from 'gi://St';
import Clutter from 'gi://Clutter';

const boite = new St.BoxLayout({
    orientation: Clutter.Orientation.VERTICAL,
    style_class: 'ma-boite',
});
boite.add_child(new St.Label({text: 'Titre', style_class: 'ma-etiquette'}));
boite.add_child(new St.Icon({icon_name: 'folder-symbolic', icon_size: 16}));
```

## Style : `stylesheet.css`
Un fichier `stylesheet.css` à la racine de l'extension est **chargé automatiquement** quand l'extension est activée.
```css
.ma-etiquette {
    font-weight: bold;
    padding: 0 6px;
}
.horloge-label {
    font-feature-settings: "tnum";
}
```
Préfixe tes classes (`.bonjour-…`) pour ne pas entrer en conflit avec le Shell ou d'autres extensions. Le CSS du Shell est un autre sous-ensemble que celui de GTK : utilise Looking Glass (README 16) pour inspecter.

## La barre du haut : `PanelMenu.Button`
Un indicateur est un `PanelMenu.Button` avec un menu déroulant.

```js
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import St from 'gi://St';
import Clutter from 'gi://Clutter';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const Horloge = GObject.registerClass(
class Horloge extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Horloge perso');            // (alignement du menu, nom)

        this._label = new St.Label({
            text: '--:--:--',
            y_align: Clutter.ActorAlign.CENTER,
            style_class: 'horloge-label',
        });
        this.add_child(this._label);

        this._miseAJour();
        this._source = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
            this._miseAJour();
            return GLib.SOURCE_CONTINUE;
        });

        this.menu.addMenuItem(new PopupMenu.PopupMenuItem('Rien à faire…', {reactive: false}));
    }

    _miseAJour() {
        this._label.text = GLib.DateTime.new_now_local().format('%H:%M:%S') ?? '';
    }

    destroy() {
        if (this._source) {                           // ✔ nettoyer la minuterie
            GLib.Source.remove(this._source);
            this._source = null;
        }
        super.destroy();
    }
});

export default class HorlogeExtension extends Extension {
    enable() {
        this._horloge = new Horloge();
        Main.panel.addToStatusArea(this.uuid, this._horloge, 0, 'center');
    }
    disable() {
        this._horloge?.destroy();
        this._horloge = null;
    }
}
```
`addToStatusArea(role, indicateur, position, boite)` ; `boite` : `'left'`, `'center'` ou `'right'` (par défaut).

## Éléments de menu (`PopupMenu`)

| Classe | Usage |
|---|---|
| `PopupMenuItem` | élément de texte (`activate`) |
| `PopupSwitchMenuItem` | interrupteur (`toggled`) |
| `PopupSeparatorMenuItem` | séparateur |
| `PopupSubMenuMenuItem` | sous-menu |
| `PopupBaseMenuItem` | élément libre (tu y mets tes acteurs) |

```js
const bascule = new PopupMenu.PopupSwitchMenuItem('Mode silencieux', false);
bascule.connect('toggled', (_item, etat) => console.log('silencieux :', etat));
this.menu.addMenuItem(bascule);
this.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
```
Depuis GNOME 51, `menu.open()`/`menu.close()` prennent un **objet de paramètres** (`menu.close({animate: false})`) au lieu d'un argument unique.

## Notifications
```js
Main.notify('Titre', 'Corps du message');            // notification simple
```
Pour un usage avancé (avec actions, source personnalisée) : module `ui/messageTray.js` et la page « Notifications » de `gjs.guide`.

## Quick Settings (réglages rapides)
Le panneau qui s'ouvre en haut à droite (Wi-Fi, volume, mode sombre…). Une extension peut y ajouter une **bascule** (`QuickToggle`) et une icône d'état.

```js
import GObject from 'gi://GObject';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as QuickSettings from 'resource:///org/gnome/shell/ui/quickSettings.js';

const BasculeZen = GObject.registerClass(
class BasculeZen extends QuickSettings.QuickToggle {
    constructor() {
        super({
            title: 'Mode zen',
            iconName: 'weather-clear-night-symbolic',
            toggleMode: true,
        });
        this.connect('notify::checked', () => console.log('zen :', this.checked));
    }
});

const IndicateurZen = GObject.registerClass(
class IndicateurZen extends QuickSettings.SystemIndicator {
    constructor() {
        super();
        this._indicateur = this._addIndicator();
        this._indicateur.iconName = 'weather-clear-night-symbolic';

        const bascule = new BasculeZen();
        // l'icône n'est visible que si la bascule est activée
        bascule.bind_property('checked', this._indicateur, 'visible',
            GObject.BindingFlags.SYNC_CREATE);
        this.quickSettingsItems.push(bascule);
    }
});

export default class ZenExtension extends Extension {
    enable() {
        this._indicateur = new IndicateurZen();
        Main.panel.statusArea.quickSettings.addExternalIndicator(this._indicateur);
    }
    disable() {
        this._indicateur.quickSettingsItems.forEach(item => item.destroy());
        this._indicateur.destroy();
        this._indicateur = null;
    }
}
```
Pense à **détruire** les éléments de `quickSettingsItems` **et** l'indicateur dans `disable()`.

## Réagir au système
### Fenêtres
```js
enable() {
    this._idFocus = global.display.connect('notify::focus-window', () => {
        const fenetre = global.display.focus_window;
        console.debug('Fenêtre active :', fenetre ? fenetre.get_title() : '(aucune)');
    });
}
disable() {
    global.display.disconnect(this._idFocus);
    this._idFocus = null;
}
```
`global` donne accès à l'affichage (`global.display`), à la scène (`global.stage`), aux acteurs de fenêtres (`global.get_window_actors()`).

### Aperçu des activités
```js
this._idOverview = Main.overview.connect('showing', () => console.debug('aperçu ouvert'));
// disable : Main.overview.disconnect(this._idOverview);
```

## Animations
```js
acteur.ease({
    opacity: 0,
    duration: 250,                                   // millisecondes
    mode: Clutter.AnimationMode.EASE_OUT_QUAD,
    onComplete: () => acteur.hide(),
});
```
Depuis GNOME 51, St expose le réglage de **mouvement réduit** :
```js
const {reducedMotion} = St.Settings.get();
const animer = reducedMotion !== St.ReducedMotion.REDUCE;
```
Respecte-le : si `animer` est faux, applique l'état final **sans** transition.

## Événements : contrôleurs Clutter (GNOME 51)
Connecter directement les signaux d'événements d'un acteur (`key-press-event`…) est **déprécié** et sera retiré. On préfère les contrôleurs :
```js
const clavier = new Clutter.KeyController();
clavier.connect('key-press', () => {
    const [, symbole] = clavier.get_key();
    console.debug('touche', symbole);
    return Clutter.EVENT_PROPAGATE;
});
entree.add_action(clavier);
```
Autres : `Clutter.ClickGesture`, `ScrollController`, `MotionController`, `LongPressGesture` (même idée que les contrôleurs GTK du README 05).

## Ce qu'il ne faut pas faire
- créer des widgets à l'import ou dans le constructeur ;
- oublier une minuterie / un signal / un moniteur : fuite et comportements étranges après désactivation ;
- modifier ou monkey-patcher des fonctions internes du Shell sans les **restaurer** dans `disable()` ;
- lancer des processus ou faire des requêtes réseau inutiles ;
- toucher à des **membres privés** (`_xxx`) du Shell sans nécessité : ils changent sans prévenir ;
- importer GTK/Adw dans `extension.js`.

## À retenir
St/Clutter, pas GTK. `PanelMenu.Button` dans la barre, `QuickToggle`/`SystemIndicator` dans les réglages rapides, `stylesheet.css` chargé tout seul. Tout ce qui est créé dans `enable()` est détruit dans `disable()`. Respecte le mouvement réduit.

## Exercices
1. Construis l'horloge du panneau et vérifie qu'elle s'arrête après désactivation.
2. Ajoute une `PopupSwitchMenuItem` « Afficher les secondes » qui change le format.
3. Écris une extension qui ajoute une bascule « Zen » dans les Quick Settings.
