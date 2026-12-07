# 09 — Concurrence, threads et signaux

## Plusieurs choses à la fois
Pour faire plusieurs tâches « en même temps », on dispose de deux outils principaux.

| | **Processus** | **Thread** (fil d'exécution) |
|---|---|---|
| Mémoire | **séparée** | **partagée** avec les autres threads du même processus |
| Création | plus lourde | plus légère |
| Communication | tubes, fichiers, sockets, files | variables communes (avec précautions) |
| Isolation | forte : un plantage n'entraîne pas les autres | faible : un thread peut corrompre les données des autres |
| Python | `multiprocessing`, `subprocess` | `threading` |

Un processus contient **au moins un thread** (le thread principal) ; il peut en créer d'autres.

## Quand utiliser quoi (en Python)
- **Attente d'entrées/sorties** (téléchargements, lecture de nombreux fichiers) : les **threads** conviennent bien, car pendant qu'un thread attend, un autre travaille.
- **Calcul intensif** (CPU) : utilise des **processus**. Le **GIL** de CPython (un verrou global) empêche deux threads d'exécuter du code Python en même temps.

### Threads
```python
import threading
import time

def tache(nom, duree):
    print(f"{nom} commence")
    time.sleep(duree)                   # simule une attente (fichier, réseau…)
    print(f"{nom} terminé")

t1 = threading.Thread(target=tache, args=("A", 1))
t2 = threading.Thread(target=tache, args=("B", 1))
t1.start(); t2.start()
t1.join();  t2.join()                   # attendre la fin des deux
```
Durée totale ≈ 1 s (et non 2 s) : les deux attentes se chevauchent.

### Processus en parallèle
```python
from concurrent.futures import ProcessPoolExecutor

def carre(n):
    return n * n

if __name__ == "__main__":              # indispensable avec les processus
    with ProcessPoolExecutor() as pool:
        print(list(pool.map(carre, range(10))))
```
`concurrent.futures` offre la même interface pour les threads (`ThreadPoolExecutor`) : change de classe pour changer de stratégie.

## Le danger : les ressources partagées
Quand deux threads (ou deux processus) modifient la **même ressource** (une variable, un fichier), le résultat dépend de l'ordre d'exécution : c'est une **condition de concurrence** (*race condition*).

```python
import threading

compteur = 0
verrou = threading.Lock()

def incrementer():
    global compteur
    for _ in range(100_000):
        with verrou:                    # un seul thread à la fois dans ce bloc
            compteur += 1

threads = [threading.Thread(target=incrementer) for _ in range(4)]
for t in threads: t.start()
for t in threads: t.join()
print(compteur)                         # 400000, garanti grâce au verrou
```
Sans verrou, `compteur += 1` (lire, ajouter, écrire) peut être entrelacé et des incrémentations se perdent.

Même problème avec les **fichiers** : deux processus qui écrivent en même temps dans le même fichier peuvent mélanger leurs lignes. Solutions : un seul « écrivain », des verrous de fichiers (`fcntl.flock` sous Unix), ou écrire dans un fichier temporaire puis le **renommer** (`Path.replace`) — le renommage est atomique.

Autre piège : l'**interblocage** (*deadlock*) : A attend une ressource tenue par B, qui attend une ressource tenue par A. Les deux restent bloqués. Prévention : toujours prendre les verrous dans le même ordre, et en garder le moins possible.

## Les signaux
Un **signal** est un message court envoyé à un processus par le système ou par un autre processus, pour lui dire qu'un événement est survenu.

| Signal | Numéro | Origine habituelle | Peut être intercepté ? |
|---|---|---|---|
| `SIGINT` | 2 | `Ctrl+C` dans le terminal | oui |
| `SIGTERM` | 15 | `kill PID` : demande **polie** d'arrêt | oui |
| `SIGKILL` | 9 | `kill -9 PID` : arrêt **immédiat** | **non** |
| `SIGSTOP` | 19 | suspend le processus | non |
| `SIGHUP` | 1 | fermeture du terminal | oui |

Un processus peut **intercepter** `SIGINT` et `SIGTERM` pour se terminer **proprement** (fermer ses fichiers, sauvegarder) ; `SIGKILL` ne laisse aucune chance.

```python
import signal
import sys
import time

def arret_propre(numero, frame):
    print("\nSignal reçu, fermeture propre…")
    # ici : fermer les fichiers, sauvegarder l'état
    sys.exit(0)

signal.signal(signal.SIGINT, arret_propre)     # Ctrl+C
signal.signal(signal.SIGTERM, arret_propre)    # kill PID

print("En cours (Ctrl+C pour arrêter)…")
while True:
    time.sleep(1)
```
Envoyer un signal depuis Python : `os.kill(pid, signal.SIGTERM)`.
Sous Windows, seuls quelques signaux existent (`SIGINT`, `SIGTERM`, `SIGBREAK`).

## JavaScript (Node.js)
Node est **mono-thread** pour le code JavaScript, avec une **boucle d'événements** : les opérations lentes (fichiers, réseau) sont **asynchrones** et ne bloquent pas le reste.
```js
const fsp = require("node:fs/promises");

async function main() {
  const [a, b] = await Promise.all([          // deux lectures « en même temps »
    fsp.readFile("a.txt", "utf8"),
    fsp.readFile("b.txt", "utf8"),
  ]);
  console.log(a.length + b.length);
}
main();

process.on("SIGINT", () => {                  // Ctrl+C
  console.log("Fermeture propre…");
  process.exit(0);
});
```
Pour du vrai calcul parallèle : `worker_threads`.

## C
```c
#include <stdio.h>
#include <signal.h>
#include <unistd.h>

static volatile sig_atomic_t arret = 0;

static void gerer(int sig) { (void)sig; arret = 1; }    // le gestionnaire reste minimal

int main(void) {
    struct sigaction sa = {0};
    sa.sa_handler = gerer;
    sigaction(SIGINT, &sa, NULL);

    puts("Ctrl+C pour arrêter");
    while (!arret) sleep(1);
    puts("Fermeture propre");
    return 0;
}
```
Dans un gestionnaire de signal C, on fait **le strict minimum** (ici, lever un drapeau) ; le vrai travail se fait dans la boucle principale. Pour les threads : la bibliothèque POSIX `pthread` (`pthread_create`, `pthread_join`, `pthread_mutex_lock`).

## À retenir
Processus = mémoire séparée, isolé ; thread = mémoire partagée, léger mais risqué. Dès qu'une ressource est partagée et modifiée, protège-la (verrou, un seul écrivain, renommage atomique). `SIGTERM`/`SIGINT` se gèrent proprement ; `SIGKILL` non. Termine toujours un programme de longue durée en libérant ses ressources.

## Exercices
1. Lance 5 threads qui « téléchargent » chacun pendant 1 s (`sleep`) et vérifie que le total est proche de 1 s.
2. Retire le verrou de l'exemple du compteur : le total est-il encore 400000 ? Pourquoi ?
3. Écris un script qui, à `Ctrl+C`, écrit « arrêt propre » dans un fichier avant de quitter.
4. Remplace `ProcessPoolExecutor` par `ThreadPoolExecutor` sur un calcul lourd et compare les temps.
