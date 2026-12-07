# 07 — D-Bus : les événements entre programmes

## Le besoin
Un signal GObject (README 04) ne traverse **pas** les frontières d'un processus. Pour que GNOME Shell prévienne une application, ou qu'un service système (batterie, réseau, veille) prévienne tout le monde, il faut un **bus de messages** entre processus : **D-Bus**.

## Le modèle
```
 programme A ─┐                         ┌─ programme C (service : notifications)
 programme B ─┼──►  BUS (dbus-daemon / dbus-broker)  ◄──┼─ systemd-logind (veille, session)
 Shell GNOME ─┘                         └─ NetworkManager, UPower…
```
- Le **bus de session** : un par utilisateur connecté (applications, Shell, notifications).
- Le **bus système** : un pour la machine (services privilégiés : logind, NetworkManager, UPower, udisks).
- Transport : un **socket Unix** (`$DBUS_SESSION_BUS_ADDRESS`, `/run/dbus/system_bus_socket`). Donc, du point de vue du noyau, **des octets sur un descripteur**, attendus par `epoll` dans la boucle GLib (README 01 et 03).

## Le vocabulaire
| Terme | Rôle | Exemple |
|---|---|---|
| **Nom de bus** | adresse d'un service | `org.freedesktop.Notifications` |
| **Chemin d'objet** | un objet du service | `/org/freedesktop/Notifications` |
| **Interface** | un groupe de membres | `org.freedesktop.Notifications` |
| **Méthode** | appel **avec réponse** (requête/réponse) | `Notify(...)` |
| **Signal** | **diffusion** sans réponse | `NotificationClosed(id, raison)` |
| **Propriété** | valeur lisible/modifiable | `Percentage` (batterie) |

Deux types d'événements sur D-Bus : les **signaux** (un service prévient tous les abonnés) et les **notifications de propriétés** (`PropertiesChanged`).

## Observer le bus
```
gdbus monitor --session                         # tous les messages du bus de session
busctl --user monitor org.freedesktop.Notifications
busctl --system monitor org.freedesktop.login1  # veille, verrouillage de session
dbus-monitor --session "type='signal'"
busctl --user tree org.gnome.Shell              # les objets exposés par le Shell
```
Lancer `notify-send "Titre" "Corps"` pendant qu'un `gdbus monitor` tourne : on voit passer l'appel de méthode `Notify`.

## S'abonner à un signal (Python, Gio)
Exemple : être prévenu **juste avant la mise en veille** (service `logind` sur le bus **système**).
```python
import gi
from gi.repository import Gio, GLib

bus = Gio.bus_get_sync(Gio.BusType.SYSTEM, None)

def veille(connexion, expediteur, chemin, interface, signal, parametres, donnees):
    (se_met_en_veille,) = parametres.unpack()              # signature (b) : un booléen
    print("veille imminente" if se_met_en_veille else "réveil")

id_abo = bus.signal_subscribe(
    "org.freedesktop.login1",                 # expéditeur
    "org.freedesktop.login1.Manager",         # interface
    "PrepareForSleep",                        # membre (signal)
    "/org/freedesktop/login1",                # chemin d'objet
    None,                                     # filtre sur le 1er argument
    Gio.DBusSignalFlags.NONE,
    veille,
    None,
)
GLib.MainLoop().run()
# bus.signal_unsubscribe(id_abo)  quand on n'en a plus besoin
```
La fonction est appelée **dans la boucle principale**, comme n'importe quel événement. Le noyau n'intervient que pour livrer les octets du socket.

## Appeler une méthode
```python
proxy = Gio.DBusProxy.new_for_bus_sync(
    Gio.BusType.SESSION, Gio.DBusProxyFlags.NONE, None,
    "org.freedesktop.Notifications",
    "/org/freedesktop/Notifications",
    "org.freedesktop.Notifications", None)

resultat = proxy.call_sync(
    "Notify",
    GLib.Variant("(susssasa{sv}i)", ("démo", 0, "", "Titre", "Corps du message", [], {}, 5000)),
    Gio.DBusCallFlags.NONE, -1, None)
print("identifiant de la notification :", resultat.unpack()[0])
```
`call_sync` **bloque** la boucle jusqu'à la réponse : à éviter dans une interface. Utiliser `call(...)` avec rappel (asynchrone), comme toujours dans la boucle :
```python
def fini(proxy, res):
    print(proxy.call_finish(res).unpack())
proxy.call("Notify", GLib.Variant(...), Gio.DBusCallFlags.NONE, -1, None, fini)
```

## Surveiller l'apparition d'un service
```python
def apparu(conn, nom, proprietaire):  print(f"{nom} disponible")
def disparu(conn, nom):               print(f"{nom} parti")
Gio.bus_watch_name(Gio.BusType.SESSION, "org.gnome.Shell",
                   Gio.BusNameWatcherFlags.NONE, apparu, disparu)
```
Utile pour réagir au redémarrage d'un service plutôt que de planter.

## Observer les propriétés d'un objet distant
Un `Gio.DBusProxy` **met en cache** les propriétés et émet des signaux quand elles changent :
```python
batterie = Gio.DBusProxy.new_for_bus_sync(
    Gio.BusType.SYSTEM, Gio.DBusProxyFlags.NONE, None,
    "org.freedesktop.UPower", "/org/freedesktop/UPower/devices/DisplayDevice",
    "org.freedesktop.UPower.Device", None)

def change(proxy, modifiees, invalidees):                    # signal « g-properties-changed »
    print(modifiees.unpack())
batterie.connect("g-properties-changed", change)
print(batterie.get_cached_property("Percentage").unpack())    # lecture sans appel réseau
```

## Publier ses propres événements
Un programme peut **exposer** un objet et **émettre** des signaux : les autres programmes s'y abonnent. C'est le moyen de faire parler deux applications (ou une application et une extension du Shell). Avec `Gio.DBusConnection.emit_signal` pour émettre :
```python
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
bus.emit_signal(None, "/org/exemple/Demo", "org.exemple.Demo", "Alerte",
                GLib.Variant("(s)", ("quelque chose est arrivé",)))
```
Test : `gdbus monitor --session` dans un autre terminal.

## Version JavaScript (Shell)
```js
import Gio from 'gi://Gio';

const id = Gio.DBus.system.signal_subscribe(
    'org.freedesktop.login1', 'org.freedesktop.login1.Manager', 'PrepareForSleep',
    '/org/freedesktop/login1', null, Gio.DBusSignalFlags.NONE,
    (conn, exp, chemin, iface, signal, params) => {
        const [veille] = params.deepUnpack();
        log(veille ? 'veille imminente' : 'réveil');
    });
// disable() : Gio.DBus.system.signal_unsubscribe(id);
```
Même appel, même signature : seul le langage change.

## Sécurité
Les signaux du bus **système** sont soumis à des politiques (qui peut parler à quel service). Le bus de session est **ouvert** à tous les processus de l'utilisateur : un service ne doit pas faire confiance à un message sans vérifier l'**expéditeur** et les arguments (inclusion dans `signal_subscribe` du nom d'expéditeur, au lieu de `None`).

## Quand utiliser D-Bus
| Besoin | Moyen |
|---|---|
| Prévenir **tous les programmes** d'un événement système | **signal D-Bus** |
| Demander un service à un autre programme (notifier, verrouiller) | **méthode D-Bus** |
| Lire/surveiller une valeur d'un service (batterie, volume) | **propriété D-Bus** |
| Échange volumineux ou en continu | socket, tube, mémoire partagée |
| Prévenir un objet **du même programme** | signal GObject (04) |
| Arrêt, rechargement envoyés par l'administrateur | signal Unix (02) |

## À retenir
D-Bus transporte **signaux, méthodes et propriétés** entre processus par un socket Unix ; les messages arrivent dans la boucle GLib. Deux bus : session et système. S'abonner, **traiter**, se désabonner ; ne jamais bloquer avec `call_sync` dans une interface.

## Exercices
1. Affiche un message chaque fois que l'ordinateur passe en veille ou se réveille.
2. Envoie une notification avec `Notify` puis écoute `NotificationClosed` pour savoir quand elle disparaît.
3. Lis le pourcentage de batterie et réagis quand il change.
