# J2 — GSettings en JavaScript : lire, écrire, observer les réglages du bureau

Presque tout ce qui se règle dans « Paramètres » est une **clé GSettings** : le thème, le format de l'horloge, la disposition du clavier, le papier peint. GNOME Shell **les lit en permanence et réagit** à leurs changements : c'est ce qui fait que le thème sombre s'applique **instantanément** à toutes les fenêtres.

## Les schémas du bureau
```
gsettings list-schemas | grep org.gnome.desktop | head
gsettings list-keys org.gnome.desktop.interface
gsettings describe org.gnome.desktop.interface color-scheme
gsettings range    org.gnome.desktop.interface color-scheme     # enum 'default' 'prefer-dark' 'prefer-light'
gsettings get org.gnome.desktop.interface color-scheme
gsettings monitor org.gnome.desktop.interface                    # voir les changements en direct
```
Les fichiers de schémas sont dans `/usr/share/glib-2.0/schemas/` (chapitre P4). Lisez-en un : c'est la **documentation officielle** de chaque clé (`summary`, `description`).

## L'API en GJS
```js
import Gio from 'gi://Gio';

const interface_ = new Gio.Settings({schema_id: 'org.gnome.desktop.interface'});

interface_.get_string('color-scheme');                    // 'default', 'prefer-dark'…
interface_.get_boolean('clock-show-seconds');
interface_.set_boolean('clock-show-seconds', true);       // renvoie false si refusé (verrou, hors plage)
interface_.is_writable('clock-show-seconds');
interface_.reset('clock-show-seconds');                   // retour au défaut
```
Même API qu'en Python (P4) : `get_*`, `set_*`, `reset`, `is_writable`. Un schéma **inexistant** **abat le processus** : dans le Shell, c'est **tout le bureau** qui tomberait. Pour un schéma facultatif, vérifier d'abord :
```js
function schemaPresent(id) {
    return Gio.SettingsSchemaSource.get_default().lookup(id, true) !== null;
}
if (!schemaPresent('org.exemple.horloge'))
    log('schéma absent : on n\'ouvre pas Gio.Settings');
```

## Observer : le signal `changed`
```js
const idModif = interface_.connect('changed::color-scheme', (reglages, cle) => {
    log(`thème : ${reglages.get_string(cle)}`);
});
// plus tard, OBLIGATOIREMENT quand on a fini :
interface_.disconnect(idModif);
```
Le signal arrive **dans la boucle GLib** (J3), venant de **n'importe quel** processus : l'application Paramètres, `gsettings set`, un script. Le Shell, lui, est **abonné** à ce qu'il doit suivre : c'est cela, la « collaboration » entre processus.

## `bind` : lier une clé à une propriété
```js
import St from 'gi://St';
const etiquette = new St.Label({text: ''});
interface_.bind('clock-format', etiquette, 'text', Gio.SettingsBindFlags.GET);   // réglage → étiquette
```
`GET` : sens unique, du réglage vers la propriété. `DEFAULT` : double sens (utile dans une fenêtre de préférences, J4). `bind` fait **tout** : valeur initiale, mise à jour, déconnexion quand l'objet est détruit (`Gio.Settings.unbind(objet, 'propriété')` pour défaire à la main).

## Les schémas d'une extension
Une extension déclare **ses propres** réglages avec un schéma, dans son dossier :
```
monhorloge@exemple.org/
├── metadata.json                    (… "settings-schema": "org.gnome.shell.extensions.monhorloge")
├── extension.js
├── prefs.js
└── schemas/
    ├── org.gnome.shell.extensions.monhorloge.gschema.xml
    └── gschemas.compiled            ← produit par :  glib-compile-schemas schemas/
```
```xml
<schemalist>
  <schema id="org.gnome.shell.extensions.monhorloge"
          path="/org/gnome/shell/extensions/monhorloge/">
    <key name="intervalle" type="i">
      <default>2</default>
      <range min="1" max="60"/>
      <summary>Intervalle de rafraîchissement</summary>
    </key>
    <key name="afficher-nom" type="b">
      <default>true</default>
      <summary>Afficher le nom du compteur</summary>
    </key>
  </schema>
</schemalist>
```
Dans la classe `Extension` (GNOME 45 et suivants), **`this.getSettings()`** ouvre ce schéma pour vous (il le cherche dans `schemas/` de l'extension, d'après `settings-schema` de `metadata.json`) :
```js
export default class MonExtension extends Extension {
    enable() {
        this._reglages = this.getSettings();
        this._id = this._reglages.connect('changed::intervalle', () => this._relancer());
    }
    disable() {
        this._reglages.disconnect(this._id);
        this._reglages = null;
    }
}
```

## Le processus des préférences est séparé
**Point essentiel** : le code d'`extension.js` tourne **dans le processus `gnome-shell`**. La fenêtre de **préférences** (`prefs.js`) tourne dans **un autre processus** (l'application Extensions, ou `gnome-extensions prefs <uuid>`). Ils ne partagent **aucune mémoire**. Leur seul lien : **dconf**.
```
 prefs.js (fenêtre, processus A)                 extension.js (dans gnome-shell, processus B)
   spin.value = 5  ──bind──► set_int('intervalle', 5)
                              └─► ca.desrt.dconf.Writer.Change ──► dconf-service ──► Notify (diffusion)
                                                                                         └─► changed::intervalle  → this._relancer()
```
C'est exactement le voyage de P4, vu de l'autre côté : le processus A n'appelle **jamais** B.

## À retenir
GSettings est **la** façon de lire, d'écrire et **d'observer** les réglages du bureau, avec la même API qu'en Python. On s'abonne à `changed::clé`, on **se désabonne** dans `disable()`, on vérifie qu'un schéma existe, et on sait que préférences et extension **ne communiquent que par dconf**.

## Exercices
1. Écris un script GJS qui affiche chaque changement de `org.gnome.desktop.interface` ; bascule le thème sombre dans Paramètres et observe.
2. Compile le schéma ci-dessus dans un dossier de test et lis `intervalle` avec `GSETTINGS_SCHEMA_DIR=… gjs`.
3. Explique, avec un dessin, pourquoi une extension ne peut pas lire une variable de `prefs.js`.
