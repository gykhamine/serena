# 02 — Adresses IP, masques et sous-réseaux

## Définition
Une **adresse IP** identifie une machine sur un réseau.
- **IPv4** : 32 bits, notation `192.168.1.10` (4 octets).
- **IPv6** : 128 bits, notation `2001:db8::1`.

Un **masque** (ou préfixe **CIDR**, ex. `/24`) sépare la partie **réseau** de la partie **machine** : `192.168.1.0/24` = 256 adresses (254 utilisables).

## Adresses spéciales
| Plage | Rôle |
|---|---|
| `127.0.0.0/8` | boucle locale (`localhost`) |
| `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` | adresses **privées** (non routées sur Internet) |
| `169.254.0.0/16` | adresse auto-attribuée (échec de DHCP) |
| `0.0.0.0` | « toutes les interfaces » (côté serveur) |

## Python (référence) — module `ipaddress`
```python
import ipaddress

ip = ipaddress.ip_address("192.168.1.10")
reseau = ipaddress.ip_network("192.168.1.0/24")
print(ip in reseau)                      # True
print(ip.is_private, ip.is_loopback)     # True False
print(reseau.netmask, reseau.broadcast_address, reseau.num_addresses)
print(list(reseau.hosts())[:3])          # les 3 premières machines
for sous in reseau.subnets(new_prefix=26):
    print(sous)                          # 4 sous-réseaux /26
print(ipaddress.ip_address("2001:db8::1").version)   # 6
```

## JavaScript — calcul manuel avec des opérations binaires
```js
const versEntier = ip => ip.split(".").reduce((a, o) => (a << 8) + Number(o), 0) >>> 0;
const dansReseau = (ip, base, prefixe) => {
  const masque = prefixe === 0 ? 0 : (~0 << (32 - prefixe)) >>> 0;
  return (versEntier(ip) & masque) === (versEntier(base) & masque);
};
console.log(dansReseau("192.168.1.10", "192.168.1.0", 24));   // true
```

## C++
```cpp
#include <arpa/inet.h>
in_addr a, base;
inet_pton(AF_INET, "192.168.1.10", &a);
inet_pton(AF_INET, "192.168.1.0", &base);
uint32_t masque = htonl(~0u << (32 - 24));
bool dedans = (a.s_addr & masque) == (base.s_addr & masque);
cout << boolalpha << dedans << endl;      // true
```
`inet_pton` convertit le texte en binaire, `inet_ntop` fait l'inverse.

## NAT et passerelle
Ta box Internet utilise le **NAT** : toutes les machines du réseau privé partagent une seule adresse publique. La **passerelle** (gateway) est la machine qui mène hors du réseau local.

## Pièges à retenir
- Les adresses IP sont des **nombres** : ne pas les comparer comme du texte (`"9.1.1.1" > "10.1.1.1"` en texte !).
- Valider une adresse saisie par l'utilisateur avant de l'utiliser (`ipaddress.ip_address` lève `ValueError`).
- `0.0.0.0` côté serveur expose le service à tout le réseau : préférer `127.0.0.1` pour un test local.

## Exercices
1. Combien d'adresses contient un `/27` ? Un `/16` ?
2. Découpe `10.0.0.0/24` en 4 sous-réseaux égaux avec Python.
3. Écris une fonction qui refuse toute adresse privée ou de boucle locale.
