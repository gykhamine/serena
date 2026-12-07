# 01 — L'environnement matériel et les modes du processeur

## Les acteurs matériels
- **CPU** : exécute des instructions. Possède des **registres** (rax, rsp, rip… en x86-64), plusieurs **cœurs**, des caches L1/L2/L3.
- **RAM** : mémoire volatile, accessible par adresses physiques.
- **MMU** (*Memory Management Unit*) : traduit adresses **virtuelles** en adresses **physiques** (README 06).
- **Contrôleur d'interruptions** (APIC) : prévient le CPU qu'un événement matériel arrive.
- **Timer** : génère un « tic » régulier, base de l'ordonnancement.
- **Périphériques** : disque (NVMe, SATA), réseau, GPU, USB, accessibles par registres mappés en mémoire (MMIO) ou ports d'E/S.

## Le mécanisme fondamental : les niveaux de privilège
Le processeur sait fonctionner en plusieurs **modes** (anneaux / *rings* en x86) :

| Mode | x86 | Qui s'y exécute | Droits |
|---|---|---|---|
| Superviseur (noyau) | ring 0 | le noyau Linux | toutes les instructions, toute la mémoire, le matériel |
| Utilisateur | ring 3 | Python, applications | instructions ordinaires, sa propre mémoire seulement |

(ARM : EL1 noyau / EL0 utilisateur.) Linux n'utilise que ces deux niveaux.

Sans cette séparation matérielle, aucun système ne pourrait protéger un programme d'un autre. Une application qui tente une instruction privilégiée (`hlt`, écrire dans un registre de contrôle, accéder à un port d'E/S) provoque une **exception** : le noyau reprend la main et, le plus souvent, tue le processus (`SIGSEGV`, `SIGILL`).

## Passer d'un mode à l'autre
On ne peut **pas** « choisir » d'aller en ring 0. Le matériel ne l'autorise que par des portes contrôlées par le noyau :
1. un **appel système** (instruction `syscall`) : demande volontaire (README 07) ;
2. une **interruption** matérielle (disque prêt, tic du timer, paquet reçu) (README 08) ;
3. une **exception** (division par zéro, défaut de page) (README 08).

À chaque fois : le CPU sauvegarde l'état, passe en ring 0 et saute à une adresse **choisie par le noyau** (table `IDT` pour interruptions et exceptions, registre `MSR_LSTAR` pour `syscall`). À la fin, une instruction (`sysret`, `iret`) revient en ring 3.

## Voir le matériel depuis Python
```python
import os, platform
print(platform.machine(), os.cpu_count())          # architecture, nombre de CPU logiques

with open("/proc/cpuinfo") as f:                   # le noyau décrit le CPU
    for ligne in f:
        if ligne.startswith(("model name", "flags")):
            print(ligne.strip()[:100]); 
with open("/proc/meminfo") as f:
    print(f.readline().strip())                    # MemTotal
```
Ces fichiers n'existent pas sur disque : le noyau les **fabrique** à la lecture (README 09).

## Illustration en C : une instruction interdite
```c
// Compiler : gcc t.c -o t && ./t   -> "Segmentation fault" / "Illegal instruction"
int main(void) {
    __asm__ volatile ("hlt");   // arrêter le CPU : réservé au ring 0
    return 0;
}
```
Le CPU lève une exception, le noyau envoie `SIGSEGV` au processus : le noyau a **gardé le contrôle** de la machine.

## Plusieurs cœurs, plusieurs problèmes
Chaque cœur exécute du code noyau ou utilisateur indépendamment. Le noyau doit donc **synchroniser** ses propres structures (verrous, README 12) et répartir les tâches (README 05). `lscpu` et `/sys/devices/system/cpu/` décrivent la topologie.

## À retenir
Le noyau n'est pas plus « intelligent » que les applications : il est **plus privilégié**, par décision du matériel. Toute la protection repose sur le mode du CPU et la MMU.

## Exercices
1. Affiche le nom du modèle de ton CPU et la mémoire totale depuis Python.
2. Compile le programme `hlt` et observe le signal reçu (`echo $?` vaut 139 pour SIGSEGV).
3. Lis `/proc/interrupts` et identifie les lignes du timer et du disque.
