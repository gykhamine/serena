# J3 — Signaux D-Bus, appels asynchrones et boucle principale

Dans le cours « écran » (J3), on a vu que **tout** tourne dans la **boucle GLib** et qu'un calcul long **gèle le bureau**. Avec D-Bus, la même règle devient vitale : **un appel bloquant vers un autre processus** donne le contrôle à… quelqu'un d'autre.

## Le bus est une source d'événements de la boucle
La connexion au bus est une **socket** (chapitre 01) : la boucle la surveille avec `epoll` comme les autres sources.
```
 boucle GLib ──► attend (epoll) sur : socket Wayland, socket du bus de session, socket du bus système,
                                      minuteurs, descripteurs de fichiers…
   message D-Bus arrivé ──► GDBus le lit ──► appelle VOTRE fonction (réponse, signal, appel de méthode)
```
Votre fonction de rappel **ne doit pas attendre** : tant qu'elle n'a pas rendu la main, **aucun** autre message n'est traité, y compris… la réponse que vous attendez.

## Appels : toujours asynchrones dans le Shell
```js
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

Gio._promisify(Gio.DBusConnection.prototype, 'call', 'call_finish');

async function etatBatterie(annuler) {
    try {
        const rep = await Gio.DBus.system.call(
            'org.freedesktop.UPower', '/org/freedesktop/UPower/devices/DisplayDevice',
            'org.freedesktop.DBus.Properties', 'Get',
            new GLib.Variant('(ss)', ['org.freedesktop.UPower.Device', 'Percentage']),
            new GLib.VariantType('(v)'), Gio.DBusCallFlags.NONE, 2000, annuler);
        // la réponse est « (v) » : un tuple qui contient un variant qui contient un double
        return rep.get_child_value(0).get_variant().get_double();
    } catch (e) {
        if (e.matches(Gio.IOErrorEnum, Gio.IOErrorEnum.CANCELLED)) return null;   // abandon voulu
        logError(e, 'UPower'); return null;
    }
}
```
Trois habitudes **toujours** présentes : un **délai** (2000 ms), un **`Gio.Cancellable`** (`annuler`), et un `try/catch` qui sépare **annulation voulue** et **vraie erreur**. L'objet `DisplayDevice` d'UPower résume l'état énergétique ; vérifiez avec `busctl --system introspect org.freedesktop.UPower /org/freedesktop/UPower/devices/DisplayDevice`.

## Les signaux : s'abonner, se désabonner
```js
const id = Gio.DBus.system.signal_subscribe(
    'org.freedesktop.login1',                 // émetteur (nom)
    'org.freedesktop.login1.Manager',         // interface
    'PrepareForSleep',                        // signal
    '/org/freedesktop/login1',                // chemin
    null,                                     // filtre sur le premier argument (non utilisé)
    Gio.DBusSignalFlags.NONE,
    (conn, expediteur, chemin, iface, signal, params) => {
        const [va_dormir] = params.deepUnpack();           // un booléen
        log(va_dormir ? 'la machine va dormir' : 'la machine vient de se réveiller');
    });
// à la fin :
Gio.DBus.system.signal_unsubscribe(id);
```
`logind` émet `PrepareForSleep(true)` **avant** la veille et `PrepareForSleep(false)` **après** le réveil. C'est ainsi que le Shell sait verrouiller l'écran. **Obligatoirement** `signal_unsubscribe` dans `disable()` d'une extension (J4) : sinon votre fonction continue d'être appelée sur des objets détruits.

## Surveiller un service
```js
const idNom = Gio.bus_watch_name(Gio.BusType.SESSION, 'org.exemple.Compteur',
    Gio.BusNameWatcherFlags.NONE,
    (conn, nom, proprietaire) => log(`${nom} est là (${proprietaire})`),
    (conn, nom) => log(`${nom} est absent`));
// à la fin : Gio.bus_unwatch_name(idNom);
```
Comme en Python (P2), `disparu` est appelé **au démarrage** si le service n'existe pas encore.

## Le grand classique : retour dans le fil
Les fonctions de rappel de GDBus s'exécutent **déjà** dans la boucle principale : pas de verrou à gérer. Les **travailleurs** (processus externes, fils de GLib) doivent **revenir** dans la boucle avant de toucher à l'interface. Les commandes externes se lancent avec `Gio.Subprocess` (asynchrone), jamais avec un appel bloquant.

## Python ou JavaScript : le même schéma
| Idée | Python (P2) | JavaScript |
|---|---|---|
| appel asynchrone | `proxy.call(…, rappel)` + `call_finish` | `await connexion.call(…)` (avec `_promisify`) |
| annulation | `Gio.Cancellable().cancel()` | idem |
| signal | `proxy.connect("g-signal", f)` | `signal_subscribe(…)` ou `proxy.connectSignal(…)` |
| surveiller un nom | `Gio.bus_watch_name` | `Gio.bus_watch_name` |
| désabonnement | `signal_unsubscribe(id)` | `signal_unsubscribe(id)` |

## À retenir
Le bus est une **source d'événements** de la boucle GLib. Dans le Shell comme dans une interface : **aucun appel synchrone**, un **délai**, un **Cancellable**, et **tout abonnement défait** quand on a fini. Un signal est une **diffusion** : l'émetteur ignore qui écoute, c'est pourquoi **chacun** doit nettoyer ses propres abonnements.

## Exercices
1. Écris un script GJS qui affiche le pourcentage de batterie (UPower) toutes les 5 secondes, de façon **asynchrone**, puis un second qui se contente de s'abonner à `PropertiesChanged` de ce même objet.
2. Observe `PrepareForSleep` avec `busctl --system monitor org.freedesktop.login1` pendant une mise en veille.
3. Pourquoi une réponse D-Bus n'arrive-t-elle jamais si on fait un appel **synchrone depuis un rappel** de la même connexion ? Dessine la boucle.
