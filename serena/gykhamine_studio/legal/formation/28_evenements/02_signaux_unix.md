# 02 — Les signaux Unix

## Rappel
Un **signal Unix** est une notification **minimale** (un numéro) envoyée par le noyau ou par un autre processus **à un processus**. Il interrompt le programme **n'importe où** dans son exécution. Vue d'ensemble : cours « noyau Linux », README 08.

| Signal | N° | Origine habituelle | Action par défaut |
|---|---|---|---|
| `SIGINT` | 2 | Ctrl-C | terminer |
| `SIGTERM` | 15 | `kill`, arrêt du système, systemd | terminer |
| `SIGKILL` | 9 | `kill -9`, OOM killer | terminer, **non interceptable** |
| `SIGHUP` | 1 | terminal fermé ; souvent « recharger la configuration » | terminer |
| `SIGCHLD` | 17 | un enfant s'est terminé | ignorer |
| `SIGUSR1/2` | 10/12 | libres pour l'application | terminer |
| `SIGPIPE` | 13 | écriture dans un tube fermé | terminer |
| `SIGSEGV` | 11 | accès mémoire illégal | terminer + core |

## Pourquoi les signaux sont délicats
Le noyau **détourne** le programme pour exécuter le gestionnaire, **à un instant quelconque**. Conséquences :
1. Le programme peut être **au milieu** d'une opération (écriture dans une structure, `malloc`) ;
2. En C, seules les fonctions « **async-signal-safe** » sont autorisées dans un gestionnaire (`write`, `_exit`… mais pas `printf` ni `malloc`) ;
3. Les signaux ne portent **aucune donnée** (juste le numéro) ; plusieurs signaux identiques peuvent **se fondre en un seul**.

Règle d'or : **dans un gestionnaire de signal, ne rien faire d'autre que noter ou réveiller la boucle.**

## Python : les gestionnaires s'exécutent entre deux instructions
Python n'exécute **pas** votre fonction dans le gestionnaire C : il note le signal et appelle votre fonction **dans le fil principal, entre deux instructions du bytecode**. Plus sûr qu'en C, mais attention :
```python
import signal, sys

def arret(num, cadre):
    print("signal", signal.Signals(num).name)
    sys.exit(0)

signal.signal(signal.SIGTERM, arret)
signal.signal(signal.SIGINT, arret)
signal.signal(signal.SIGHUP, lambda n, c: print("recharger la configuration"))
signal.signal(signal.SIGPIPE, signal.SIG_IGN)     # ignorer : write() renverra BrokenPipeError
```
Piège : **dans GTK, la boucle C ne rend pas la main à Python** tant qu'elle attend ; un `signal.signal` classique peut **ne pas être appelé** avant le prochain événement. Solution : GLib.

## La bonne méthode avec GLib : `unix_signal_add`
GLib reçoit le signal par un **descripteur** (technique du « tube auto-référencé ») et appelle votre fonction **dans la boucle principale**, comme n'importe quel événement : **aucune restriction**.
```python
import signal
from gi.repository import GLib, Gtk

def arreter(*_):
    print("arrêt propre demandé")
    app.quit()
    return GLib.SOURCE_REMOVE

GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, arreter)
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGINT, arreter)
```
Le signal est ainsi **converti en événement ordinaire** : on peut y fermer des fenêtres, enregistrer l'état, etc.

## La technique générale : le tube auto-référencé (*self-pipe*)
```python
import os, signal, select

lire, ecrire = os.pipe()
os.set_blocking(ecrire, False)
signal.set_wakeup_fd(ecrire)                 # Python écrit l'octet du numéro de signal dans ce tube
signal.signal(signal.SIGUSR1, lambda *a: None)

ep = select.epoll(); ep.register(lire, select.EPOLLIN)
os.kill(os.getpid(), signal.SIGUSR1)
for fd, _ in ep.poll(1):
    print("signal reçu :", signal.Signals(os.read(fd, 1)[0]).name)
```
Résultat : un signal (asynchrone, dangereux) devient une **donnée sur un descripteur** (synchrone, sûre), attendue par `epoll` avec tout le reste. `signalfd` (Linux) fait la même chose côté noyau ; asyncio utilise `loop.add_signal_handler`.

## Un service bien élevé
```
SIGTERM → arrêt propre (c'est ce qu'envoie systemd, puis SIGKILL après un délai)
SIGHUP  → relire la configuration
SIGUSR1 → afficher l'état / vider le journal
```
```python
def recharger(*_):
    relire_configuration()
    return GLib.SOURCE_CONTINUE          # continuer à écouter les prochains SIGHUP

GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGHUP, recharger)
```

## Envoyer un signal
```python
import os, signal
os.kill(pid, signal.SIGUSR1)           # à un autre processus (même utilisateur, sinon root)
signal.raise_signal(signal.SIGUSR1)    # à soi-même
```
Shell : `kill -USR1 <pid>`, `pkill -HUP nom`, `kill -l` pour la liste.

## Signaux et processus enfants
`SIGCHLD` prévient qu'un enfant a terminé ; il reste **zombie** jusqu'au `wait`. Avec GLib : `GLib.child_watch_add(GLib.PRIORITY_DEFAULT, pid, callback)` appelle `callback(pid, statut)` **dans la boucle**, sans manipuler `SIGCHLD`.
```python
import subprocess
p = subprocess.Popen(["sleep", "2"])
GLib.child_watch_add(GLib.PRIORITY_DEFAULT, p.pid, lambda pid, statut: print("terminé :", pid, statut))
```

## Signaux vs autres mécanismes
Les signaux Unix sont adaptés à : **arrêt, rechargement, avertissement** envoyés par le système ou un administrateur. Pour **échanger des données** ou des événements applicatifs : tubes, sockets, **signaux GObject** (04) ou **D-Bus** (07).

## À retenir
Un signal Unix est **brut et asynchrone**. Le convertir en événement de boucle (`GLib.unix_signal_add`, *self-pipe*) pour le traiter en sécurité.

## Exercices
1. Écris un programme GTK qui se ferme proprement sur `SIGTERM` (vérifie avec `kill`).
2. Utilise `SIGHUP` pour relire un fichier de configuration sans redémarrer.
3. Lance un enfant avec `subprocess.Popen` et affiche son code de sortie avec `child_watch_add`.
