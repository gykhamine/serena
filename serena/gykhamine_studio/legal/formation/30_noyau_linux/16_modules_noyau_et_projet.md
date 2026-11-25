# 16 — Modules noyau, bonnes pratiques et projet final

## Qu'est-ce qu'un module ?
Un **module noyau** est un morceau de code (`.ko`) chargé **dans** le noyau en cours d'exécution, avec **tous les privilèges** : une erreur peut faire planter la machine (*kernel panic*). Utile pour les pilotes et systèmes de fichiers.

| Commande | Rôle |
|---|---|
| `lsmod` | liste les modules (équivalent de `/proc/modules`) |
| `modinfo nom` | description, paramètres |
| `insmod` / `rmmod` | charger / retirer un fichier |
| `modprobe nom` | charger avec ses dépendances |
| `dmesg` | lire les messages `printk` du module |

```python
for ligne in open("/proc/modules").read().splitlines()[:5]:
    nom, taille, utilises = ligne.split()[:3]
    print(f"{nom:<20} {taille:>8} octets  utilisé {utilises} fois")
```

## Un module minimal
```c
// bonjour.c
#include <linux/init.h>
#include <linux/module.h>
#include <linux/kernel.h>

MODULE_LICENSE("GPL");
MODULE_DESCRIPTION("Premier module");

static int __init bonjour_init(void) {
    pr_info("bonjour : module chargé\n");
    return 0;                      // 0 = succès ; négatif = échec du chargement
}
static void __exit bonjour_exit(void) {
    pr_info("bonjour : module retiré\n");
}
module_init(bonjour_init);
module_exit(bonjour_exit);
```
```make
# Makefile
obj-m += bonjour.o
all:
	make -C /lib/modules/$(shell uname -r)/build M=$(PWD) modules
```
```
make && sudo insmod bonjour.ko && dmesg | tail -1 && sudo rmmod bonjour
```
**À essayer dans une machine virtuelle**, jamais sur une machine de production.

## Pilote caractère + client Python
Après avoir ajouté un pilote exposant `/dev/salut` (README 10), un client Python ne fait que :
```python
with open("/dev/salut", "rb") as f:
    print(f.read(32))
```
Illustration finale du cours : **le pilote est dans le noyau, l'application n'a besoin que d'un fichier**.

## Bonnes pratiques côté application
1. **Fermer** les descripteurs (`with`), sinon on épuise la limite `RLIMIT_NOFILE`.
2. **Regrouper** les appels système (tampons, lectures par blocs).
3. **Gérer les erreurs** `OSError` : disque plein, droits, signal, tube cassé.
4. **Ne pas bloquer** : délais d'attente, `selectors`/`asyncio` pour les E/S nombreuses.
5. **Limiter ses droits** : ne pas tourner en root ; capabilities minimales.
6. **Nettoyer les processus** enfants (`wait`) pour ne pas laisser de zombies.
7. **Gérer SIGTERM** pour s'arrêter proprement.
8. **Mesurer** avant d'optimiser (`strace -c`, `perf`).

## Bonnes pratiques côté noyau
- ne jamais faire confiance à un pointeur utilisateur (`copy_from_user`) ;
- pas d'allocation bloquante dans un contexte d'interruption ;
- libérer tout ce qu'on alloue, dans l'ordre inverse (`goto` d'erreur) ;
- tenir les sections verrouillées courtes ; respecter l'ordre des verrous ;
- journaliser avec `pr_*`, pas avec `printk` brut dans du nouveau code.

## Projet final : un mini-superviseur de processus en Python
Objectif : combiner les notions du cours en **un seul outil**.
Cahier des charges :
1. Lancer une commande en **sous-processus** (`fork` + `execve` via `subprocess`) et la redémarrer si elle meurt.
2. Capturer sa sortie via un **tube** et l'écrire dans un journal.
3. Installer des **gestionnaires de signaux** : `SIGTERM` arrête proprement le superviseur et l'enfant ; `SIGHUP` relit la configuration.
4. Lire dans `/proc/<pid>/status` la **mémoire** de l'enfant et le tuer (`SIGKILL`) s'il dépasse un seuil.
5. Poser des **limites** (`resource.setrlimit`) avant `exec` (CPU, fichiers, mémoire).
6. Servir un petit **état** sur un **socket Unix** (`running`, PID, mémoire).
7. Valider avec `strace -f -c` : lister les appels système utilisés et les relier aux sections du cours.

Squelette :
```python
import os, signal, subprocess, time

arret = False
def sigterm(num, cadre):
    global arret; arret = True
signal.signal(signal.SIGTERM, sigterm)

def memoire_ko(pid):
    for l in open(f"/proc/{pid}/status"):
        if l.startswith("VmRSS:"): return int(l.split()[1])
    return 0

while not arret:
    enfant = subprocess.Popen(["sleep", "30"])
    while enfant.poll() is None and not arret:
        if memoire_ko(enfant.pid) > 500_000:
            enfant.kill()                       # SIGKILL
        time.sleep(0.5)
    if arret and enfant.poll() is None:
        enfant.terminate(); enfant.wait()
```

## Récapitulatif du cours
| Chapitre | Idée-clé |
|---|---|
| 01 | Le CPU sépare ring 0 (noyau) et ring 3 (applications) |
| 02 | Noyau monolithique modulaire, en C, sans bibliothèque |
| 03 | Démarrage jusqu'à PID 1 |
| 04 | Processus = `task_struct` ; `fork`/`exec`/`wait` |
| 05 | L'ordonnanceur préempte et partage équitablement |
| 06 | Mémoire virtuelle, pages, défauts de page |
| 07 | Appels système : seule porte vers le noyau |
| 08 | Interruptions, exceptions, signaux |
| 09 | VFS : tout est fichier |
| 10 | Pilotes, `/dev`, DMA, `ioctl` |
| 11 | Sockets et pile TCP/IP dans le noyau |
| 12 | Tubes, mémoire partagée, futex |
| 13 | Capabilities, namespaces, cgroups : base des conteneurs |
| 14 | Python -> libc -> syscall -> noyau |
| 15 | Observer : `/proc`, `strace`, `perf`, eBPF |

## À retenir
Le noyau est le **gardien** et le **fournisseur** : il donne à Python de la mémoire, du temps CPU, des fichiers et du réseau, mais **uniquement** par ses appels système et sous son contrôle.

## Exercices
1. Charge le module `bonjour` dans une machine virtuelle et lis son message avec `dmesg`.
2. Réalise le projet final et fournis la sortie de `strace -f -c`.
3. Rédige une page qui explique, de `print("a")` jusqu'au matériel, tout le chemin parcouru.
