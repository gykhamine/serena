# 12 — Communication et synchronisation

## Pourquoi le noyau s'en mêle
Les processus sont isolés (README 06). Pour coopérer, ils ont besoin de canaux **fournis par le noyau**. Et comme plusieurs tâches (ou cœurs) accèdent aux mêmes données, il faut aussi des mécanismes de **synchronisation**.

## Les mécanismes de communication (IPC)
| Mécanisme | Appels | Particularité |
|---|---|---|
| **Tube** (*pipe*) | `pipe` | flux d'octets unidirectionnel, entre parent et enfant |
| **Tube nommé** (FIFO) | `mkfifo` | idem, mais avec un nom dans le système de fichiers |
| **Socket Unix** | `socket(AF_UNIX)` | bidirectionnel, local, peut passer des descripteurs |
| **Mémoire partagée** | `shm_open`, `mmap` | la plus rapide : même page physique mappée chez deux processus |
| **File de messages** | `mq_*`, `msgget` | messages délimités |
| **Signaux** | `kill` | notifications simples (README 08) |

## Tube : le ciment du shell
`ls | grep py` : le shell crée un tube, lance deux processus et relie la sortie de l'un à l'entrée de l'autre. Le noyau gère un **tampon** (64 Ko) : le lecteur dort si vide, l'écrivain dort si plein.

```python
import os

lire, ecrire = os.pipe()                 # appel pipe() -> deux descripteurs
pid = os.fork()
if pid == 0:                             # enfant : écrit
    os.close(lire)
    os.write(ecrire, b"message du fils")
    os._exit(0)
os.close(ecrire)                         # parent : lit
print(os.read(lire, 100))
os.waitpid(pid, 0)
```

## Mémoire partagée
```python
from multiprocessing import shared_memory, Process

def fils(nom):
    shm = shared_memory.SharedMemory(name=nom)
    shm.buf[0:5] = b"salut"              # écrit dans la même page physique que le parent
    shm.close()

shm = shared_memory.SharedMemory(create=True, size=64)   # shm_open + mmap
p = Process(target=fils, args=(shm.name,)); p.start(); p.join()
print(bytes(shm.buf[0:5]))
shm.close(); shm.unlink()
```
Aucune copie, aucun appel système par échange : mais **aucune protection** non plus, il faut synchroniser soi-même.

## Le problème de la concurrence
```python
import threading
compteur = 0
def inc():
    global compteur
    for _ in range(1_000_000):
        compteur += 1                    # lecture, addition, écriture : pas atomique
ts = [threading.Thread(target=inc) for _ in range(4)]
[t.start() for t in ts]; [t.join() for t in ts]
print(compteur)                          # peut être < 4 000 000 : course critique
```
Solution : un **verrou** (`threading.Lock`).

## Le futex : comment les verrous marchent vraiment
Un verrou qui appellerait le noyau à chaque fois serait trop lent. Linux fournit le **futex** (*fast userspace mutex*) :
- **cas courant** (verrou libre) : une simple opération atomique **en espace utilisateur**, sans appel système ;
- **cas de conflit** : le processus appelle `futex(FUTEX_WAIT)`, le noyau l'**endort** ; au déverrouillage, `futex(FUTEX_WAKE)` le réveille.

Les `threading.Lock`, `Condition`, `Semaphore` de Python (via `pthread`/sémaphores de la libc) reposent dessus. On le voit avec `strace -f -e futex python3 script.py`.

## Synchronisation **dans** le noyau
Le noyau est lui-même concurrent (plusieurs cœurs, interruptions). Il utilise :
- **spinlock** : on **tourne en boucle** en attendant (très court, interdit de dormir) ;
- **mutex** et **sémaphore** : on dort si occupé ;
- **RCU**, opérations atomiques, désactivation de la préemption.
```c
static DEFINE_SPINLOCK(verrou);
unsigned long drapeaux;
spin_lock_irqsave(&verrou, drapeaux);      // coupe aussi les interruptions locales
/* section critique brève */
spin_unlock_irqrestore(&verrou, drapeaux);
```
Un **interblocage** (*deadlock*) dans le noyau gèle la machine ; d'où l'outil de détection `lockdep`.

## À retenir
Le noyau fournit les canaux (tubes, sockets, mémoire partagée) et les primitives d'attente (futex). Les verrous rapides restent en espace utilisateur ; le noyau n'intervient que pour endormir et réveiller.

## Exercices
1. Reproduis la course critique, puis corrige-la avec `Lock`.
2. Écris un échange parent/enfant par `os.pipe` dans les deux sens (deux tubes).
3. Lance `strace -f -e futex` sur le programme à verrous et repère `FUTEX_WAIT`.
