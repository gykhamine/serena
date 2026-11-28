# P1 — Les bus : le modèle D-Bus et un premier client Python

Dans la partie JavaScript, on a vu le **bureau** comme un ensemble de services. Ici, c'est **votre programme Python** qui entre sur le bus.

## Le bus : un processus qui route
```
 Programme A ──┐                          ┌── Programme C (notifications)
 Programme B ──┼──► BUS (dbus-broker) ────┤
 Votre script ─┘     annuaire + routage    └── Programme D (batterie)
```
Chaque programme ouvre **une** connexion (une socket Unix, chapitre 01) vers le bus. Le bus :
1. **donne un nom unique** à chaque connexion (`:1.42`) ;
2. tient l'**annuaire des noms** (« qui possède `org.freedesktop.Notifications` ? ») ;
3. **route** chaque message vers son destinataire, et **diffuse** les signaux à ceux qui les ont demandés ;
4. **applique les règles** (qui peut parler à qui) ;
5. **lance à la demande** un service absent (activation, P3).

Sous Fedora, c'est `dbus-broker`, qui remplace le `dbus-daemon` historique : même protocole, mêmes outils.

| Bus | Adresse | Pour |
|---|---|---|
| **Session** | `$DBUS_SESSION_BUS_ADDRESS` = `unix:path=/run/user/1000/bus` | le bureau d'**un** utilisateur : notifications, réglages, applications |
| **Système** | `/run/dbus/system_bus_socket` | la **machine** : réseau, énergie, matériel, systemd |

## Comment on désigne quelque chose : quatre étages
```
 nom du service   : org.freedesktop.Notifications      QUI    (annuaire du bus)
 chemin d'objet   : /org/freedesktop/Notifications     QUEL objet dans ce service
 interface        : org.freedesktop.Notifications      QUEL ensemble de fonctions
 membre           : Notify                              QUELLE méthode / signal / propriété
```
- **Nom unique** `:1.42` : attribué par le bus, éphémère. **Nom connu** `org.exemple.Compteur` : choisi par le service (notation DNS inversée), stable.
- Un **service** expose un **arbre d'objets** (`/org/exemple/Compteur`, `/org/exemple/Compteur/Liste/3`…). Chaque objet implémente des **interfaces**.
- Une interface contient trois sortes de membres : **méthodes** (appel → réponse), **signaux** (diffusion, sans réponse), **propriétés** (valeurs typées lisibles, parfois modifiables).

## Les quatre messages
| Type | Sens | Exemple |
|---|---|---|
| `METHOD_CALL` | client → service | `Notify("Titre", …)` |
| `METHOD_RETURN` | service → client | l'identifiant de la notification |
| `ERROR` | service → client | `org.freedesktop.DBus.Error.UnknownMethod` |
| `SIGNAL` | service → **tous les abonnés** | `NotificationClosed` |

## Les types : les signatures
Chaque valeur a un type décrit par une chaîne **signature**.
| Code | Type | Python (`GLib.Variant`) |
|---|---|---|
| `b` | booléen | `True` |
| `i` / `u` / `x` / `t` | entier 32 bits signé / non signé / 64 bits signé / non signé | `int` |
| `d` | flottant | `float` |
| `s` / `o` | chaîne / chemin d'objet | `str` |
| `as` | tableau de chaînes | `list[str]` |
| `a{sv}` | dictionnaire chaîne → valeur quelconque | `dict` |
| `(si)` | structure (chaîne, entier) | `tuple` |
| `v` | « variant » : valeur + son type | `GLib.Variant` |
| `h` | **descripteur de fichier** (chapitre 01) | indice dans la liste des fds |

Les arguments d'une méthode forment toujours un **tuple** : une méthode qui prend une chaîne reçoit la signature `(s)`.

```python
from gi.repository import GLib
v = GLib.Variant("(si)", ("bonjour", 3))
print(v.get_type_string(), v.unpack())            # (si) ('bonjour', 3)
d = GLib.Variant("a{sv}", {"nom": GLib.Variant("s", "x"), "n": GLib.Variant("i", 4)})
print(d.unpack())                                 # {'nom': 'x', 'n': 4}
```

## Observer avant de programmer
```
busctl --user list                                 # tous les noms sur le bus de session
busctl --user tree org.gnome.Shell                 # l'arbre d'objets d'un service
busctl --user introspect org.freedesktop.portal.Desktop /org/freedesktop/portal/desktop
busctl --user monitor                              # tous les messages en direct
busctl --system list                               # le bus système
gdbus introspect --session --dest org.freedesktop.DBus --object-path /org/freedesktop/DBus
```
Interface graphique : **d-spy** (`sudo dnf install d-spy`) : on parcourt les noms, les objets, on appelle les méthodes à la souris. Chaque objet répond à `org.freedesktop.DBus.Introspectable.Introspect` (un document XML décrivant ses interfaces) : c'est ce qui rend ces outils possibles.

## Interfaces standard, présentes presque partout
| Interface | Contenu |
|---|---|
| `org.freedesktop.DBus.Peer` | `Ping`, `GetMachineId` |
| `org.freedesktop.DBus.Introspectable` | `Introspect` |
| `org.freedesktop.DBus.Properties` | `Get`, `Set`, `GetAll`, signal `PropertiesChanged` |
| `org.freedesktop.DBus.ObjectManager` | `GetManagedObjects`, signaux `InterfacesAdded` / `InterfacesRemoved` |
| `org.freedesktop.DBus` (sur le bus lui-même) | `ListNames`, `GetNameOwner`, `RequestName`, `AddMatch`, signal `NameOwnerChanged` |

## Premier client Python : parler au bus lui-même
En Python, la voie la plus simple et toujours présente avec PyGObject est **Gio** (GDBus). Le bus est lui-même un service D-Bus (`org.freedesktop.DBus`).
```python
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)       # connexion au bus de session
print("mon nom unique :", bus.get_unique_name())        # ex. :1.42

def appeler(nom, chemin, iface, methode, params=None, type_reponse=None):
    return bus.call_sync(nom, chemin, iface, methode, params,
                         GLib.VariantType(type_reponse) if type_reponse else None,
                         Gio.DBusCallFlags.NONE, 2000, None)    # délai : 2000 ms

BUS = ("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus")
noms = appeler(*BUS, "ListNames", None, "(as)").unpack()[0]
print(len(noms), "noms :", sorted(noms)[:5])

pid = appeler(*BUS, "GetConnectionUnixProcessID",
              GLib.Variant("(s)", ("org.freedesktop.DBus",)), "(u)").unpack()[0]
print("pid du bus :", pid)
```
Les arguments sont un **`GLib.Variant` de type tuple** ; la réponse est un `GLib.Variant` à `unpack()`er. C'est **synchrone** : le programme attend la réponse (P2 explique pourquoi il faut l'éviter dans une interface).

## Le même appel avec un *proxy*
Un **proxy** est un objet local qui **représente** un objet distant : on lui dit une fois le nom, le chemin et l'interface.
```python
proxy = Gio.DBusProxy.new_sync(bus, Gio.DBusProxyFlags.NONE, None,
                               "org.freedesktop.DBus", "/org/freedesktop/DBus",
                               "org.freedesktop.DBus", None)
r = proxy.call_sync("ListNames", None, Gio.DBusCallFlags.NONE, -1, None)   # -1 : délai par défaut
print(r.unpack()[0][:3])
```
Quand le service publie des propriétés, le proxy les **met en cache** (`proxy.get_cached_property("Valeur")`) et les tient à jour tout seul (P2).

## Sous le capot : D-Bus n'est qu'une socket et des octets
Pour se convaincre qu'il n'y a pas de magie : `exemples/brut.py` se connecte à la socket du bus **sans aucune bibliothèque D-Bus**, s'authentifie, et envoie un `Hello()` fabriqué octet par octet.
```python
s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
s.connect("/run/user/1000/bus")
s.sendall(b"\0AUTH EXTERNAL " + str(os.getuid()).encode().hex().encode() + b"\r\n")
print(s.recv(256))               # b'OK 93bb059a…\r\n'  → le bus nous accepte
```
- `AUTH EXTERNAL` + l'uid en hexadécimal : le bus **vérifie auprès du noyau** (`SO_PEERCRED`, chapitre 01) que c'est bien vrai.
- Le premier message obligatoire est `Hello()` : le bus répond par notre **nom unique**.
- Un message = un **en-tête** (type, numéro de série, chemin, interface, membre, destinataire, signature) + un **corps** (les arguments), aligné sur 4 ou 8 octets.

## Les bibliothèques Python, en bref
| Bibliothèque | Remarque |
|---|---|
| **Gio** (PyGObject) | fournie avec GTK ; même boucle GLib que l'interface ; **celle du cours** |
| `dasbus` | par-dessus Gio, plus « pythonique » ; utilisée dans l'installateur Fedora |
| `dbus-python` | ancienne, en C ; encore répandue, évitée pour les nouveaux projets |
| `jeepney`, `dbus-fast` | pur Python (asyncio ou sans boucle) ; utiles hors GNOME |

Toutes parlent **le même protocole** : ce que l'on apprend ici se transpose.

## À retenir
Un **bus** est un processus qui connecte tous les programmes par une socket Unix, tient un **annuaire de noms** et **route** quatre sortes de messages. On désigne une cible par **nom + chemin + interface + membre**. Les valeurs sont typées par des **signatures**. `busctl`, `gdbus` et **d-spy** permettent de tout observer **avant** d'écrire du code.

## Exercices
1. Affiche, pour chaque nom de `ListNames`, le **pid** du propriétaire (`GetConnectionUnixProcessID`) et le nom du programme (`/proc/<pid>/comm`).
2. Avec `busctl --user introspect`, retrouve les méthodes de `org.freedesktop.DBus` et appelle `GetId` avec `gdbus call`.
3. Fais la même chose que le 1 sur le bus **système** (`Gio.BusType.SYSTEM`) et compare le nombre de noms.
