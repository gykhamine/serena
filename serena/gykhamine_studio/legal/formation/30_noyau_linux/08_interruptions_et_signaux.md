# 08 — Interruptions, exceptions et signaux

## Trois mécanismes à ne pas confondre
| Mécanisme | Origine | Exemple | Destinataire |
|---|---|---|---|
| **Interruption** | matériel, asynchrone | paquet reçu, tic du timer, touche pressée | le noyau |
| **Exception** | le CPU, synchrone, causée par l'instruction | division par zéro, défaut de page | le noyau |
| **Signal** | logiciel, remis à un processus | `SIGINT` (Ctrl-C), `SIGKILL`, `SIGSEGV` | le processus |

## Les interruptions matérielles
Un périphérique lève une **IRQ**. Le CPU s'arrête, sauvegarde son état, passe en ring 0 et saute au **gestionnaire** indiqué par la table des vecteurs (**IDT**). Les gestionnaires doivent être **très courts** : ils font le strict minimum (acquitter, noter l'événement) et reportent le reste.

Deux moitiés :
- **moitié haute** (*top half*) : immédiate, interruptions masquées ;
- **moitié basse** (*bottom half* : softirq, tasklet, workqueue) : travail différé, exécuté peu après.

Exemple : une carte réseau reçoit un paquet -> IRQ -> la moitié haute note l'événement -> la moitié basse (softirq réseau) traite le paquet et réveille le processus qui attend sur son socket.

```python
# Compteurs d'interruptions par CPU, fournis par le noyau
for ligne in open("/proc/interrupts").read().splitlines()[:6]:
    print(ligne[:90])
```

## Les exceptions
Le CPU lève une exception quand une instruction ne peut pas aboutir. Le noyau regarde pourquoi :
- défaut de page **légitime** -> il le règle (README 06) ;
- erreur **fatale pour le programme** -> il envoie un signal (`SIGSEGV`, `SIGFPE`, `SIGILL`).

## Les signaux
Un signal est une **notification asynchrone** envoyée à un processus par le noyau ou par un autre processus (`kill`). À sa réception, le processus :
- exécute l'action **par défaut** (terminer, ignorer, arrêter), ou
- exécute **son gestionnaire** s'il en a installé un, ou
- l'ignore. (`SIGKILL` et `SIGSTOP` ne peuvent être ni interceptés ni ignorés.)

Le noyau remet le signal **au retour en espace utilisateur** : il détourne l'exécution vers le gestionnaire, puis reprend là où on était (`sigreturn`).

```python
import signal, os, time

def gestionnaire(num, cadre):
    print("signal reçu :", signal.Signals(num).name)

signal.signal(signal.SIGUSR1, gestionnaire)
signal.signal(signal.SIGINT,  gestionnaire)         # Ctrl-C n'arrête plus le programme

os.kill(os.getpid(), signal.SIGUSR1)                # appel système kill()
time.sleep(0.1)

signal.alarm(2)                                     # le noyau enverra SIGALRM dans 2 s
signal.signal(signal.SIGALRM, lambda *a: print("réveil"))
signal.pause()                                      # attendre un signal (appel pause)
```
En Python, le gestionnaire s'exécute dans le **thread principal**, entre deux instructions du bytecode.

## Signaux usuels
| Signal | N° | Usage |
|---|---|---|
| SIGINT | 2 | Ctrl-C |
| SIGTERM | 15 | demande d'arrêt polie |
| SIGKILL | 9 | arrêt immédiat, non interceptable |
| SIGSEGV | 11 | accès mémoire illégal |
| SIGCHLD | 17 | un enfant s'est terminé |
| SIGUSR1/2 | 10/12 | libres pour l'application |

## En C
```c
#include <signal.h>
#include <stdio.h>
#include <unistd.h>
static void h(int s) { write(1, "signal\n", 7); }   // write est sûr en gestionnaire, printf non
int main(void) {
    struct sigaction sa = { .sa_handler = h };
    sigaction(SIGUSR1, &sa, NULL);
    kill(getpid(), SIGUSR1);
    return 0;
}
```

## Les timers
Le noyau programme le matériel pour être **interrompu** à échéance ; c'est ce qui réveille `sleep` et alimente `SIGALRM`, `select` avec délai, etc.

## À retenir
Interruption = le matériel interpelle le noyau. Exception = le CPU signale un problème. Signal = le noyau (ou un processus) interpelle un processus. Les trois ramènent le contrôle au noyau sans que le programme ne le demande.

## Exercices
1. Installe un gestionnaire `SIGTERM` qui nettoie puis quitte proprement.
2. Observe l'augmentation des compteurs du timer dans `/proc/interrupts` pendant 5 secondes.
3. Explique pourquoi `SIGKILL` ne peut pas être intercepté.
