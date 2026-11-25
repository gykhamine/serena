# 13 — GJS : GTK en JavaScript

## Qu'est-ce que GJS ?
**GJS** est le moteur JavaScript de GNOME (basé sur SpiderMonkey). Il ne ressemble pas à Node.js : pas de `require`, pas de module `fs`, pas de npm. En revanche, il donne accès à toutes les bibliothèques GNOME par **GObject Introspection**, comme PyGObject.

C'est **la même plateforme**, deux langages. Et c'est le seul langage pour les **extensions GNOME Shell** (README 14 à 16).

## Lancer
```bash
gjs -m monapp.js        # -m : exécuter comme module ES (recommandé)
```

## Modules ES
```js
import GLib from 'gi://GLib';                    // bibliothèque GNOME
import Gtk from 'gi://Gtk?version=4.0';          // avec version
import Adw from 'gi://Adw?version=1';
import {programInvocationName, programArgs} from 'system';   // module GJS
import {Fenetre} from './fenetre.js';            // fichier local (chemin relatif)
```
`export` / `import` standards. Une extension utilise des chemins `resource:///…` pour importer les modules du Shell (README 14).

## Classes GObject en JavaScript
Une sous-classe d'un type GObject doit passer par `GObject.registerClass`.
```js
import GObject from 'gi://GObject';
import Gtk from 'gi://Gtk?version=4.0';
import Adw from 'gi://Adw?version=1';

export const Fenetre = GObject.registerClass(
class Fenetre extends Adw.ApplicationWindow {
    constructor(params) {
        super(params);
        this.title = 'Compteur';
        this.default_width = 360;
        this.default_height = 240;

        this._n = 0;
        this._etiquette = new Gtk.Label({label: '0', css_classes: ['title-1']});
        const bouton = new Gtk.Button({label: 'Ajouter', css_classes: ['suggested-action', 'pill']});
        bouton.connect('clicked', () => {
            this._n++;
            this._etiquette.label = String(this._n);
        });

        const boite = new Gtk.Box({
            orientation: Gtk.Orientation.VERTICAL, spacing: 12,
            halign: Gtk.Align.CENTER, valign: Gtk.Align.CENTER,
        });
        boite.append(this._etiquette);
        boite.append(bouton);

        const vue = new Adw.ToolbarView({content: boite});
        vue.add_top_bar(new Adw.HeaderBar());
        this.set_content(vue);
    }
});
```
Application complète :
```js
const app = new Adw.Application({application_id: 'org.exemple.Compteur'});
app.connect('activate', () => {
    const fenetre = app.active_window ?? new Fenetre({application: app});
    fenetre.present();
});
app.run([programInvocationName, ...programArgs]);
```
Points :
- **propriétés GObject** : accessibles en notation pointée (`this.title`), en `snake_case` ou `camelCase` (`default_width` / `defaultWidth`) ;
- les **flèches `=>`** gardent le `this` de la classe ; une `function () {}` classique le perd (piège classique) ;
- `new Gtk.Label({…})` : on passe un **objet** de propriétés (en Python : arguments nommés).

## Propriétés et signaux
```js
const Compteur = GObject.registerClass({
    GTypeName: 'Compteur',
    Properties: {
        'valeur': GObject.ParamSpec.int(
            'valeur', null, null,
            GObject.ParamFlags.READWRITE, 0, 1000, 0),
    },
    Signals: {
        'atteint': {param_types: [GObject.TYPE_INT]},
    },
}, class Compteur extends GObject.Object {
    get valeur() { return this._valeur ?? 0; }
    set valeur(v) {
        if (this._valeur === v) return;
        this._valeur = v;
        this.notify('valeur');
    }
    incrementer() {
        this.valeur += 1;
        if (this.valeur === 10) this.emit('atteint', this.valeur);
    }
});

const c = new Compteur();
const id = c.connect('notify::valeur', () => console.log(c.valeur));
c.connect('atteint', (_obj, n) => console.log('Atteint', n));
c.disconnect(id);
```
Équivalent du `GObject.Property` + `__gsignals__` Python du README 02. **Déclare toujours** `get`/`set` pour les propriétés (et appelle `notify`).

## Templates et ressources
```js
export const Fenetre = GObject.registerClass({
    GTypeName: 'Fenetre',
    Template: 'resource:///org/exemple/Notes/fenetre.ui',
    InternalChildren: ['etiquette', 'bouton'],      // → this._etiquette, this._bouton
}, class Fenetre extends Adw.ApplicationWindow {
    constructor(params) {
        super(params);
        this._bouton.connect('clicked', () => this._etiquette.label = 'Clic !');
    }
});
```
Les `id` du fichier `.ui` (ou Blueprint, README 08) sont exposés avec un `_` devant avec `InternalChildren` (sans `_` avec `Children`).

## Asynchrone : `async` / `await`
```js
import Gio from 'gi://Gio';

Gio._promisify(Gio.File.prototype, 'load_contents_async', 'load_contents_finish');

async function lire(chemin) {
    const f = Gio.File.new_for_path(chemin);
    const [octets] = await f.load_contents_async(null);
    return new TextDecoder().decode(octets);
}
lire('/etc/hostname').then(t => console.log(t)).catch(e => console.error(e));
```
Minuteries : le **premier** argument est la priorité.
```js
import GLib from 'gi://GLib';
const id = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
    console.log('tic');
    return GLib.SOURCE_CONTINUE;
});
GLib.Source.remove(id);
```

## Python ↔ JavaScript : les différences qui piègent

| Sujet | Python | GJS |
|---|---|---|
| Arguments à la création | `Gtk.Label(label="x")` | `new Gtk.Label({label: 'x'})` |
| `new` | non | **obligatoire** |
| Paramètres de sortie | tuple de retour | tableau : `const [ok, contenu] = …` |
| `GLib.idle_add(f)` | `GLib.idle_add(f)` | `GLib.idle_add(GLib.PRIORITY_DEFAULT, f)` |
| Journal | `print()` | `console.log()`, `console.warn()`, `console.error()` |
| Chaînes | `f"{x}"` | `` `${x}` `` |
| Classe GObject | héritage direct | `GObject.registerClass(…)` |
| Constantes / énumérations | `Gtk.Orientation.VERTICAL` | identique |
| Gestion d'erreur | `except GLib.Error` | `catch (e)` puis `e.matches(…)` |

## Quand choisir GJS pour une application ?
- tu connais déjà JavaScript/TypeScript ;
- tu veux partager du code avec des extensions ;
- tu veux `async/await`.
Python reste plus courant pour les applications de bureau en dehors du Shell ; les deux sont de bons choix, et la doc GNOME fournit des exemples dans les deux.

## À retenir
Même plateforme que PyGObject, autre syntaxe. Modules ES, `new`, `registerClass`, flèches pour garder `this`, `Gio._promisify` pour `await`. Les extensions Shell sont du GJS.

## Exercices
1. Réécris l'application compteur du README 03 en GJS.
2. Crée un objet `Compteur` GJS avec propriété et signal, et connecte-le à un label.
3. Lis un fichier avec `await` et affiche son contenu dans un `Gtk.TextView`.
