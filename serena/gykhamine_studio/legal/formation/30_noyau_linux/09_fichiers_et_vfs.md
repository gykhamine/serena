# 09 — Les fichiers et le VFS

## « Tout est fichier »
Pour Linux, un fichier est **tout ce qu'on peut ouvrir, lire, écrire, fermer** : un document, un disque, un terminal, un tube, un socket, un périphérique, même des informations du noyau. Une seule interface pour tout, donc un seul jeu d'appels système.

## Le VFS (*Virtual File System*)
Le **VFS** est la couche du noyau qui présente **une interface unique** au-dessus de systèmes de fichiers très différents (ext4, xfs, btrfs, NFS, tmpfs, /proc…). C'est la POO en C : chaque système de fichiers fournit sa table de « méthodes » (`file_operations`, `inode_operations`).

```
read(fd, buf, n)  ->  VFS  ->  ext4 : lit des blocs sur le disque
                         \->  procfs : fabrique du texte
                         \->  pilote de terminal : lit le clavier
```

## Les objets du VFS
| Objet | Rôle |
|---|---|
| **inode** | identité d'un fichier : taille, propriétaire, droits, emplacement des données (pas son nom) |
| **dentry** | entrée de répertoire : lie un **nom** à un inode (cache de résolution des chemins) |
| **file** | un fichier **ouvert** : position courante, mode d'ouverture |
| **superblock** | description d'un système de fichiers monté |

Le **nom** est dans le répertoire, pas dans l'inode : c'est pourquoi on peut avoir plusieurs noms (liens durs) pour un même fichier.

## Descripteurs de fichiers
`open()` renvoie un entier : le **descripteur de fichier** (*file descriptor*, fd), indice dans la table du processus qui pointe vers un objet `file` du noyau. Par convention : **0** entrée standard, **1** sortie standard, **2** erreur standard.

```python
import os

fd = os.open("test.txt", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)   # openat()
os.write(fd, b"bonjour\n")                                                # write()
os.close(fd)                                                              # close()

fd = os.open("test.txt", os.O_RDONLY)
print(os.read(fd, 100))                                                   # read()
print(os.fstat(fd).st_size, os.fstat(fd).st_ino)                          # taille, n° d'inode
os.close(fd)
print(os.listdir(f"/proc/{os.getpid()}/fd"))                              # nos fd ouverts
```
`open()` de Python (objet fichier) enveloppe ce fd avec un **tampon** et du décodage de texte.

## Le cache de pages
Le noyau garde en RAM les blocs récemment lus ou écrits (**page cache**). Un `read` sur un fichier déjà en cache ne touche pas le disque ; un `write` copie dans le cache et revient vite : les données partent plus tard (**écriture différée**). Pour forcer l'écriture : `os.fsync(fd)`.

```python
import os
fd = os.open("important.dat", os.O_WRONLY | os.O_CREAT)
os.write(fd, b"donnees critiques")
os.fsync(fd)            # attend que le disque ait vraiment reçu les données
os.close(fd)
```

## Entrées-sorties multiples : lecture bloquante ou non
Par défaut `read` **endort** le processus tant qu'il n'y a rien à lire. On peut demander le mode **non bloquant** (`O_NONBLOCK`) ou attendre plusieurs fd à la fois avec `select`/`poll`/`epoll` (README 11).

## Les systèmes de fichiers virtuels
Le noyau « fabrique » à la lecture :
- **`/proc`** : processus et état du noyau (`/proc/<pid>/`, `/proc/meminfo`, `/proc/cpuinfo`)
- **`/sys`** : arbre des périphériques et paramètres
- **`/dev`** : fichiers de périphériques (README 10)
- **tmpfs** (`/tmp`, `/dev/shm`) : fichiers en mémoire

```python
print(open("/proc/sys/kernel/hostname").read())        # lire un réglage du noyau
print(open("/proc/sys/vm/swappiness").read())          # en écrire un (root) le modifie
```

## Montage
`mount` branche un système de fichiers sur un dossier. `/proc/mounts` liste tout ce qui est monté ; `os.statvfs("/")` donne l'espace libre.

## En C
```c
#include <fcntl.h>
#include <unistd.h>
int main(void) {
    int fd = open("test.txt", O_RDONLY);
    char buf[64];
    ssize_t n = read(fd, buf, sizeof buf);
    write(1, buf, n);
    close(fd);
}
```

## À retenir
Descripteur -> objet `file` -> `dentry` -> `inode` -> système de fichiers concret. Le VFS unifie, le cache accélère, `/proc` et `/sys` exposent le noyau lui-même.

## Exercices
1. Écris un fichier avec `os.open/os.write`, puis affiche son inode et sa taille.
2. Crée un lien dur et vérifie que les deux noms ont le même inode (`os.link`).
3. Lis `/proc/self/fd` avant et après avoir ouvert trois fichiers.
