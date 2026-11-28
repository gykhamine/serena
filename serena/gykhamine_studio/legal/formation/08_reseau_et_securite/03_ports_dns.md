# 03 — Ports et DNS

## Définition
- Un **port** (0 à 65535) identifie **quel programme** reçoit les données sur une machine. Adresse IP + port = **point de terminaison** (`93.184.216.34:443`).
- Le **DNS** (Domain Name System) traduit un **nom** (`example.com`) en adresse IP. C'est l'annuaire d'Internet.

## Ports courants
| Port | Service | Port | Service |
|---|---|---|---|
| 22 | SSH | 80 | HTTP |
| 25 | SMTP (mail) | 443 | HTTPS |
| 53 | DNS | 3306 | MySQL |
| 5432 | PostgreSQL | 8000 | serveur de développement |

Plages : **0–1023** réservés (droits administrateur sous Linux), **1024–49151** enregistrés, **49152–65535** éphémères (choisis par le système côté client).

## Python (référence)
```python
import socket

# Résolution DNS (IPv4 et IPv6)
for fam, typ, proto, nom, adr in socket.getaddrinfo("example.com", 443, type=socket.SOCK_STREAM):
    print(fam.name, adr)

print(socket.getservbyname("https"))      # 443
print(socket.getservbyport(22))           # 'ssh'

# Tester si un port de TA machine accepte les connexions
def port_ouvert(hote, port, delai=1.0):
    with socket.socket() as s:
        s.settimeout(delai)
        return s.connect_ex((hote, port)) == 0
print(port_ouvert("127.0.0.1", 8000))
```

## JavaScript (Node)
```js
const dns = require("dns").promises;
const net = require("net");

(async () => {
  console.log(await dns.lookup("example.com"));          // { address, family }
  console.log(await dns.resolveMx("example.com").catch(() => "pas de MX"));
})();

const s = net.connect({ host: "127.0.0.1", port: 8000, timeout: 1000 });
s.on("connect", () => { console.log("port ouvert"); s.destroy(); });
s.on("error", () => console.log("port fermé"));
s.on("timeout", () => s.destroy());
```

## C++
```cpp
#include <netdb.h>
#include <arpa/inet.h>
addrinfo ind{}, *res;
ind.ai_family = AF_UNSPEC; ind.ai_socktype = SOCK_STREAM;
if (getaddrinfo("example.com", "443", &ind, &res) == 0) {
    for (addrinfo* p = res; p; p = p->ai_next) {
        char txt[INET6_ADDRSTRLEN];
        void* adr = (p->ai_family == AF_INET)
            ? (void*)&((sockaddr_in*)p->ai_addr)->sin_addr
            : (void*)&((sockaddr_in6*)p->ai_addr)->sin6_addr;
        inet_ntop(p->ai_family, adr, txt, sizeof txt);
        cout << txt << endl;
    }
    freeaddrinfo(res);                    // toujours libérer
}
```

## Les enregistrements DNS
| Type | Contenu |
|---|---|
| `A` / `AAAA` | adresse IPv4 / IPv6 |
| `CNAME` | alias vers un autre nom |
| `MX` | serveur de messagerie |
| `TXT` | texte libre (vérifications, SPF) |
| `NS` | serveurs DNS du domaine |

Un nom est mis en **cache** pendant sa durée de vie (**TTL**).

## Web
Dans une URL `https://example.com:8443/page`, le port `8443` est facultatif : sans lui, le navigateur prend 80 (http) ou 443 (https).

## Pièges à retenir
- Un nom peut renvoyer **plusieurs** adresses : essayer les suivantes si la première échoue.
- Ne jamais faire confiance au DNS seul pour la sécurité : c'est le rôle de TLS (README 11).
- Scanner les ports d'une machine qui n'est pas la tienne peut être illégal.

## Exercices
1. Affiche toutes les adresses IP de `localhost`.
2. Écris `port_ouvert` pour une liste de ports sur `127.0.0.1`.
3. Cherche quel port utilise le protocole `ftp` avec `getservbyname`.
