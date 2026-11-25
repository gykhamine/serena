# 07 — Les appels système : la porte d'entrée du noyau

## Définition
Un **appel système** (*system call*, *syscall*) est un service que le noyau offre aux programmes : ouvrir un fichier, lire, créer un processus, allouer de la mémoire… C'est **la seule** voie d'accès contrôlée à l'espace noyau. Linux en propose environ 350.

## Le chemin d'un appel (x86-64)
1. Le programme met le **numéro** de l'appel dans `rax` et les **arguments** dans `rdi, rsi, rdx, r10, r8, r9`.
2. Il exécute l'instruction **`syscall`**.
3. Le CPU passe en ring 0 et saute à l'adresse d'entrée fixée par le noyau.
4. Le noyau **sauvegarde les registres**, regarde `rax`, et appelle la fonction correspondante dans la **table des appels système** (`sys_call_table`).
5. Il **valide** chaque argument (un pointeur reçu pointe-t-il bien dans l'espace utilisateur ?).
6. Il exécute le service, met le résultat dans `rax`, puis `sysret` : retour en ring 3.

Un code **négatif** dans `rax` (de -1 à -4095) signale une **erreur** ; la libc le transforme en `errno` et renvoie -1.

## Quelques appels essentiels
| N° (x86-64) | Nom | Rôle |
|---|---|---|
| 0 | `read` | lire depuis un descripteur |
| 1 | `write` | écrire |
| 2 / 257 | `open` / `openat` | ouvrir un fichier |
| 3 | `close` | fermer |
| 9 | `mmap` | mapper la mémoire |
| 39 | `getpid` | PID courant |
| 57 / 56 | `fork` / `clone` | créer un processus / thread |
| 59 | `execve` | lancer un programme |
| 60 | `exit` | terminer |
| 41 / 42 | `socket` / `connect` | réseau |

## Appeler directement le noyau (en C)
```c
#define _GNU_SOURCE
#include <unistd.h>
#include <sys/syscall.h>
#include <string.h>

int main(void) {
    const char *msg = "bonjour noyau\n";
    syscall(SYS_write, 1, msg, strlen(msg));   // sans passer par printf
    long pid = syscall(SYS_getpid);
    return pid > 0 ? 0 : 1;
}
```
En assembleur pur, c'est `mov rax,1 ; mov rdi,1 ; lea rsi,[msg] ; mov rdx,len ; syscall`.

## Appeler directement le noyau depuis Python
```python
import ctypes, os

libc = ctypes.CDLL(None, use_errno=True)
SYS_getpid = 39                              # numéro x86-64
print(libc.syscall(SYS_getpid), os.getpid())   # même résultat

SYS_write = 1
msg = b"ecrit via syscall brut\n"
libc.syscall(SYS_write, 1, msg, len(msg))
```
(Les numéros diffèrent selon l'architecture : arm64 n'a pas les mêmes.)

## Les erreurs : `errno`
```python
import os, errno
try:
    os.open("/fichier/inexistant", os.O_RDONLY)
except OSError as e:
    print(e.errno == errno.ENOENT, e.strerror)     # 2 : No such file or directory
try:
    os.open("/etc/shadow", os.O_RDONLY)
except PermissionError as e:
    print(e.errno == errno.EACCES)                 # 13 : refusé par le noyau
```
Python **transforme** le code d'erreur du noyau en exceptions (`FileNotFoundError`, `PermissionError`, `BlockingIOError`…).

## Appels rapides : le vDSO
Certains appels très fréquents et sans danger (`gettimeofday`, `clock_gettime`) sont servis **sans entrer dans le noyau** : le noyau expose une petite page de code (**vDSO**) mappée dans chaque processus qui lit l'heure directement. `time.time()` en profite.

## Coût
Un appel coûte quelques centaines de nanosecondes (changement de mode, sauvegarde, vérifications). D'où le principe : **regrouper** les opérations. Écrire 1 octet un million de fois est lent ; écrire un million d'octets d'un coup est rapide (voir *buffering* au README 14).

## À retenir
Syscall = entrée contrôlée, numéro + arguments dans les registres, validation, résultat ou errno. Tout service du noyau passe par là, y compris pour Python.

## Exercices
1. Reproduis `getpid` avec `ctypes` et compare avec `os.getpid()`.
2. Provoque `ENOENT` et `EACCES` et affiche le nom symbolique de l'erreur (`errno.errorcode`).
3. Compare le temps d'écrire 100 000 fois 1 octet avec `os.write` vs un seul `os.write` de 100 000 octets.
