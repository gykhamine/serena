# P3 — Publier son propre service sur le bus

Jusqu'ici on était **client**. Ici, votre programme devient un **service** : d'autres processus (Python, JavaScript, `busctl`, une extension GNOME) l'appellent. C'est le cœur du travail collaboratif : **un processus détient l'état, les autres le consultent et le modifient**.

Le service d'exemple est un **compteur** : une méthode `Incrementer`, un signal `Change`, une propriété `Valeur`, et un réglage GSettings (`pas`, P4) qui dit de combien on incrémente. Le code complet est dans `exemples/service.py`.

## Les quatre étapes
```
1. Décrire l'interface        (XML : méthodes, signaux, propriétés, types)
2. Réclamer un nom            Gio.bus_own_name(…)           ← l'annuaire du bus
3. Enregistrer un objet       connection.register_object(chemin, interface, …)
4. Répondre aux appels        un rappel par catégorie : méthode, lecture, écriture
```

## 1. L'interface en XML
```python
XML = """
<node>
  <interface name="org.exemple.Compteur1">
    <method name="Incrementer">
      <arg type="i" name="nouvelle_valeur" direction="out"/>
    </method>
    <method name="Remettre"/>
    <signal name="Change">
      <arg type="i" name="valeur"/>
    </signal>
    <property name="Valeur" type="i" access="read"/>
    <property name="Nom" type="s" access="readwrite"/>
  </interface>
</node>
"""
```
Ce XML est **le contrat** : GDBus s'en sert pour **vérifier** les appels (type d'argument faux, méthode inconnue → erreur renvoyée **sans que votre code soit appelé**) et pour répondre à `Introspect`. Conventions : nom d'interface en **DNS inversé**, **numéro de version** à la fin (`Compteur1`) pour pouvoir publier un jour une `Compteur2` sans casser les clients.

## 2 et 3. Nom et objet
```python
class Compteur:
    def bus_obtenu(self, conn, nom):                     # la connexion au bus est prête
        self.conn = conn
        noeud = Gio.DBusNodeInfo.new_for_xml(XML)
        conn.register_object("/org/exemple/Compteur", noeud.interfaces[0],
                             self.appel, self.lire, self.ecrire)

    def nom_obtenu(self, conn, nom): print("nom obtenu :", nom)
    def nom_perdu(self, conn, nom):                       # nom pris par un autre, ou bus parti
        print("nom perdu :", nom); self.boucle.quit()

Gio.bus_own_name(Gio.BusType.SESSION, "org.exemple.Compteur", Gio.BusNameOwnerFlags.NONE,
                 c.bus_obtenu, c.nom_obtenu, c.nom_perdu)
```
**Enregistrer l'objet dans `bus_obtenu`** (avant le nom) garantit que le premier client qui arrive trouve l'objet prêt. Un **nom** n'a qu'**un propriétaire** : un deuxième service qui le demande reçoit `nom_perdu`, sauf options `REPLACE` / `ALLOW_REPLACEMENT` dans les drapeaux (utiles pour mettre à jour un service sans l'arrêter).

## 4. Répondre aux appels
```python
def appel(self, conn, expediteur, chemin, iface, methode, params, invocation):
    if methode == "Incrementer":
        self.valeur += self.reglages.get_int("pas")
        self.notifier()                                           # prévenir tout le monde
        invocation.return_value(GLib.Variant("(i)", (self.valeur,)))   # répondre au client
    elif methode == "Remettre":
        self.valeur = 0; self.notifier()
        invocation.return_value(None)                             # pas de valeur de retour
    elif methode == "Echouer":
        invocation.return_dbus_error("org.exemple.Compteur1.Error.Refuse", "essai d'erreur")
```
- `expediteur` est le **nom unique** de l'appelant (`:1.7`) ; pour savoir **qui** c'est (uid, pid) : `GetConnectionUnixUser` / `GetConnectionUnixProcessID` sur le bus.
- Il faut **toujours répondre** (`return_value`, `return_dbus_error`), même vide. Sans réponse, le client attend jusqu'à son délai. On peut répondre **plus tard** (garder `invocation`), ce qui permet un traitement asynchrone sans bloquer.
- Un **nom d'erreur** doit être de la forme `org.exemple.Compteur1.Error.Quelquechose` : c'est ce que les clients testent.

Lecture et écriture des **propriétés** :
```python
def lire(self, conn, expediteur, chemin, iface, propriete):
    if propriete == "Valeur": return GLib.Variant("i", self.valeur)
    if propriete == "Nom":    return GLib.Variant("s", self.reglages.get_string("nom"))

def ecrire(self, conn, expediteur, chemin, iface, propriete, valeur):
    if propriete == "Nom": return self.reglages.set_string("nom", valeur.get_string())
    return False                                   # True = accepté, False = refusé
```
Ici la propriété `Nom` n'est qu'un **miroir** du réglage `nom` : on écrit dans GSettings, qui devient la **vraie** source (P4).

## Émettre un signal et signaler un changement de propriété
```python
def notifier(self):
    self.conn.emit_signal(None, CHEMIN, IFACE, "Change", GLib.Variant("(i)", (self.valeur,)))
    self.conn.emit_signal(None, CHEMIN, "org.freedesktop.DBus.Properties", "PropertiesChanged",
        GLib.Variant("(sa{sv}as)", (IFACE, {"Valeur": GLib.Variant("i", self.valeur)}, [])))
```
`None` en premier argument = **diffusion** à tous les abonnés (ou un nom unique pour viser un seul client). Les **proxies** des clients mettent leur cache à jour grâce à `PropertiesChanged` : **c'est vous qui devez l'émettre**, rien n'est automatique en `register_object`.

## Lancer et tester
Le dossier `exemples/` contient `lancer.sh`, qui crée un **bus privé** (rien n'est touché sur votre bureau) :
```
cd exemples && ./lancer.sh bash          # un shell DANS le bus privé
python3 service.py &                     # le service
busctl --user tree org.exemple.Compteur
busctl --user introspect org.exemple.Compteur /org/exemple/Compteur
busctl --user call org.exemple.Compteur /org/exemple/Compteur org.exemple.Compteur1 Incrementer
busctl --user get-property org.exemple.Compteur /org/exemple/Compteur org.exemple.Compteur1 Valeur
busctl --user set-property org.exemple.Compteur /org/exemple/Compteur org.exemple.Compteur1 Nom s "mon-compteur"
busctl --user monitor org.exemple.Compteur          # voir passer les messages
python3 client_sync.py ; python3 client_async.py
```
Résultats observés pour ce cours : `introspect` liste `Incrementer`, `Remettre`, `Echouer`, `Change`, `Valeur`, `Nom` **et** les interfaces standard (`Peer`, `Introspectable`, `Properties`) ajoutées **automatiquement** ; un appel inconnu donne `No such method “Nope”` ; `Echouer` donne `Call failed: essai d'erreur`.

## Le client Python synchrone
```python
bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
proxy = Gio.DBusProxy.new_sync(bus, Gio.DBusProxyFlags.NONE, None,
        "org.exemple.Compteur", "/org/exemple/Compteur", "org.exemple.Compteur1", None)
print(proxy.get_cached_property("Valeur").unpack())
print(proxy.call_sync("Incrementer", None, Gio.DBusCallFlags.NONE, -1, None).unpack())   # (1,)
```

## L'activation : le bus lance le service à la demande
Un service n'a pas besoin de tourner en permanence. Un fichier `.service` dit **au bus** comment le démarrer :
```ini
# ~/.local/share/dbus-1/services/org.exemple.Compteur.service
[D-BUS Service]
Name=org.exemple.Compteur
Exec=/usr/bin/python3 /home/moi/compteur/service.py
```
Puis, **sans lancer le service** : `busctl --user call org.exemple.Compteur …` → le bus voit que le nom est absent, trouve le fichier, **démarre le programme**, attend qu'il réclame le nom, puis livre l'appel. Observé pour ce cours : `busctl --user list --activatable` montre le nom `(activatable)` ; après le premier appel, le service tourne avec son pid.
Ce mécanisme explique `ca.desrt.dconf` (P4) : **dconf-service** n'est lancé qu'au premier réglage écrit. Sous systemd, on peut ajouter `SystemdService=` pour que le service soit géré comme une unité utilisateur.

## Sécurité : ce qu'il faut retenir
- Le **bus de session** n'est ouvert qu'à **votre uid** (socket dans `/run/user/<uid>/`) : un autre utilisateur ne s'y connecte pas.
- **Tout programme de votre session** peut appeler votre service. Ne mettez pas dans un service de session une méthode « efface tout » sans vérifier **qui** appelle.
- Sur le **bus système**, des règles XML (`/usr/share/dbus-1/system.d/`) disent qui peut posséder un nom et qui peut l'appeler ; **polkit** autorise les actions sensibles. Un service système écrit en Python est possible, mais c'est un autre sujet : commencer par le bus de session.

## À retenir
Un **service** = un **nom** + un **objet** + une **interface** décrite en XML + des **rappels** (méthode, lecture, écriture). On **répond toujours**, on **émet** `Change` et `PropertiesChanged` soi-même, on **versionne** l'interface. Le **bus** peut **lancer** le service à la demande grâce à un fichier `.service`.

## Exercices
1. Ajoute une méthode `Ajouter(i n) → i` qui ajoute `n` (et pas `pas`) et renvoie la nouvelle valeur ; teste avec `busctl call … Ajouter i 10`.
2. Fais renvoyer l'erreur `org.exemple.Compteur1.Error.Negatif` si `n < 0`, et attrape-la dans un client Python avec `Gio.DBusError.get_remote_error`.
3. Installe le fichier `.service` dans le **bus privé** (`$XDG_DATA_HOME/dbus-1/services/`), arrête le service, puis appelle-le : vérifie avec `busctl --user list` qu'il a été relancé.
