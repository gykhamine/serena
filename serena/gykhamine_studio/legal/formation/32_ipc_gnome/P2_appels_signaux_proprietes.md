# P2 — Appels asynchrones, signaux et propriétés : vivre avec la boucle

P1 a fait un appel **synchrone** : le programme attend. C'est le piège principal de D-Bus.

## Le problème : l'attente gèle tout
Un `call_sync` **bloque le fil** jusqu'à la réponse. Si le service est lent, absent, ou en train d'être lancé par le bus, votre fenêtre ne se redessine plus (cours « écran », P2 : tant que la fonction ne rend pas la main, aucune trame). Dans un **script** qui fait une seule chose, c'est acceptable. Dans une **application graphique** ou un **service**, c'est une faute.

| | Synchrone (`call_sync`) | Asynchrone (`call` + `call_finish`) |
|---|---|---|
| Fil | bloqué | libre, la boucle continue |
| Code | linéaire, simple | une fonction de rappel |
| Usage | scripts, tests, outils en ligne de commande | interfaces, services |

## La boucle principale doit tourner
Les réponses, les signaux, les changements de propriétés arrivent **dans la boucle GLib** (cours « écran », J3/P2). Sans `GLib.MainLoop().run()` (ou `app.run()` pour GTK), rien n'arrive.
```python
boucle = GLib.MainLoop()
# … configuration des appels et des abonnements …
boucle.run()          # tourne jusqu'à boucle.quit() ; consomme 0 % de CPU au repos (epoll)
```

## Un appel asynchrone
```python
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

boucle = GLib.MainLoop()

def reponse(proxy, resultat):
    try:
        valeur = proxy.call_finish(resultat).unpack()      # lève GLib.Error en cas d'échec
        print("réponse :", valeur)
    except GLib.Error as e:
        print("échec :", e.message)
    boucle.quit()

def pret(source, resultat):
    proxy = Gio.DBusProxy.new_for_bus_finish(resultat)     # création du proxy : aussi asynchrone
    proxy.call("Incrementer", None, Gio.DBusCallFlags.NONE, 2000, None, reponse)   # 2 s max

Gio.DBusProxy.new_for_bus(Gio.BusType.SESSION, Gio.DBusProxyFlags.NONE, None,
                          "org.exemple.Compteur", "/org/exemple/Compteur",
                          "org.exemple.Compteur1", None, pret)
boucle.run()
```
Le schéma est toujours le même : **lancer** (`xxx`) avec une fonction de rappel, puis **terminer** (`xxx_finish`) dans ce rappel. Le service est celui de P3 ; l'exemple complet est `exemples/client_async.py`.

## Les erreurs : trois familles
Toute erreur arrive sous forme de `GLib.Error`. On l'identifie par son **domaine** et son **code**.
```python
def decrire(e):
    if e.matches(Gio.dbus_error_quark(), Gio.DBusError.SERVICE_UNKNOWN):  return "service absent"
    if e.matches(Gio.io_error_quark(), Gio.IOErrorEnum.TIMED_OUT):         return "délai dépassé"
    if e.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):         return "annulé"
    return Gio.DBusError.get_remote_error(e) or e.message                  # nom d'erreur du service
```
| Situation | Ce que vous observez |
|---|---|
| Nom absent, non activable | `ServiceUnknown` (`org.freedesktop.DBus.Error.ServiceUnknown`) |
| Service lent ou muet | `TIMED_OUT` après le délai donné (**toujours en donner un** pour un service non maîtrisé) |
| Vous annulez | `CANCELLED` |
| Le service refuse | un nom d'erreur choisi par lui, ex. `org.exemple.Compteur1.Error.Refuse` ; `Gio.DBusError.is_remote_error(e)` vaut `True` |
| Méthode inconnue | `UnknownMethod` |

Tous ces cas ont été exécutés pour ce cours (voir P3 pour le service).

## Annuler : `Gio.Cancellable`
```python
annuler = Gio.Cancellable()
proxy.call("Lent", None, Gio.DBusCallFlags.NONE, 5000, annuler, reponse)
# plus tard, par exemple quand la fenêtre se ferme :
annuler.cancel()              # le rappel est appelé avec l'erreur CANCELLED
```
Règle : **un `Cancellable` par fenêtre ou par opération**, annulé dans `close-request` / `destroy`, sinon le rappel peut s'exécuter sur un widget qui n'existe plus.

## Les signaux : être prévenu
Un **signal** est diffusé à **tous** les abonnés ; l'émetteur ne sait pas combien ils sont. Deux façons de s'abonner.

**1. Via un proxy** (signaux d'**un objet connu**) :
```python
def signal(proxy, expediteur, nom_signal, parametres):
    print("signal", nom_signal, parametres.unpack())          # ex. Change (3,)
proxy.connect("g-signal", signal)
```

**2. Via une règle de filtrage sur la connexion** (n'importe quel émetteur) :
```python
def changement(conn, expediteur, chemin, iface, signal, params):
    nom, ancien, nouveau = params.unpack()
    print(nom, repr(ancien), "→", repr(nouveau))               # un nom apparaît, disparaît ou change de propriétaire
bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged",
                     "/org/freedesktop/DBus", None, Gio.DBusSignalFlags.NONE, changement)
```
Sous le capot, c'est un appel à `AddMatch` : le **bus** ne transmet que les signaux qui correspondent à une règle. Sans abonnement, rien n'arrive (et le bus ne gaspille pas de messages).

## Surveiller un service : arrive, disparaît, revient
Un service peut démarrer après vous, planter, être relancé. Plutôt que de deviner, **surveiller son nom** :
```python
def apparu(conn, nom, proprietaire): print("apparu :", nom, proprietaire)
def disparu(conn, nom):              print("disparu :", nom)
Gio.bus_watch_name(Gio.BusType.SESSION, "org.exemple.Compteur",
                   Gio.BusNameWatcherFlags.NONE, apparu, disparu)
```
`disparu` est aussi appelé **au démarrage** si le service est absent : c'est l'état initial, pas un incident. C'est le bon endroit pour griser un bouton ou réafficher « service indisponible ».

## Les propriétés : un état partagé, observable
Une **propriété** est une valeur typée portée par une interface. Le proxy la **met en cache** et la tient à jour avec `PropertiesChanged` :
```python
print(proxy.get_cached_property("Valeur").unpack())           # lecture locale, sans message
proxy.connect("g-properties-changed",
              lambda p, changees, invalidees: print(changees.unpack()))   # {'Valeur': 3}
```
Lecture et écriture **explicites** (valable même sans cache) :
```python
bus.call_sync(nom, chemin, "org.freedesktop.DBus.Properties", "Set",
              GLib.Variant("(ssv)", (iface, "Nom", GLib.Variant("s", "x"))),
              None, Gio.DBusCallFlags.NONE, -1, None)
```
Propriété ou méthode ? Une **propriété** est un **état** (le volume, la valeur) ; une **méthode** est une **action** (monter le volume, incrémenter). Un état que d'autres veulent suivre → propriété + `PropertiesChanged`. Un événement ponctuel (« la notification s'est fermée ») → signal.

## Ne pas bloquer la boucle : les deux pièges
1. **Un calcul long dans un rappel** gèle tout, comme dans l'interface. Soit on le découpe (`GLib.idle_add`), soit on le confie à un **fil** (`threading`) qui rend son résultat par `GLib.idle_add(fonction, résultat)`, seul moyen sûr de revenir dans le fil principal.
2. **`call_sync` dans un rappel** : on attend dans la boucle qui devrait nous livrer la réponse (blocage ou délai dépassé). **Aucun appel synchrone dans un rappel.**

## asyncio
PyGObject récent (3.50 et suivants) sait faire tourner **asyncio au-dessus de la boucle GLib** (`gi.events`), ce qui permet d'écrire `await` à la place des rappels. Vérifier sa version : `python3 -c "import gi; print(gi.__version__)"`. Les bibliothèques pur-asyncio (`dbus-fast`) existent aussi, mais ne partagent **pas** la boucle de GTK ; pour une application GNOME, rester sur Gio.

## À retenir
Un appel **synchrone** bloque le fil ; en graphique, on utilise `call` / `call_finish` avec **délai** et **Cancellable**. Les erreurs arrivent en `GLib.Error` (domaine D-Bus, E/S ou nom d'erreur du service). Les **signaux** exigent un **abonnement** (règle de filtrage côté bus) ; les **propriétés** sont mises en cache par le proxy. **`bus_watch_name`** dit quand un service apparaît ou disparaît.

## Exercices
1. Écris un client qui affiche « service indisponible » tant que `org.exemple.Compteur` est absent, et sa valeur dès qu'il apparaît (`bus_watch_name` + propriété).
2. Lance le service de P3, tue-le (`kill`), relance-le : ton client doit suivre sans redémarrer.
3. Appelle un service avec un délai de 1 ms et décris l'erreur obtenue.
