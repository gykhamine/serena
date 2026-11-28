# 05 — L'ordonnanceur : partager le temps processeur

## Le problème
Il y a bien plus de tâches prêtes que de cœurs. L'**ordonnanceur** (*scheduler*, dans `kernel/sched/`) décide **qui** s'exécute, **sur quel cœur** et **pour combien de temps**.

## Le tic et la préemption
Le timer matériel interrompt régulièrement le CPU (README 08). Dans ce gestionnaire, le noyau regarde si la tâche courante a épuisé son temps ; si oui, il la **préempte** : il sauvegarde son état et en choisit une autre. L'application n'a pas son mot à dire : c'est la **préemption**. Une tâche peut aussi céder la main d'elle-même en s'endormant (attente d'un disque, `sleep`, verrou).

## Le changement de contexte
Passer d'une tâche A à une tâche B (*context switch*) :
1. sauvegarder registres et pointeur de pile de A,
2. changer d'espace d'adresses (nouvelle table de pages),
3. restaurer l'état de B, et reprendre où B s'était arrêtée.

C'est un coût : plus on change souvent, moins on travaille vraiment.

## Politiques et classes
| Classe | Politique | Usage |
|---|---|---|
| Normale | `SCHED_OTHER` (CFS, puis EEVDF dans les noyaux récents) | programmes ordinaires : partage **équitable** |
| Temps réel | `SCHED_FIFO`, `SCHED_RR` | tâches critiques, priorité stricte |
| Échéance | `SCHED_DEADLINE` | tâches avec contrainte de temps |
| Inactif | `SCHED_IDLE` | tâches de fond |

Principe de l'ordonnancement équitable : chaque tâche a un « temps virtuel » consommé ; celle qui en a **le moins** passe en premier. Le **niveau de gentillesse** (*nice*, de -20 à 19) pondère ce partage.

## Agir sur l'ordonnanceur depuis Python
```python
import os

print("nice actuel :", os.nice(0))
os.nice(5)                                     # devenir plus « gentil » (moins prioritaire)
print("après nice +5 :", os.nice(0))

# Affinité : n'autoriser que certains cœurs (appel sched_setaffinity)
print("cœurs permis :", os.sched_getaffinity(0))
os.sched_setaffinity(0, {0})                   # rester sur le cœur 0
print("cœurs permis :", os.sched_getaffinity(0))

os.sched_yield()                               # céder volontairement la main
```
Passer en temps réel (`os.sched_setscheduler(0, os.SCHED_FIFO, os.sched_param(10))`) demande des droits élevés (`CAP_SYS_NICE`, README 13).

## Multi-cœurs : équilibrage
Chaque cœur a sa **file d'exécution** (*runqueue*). Le noyau déplace périodiquement des tâches pour équilibrer la charge, en tenant compte des caches et de la topologie (NUMA, hyperthreading). L'**affinité** fixe permet d'éviter ces migrations.

## Les groupes de contrôle (cgroups)
Pour limiter une **famille** de processus (conteneur, service) : pourcentage de CPU, mémoire, E/S. Le noyau applique ces quotas dans l'ordonnanceur (README 13).

## Mesurer
```python
import time, os
t = os.times()
print("temps utilisateur / noyau :", t.user, t.system)     # temps passé en ring 3 vs ring 0
print(open("/proc/loadavg").read())                         # charge moyenne 1, 5, 15 min
print(open(f"/proc/{os.getpid()}/schedstat").read())        # temps CPU, attente, nombre de passages
```

## À retenir
L'ordonnanceur crée l'**illusion** que chaque programme a sa propre machine. Il est préemptif, équitable par défaut, et réglable (nice, affinité, classes).

## Exercices
1. Lance deux boucles infinies avec `nice` 0 et 19 et compare leur consommation CPU (`top`).
2. Fixe l'affinité d'un script sur un seul cœur et observe l'effet avec `htop`.
3. Mesure la part de temps « système » d'un script qui fait beaucoup de petits `os.write`.
