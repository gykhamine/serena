# 10 — Pilotes et périphériques

## Le rôle d'un pilote
Un **pilote** (*driver*) est la partie du noyau qui sait parler à **un** type de matériel et le présente au reste du système via une interface standard. Les applications ne connaissent pas la carte réseau ou le disque précis : elles voient un socket, un fichier.

## Fichiers de périphériques (`/dev`)
Un périphérique est représenté par un **fichier spécial** :
- **mode caractère** (`c`) : flux d'octets (terminal, `/dev/null`, `/dev/urandom`, port série)
- **mode bloc** (`b`) : accès par blocs (disques : `/dev/sda`, `/dev/nvme0n1`)

Chaque fichier porte deux nombres : **majeur** (quel pilote) et **mineur** (quelle instance).

```python
import os, stat
for chemin in ("/dev/null", "/dev/urandom", "/dev/tty"):
    st = os.stat(chemin)
    print(chemin, "caractère" if stat.S_ISCHR(st.st_mode) else "?",
          os.major(st.st_rdev), os.minor(st.st_rdev))

with open("/dev/urandom", "rb") as f:     # le noyau fournit de l'aléa cryptographique
    print(f.read(8).hex())                 # (os.urandom() utilise getrandom())
```

## Comment une lecture atteint le matériel
```
Python  f.read()  ->  read(fd)  ->  VFS  ->  pilote.read()  ->  registres du périphérique
                                                    ^
                                        interruption quand les données sont prêtes
```
1. Le pilote envoie la commande au matériel (écriture dans des registres **MMIO**).
2. Le processus est **endormi** (il ne consomme pas de CPU).
3. Le périphérique termine et lève une **interruption** (README 08).
4. Le pilote copie les données et **réveille** le processus.

## DMA
Le **DMA** (*Direct Memory Access*) permet au périphérique de lire/écrire la RAM **sans mobiliser le CPU** : le pilote lui indique une zone mémoire, le matériel la remplit, puis interrompt. Indispensable pour disques et réseau rapides.

## `ioctl` : la porte de service
`read`/`write` ne suffisent pas pour tout (régler la vitesse d'un port, obtenir la taille d'un terminal…). L'appel **`ioctl(fd, requête, argument)`** envoie des commandes spécifiques au pilote.

```python
import fcntl, termios, struct, sys

# Demander la taille du terminal au pilote de terminal
res = fcntl.ioctl(sys.stdout.fileno(), termios.TIOCGWINSZ, struct.pack("HHHH", 0, 0, 0, 0))
lignes, colonnes, _, _ = struct.unpack("HHHH", res)
print(lignes, "x", colonnes)
```

## Modèle de périphériques et udev
Le noyau découvre le matériel (PCI, USB…) et crée un objet dans `/sys`. Le démon **udev** (en espace utilisateur) réagit aux événements du noyau, crée les fichiers dans `/dev` et applique des règles (noms, droits). Ainsi, brancher une clé USB déclenche : détection -> pilote chargé -> `/dev/sdb` créé -> règles udev.

```python
import os
print(sorted(os.listdir("/sys/class"))[:10])         # familles : net, block, input, tty…
print(os.listdir("/sys/class/net"))                  # vos interfaces réseau
```

## Pilote minimal en C (esquisse)
```c
// Un pilote caractère : « bonjour » à chaque lecture de /dev/salut
static ssize_t salut_read(struct file *f, char __user *buf, size_t n, loff_t *off)
{
    const char msg[] = "bonjour\n";
    return simple_read_from_buffer(buf, n, off, msg, sizeof msg - 1);
}
static const struct file_operations salut_fops = { .owner = THIS_MODULE, .read = salut_read };
```
`__user` signale un pointeur de l'espace utilisateur : le noyau ne doit **jamais** le déréférencer directement mais copier avec `copy_to_user` / `copy_from_user`, qui vérifient la validité.

## Python et le matériel
Python n'accède jamais au matériel : il ouvre des fichiers de `/dev`, `/sys` ou des sockets. Les bibliothèques (`pyserial`, `evdev`, `smbus`) ne font qu'**ouvrir** un fichier de périphérique et envoyer des `ioctl`.

## À retenir
Pilote = traducteur noyau <-> matériel. L'application voit un fichier ; le noyau gère registres, interruptions et DMA.

## Exercices
1. Liste les interfaces dans `/sys/class/net` et lis leur adresse MAC (`address`).
2. Lis 16 octets de `/dev/urandom` puis compare avec `os.urandom(16)`.
3. Récupère la taille du terminal avec `ioctl`, puis avec `shutil.get_terminal_size()`.
