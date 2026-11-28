# 07 — Les ressources

## Qu'est-ce qu'une ressource ?
Une **ressource** est ce dont un programme a besoin pour fonctionner et qui existe en quantité **limitée** : le système doit la partager entre tous les processus.

| Ressource | Ce que c'est | Limite typique |
|---|---|---|
| **Processeur (CPU)** | temps de calcul | nombre de cœurs ; l'ordonnanceur répartit le temps |
| **Mémoire (RAM)** | stockage rapide des données du programme | quantité de RAM ; mémoire virtuelle au-delà |
| **Disque** | stockage durable | espace libre, vitesse |
| **Descripteurs de fichiers** | « poignées » vers fichiers, sockets, tuyaux ouverts | souvent 1024 par processus |
| **Réseau** | connexions, ports, bande passante | ports disponibles, débit |
| **Processus / threads** | nombre d'exécutions simultanées | limite par utilisateur |

Le système **alloue** ces ressources, **surveille** qui les utilise et peut **refuser** quand il n'y en a plus.

## Le cycle de vie d'une ressource
```
   ACQUÉRIR  ──►  UTILISER  ──►  LIBÉRER
 (open, malloc,                (close, free,
  connect)                      disconnect)
```
La règle d'or : **tout ce qui est acquis doit être libéré**. Une ressource non libérée est une **fuite** (*leak*) : le programme grossit ou s'étouffe peu à peu, jusqu'à l'erreur.

## Les descripteurs de fichiers
Quand tu ouvres un fichier, le système renvoie un petit entier : le **descripteur**. Trois existent déjà pour chaque processus :

| Numéro | Nom | Rôle |
|---|---|---|
| 0 | `stdin` | entrée standard (clavier) |
| 1 | `stdout` | sortie standard (écran) |
| 2 | `stderr` | sortie d'erreurs |

```python
with open("notes.txt", "w") as f:
    print(f.fileno())      # un nombre ≥ 3 : le descripteur
```
Un processus a un nombre **limité** de descripteurs. En ouvrir sans cesse sans fermer provoque `OSError: [Errno 24] Too many open files`.

```python
# ❌ Fuite : on ouvre 5000 fichiers et on ne ferme jamais
# fichiers = [open("notes.txt") for _ in range(5000)]   # → Too many open files

# ✅ On ouvre, on utilise, on ferme (with le fait pour nous)
for _ in range(5000):
    with open("notes.txt") as f:
        f.read()
```

## Python : libérer proprement avec `with`
`with` s'appuie sur les méthodes spéciales `__enter__` et `__exit__` (voir le cours de POO). Tu peux fabriquer tes propres gestionnaires :
```python
import time
from contextlib import contextmanager

@contextmanager
def chronometre(nom):
    debut = time.perf_counter()
    try:
        yield                                  # ← le bloc with s'exécute ici
    finally:
        duree = time.perf_counter() - debut
        print(f"{nom} : {duree:.3f} s")        # exécuté même en cas d'erreur

with chronometre("calcul"):
    somme = sum(i * i for i in range(1_000_000))
```
Le bloc `finally` garantit la libération même si une exception survient.

## Mémoire : ne pas tout charger
Lire un gros fichier d'un coup consomme autant de RAM que sa taille.
```python
# ❌ Charge tout en mémoire
contenu = open("enorme.log").read()

# ✅ Ligne par ligne : mémoire à peu près constante
nb_erreurs = 0
with open("enorme.log", encoding="utf-8") as f:
    for ligne in f:
        if "ERREUR" in ligne:
            nb_erreurs += 1
```
En Node.js, on utilise des **flux** (`fs.createReadStream`) pour la même raison. En C, on lit par morceaux avec `fgets`/`fread`.

## Mesurer et connaître ses ressources
```python
import os
import shutil
import time
import tracemalloc

print("Cœurs CPU :", os.cpu_count())

total, utilise, libre = shutil.disk_usage("/")
print(f"Disque libre : {libre / 1e9:.1f} Go sur {total / 1e9:.1f} Go")

# Temps
t0 = time.perf_counter()               # temps réel (horloge murale)
c0 = time.process_time()               # temps CPU consommé par ce processus
sum(range(5_000_000))
print("Réel :", time.perf_counter() - t0)
print("CPU  :", time.process_time() - c0)

# Mémoire allouée par Python
tracemalloc.start()
donnees = [i for i in range(1_000_000)]
courant, pic = tracemalloc.get_traced_memory()
print(f"Mémoire : {courant / 1e6:.1f} Mo (pic {pic / 1e6:.1f} Mo)")
```
Différence utile : le temps **réel** inclut les attentes (disque, réseau) ; le temps **CPU** compte seulement le calcul.

### Les limites imposées (POSIX)
```python
import resource

souple, dure = resource.getrlimit(resource.RLIMIT_NOFILE)
print("Descripteurs max :", souple, "(limite dure :", dure, ")")
```
En terminal : `ulimit -n` (descripteurs), `ulimit -a` (toutes les limites). Pour surveiller les autres processus, la bibliothèque tierce `psutil` est la référence.

## Les ressources en C : tout est manuel
```c
#include <stdio.h>
#include <stdlib.h>

int main(void) {
    int *tableau = malloc(1000 * sizeof *tableau);   // ACQUÉRIR de la mémoire
    if (tableau == NULL) { fputs("mémoire insuffisante\n", stderr); return 1; }

    FILE *f = fopen("notes.txt", "r");               // ACQUÉRIR un descripteur
    if (f == NULL) { perror("fopen"); free(tableau); return 1; }  // libérer ce qu'on a déjà

    /* … utiliser … */

    fclose(f);                                       // LIBÉRER
    free(tableau);                                   // LIBÉRER
    return 0;
}
```
Un `malloc` sans `free` = **fuite mémoire** ; un `free` en trop ou un accès après `free` = comportement indéfini. L'outil `valgrind ./programme` repère ces fautes.

## Et en JavaScript ?
La mémoire est gérée par le **ramasse-miettes** (*garbage collector*), mais les ressources externes (fichiers, sockets) restent à fermer :
```js
const fs = require("node:fs");
const fd = fs.openSync("notes.txt", "r");
try {
  const buf = Buffer.alloc(100);
  fs.readSync(fd, buf, 0, 100, 0);
} finally {
  fs.closeSync(fd);        // toujours libérer
}
```

## À retenir
Les ressources sont limitées et partagées. Acquérir → utiliser → **libérer**. En Python : `with` (et `finally`). Ne charge pas un énorme fichier en mémoire quand un parcours ligne par ligne suffit. Le ramasse-miettes (Python, JS) libère la mémoire, pas les fichiers ouverts. En C, tu libères tout toi-même.

## Exercices
1. Écris un gestionnaire de contexte `dossier_temporaire` qui crée un dossier, y place le processus, puis revient et le supprime.
2. Compte les lignes d'un gros fichier sans jamais le charger en entier.
3. Mesure la différence entre `perf_counter` et `process_time` pour un programme qui fait `time.sleep(2)`.
4. Affiche l'espace disque libre en Go et prévient si moins de 10 % est libre.
