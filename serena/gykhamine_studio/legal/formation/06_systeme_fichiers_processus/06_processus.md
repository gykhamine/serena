# 06 — Les processus

## Programme et processus
- Un **programme** est un fichier sur le disque (un `.exe`, un script, un binaire) : une recette, immobile.
- Un **processus** est un programme **en cours d'exécution** : la recette en train d'être cuisinée.

Le même programme peut donner **plusieurs processus** en même temps (deux fenêtres de ton navigateur, deux terminaux). Chacun est indépendant.

## Ce que possède un processus
Le système donne à chaque processus :

| Élément | Rôle |
|---|---|
| **PID** | identifiant unique (*process ID*) |
| **PPID** | PID du processus **parent** qui l'a lancé |
| **Espace mémoire** | zone privée : un processus ne lit pas la mémoire d'un autre |
| **Utilisateur propriétaire** | détermine ses **permissions** (README 05) |
| **Répertoire courant** | base des chemins relatifs (README 01) |
| **Variables d'environnement** | configuration héritée (README 08) |
| **Descripteurs de fichiers** | fichiers et flux ouverts, dont `stdin`, `stdout`, `stderr` (README 07) |
| **Code de sortie** | nombre renvoyé à la fin : `0` = succès, autre = échec |

## L'arbre des processus
Tout processus naît d'un autre : c'est un **arbre**.
```
init / systemd (PID 1)
└── terminal (PID 812)
    └── bash (PID 830)
        ├── python3 script.py (PID 1204)     ← ton programme
        │   └── ls -l (PID 1210)             ← lancé par ton programme
        └── nano notes.txt (PID 1230)
```
Quand tu tapes une commande dans le terminal, c'est le **shell** (`bash`) qui crée un processus enfant pour elle.

## États d'un processus
Un processus passe par plusieurs états : **prêt** (attend le processeur), **en cours** d'exécution, **bloqué** (attend un disque, le réseau, une saisie), **terminé**. Un **zombie** est un enfant terminé dont le parent n'a pas encore lu le code de sortie ; il disparaît quand le parent le « récolte » (`wait`).

Plusieurs processus se partagent le processeur : l'**ordonnanceur** du système leur donne la main à tour de rôle, très vite, ce qui donne l'impression de simultanéité.

## Observer les processus
| Besoin | Linux / macOS | Windows |
|---|---|---|
| Lister | `ps aux`, `top`, `htop` | `tasklist`, Gestionnaire des tâches |
| Terminer poliment | `kill PID` | `taskkill /PID n` |
| Terminer de force | `kill -9 PID` | `taskkill /F /PID n` |

## Python : le processus courant
```python
import os
import sys

print("PID :", os.getpid())
print("PID du parent :", os.getppid())
print("Répertoire courant :", os.getcwd())
print("Arguments :", sys.argv)
print("Utilisateur :", os.getuid())          # POSIX seulement (pas sous Windows)
```
Relance le script : le PID change à chaque exécution, puisque c'est un **nouveau** processus.

## Python : lancer un autre programme
On utilise `subprocess`.
```python
import subprocess

resultat = subprocess.run(
    ["ls", "-l", "/tmp"],          # liste : commande + arguments
    capture_output=True,           # récupérer la sortie
    text=True,                     # en str plutôt qu'en bytes
    timeout=10,                    # ne pas attendre indéfiniment
)
print("Code de sortie :", resultat.returncode)
print(resultat.stdout)
print(resultat.stderr)
```
Avec `check=True`, un code de sortie différent de 0 lève `subprocess.CalledProcessError` :
```python
try:
    subprocess.run(["ls", "/dossier/inexistant"], check=True, capture_output=True, text=True)
except subprocess.CalledProcessError as e:
    print("Échec, code", e.returncode, ":", e.stderr)
```

**Règle de sécurité** : passe la commande sous forme de **liste**, pas de chaîne avec `shell=True`. Avec `shell=True`, une donnée utilisateur comme `"x; rm -rf ~"` serait interprétée comme des commandes (*injection de commande*).
```python
nom = "rapport.txt; rm -rf ~"                       # entrée malveillante
subprocess.run(["wc", "-l", nom])                    # sûr : "nom" reste UN seul argument
# subprocess.run(f"wc -l {nom}", shell=True)         # DANGEREUX
```

Pour lancer sans attendre : `subprocess.Popen([...])`, qui renvoie tout de suite un objet ; `proc.wait()` attend la fin, `proc.terminate()` demande l'arrêt.

## JavaScript (Node.js)
```js
const { spawnSync } = require("node:child_process");

console.log("PID :", process.pid, "parent :", process.ppid);

const r = spawnSync("ls", ["-l", "/tmp"], { encoding: "utf8" });
console.log("Code :", r.status);
console.log(r.stdout);
```

## C : `fork`, `exec`, `wait`
Sous Unix, créer un processus se fait en deux temps, et le C les montre à nu :
1. `fork()` **duplique** le processus courant. Il renvoie `0` dans l'enfant, le PID de l'enfant dans le parent, `-1` en cas d'erreur.
2. `exec…()` **remplace** le programme de l'enfant par un autre.
3. `waitpid()` laisse le parent **attendre** la fin de l'enfant et récupérer son code.

```c
#include <stdio.h>
#include <unistd.h>
#include <sys/wait.h>

int main(void) {
    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 1; }

    if (pid == 0) {                                  // ← code de l'ENFANT
        execlp("ls", "ls", "-l", (char *)NULL);
        perror("execlp");                            // atteint seulement si exec échoue
        _exit(127);
    }

    int statut;                                      // ← code du PARENT
    waitpid(pid, &statut, 0);
    if (WIFEXITED(statut))
        printf("Enfant %d terminé, code %d\n", (int)pid, WEXITSTATUS(statut));
    return 0;
}
```
Compilation : `gcc fork_demo.c -o fork_demo && ./fork_demo`. C'est exactement ce que fait un shell, et ce que `subprocess` fait pour toi en Python.

## À retenir
Programme = fichier ; processus = programme en cours, avec PID, mémoire, propriétaire, répertoire courant. Tout processus a un parent. Pour lancer un programme depuis Python : `subprocess.run([...], check=True, capture_output=True, text=True)`, sans `shell=True` sur des données externes. Un code de sortie `0` veut dire « tout va bien ».

## Exercices
1. Affiche ton PID et celui de ton parent, puis compare avec `ps -p <PID>` dans un terminal.
2. Lance `echo bonjour` avec `subprocess.run` et récupère la sortie dans une variable.
3. Lance `ls` sur un dossier inexistant avec `check=True` et affiche proprement l'erreur.
4. Dans le programme C, remplace `ls -l` par `date` et affiche le PID de l'enfant et du parent.
