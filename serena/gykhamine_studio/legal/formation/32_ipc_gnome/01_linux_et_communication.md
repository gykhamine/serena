# 01 — Linux et la communication entre processus : descripteurs, tubes, sockets

## Pourquoi il faut un intermédiaire
Chaque processus a **son propre espace d'adressage** : une variable de A n'existe pas pour B. C'est voulu (isolation, sécurité), grâce à la gestion mémoire du noyau (cours « noyau Linux »). Pour échanger, deux processus demandent au **noyau** un canal commun, par des **appels système**. Presque tous ces canaux sont des **descripteurs de fichier** : un entier que l'on lit, écrit, surveille avec `epoll`.

## Les primitives du noyau
| Primitive | Principe | Usage typique |
|---|---|---|
| **Tube** (`pipe`) | flux d'octets à sens unique, entre parent et fils | `ls \| grep`, `subprocess` |
| **FIFO** (tube nommé) | un tube avec un nom dans le système de fichiers | échange simple entre programmes sans lien de parenté |
| **Socket Unix** | canal **bidirectionnel**, adresse = fichier (ou nom « abstrait ») | **D-Bus**, Wayland, X11, services locaux |
| **Socket réseau** | idem, entre machines | web, SSH |
| **Signal** | un numéro envoyé à un processus (`SIGTERM`, `SIGUSR1`) | arrêter, recharger : **pas** de données |
| **Mémoire partagée** (`mmap`, `memfd`, `shm`) | même page physique vue par plusieurs processus | gros volumes ; **dconf** (lecture) |
| **eventfd** | compteur que l'on incrémente pour « réveiller » | réveils entre fils/processus |
| **inotify** | « préviens-moi si ce fichier change » | surveillance de fichiers |

## Un tube et un fils
```python
import os
lec, ecr = os.pipe()                     # deux descripteurs : lecture, écriture
if os.fork() == 0:                       # processus fils
    os.close(lec); os.write(ecr, b"bonjour du fils"); os._exit(0)
os.close(ecr)
print(os.read(lec, 100).decode())        # le père lit ce que le fils a écrit
os.wait()
```

## Les sockets Unix : le cœur de tout
Une socket Unix est comme un tube **dans les deux sens**, avec en plus : un **serveur** qui attend (`bind`, `listen`, `accept`), plusieurs **clients**, et le noyau qui **identifie** chaque pair.
```python
import os, socket
chemin = "/tmp/test_ipc.sock"
serveur = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
serveur.bind(chemin); serveur.listen()                 # crée le fichier « socket »
if os.fork() == 0:
    c = socket.socket(socket.AF_UNIX); c.connect(chemin); c.sendall(b"salut"); os._exit(0)
conn, _ = serveur.accept()
print(conn.recv(10))
os.wait(); os.unlink(chemin)
```
Le bus de session est exactement cela : `echo $DBUS_SESSION_BUS_ADDRESS` donne `unix:path=/run/user/1000/bus`, et `ls -l /run/user/1000/bus` montre un fichier de type `s` (socket). `/run/user/<uid>/` (variable `XDG_RUNTIME_DIR`) est un dossier privé de l'utilisateur, créé à l'ouverture de session.

## Qui est en face ? `SO_PEERCRED`
Sur une socket Unix, le **noyau** fournit au serveur le **pid, l'uid et le gid** du client. Le client **ne peut pas mentir** : c'est le noyau qui répond.
```python
import socket, struct
a, b = socket.socketpair(socket.AF_UNIX, socket.SOCK_STREAM)
pid, uid, gid = struct.unpack("3i", b.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
print("le pair est le pid", pid, "uid", uid)
```
C'est la base de la sécurité de D-Bus : l'authentification `EXTERNAL` dit au bus « fie-toi à l'uid que le noyau te donne » (P1).

## Passer un descripteur à un autre processus
Une socket Unix peut transporter, avec les octets, un **descripteur de fichier ouvert** (message `SCM_RIGHTS`). Le noyau crée dans le destinataire un **nouveau descripteur** qui désigne le **même fichier ouvert**.
```python
import os, socket
a, b = socket.socketpair()
fd = os.open("/etc/hostname", os.O_RDONLY)
socket.send_fds(a, [b"fd"], [fd])                      # Python 3.9+
msg, fds, flags, adresse = socket.recv_fds(b, 10, 1)
print(os.read(fds[0], 50))                             # le destinataire lit le fichier
```
Ce mécanisme sert à **tout** : tampons graphiques entre application et compositeur (cours « écran », dma-buf), fichiers donnés par un **portail** à une application isolée, et le type **`h`** de D-Bus (P1).

## Mémoire partagée
```python
import mmap, os
m = mmap.mmap(-1, 16)                    # zone anonyme partagée avec les futurs fils
if os.fork() == 0:
    m[:5] = b"melon"; os._exit(0)
os.wait(); print(m[:5])                  # b'melon'
```
Aucune copie, aucun appel système par lecture : c'est ce qui rend la **lecture** d'un réglage dconf si rapide (P4).

## Attendre plusieurs canaux : `epoll`
Un programme qui surveille un bus, un minuteur et une interface doit attendre **plusieurs descripteurs à la fois** (cours « noyau Linux », README 11). `selectors` en Python, la **boucle GLib** (`GLib.MainLoop`) dans GNOME : la boucle endort le processus et le noyau le réveille quand un message arrive.

## Pourquoi ces primitives ne suffisent pas
Avec N programmes qui se parlent directement, on a **N×(N−1)/2** connexions à gérer, et il manque :
- un **annuaire** (comment trouver le programme qui affiche les notifications ?) ;
- un **format de message** commun (types, erreurs, signaux) ;
- un **contrôle des droits** (qui peut appeler quoi ?) ;
- le **lancement à la demande** d'un service absent.
```
 Sans bus : chacun connecté à chacun      Avec bus : tous connectés au bus
   A ─── B                                    A     B
   │ ╲ ╱ │                                      ╲   ╱
   C ─── D                                       BUS
                                                ╱   ╲
                                               C     D
```
Le bus, c'est le **concentrateur** qui apporte annuaire, format, droits et activation. Chapitre suivant : P1.

## Observer soi-même
```
echo $DBUS_SESSION_BUS_ADDRESS ; ls -l $XDG_RUNTIME_DIR/bus
ss -xp | head                                # sockets Unix et processus propriétaires
ls -l /proc/$$/fd                            # descripteurs de votre shell
strace -f -e trace=connect busctl --user list 2>&1 | grep sun_path   # le chemin de la socket du bus
strace -f -e trace=sendmsg,recvmsg busctl --user list               # les messages passent par sendmsg/recvmsg
```
Les exemples ci-dessus sont rassemblés dans `python/exemples/ipc1.py`.

## À retenir
Les processus sont isolés ; le noyau fournit des **canaux** (tubes, sockets Unix, mémoire partagée, signaux), presque tous sous forme de **descripteurs**. La **socket Unix** est reine : bidirectionnelle, identifie le pair (`SO_PEERCRED`), transporte des descripteurs (`SCM_RIGHTS`). Le bus D-Bus est **une socket Unix** plus un protocole et un annuaire.

## Exercices
1. Écris un serveur de socket Unix qui renvoie en majuscules ce qu'il reçoit, et un client.
2. Affiche l'uid et le pid de ton client côté serveur avec `SO_PEERCRED`, sans que le client les envoie.
3. Dans un terminal, lance `strace -f -e trace=connect busctl --user list` et repère le chemin de la socket du bus, puis compare avec `$DBUS_SESSION_BUS_ADDRESS`.
