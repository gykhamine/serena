# 06 — La mémoire virtuelle

## Pourquoi « virtuelle » ?
Chaque processus croit disposer de **toute** la mémoire, à partir de l'adresse 0. En réalité, les adresses qu'il manipule sont **virtuelles** ; la **MMU** (README 01) les traduit en adresses **physiques** grâce à des tables gérées par le noyau.

Avantages :
- **isolation** : un processus ne peut pas atteindre la mémoire d'un autre ;
- **simplicité** : chaque programme a la même vue ;
- **souplesse** : on peut mapper des fichiers, partager des pages, déplacer sur disque.

## Pages et tables de pages
La mémoire est découpée en **pages** (4 Ko en général). Le noyau tient, pour chaque processus, une **table de pages** (4 ou 5 niveaux en x86-64) : page virtuelle -> cadre physique + droits (lecture, écriture, exécution, utilisateur). Le **TLB** est un cache matériel de ces traductions.

```
adresse virtuelle -> [table de pages du processus] -> adresse physique
                                 |
                  absent / interdit ? -> exception « défaut de page »
```

## Le défaut de page (*page fault*)
Quand une page n'est pas présente ou l'accès est interdit, le CPU lève une exception et le noyau décide :
- **page jamais touchée** (allocation paresseuse) : il en alloue une, mise à zéro, et l'accès reprend ;
- **page sur disque** (swap ou fichier mappé) : il la charge ;
- **copy-on-write** : il copie la page avant d'autoriser l'écriture ;
- **accès illégal** : il envoie `SIGSEGV` (la fameuse « erreur de segmentation »).

Rien de tout cela n'est visible de l'application, sauf un retard.

## La carte mémoire d'un processus
```python
import os
with open(f"/proc/{os.getpid()}/maps") as f:
    for ligne in list(f)[:12]:
        print(ligne.rstrip())
```
On y voit : le code (`python3`), les bibliothèques (`libc.so`), le **tas** (`[heap]`), la **pile** (`[stack]`), des zones anonymes. Chaque ligne a des droits `r-xp`, `rw-p`…

## Appels système de gestion mémoire
| Appel | Rôle | Qui l'utilise |
|---|---|---|
| `brk` / `sbrk` | agrandir le tas | `malloc` (petites allocations) |
| `mmap` | mapper de la mémoire anonyme ou un fichier | `malloc` (grosses allocations), bibliothèques, Python |
| `munmap` | libérer | `free` |
| `mprotect` | changer les droits | chargeur dynamique, JIT |
| `madvise` | donner des conseils | allocateurs avancés |

```python
import mmap, os

with open("donnees.bin", "wb") as f:
    f.write(b"A" * 4096)

with open("donnees.bin", "r+b") as f:
    m = mmap.mmap(f.fileno(), 0)          # appel système mmap : le fichier devient de la mémoire
    m[0:5] = b"HELLO"                     # écrire dans la mémoire = écrire dans le fichier
    m.flush()                             # msync
    m.close()
print(open("donnees.bin", "rb").read(8))
```

## malloc ne demande pas toujours au noyau
La bibliothèque C garde des réserves ; elle n'appelle `brk` ou `mmap` que lorsqu'il faut en demander plus. Python, lui, a son propre allocateur (`pymalloc`) au-dessus de `malloc`.

```c
#include <stdlib.h>
#include <stdio.h>
int main(void) {
    char *p = malloc(100 * 1024 * 1024);   // 100 Mo : réservation virtuelle seulement
    printf("alloué, mais pas encore consommé\n");
    p[0] = 1;                              // une seule page devient réelle (défaut de page)
    free(p);
}
```
**Sur-engagement** (*overcommit*) : Linux accepte souvent de promettre plus de mémoire qu'il n'en a, en comptant que tout ne sera pas utilisé.

## Manque de mémoire
1. Le noyau récupère d'abord le **cache de pages** (fichiers lus).
2. Il écrit des pages peu utilisées dans le **swap**.
3. En dernier recours, l'**OOM killer** choisit un processus (score `oom_score`) et le tue.

```python
import resource
print(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss, "Ko au pic")
print(open("/proc/meminfo").read().splitlines()[:3])
```

## À retenir
Adresse virtuelle -> MMU -> adresse physique. Le noyau alloue **à la demande** (défauts de page), protège par pages et récupère en cas de pénurie. Python voit tout cela via `mmap`, `/proc` et `resource`.

## Exercices
1. Affiche `[heap]` et `[stack]` dans `/proc/self/maps` avant et après avoir créé une grosse liste.
2. Mappe un fichier de 1 Mo avec `mmap` et modifie un octet au milieu.
3. Explique pourquoi `malloc(100 Mo)` réussit instantanément alors que la RAM libre est plus petite.
