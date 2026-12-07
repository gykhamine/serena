# J4 — Une extension qui coopère : service D-Bus, réglages et préférences

Objectif : appliquer J1 à J3 en **modifiant le bureau**, avec **trois mécanismes de coopération** dans une seule extension :
1. un **client D-Bus** : l'extension affiche et pilote le **service Python de P3** ;
2. des **réglages GSettings** : l'extension se configure sans être redémarrée ;
3. des **préférences dans un autre processus** : la fenêtre de réglages et le Shell se parlent **uniquement par dconf**.

> Ce chapitre est rédigé d'après l'API de GNOME 45 et suivants (modules ES). Il n'a pas pu être **exécuté** pendant la rédaction (pas de GNOME Shell dans l'environnement de test) : vérifiez les versions dans `metadata.json` et testez par une session imbriquée (voir « Tester » plus bas).

## Structure
```
~/.local/share/gnome-shell/extensions/compteur@exemple.org/
├── metadata.json
├── extension.js                    (dans le processus gnome-shell)
├── prefs.js                        (dans un AUTRE processus)
└── schemas/
    ├── org.gnome.shell.extensions.compteur.gschema.xml
    └── gschemas.compiled           (glib-compile-schemas schemas/)
```
```json
{
  "uuid": "compteur@exemple.org",
  "name": "Compteur partagé",
  "description": "Affiche et incrémente le compteur du service D-Bus org.exemple.Compteur",
  "shell-version": ["47", "48"],
  "settings-schema": "org.gnome.shell.extensions.compteur"
}
```
```xml
<schemalist>
  <schema id="org.gnome.shell.extensions.compteur" path="/org/gnome/shell/extensions/compteur/">
    <key name="afficher-nom" type="b">
      <default>true</default>
      <summary>Afficher le nom du compteur dans la barre</summary>
    </key>
  </schema>
</schemalist>
```
Adapter `shell-version` à votre machine (`gnome-shell --version`).

Le service (P3) est **le même** : `exemples/service.py`. Il doit tourner sur le bus de **votre session** (installer son fichier `.service` d'activation, P3, pour que le bus le lance tout seul).

## `extension.js` : le client D-Bus et les réglages
```js
import GObject from 'gi://GObject';
import Gio from 'gi://Gio';
import St from 'gi://St';
import Clutter from 'gi://Clutter';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';

const XML = `
<node>
  <interface name="org.exemple.Compteur1">
    <method name="Incrementer"><arg type="i" direction="out"/></method>
    <method name="Remettre"/>
    <signal name="Change"><arg type="i" name="valeur"/></signal>
    <property name="Valeur" type="i" access="read"/>
    <property name="Nom" type="s" access="readwrite"/>
  </interface>
</node>`;
const ProxyCompteur = Gio.DBusProxy.makeProxyWrapper(XML);

const Indicateur = GObject.registerClass(
class Indicateur extends PanelMenu.Button {
    _init(reglages) {
        super._init(0.0, 'Compteur partagé');
        this._reglages = reglages;
        this._annuler = new Gio.Cancellable();

        this._label = new St.Label({text: '—', y_align: Clutter.ActorAlign.CENTER});
        this.add_child(this._label);

        this._item = new PopupMenu.PopupMenuItem('Incrémenter');
        this._item.connect('activate', () => this._incrementer());
        this.menu.addMenuItem(this._item);

        // 1. Réglage : se mettre à jour quand « afficher-nom » change (depuis prefs.js, ou gsettings)
        this._idReglage = this._reglages.connect('changed::afficher-nom', () => this._afficher());

        // 2. Nom du service : savoir quand il arrive et part
        this._idNom = Gio.bus_watch_name(Gio.BusType.SESSION, 'org.exemple.Compteur',
            Gio.BusNameWatcherFlags.NONE,
            () => this._connecter(),
            () => this._deconnecter());
    }

    _connecter() {
        // constructeur asynchrone : le dernier argument est un rappel
        this._proxy = new ProxyCompteur(Gio.DBus.session, 'org.exemple.Compteur',
            '/org/exemple/Compteur', (proxy, erreur) => {
                if (erreur) { logError(erreur); return; }
                this._idSignal = proxy.connectSignal('Change', () => this._afficher());
                this._idProps = proxy.connect('g-properties-changed', () => this._afficher());
                this._afficher();
            }, this._annuler);
    }

    _deconnecter() {
        this._liberer();
        this._label.set_text('—');
    }

    _liberer() {
        if (this._proxy) {
            if (this._idSignal) this._proxy.disconnectSignal(this._idSignal);
            if (this._idProps)  this._proxy.disconnect(this._idProps);
        }
        this._proxy = null; this._idSignal = 0; this._idProps = 0;
    }

    _afficher() {
        if (!this._proxy) return;
        const valeur = this._proxy.Valeur;                       // propriété mise en cache par le proxy
        const nom = this._reglages.get_boolean('afficher-nom') ? `${this._proxy.Nom} : ` : '';
        this._label.set_text(`${nom}${valeur}`);
    }

    _incrementer() {
        if (!this._proxy) return;
        this._proxy.IncrementerRemote((resultat, erreur) => {      // asynchrone
            if (erreur) logError(erreur, 'Incrementer');
        });
    }

    destroy() {                                    // appelé par disable() : TOUT défaire
        this._annuler.cancel();
        Gio.bus_unwatch_name(this._idNom);
        this._reglages.disconnect(this._idReglage);
        this._liberer();
        super.destroy();
    }
});

export default class CompteurExtension extends Extension {
    enable() {
        this._indicateur = new Indicateur(this.getSettings());
        Main.panel.addToStatusArea(this.uuid, this._indicateur);
    }
    disable() {
        this._indicateur.destroy();
        this._indicateur = null;
    }
}
```
Points à voir :
- **Aucun** appel synchrone ; un **`Cancellable`** défait les appels en cours.
- **Quatre abonnements** (`changed::`, `bus_watch_name`, `connectSignal`, `g-properties-changed`) : **chacun défait** dans `destroy()` (règle des signaux, J3).
- Si le service est absent, l'indicateur affiche `—` ; quand il apparaît, il se connecte **sans redémarrage** : c'est `bus_watch_name`.
- Si l'API de votre version diffère (rappel du constructeur, signature du proxy), le principe reste : proxy asynchrone, abonnements défaits.

## `prefs.js` : un autre processus
```js
import Adw from 'gi://Adw';
import Gio from 'gi://Gio';
import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

export default class CompteurPrefs extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const reglages = this.getSettings();
        const page = new Adw.PreferencesPage();
        const groupe = new Adw.PreferencesGroup({title: 'Affichage'});
        const ligne = new Adw.SwitchRow({title: 'Afficher le nom du compteur'});
        reglages.bind('afficher-nom', ligne, 'active', Gio.SettingsBindFlags.DEFAULT);
        groupe.add(ligne);
        page.add(groupe);
        window.add(page);
    }
}
```
`prefs.js` **n'importe rien** de `extension.js` et **ne peut pas** : ce sont deux processus. La **seule** communication est `reglages.bind(…)` d'un côté et `connect('changed::afficher-nom')` de l'autre.

## Tester
```
glib-compile-schemas ~/.local/share/gnome-shell/extensions/compteur@exemple.org/schemas/
dbus-run-session -- gnome-shell --nested --wayland        # une session imbriquée (selon les versions : --devkit)
gnome-extensions enable compteur@exemple.org
gnome-extensions prefs  compteur@exemple.org               # le processus de préférences
journalctl -f -o cat /usr/bin/gnome-shell                  # les erreurs et les log()
gsettings --schemadir ~/.local/share/gnome-shell/extensions/compteur@exemple.org/schemas \
          set org.gnome.shell.extensions.compteur afficher-nom false
```
Sous GNOME récent, une extension **nouvelle** n'est chargée qu'après une **nouvelle session** (déconnexion), ou dans la session imbriquée. Attention : la session imbriquée a **son propre bus** et **sa propre base dconf** si vous lancez `dbus-run-session`, ce qui est justement l'intérêt (P4, piège de l'environnement) mais exige d'y démarrer **aussi** le service Python.

## Le tableau complet des coopérations
```
 service.py (Python) ──── bus ───►  extension.js (gnome-shell)      « Change », « Valeur »
 prefs.js (processus A) ── dconf ─►  extension.js (processus B)      « changed::afficher-nom »
 gsettings (terminal) ─── dconf ─►  extension.js, prefs.js           même signal, même valeur
 busctl (terminal) ────── bus ───►  service.py                       « Incrementer »
```
Quatre programmes, trois langages, **aucune** mémoire partagée explicite : tout passe par le bus ou par dconf.

## À retenir
Une extension qui coopère combine un **client D-Bus asynchrone** (proxy, `bus_watch_name`), des **réglages observés** (`changed::`) et des **préférences hors du Shell** qui ne lui parlent que par **dconf**. La discipline est la même qu'en J3 : **aucun appel bloquant**, **tout défaire** dans `disable()`.

## Exercices
1. Ajoute au menu un élément « Remettre à zéro » qui appelle `RemettreRemote`.
2. Fais lire par l'extension la clé `pas` du schéma `org.exemple.compteur` (celui du service, P4 ; à installer dans `~/.local/share/glib-2.0/schemas/` puis `glib-compile-schemas`), affiche-la dans le menu, puis change-la avec `gsettings set` et observe.
3. Tue le service pendant que l'extension tourne, puis relance-le : décris, message par message (`busctl --user monitor`), ce qui se passe.
