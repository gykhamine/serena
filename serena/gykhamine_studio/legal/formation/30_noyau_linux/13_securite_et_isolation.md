# 13 — Sécurité, contrôle d'accès et isolation

## Le noyau comme arbitre
Chaque appel système sensible est **vérifié** : « ce processus a-t-il le droit ? ». C'est le noyau, et lui seul, qui décide.

## Identités et droits classiques
Chaque tâche porte un **UID** et des **GID** (`os.getuid()`, `os.getgid()`). L'UID 0 (**root**) contourne la plupart des contrôles. Chaque fichier a un propriétaire, un groupe et des droits `rwx` (`chmod`, `os.chmod`).

```python
import os, stat
st = os.stat("/etc/passwd")
print(oct(stat.S_IMODE(st.st_mode)), st.st_uid, os.access("/etc/shadow", os.R_OK))
```
`os.access` demande au noyau : « *mon* UID peut-il lire ? ».

## Les capabilities : découper les pouvoirs de root
Plutôt que « tout ou rien », le noyau divise les privilèges de root en ~40 **capabilities** :
| Capability | Permet |
|---|---|
| `CAP_NET_BIND_SERVICE` | écouter sur un port < 1024 |
| `CAP_SYS_NICE` | régler les priorités, temps réel |
| `CAP_SYS_ADMIN` | monter des systèmes de fichiers, etc. (très large) |
| `CAP_SYS_BOOT` | redémarrer |
```python
print(open("/proc/self/status").read().split("CapEff:")[1].split()[0])   # masque effectif
```

## Isolation : les espaces de noms (namespaces)
Un **namespace** donne à un groupe de processus **sa propre vue** d'une ressource globale :
| Namespace | Isole |
|---|---|
| `pid` | la numérotation des processus (le PID 1 du conteneur) |
| `net` | interfaces, routes, ports |
| `mnt` | arborescence des montages |
| `uts` | nom de machine |
| `ipc` | IPC System V et files de messages |
| `user` | UID/GID (root dans le conteneur ≠ root réel) |
| `cgroup`, `time` | racine des cgroups, horloges |
```python
import os
# Python 3.12+ et CAP_SYS_ADMIN : os.unshare(os.CLONE_NEWUTS) crée un nouvel espace « uts »
print(os.listdir("/proc/self/ns"))                                  # les espaces de noms du processus
```

## Limiter les ressources : cgroups
Les **groupes de contrôle** (*control groups*) bornent CPU, mémoire, E/S, nombre de processus d'un ensemble de tâches. Ils s'administrent via un système de fichiers (`/sys/fs/cgroup`).
```python
print(open("/proc/self/cgroup").read())                  # groupe courant
# Limiter la mémoire d'un groupe (en root) : écrire dans memory.max
# open("/sys/fs/cgroup/mon_groupe/memory.max","w").write("100000000")
```
**Un conteneur (Docker, Podman) n'est rien d'autre qu'un processus Linux** avec des namespaces + des cgroups + des capabilities réduites + seccomp. Il n'y a **pas** de « machine virtuelle » : il y a un seul noyau, partagé.

## Filtrer les appels système : seccomp
Un processus peut s'interdire à lui-même (de manière irréversible) certains appels système : tout appel hors liste tue le processus ou renvoie une erreur. Navigateurs, services sandboxés et conteneurs s'en servent pour limiter les dégâts d'une faille.

## Modules de sécurité (LSM)
**SELinux** et **AppArmor** ajoutent une politique **obligatoire** au-dessus des droits classiques : même root ne peut faire que ce que la politique autorise pour son domaine.

## Autres protections mémoire
- **NX** : pages de données non exécutables ;
- **ASLR** : adresses aléatoires (`/proc/sys/kernel/randomize_va_space`) ;
- séparation noyau/utilisateur (SMEP, SMAP, KPTI) contre les attaques par exécution spéculative.

## Les limites de ressources
```python
import resource
print(resource.getrlimit(resource.RLIMIT_NOFILE))       # nombre max de fichiers ouverts
resource.setrlimit(resource.RLIMIT_CPU, (5, 5))         # 5 s de CPU max, puis SIGXCPU
```

## À retenir
Le noyau vérifie identité, capabilities et politiques à chaque appel sensible, et sait **cloisonner** (namespaces) et **plafonner** (cgroups) : c'est la base des conteneurs.

## Exercices
1. Affiche tes UID/GID et teste l'accès en lecture à `/etc/shadow` avec `os.access`.
2. Compare `/proc/self/ns` de ton shell et d'un conteneur Docker.
3. Réduis `RLIMIT_NOFILE` à 8 et observe l'erreur à l'ouverture de fichiers.
