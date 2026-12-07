# 11 — Le réseau dans le noyau

## Qui fait quoi ?
La pile réseau (**TCP/IP**) est **dans le noyau** (`net/`). Le pilote de la carte réseau reçoit les trames ; le noyau les remonte couche par couche : Ethernet -> IP -> TCP/UDP -> **socket**. L'application, elle, ne voit qu'un **descripteur de fichier** qu'elle lit et écrit.

```
Application (Python) : socket.send() / recv()
-----------------------------------------------   appels système
Noyau : socket -> TCP/UDP -> IP -> pare-feu (netfilter) -> pilote -> carte réseau
```

## Appels système réseau
| Appel | Rôle |
|---|---|
| `socket` | crée un point de communication, renvoie un fd |
| `bind` | associe une adresse et un port |
| `listen` / `accept` | serveur : attendre / accepter une connexion |
| `connect` | client : ouvrir la connexion |
| `send` / `recv` (ou `write`/`read`) | échanger des octets |
| `close` / `shutdown` | terminer |

## Serveur et client en Python
```python
import socket, threading, time

def serveur():
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)      # appel socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 5000))                                # bind()
    s.listen()                                                 # listen()
    c, adr = s.accept()                                        # accept() : le processus DORT ici
    print("reçu :", c.recv(100))                               # recv()
    c.sendall(b"pong"); c.close(); s.close()

threading.Thread(target=serveur, daemon=True).start()
time.sleep(0.2)

cli = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
cli.connect(("127.0.0.1", 5000))                               # connect()
cli.sendall(b"ping")
print(cli.recv(100))
cli.close()
```
Pendant `accept()` ou `recv()`, le noyau **endort** le processus. L'arrivée d'un paquet déclenche une interruption, la softirq réseau place les données dans le tampon du socket, puis le processus est **réveillé** (README 05, 08).

## Les tampons
Chaque socket a un **tampon d'émission** et un **tampon de réception** dans le noyau. `send` réussit dès que les octets sont copiés dans le tampon d'émission ; TCP les transmet ensuite, les retransmet si perdus, régule le débit. Un `recv` renvoie les octets **déjà arrivés**, pas forcément un message entier (TCP est un flux).

## Gérer des milliers de connexions : `epoll`
Un thread par connexion ne passe pas à l'échelle. **`epoll`** permet à un seul processus de surveiller de nombreux fd et d'être prévenu de ceux qui sont prêts. C'est la base d'`asyncio`, nginx, Node.js.

```python
import selectors, socket

sel = selectors.DefaultSelector()          # utilise epoll sous Linux
srv = socket.socket(); srv.bind(("127.0.0.1", 5001)); srv.listen()
srv.setblocking(False)                      # O_NONBLOCK : jamais d'attente bloquante
sel.register(srv, selectors.EVENT_READ)

while True:
    for cle, _ in sel.select(timeout=1):    # appel epoll_wait()
        c, _ = srv.accept()
        c.sendall(b"salut\n"); c.close()
    break                                   # démo : un seul tour
```
`asyncio` ne fait pas autre chose : une boucle d'événements au-dessus d'`epoll_wait`.

## Pare-feu et routage
Le noyau applique des règles (**netfilter**, configurées avec `nftables` / `iptables`) à chaque paquet, et décide du routage (`/proc/net/route`, `ip route`). Les **namespaces réseau** (README 13) donnent à chaque conteneur sa propre pile.

## Observer
```python
print(open("/proc/net/tcp").read()[:300])        # connexions TCP vues par le noyau
print(open("/proc/net/dev").read())              # octets reçus/émis par interface
```

## À retenir
Le réseau est un service **du noyau**, exposé comme des fichiers (sockets). Les appels bloquent par défaut ; `epoll` permet de servir beaucoup de connexions avec peu de threads.

## Exercices
1. Écris un serveur d'écho TCP et teste-le avec `nc`.
2. Remplace-le par une version `selectors` qui sert plusieurs clients dans un seul thread.
3. Compare `/proc/net/dev` avant et après un `curl` volumineux.
