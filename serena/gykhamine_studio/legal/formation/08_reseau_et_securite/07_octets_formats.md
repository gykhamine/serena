# 07 — Octets et formats sur le réseau

## Définition
Le réseau ne transporte que des **octets**. Pour échanger du texte, des nombres ou des objets, il faut les **sérialiser** (convertir en octets) puis les **désérialiser**.

## Trois questions à toujours se poser
1. **Encodage du texte** : UTF-8 est le standard.
2. **Ordre des octets** (endianness) : le réseau utilise le **gros-boutiste** (big-endian, octet de poids fort d'abord). Un entier 258 = `0x0102` s'envoie `01 02`.
3. **Délimitation des messages** : TCP est un flux, il faut savoir où un message finit.

## Formats courants
| Format | Type | Usage |
|---|---|---|
| **JSON** | texte | API web, configuration |
| XML | texte | échanges anciens, flux |
| CSV | texte | tableaux simples |
| **Protocol Buffers**, MessagePack | binaire | performances, microservices |
| `struct` / structures C | binaire | protocoles bas niveau |

## Python (référence)
```python
import json, struct

# Texte et JSON
octets = json.dumps({"nom": "Isac", "age": 30}).encode("utf-8")
print(json.loads(octets.decode("utf-8")))

# Binaire : ordre réseau '!'
paquet = struct.pack("!HI", 258, 70000)       # 2 octets + 4 octets
print(paquet.hex())                           # 010200011170
print(struct.unpack("!HI", paquet))           # (258, 70000)
```

### Délimiter les messages : préfixe de longueur
```python
def envoyer_msg(sock, donnees: bytes):
    sock.sendall(struct.pack("!I", len(donnees)) + donnees)

def recevoir_exactement(sock, n):
    tampon = b""
    while len(tampon) < n:
        morceau = sock.recv(n - len(tampon))
        if not morceau:
            raise ConnectionError("connexion fermée")
        tampon += morceau
    return tampon

def recevoir_msg(sock, maximum=1_000_000):
    (n,) = struct.unpack("!I", recevoir_exactement(sock, 4))
    if n > maximum:                           # ne jamais croire la longueur annoncée
        raise ValueError("message trop grand")
    return recevoir_exactement(sock, n)
```

## JavaScript
```js
const o = Buffer.from(JSON.stringify({ nom: "Isac" }), "utf8");
const entete = Buffer.alloc(4);
entete.writeUInt32BE(o.length);               // préfixe de longueur
const message = Buffer.concat([entete, o]);

const buf = Buffer.alloc(6);
buf.writeUInt16BE(258, 0); buf.writeUInt32BE(70000, 2);
console.log(buf.toString("hex"));             // 010200011170

const dv = new DataView(buf.buffer, buf.byteOffset, buf.length);
console.log(dv.getUint16(0, false));          // false = gros-boutiste → 258
```

## C++
```cpp
#include <arpa/inet.h>
uint16_t a = htons(258);                      // machine -> réseau (16 bits)
uint32_t b = htonl(70000);                    // 32 bits
uint16_t retour = ntohs(a);                   // réseau -> machine
// Ne JAMAIS envoyer une struct brute : le compactage (padding) varie selon le compilateur.
```

## Web
`fetch` + `response.json()` ; `TextEncoder`/`TextDecoder` pour l'UTF-8 ; `ArrayBuffer` pour le binaire.

## Pièges à retenir
- Un message texte peut contenir des caractères multi-octets : **ne pas couper au milieu** d'un caractère UTF-8.
- Ne jamais allouer un tampon selon une taille lue sur le réseau sans la **plafonner**.
- Ne jamais désérialiser avec `pickle` (Python) des données venant du réseau : exécution de code possible. Préférer JSON.
- Documenter l'ordre des octets du protocole.

## Exercices
1. Envoie le nombre 1 000 000 sur 4 octets en gros-boutiste, puis relis-le.
2. Ajoute le préfixe de longueur au serveur d'écho du README 04.
3. Que se passe-t-il si `n` annoncé est 4 milliards sans la vérification `maximum` ?
