# 00 — Vue d'ensemble : réseau informatique et sécurité

Référence : **Python**. Équivalents donnés en **JavaScript** (Node.js), **C++** (sockets POSIX, OpenSSL) et **Web** (HTTP, HTML, CSS) quand cela a un sens.

## Pourquoi apprendre le réseau et la sécurité ?
Presque tout programme moderne échange des données : site web, API, application mobile, base de données distante. Un programmeur doit savoir **comment les données voyagent** (réseau) et **comment les protéger** (sécurité).

## Le réseau en une phrase
Des machines (**hôtes**) identifiées par une **adresse IP** échangent des **paquets** d'octets selon des règles communes appelées **protocoles** (TCP, UDP, HTTP, TLS…).

## La sécurité en une phrase
Protéger les données et les services contre l'espionnage, la modification et l'indisponibilité, en supposant que **le réseau n'est jamais sûr** et que **toute entrée peut être hostile**.

## Tableau comparatif des outils

| Besoin | Python | JavaScript (Node) | C++ | Web |
|---|---|---|---|---|
| Socket TCP | `socket` | `net` | `<sys/socket.h>` | `WebSocket` |
| Socket UDP | `socket` | `dgram` | `SOCK_DGRAM` | — |
| Requête HTTP | `urllib`, `requests` | `fetch` | libcurl | `fetch`, `<form>` |
| Serveur HTTP | `http.server`, Flask | `http`, Express | Boost.Beast | — |
| Résolution DNS | `socket.getaddrinfo` | `dns` | `getaddrinfo` | — |
| Hachage / crypto | `hashlib`, `cryptography` | `crypto` | OpenSSL | `SubtleCrypto` |
| TLS | `ssl` | `tls`, `https` | OpenSSL | HTTPS du navigateur |

## Plan des README
01 modèle en couches · 02 adresses IP et sous-réseaux · 03 ports et DNS · 04 sockets TCP et UDP · 05 HTTP et HTTPS · 06 serveurs concurrents · 07 octets et formats sur le réseau · 08 principes de sécurité · 09 hachage et mots de passe · 10 chiffrement · 11 TLS et certificats · 12 attaques web et défenses · 13 authentification et sessions · 14 bonnes pratiques

## Règle d'or (légale et éthique)
Les exercices se font **sur ta propre machine** (`127.0.0.1`) ou sur un réseau dont tu es propriétaire. Tester la sécurité d'un système sans autorisation écrite est **illégal**.

## Premier contact : quelques commandes utiles
```bash
ping 127.0.0.1          # la machine répond-elle ?
curl -I https://example.com   # en-têtes HTTP d'un site
nslookup example.com    # résolution DNS
```
```python
import socket
print(socket.gethostname())                 # nom de ta machine
print(socket.gethostbyname("localhost"))    # 127.0.0.1
```
