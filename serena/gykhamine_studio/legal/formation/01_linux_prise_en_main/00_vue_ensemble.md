# 00 — Vue d'ensemble : les fondamentaux de Linux

Référence : **Bash** (le shell). Équivalents donnés en **Python**, **JavaScript** (Node.js) et **C++** (appels système POSIX).

Ce cours suppose un environnement Linux déjà prêt, de la famille des distributions qui utilisent **DNF**. Il ne traite ni l'installation, ni la gestion des dépendances : uniquement les **fondamentaux** utiles au programmeur, avec un accent sur la **sécurité** et la **gestion des processus**.

## Les idées à retenir
1. **Tout est fichier** : documents, périphériques (`/dev`), informations du noyau (`/proc`), même les connexions réseau.
2. **Tout programme est un processus** : il a un numéro (PID), un propriétaire, des droits.
3. **Le noyau (kernel)** gère matériel, mémoire, processus ; les programmes lui demandent des services par des **appels système** (`open`, `read`, `fork`, `kill`…).
4. **Le shell** est l'interface texte : il lance des programmes et les relie entre eux par des tubes.
5. **Les droits** décident qui peut lire, écrire, exécuter : c'est le socle de la sécurité.

## Tableau comparatif

| Besoin | Bash | Python | JavaScript (Node) | C++ |
|---|---|---|---|---|
| Lire un fichier | `cat f` | `open(f).read()` | `fs.readFileSync(f)` | `ifstream` |
| Lister un dossier | `ls` | `os.listdir()` | `fs.readdirSync()` | `std::filesystem` |
| Lancer un programme | `prog arg` | `subprocess.run` | `child_process.spawn` | `fork` + `exec` |
| Variable d'environnement | `$HOME` | `os.environ` | `process.env` | `getenv` |
| Envoyer un signal | `kill -TERM pid` | `os.kill` | `process.kill` | `kill()` |
| Droits d'un fichier | `chmod` | `os.chmod` | `fs.chmodSync` | `chmod()` |

## Plan des README
01 arborescence · 02 fichiers et dossiers · 03 traitement de texte · 04 redirections et tubes · 05 permissions · 06 utilisateurs et groupes · 07 processus · 08 signaux et contrôle · 09 créer des processus · 10 services et systemd · 11 scripts shell · 12 ressources et tâches planifiées · 13 sécurité du système · 14 sécurité des scripts et du code

## Premiers réflexes
```bash
whoami            # qui suis-je ?
pwd               # où suis-je ?
uname -r          # version du noyau
man ls            # manuel d'une commande (q pour quitter)
ls --help         # aide courte
history | tail    # dernières commandes
```
```python
import os, platform, getpass
print(getpass.getuser(), os.getcwd())
print(platform.release())
```

## Règle d'or
Lis une commande **avant** de la lancer, surtout avec `sudo` ou `rm`. Une faute de frappe peut supprimer ou exposer des données irrécupérables.
