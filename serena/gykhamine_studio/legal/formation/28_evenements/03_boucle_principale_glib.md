# 03 — La boucle principale GLib

## Le moteur de tous les événements
Dans une application GNOME, **tout** passe par la **boucle principale de GLib** (`GLib.MainLoop` / `GMainContext`) : événements d'affichage, minuteurs, D-Bus, fichiers, signaux Unix. GTK et GNOME Shell n'ont **pas de boucle à eux** : ils s'y **branchent**.

```
┌───────────────────────── GMainContext ──────────────────────────┐
│  sources :  [socket Wayland] [minuteur 1 s] [idle] [D-Bus] …    │
│                                                                 │
│   boucle :   1. prepare   : « une source est-elle déjà prête ? »│
│              2. poll      : epoll/poll sur tous les descripteurs│
│                             (le processus DORT ici)             │
│              3. check     : quelles sources sont prêtes ?       │
│              4. dispatch  : appeler les fonctions, par priorité │
└─────────────────────────────────────────────────────────────────┘
```
Tant qu'aucune source n'est prête, le processus est dans `poll` : **0 % de CPU** (README 01).

## Les sources : ce qu'on peut surveiller
| Source | Création (Python) | Déclenchement |
|---|---|---|
| Minuteur | `GLib.timeout_add(ms, f)` / `timeout_add_seconds(s, f)` | à intervalle régulier |
| Inactivité | `GLib.idle_add(f)` | quand rien de plus prioritaire n'attend |
| Descripteur | `GLib.io_add_watch(fd, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN, f)` | octets lisibles |
| Signal Unix | `GLib.unix_signal_add(prio, signum, f)` | signal reçu |
| Enfant terminé | `GLib.child_watch_add(prio, pid, f)` | processus fini |
| Source personnalisée | `GLib.Source` | vous décidez |

**Convention de retour** : la fonction renvoie `GLib.SOURCE_CONTINUE` (`True`) pour **rester** active, `GLib.SOURCE_REMOVE` (`False`) pour **disparaître**. Oublier le retour d'un minuteur (`None` = faux) l'arrête après le premier appel.
```python
from gi.repository import GLib

n = 0
def tic():
    global n
    n += 1
    print("tic", n)
    return GLib.SOURCE_CONTINUE if n < 3 else GLib.SOURCE_REMOVE

GLib.timeout_add(500, tic)
boucle = GLib.MainLoop()
GLib.timeout_add(2000, boucle.quit)           # arrêter la boucle après 2 s
boucle.run()
```

## Observer un descripteur avec `io_add_watch`
```python
import os
from gi.repository import GLib

lire, ecrire = os.pipe()
def donnees(fd, condition):
    print("reçu :", os.read(fd, 100))
    return GLib.SOURCE_CONTINUE

GLib.io_add_watch(lire, GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN, donnees)
def emettre():
    os.write(ecrire, b"salut")               # la source déclenche l'événement
    return GLib.SOURCE_REMOVE

GLib.timeout_add(500, emettre)
boucle = GLib.MainLoop()
GLib.timeout_add(1500, boucle.quit)
boucle.run()
```
C'est ainsi qu'on branche **n'importe quel descripteur** (socket, tube, périphérique) sur une interface graphique **sans thread**.

## Priorités
Chaque source a une priorité. Une source plus prioritaire passe **avant** les autres : `PRIORITY_HIGH` (-100) · `PRIORITY_DEFAULT` (0) · `PRIORITY_HIGH_IDLE` (100, **redessin GTK**) · `PRIORITY_DEFAULT_IDLE` (200, **idle_add**) · `PRIORITY_LOW` (300).
Conséquence : une tâche `idle_add` ne s'exécute **qu'après** les événements et le redessin. Un `idle_add` qui renvoie toujours `True` **occupe la boucle** et affame les sources moins prioritaires.

## Découper un travail long
Une fonction de la boucle doit **rendre la main vite**. Pour un long calcul, le découper en petits morceaux. Le plus lisible : un **générateur** consommé par `idle_add` :
```python
def travail():
    for i in range(10_000):
        calculer(i)
        if i % 100 == 0:
            yield True                       # rendre la main à la boucle
    yield False

gen = travail()
GLib.idle_add(lambda: next(gen, False))      # SOURCE_CONTINUE tant que le générateur produit
```
L'interface reste fluide : entre deux morceaux, la boucle redessine et traite les clics.

## Threads et boucle
Un thread secondaire **ne doit pas** toucher aux widgets. Il confie le résultat à la boucle :
```python
import threading, time
def tache(label):
    time.sleep(2)                                   # travail bloquant, hors de la boucle
    GLib.idle_add(label.set_text, "terminé")        # retour dans le fil principal
threading.Thread(target=tache, args=(etiquette,), daemon=True).start()
```
`GLib.idle_add` est **thread-safe** : il ajoute la fonction à la file de la boucle et la **réveille** (par un `eventfd`, README 01).

## Contextes multiples
Chaque thread peut avoir son propre `GLib.MainContext`. L'interface vit dans le contexte **par défaut** (fil principal). Les opérations **asynchrones** de Gio (`..._async`) rappellent votre fonction dans le contexte qui les a lancées : **aucun verrou à poser**.

## GLib et asyncio
Python a sa propre boucle (`asyncio`), distincte de GLib. Pour les mêler : exécuter asyncio dans un **thread** et passer les résultats par `GLib.idle_add`, ou utiliser un adaptateur (`asyncio-glib`) qui fait de la boucle GLib une boucle asyncio. Ne jamais lancer `asyncio.run()` dans le fil principal d'une application GTK.

## Voir la boucle au travail
```
strace -f -e trace=epoll_wait,poll,recvmsg python3 app.py     # attente et réveils
G_MESSAGES_DEBUG=all python3 app.py                           # messages de GLib/GTK
```
Au repos on ne voit qu'un `poll`/`epoll_wait` bloqué. Un minuteur de 1 s produit **un réveil par seconde**, pas plus.

## À retenir
Une boucle, des **sources** surveillées par `poll`, des fonctions de rappel qui **rendent vite la main** et renvoient `CONTINUE`/`REMOVE`. Pour le long : générateur ou thread + `idle_add`.

## Exercices
1. Branche un tube sur la boucle avec `io_add_watch` et écris dedans depuis un autre terminal (`mkfifo`).
2. Montre que `idle_add` renvoyant toujours `True` fait monter le CPU à 100 %.
3. Transforme un calcul de 10 s en générateur pour que la fenêtre reste réactive.
