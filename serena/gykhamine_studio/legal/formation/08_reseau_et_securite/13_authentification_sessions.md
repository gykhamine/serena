# 13 — Authentification, autorisation et sessions

## Définitions
- **Authentification** : prouver **qui on est** (mot de passe, clé, code).
- **Autorisation** : vérifier **ce qu'on a le droit de faire**.
- **Session** : mémoire de l'utilisateur connecté, car HTTP est sans état (README 05).

Facteurs d'authentification : **ce que je sais** (mot de passe), **ce que je possède** (téléphone, clé de sécurité), **ce que je suis** (empreinte). La **double authentification (2FA/MFA)** combine au moins deux facteurs.

## Deux modèles de session
| | Session côté serveur | Jeton signé (JWT) |
|---|---|---|
| Stockage | serveur (identifiant dans un cookie) | dans le jeton lui-même |
| Révocation | immédiate (on supprime) | difficile avant expiration |
| Usage | sites classiques | API, services distribués |

## Python (référence)
### Générer un identifiant de session sûr
```python
import secrets, time, hmac, hashlib, base64, json

sessions = {}
def ouvrir_session(utilisateur):
    sid = secrets.token_urlsafe(32)              # 256 bits aléatoires
    sessions[sid] = {"user": utilisateur, "expire": time.time() + 1800}
    return sid

def lire_session(sid):
    s = sessions.get(sid)
    if not s or s["expire"] < time.time():
        sessions.pop(sid, None)
        return None
    return s["user"]
```
### Un jeton signé (principe d'un JWT)
```python
CLE = secrets.token_bytes(32)                    # secret du serveur

def b64(x): return base64.urlsafe_b64encode(x).rstrip(b"=")
def creer_jeton(charge: dict) -> str:
    corps = b64(json.dumps(charge).encode())
    sig = b64(hmac.new(CLE, corps, hashlib.sha256).digest())
    return (corps + b"." + sig).decode()

def verifier_jeton(jeton: str):
    corps, sig = jeton.encode().split(b".")
    attendu = b64(hmac.new(CLE, corps, hashlib.sha256).digest())
    if not hmac.compare_digest(sig, attendu):
        return None                              # falsifié
    charge = json.loads(base64.urlsafe_b64decode(corps + b"=" * (-len(corps) % 4)))
    return charge if charge["exp"] > time.time() else None

j = creer_jeton({"user": "isac", "exp": time.time() + 900})
print(verifier_jeton(j))
```
En production : bibliothèque éprouvée (`PyJWT`, frameworks), pas du code maison. Le contenu d'un JWT est **signé, pas chiffré** : n'y mets aucun secret.

## JavaScript (Node)
```js
const crypto = require("crypto");
const sessions = new Map();

function ouvrirSession(user) {
  const sid = crypto.randomBytes(32).toString("base64url");
  sessions.set(sid, { user, expire: Date.now() + 30 * 60 * 1000 });
  return sid;
}
// Envoi dans un cookie protégé (Express) :
// res.cookie("sid", sid, { httpOnly: true, secure: true, sameSite: "lax", maxAge: 1800000 });
```

## C++
```cpp
#include <openssl/rand.h>
unsigned char brut[32];
RAND_bytes(brut, sizeof brut);                   // octets aléatoires cryptographiques
// convertir en hexadécimal pour l'identifiant de session ; jamais rand()/srand()
```

## Web — cookie de session sûr
```
Set-Cookie: sid=...; HttpOnly; Secure; SameSite=Lax; Path=/; Max-Age=1800
```
- `HttpOnly` : JavaScript ne peut pas lire le cookie (limite le vol par XSS).
- `Secure` : envoyé uniquement en HTTPS.
- `SameSite` : limite le CSRF.

## Bonnes pratiques d'authentification
1. Mots de passe hachés avec un algorithme lent et un sel (README 09).
2. **Limiter les tentatives** de connexion (délai croissant, blocage temporaire).
3. Message **identique** pour « utilisateur inconnu » et « mot de passe faux ».
4. Nouvel identifiant de session **après** la connexion (contre la fixation de session).
5. Durée de vie courte, déconnexion qui détruit réellement la session.
6. **Vérifier l'autorisation à chaque requête**, côté serveur, jamais seulement en masquant un bouton.

## Pièges à retenir
- Ne jamais deviner une session par un compteur : identifiant **aléatoire** et long.
- Ne pas accepter `alg: none` ni laisser le client choisir l'algorithme d'un JWT.
- Le principe du **moindre privilège** s'applique aussi aux jetons (portée limitée, expiration courte).

## Exercices
1. Ajoute une expiration à `ouvrir_session` et teste-la.
2. Modifie un caractère d'un jeton : vérifie le refus.
3. Écris le contrôle d'accès « un utilisateur ne lit que ses propres données ».
