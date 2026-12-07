# 02 — Architecture du noyau Linux

## Noyau monolithique modulaire
Linux est un noyau **monolithique** : tous les services (ordonnanceur, mémoire, fichiers, réseau, pilotes) s'exécutent dans **un seul espace d'adresses privilégié**. Avantage : rapidité (appel de fonction direct, pas de messages). Inconvénient : un bug de pilote peut faire tomber tout le système.

Il est aussi **modulaire** : du code (pilotes, systèmes de fichiers) peut être chargé et déchargé à chaud sous forme de **modules** `.ko` (README 16).

| Famille | Idée | Exemples |
|---|---|---|
| Monolithique | tout dans le noyau | Linux, BSD |
| Micronoyau | le minimum dans le noyau, le reste en processus | Minix, seL4 |
| Hybride | compromis | Windows NT, macOS (XNU) |

## Espace noyau / espace utilisateur
- **Espace utilisateur** (*user space*) : adresses basses ; mémoire de chaque processus, privée.
- **Espace noyau** (*kernel space*) : adresses hautes, identiques pour tous les processus, **inaccessibles** depuis le ring 3.

Quand un processus fait un appel système, il reste le même processus : seul le mode CPU change, et le noyau s'exécute « dans le contexte » de ce processus.

## Les grands sous-systèmes (arborescence des sources)
```
kernel/   ordonnanceur, signaux, temps, fork          mm/      mémoire
fs/       VFS et systèmes de fichiers (ext4, xfs…)    net/     pile réseau
drivers/  pilotes (≈ 60 % du code)                    arch/    code par architecture (x86, arm64)
ipc/      files de messages, sémaphores, mémoire partagée
security/ LSM : SELinux, AppArmor                     init/    démarrage (start_kernel)
```
Le noyau compte des dizaines de millions de lignes de code, écrites en **C** (et de plus en plus de **Rust** pour certains pilotes).

## Ce que n'est PAS le noyau
Le noyau ne comprend ni le shell, ni `ls`, ni Python, ni l'environnement graphique. Ils sont des **programmes** ordinaires. Un « système Linux » = noyau + bibliothèque C (glibc) + outils (coreutils, systemd) + applications.

## Version et configuration
```python
import platform, os
print(platform.release())            # ex. 6.8.0-xx : version du noyau
print(os.uname())                    # sysname, release, version, machine
```
Le noyau est compilé selon un fichier `.config` (options `y` intégré, `m` module, `n` absent). Visible souvent dans `/boot/config-$(uname -r)` ou `/proc/config.gz`.

## Un style de code propre au noyau
Le noyau n'a pas de bibliothèque standard : pas de `printf` (on utilise `printk`), pas de `malloc` (on utilise `kmalloc`), pas de nombres flottants. Il simule même la **programmation orientée objet** en C : des structures de **pointeurs de fonctions** (voir README 09 : `struct file_operations`), comme la vtable vue dans le cours de POO.

```c
// Extrait simplifié : un « objet » pilote avec ses « méthodes »
struct file_operations {
    ssize_t (*read)  (struct file *, char __user *, size_t, loff_t *);
    ssize_t (*write) (struct file *, const char __user *, size_t, loff_t *);
    int     (*open)  (struct inode *, struct file *);
    int     (*release)(struct inode *, struct file *);
};
```

## À retenir
Un seul programme privilégié, découpé en sous-systèmes, extensible par modules, écrit en C, qui ne s'appuie sur aucune bibliothèque extérieure.

## Exercices
1. Affiche `os.uname()` et identifie la version du noyau.
2. Liste les modules chargés (`/proc/modules`) depuis Python.
3. Explique pourquoi un pilote défectueux est plus grave dans un noyau monolithique que dans un micronoyau.
