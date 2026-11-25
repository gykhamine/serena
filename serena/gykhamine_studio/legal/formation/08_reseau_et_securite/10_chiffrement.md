# 10 — Le chiffrement

## Définition
**Chiffrer** transforme des données lisibles en données illisibles avec une **clé** ; **déchiffrer** fait l'inverse (contrairement au hachage, c'est **réversible** avec la clé).

| | Symétrique | Asymétrique |
|---|---|---|
| Clés | **une** clé secrète partagée | une paire : **publique** + **privée** |
| Vitesse | très rapide | lent |
| Algorithmes | **AES-GCM**, ChaCha20-Poly1305 | RSA, **ECDH**, Ed25519 |
| Usage | chiffrer les données | échanger une clé, signer |
| Problème | comment partager la clé ? | lenteur |

En pratique (TLS, README 11) : on utilise l'asymétrique pour **s'accorder sur une clé**, puis le symétrique pour **les données**.

## Chiffrement authentifié
Utiliser un mode **authentifié** (GCM, Poly1305) : il chiffre **et** détecte toute modification. Un mode non authentifié (AES-ECB, AES-CBC seul) est dangereux.

## Python (référence) — bibliothèque `cryptography`
```python
# pip install cryptography
import os
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.asymmetric import ed25519

# Symétrique : AES-256-GCM
cle = AESGCM.generate_key(bit_length=256)
aes = AESGCM(cle)
nonce = os.urandom(12)                         # unique pour chaque message !
chiffre = aes.encrypt(nonce, "secret".encode(), b"en-tete-authentifie")
print(aes.decrypt(nonce, chiffre, b"en-tete-authentifie").decode())   # secret
# toute altération de 'chiffre' lève InvalidTag

# Asymétrique : signature Ed25519
privee = ed25519.Ed25519PrivateKey.generate()
publique = privee.public_key()
signature = privee.sign(b"message")
publique.verify(signature, b"message")         # lève InvalidSignature si faux
```

## JavaScript (Node)
```js
const crypto = require("crypto");

const cle = crypto.randomBytes(32);
const nonce = crypto.randomBytes(12);
const c = crypto.createCipheriv("aes-256-gcm", cle, nonce);
const chiffre = Buffer.concat([c.update("secret", "utf8"), c.final()]);
const etiquette = c.getAuthTag();

const d = crypto.createDecipheriv("aes-256-gcm", cle, nonce);
d.setAuthTag(etiquette);
console.log(Buffer.concat([d.update(chiffre), d.final()]).toString());   // secret

const { publicKey, privateKey } = crypto.generateKeyPairSync("ed25519");
const sig = crypto.sign(null, Buffer.from("message"), privateKey);
console.log(crypto.verify(null, Buffer.from("message"), publicKey, sig)); // true
```

## C++ (OpenSSL, EVP)
```cpp
#include <openssl/evp.h>
#include <openssl/rand.h>
// Squelette AES-256-GCM (clé 32 octets, nonce 12 octets)
EVP_CIPHER_CTX* ctx = EVP_CIPHER_CTX_new();
EVP_EncryptInit_ex(ctx, EVP_aes_256_gcm(), nullptr, cle, nonce);
int n;
EVP_EncryptUpdate(ctx, sortie, &n, entree, longueur);
EVP_EncryptFinal_ex(ctx, sortie + n, &n);
EVP_CIPHER_CTX_ctrl(ctx, EVP_CTRL_GCM_GET_TAG, 16, etiquette);   // étiquette d'authentification
EVP_CIPHER_CTX_free(ctx);
```
L'API est bas niveau et sujette aux erreurs : en C++, préférer une bibliothèque de plus haut niveau (libsodium).

## Web
```js
const cle = await crypto.subtle.generateKey({ name: "AES-GCM", length: 256 }, true, ["encrypt", "decrypt"]);
const nonce = crypto.getRandomValues(new Uint8Array(12));
const c = await crypto.subtle.encrypt({ name: "AES-GCM", iv: nonce }, cle, new TextEncoder().encode("secret"));
```
`SubtleCrypto` n'existe qu'en contexte sécurisé (HTTPS).

## Chiffrement, hachage, signature : ne pas confondre
| Besoin | Outil |
|---|---|
| Cacher le contenu | chiffrement |
| Vérifier qu'un fichier n'a pas changé | hachage (SHA-256) |
| Prouver l'auteur et l'intégrité | signature (clé privée) |
| Stocker un mot de passe | hachage lent + sel |

## Pièges à retenir
- **Ne jamais réutiliser un nonce** avec la même clé en GCM : la sécurité s'effondre.
- Ne jamais écrire sa propre cryptographie ni « cacher » avec un XOR maison.
- La clé est le seul secret : la stocker hors du code, la faire tourner régulièrement.
- Une clé privée ne quitte **jamais** sa machine.

## Exercices
1. Chiffre un texte puis modifie un octet du chiffré : observe l'erreur.
2. Signe un fichier avec Ed25519 puis vérifie-le avec la clé publique.
3. Explique pourquoi on combine asymétrique et symétrique.
