# 04 — Les sockets : TCP et UDP

## Définition
Un **socket** est le point d'accès d'un programme au réseau. Deux protocoles de transport :

| | TCP | UDP |
|---|---|---|
| Connexion | oui (poignée de main en 3 temps) | non |
| Fiabilité | octets livrés, **dans l'ordre**, sans perte | aucune garantie |
| Vitesse | plus lent | rapide |
| Usage | web, mail, fichiers, SSH | DNS, jeux, streaming, voix |

TCP est un **flux** d'octets : il n'y a pas de frontière de message (voir README 07). UDP envoie des **datagrammes** indépendants.

## Python (référence) — serveur et client TCP
```python
# serveur.py
import socket
with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as srv:
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 5000))
    srv.listen()
    conn, adr = srv.accept()                 # attend un client
    with conn:
        donnees = conn.recv(1024)            # reçoit au plus 1024 octets
        conn.sendall(b"Echo : " + donnees)
```
```python
# client.py
import socket
with socket.create_connection(("127.0.0.1", 5000), timeout=5) as s:
    s.sendall("bonjour".encode("utf-8"))
    print(s.recv(1024).decode("utf-8"))      # Echo : bonjour
```
Les sockets échangent des **octets** (`bytes`), jamais du texte : on encode et décode.

### UDP
```python
import socket
r = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); r.bind(("127.0.0.1", 5001))
e = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
e.sendto(b"salut", ("127.0.0.1", 5001))
msg, adr = r.recvfrom(1024)
print(msg, adr)
```

## JavaScript (Node)
```js
const net = require("net");
const serveur = net.createServer(conn => {
  conn.on("data", d => conn.write("Echo : " + d));
});
serveur.listen(5000, "127.0.0.1");

const client = net.connect(5000, "127.0.0.1", () => client.write("bonjour"));
client.on("data", d => { console.log(d.toString()); client.end(); serveur.close(); });

const dgram = require("dgram");               // UDP
const u = dgram.createSocket("udp4");
u.send("salut", 5001, "127.0.0.1", () => u.close());
```

## C++ (POSIX) — client TCP minimal
```cpp
#include <sys/socket.h>
#include <arpa/inet.h>
#include <unistd.h>
int fd = socket(AF_INET, SOCK_STREAM, 0);
sockaddr_in adr{};
adr.sin_family = AF_INET;
adr.sin_port = htons(5000);
inet_pton(AF_INET, "127.0.0.1", &adr.sin_addr);
if (connect(fd, (sockaddr*)&adr, sizeof adr) == 0) {
    const char* msg = "bonjour";
    send(fd, msg, strlen(msg), 0);
    char tampon[1024];
    ssize_t n = recv(fd, tampon, sizeof tampon, 0);
    if (n > 0) cout.write(tampon, n) << endl;
}
close(fd);
```
Côté serveur : `socket` → `bind` → `listen` → `accept`.

## Web
`WebSocket` ouvre un canal **bidirectionnel** persistant au-dessus de HTTP :
```js
const ws = new WebSocket("wss://example.com/chat");
ws.onmessage = e => console.log(e.data);
ws.onopen = () => ws.send("bonjour");
```

## Pièges à retenir
- `recv(1024)` peut renvoyer **moins** (ou **plus** de messages collés) que ce qu'on a envoyé : TCP ne garde pas les frontières.
- Toujours définir un **timeout** : sans lui, un client lent bloque le programme.
- Utiliser `sendall` en Python (et boucler sur `send` en C++) : un envoi peut être partiel.
- Fermer les sockets (`with`, `close`) pour ne pas épuiser les descripteurs.

## Exercices
1. Fais tourner l'écho TCP et envoie 3 messages à la suite.
2. Transforme le serveur pour renvoyer le message en majuscules.
3. Compare le comportement de UDP quand le récepteur n'existe pas.
