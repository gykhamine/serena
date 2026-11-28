# 14 — Python et le noyau : le chemin complet

## Python ne parle jamais au noyau directement
```
Votre code        : f = open("a.txt"); f.read()
CPython           : objet fichier, tampon, décodage UTF-8   (code C de l'interpréteur)
libc (glibc)      : fonctions open(), read() -> préparent l'appel système
-------------------------------------------------------------------- syscall
Noyau             : openat(), read() -> VFS -> cache de pages / disque
```
Python **est un programme C ordinaire**, lié à la libc, qui tourne en ring 3 (README 01). Tout ce qu'il obtient du système passe par des appels système.

## Suivre un script avec `strace`
```python
# bonjour.py
with open("/etc/hostname") as f:
    print(f.read().strip())
```
`strace -e trace=openat,read,write,close python3 bonjour.py` montre notamment :
```
openat(AT_FDCWD, "/etc/hostname", O_RDONLY|O_CLOEXEC) = 3
read(3, "ma-machine\n", 8192)                          = 11
write(1, "ma-machine\n", 11)                           = 11
close(3)                                               = 0
```
- `fstat`, `ioctl(…TCGETS)` : Python vérifie si la sortie est un terminal (pour choisir le tampon de ligne).
- `read(3, …, 8192)` : Python lit par **blocs** de 8 Ko, pas octet par octet.
- Au démarrage, des dizaines d'`openat` et `mmap` chargent l'interpréteur, `libc.so` et les modules (`.py`, `.pyc`).

## Table de correspondance
| Python | Appel système principal |
|---|---|
| `open()`, `os.open()` | `openat` |
| `f.read()`, `os.read()` | `read` |
| `print()`, `f.write()` + `flush` | `write` |
| `os.listdir()` | `getdents64` |
| `os.stat()`, `Path.exists()` | `newfstatat` / `statx` |
| `os.fork()` | `clone` |
| `subprocess.run()` | `clone`/`vfork` + `execve` + `wait4` |
| `os.getpid()` | `getpid` |
| `time.sleep(s)` | `clock_nanosleep` |
| `time.time()` | `clock_gettime` (via **vDSO**, sans entrer dans le noyau) |
| `socket.*` | `socket`, `bind`, `connect`, `accept`… |
| `mmap.mmap()` | `mmap` |
| `threading.Thread` | `clone` (+ `futex` pour les verrous) |
| `signal.signal()` | `rt_sigaction` |
| `os.kill()` | `kill` |
| `import module` | `openat`, `read`, `mmap` (ou `fstat` seulement si `.pyc` à jour) |

## Le tampon : moins d'appels système
```python
import os, time

def sans_tampon():                       # 100 000 appels write()
    fd = os.open("sortie.bin", os.O_WRONLY | os.O_CREAT | os.O_TRUNC)
    for _ in range(100_000): os.write(fd, b"x")
    os.close(fd)

def avec_tampon():                       # quelques appels write() de 8 Ko
    with open("sortie.bin", "wb") as f:
        for _ in range(100_000): f.write(b"x")

for fn in (sans_tampon, avec_tampon):
    t = time.perf_counter(); fn(); print(fn.__name__, round(time.perf_counter() - t, 3), "s")
```
Le tampon de Python (`io.BufferedWriter`) regroupe les écritures avant d'appeler le noyau. D'où `flush()`, `print(..., flush=True)` et l'importance de `with` / `close()` : sans eux, des octets peuvent rester en mémoire utilisateur, **ni dans le noyau, ni sur le disque**.

Trois étages à ne pas confondre :
1. **tampon Python** -> `flush()` le pousse au noyau ;
2. **cache de pages du noyau** -> `os.fsync()` le pousse au disque ;
3. **disque**.

## Le GIL et le noyau
Le **GIL** (*Global Interpreter Lock*) est un verrou **de CPython** : un seul thread exécute du bytecode à la fois. Mais :
- les threads sont de **vrais threads noyau** ordonnancés sur plusieurs cœurs (README 05) ;
- pendant un **appel système bloquant** (`read`, `recv`, `sleep`), CPython **relâche le GIL** : un autre thread peut avancer.
Donc les threads Python accélèrent les programmes **liés aux E/S**, pas ceux liés au **calcul**. Pour le calcul : `multiprocessing` (plusieurs processus = plusieurs `task_struct`, README 04), extensions C, ou les versions récentes de Python sans GIL (en option).

```python
import time, threading
def attente(): time.sleep(1)                      # relâche le GIL : le noyau endort le thread
t = time.time()
ts = [threading.Thread(target=attente) for _ in range(10)]
[x.start() for x in ts]; [x.join() for x in ts]
print(round(time.time() - t, 2), "s")             # ≈ 1 s, pas 10 s
```

## Appeler le noyau depuis Python
1. **Modules standard** : `os`, `signal`, `socket`, `select`, `mmap`, `resource`, `fcntl`… (enveloppes minces sur les appels système).
2. **`ctypes`** : appeler n'importe quelle fonction de la libc, y compris `syscall()`.
3. **Extensions C** : du code C compilé chargé par l'interpréteur.
```python
import ctypes, ctypes.util
libc = ctypes.CDLL(ctypes.util.find_library("c"), use_errno=True)
libc.sethostname.argtypes = [ctypes.c_char_p, ctypes.c_size_t]
if libc.sethostname(b"x", 1) != 0:
    print("refusé :", ctypes.get_errno())          # 1 = EPERM : le noyau vérifie les droits
buf = ctypes.create_string_buffer(64)
libc.gethostname(buf, 64); print(buf.value)
```

## Les erreurs deviennent des exceptions
Le noyau renvoie un code négatif ; la libc positionne `errno` ; Python lève `OSError` ou une sous-classe (`FileNotFoundError`, `PermissionError`, `BrokenPipeError`, `InterruptedError`…). Un appel bloquant interrompu par un signal est **relancé automatiquement** depuis Python 3.5 (PEP 475).

## Un programme qui lance un autre
```python
import subprocess
r = subprocess.run(["ls", "/proc/self/fd"], capture_output=True, text=True)
print(r.returncode, r.stdout)
```
Derrière : `pipe` (pour capturer), `clone`/`vfork`, `dup2` (rediriger les descripteurs 0, 1, 2), `execve`, `wait4`. C'est exactement ce que fait un shell (README 04 et 12).

## À retenir
Python -> libc -> **syscall** -> noyau. Les modules `os`, `socket`, `signal`… sont de minces enveloppes. Le tampon réduit les appels, le GIL se relâche pendant les attentes, `strace` rend visible toute la conversation.

## Exercices
1. Trace avec `strace` un script qui lit un fichier et note tous les appels système distincts.
2. Mesure l'effet du tampon (code ci-dessus) et explique l'écart.
3. Lance 4 threads de calcul pur puis 4 processus (`multiprocessing`) et compare les temps ; explique le rôle du GIL.
