# 03 — Le démarrage : du bouton d'alimentation à Python

## La chaîne de démarrage
```
Firmware (UEFI/BIOS) -> chargeur d'amorçage (GRUB) -> noyau (vmlinuz) + initramfs
        -> start_kernel() -> processus n°1 (systemd) -> services -> shell / Python
```

1. **Firmware** : initialise le matériel de base, cherche un périphérique d'amorçage.
2. **Chargeur d'amorçage** (GRUB, systemd-boot) : charge en mémoire l'image du noyau et l'**initramfs**, transmet la **ligne de commande** du noyau (`/proc/cmdline`).
3. **Décompression et initialisation** : le noyau configure le CPU (mode protégé/long), la MMU et ses tables de pages, détecte la mémoire.
4. **`start_kernel()`** (fichier `init/main.c`) : initialise ordonnanceur, mémoire, interruptions, timers, sous-systèmes, puis les pilotes.
5. **initramfs** : petit système de fichiers en RAM contenant les pilotes nécessaires pour trouver le vrai disque racine (chiffrement, LVM, RAID).
6. **Montage de la racine** puis lancement du premier programme utilisateur : **PID 1**.

## Le processus n°1
Le noyau lance `/sbin/init` (aujourd'hui le plus souvent **systemd**). C'est le seul processus que le noyau crée « à la main » : tous les autres descendent de lui par `fork` (README 04). Si PID 1 meurt, le noyau panique. Il adopte aussi les processus orphelins.

```python
import os
print(os.getpid(), os.getppid())             # votre PID et celui du parent
with open("/proc/1/comm") as f: print(f.read().strip())   # nom du PID 1 (systemd)
with open("/proc/cmdline") as f: print(f.read())          # paramètres reçus du chargeur
```

## Paramètres du noyau
La ligne de commande contient par exemple `root=/dev/nvme0n1p2 ro quiet`. Elle change le comportement du noyau sans le recompiler. Les journaux de démarrage se lisent avec `dmesg` (le noyau écrit dans un **tampon circulaire** de messages via `printk`).

## Le noyau décrit son propre démarrage
```c
// Esquisse (non compilable seule) du style de init/main.c
asmlinkage __visible void __init start_kernel(void)
{
    setup_arch(&command_line);   /* spécifique au processeur */
    mm_init();                   /* mémoire */
    sched_init();                /* ordonnanceur */
    init_IRQ();                  /* interruptions */
    rest_init();                 /* crée le thread init (PID 1) et kthreadd (PID 2) */
}
```
`kthreadd` (PID 2) est le parent de tous les **threads noyau** (`[kworker]`, `[ksoftirqd]`…) : des tâches qui n'ont **pas** d'espace utilisateur.

## Arrêt et redémarrage
`reboot()` est un appel système réservé au super-utilisateur (capability `CAP_SYS_BOOT`, README 13). En pratique, on passe par `systemctl reboot` qui prévient d'abord les services.

## À retenir
Le noyau ne « lance » Python : il lance **un** programme (PID 1) et tout le reste en descend. Les paramètres de démarrage et `dmesg` sont les premiers outils de diagnostic.

## Exercices
1. Affiche le nom de PID 1 et la ligne de commande du noyau.
2. Remonte la généalogie de ton script (`/proc/<pid>/stat`, champ PPID) jusqu'à PID 1.
3. Lance `dmesg | head` et repère la détection du CPU et de la mémoire.
