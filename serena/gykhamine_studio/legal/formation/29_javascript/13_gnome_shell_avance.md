# 13 — GNOME Shell avancé : réglages, préférences, fenêtres, processus, D-Bus, débogage

Le chapitre 12 a posé l'extension minimale. Ici : tout ce qui en fait un **vrai** module : réglages persistants, fenêtre de préférences, réaction aux fenêtres et aux raccourcis, programmes externes, D-Bus, modification du code du Shell, et méthode de débogage.

## 1. Gérer proprement ses abonnements
Dans le Shell, un oubli de nettoyage est **le** défaut n°1. Un schéma simple et fiable :
```js
export default class MonExtension extends Extension {
    enable() {
        this._connexions = [];                      // paires [objet, identifiant]
        this._sources = [];                         // identifiants de sources GLib
        this._annulable = new Gio.Cancellable();    // pour tout l'asynchrone

        this._connecter(global.display, 'notify::focus-window', () => this._surFocus());
        this._sources.push(GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 10, () => {
            this._tic();
            return GLib.SOURCE_CONTINUE;
        }));
    }

    _connecter(objet, signal, rappel) {
        this._connexions.push([objet, objet.connect(signal, rappel)]);
    }

    disable() {
        this._annulable?.cancel();                  // coupe l'asynchrone en cours
        this._annulable = null;

        for (const [objet, id] of this._connexions ?? []) objet.disconnect(id);
        this._connexions = null;

        for (const id of this._sources ?? []) GLib.Source.remove(id);
        this._sources = null;
    }
}
```
Variante : `connectObject()` / `disconnectObject()` (rattachent les signaux à un « propriétaire » et se retirent d'un coup) — très présent dans le code du Shell ; **vérifier la disponibilité** dans votre version.

**Bilan à la désactivation** : chaque ligne de `enable()` doit avoir son **contraire** dans `disable()`.
| Créé à `enable()` | Détruit à `disable()` |
|---|---|
| widget ajouté à l'interface | `destroy()` |
| `objet.connect(…)` | `objet.disconnect(id)` |
| `GLib.timeout_add` / `idle_add` | `GLib.Source.remove(id)` |
| `Gio.Subprocess` | `force_exit()` ou fin attendue + annulation |
| `Gio.Settings` / moniteurs | déconnecter ; `cancel()` du moniteur ; référence `null` |
| `Main.wm.addKeybinding` | `Main.wm.removeKeybinding` |
| souscription D-Bus | `signal_unsubscribe(id)` |
| méthode modifiée | restaurer (InjectionManager : `clear()`) |
| animation en cours | `remove_all_transitions()` |

## 2. Les réglages : GSettings
GSettings stocke des préférences **typées**, observables par signal (c'est le « localStorage » de GNOME, en mieux).

### a) Le schéma `schemas/org.gnome.shell.extensions.bonjour.gschema.xml`
```xml
<?xml version="1.0" encoding="UTF-8"?>
<schemalist>
  <schema id="org.gnome.shell.extensions.bonjour"
          path="/org/gnome/shell/extensions/bonjour/">
    <key name="message" type="s">
      <default>"Bonjour"</default>
      <summary>Texte affiché</summary>
    </key>
    <key name="intervalle" type="i">
      <range min="1" max="3600"/>
      <default>10</default>
      <summary>Intervalle en secondes</summary>
    </key>
    <key name="actif" type="b">
      <default>true</default>
      <summary>Activer l'indicateur</summary>
    </key>
    <key name="raccourci" type="as">
      <default>["&lt;Super&gt;b"]</default>
      <summary>Raccourci clavier</summary>
    </key>
  </schema>
</schemalist>
```
| Type | Code | Exemple |
|---|---|---|
| booléen | `b` | `true` |
| entier | `i` | `10` |
| décimal | `d` | `0.5` |
| chaîne | `s` | `"texte"` |
| tableau de chaînes | `as` | `["a", "b"]` |

Compiler (développement local) : `glib-compile-schemas schemas/`. `metadata.json` doit contenir `"settings-schema": "org.gnome.shell.extensions.bonjour"` ; `gnome-extensions pack` s'occupe de la compilation pour la livraison.

### b) Dans `extension.js`
```js
enable() {
    this._settings = this.getSettings();                       // utilise settings-schema de metadata.json

    this._label = new St.Label({ text: this._settings.get_string('message') });

    // Lier une propriété d'objet à une clé : mise à jour automatique dans les deux sens
    this._settings.bind('message', this._label, 'text', Gio.SettingsBindFlags.GET);

    // Réagir à un changement précis
    this._idIntervalle = this._settings.connect('changed::intervalle', () => this._redemarrerMinuteur());

    const n = this._settings.get_int('intervalle');
    const actif = this._settings.get_boolean('actif');
}
disable() {
    this._settings?.disconnect(this._idIntervalle);
    this._settings = null;                                     // libère aussi les liaisons
}
```
Accesseurs : `get_string`, `get_int`, `get_double`, `get_boolean`, `get_strv` ; et `set_*` correspondants.

Contrôler hors extension : `gsettings --schemadir ~/.local/share/gnome-shell/extensions/bonjour@exemple.cg/schemas set org.gnome.shell.extensions.bonjour message "Salut"` ; observer en direct : `dconf watch /`.

## 3. La fenêtre de préférences : `prefs.js`
Elle tourne **dans un autre processus** (GTK4 + libadwaita) : **elle ne voit pas** `Main`, `St`, `Clutter`, `Meta`, `Shell`.
```js
// prefs.js
import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import Gtk from 'gi://Gtk';
import { ExtensionPreferences } from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

export default class BonjourPrefs extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        window._settings = this.getSettings();             // garder une référence tant que la fenêtre vit

        const page = new Adw.PreferencesPage({ title: 'Général', icon_name: 'preferences-system-symbolic' });
        const groupe = new Adw.PreferencesGroup({ title: 'Affichage' });
        page.add(groupe);

        const message = new Adw.EntryRow({ title: 'Message' });
        window._settings.bind('message', message, 'text', Gio.SettingsBindFlags.DEFAULT);
        groupe.add(message);

        const actif = new Adw.SwitchRow({ title: 'Activer l\u2019indicateur' });
        window._settings.bind('actif', actif, 'active', Gio.SettingsBindFlags.DEFAULT);
        groupe.add(actif);

        const intervalle = new Adw.SpinRow({
            title: 'Intervalle (secondes)',
            adjustment: new Gtk.Adjustment({ lower: 1, upper: 3600, step_increment: 1, value: 10 }),
        });
        window._settings.bind('intervalle', intervalle, 'value', Gio.SettingsBindFlags.DEFAULT);
        groupe.add(intervalle);

        window.add(page);
    }
}
```
Ouvrir : `gnome-extensions prefs bonjour@exemple.cg`, ou `this.openPreferences()` depuis l'extension. L'extension et `prefs.js` **ne communiquent pas directement** : elles partagent **GSettings** ; l'extension **réagit** à `changed::…`. (`Adw.SpinRow` demande une libadwaita récente : si absent, utiliser `Adw.ActionRow` + `Gtk.SpinButton`.)

## 4. Les fenêtres (Mutter)
```js
_surFocus() {
    const f = global.display.get_focus_window();           // Meta.Window ou null
    if (!f) return;
    console.log(f.get_title(), f.get_wm_class(), f.get_pid());
}

enable() {
    this._connecter(global.display, 'window-created', (display, fenetre) => {
        console.log(`nouvelle fenêtre : ${fenetre.get_title()}`);
        this._connecter(fenetre, 'notify::title', () => console.log('titre changé'));
    });
    // Lister les fenêtres existantes
    for (const acteur of global.get_window_actors()) {
        const f = acteur.meta_window;
        console.log(f.get_title());
    }
    this._connecter(global.workspace_manager, 'active-workspace-changed', () => console.log('autre espace'));
}
```
Quelques méthodes de `Meta.Window` : `get_title()`, `get_wm_class()`, `get_pid()`, `get_frame_rect()`, `minimize()`, `unminimize()`, `activate(global.get_current_time())`, `delete(global.get_current_time())` (ferme poliment), `move_frame(user_op, x, y)`, `get_workspace()`. Selon la version, certaines signatures **changent** (par exemple le maximiser) : **vérifier** pour votre version cible. **Jamais** de lecture lourde dans un rappel appelé à chaque changement de focus ou de titre.

**Piège des signaux sur les fenêtres** : une fenêtre peut être fermée avant la fin d'un traitement asynchrone : tester `fenetre.get_compositor_private()` (ou un drapeau) avant d'agir, ou mémoriser les fenêtres dans une `WeakMap`/`Map` nettoyée à `unmanaged`.

## 5. Les raccourcis clavier globaux
Clé de type `as` dans le schéma (section 2), puis :
```js
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';

enable() {
    this._settings = this.getSettings();
    Main.wm.addKeybinding(
        'raccourci',                                       // nom de la clé GSettings
        this._settings,
        Meta.KeyBindingFlags.IGNORE_AUTOREPEAT,
        Shell.ActionMode.NORMAL | Shell.ActionMode.OVERVIEW,
        () => this._basculer(),
    );
}
disable() {
    Main.wm.removeKeybinding('raccourci');
    this._settings = null;
}
```
La clé GSettings **est** le raccourci : l'utilisateur peut la modifier dans `prefs.js` ; le Shell prend en compte le changement.

## 6. Minuteurs : bonnes pratiques
- `GLib.timeout_add_seconds` pour les actions **à la seconde près** (économie d'énergie) ; `GLib.timeout_add` pour les millisecondes.
- Retourner `GLib.SOURCE_REMOVE` pour un minuteur à usage unique.
- Mettre l'identifiant à `0`/`null` après `Source.remove` ou après `SOURCE_REMOVE` pour éviter un second `remove`.
- **Ne jamais** laisser tourner un minuteur plus vite que nécessaire ; préférer les **signaux** au sondage.

## 7. Lancer des programmes sans bloquer
Reprise du chapitre 11, avec annulation et nettoyage :
```js
import Gio from 'gi://Gio';
Gio._promisify(Gio.Subprocess.prototype, 'communicate_utf8_async', 'communicate_utf8_finish');

async _executer(argv) {
    const proc = Gio.Subprocess.new(argv, Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_PIPE);
    this._processus.add(proc);                                  // un Set mémorisé dans enable()
    try {
        const [sortie, erreur] = await proc.communicate_utf8_async(null, this._annulable);
        if (!proc.get_successful()) throw new Error(erreur.trim());
        return sortie.trim();
    } finally {
        this._processus.delete(proc);
    }
}
disable() {
    this._annulable?.cancel();
    for (const p of this._processus) p.force_exit();
}
```
- **Argument = tableau**, jamais une commande concaténée avec une saisie utilisateur.
- Ne pas lancer de programme **à chaque événement** fréquent.
- Toute exception de `await` doit être attrapée, sinon elle est perdue dans le journal.
- Un programme **détaché** et durable est rarement nécessaire : se poser la question.

## 8. D-Bus : écouter et appeler
**Écouter un signal** (ici : mise en veille du système) :
```js
this._idVeille = Gio.DBus.system.signal_subscribe(
    'org.freedesktop.login1',                  // émetteur
    'org.freedesktop.login1.Manager',          // interface
    'PrepareForSleep',                         // signal
    '/org/freedesktop/login1',                 // chemin d'objet
    null,                                      // filtre sur le premier argument
    Gio.DBusSignalFlags.NONE,
    (connexion, emetteur, chemin, iface, signal, parametres) => {
        const [enVeille] = parametres.deepUnpack();
        console.log(enVeille ? 'va dormir' : 'réveil');
    });
// disable() :
Gio.DBus.system.signal_unsubscribe(this._idVeille);
```
**Appeler une méthode** :
```js
Gio._promisify(Gio.DBusConnection.prototype, 'call', 'call_finish');

const reponse = await Gio.DBus.session.call(
    'org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus', 'ListNames',
    null,                                       // paramètres (GLib.Variant ou null)
    new GLib.VariantType('(as)'),               // type de réponse attendu
    Gio.DBusCallFlags.NONE, -1, this._annulable);
const [noms] = reponse.deepUnpack();
```
Outils d'observation : `gdbus monitor --session`, `busctl --user tree`, `d-spy` (explorateur graphique).

## 9. Modifier le comportement du Shell : `InjectionManager`
Parfois on doit **changer une méthode du Shell lui-même**. Faire ce « monkey patching » à la main est dangereux : on oublie de restaurer. Le Shell fournit un outil :
```js
import { Extension, InjectionManager } from 'resource:///org/gnome/shell/extensions/extension.js';
import { UneClasse } from 'resource:///org/gnome/shell/ui/unfichier.js';      // schéma : classe visée

enable() {
    this._injections = new InjectionManager();
    this._injections.overrideMethod(UneClasse.prototype, '_methode', (originale) => {
        return function (...args) {                       // function, pas flèche : on a besoin de this
            console.log('avant');
            const resultat = originale.call(this, ...args);
            console.log('après');
            return resultat;
        };
    });
}
disable() {
    this._injections.clear();                             // restaure TOUT
    this._injections = null;
}
```
Réflexes : modifier **le moins possible**, toujours appeler l'originale si on ne la remplace pas totalement, **tester la disponibilité** de la méthode (les noms privés `_xxx` changent d'une version à l'autre). Lire le code source de **votre version** de `gnome-shell` (`/usr/share/gnome-shell/` contient les ressources, ou dépôt gitlab.gnome.org/GNOME/gnome-shell).

## 10. Compatibilité entre versions
```js
import * as Config from 'resource:///org/gnome/shell/misc/config.js';
const majeure = parseInt(Config.PACKAGE_VERSION.split('.')[0], 10);
if (majeure >= 48) { /* chemin récent */ } else { /* chemin ancien */ }
```
Principe : lister **dans `metadata.json`** uniquement les versions **réellement testées** ; une API privée qui disparaît fait casser l'extension à la mise à jour du système. Après chaque nouvelle version de GNOME : relire les **notes de portage** de gjs.guide, tester, mettre à jour `shell-version`.

## 11. Déboguer dans le Shell
| Outil | Usage |
|---|---|
| `journalctl -f -o cat /usr/bin/gnome-shell` | **journal en direct** : `console.log`, erreurs, avertissements |
| `gnome-extensions info <uuid>` | état et message d'erreur de chargement |
| **Looking Glass** (`Alt+F2` puis `lg`) | onglets : **Evaluator** (exécuter du JS dans le Shell), **Windows**, **Extensions** (erreurs), **Inspector** (sélectionner un acteur) |
| `dconf watch /` | voir les réglages changer |
| Shell **imbriqué** | essayer sans risquer sa session (voir ci-dessous) |
| `console.trace()`, `new Error().stack` | pile d'appels dans le journal |

Shell imbriqué (fenêtre de test) :
```
dbus-run-session -- gnome-shell --nested --wayland        # versions jusqu'à GNOME 48 environ
dbus-run-session -- gnome-shell --devkit                  # versions récentes (paquet « mutter-devkit » requis)
```
La forme exacte dépend de la version : **vérifier** dans la documentation de votre distribution. L'extension à tester doit être **installée** dans le dossier utilisateur ; activer avec `gnome-extensions enable` dans la fenêtre imbriquée.

Méthode : **un** `console.log` clair au début de `enable()` et `disable()` ; reproduire ; lire le journal ; réduire ; corriger. En cas de gel total : une extension fautive peut se désactiver en session de secours (TTY → `gnome-extensions disable <uuid>`).

## 12. Règles de relecture (extensions.gnome.org)
À lire en entier avant de publier : **gjs.guide → Extensions → Review Guidelines**. L'essentiel :
- code **lisible** (ni minifié, ni obscurci), **sans fichiers inutiles** ;
- **tout** nettoyé à `disable()` (signaux, sources, widgets) ;
- **aucune** création d'objet ni connexion **avant `enable()`** ;
- **pas de `Gtk`/`Adw`** dans `extension.js` ni de code du Shell dans `prefs.js` ;
- **pas de binaires** ni de scripts téléchargés/exécutés sans besoin ; sous-processus **sobres, sans interpréter de saisie**, sans privilèges (`sudo`/`pkexec` à éviter) ;
- **pas de collecte de données** ni d'envoi réseau non annoncé ;
- journal **raisonnable** (pas de messages à chaque tic) ;
- licence compatible (GPL-2.0-or-later usuelle), `metadata.json` correct.

## 13. Sécurité d'une extension
Une extension a les **droits complets de l'utilisateur** : elle lit ses fichiers, voit le clavier global, lance des programmes. Donc :
- n'exécuter **que** des commandes à arguments **fixes** ou **validés** ;
- ne **jamais** faire confiance à ce qui vient du réseau (JSON, noms de fichiers) : valider (chapitre 05) ;
- ne **jamais** utiliser `eval` ni charger du code distant ;
- ne **pas** journaliser de données privées (le journal est lisible).

## À retenir
- Symétrie **`enable` / `disable`** : signaux, sources GLib, widgets, processus, raccourcis, D-Bus, injections.
- **GSettings** = réglages observables ; **`prefs.js`** (processus séparé, GTK4/Adw) partage seulement GSettings avec l'extension.
- Fenêtres : `global.display`, `Meta.Window` ; raccourcis : `Main.wm.addKeybinding` + clé `as`.
- Sous-processus **asynchrones**, annulables, arguments en **tableau** ; D-Bus par `signal_subscribe` et `call`.
- **`InjectionManager`** pour modifier le Shell ; compatibilité **version par version**.
- Débogage : `journalctl`, Looking Glass, Shell imbriqué.

## Exercices
1. Ajoute à « Bonjour » le schéma GSettings et une fenêtre `prefs.js` pour changer le message.
2. Affiche dans l'indicateur le titre de la fenêtre active, mis à jour sur `notify::focus-window`.
3. Ajoute un raccourci clavier configurable qui change le texte de l'indicateur.
4. Fais appel à un programme externe (`date`) toutes les 30 s sans jamais bloquer le bureau, et vérifie à la désactivation qu'aucun processus ne reste (`pgrep date`).
