# J1 — Le bureau GNOME comme ensemble de services sur le bus

Dans le cours « écran », GNOME Shell apparaissait comme **le processus qui détient l'écran**. Ici, on le regarde comme **un participant du bus** parmi d'autres : le bureau n'est pas un bloc, c'est une **société de processus** qui se parlent.

## Une session GNOME, vue du bus
```
 gnome-shell        (Mutter + bureau, JavaScript)      noms : org.gnome.Shell, org.freedesktop.Notifications…
 gnome-session      (gestion de la session)            noms : org.gnome.SessionManager
 gnome-settings-daemon (plusieurs « plugins » : touches multimédia, énergie, couleurs…)
 dconf-service      (écriture des réglages)            nom  : ca.desrt.dconf   (à la demande)
 xdg-desktop-portal (portails pour les applications isolées) : org.freedesktop.portal.Desktop
 vos applications   (Python, JavaScript, C, Rust…)
 ───────────────  BUS DE SESSION  ───────────────
 systemd --user, systemd-logind, NetworkManager, UPower…  ← sur le BUS SYSTÈME (P1)
```
Chaque flèche est un **message D-Bus**. Les noms exacts varient selon les versions de GNOME : **vérifiez sur votre machine** plutôt que de vous fier à une liste.
```
busctl --user list | sort                      # les noms de votre session
busctl --user tree org.gnome.Shell             # l'arbre d'objets du Shell
busctl --user introspect org.gnome.Shell /org/gnome/Shell
gdbus introspect --session --dest org.gnome.Shell --object-path /org/gnome/Shell
d-spy                                          # la même exploration, à la souris
```

## Ce que fait le Shell sur le bus
Le Shell publie plusieurs interfaces **pour les autres programmes** : notifications, captures d'écran, gestion des extensions, information sur les fenêtres… Et il **consomme** celles des autres : énergie (UPower), réseau, session, sortie de veille (logind).
- **Les notifications** : une application appelle `org.freedesktop.Notifications.Notify` ; **GNOME Shell** détient ce nom et dessine la bulle. Un autre bureau détiendrait le même nom : **l'application ne change pas**. C'est la force d'une interface **standard** sur un bus.
- **Les extensions** : l'application « Extensions » et l'outil `gnome-extensions` pilotent le Shell par `org.gnome.Shell.Extensions`.
- **Le serveur d'exécution** : le Shell expose aussi une méthode permettant d'évaluer du code (`Eval`), **désactivée** hors mode « non sûr » depuis plusieurs versions : ne pas compter dessus.

## Appeler un service depuis GJS
En GJS, `Gio.DBus.session` et `Gio.DBus.system` sont les connexions déjà ouvertes.
```js
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';

// Une promesse au lieu d'un rappel (à faire une fois, en haut du fichier)
Gio._promisify(Gio.DBusConnection.prototype, 'call', 'call_finish');

async function lister() {
    const reponse = await Gio.DBus.session.call(
        'org.freedesktop.DBus', '/org/freedesktop/DBus', 'org.freedesktop.DBus',
        'ListNames', null, new GLib.VariantType('(as)'),
        Gio.DBusCallFlags.NONE, 2000, null);
    const [noms] = reponse.deepUnpack();
    log(`${noms.length} noms : ${noms.slice(0, 5).join(', ')}`);
}
lister().catch(logError);
```
`GLib.Variant` s'écrit `GLib.Variant.new('(s)', ['x'])` ; `deepUnpack()` convertit en types JavaScript. C'est **le même appel** qu'en Python (P1), avec `async/await` à la place du rappel : le GJS moderne met l'asynchrone au centre, car dans le Shell **tout appel bloquant gèle le bureau entier**.

## Le « proxy enveloppe » de GJS
GJS sait fabriquer, à partir du **XML d'introspection**, une classe dont les méthodes portent **le nom des méthodes D-Bus**.
```js
const XML = `<node><interface name="org.freedesktop.DBus">
  <method name="ListNames"><arg type="as" direction="out"/></method>
  <signal name="NameOwnerChanged">
    <arg type="s"/><arg type="s"/><arg type="s"/></signal>
</interface></node>`;
const ProxyBus = Gio.DBusProxy.makeProxyWrapper(XML);

const proxy = new ProxyBus(Gio.DBus.session, 'org.freedesktop.DBus', '/org/freedesktop/DBus',
    (p, erreur) => {                                  // constructeur ASYNCHRONE si on donne un rappel
        if (erreur) { logError(erreur); return; }
        p.ListNamesRemote((resultat, err) => log(resultat[0].length));   // « …Remote » : asynchrone
        p.connectSignal('NameOwnerChanged', (proxy_, expediteur, [nom, ancien, nouveau]) => {
            if (!nom.startsWith(':')) log(`${nom} : '${ancien}' → '${nouveau}'`);
        });
    });
```
Pour chaque méthode `M` : `MSync()` (appel **synchrone**, à éviter dans le Shell), `MRemote(rappel)` (**asynchrone**, par rappel) et `MAsync()` (asynchrone, par promesse, dans les GJS récents). Les propriétés deviennent de simples **attributs** (`proxy.Valeur`).

## Pourquoi le même XML qu'en Python ?
Parce que c'est **le même protocole**, décrit par **le même format**. Le XML d'un service (P3) sert **tel quel** à fabriquer un client JavaScript, C ou Rust. Le XML est le **contrat** entre les langages.

## À retenir
Le bureau est un **ensemble de processus qui se parlent par D-Bus** ; GNOME Shell en est un participant, qui **publie** et **consomme** des services. Une interface standard (notifications) rend les applications **indépendantes** du bureau. En GJS, on utilise `Gio.DBus.session`, `async/await` ou `makeProxyWrapper`, **sans bloquer**.

## Exercices
1. Avec `busctl --user list`, repère quel processus détient `org.freedesktop.Notifications`, puis envoie une notification : `gdbus call --session --dest org.freedesktop.Notifications --object-path /org/freedesktop/Notifications --method org.freedesktop.Notifications.Notify "test" 0 "" "Titre" "Corps" "[]" "{}" 3000`.
2. Dans `d-spy`, trouve les interfaces d'un nom de `org.gnome.*` et appelle une méthode **sans effet**.
3. Écris en GJS un script qui affiche chaque `NameOwnerChanged` ; lance-le avec `gjs script.js`.
