# 09 — Créer et piloter des processus depuis un programme

## Le modèle Unix : `fork` puis `exec`
Linux crée un processus en deux temps :
1. **`fork()`** : le processus se **duplique**. Le fils est une copie du père, avec son propre PID.
2. **`exec()`** : le fils **remplace** son code par un autre programme.
3. **`wait()`** : le père attend la fin du fils et lit son **code de retour** (sinon : zombie).

Le shell fait exactement cela à chaque commande tapée.

## C++ (appels système POSIX) — le modèle de base
```cpp
#include <unistd.h>
#include <sys/wait.h>

int main() {
    pid_t pid = fork();
    if (pid < 0) { perror("fork"); return 1; }

    if (pid == 0) {                                   // ← code du FILS
        execlp("ls", "ls", "-l", "/etc", (char*)nullptr);
        perror("exec");                               // atteint seulement si exec échoue
        _exit(127);
    }
    int statut = 0;                                   // ← code du PÈRE
    waitpid(pid, &statut, 0);                         // attendre le fils
    if (WIFEXITED(statut))   cout << "code " << WEXITSTATUS(statut) << endl;
    if (WIFSIGNALED(statut)) cout << "tué par signal " << WTERMSIG(statut) << endl;
}
```
### Relier père et fils avec un tube
```cpp
int tube[2];
pipe(tube);                                           // tube[0] lecture, tube[1] écriture
if (fork() == 0) {
    close(tube[0]);
    dup2(tube[1], 1);                                 // stdout du fils → tube
    close(tube[1]);
    execlp("echo", "echo", "bonjour", (char*)nullptr);
    _exit(127);
}
close(tube[1]);
char buf[100]; ssize_t n = read(tube[0], buf, sizeof buf);
if (n > 0) cout.write(buf, n);
close(tube[0]); wait(nullptr);
```

## Python (référence moderne) — `subprocess`
```python
import subprocess

# Cas courant : lancer, capturer, vérifier
r = subprocess.run(["ls", "-l", "/etc"], capture_output=True, text=True, timeout=10, check=False)
print(r.returncode, r.stdout[:80])

# check=True : lève une exception si le code de retour n'est pas 0
try:
    subprocess.run(["false"], check=True)
except subprocess.CalledProcessError as e:
    print("échec, code", e.returncode)

# Démarrer sans attendre, puis contrôler
p = subprocess.Popen(["sleep", "30"])
print("PID", p.pid, "actif ?", p.poll() is None)
p.terminate()                      # SIGTERM
try:
    p.wait(timeout=5)
except subprocess.TimeoutExpired:
    p.kill()                       # SIGKILL en dernier recours
    p.wait()
print("code", p.returncode)        # négatif = tué par signal (ex. -15)
```
Version bas niveau, comme en C :
```python
import os
pid = os.fork()
if pid == 0:
    os.execvp("ls", ["ls", "-l", "/etc"])
else:
    _, statut = os.waitpid(pid, 0)
    print(os.WEXITSTATUS(statut))
```
### Plusieurs processus en parallèle
```python
from concurrent.futures import ProcessPoolExecutor

def carre(n): return n * n
with ProcessPoolExecutor() as pool:
    print(list(pool.map(carre, range(8))))
```

## JavaScript (Node)
```js
const { spawn, spawnSync, execFile } = require("child_process");

const r = spawnSync("ls", ["-l", "/etc"], { encoding: "utf8", timeout: 10000 });
console.log(r.status, r.stdout.slice(0, 80));

const p = spawn("sleep", ["30"]);
console.log("PID", p.pid);
p.on("exit", (code, signal) => console.log("fin", code, signal));
setTimeout(() => p.kill("SIGTERM"), 1000);          // arrêt poli

execFile("echo", ["bonjour"], (err, out) => console.log(out));   // sans shell
```

## Bash — arrière-plan et `wait`
```bash
./tache1.sh & pid1=$!
./tache2.sh & pid2=$!
wait $pid1; echo "tâche 1 : code $?"
wait $pid2; echo "tâche 2 : code $?"
```

## Le danger du shell : injection de commande
```python
nom = "x; rm -rf ~"
# DANGEREUX : le shell interprète la chaîne
subprocess.run(f"ping -c 1 {nom}", shell=True)
# SÛR : liste d'arguments, aucun shell, aucune interprétation
subprocess.run(["ping", "-c", "1", nom])
```
```js
// DANGEREUX : exec(`ping -c 1 ${nom}`)    SÛR : execFile("ping", ["-c", "1", nom], ...)
```
Même principe en C++ : préférer `execv` à `system("... " + saisie)`.

## Pièges à retenir
- Toujours **attendre** (`wait`, `communicate`, `wait()`) les processus lancés pour éviter les zombies.
- Toujours un **timeout** sur un programme externe susceptible de bloquer.
- Lire stdout **et** stderr ensemble (`communicate`, `capture_output`) : un tube plein bloque le fils (interblocage).
- Après `fork` dans un programme avec des threads, seul le thread appelant existe chez le fils : faire `exec` aussitôt.
- Ne jamais construire une commande en concaténant des entrées externes.

## Exercices
1. Écris en C++ un programme qui lance `date` avec `fork`/`exec` et affiche son code de retour.
2. Lance `sleep 30` depuis Python et arrête-le proprement avec SIGTERM.
3. Réécris une commande `shell=True` en version sans shell.
