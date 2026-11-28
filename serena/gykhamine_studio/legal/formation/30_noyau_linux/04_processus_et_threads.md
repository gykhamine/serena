# 04 — Processus, threads et `task_struct`

## Qu'est-ce qu'un processus ?
Un **processus** est un programme **en cours d'exécution** avec :
- un **espace d'adresses** privé (mémoire virtuelle, README 06),
- une table de **descripteurs de fichiers** ouverts,
- des **identités** (PID, UID, GID),
- un ou plusieurs **fils d'exécution** (threads).

Pour le noyau, processus et thread sont la même structure : **`task_struct`**. Un thread est simplement une tâche qui **partage** mémoire et fichiers avec d'autres.

```c
// Simplifié : quelques champs de task_struct (include/linux/sched.h)
struct task_struct {
    int                 state;       /* en cours, prêt, endormi… */
    pid_t               pid, tgid;   /* tgid = PID « visible » du processus */
    struct mm_struct   *mm;          /* espace d'adresses (NULL pour un thread noyau) */
    struct files_struct*files;       /* descripteurs ouverts */
    struct cred        *cred;        /* identité et droits */
    struct task_struct *parent;
    /* … plusieurs centaines de champs */
};
```

## États d'un processus
| État (`ps`) | Sens |
|---|---|
| R | prêt ou en cours d'exécution |
| S | endormi, attend un événement (interrompable) |
| D | endormi, attend le matériel (non interrompable, ex. disque) |
| T | arrêté (signal SIGSTOP) |
| Z | zombie : terminé, attend que le parent lise son code de retour |

## Créer un processus : `fork` / `clone`, puis `execve`
```python
import os, sys

pid = os.fork()                 # appel système clone() : copie le processus
if pid == 0:                    # --- enfant ---
    os.execv("/bin/echo", ["echo", "bonjour du fils"])   # remplace le programme
else:                           # --- parent ---
    _, statut = os.waitpid(pid, 0)                       # attend la fin
    print("code de retour :", os.waitstatus_to_exitcode(statut))
```
- **`fork`** : le noyau duplique la `task_struct`. La mémoire est copiée **paresseusement** (*copy-on-write* : les pages ne sont réellement copiées que si l'un des deux écrit).
- **`execve`** : le noyau remplace l'image mémoire par un nouveau programme (format ELF), garde le PID.
- **`wait`** : récupère le code de sortie et libère le zombie.

`subprocess.run` de Python fait exactement cela (en pratique via `posix_spawn` ou `fork+exec`).

## Threads
```python
import threading, os
def travail():
    print("thread", threading.get_native_id(), "dans le processus", os.getpid())
t = threading.Thread(target=travail); t.start(); t.join()
```
`threading` crée de **vrais** threads noyau (appel `clone` avec `CLONE_VM | CLONE_FILES…`). Le noyau les ordonnance indépendamment sur plusieurs cœurs. Attention : le **GIL** de CPython (README 14) limite l'exécution simultanée de code Python, pas celle du noyau.

## Identités
`os.getpid()`, `os.getuid()`, `os.getgid()`. Le noyau consulte `cred` à chaque accès pour décider d'autoriser ou refuser (README 13).

## Fin d'un processus
Par `exit()`, par un signal fatal, ou par le noyau (OOM killer, README 06). Le noyau libère mémoire et descripteurs, notifie le parent (`SIGCHLD`) et laisse un zombie jusqu'au `wait`.

## Observer
```python
import os
for nom in ("status", "maps", "fd"):
    print(f"/proc/{os.getpid()}/{nom}")        # le noyau expose chaque processus comme dossier
print(open(f"/proc/{os.getpid()}/status").read()[:300])
```

## À retenir
Processus = `task_struct`. On crée par `fork`/`clone`, on remplace par `exec`, on attend par `wait`. Un thread est un processus qui partage ses ressources.

## Exercices
1. Crée un enfant qui affiche son PID et celui de son parent, et récupère son code de retour.
2. Provoque un zombie (parent qui ne fait pas `wait`) et observe l'état `Z` avec `ps`.
3. Lance 4 threads et vérifie leurs identifiants dans `/proc/<pid>/task/`.
