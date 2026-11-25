# 08 — Entrées/sorties, arguments et environnement

Un processus communique avec l'extérieur par quatre canaux : ses **flux standard**, ses **arguments**, son **environnement** et son **code de sortie**.

## Les trois flux standard
| Flux | Descripteur | Par défaut | Usage |
|---|---|---|---|
| `stdin` | 0 | clavier | données en entrée |
| `stdout` | 1 | écran | résultats normaux |
| `stderr` | 2 | écran | messages d'erreur et de diagnostic |

Séparer `stdout` et `stderr` permet de **rediriger** les résultats sans perdre les erreurs.

```python
import sys

print("Résultat normal")                       # stdout
print("Attention : fichier ignoré", file=sys.stderr)   # stderr

nom = input("Ton nom ? ")                      # lit stdin
for ligne in sys.stdin:                        # ou : lire tout ce qui arrive en entrée
    print(ligne.upper(), end="")
```

## Redirections et tubes (shell)
| Syntaxe | Effet |
|---|---|
| `prog > sortie.txt` | stdout vers un fichier (écrase) |
| `prog >> sortie.txt` | stdout ajouté à la fin du fichier |
| `prog < entree.txt` | stdin lu depuis un fichier |
| `prog 2> erreurs.txt` | stderr vers un fichier |
| `prog > tout.txt 2>&1` | stdout et stderr ensemble |
| `prog1 \| prog2` | **tube** (*pipe*) : la sortie de `prog1` devient l'entrée de `prog2` |

Exemple : `ls -l | grep ".py" | wc -l` compte les fichiers `.py`. Chaque programme est un **processus** distinct, reliés par des tubes. Ton script Python s'insère dans cette chaîne s'il lit `stdin` et écrit sur `stdout`.

## Les arguments de la ligne de commande
Quand on tape `python3 copie.py source.txt dest.txt`, le processus reçoit une liste d'arguments.

```python
import sys

print(sys.argv)      # ['copie.py', 'source.txt', 'dest.txt']  (le [0] est le nom du script)
```
Pour un vrai programme, utilise `argparse` : il gère l'aide, les options et les erreurs.
```python
import argparse

parser = argparse.ArgumentParser(description="Copie un fichier")
parser.add_argument("source", help="fichier à copier")
parser.add_argument("destination", help="fichier à créer")
parser.add_argument("-v", "--verbeux", action="store_true", help="affiche le détail")
args = parser.parse_args()

if args.verbeux:
    print(f"{args.source} → {args.destination}")
```
`python3 copie.py --help` affiche l'aide générée automatiquement.

## Le code de sortie
Un processus se termine en renvoyant un nombre à son parent : `0` = **succès**, tout autre nombre = **échec** (chaque valeur peut avoir sa signification).
```python
import sys
from pathlib import Path

if not Path("config.ini").exists():
    print("config.ini introuvable", file=sys.stderr)
    sys.exit(2)             # code 2 : « erreur de configuration »
sys.exit(0)
```
En terminal, `echo $?` affiche le code du dernier programme (`echo %ERRORLEVEL%` sous Windows). Les scripts et les outils d'automatisation s'appuient sur ce code pour savoir si tout s'est bien passé.

## Les variables d'environnement
Ce sont des paires `NOM=valeur` **héritées** de processus parent en processus enfant. Elles servent à configurer sans modifier le code.

| Variable | Sens |
|---|---|
| `HOME` (ou `USERPROFILE` sous Windows) | dossier personnel |
| `PATH` | liste des dossiers où le système cherche les programmes |
| `USER` | nom de l'utilisateur |
| `LANG` | langue et encodage |
| `TMPDIR` / `TEMP` | dossier temporaire |

```python
import os

print(os.environ.get("HOME"))                      # None si absente
port = int(os.environ.get("PORT", "8080"))         # valeur par défaut
os.environ["MODE"] = "test"                        # visible par les ENFANTS lancés ensuite
```
Une modification n'est vue que par ce processus et ses enfants ; **jamais** par son parent.

**Secrets** : mots de passe et clés d'API se passent souvent par variables d'environnement (ou par un fichier `.env` en droits `600`), **jamais** écrits dans le code source qu'on partage.

### `PATH` : comment le système trouve `python3`
Quand tu tapes `python3`, le système parcourt chaque dossier de `PATH` dans l'ordre. Python peut le refaire :
```python
import shutil
print(shutil.which("python3"))     # ex. /usr/bin/python3, ou None si introuvable
```

## JavaScript (Node.js)
```js
console.log(process.argv);            // ['…/node', '…/script.js', 'arg1', …]
const args = process.argv.slice(2);   // seulement les arguments utiles

console.log(process.env.HOME);
console.error("message d'erreur");    // écrit sur stderr
process.stdout.write("sans retour à la ligne");

process.exit(args.length === 0 ? 1 : 0);
```

## C
```c
#include <stdio.h>
#include <stdlib.h>

int main(int argc, char *argv[]) {          // argc = nombre d'arguments, argv = les arguments
    if (argc < 2) {
        fprintf(stderr, "Usage : %s fichier\n", argv[0]);
        return 1;                           // code de sortie : échec
    }
    printf("Fichier demandé : %s\n", argv[1]);

    const char *home = getenv("HOME");      // NULL si absente
    if (home) printf("HOME = %s\n", home);
    return 0;                               // succès
}
```
Le `return` de `main` **est** le code de sortie du processus.

## À retenir
`stdout` pour les résultats, `stderr` pour les erreurs. Les arguments (`sys.argv`, `argparse`) et l'environnement (`os.environ`) configurent un programme sans toucher à son code. Le code de sortie (`0` = succès) est le seul « résultat » que le système comprend à coup sûr. Les secrets n'ont rien à faire dans le code.

## Exercices
1. Écris un script qui affiche le nombre de lignes reçues sur `stdin` : `cat notes.txt | python3 compte.py`.
2. Avec `argparse`, fais un script `trier.py dossier --extension .txt` qui liste les fichiers correspondants.
3. Fais échouer ton script avec `sys.exit(3)` et vérifie la valeur avec `echo $?`.
4. Affiche chaque dossier de `PATH` sur sa propre ligne (indice : `os.pathsep`).
