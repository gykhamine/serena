# J3 — Événements, signaux et boucle principale

## Le programme est une boucle
Un programme graphique ne « s'exécute » pas puis se termine : il **attend** des événements et réagit. Le cœur est la **boucle principale** (*main loop*) de **GLib**, la bibliothèque de base de GNOME, qui fait tourner **tout** : Mutter, Shell, GJS.

```
tant que le programme tourne :
    attendre un événement (poll / epoll sur plusieurs descripteurs)
    traiter : entrées libinput, messages Wayland, timers, tâches différées
    si une trame est due : mettre à jour, mettre en page, peindre, afficher
```
La boucle surveille des **descripteurs de fichiers** avec `epoll` (cours « noyau Linux », README 11) : le noyau **endort** le processus tant que rien ne se passe — d'où une consommation CPU nulle au repos.

## Sources d'événements dans GLib
| Source | Exemple |
|---|---|
| descripteur de fichier | socket Wayland, périphérique d'entrée, D-Bus |
| minuteur | `GLib.timeout_add(ms, fn)` |
| inactivité | `GLib.idle_add(fn)` : « quand tu n'as rien d'autre à faire » |
| signal Unix | `GLib.unix_signal_add` |

```js
import GLib from 'gi://GLib';

// Appelée toutes les 1000 ms tant qu'elle renvoie SOURCE_CONTINUE
const id = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 1000, () => {
    log('tic');
    return GLib.SOURCE_CONTINUE;          // SOURCE_REMOVE pour arrêter
});
// plus tard : GLib.source_remove(id);
```
**Règle d'or** : tout ce qui s'exécute dans la boucle doit être **court**. Un calcul long ou une lecture bloquante **gèle l'interface**, car aucune trame n'est dessinée tant que la fonction n'a pas rendu la main. Sous GNOME Shell, c'est **tout le bureau** qui se fige.

## Du clic à votre fonction : la chaîne des événements
```
souris ─► noyau ─► libinput ─► Mutter
     Mutter : quel acteur est sous le pointeur ?  (test de « pick » sur le graphe de scène)
     ─► événement envoyé à l'acteur, qui le propage vers ses parents si personne ne le traite
     ─► signal GObject émis ─► VOTRE fonction JavaScript
```
La recherche de l'acteur sous le pointeur parcourt l'arbre de l'avant vers l'arrière : le plus haut acteur **réactif** reçoit l'événement.

## Les signaux GObject
Un **signal** est une notification nommée qu'un objet émet ; on y **connecte** des fonctions.
```js
const bouton = new St.Button({ label: 'OK', reactive: true });

const idClic = bouton.connect('clicked', (b) => {
    log(`cliqué : ${b.label}`);
});

bouton.connect('button-press-event', (acteur, evenement) => {
    const [x, y] = evenement.get_coords();       // coordonnées sur la scène
    log(`pression en ${x}, ${y}`);
    return Clutter.EVENT_PROPAGATE;              // laisser les autres traiter ; EVENT_STOP pour arrêter
});

bouton.disconnect(idClic);                       // IMPORTANT : se déconnecter à la fin
```
Retour d'un gestionnaire : `Clutter.EVENT_STOP` (« j'ai traité, n'allez pas plus loin ») ou `EVENT_PROPAGATE`.

## Propriétés et notifications
Les propriétés GObject déclenchent un signal `notify::nom` à chaque changement.
```js
bouton.connect('notify::label', () => log('le texte a changé'));
bouton.label = 'Nouveau';                        // → déclenche notify::label, puis un redessin
```
C'est le mécanisme de la **réactivité** : modifier un objet suffit à faire redessiner l'interface.

## Asynchrone : ne pas bloquer
Pour lire un fichier ou parler au réseau sans geler le bureau, on utilise les **versions asynchrones** de GIO (qui s'appuient sur la boucle) :
```js
import Gio from 'gi://Gio';

const fichier = Gio.File.new_for_path('/proc/loadavg');
fichier.load_contents_async(null, (f, resultat) => {
    const [ok, octets] = f.load_contents_finish(resultat);
    log(new TextDecoder().decode(octets));       // exécuté plus tard, dans la boucle
});
// Ou, avec Promise (GJS) :
// const [octets] = await fichier.load_contents_async(null);
```
Le noyau avertit la boucle (descripteur prêt) ; la fonction de rappel est exécutée **dans le même thread**, sans verrou nécessaire.

## Mémoire et fuites
Les objets GObject sont **comptés par référence**, et GJS les lie au ramasse-miettes de JavaScript. Pièges classiques dans une extension :
- un signal **non déconnecté** garde en vie l'objet et sa fonction → **fuite** ;
- une source `timeout_add` **non retirée** continue après la désactivation de l'extension ;
- un acteur **non détruit** reste dans l'arbre.
Règle : **tout ce qu'`enable()` crée, `disable()` le détruit.**

## À retenir
Une seule boucle pour tout. Événements → signaux → vos fonctions. Rester **court** et **asynchrone**. Se déconnecter et libérer ce qu'on a créé.

## Exercices
1. Crée un minuteur qui change le texte d'un `St.Label` chaque seconde, et arrête-le proprement.
2. Connecte `button-press-event` et affiche les coordonnées ; teste `EVENT_STOP` et `EVENT_PROPAGATE`.
3. Lis `/proc/meminfo` en asynchrone et explique pourquoi ce n'est pas bloquant.
