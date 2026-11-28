# 00 — Le noyau Linux : vue d'ensemble

Langage principal : **Python** (le point de vue de l'application). Langage d'appui : **C** (le langage du noyau et de la bibliothèque C : on y voit ce qui se passe réellement sous Python).

## L'idée
Un ordinateur a un **matériel** (processeur, mémoire, disques, réseau) que plusieurs programmes veulent utiliser en même temps. Le **noyau** (*kernel*) est le programme privilégié qui :
- **abstrait** le matériel (un fichier, un socket, un processus au lieu de registres et de ports),
- **partage** les ressources entre les programmes (temps processeur, mémoire, disque, réseau),
- **protège** les programmes les uns des autres et protège le système d'eux.

Les applications (Python, navigateur, base de données…) ne touchent jamais le matériel : elles **demandent** au noyau via les **appels système**.

## Les couches
```
 Applications   : votre script Python, bash, nginx…
 Bibliothèques  : CPython, glibc (libc)
 ---------------- frontière : appels système (syscall) ----------------
 Noyau Linux    : processus, mémoire, fichiers, réseau, pilotes
 ---------------- frontière : instructions, registres, interruptions ----
 Matériel       : CPU, RAM, disque, carte réseau, périphériques
```

## Les cinq missions du noyau
1. **Processus** : créer, ordonnancer (donner du temps CPU), terminer.
2. **Mémoire** : donner à chaque processus son espace d'adresses privé (mémoire virtuelle).
3. **Fichiers** : tout est fichier (disques, terminaux, tubes, périphériques).
4. **Périphériques** : pilotes, interruptions, DMA.
5. **Réseau et sécurité** : sockets, pile TCP/IP, droits, isolation.

## Comparatif : ce que voit Python / ce que fait le noyau

| Python écrit… | La libc fait… | Le noyau fait… |
|---|---|---|
| `open("a.txt")` | appelle `openat()` | trouve l'inode, crée un descripteur de fichier |
| `f.read()` | appelle `read()` | copie les octets du cache de pages vers le tampon |
| `print("x")` | appelle `write(1, …)` | envoie les octets au terminal |
| `subprocess.run(...)` | `fork`/`clone` + `execve` | crée un processus, charge un programme |
| `time.sleep(1)` | `clock_nanosleep()` | endort le processus, réveille via un timer |
| `socket.socket()` | appelle `socket()` | crée un objet socket dans la pile réseau |

## Plan des README
01 matériel et modes du processeur · 02 architecture du noyau · 03 démarrage · 04 processus et threads · 05 ordonnanceur · 06 mémoire virtuelle · 07 appels système · 08 interruptions, exceptions et signaux · 09 fichiers et VFS · 10 pilotes et périphériques · 11 réseau · 12 communication et synchronisation · 13 sécurité et isolation · 14 Python et le noyau · 15 observer le noyau · 16 modules noyau et projet final

## Conseil de lecture
Lire dans l'ordre. Les README 01 à 09 forment le socle ; 14 relie tout à Python ; 15 donne les outils pour vérifier chaque affirmation soi-même sur sa machine.
