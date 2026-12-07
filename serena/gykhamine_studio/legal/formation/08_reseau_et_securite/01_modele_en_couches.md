# 01 — Le modèle en couches

## Définition
Pour qu'un message traverse le monde, le travail est découpé en **couches**. Chaque couche ne s'occupe que de sa tâche et **encapsule** les données de la couche du dessus en ajoutant son **en-tête**.

## Le modèle TCP/IP (4 couches, celui d'Internet)

| Couche | Rôle | Exemples |
|---|---|---|
| Application | Échange métier | HTTP, DNS, SMTP, SSH |
| Transport | Livraison entre programmes (ports) | TCP, UDP |
| Internet (réseau) | Acheminement entre machines (IP) | IPv4, IPv6, ICMP |
| Accès réseau (liaison) | Transmission sur le support | Ethernet, Wi-Fi |

Le modèle **OSI** en détaille 7 : physique, liaison, réseau, transport, session, présentation, application.

## Encapsulation
```
Données HTTP  →  [TCP | données]  →  [IP | TCP | données]  →  [Ethernet | IP | TCP | données]
```
À l'arrivée, chaque couche retire son en-tête (**désencapsulation**).

## Python (référence) — lire un en-tête IPv4
```python
import struct, socket

# Un en-tête IPv4 minimal de 20 octets, construit à la main
entete = struct.pack("!BBHHHBBH4s4s",
    (4 << 4) | 5,          # version 4, longueur 5 mots de 32 bits
    0, 40, 1234, 0,        # service, longueur totale, identifiant, fragments
    64, 6, 0,              # TTL, protocole (6 = TCP), somme de contrôle
    socket.inet_aton("192.168.1.10"),
    socket.inet_aton("93.184.216.34"))

v_ihl, tos, longueur, ident, frag, ttl, proto, somme, src, dst = struct.unpack("!BBHHHBBH4s4s", entete)
print("version :", v_ihl >> 4, "| TTL :", ttl, "| protocole :", proto)
print(socket.inet_ntoa(src), "->", socket.inet_ntoa(dst))
```
`!` signifie **ordre réseau** (gros-boutiste, voir README 07).

## JavaScript
```js
const entete = Buffer.alloc(20);
entete.writeUInt8((4 << 4) | 5, 0);   // version + longueur
entete.writeUInt16BE(40, 2);          // longueur totale
entete.writeUInt8(64, 8);             // TTL
entete.writeUInt8(6, 9);              // protocole TCP
console.log("version :", entete[0] >> 4, "TTL :", entete.readUInt8(8));
```

## C++
```cpp
#include <netinet/ip.h>      // struct iphdr (Linux)
#include <arpa/inet.h>
struct iphdr ip{};
ip.version = 4; ip.ihl = 5; ip.ttl = 64; ip.protocol = 6;
ip.tot_len = htons(40);      // htons : ordre machine -> ordre réseau
cout << "TTL : " << (int)ip.ttl << endl;
```

## Web
Un navigateur ne manipule que la couche **application** (HTTP). Les couches basses sont gérées par le système d'exploitation.

## Pièges à retenir
- Ne pas confondre **adresse IP** (machine) et **port** (programme sur la machine).
- Chaque couche a sa propre notion d'erreur : un paquet perdu (IP) n'est pas une erreur HTTP 404.
- Plus un protocole est bas, moins il offre de garanties (UDP < TCP).

## Exercices
1. Dessine l'encapsulation d'une requête HTTP envoyée en Wi-Fi.
2. Modifie le TTL dans l'exemple Python et relis-le.
3. Retrouve à quelle couche appartiennent : DNS, TCP, Ethernet, HTTP.
