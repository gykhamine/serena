# 11 — Côté GNOME : GJS, GLib, Gio, GObject

On quitte le web. **GJS** (« GNOME JavaScript ») est JavaScript branché sur les **bibliothèques C du bureau GNOME** grâce à **GObject Introspection** (GI) : tout ce qui est exposé par GLib, Gio, Gtk, Soup, Pango… est appelable depuis JavaScript. GNOME Shell est lui-même **écrit en GJS**.

Le **langage** est celui des chapitres 01 à 06. Ce chapitre apprend les **bibliothèques**.

## 1. Lancer du JavaScript avec GJS
```
gjs -m programme.js          # -m : mode module (import/export, await niveau supérieur)
```
```js
// programme.js
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';

console.log("Bonjour");                          // console standard
print("Autre façon");                            // print() ajoute un retour à la ligne
printerr("vers la sortie d'erreur");
console.log(`Dossier personnel : ${GLib.get_home_dir()}`);
```
Arguments et sortie :
```js
import System from 'system';
const args = System.programArgs;     // ['a', 'b'] pour : gjs -m prog.js a b
System.exit(0);
```
Vérifier la version : `gjs --version`. La version de SpiderMonkey, donc les nouveautés du langage utilisables, **dépend de la distribution**.

## 2. Les trois bibliothèques de base
| Bibliothèque | Contenu | Analogue côté web |
|---|---|---|
| **GLib** | boucle principale, minuteurs, chemins, chaînes, `GLib.Variant`, `Bytes` | `setTimeout`, `URL`, utilitaires |
| **Gio** | fichiers, flux, processus, réseau, D-Bus, **GSettings**, applications | `fetch` (partiel), `localStorage` |
| **GObject** | système d'objets : classes, **signaux**, **propriétés** | `EventTarget`, `class` |
| **Gtk / Adw** | fenêtres, widgets (applications) | HTML + CSS |
| **St / Clutter / Meta / Shell** | interface et fenêtres du **Shell** (chapitre 12) | DOM du bureau |
| **Soup** (libsoup 3) | HTTP client/serveur | `fetch` |

Importer en précisant la **version** quand la bibliothèque en a plusieurs :
```js
import Gtk from 'gi://Gtk?version=4.0';
import Soup from 'gi://Soup?version=3.0';
```

## 3. Correspondance des types
| C / GObject | JavaScript |
|---|---|
| `gint`, `guint`, `gdouble` | `number` |
| `gboolean` | `boolean` |
| `gchar *` (chaîne UTF-8) | `string` |
| `NULL` | `null` |
| `GList`, tableaux | `Array` |
| `GBytes`, `guint8[]` | `Uint8Array` / `GLib.Bytes` |
| `GVariant` | à construire/décoder : `new GLib.Variant('s', 'texte')`, `.deepUnpack()` |
| sortie multiples (paramètres *out*) | **tableau retourné** : `const [ok, x, y] = f()` |
| `GError` | exception `GLib.Error` (chapitre 05) |
| `int64` | `number` (attention aux grands entiers) |

Convention de nommage : fonctions C `g_file_load_contents()` → méthode `file.load_contents()` ; **snake_case** pour les méthodes et propriétés GNOME (`get_home_dir`, `set_label`), **camelCase** pour votre propre code.

## 4. Fichiers avec Gio
```js
const fichier = Gio.File.new_for_path('/tmp/essai.txt');

// Écrire
const octets = new TextEncoder().encode("Bonjour\n");
fichier.replace_contents(octets, null, false, Gio.FileCreateFlags.NONE, null);

// Lire (synchrone : acceptable dans un script ; INTERDIT dans le Shell pour un gros fichier)
const [ok, contenu] = fichier.load_contents(null);
const texte = new TextDecoder().decode(contenu);

// Informations
const info = fichier.query_info('standard::size,standard::type', Gio.FileQueryInfoFlags.NONE, null);
console.log(info.get_size());

fichier.query_exists(null);
fichier.delete(null);

// Chemins
GLib.build_filenamev([GLib.get_home_dir(), 'Documents', 'a.txt']);
GLib.get_user_config_dir(); GLib.get_user_data_dir(); GLib.get_tmp_dir();
```
Surveiller un fichier (événement) :
```js
const moniteur = fichier.monitor_file(Gio.FileMonitorFlags.NONE, null);
moniteur.connect('changed', (m, f, autre, evenement) => {
    if (evenement === Gio.FileMonitorEvent.CHANGES_DONE_HINT) console.log("fichier modifié");
});
// plus tard : moniteur.cancel();
```

## 5. Asynchrone avec Gio : `_async`, `_finish` et promesses
Les fonctions qui peuvent durer existent en **deux** versions : `load_contents()` (bloque) et `load_contents_async()` (rappel) + `load_contents_finish()` (récupère le résultat). On les transforme en Promesse :
```js
Gio._promisify(Gio.File.prototype, 'load_contents_async', 'load_contents_finish');
Gio._promisify(Gio.File.prototype, 'replace_contents_async', 'replace_contents_finish');

async function lire(chemin, annulable = null) {
    const f = Gio.File.new_for_path(chemin);
    const [octets] = await f.load_contents_async(annulable);
    return new TextDecoder().decode(octets);
}
```
### Annulation : `Gio.Cancellable`
```js
const annulable = new Gio.Cancellable();
lire('/etc/hostname', annulable)
    .then(console.log)
    .catch((e) => {
        if (e.matches?.(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED)) return;     // annulation volontaire
        console.error(e);
    });
annulable.cancel();            // dans une extension : à appeler dans disable()
```
## 6. Lancer un programme : `Gio.Subprocess`
```js
Gio._promisify(Gio.Subprocess.prototype, 'communicate_utf8_async', 'communicate_utf8_finish');

async function executer(argv) {
    const proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE);
    const [sortie, erreur] = await proc.communicate_utf8_async(null, null);
    if (!proc.get_successful()) throw new Error(erreur.trim() || `code ${proc.get_exit_status()}`);
    return sortie;
}
console.log(await executer(['uname', '-r']));
```
**Toujours** un tableau d'arguments (`['ls', '-l', dossier]`), **jamais** une chaîne passée à un shell : évite l'injection de commandes.

## 7. HTTP avec libsoup 3
```js
import Soup from 'gi://Soup?version=3.0';
Gio._promisify(Soup.Session.prototype, 'send_and_read_async', 'send_and_read_finish');

const session = new Soup.Session({ timeout: 10 });
const message = Soup.Message.new('GET', 'https://exemple.cg/api/donnees.json');
const octets = await session.send_and_read_async(message, GLib.PRIORITY_DEFAULT, null);
if (message.get_status() !== Soup.Status.OK) throw new Error(`HTTP ${message.get_status()}`);
const donnees = JSON.parse(new TextDecoder().decode(octets.get_data()));
session.abort();                                  // libère la connexion (à faire à la fin / disable())
```
Il n'y a pas de `fetch` dans GJS : c'est **l'équivalent**.

## 8. La boucle principale
```js
const boucle = new GLib.MainLoop(null, false);

const id = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
    console.log("tic");
    return GLib.SOURCE_CONTINUE;                  // ou GLib.SOURCE_REMOVE
});
GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 4, () => { boucle.quit(); return GLib.SOURCE_REMOVE; });

boucle.run();                                     // bloque jusqu'à quit()
```
| Fonction | Sens |
|---|---|
| `GLib.timeout_add(priorité, ms, f)` | minuteur en millisecondes |
| `GLib.timeout_add_seconds(priorité, s, f)` | minuteur en secondes (économise l'énergie) |
| `GLib.idle_add(priorité, f)` | quand la boucle est libre |
| `GLib.Source.remove(id)` | arrêter une source |

## 9. GObject : classes, propriétés, signaux
```js
import GObject from 'gi://GObject';

const Minuteur = GObject.registerClass({
    GTypeName: 'ExempleMinuteur',
    Properties: {
        'secondes': GObject.ParamSpec.int('secondes', null, 'Secondes écoulées',
            GObject.ParamFlags.READWRITE, 0, 86400, 0),
        'titre': GObject.ParamSpec.string('titre', null, 'Titre',
            GObject.ParamFlags.READWRITE, ''),
    },
    Signals: {
        'termine': {},                                                       // sans paramètre
        'etape': { param_types: [GObject.TYPE_INT] },                        // un entier
    },
}, class Minuteur extends GObject.Object {
    constructor(props = {}) {
        super(props);
        this._id = 0;
    }
    demarrer() {
        this._id = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 1, () => {
            this.secondes += 1;                       // déclenche notify::secondes
            this.emit('etape', this.secondes);
            if (this.secondes >= 3) {
                this._id = 0;
                this.emit('termine');
                return GLib.SOURCE_REMOVE;
            }
            return GLib.SOURCE_CONTINUE;
        });
    }
    arreter() {
        if (this._id) { GLib.Source.remove(this._id); this._id = 0; }
    }
});

const m = new Minuteur({ titre: 'Essai' });
const idNotif = m.connect('notify::secondes', () => console.log(`secondes = ${m.secondes}`));
const idFin   = m.connect('termine', () => boucle.quit());
m.connect('etape', (obj, n) => console.log(`étape ${n}`));     // le 1er argument est l'objet émetteur
m.demarrer();
boucle.run();
m.disconnect(idNotif);                                           // se désabonner (OBLIGATOIRE dans un composant durable)
```
Points essentiels :
- **Propriétés** : accessibles comme des champs (`m.secondes`) ; toute modification annonce `notify::nom` (équivalent d'un « changement » web) ; `connect('notify::x', …)`.
- **Signaux** : `connect(nom, rappel)` renvoie un **identifiant** ; `emit(nom, …)` déclenche ; `disconnect(id)` retire ; `connectObject`/`disconnectObject` (liés à un objet propriétaire) sont répandus dans le code du Shell.
- Le **premier paramètre** du rappel est toujours l'**objet émetteur**.
- Noms de signaux : **kebab-case** (`'button-press-event'`) ; propriétés : kebab dans `notify::nom-de-propriete` et snake/camel côté JavaScript.
- Les noms de propriété contenant un tiret deviennent des attributs JavaScript : `'ma-prop'` → `this.ma_prop` (et `this.maProp` en camelCase selon les versions).

**Tableau comparatif** (retenez-le, il sert partout) :
| Navigateur | GJS / GNOME |
|---|---|
| `element.addEventListener('click', f)` | `acteur.connect('clicked', f)` |
| `removeEventListener` | `acteur.disconnect(id)` |
| `dispatchEvent(new CustomEvent(…))` | `objet.emit('nom', …)` |
| `AbortController` | `Gio.Cancellable` |
| `setTimeout`/`clearTimeout` | `GLib.timeout_add`/`GLib.Source.remove` |
| `localStorage` | `Gio.Settings` (GSettings) |
| `fetch` | `Soup.Session` |
| `Worker` | `Gio.Subprocess` |

## 10. Une petite application GTK4 (pour situer GJS hors Shell)
```js
import Gtk from 'gi://Gtk?version=4.0';
import GLib from 'gi://GLib';

const app = new Gtk.Application({ application_id: 'cg.exemple.Bonjour' });
app.connect('activate', () => {
    const fenetre = new Gtk.ApplicationWindow({ application: app, title: 'Bonjour', default_width: 300, default_height: 120 });
    const bouton = new Gtk.Button({ label: 'Cliquez-moi', margin_top: 24, margin_bottom: 24, margin_start: 24, margin_end: 24 });
    let n = 0;
    bouton.connect('clicked', () => { bouton.set_label(`${++n} clic(s)`); });
    fenetre.set_child(bouton);
    fenetre.present();
});
app.run([]);
```
Pour une application **de bureau** complète, l'usage est **Libadwaita** (`Adw`) en plus de GTK ; le principe reste : objets, propriétés, **signaux**.

**Règle de séparation** : une application GTK (processus à part) peut importer **Gtk**, **Adw**, mais pas `St`/`Clutter` ; le Shell fait l'inverse (chapitre 12).

## 11. Pièges propres à GJS
| Piège | Explication |
|---|---|
| Oublier `registerClass` | une classe qui hérite d'un objet GObject sans `registerClass` échoue ou se comporte mal |
| Opérations **synchrones** longues | gèlent l'application, et le **Shell** s'il s'agit d'une extension |
| Signaux non déconnectés | fuites et rappels sur des objets détruits |
| Sources GLib non retirées | un minuteur continue d'appeler du code mort |
| Confondre `console.log` et `log()` | `log()` est l'ancienne forme GJS ; `console.*` est préférable |
| Mélanger `print` et journal | dans le Shell, **`print` n'a pas de terminal** : utiliser `console.log` + `journalctl` |
| Un seul import `gi://…` à la mauvaise version | préciser `?version=` si GJS avertit d'une ambiguïté |

## À retenir
- GJS = JavaScript + **bibliothèques GNOME** via `gi://` ; lancement : `gjs -m fichier.js`.
- GLib (boucle, minuteurs), Gio (fichiers, processus, réglages), GObject (classes, signaux, propriétés).
- Les fonctions `*_async` se transforment en promesses avec `Gio._promisify`.
- **Signal** : `connect` / `emit` / `disconnect` ; **toujours** garder l'identifiant et se désabonner.
- Pas de `fetch` ni de `localStorage` : **Soup** et **GSettings**.

## Exercices
1. Écris un script GJS qui affiche la version du noyau en lançant `uname -r` avec `Gio.Subprocess`.
2. Surveille un dossier avec `monitor_directory` et affiche les événements.
3. Crée une classe `Compteur` GObject avec une propriété `valeur` et un signal `limite-atteinte`.
4. Télécharge un JSON avec Soup et affiche un champ ; gère un statut différent de 200.
