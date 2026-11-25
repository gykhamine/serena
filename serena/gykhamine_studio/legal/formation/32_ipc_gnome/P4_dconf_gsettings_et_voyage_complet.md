# P4 — dconf et GSettings : du `gsettings set` au signal `changed`, et projet final

Ce chapitre relie **tout** : le réglage, le schéma, le bus, le service dconf, le fichier mappé en mémoire, et les autres processus qui sont prévenus.

## GSettings et dconf : deux étages
```
 Votre code        Gio.Settings          API typée, avec schéma  (clés, types, défauts, bornes)
                       │
 Backend           « dconf »             (autres : keyfile, memory)
                       │
 Stockage          ~/.config/dconf/user  base binaire (GVDB), lue par mmap, écrite par dconf-service
```
- **GSettings** = l'**API** : on parle de clés **typées** (`pas`, entier entre 1 et 100), jamais de fichiers.
- **dconf** = le **stockage** : une base **clé → valeur** unique pour l'utilisateur, avec des **chemins** (`/org/gnome/desktop/interface/color-scheme`).
- Un **schéma** relie les deux : il dit quelles clés existent, leur type, leur défaut, leurs bornes.

## Le schéma
```xml
<?xml version="1.0" encoding="UTF-8"?>
<schemalist>
  <schema id="org.exemple.compteur" path="/org/exemple/compteur/">
    <key name="pas" type="i">
      <default>1</default>
      <range min="1" max="100"/>
      <summary>Pas d'incrémentation</summary>
      <description>Valeur ajoutée au compteur à chaque appel de Incrementer.</description>
    </key>
    <key name="nom" type="s">
      <default>'compteur'</default>
      <summary>Nom affiché</summary>
    </key>
  </schema>
</schemalist>
```
- `type` : une **signature GVariant**, celle de P1 (`i`, `s`, `b`, `as`, `a{sv}`…). Les valeurs par défaut s'écrivent en **texte GVariant** : une chaîne **entre apostrophes**.
- `<range>` (bornes), `<choices>` (liste fermée) ou `<enum>` : le **schéma** refuse les valeurs invalides.
- `path` : l'**emplacement** dans dconf. Sans `path`, le schéma est **relogeable** (voir plus bas).

**Compiler** : GSettings lit une version binaire, `gschemas.compiled`.
```
# Installation « système » (paquet, ou à la main) :
sudo cp org.exemple.compteur.gschema.xml /usr/share/glib-2.0/schemas/ && sudo glib-compile-schemas /usr/share/glib-2.0/schemas/
# Développement, sans toucher au système :
glib-compile-schemas --strict ./schemas        # --strict : erreur au lieu d'avertissement
export GSETTINGS_SCHEMA_DIR=$PWD/schemas
```
Le dossier `XDG_DATA_HOME/glib-2.0/schemas` (par défaut `~/.local/share/glib-2.0/schemas`) est aussi lu : un schéma compilé **là** est trouvé sans variable d'environnement (essayé pour ce cours).

## L'API Python
```python
from gi.repository import Gio, GLib
s = Gio.Settings.new("org.exemple.compteur")
s.get_int("pas")                       # 1  (le défaut du schéma)
s.set_int("pas", 7)                    # True
s.set_int("pas", 500)                  # False + avertissement : hors de la plage 1–100
s.get_string("nom")                   # un get_* / set_* par type : get_boolean, get_double, get_strv…
s.get_value("pas")                    # ou la valeur brute, un GLib.Variant
s.is_writable("pas")                   # False si la clé est verrouillée par l'administrateur
s.reset("pas")                         # retour au défaut
```
Vérifier qu'un schéma existe **avant** de l'ouvrir :
```python
src = Gio.SettingsSchemaSource.get_default()
if src.lookup("org.exemple.compteur", True) is None:
    print("schéma non installé")
```
**Piège** : `Gio.Settings.new("org.inexistant")` ne lève **pas** d'exception : GLib **abat le processus** (`GLib-GIO-ERROR … Settings schema 'org.inexistant' is not installed`, code de sortie 133). C'est vérifié, et c'est pourquoi on teste avec `lookup` quand le schéma est facultatif.

Explorer un schéma : `s.props.settings_schema.list_keys()` (la méthode `s.list_keys()` est dépréciée), `get_key("pas").get_range()`, `get_summary()`, `get_default_value()`.

## Réagir aux changements : le signal `changed`
```python
s.connect("changed::pas", lambda reglages, cle: print("pas =", reglages.get_int(cle)))
s.connect("changed", lambda reglages, cle: print("une clé a changé :", cle))   # toutes les clés
```
Le signal est émis **dans la boucle GLib**, que le changement vienne de **votre** code, d'un autre **processus** (`gsettings set …`, dconf-editor, une autre application). C'est la **mémoire collective** des programmes d'une session : ils n'ont pas à s'appeler pour se tenir au courant.

## `bind` : relier un réglage à une propriété
```python
s.bind("pas", spin.get_adjustment(), "value", Gio.SettingsBindFlags.DEFAULT)   # widget GTK4 ↔ réglage
s.bind("nom", entree, "text", Gio.SettingsBindFlags.DEFAULT)
```
`DEFAULT` = **dans les deux sens** : on tape dans le widget → le réglage est écrit ; le réglage change ailleurs → le widget se met à jour. Autres drapeaux : `GET` (réglage → propriété seulement), `SET`, `INVERT_BOOLEAN`, `NO_SENSITIVITY`. **Il n'y a pas une ligne de code de synchronisation** : c'est l'intérêt de tout ce chapitre. Les conversions numériques entre `int` et `double` sont automatiques.

## Valider plusieurs changements d'un coup : `delay` et `apply`
```python
s.delay()                      # les écritures restent en attente, invisibles des autres
s.set_int("pas", 9); s.set_string("nom", "x")
s.get_has_unapplied()          # True
s.apply()                      # tout est écrit en une fois (une boîte de dialogue « Appliquer »)
# s.revert() : tout abandonner
```
**Piège observé** : après `apply()`, l'objet **reste en mode différé**. Un `s.reset("pas")` écrit **ensuite** attend un nouvel `apply()`, et sans lui **ne part jamais** : un autre processus voit toujours `9`.

## Écrire puis quitter : `Gio.Settings.sync()`
Les écritures sont **asynchrones** (elles passent par D-Bus). Dans un **script court** qui écrit puis se termine, appeler `Gio.Settings.sync()` avant de sortir : la fonction attend que les écritures en cours soient terminées.

## Schéma relogeable : plusieurs instances d'un même schéma
```python
alice = Gio.Settings.new_with_path("org.exemple.compte", "/org/exemple/comptes/alice/")
bob   = Gio.Settings.new_with_path("org.exemple.compte", "/org/exemple/comptes/bob/")
```
Un schéma **sans** `path` peut vivre à **plusieurs** emplacements : utile pour une liste d'éléments, chacun avec les mêmes clés (comptes, profils, onglets).

## Les backends
| Backend | Variable | Usage |
|---|---|---|
| **dconf** | (défaut sous GNOME) | production : partagé entre tous les processus, persistant |
| **keyfile** | `GSETTINGS_BACKEND=keyfile` | un simple fichier texte `~/.config/glib-2.0/settings/keyfile` (sandbox, systèmes sans dconf) |
| **memory** | `GSETTINGS_BACKEND=memory` | **tests** : rien n'est écrit, et rien n'est partagé entre processus |

Avec `keyfile`, le fichier est lisible (`[org/exemple/compteur]` puis `pas=42`) : un bon moyen de **voir** ce que GSettings stocke.

## Comment dconf fonctionne vraiment
- **La base** : `~/.config/dconf/user` (fichier **binaire**, format **GVDB**, table de hachage de valeurs GVariant). Lue par **tous** les processus avec **`mmap`** : une lecture ne coûte **ni message, ni appel système**.
- **L'écriture** : un **seul** processus écrit, **`dconf-service`**, pour éviter les écritures concurrentes. Les clients lui envoient la demande **par D-Bus**. Il est **lancé à la demande** (activation, P3) au premier réglage écrit : le nom `ca.desrt.dconf` est visible dans `busctl --user list` après coup.
- **Les profils** : `/etc/dconf/profile/user` (ou `DCONF_PROFILE`) liste les bases lues **dans l'ordre**, par exemple `user-db:user` puis `system-db:local`. Les **valeurs par défaut de l'administrateur** vivent dans `/etc/dconf/db/<nom>.d/` (compilées par `sudo dconf update`) ; un dossier `locks/` y **verrouille** des clés (`is_writable()` devient faux).
- **Les outils** : `gsettings` (via le schéma, avec contrôle de type), `dconf` (accès **direct** aux chemins, sans schéma : `dconf read`, `write`, `list`, `dump`, `load`, `reset`, **`watch /`**), **dconf-editor** (interface graphique). Les valeurs s'écrivent en **texte GVariant** : `dconf write /org/exemple/compteur/nom "'texte'"`.

## Le voyage complet : `gsettings set org.exemple.compteur pas 5`
```
 1. gsettings        : ouvre le schéma, vérifie que « pas » est un entier dans 1–100
 2. libdconf         : sérialise le chemin + la valeur en GVariant (octets)
 3. D-Bus            : appel  ca.desrt.dconf.Writer.Change(ay)  sur /ca/desrt/dconf/Writer/user
 4. Bus              : le nom ca.desrt.dconf n'a pas de propriétaire → ACTIVATION (P3) de dconf-service
 5. dconf-service    : écrit la nouvelle base ~/.config/dconf/user
 6. D-Bus            : répond une « étiquette » (ex. ":1.3:user:0") au demandeur …
 7. D-Bus            : … et DIFFUSE le signal  ca.desrt.dconf.Writer.Notify(chemin, changements, étiquette)
 8. Bus              : transmet Notify à tous les processus abonnés (règle de filtrage, P2)
 9. libdconf         : chez chaque abonné, relit la valeur par mmap (la sienne, déjà connue, se reconnaît à l'étiquette)
10. GSettings        : émet « changed::pas » dans la boucle GLib
11. VOTRE rappel Python : reglages.get_int("pas")  →  5
```
Les étapes 3, 6, 7 ont été **observées** sur le bus lors de la rédaction (`dbus-monitor`) : l'appel `Change` contient en octets le chemin `/org/exemple/compteur/pas` suivi de la valeur ; la réponse est `":1.3:user:0"` ; puis `Notify` arrive en **diffusion** avec `"/org/exemple/compteur/pas"`, `[""]` et la même étiquette. Et, à l'étape 11, le service de P3 a imprimé `réglage « pas » modifié : 5`.

## Le vérifier soi-même
```
# Étapes 3 à 7 : les messages dconf sur le bus
busctl --user monitor ca.desrt.dconf
dbus-monitor --session "interface='ca.desrt.dconf.Writer'"

# Le service et son interface
busctl --user introspect ca.desrt.dconf /ca/desrt/dconf/Writer/user      # Change, Init, Notify

# Étape 10 : voir les changements en direct, en lisant (gsettings) ou par chemin (dconf)
gsettings monitor org.exemple.compteur
dconf watch /

# Étapes 5 et 9 : le fichier lui-même
ls -l ~/.config/dconf/user ; file ~/.config/dconf/user         # « GVariant Database file »
strace -f -e trace=openat,rename,mmap -p $(pidof dconf-service)
```

### Le piège de l'environnement (observé)
`dconf-service` est lancé **par le bus**, donc il **hérite de l'environnement du bus**, **pas de celui de votre terminal**. En développement avec `XDG_CONFIG_HOME` personnalisé exporté **après** le démarrage du bus : le service écrit dans le **vrai** `~/.config/dconf/user`, vos programmes lisent l'**autre** base : le signal `changed` arrive, mais `get_int` renvoie **l'ancienne valeur**. D'où l'ordre dans `lancer.sh` : **exporter d'abord, lancer le bus ensuite**.

## Ce que vous manipulez, concrètement
| Vous écrivez | C'est en réalité… | Où |
|---|---|---|
| `Gio.Settings.new("…")` | un objet qui lit un schéma compilé et ouvre le backend | votre processus |
| `s.get_int("pas")` | une lecture **dans le fichier mappé** (aucun message) | mémoire partagée |
| `s.set_int("pas", 7)` | un **appel D-Bus** `Change` à `dconf-service` (asynchrone) | bus + service |
| `s.connect("changed::pas", f)` | un abonnement au signal `Notify` + un rappel dans la boucle | bus, GLib |
| `s.bind(…)` | deux rappels (propriété ↔ réglage) installés pour vous | GObject |
| `Gio.DBusProxy.new_*` | un objet local lié à un nom, un chemin, une interface | votre processus |
| `proxy.call(…)` | un message `METHOD_CALL` écrit sur la socket du bus | bus |
| `bus_own_name` / `register_object` | une demande de nom (`RequestName`) + une table de rappels | bus, GDBus |
| `emit_signal` | un message `SIGNAL` diffusé aux abonnés | bus |
| `Gio.bus_watch_name` | un abonnement à `NameOwnerChanged` | bus |

## Conséquences pratiques pour votre code
1. **La boucle GLib doit tourner** : sans elle, aucune réponse, aucun signal, aucun `changed`.
2. **Jamais d'appel synchrone** dans l'interface ou dans un rappel ; toujours un **délai** et un **Cancellable**.
3. **L'état durable** (préférences) va dans **GSettings**, **l'état vivant** (valeur courante d'un service) dans des **propriétés D-Bus**, les **événements** dans des **signaux**.
4. **Ne pas inventer un fichier de configuration** : un schéma donne types, bornes, valeurs par défaut, verrouillage et observation **gratuitement**.
5. **Surveiller le nom** du service (`bus_watch_name`) : il peut arriver, partir, revenir.
6. **Versionner les interfaces** (`Compteur1`) et **documenter le schéma** (`summary`, `description`).
7. **Ne pas stocker de gros volumes ni de secrets** dans dconf : c'est pour des **réglages** ; les secrets vont dans le trousseau (**libsecret**).
8. **Vérifier le schéma** avec `lookup` quand il peut manquer, et **tester** avec `GSETTINGS_BACKEND=memory` ou un bus privé.

## Équivalences Python ↔ JavaScript (partie J)
| Python (PyGObject) | JavaScript (GJS) |
|---|---|
| `Gio.bus_get_sync(Gio.BusType.SESSION, None)` | `Gio.DBus.session` |
| `proxy.call("M", params, Gio.DBusCallFlags.NONE, 2000, None, cb)` | `proxy.call('M', params, Gio.DBusCallFlags.NONE, 2000, null, cb)` |
| `proxy.connect("g-signal", f)` | `proxy.connect('g-signal', f)` ou `connectSignal` (enveloppe) |
| `Gio.bus_own_name(…)` + `register_object` | `Gio.bus_own_name(…)` + `Gio.DBusExportedObject.wrapJSObject(xml, obj).export(…)` |
| `Gio.Settings.new("id")` | `new Gio.Settings({schema_id: 'id'})` |
| `s.connect("changed::pas", f)` | `s.connect('changed::pas', f)` |
| `s.bind("k", obj, "prop", Gio.SettingsBindFlags.DEFAULT)` | `s.bind('k', obj, 'prop', Gio.SettingsBindFlags.DEFAULT)` |
| `GLib.Variant("(i)", (3,))` | `GLib.Variant.new('(i)', [3])` |

## Projet final : un tableau de bord collaboratif
Trois programmes qui coopèrent **sans jamais s'appeler directement**, autour d'un seul réglage :
1. **Le service** (`exemples/service.py`, P3) : détient le compteur, lit le réglage `pas`.
2. **Une fenêtre GTK4** (à écrire) : un `Gtk.SpinButton` **lié** au réglage `pas` (`bind`), un bouton « Incrémenter » (appel **asynchrone**), un libellé qui montre la **propriété** `Valeur` et un libellé d'**état** (service présent / absent, `bus_watch_name`).
3. **Le terminal** : `gsettings set org.exemple.compteur pas 10`.

Comportement attendu : on tape `gsettings set … pas 10` dans le terminal ; **sans rien toucher**, le `SpinButton` passe à 10 (`bind`), et le **prochain** clic fait grimper le compteur de 10 (le service a reçu `changed::pas`). Si l'on tue le service, le bouton se grise ; s'il revient, la fenêtre se reconnecte seule.

Validation :
1. `busctl --user monitor org.exemple.Compteur ca.desrt.dconf` : repérer `Change`, `Notify`, `Incrementer`, `PropertiesChanged`.
2. `gsettings monitor org.exemple.compteur` dans un autre terminal.
3. `strace -f -e trace=epoll_wait,sendmsg,recvmsg -p <pid de la fenêtre>` : au repos, un seul `epoll_wait` bloqué ; un clic produit `sendmsg` puis `recvmsg`.

Squelette de la fenêtre (non exécuté pendant la rédaction : GTK4 n'est pas installé dans l'environnement de test, la logique D-Bus et GSettings, elle, a été exécutée) :
```python
import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, Gio, GLib

NOM, CHEMIN, IFACE = "org.exemple.Compteur", "/org/exemple/Compteur", "org.exemple.Compteur1"

class Fenetre(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title="Tableau de bord")
        self.proxy = None
        self.annuler = Gio.Cancellable()
        self.reglages = Gio.Settings.new("org.exemple.compteur")

        boite = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        spin = Gtk.SpinButton.new_with_range(1, 100, 1)
        self.reglages.bind("pas", spin.get_adjustment(), "value", Gio.SettingsBindFlags.DEFAULT)
        self.valeur = Gtk.Label(label="—")
        self.etat = Gtk.Label(label="service absent")
        self.bouton = Gtk.Button(label="Incrémenter", sensitive=False)
        self.bouton.connect("clicked", self.incrementer)
        for w in (spin, self.valeur, self.bouton, self.etat):
            boite.append(w)
        self.set_child(boite)

        Gio.bus_watch_name(Gio.BusType.SESSION, NOM, Gio.BusNameWatcherFlags.NONE,
                           self.apparu, self.disparu)
        self.connect("close-request", self.fermer)

    def apparu(self, conn, nom, proprietaire):                  # le service existe : créer le proxy
        Gio.DBusProxy.new(conn, Gio.DBusProxyFlags.NONE, None, NOM, CHEMIN, IFACE,
                          self.annuler, self.proxy_pret)

    def proxy_pret(self, source, resultat):
        try:
            self.proxy = Gio.DBusProxy.new_finish(resultat)
        except GLib.Error:
            return
        self.proxy.connect("g-properties-changed", lambda *a: self.afficher())
        self.afficher()
        self.bouton.set_sensitive(True)
        self.etat.set_text("service connecté")

    def disparu(self, conn, nom):
        self.proxy = None
        self.bouton.set_sensitive(False)
        self.etat.set_text("service absent")

    def afficher(self):
        v = self.proxy.get_cached_property("Valeur")
        self.valeur.set_text(str(v.unpack()) if v is not None else "—")

    def incrementer(self, bouton):
        self.proxy.call("Incrementer", None, Gio.DBusCallFlags.NONE, 2000, self.annuler, self.fini)

    def fini(self, proxy, resultat):
        try:
            proxy.call_finish(resultat)
        except GLib.Error as e:
            self.etat.set_text("échec : " + e.message)

    def fermer(self, fenetre):
        self.annuler.cancel()
        return False

app = Gtk.Application(application_id="org.exemple.tableaudebord")
app.connect("activate", lambda a: Fenetre(a).present())
app.run(None)
```
Pour l'essayer : `./lancer.sh bash`, puis `python3 service.py &`, puis le script de la fenêtre **dans le même shell** (même bus privé). Dans la fenêtre, la valeur ne bouge pas toute seule quand `pas` change : seul le `SpinButton` bouge ; c'est le **prochain** `Incrementer` qui l'utilise. Observez-le avec `busctl monitor`.

## Récapitulatif du cours
| Chapitre | Idée-clé |
|---|---|
| 00 | Pile complète : noyau → bus → GDBus/GSettings → dconf → programme |
| 01 | Tubes, sockets Unix, `SO_PEERCRED`, `SCM_RIGHTS`, mémoire partagée |
| J1 | Le bureau est un ensemble de services sur le bus |
| J2 | `Gio.Settings` en GJS ; `changed`, `bind` |
| J3 | Signaux D-Bus, appels asynchrones, jamais de blocage |
| J4 | Extension : service D-Bus, réglages, préférences dans un autre processus |
| P1 | Bus, noms, chemins, interfaces, types ; premier client ; D-Bus « à la main » |
| P2 | Asynchrone, erreurs, `Cancellable`, signaux, `bus_watch_name`, propriétés |
| P3 | Publier un service : XML, `bus_own_name`, `register_object`, activation |
| P4 | Schémas, dconf, `bind`, `delay/apply`, le voyage d'un réglage, projet final |

## À retenir
Les programmes d'un bureau ne s'appellent pas : ils passent par le **bus** (messages, noms, signaux) et par **dconf** (réglages partagés, observés). **GSettings** donne des réglages **typés** ; **D-Bus** donne des **appels** et des **événements**. Les deux tournent dans la **boucle GLib**, et savoir où chercher (`busctl monitor`, `gsettings monitor`, `dconf watch /`) est la moitié du métier.

## Exercices
1. Réalise le projet final, puis change `pas` **depuis trois endroits** : `gsettings set`, `dconf-editor` et la fenêtre. Vérifie que les trois voient le même changement.
2. Relève avec `busctl monitor ca.desrt.dconf` les messages d'un seul `gsettings set`, puis explique chacun avec tes mots.
3. Écris, du `gsettings set` jusqu'au rappel `changed::pas`, les 11 étapes de ce chapitre **avec tes propres mots**.
4. Écris un petit programme qui surveille `org.gnome.desktop.interface` clé `color-scheme` et affiche chaque changement ; change le thème sombre dans les Paramètres de GNOME et observe.
