# 11 — TLS et certificats

## Définition
**TLS** (Transport Layer Security, successeur de SSL) protège une connexion TCP. Il garantit :
- **confidentialité** (chiffrement) ;
- **intégrité** (détection des modifications) ;
- **authenticité du serveur** (grâce à un **certificat**).

HTTPS = HTTP + TLS (port 443). Versions sûres : **TLS 1.2 et 1.3**. SSL et TLS 1.0/1.1 sont obsolètes.

## La poignée de main (simplifiée)
1. Le client dit : « voici les algorithmes et la version que je supporte ».
2. Le serveur envoie son **certificat** (contenant sa clé publique).
3. Le client **vérifie** le certificat.
4. Les deux calculent une **clé de session** commune (échange ECDH).
5. Tout le reste est chiffré en symétrique (README 10).

## Le certificat
Un fichier signé par une **autorité de certification** (AC, ex. Let's Encrypt) qui atteste : « cette clé publique appartient à `example.com` ». Le client vérifie :
- la **chaîne** de signatures jusqu'à une AC de confiance (magasin du système) ;
- que le **nom** correspond au domaine visité ;
- que la date n'est **pas expirée** ni la clé révoquée.

## Python (référence)
```python
import socket, ssl

contexte = ssl.create_default_context()        # vérifie la chaîne ET le nom d'hôte
with socket.create_connection(("example.com", 443), timeout=5) as brut:
    with contexte.wrap_socket(brut, server_hostname="example.com") as s:
        print(s.version())                     # TLSv1.3
        cert = s.getpeercert()
        print(cert["subject"], cert["notAfter"])
        s.sendall(b"GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n")
        print(s.recv(200))
```
Serveur : `contexte = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)` puis `contexte.load_cert_chain("cert.pem", "cle.pem")`.

## JavaScript (Node)
```js
const tls = require("tls");
const s = tls.connect({ host: "example.com", port: 443, servername: "example.com" }, () => {
  console.log(s.authorized, s.getProtocol());          // true 'TLSv1.3'
  console.log(s.getPeerCertificate().subject);
  s.end("GET / HTTP/1.1\r\nHost: example.com\r\nConnection: close\r\n\r\n");
});
s.on("data", d => console.log(d.toString().slice(0, 100)));
```

## C++ (OpenSSL) — squelette client
```cpp
#include <openssl/ssl.h>
SSL_CTX* ctx = SSL_CTX_new(TLS_client_method());
SSL_CTX_set_default_verify_paths(ctx);                 // charge les AC du système
SSL_CTX_set_verify(ctx, SSL_VERIFY_PEER, nullptr);     // OBLIGATOIRE : vérifier le certificat
SSL* ssl = SSL_new(ctx);
SSL_set_fd(ssl, fd);                                   // fd = socket TCP déjà connecté
SSL_set1_host(ssl, "example.com");                     // vérifier le nom d'hôte
SSL_set_tlsext_host_name(ssl, "example.com");          // SNI
if (SSL_connect(ssl) == 1) { SSL_write(ssl, requete, longueur); }
SSL_free(ssl); SSL_CTX_free(ctx);
```

## Web
- Le navigateur affiche le cadenas si le certificat est valide.
- **HSTS** force le navigateur à n'utiliser que HTTPS :
  `Strict-Transport-Security: max-age=31536000; includeSubDomains`
- Une page HTTPS ne doit charger que des ressources HTTPS (sinon « contenu mixte » bloqué).

## Générer un certificat de test (usage local)
```bash
openssl req -x509 -newkey rsa:2048 -nodes -keyout cle.pem -out cert.pem -days 30 -subj "/CN=localhost"
```
Pour un vrai site : **Let's Encrypt** (gratuit, renouvellement automatique).

## Pièges à retenir
- **Ne jamais désactiver la vérification** (`verify=False`, `rejectUnauthorized: false`, `_create_unverified_context`) : cela supprime toute protection contre l'homme du milieu (MITM).
- Un certificat auto-signé n'est acceptable qu'en test local.
- Renouveler les certificats avant expiration (surveiller la date).
- Protéger la **clé privée** du serveur : permissions strictes, jamais dans le dépôt.

## Exercices
1. Affiche la date d'expiration du certificat de 3 sites.
2. Génère un certificat local et sers une page en HTTPS avec `http.server` + `ssl`.
3. Provoque l'erreur de vérification en te connectant à une IP au lieu du nom.
