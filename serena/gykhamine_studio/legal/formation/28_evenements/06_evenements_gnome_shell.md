# 06 — Les événements de GNOME Shell

Ici le code est du **JavaScript** (GJS), exécuté **dans** le processus `gnome-shell` (cours « écran », J1 à J4). Le modèle est identique à celui de GTK : on **se connecte** à des signaux d'objets. Mais les objets sont ceux de **Mutter**, **Clutter** et du **Shell**.

## Les objets émetteurs
| Objet | Contenu | Accès |
|---|---|---|
| `global.stage` | la scène Clutter (racine de tous les acteurs) | `global.stage` |
| `global.display` | le « display » Mutter : fenêtres, focus, écrans | `global.display` |
| `global.workspace_manager` | espaces de travail | `global.workspace_manager` |
| `Main.layoutManager` | moniteurs, barre, zones | `Main.layoutManager` |
| `Main.overview` | la vue d'ensemble (Activités) | `Main.overview` |
| `Main.messageTray` | notifications | `Main.messageTray` |
| `Main.sessionMode` | mode de session (verrouillé, utilisateur) | `Main.sessionMode` |
| une `Meta.Window` | une fenêtre d'application | `fenetre` |
| un acteur St/Clutter | un élément de l'interface | `acteur` |

```js
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
```
Chaque signal doit être **déconnecté** à `disable()` (cours « écran », J4).

## 1. Les fenêtres et le focus (Mutter)
```js
const ids = [];                                               // on mémorise (objet, id) pour disable()
const abonner = (obj, sig, f) => ids.push([obj, obj.connect(sig, f)]);

abonner(global.display, 'window-created', (display, fenetre) => {
    log(`ouverte : ${fenetre.get_title()} (${fenetre.get_wm_class()})`);
    abonner(fenetre, 'notify::title', () => log(`titre : ${fenetre.get_title()}`));
});

abonner(global.display, 'notify::focus-window', () => {
    const f = global.display.get_focus_window();
    log(`focus : ${f ? f.get_title() : 'aucune'}`);
});

abonner(global.display, 'in-fullscreen-changed', () => log('plein écran changé'));
abonner(global.workspace_manager, 'active-workspace-changed', () => log('autre espace de travail'));
abonner(Main.layoutManager, 'monitors-changed', () => log('écrans branchés ou débranchés'));

// disable() :
// ids.forEach(([obj, id]) => obj.disconnect(id)); ids.length = 0;
```
Ce sont des **signaux GObject** (README 04) : des appels immédiats, dans le fil principal du Shell.

Origine des événements : un `window-created` vient d'un message **Wayland** (nouvelle `xdg_toplevel`) ou d'une fenêtre X11 (XWayland) traité par Mutter ; `notify::focus-window` vient d'une décision de Mutter après un clic ou un raccourci. **Le noyau n'est que le premier maillon** : interruption → libinput → Mutter → signal GObject → votre fonction.

## 2. L'interface : événements Clutter
Chaque acteur reçoit les événements d'entrée **s'il est `reactive`**.
```js
const acteur = new St.Button({ label: 'Test', reactive: true, can_focus: true });

acteur.connect('button-press-event', (a, evenement) => {
    const [x, y] = evenement.get_coords();                 // coordonnées sur la SCÈNE
    log(`pression bouton ${evenement.get_button()} en ${x},${y}`);
    return Clutter.EVENT_STOP;                              // consommé
});
acteur.connect('enter-event',  () => log('pointeur entré'));
acteur.connect('leave-event',  () => log('pointeur sorti'));
acteur.connect('key-press-event', (a, ev) => {
    log(`touche ${ev.get_key_symbol()}`);
    return Clutter.EVENT_PROPAGATE;
});
acteur.connect('clicked', () => log('cliqué'));            // St.Button : clic complet (press + release)
```
**Propagation** : l'événement part de l'acteur **sous le pointeur** (test de « pick » dans l'arbre, de l'avant vers l'arrière) et **remonte** vers les parents tant que les gestionnaires renvoient `EVENT_PROPAGATE`. `EVENT_STOP` l'arrête. Les versions récentes (GNOME 48) ajoutent des **gestes Clutter** (`Clutter.ClickGesture`…) remplaçant les « actions » ; le principe reste le même, à vérifier selon la version.

### Intercepter **tous** les événements : `captured-event`
```js
const id = global.stage.connect('captured-event', (stage, evenement) => {
    if (evenement.type() === Clutter.EventType.KEY_PRESS &&
        evenement.get_key_symbol() === Clutter.KEY_Escape) {
        log('Échap vu avant tout le monde');
    }
    return Clutter.EVENT_PROPAGATE;            // ne rien consommer
});
// disable() : global.stage.disconnect(id);
```
`captured-event` sur la scène est **la phase de capture** : on voit **tout**, avant les acteurs. À manier avec prudence : un gestionnaire lent ralentit **tous** les clics du bureau.

## 3. Les raccourcis clavier globaux
```js
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';

// this.getSettings() : GSettings de l'extension, qui déclare « mon-raccourci » (type as)
Main.wm.addKeybinding('mon-raccourci', this.getSettings(),
    Meta.KeyBindingFlags.NONE, Shell.ActionMode.NORMAL,
    () => log('raccourci pressé'));
// disable() : Main.wm.removeKeybinding('mon-raccourci');
```
Le **compositeur** voit les touches avant les applications : seul lui peut implémenter un raccourci **global** (c'est pourquoi une application Wayland ne peut pas le faire, cours « écran », J1).

## 4. La vue d'ensemble et les notifications
```js
abonner(Main.overview, 'showing', () => log('aperçu : ouverture'));
abonner(Main.overview, 'hidden',  () => log('aperçu : fermé'));

abonner(Main.messageTray, 'source-added', (tray, source) => log(`nouvelle source de notifications : ${source.title}`));
Main.notify('Bonjour', 'Message du Shell');                // émettre une notification
```
Phases d'une animation : `showing` (début) → `shown` (fin), `hiding` → `hidden`.

## 5. Inactivité de l'utilisateur
```js
const moniteur = global.backend.get_core_idle_monitor();
const idInactif = moniteur.add_idle_watch(60_000, () => log('inactif depuis 1 minute'));
const idActif   = moniteur.add_user_active_watch(() => log('l\'utilisateur est revenu'));
// disable() : moniteur.remove_watch(idInactif); moniteur.remove_watch(idActif);
```
Le compositeur sait **quand** a eu lieu le dernier mouvement ou touche : c'est la source de l'écran de veille et de la mise en veille automatique.

## 6. D-Bus et services du système
Le Shell **émet et reçoit** des événements D-Bus (batterie, réseau, mise en veille, verrouillage). Voir README 07 et 08 : `Gio.DBus.session.signal_subscribe(...)`, `Gio.Settings` (`changed::clé`).

## 7. Boucle et minuteurs
```js
import GLib from 'gi://GLib';
const t = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT, 5, () => { log('tic'); return GLib.SOURCE_CONTINUE; });
// disable() : GLib.source_remove(t);
```
Pour animer, utiliser plutôt `acteur.ease({...})` (cours « écran », J2), calé sur la trame.

## Un gabarit d'extension qui abonne et désabonne proprement
```js
export default class Observateur extends Extension {
    enable() {
        this._abos = [];
        const abonner = (obj, sig, f) => this._abos.push([obj, obj.connect(sig, f)]);
        abonner(global.display, 'window-created', (d, w) => log(`+ ${w.get_title()}`));
        abonner(Main.overview, 'showing', () => log('aperçu'));
    }
    disable() {
        for (const [obj, id] of this._abos) obj.disconnect(id);
        this._abos = null;
    }
}
```
Les règles de publication des extensions exigent que `disable()` annule tout : signaux, minuteurs, acteurs, raccourcis.

## Observer les événements du Shell
- `journalctl -f -o cat /usr/bin/gnome-shell` : les `log()` et les erreurs ;
- **Looking Glass** (`Alt+F2`, `lg`) : évaluer `global.display.get_focus_window()`, parcourir les acteurs, voir les extensions ;
- `gdbus monitor --session --dest org.gnome.Shell` : les événements D-Bus du Shell.

## À retenir
Le Shell **est** une application GObject : même `connect` / `disconnect`. Les sources sont Mutter (fenêtres), Clutter (entrées sur acteurs), le Shell (aperçu, notifications). `captured-event` voit tout ; `EVENT_STOP` / `EVENT_PROPAGATE` règlent la suite. Tout abonnement doit être défait.

## Exercices
1. Écris une extension qui consigne chaque nouvelle fenêtre et chaque changement de titre.
2. Affiche une notification quand le pointeur et le clavier restent inactifs 30 s.
3. Intercepte `Super+touche` avec `captured-event` puis remplace-le par `addKeybinding` ; compare.
