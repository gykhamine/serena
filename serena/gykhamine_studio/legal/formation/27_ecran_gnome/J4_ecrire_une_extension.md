# J4 — Écrire une extension GNOME Shell

Objectif : appliquer J1 à J3 en **modifiant le bureau**. Une extension est du JavaScript chargé **dans** le processus `gnome-shell`.

## Structure
```
~/.local/share/gnome-shell/extensions/monhorloge@exemple.org/
├── metadata.json      identité et versions de GNOME visées
├── extension.js       le code (enable / disable)
└── stylesheet.css     (facultatif) styles CSS
```
```json
{
  "uuid": "monhorloge@exemple.org",
  "name": "Mon horloge",
  "description": "Affiche la charge CPU dans la barre",
  "shell-version": ["47", "48"]
}
```
Le dossier porte **exactement** le nom de l'`uuid`. Mettre les versions réellement visées (`gnome-shell --version`).

## Le code : un indicateur dans la barre
```js
// extension.js  (GNOME 45 et suivants : modules ES)
import GObject from 'gi://GObject';
import GLib from 'gi://GLib';
import St from 'gi://St';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const Indicateur = GObject.registerClass(
class Indicateur extends PanelMenu.Button {
    _init() {
        super._init(0.0, 'Charge CPU');                 // 0.0 : alignement du menu

        this._label = new St.Label({
            text: '…',
            y_align: Clutter.ActorAlign.CENTER,         // centré verticalement dans la barre
        });
        this.add_child(this._label);                     // dans l'arbre d'acteurs de la barre

        this._item = new PopupMenu.PopupMenuItem('Rafraîchir');
        this._item.connect('activate', () => this._maj());   // signal → fonction
        this.menu.addMenuItem(this._item);

        this._maj();
        this._minuteur = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 2, () => {
            this._maj();
            return GLib.SOURCE_CONTINUE;
        });
    }

    _maj() {
        const f = Gio.File.new_for_path('/proc/loadavg');       // le noyau (README « noyau Linux » 09)
        f.load_contents_async(null, (fichier, res) => {         // asynchrone : on ne gèle pas le bureau
            try {
                const [, octets] = fichier.load_contents_finish(res);
                this._label.text = new TextDecoder().decode(octets).split(' ')[0];
            } catch (e) {
                logError(e);
            }
        });
    }

    destroy() {
        if (this._minuteur) {                                   // libérer ce qu'on a créé
            GLib.source_remove(this._minuteur);
            this._minuteur = null;
        }
        super.destroy();
    }
});

export default class MonExtension extends Extension {
    enable() {
        this._indicateur = new Indicateur();
        Main.panel.addToStatusArea(this.uuid, this._indicateur);   // ajoute à la barre du haut
    }
    disable() {
        this._indicateur?.destroy();
        this._indicateur = null;
    }
}
```
Lecture : `/proc/loadavg` est produit par le **noyau**, le texte est affiché par un **`St.Label`** (acteur + Pango, J2), mis à jour par un **minuteur de la boucle principale** (J3), lu en **asynchrone** pour ne pas bloquer.

## Installer et tester
```
gnome-extensions enable monhorloge@exemple.org
journalctl -f -o cat /usr/bin/gnome-shell       # voir les erreurs et les log()
```
- **Wayland** : on ne peut pas recharger le Shell à chaud ; il faut **fermer et rouvrir la session**, ou tester dans une session imbriquée (`dbus-run-session -- gnome-shell --nested --wayland`, ou `--devkit` dans les versions récentes).
- **Looking Glass** (`Alt+F2`, `lg`) : inspecter les acteurs, évaluer du code, voir les extensions et leurs erreurs.
- `gnome-extensions list`, `gnome-extensions info <uuid>`.

## Les moyens de changer l'interface
| Besoin | Moyen |
|---|---|
| Ajouter un bouton à la barre | `Main.panel.addToStatusArea()` |
| Ajouter un élément au menu système | `Main.panel.statusArea.quickSettings` |
| Écouter l'ouverture d'une fenêtre | `global.display.connect('window-created', …)` |
| Écouter le changement d'espace de travail | `global.workspace_manager.connect('active-workspace-changed', …)` |
| Raccourci clavier global | `Main.wm.addKeybinding()` |
| Notification | `Main.notify('Titre', 'Message')` |
| Lancer une commande | `GLib.spawn_command_line_async('…')` |
| Réglages persistants | `GSettings` + schéma |

```js
// Réagir à chaque nouvelle fenêtre (dans enable)
this._id = global.display.connect('window-created', (display, fenetre) => {
    log(`nouvelle fenêtre : ${fenetre.get_title()} (${fenetre.get_wm_class()})`);
});
// Dans disable : global.display.disconnect(this._id);
```

## Règles de sécurité et de qualité
1. **`disable()` défait tout** : signaux, minuteurs, acteurs, (règle des extensions du site officiel).
2. **Ne rien bloquer** : pas de lecture synchrone longue, pas de `spawn_sync`.
3. **Pas d'accès sans besoin** : une extension voit **toutes les fenêtres** (`get_window_actors`) ; elle a donc de très grands pouvoirs. Ne jamais lancer de code distant.
4. **Compatibilité** : l'API interne du Shell **change à chaque version**. Mettre les bonnes versions dans `metadata.json` et lire le guide de portage.

## Lien avec Python (partie suivante)
Tout ce qu'on vient d'utiliser — `GObject`, signaux, `GLib`, `Gio`, boucle principale — existe **à l'identique** en Python avec PyGObject. Seuls changent la syntaxe et le moteur. La différence essentielle : l'extension tourne **dans** le compositeur ; votre application GTK tourne **dans son propre processus** et passe par Wayland.

## À retenir
Une extension est un module JavaScript qui construit des acteurs St, les branche sur l'arbre de la scène et réagit par signaux, dans la boucle du Shell. Elle doit être **courte, asynchrone et réversible**.

## Exercices
1. Installe l'extension ci-dessus et vérifie la valeur contre `cat /proc/loadavg`.
2. Ajoute un second élément de menu qui affiche une notification avec la mémoire libre.
3. Écoute `window-created` et affiche le nombre de fenêtres ouvertes dans la barre.
