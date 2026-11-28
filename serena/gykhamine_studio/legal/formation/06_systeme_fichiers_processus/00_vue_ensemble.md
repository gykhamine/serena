# 00 — Fichiers, processus et permissions : vue d'ensemble

Langage principal : **Python**. Langages d'appui : **JavaScript** (avec **Node.js**, qui donne accès au système) et **C** (le langage dans lequel les systèmes sont écrits : on y voit les appels système presque à nu).

## L'idée
Un programme ne vit pas seul : il tourne **dans un système d'exploitation** (Linux, macOS, Windows) qui lui prête des **ressources** et contrôle ce qu'il a le **droit** de faire. Ce cours explique les objets que le système manipule :

- les **fichiers** et les **dossiers** (où et comment les données sont rangées),
- les **extensions** (ce qu'elles disent, et ce qu'elles ne garantissent pas),
- les **permissions** (qui a le droit de lire, écrire, exécuter),
- les **processus** (les programmes en cours d'exécution),
- les **ressources** (processeur, mémoire, disque, descripteurs de fichiers).

## Le schéma à garder en tête

```
   Toi (utilisateur)  ──lance──►  PROGRAMME (fichier sur le disque)
                                        │
                                  devient un
                                        ▼
                                  PROCESSUS  ──demande──►  SYSTÈME D'EXPLOITATION
                               (PID, mémoire,              │  vérifie les PERMISSIONS
                                propriétaire)              │  accorde des RESSOURCES
                                        │                  ▼
                                        └──────────►  FICHIERS, DOSSIERS, réseau, écran…
```

Quand ton code fait `open("notes.txt")`, il envoie en réalité une **demande au système** (un *appel système*). Le système répond oui, ou refuse : le fichier n'existe pas, tu n'as pas la permission, il y a trop de fichiers ouverts…

## Comparatif des trois langages

| Notion | Python | JavaScript (Node) | C |
|---|---|---|---|
| Manipuler un chemin | `pathlib.Path` | module `path` | chaînes `char *` |
| Ouvrir / lire un fichier | `open()` | `fs.readFileSync` | `fopen` / `open` |
| Lister un dossier | `Path.iterdir()` | `fs.readdirSync` | `opendir` / `readdir` |
| Changer les permissions | `os.chmod` | `fs.chmodSync` | `chmod` |
| Numéro du processus | `os.getpid()` | `process.pid` | `getpid()` |
| Lancer un programme | `subprocess.run` | `child_process.spawnSync` | `fork` + `exec` |
| Arguments de la ligne de commande | `sys.argv` | `process.argv` | `argc` / `argv` |
| Variables d'environnement | `os.environ` | `process.env` | `getenv` |
| Code de sortie | `sys.exit(n)` | `process.exit(n)` | `exit(n)` / `return n` |
| Libérer une ressource | `with` | `try/finally`, `close()` | `fclose`, `free` (à la main) |

## Plan des README
01 fichiers et dossiers : l'arborescence et les chemins · 02 lire et écrire des fichiers · 03 manipuler fichiers et dossiers · 04 extensions, types et formats de fichiers · 05 permissions et propriétaires · 06 les processus · 07 les ressources · 08 entrées/sorties, arguments et environnement · 09 concurrence et signaux · 10 sécurité, bonnes pratiques et projet final

## Conseil de lecture
Lire dans l'ordre. Les README 01 à 06 forment le noyau. Tous les exemples Python se testent tels quels (Linux ou macOS ; les différences avec Windows sont signalées). Ce cours prolonge le cours de **POO** : les ressources se libèrent avec des objets *gestionnaires de contexte* (README 07), et les erreurs système sont des **exceptions** (README 10).
