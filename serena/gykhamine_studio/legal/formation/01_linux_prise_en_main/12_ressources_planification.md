# 12 — Ressources système et tâches planifiées

## Surveiller les ressources (Bash)
```bash
uptime                  # durée de fonctionnement et charge moyenne (1, 5, 15 min)
nproc                   # nombre de cœurs
free -h                 # mémoire : total, utilisée, disponible, swap
df -h                   # espace disque par système de fichiers
du -sh dossier          # taille d'un dossier
du -h --max-depth=1 /var | sort -h      # quels sous-dossiers pèsent le plus
top                     # vue en direct (q quitter)
vmstat 1 5              # mémoire/CPU/disque, 5 mesures espacées d'une seconde
ss -tlnp                # ports à l'écoute
```
**Charge moyenne** : nombre moyen de processus qui veulent le processeur. Sur 4 cœurs, une charge de 4 = saturation ; bien en dessous = confortable.

Lire la colonne `available` de `free`, pas `free` : Linux utilise la mémoire libre comme **cache** disque, ce qui est normal.

## Limiter les ressources d'un processus
```bash
ulimit -a               # limites de la session (fichiers ouverts, processus, mémoire…)
ulimit -n               # nombre maximal de fichiers ouverts
ulimit -v 2000000       # limite mémoire virtuelle (Kio) pour les processus lancés ensuite
timeout 5 ./programme   # temps maximal
```
Pour un service (README 10), systemd offre des limites : `MemoryMax=500M`, `CPUQuota=50%`, `TasksMax=100`, `LimitNOFILE=4096`. Pour un essai ponctuel : `systemd-run --scope -p MemoryMax=200M ./programme`.

Une **limite** protège le système contre un programme défectueux (fuite mémoire, boucle de création de processus, trop de fichiers ouverts).

## Python
```python
import os, shutil, resource

print(os.cpu_count(), os.getloadavg())             # cœurs, charge 1/5/15 min
total, utilise, libre = shutil.disk_usage("/")
print(f"disque libre : {libre / total:.0%}")

def memoire_dispo_kio():
    for l in open("/proc/meminfo"):
        if l.startswith("MemAvailable"):
            return int(l.split()[1])
print(memoire_dispo_kio() // 1024, "Mio disponibles")

# Limiter son PROPRE programme
resource.setrlimit(resource.RLIMIT_AS, (500 * 2**20, 500 * 2**20))      # 500 Mio de mémoire
resource.setrlimit(resource.RLIMIT_NOFILE, (256, 256))                  # 256 fichiers ouverts
print(resource.getrlimit(resource.RLIMIT_NPROC))
```

## JavaScript (Node)
```js
const os = require("os"), fs = require("fs");
console.log(os.cpus().length, os.loadavg());
console.log(os.freemem() / 2**20, "Mio libres sur", os.totalmem() / 2**20);
const s = fs.statfsSync("/");
console.log((s.bavail * s.bsize) / 2**30, "Gio libres");
```

## C++
```cpp
#include <sys/resource.h>
#include <sys/sysinfo.h>
struct rlimit rl = {256, 256};
setrlimit(RLIMIT_NOFILE, &rl);                      // limiter les fichiers ouverts
struct sysinfo si; sysinfo(&si);
cout << si.freeram * si.mem_unit / (1 << 20) << " Mio libres, charge "
     << si.loads[0] / 65536.0 << endl;
```

## Tâches planifiées avec `cron`
```bash
crontab -l              # voir ses tâches
crontab -e              # les éditer
```
Une ligne : **5 champs de temps + commande**.
```
┌ minute (0-59)
│ ┌ heure (0-23)
│ │ ┌ jour du mois (1-31)
│ │ │ ┌ mois (1-12)
│ │ │ │ ┌ jour de la semaine (0-7, 0 et 7 = dimanche)
* * * * *  commande
```
```cron
0 2 * * *      /home/isac/scripts/sauvegarde.sh >> /home/isac/sauvegarde.log 2>&1
*/15 * * * *   /usr/bin/python3 /home/isac/releve.py
0 9 * * 1-5    /home/isac/scripts/rapport.sh       # 9 h, du lundi au vendredi
30 3 1 * *     /home/isac/scripts/nettoyage.sh     # le 1er du mois à 3 h 30
@reboot        /home/isac/scripts/demarrage.sh
```
Les minuteries **systemd** (README 10) sont l'alternative moderne, avec journalisation intégrée.

### Les pièges classiques de cron
- L'environnement est **minimal** : `PATH` réduit, aucune de tes variables. Utiliser des **chemins absolus** pour tout (`/usr/bin/python3`, `/home/isac/...`).
- Les erreurs sont perdues sans redirection : ajouter `>> fichier.log 2>&1`.
- Le dossier courant n'est pas celui du script : `cd` explicite au début.
- Une tâche longue peut se **chevaucher** : utiliser un verrou.
```bash
exec 9>/tmp/sauvegarde.lock
flock -n 9 || { echo "déjà en cours"; exit 0; }
```

## Python — un verrou de ce type
```python
import fcntl, sys
verrou = open("/tmp/releve.lock", "w")
try:
    fcntl.flock(verrou, fcntl.LOCK_EX | fcntl.LOCK_NB)
except BlockingIOError:
    sys.exit("déjà en cours")
# ... travail ...
```

## Pièges à retenir
- Un disque plein (`df -h` à 100 %) casse beaucoup de choses silencieusement : journaux, bases de données, sessions.
- Surveiller aussi les **inodes** : `df -i`.
- Les journaux qui grossissent sans fin remplissent le disque : rotation avec `logrotate`, ou `journalctl --vacuum-size=500M`.
- Toujours tester la commande de cron **à la main** avec les mêmes chemins avant de la planifier.

## Exercices
1. Affiche mémoire disponible, charge et espace disque libre en Python, sous forme de rapport de 3 lignes.
2. Écris une tâche cron qui sauvegarde un dossier chaque nuit à 2 h et journalise le résultat.
3. Lance un programme avec `ulimit -n 20` et observe ce qui se passe quand il ouvre trop de fichiers.
