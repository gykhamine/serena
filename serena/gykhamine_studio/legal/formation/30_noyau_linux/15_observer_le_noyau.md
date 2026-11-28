# 15 — Observer et diagnostiquer le noyau

Principe : **ne rien affirmer sans l'avoir vérifié**. Le noyau expose presque tout ce qu'il fait.

## 1. `/proc` et `/sys` : l'état en direct
```python
import os
pid = os.getpid()
for f in ("status", "stat", "maps", "limits", "io", "cmdline", "environ"):
    print(f, "->", os.path.exists(f"/proc/{pid}/{f}"))

def lire(c): return open(c).read()
print(lire("/proc/loadavg"))                    # charge
print(lire("/proc/uptime"))                     # secondes depuis le démarrage
print(lire("/proc/version"))                    # noyau et compilateur
```
Un **mini `ps`** en Python :
```python
import os
for d in filter(str.isdigit, os.listdir("/proc")):
    try:
        nom = open(f"/proc/{d}/comm").read().strip()
        etat = open(f"/proc/{d}/stat").read().split(")")[1].split()[0]
        print(f"{int(d):>7}  {etat}  {nom}")
    except (FileNotFoundError, ProcessLookupError):
        pass                                     # le processus s'est terminé entre-temps
```

## 2. `strace` : les appels système d'un programme
| Commande | Usage |
|---|---|
| `strace prog` | tous les appels |
| `strace -f prog` | suit aussi les threads et enfants |
| `strace -e trace=openat,read prog` | filtre |
| `strace -c prog` | **statistiques** : nombre et temps par appel |
| `strace -T -tt prog` | durée de chaque appel, horodatage |
| `strace -p PID` | s'attache à un processus en cours |
`strace` utilise l'appel système **`ptrace`** : le noyau arrête le processus avant et après chaque appel.

## 3. `ltrace`, `lsof`, `ss`
- `lsof -p PID` : fichiers et sockets ouverts (= `/proc/PID/fd`)
- `ss -tanp` : sockets TCP et leur processus
- `ltrace` : appels de bibliothèque (libc)

## 4. `perf` : profiler le CPU
`perf top`, `perf stat prog` (cycles, défauts de page, changements de contexte), `perf record` / `perf report`. S'appuie sur les **compteurs matériels** du processeur.

## 5. `dmesg` et `journalctl -k`
Messages du noyau : détection du matériel, erreurs de disque, OOM killer, refus SELinux.
```python
import subprocess
print(subprocess.run(["dmesg", "--human", "--nopager"], capture_output=True, text=True).stdout[-500:])
```

## 6. ftrace et eBPF : voir **dedans**
- **ftrace** (`/sys/kernel/tracing`) : tracer les fonctions du noyau, les événements d'ordonnancement.
- **tracepoints** et **kprobes** : points d'observation dans le noyau.
- **eBPF** : de petits programmes **vérifiés** puis exécutés **dans** le noyau, de façon sûre, pour compter, filtrer, agréger (`bpftrace`, `bcc`).
```
# Compter les appels système par processus (bpftrace)
bpftrace -e 'tracepoint:raw_syscalls:sys_enter { @[comm] = count(); }'
```

## 7. Mesurer depuis Python
```python
import resource, os, time
t0 = time.perf_counter(); c0 = os.times()
sum(i * i for i in range(2_000_000))
c1 = os.times()
print("mur   :", round(time.perf_counter() - t0, 3))
print("user  :", round(c1.user   - c0.user, 3))        # ring 3
print("sys   :", round(c1.system - c0.system, 3))      # ring 0 (appels système)
r = resource.getrusage(resource.RUSAGE_SELF)
print("défauts de page :", r.ru_minflt, "mineurs,", r.ru_majflt, "majeurs")
print("chgts de contexte :", r.ru_nvcsw, "volontaires,", r.ru_nivcsw, "forcés")
```
Lecture : si **sys** est élevé, le programme passe son temps dans le noyau (trop de petits appels). Si **défauts majeurs** élevés : la mémoire manque. Si **forcés** élevés : trop de concurrence pour les cœurs.

## 8. Méthode de diagnostic
1. **Symptôme** : lent, bloqué, mémoire qui monte ?
2. `top`/`htop` : CPU, mémoire, état (R, S, D).
3. `strace -c` / `strace -p` : à quel appel est-il bloqué ?
4. `/proc/PID/stack`, `wchan` : où le noyau le fait-il attendre ?
5. `dmesg` : le noyau a-t-il signalé quelque chose ?

## À retenir
Le noyau est **observable** : `/proc`, `/sys`, `strace`, `perf`, `dmesg`, eBPF. Un bon développeur Python sait descendre d'un niveau quand le comportement l'étonne.

## Exercices
1. Écris un `ps` simplifié avec `/proc` (PID, état, nom, mémoire résidente).
2. Compare `strace -c` pour la lecture d'un fichier par blocs de 1 octet et de 64 Ko.
3. Trouve l'appel système où un script `input()` est bloqué (`strace -p`).
