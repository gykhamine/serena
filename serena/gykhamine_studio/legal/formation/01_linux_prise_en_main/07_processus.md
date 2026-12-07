# 07 — Les processus

## Définition
Un **processus** est un programme **en cours d'exécution**. Le noyau lui attribue :
- un **PID** (identifiant), un **PPID** (le PID de son parent) ;
- un propriétaire (UID/GID) ;
- sa **mémoire** isolée, ses **fichiers ouverts**, son **dossier courant**, son **environnement** ;
- un **état**.

Tout processus naît d'un autre : l'arbre des processus a pour racine le premier processus du système (PID 1, le gestionnaire de services, voir README 10).

## Les états d'un processus
| Code | État |
|---|---|
| `R` | en cours d'exécution ou prêt |
| `S` | endormi (attend un événement) |
| `D` | attente non interruptible (disque) |
| `T` | arrêté (suspendu) |
| `Z` | **zombie** : terminé, son parent n'a pas encore lu son code de retour |

## Bash (référence)
```bash
ps                        # mes processus du terminal
ps aux                    # tous les processus (utilisateur, %CPU, %MEM, commande)
ps -ef --forest           # arbre parent/enfants
ps -o pid,ppid,stat,user,cmd -p 1234     # colonnes choisies pour un PID
pgrep -a python           # trouver par nom
pstree -p                 # arbre graphique
top                       # vue en direct (q quitter) ; M trier par mémoire, P par CPU
echo $$                   # PID du shell courant
echo $!                   # PID du dernier processus lancé en arrière-plan
```
Exemple de ligne de `ps aux` :
```
USER   PID %CPU %MEM    VSZ   RSS TTY  STAT START TIME COMMAND
isac  2481  0.3  1.2 412300 96000 ?    Sl   09:12 0:04 python3 app.py
```
`VSZ` = mémoire virtuelle, `RSS` = mémoire réellement utilisée.

## Le système de fichiers `/proc`
Chaque processus a un dossier `/proc/<PID>/` :
```bash
cat /proc/$$/status | head -8      # nom, état, PID, PPID, UID, mémoire
ls -l /proc/$$/fd                  # fichiers ouverts
cat /proc/$$/cmdline | tr '\0' ' ' # ligne de commande
readlink /proc/$$/cwd              # dossier courant
tr '\0' '\n' < /proc/$$/environ     # environnement
```
`lsof -p PID` liste aussi les fichiers ouverts (outil présent selon la distribution).

## Python
```python
import os, psutil           # psutil est une bibliothèque tierce (facultative)

print("PID", os.getpid(), "parent", os.getppid(), "UID", os.getuid())

# Sans bibliothèque : lire /proc
for ligne in open(f"/proc/{os.getpid()}/status"):
    if ligne.startswith(("Name", "State", "VmRSS")):
        print(ligne.strip())

# Avec psutil
p = psutil.Process()
print(p.name(), p.status(), p.memory_info().rss // 1024, "Kio", p.num_threads())
for q in psutil.process_iter(["pid", "name"]):
    if q.info["name"] == "python3": print(q.info)
```

## JavaScript (Node)
```js
console.log(process.pid, process.ppid, process.cwd());
console.log(process.memoryUsage().rss / 1024, "Kio");
console.log(process.uptime(), process.argv, process.platform);
```

## C++
```cpp
#include <unistd.h>
#include <fstream>
cout << "PID " << getpid() << " parent " << getppid() << endl;
ifstream st("/proc/self/status");              // « self » = le processus courant
string l;
while (getline(st, l)) if (l.rfind("VmRSS", 0) == 0) cout << l << endl;
```

## Processus et threads
Un processus peut contenir plusieurs **threads** (fils d'exécution) qui **partagent** sa mémoire. Deux processus, eux, ont des mémoires séparées : c'est plus sûr, mais l'échange passe par des tubes, sockets ou fichiers.
```bash
ps -eLf | head -3      # un thread par ligne (colonne LWP)
```

## Pièges à retenir
- Un PID est **réutilisé** après la fin d'un processus : ne pas s'y fier longtemps.
- Les zombies ne consomment pas de mémoire mais encombrent la table ; la cause est un parent qui n'appelle pas `wait()`.
- `kill` sur un PID lu dans un fichier peut viser un autre processus si le PID a été recyclé.
- Les arguments de ligne de commande sont visibles de tous dans `ps` : **ne jamais y passer de mot de passe**.

## Exercices
1. Trouve le PID et le PPID de ton shell, puis le parent de ce parent.
2. Lance `sleep 100 &`, retrouve-le avec `ps` et inspecte `/proc/<PID>/status`.
3. Affiche les 5 processus qui consomment le plus de mémoire (`ps aux --sort=-%mem | head`).
