# 06 — Serveurs concurrents

## Définition
Un serveur doit répondre à **plusieurs clients en même temps**. Un serveur qui traite un client à la fois (README 04) est bloqué par le premier client lent. Trois stratégies :

| Stratégie | Principe | Quand |
|---|---|---|
| **Threads / processus** | un fil d'exécution par client | simple, quelques centaines de clients |
| **Asynchrone** (événements) | un seul fil, on ne bloque jamais | des milliers de connexions |
| **Pool de workers** | nombre fixe de fils qui se partagent le travail | charge maîtrisée |

## Python (référence)
### Un thread par client
```python
import socket, threading

def servir(conn, adr):
    with conn:
        while (donnees := conn.recv(1024)):
            conn.sendall(donnees)                 # écho

with socket.socket() as srv:
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 5000)); srv.listen()
    while True:
        conn, adr = srv.accept()
        threading.Thread(target=servir, args=(conn, adr), daemon=True).start()
```
### Asynchrone avec `asyncio`
```python
import asyncio

async def servir(lecteur, ecrivain):
    while donnees := await lecteur.read(1024):
        ecrivain.write(donnees)
        await ecrivain.drain()
    ecrivain.close()

async def main():
    srv = await asyncio.start_server(servir, "127.0.0.1", 5000)
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
```
Les threads Python partagent le GIL : pour du calcul lourd, préférer `multiprocessing`; pour de l'attente réseau, `asyncio` ou les threads conviennent.

## JavaScript (Node)
Node est **asynchrone par nature** : une boucle d'événements, un seul fil.
```js
const net = require("net");
net.createServer(conn => conn.pipe(conn)).listen(5000, "127.0.0.1");
```
Ne jamais bloquer la boucle avec un long calcul (`while` lourd) : tous les clients seraient gelés. Utiliser `worker_threads` pour le calcul.

## C++
```cpp
#include <thread>
#include <vector>
void servir(int fd) {
    char t[1024]; ssize_t n;
    while ((n = recv(fd, t, sizeof t, 0)) > 0) send(fd, t, n, 0);
    close(fd);
}
// boucle principale
while (true) {
    int client = accept(srv, nullptr, nullptr);
    if (client >= 0) std::thread(servir, client).detach();
}
```
Pour de très nombreuses connexions : `epoll` (Linux) ou la bibliothèque Boost.Asio.

## Les dangers de la concurrence
- **Condition de concurrence** (race condition) : deux fils modifient la même donnée. Protéger avec un **verrou** (`threading.Lock`, `std::mutex`).
- **Interblocage** (deadlock) : deux fils s'attendent mutuellement.
- **Épuisement des ressources** : mettre une **limite** de connexions simultanées.

```python
verrou = threading.Lock()
compteur = 0
def incrementer():
    global compteur
    with verrou:
        compteur += 1
```

## Pièges à retenir
- Un serveur sans limite de clients ni timeout est vulnérable au déni de service (README 12).
- Toute opération bloquante dans un serveur asynchrone doit être déléguée.
- Les données partagées entre fils doivent être protégées.

## Exercices
1. Teste le serveur threadé avec 3 terminaux `nc 127.0.0.1 5000` en même temps.
2. Ajoute une limite de 50 clients simultanés (`threading.Semaphore`).
3. Mesure le temps de 100 connexions sur la version threadée et la version `asyncio`.
