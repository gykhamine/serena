# 16 — Extensions : préférences, débogage, publication et portage

## Les préférences : `prefs.js`
La fenêtre de préférences d'une extension utilise **GTK 4 + libadwaita**, dans un **processus séparé** du Shell. Elle partage les valeurs avec `extension.js` via **GSettings**.

### 1. Le schéma
`schemas/org.gnome.shell.extensions.bonjour.gschema.xml` :
```xml
<?xml version="1.0" encoding="UTF-8"?>
<schemalist>
  <schema id="org.gnome.shell.extensions.bonjour"
          path="/org/gnome/shell/extensions/bonjour/">
    <key name="afficher-icone" type="b">
      <default>true</default>
      <summary>Afficher l'icône dans la barre</summary>
    </key>
    <key name="message" type="s">
      <default>'Bonjour'</default>
      <summary>Texte de la notification</summary>
    </key>
  </schema>
</schemalist>
```
L'identifiant commence par `org.gnome.shell.extensions.` et doit correspondre à `settings-schema` dans `metadata.json`. Pour tester à la main : `glib-compile-schemas schemas/` ; `gnome-extensions pack` inclut et compile le schéma selon les versions.

### 2. `prefs.js`
```js
import Adw from 'gi://Adw';
import Gio from 'gi://Gio';

import {ExtensionPreferences, gettext as _} from
    'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

export default class BonjourPrefs extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const reglages = this.getSettings();
        window._reglages = reglages;           // garder une référence pendant la vie de la fenêtre

        const page = new Adw.PreferencesPage({
            title: _('Général'),
            icon_name: 'dialog-information-symbolic',
        });
        const groupe = new Adw.PreferencesGroup({title: _('Apparence')});
        page.add(groupe);

        const interrupteur = new Adw.SwitchRow({title: _('Afficher l’icône')});
        groupe.add(interrupteur);

        const message = new Adw.EntryRow({title: _('Message')});
        groupe.add(message);

        window.add(page);

        reglages.bind('afficher-icone', interrupteur, 'active', Gio.SettingsBindFlags.DEFAULT);
        reglages.bind('message', message, 'text', Gio.SettingsBindFlags.DEFAULT);
    }
}
```
Attention : l'import vient de `…/Shell/Extensions/js/…` (avec majuscules) pour `prefs.js`, de `…/shell/extensions/…` pour `extension.js`. **Pas d'import de `St`, `Main`, `Clutter`** ici : ces modules n'existent que dans le Shell.

### 3. Lire les réglages dans `extension.js`
```js
enable() {
    this._reglages = this.getSettings();
    this._idReglage = this._reglages.connect('changed::afficher-icone', () => this._appliquer());
    this._appliquer();
}
_appliquer() {
    if (this._indicateur)
        this._indicateur.visible = this._reglages.get_boolean('afficher-icone');
}
disable() {
    this._reglages.disconnect(this._idReglage);
    this._reglages = null;
    // + détruire l'indicateur
}
```
`gnome-extensions prefs bonjour@exemple.org` ouvre la fenêtre.

## Développer et déboguer

### Session imbriquée (le moyen sûr)
Lancer un deuxième Shell dans une fenêtre, sans toucher à ta vraie session :
```bash
# GNOME 49 et suivants
dbus-run-session gnome-shell --devkit --wayland

# GNOME 48 et précédents
dbus-run-session gnome-shell --nested --wayland
```
Variables de débogage utiles :
```bash
export G_MESSAGES_DEBUG=all
export SHELL_DEBUG=all        # affiche la pile JavaScript sur les avertissements/erreurs
dbus-run-session gnome-shell --devkit --wayland
```
Il faut le paquet du *devkit* de Mutter selon la distribution. Une session imbriquée **n'est pas parfaitement isolée** : ne la considère pas comme un bac à sable total.

Sous **X11**, on peut relancer le Shell en direct : `Alt+F2`, puis `restart`. Sous Wayland : déconnexion/reconnexion (ou session imbriquée).

### Les journaux
```bash
journalctl -f -o cat /usr/bin/gnome-shell        # suivre les messages du Shell
```
Dans ton code, utilise `console` :
```js
console.debug('seulement pour le développement');
console.warn('situation inattendue');
console.error('erreur de programmation');
```
Garde le journal **minimal** : tout va dans le journal système.

### Looking Glass (`Alt+F2`, puis `lg`)
L'inspecteur du Shell :
- **Evaluator** : une console JavaScript dans le Shell (`Main`, `St`, `global`, `stage` sont déjà définis) ;
- **Inspecteur d'acteurs** (icône cible) : survole un élément, clique, vois sa classe, ses propriétés, son style ;
- **Extensions** : état et erreurs de chaque extension.

### La console GJS
`gjs-console` : essayer du JavaScript pur (sans les modules du Shell).

### `gnome-extensions info`
```bash
gnome-extensions info bonjour@exemple.org
```
Indique l'état (activée, erreur, version non supportée) et le message d'erreur.

## Publier sur extensions.gnome.org (EGO)
1. Empaquette : `gnome-extensions pack` produit un `.shell-extension.zip`.
2. Envoie-le sur `extensions.gnome.org` (compte requis).
3. Les **relecteurs** examinent le code **avant** publication. Lis les *Review Guidelines* et les *Best Practices* sur `gjs.guide` avant de soumettre : nettoyage dans `disable()`, code lisible (pas de code obscurci ni minifié), pas de processus ou de réseau injustifiés, licence compatible, métadonnées correctes, pas de code inutile.

Une extension est **mise à jour à chaque version de GNOME** : prévois du temps de maintenance.

## Porter une extension d'une version à l'autre
La **liste des versions du Shell** est dans `metadata.json`. Chaque version a un guide de portage sur `gjs.guide/extensions/upgrading/`. Quelques jalons :

| Version | Changement notable |
|---|---|
| **45** | passage aux **modules ES** (`import`, `export default class … extends Extension`) |
| **48** | la propriété `vertical` des widgets St est dépréciée (utiliser `orientation`) |
| **49** | session imbriquée : `--devkit` remplace `--nested` |
| **51** | `disable()` ne peut plus être `async` ; `vertical` supprimé ; `St.ReducedMotion` ; `St.ButtonMask.ONE/TWO/THREE` renommés `PRIMARY/MIDDLE/SECONDARY` ; `menu.open()`/`close()` avec objet de paramètres ; `Shell.GLSLEffect` et `ui/pointerWatcher.js` supprimés ; `Gio.DBus.makeProxyWrapper()` renvoie une classe (à instancier avec `new`) ; contrôleurs d'événements Clutter |

### Cibler plusieurs versions
```json
"shell-version": ["50", "51"]
```
et, dans le code, un test de version si l'API diffère :
```js
import {PACKAGE_VERSION} from 'resource:///org/gnome/shell/misc/config.js';

const majeure = Number.parseInt(PACKAGE_VERSION.split('.')[0]);
if (majeure >= 51) {
    // API 51
} else {
    // ancienne API
}
```
Méthode de portage :
1. lis le guide de la version cible sur `gjs.guide` ;
2. ajoute la version à `shell-version` ;
3. teste en session imbriquée ; lis les erreurs (`journalctl`, Looking Glass) ;
4. corrige, retire les API dépréciées ;
5. republie.

## Check-list avant de livrer
- [ ] `metadata.json` valide ; `uuid` = nom du dossier ;
- [ ] `enable()` crée, `disable()` détruit **tout** (testé : activer/désactiver plusieurs fois) ;
- [ ] aucun `async disable()` ; aucune importation de GTK dans `extension.js` ;
- [ ] pas d'erreur dans `journalctl` ni dans `gnome-extensions info` ;
- [ ] respecte le mouvement réduit et les thèmes ;
- [ ] préférences testées avec `gnome-extensions prefs` ;
- [ ] testé sur chaque version annoncée dans `shell-version`.

## À retenir
Préférences = GSettings + `prefs.js` (GTK 4/Adw, autre processus). Déboguer avec la session `--devkit`, `journalctl`, Looking Glass. Publier sur EGO après relecture. Porter à chaque version avec les guides de `gjs.guide`.

## Exercices
1. Ajoute à l'extension « Bonjour » un schéma, une page de préférences et lis le réglage dans `extension.js`.
2. Lance une session imbriquée et active l'extension ; regarde le journal.
3. Dans Looking Glass, évalue `Main.panel` puis inspecte ton indicateur.
