# 01 — Les événements du noyau : interruptions, descripteurs, epoll

## Où naît un événement
Presque tout événement part du **matériel** : une **interruption** (cours « noyau Linux », README 08). Le noyau la traite, puis la **transforme** en quelque chose qu'un programme peut attendre : des octets lisibles sur un **descripteur de fichier**.

```
touche pressée ─► interruption ─► pilote ─► /dev/input/event3 (octets à lire)
paquet reçu    ─► interruption ─► pile TCP ─► socket (octets à lire)
fichier changé ─► noyau (VFS) ─► inotify (octets à lire)
timer échu     ─► interruption timer ─► timerfd (octets à lire)
```
**Principe Unix : tout événement devient un descripteur lisible.** Un programme n'a donc qu'une seule chose à savoir faire : **attendre plusieurs descripteurs à la fois**.

## Attendre plusieurs descripteurs : `poll`, `epoll`
- `select` et `poll` : on donne la liste à chaque appel (coût proportionnel au nombre).
- **`epoll`** : on **enregistre** les descripteurs **une fois** ; `epoll_wait` endort le processus jusqu'à ce que l'un soit prêt. Utilisé par GLib, asyncio, nginx.

```python
import os, select

lire, ecrire = os.pipe()                          # un descripteur dont on provoquera l'événement
ep = select.epoll()
ep.register(lire, select.EPOLLIN)                 # « préviens-moi quand il y a de quoi lire »

os.write(ecrire, b"coucou")                       # (ailleurs dans le programme : la source déclenche)
for fd, masque in ep.poll(timeout=1):             # appel système epoll_wait : le processus DORT ici
    print("prêt :", fd, os.read(fd, 100))
```
Au repos : **zéro CPU**. Au réveil : le noyau indique **quels** descripteurs sont prêts.

## `eventfd` : un événement « fait maison »
Pour réveiller une boucle depuis un autre thread, on utilise un compteur du noyau :
```python
import os, select
efd = os.eventfd(0)                               # Python 3.10+
ep = select.epoll(); ep.register(efd, select.EPOLLIN)
os.eventfd_write(efd, 1)                          # « il s'est passé quelque chose »
print(ep.poll(1), os.eventfd_read(efd))
```

## `inotify` : surveiller les fichiers
Le noyau prévient quand un fichier est **créé, modifié, supprimé, déplacé** dans un dossier surveillé. Pas de sondage.
```python
import ctypes, os, select, struct

libc = ctypes.CDLL(None, use_errno=True)
IN_MODIFY, IN_CREATE, IN_DELETE = 0x2, 0x100, 0x200

fd = libc.inotify_init1(os.O_NONBLOCK)                       # un descripteur d'événements
libc.inotify_add_watch(fd, b"/tmp", IN_MODIFY | IN_CREATE | IN_DELETE)

ep = select.epoll(); ep.register(fd, select.EPOLLIN)
while True:
    for _ in ep.poll():
        donnees = os.read(fd, 4096)
        i = 0
        while i < len(donnees):
            wd, masque, cookie, longueur = struct.unpack_from("iIII", donnees, i)
            nom = donnees[i + 16 : i + 16 + longueur].rstrip(b"\0").decode()
            print(hex(masque), nom)
            i += 16 + longueur
```
(Essayer : `touch /tmp/test`.) En pratique, on utilise **Gio.FileMonitor** (README 08), qui enveloppe inotify.

## Autres sources d'événements du noyau
| Source | Descripteur / interface | Usage |
|---|---|---|
| Entrées (clavier, souris) | `/dev/input/event*` (evdev) | lu par libinput dans le compositeur |
| Minuteur | `timerfd_create` | « dans 5 s », périodique |
| Signaux Unix | `signalfd` | recevoir un signal comme une donnée |
| Réseau | sockets | paquet arrivé, connexion acceptée |
| Périphériques branchés | **uevents** via **netlink** | clé USB branchée (traité par udev) |
| Processus | `pidfd_open` | un processus est terminé |
| Mémoire | `eventfd`, PSI (`/proc/pressure`) | manque de mémoire |

## Les uevents et udev
Brancher un périphérique : le noyau émet un **uevent** (message netlink : « `block` / `add` / `sdb` »). Le démon **udev** le reçoit, applique ses règles (noms, droits), puis **ré-émet** l'événement aux applications (via `libudev`, D-Bus ou GIO).
```
udevadm monitor            # voir les uevents en direct en branchant une clé USB
```

## Réveil, latence, énergie
Tant que la boucle est dans `epoll_wait`, le **processeur peut dormir** : c'est l'une des raisons pour lesquelles une application événementielle consomme très peu de batterie. Un sondage toutes les 10 ms l'empêcherait de dormir.

## À retenir
Le matériel interrompt le noyau ; le noyau rend l'événement **lisible** sur un descripteur ; le programme **attend** ce descripteur avec `epoll`. Tout le reste du cours se construit sur cette idée.

## Exercices
1. Surveille `/tmp` avec le code inotify et vérifie les masques pour `touch`, `rm`, `echo >>`.
2. Avec `eventfd` + `epoll`, réveille la boucle depuis un thread.
3. Lance `udevadm monitor` et note les événements produits en branchant un périphérique USB.
