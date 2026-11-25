# 08 — Signaux et contrôle des processus

## Définition
Un **signal** est un message court envoyé à un processus par le noyau ou un autre processus : « arrête-toi », « recharge ta configuration », « tu as une erreur mémoire ». Le processus peut l'**intercepter** (sauf deux exceptions) et réagir.

| Signal | N° | Effet par défaut | Usage |
|---|---|---|---|
| `SIGHUP` | 1 | terminer | terminal fermé ; souvent « recharger la config » |
| `SIGINT` | 2 | terminer | **Ctrl+C** |
| `SIGQUIT` | 3 | terminer + vidage | Ctrl+\ |
| `SIGKILL` | 9 | **tuer immédiatement** | **non interceptable** |
| `SIGTERM` | 15 | terminer | arrêt **poli** (défaut de `kill`) |
| `SIGSTOP` | 19 | suspendre | **non interceptable** |
| `SIGTSTP` | 20 | suspendre | **Ctrl+Z** |
| `SIGCONT` | 18 | reprendre | continuer un processus arrêté |
| `SIGUSR1/2` | 10/12 | terminer | libres, définis par l'application |

## Bash (référence)
```bash
sleep 300 &                  # lancer en arrière-plan
jobs                         # tâches du terminal
fg %1                        # ramener la tâche 1 au premier plan
bg %1                        # relancer en arrière-plan une tâche suspendue (Ctrl+Z)

kill 1234                    # SIGTERM : demande d'arrêt propre
kill -9 1234                 # SIGKILL : dernier recours
kill -HUP 1234               # recharger la configuration
kill -STOP 1234; kill -CONT 1234     # suspendre / reprendre
pkill -f "python3 app.py"    # par motif du nom
killall nom                  # tous les processus de ce nom

nohup ./long.sh > sortie.log 2>&1 &  # survit à la fermeture du terminal
timeout 10 commande          # tue la commande après 10 s
nice -n 10 ./calcul.sh       # lancer avec une priorité plus basse
renice 5 -p 1234             # changer la priorité d'un processus existant
```
**Ordre recommandé : SIGTERM d'abord, attendre quelques secondes, SIGKILL seulement si nécessaire.** Un `kill -9` empêche le programme de fermer ses fichiers, de supprimer ses fichiers temporaires, de terminer ses écritures.

## Intercepter un signal dans un script
```bash
#!/bin/bash
tmp=$(mktemp)
nettoyer() { rm -f "$tmp"; echo "nettoyage fait"; exit 0; }
trap nettoyer SIGINT SIGTERM EXIT
while true; do sleep 1; done
```

## Python
```python
import signal, sys, time, os

arret = False
def gerer(num, cadre):
    global arret
    print(f"signal {num} reçu, arrêt propre")
    arret = True

signal.signal(signal.SIGTERM, gerer)
signal.signal(signal.SIGINT, gerer)
signal.signal(signal.SIGHUP, lambda *_: print("recharger la configuration"))

print("PID", os.getpid())
while not arret:
    time.sleep(1)
# fermer fichiers, connexions, supprimer les temporaires ici
sys.exit(0)
```
Envoyer un signal : `os.kill(pid, signal.SIGTERM)`.

## JavaScript (Node)
```js
process.on("SIGTERM", () => { console.log("arrêt propre"); process.exit(0); });
process.on("SIGINT",  () => { console.log("Ctrl+C"); process.exit(0); });
process.on("SIGHUP",  () => console.log("recharger la configuration"));
setInterval(() => {}, 1000);                // garde le programme vivant
// envoyer : process.kill(pid, "SIGTERM")
```

## C++
```cpp
#include <csignal>
#include <unistd.h>
volatile sig_atomic_t arret = 0;
void gerer(int) { arret = 1; }            // dans un gestionnaire : le strict minimum

int main() {
    struct sigaction sa{};
    sa.sa_handler = gerer;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGTERM, &sa, nullptr);
    sigaction(SIGINT,  &sa, nullptr);
    while (!arret) sleep(1);
    cout << "arrêt propre" << endl;        // le nettoyage se fait ICI, hors du gestionnaire
    return 0;
}
```
Envoyer : `kill(pid, SIGTERM)`.

## Pièges à retenir
- `SIGKILL` et `SIGSTOP` ne peuvent être ni interceptés ni ignorés.
- Dans un gestionnaire de signal C/C++, ne faire que des choses minimales (positionner un drapeau) ; le travail se fait dans la boucle principale.
- Un service bien écrit gère **SIGTERM** pour s'arrêter proprement : c'est ce qu'envoie le système au moment d'un arrêt ou d'un redémarrage.
- `kill` envoie un signal, il ne « tue » pas forcément : un processus peut l'ignorer.

## Exercices
1. Écris un programme Python qui affiche « au revoir » quand on lui envoie SIGTERM, et teste-le avec `kill`.
2. Lance `sleep 500`, suspends-le avec Ctrl+Z, relance-le en arrière-plan avec `bg`.
3. Explique pourquoi `kill -9` est un dernier recours.
