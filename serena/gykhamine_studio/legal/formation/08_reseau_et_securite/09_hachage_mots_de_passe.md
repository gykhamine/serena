# 09 — Hachage et mots de passe

## Définition
Une **fonction de hachage** transforme n'importe quelles données en une **empreinte** de taille fixe. Propriétés :
- **déterministe** : même entrée → même empreinte ;
- **à sens unique** : impossible de retrouver l'entrée à partir de l'empreinte ;
- **effet avalanche** : un bit modifié change toute l'empreinte ;
- **résistante aux collisions** : deux entrées différentes donnent (pratiquement) deux empreintes différentes.

| Algorithme | Statut |
|---|---|
| MD5, SHA-1 | **cassés** : ne plus utiliser pour la sécurité |
| SHA-256, SHA-3 | sûrs pour l'intégrité (fichiers, signatures) |
| **scrypt, Argon2, bcrypt, PBKDF2** | faits pour les **mots de passe** (volontairement lents) |

## Règle essentielle : mot de passe
Ne **jamais** stocker un mot de passe en clair, ni avec un simple `sha256`. Un hachage rapide se casse par force brute à des milliards d'essais par seconde. On utilise un hachage **lent** avec un **sel** (valeur aléatoire propre à chaque utilisateur, stockée avec l'empreinte) pour que deux mots de passe identiques donnent des empreintes différentes.

## Python (référence)
```python
import hashlib, hmac, os, secrets

# Intégrité d'un fichier ou d'un texte
print(hashlib.sha256("bonjour".encode()).hexdigest())

# Mot de passe : scrypt + sel
def hacher(mot_de_passe: str) -> bytes:
    sel = os.urandom(16)
    cle = hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=2**14, r=8, p=1)
    return sel + cle                           # on stocke les deux ensemble

def verifier(mot_de_passe: str, stocke: bytes) -> bool:
    sel, cle = stocke[:16], stocke[16:]
    test = hashlib.scrypt(mot_de_passe.encode(), salt=sel, n=2**14, r=8, p=1)
    return hmac.compare_digest(cle, test)      # comparaison à temps constant

s = hacher("MotDePasse!2026")
print(verifier("MotDePasse!2026", s), verifier("autre", s))   # True False

# HMAC : authentifier un message avec une clé secrète
cle = secrets.token_bytes(32)
etiquette = hmac.new(cle, b"virement:100", hashlib.sha256).hexdigest()
```
En production : la bibliothèque `argon2-cffi` ou `bcrypt` (`pip install argon2-cffi`).

## JavaScript (Node)
```js
const crypto = require("crypto");

console.log(crypto.createHash("sha256").update("bonjour").digest("hex"));

function hacher(mdp) {
  const sel = crypto.randomBytes(16);
  const cle = crypto.scryptSync(mdp, sel, 32);
  return Buffer.concat([sel, cle]);
}
function verifier(mdp, stocke) {
  const sel = stocke.subarray(0, 16), cle = stocke.subarray(16);
  return crypto.timingSafeEqual(cle, crypto.scryptSync(mdp, sel, 32));
}
const s = hacher("MotDePasse!2026");
console.log(verifier("MotDePasse!2026", s), verifier("autre", s));   // true false
```

## C++ (OpenSSL)
```cpp
#include <openssl/evp.h>
#include <openssl/rand.h>
unsigned char sel[16], cle[32];
RAND_bytes(sel, sizeof sel);                       // sel aléatoire cryptographique
PKCS5_PBKDF2_HMAC("MotDePasse!2026", 15, sel, sizeof sel,
                  600000, EVP_sha256(), sizeof cle, cle);   // 600 000 itérations
// Comparer avec CRYPTO_memcmp (temps constant), pas avec memcmp
```
Compilation : `g++ prog.cpp -lcrypto`.

## Web
Le navigateur peut calculer une empreinte avec `crypto.subtle.digest("SHA-256", donnees)`, mais **le hachage des mots de passe doit se faire côté serveur** : sinon l'empreinte devient elle-même le mot de passe.

## Qualité d'un mot de passe
Longueur > complexité : une **phrase de passe** de 4 mots au hasard vaut mieux que `P@ssw0rd!`. Utiliser un gestionnaire de mots de passe, un mot de passe **unique** par service, et la double authentification.

## Pièges à retenir
- `==` sur des empreintes ouvre une attaque par **temps de réponse** : utiliser `compare_digest` / `timingSafeEqual`.
- `random` (Python) et `Math.random` (JS) ne sont **pas** cryptographiques : utiliser `secrets`, `os.urandom`, `crypto.randomBytes`.
- Hacher n'est pas chiffrer : on ne peut pas « déhacher ».

## Exercices
1. Montre l'effet avalanche : hache `"a"` et `"b"` et compare.
2. Mesure le temps de `hacher` : pourquoi la lenteur est-elle voulue ?
3. Vérifie qu'un même mot de passe donne deux stockages différents grâce au sel.
