# 05 — HTTP et HTTPS

## Définition
**HTTP** est le protocole du web : un **client** envoie une **requête**, un **serveur** renvoie une **réponse**. C'est un protocole **textuel** (HTTP/1.1), sans mémoire (**sans état**) ; **HTTPS** = HTTP protégé par TLS (README 11).

## Anatomie
```
GET /api/articles?page=2 HTTP/1.1      ← méthode, chemin, version
Host: example.com                      ← en-têtes
Accept: application/json
                                       ← ligne vide
(corps éventuel)
```
Réponse : `HTTP/1.1 200 OK` + en-têtes + corps.

| Méthode | Usage |
|---|---|
| `GET` | lire (sans effet de bord) |
| `POST` | créer / envoyer des données |
| `PUT` / `PATCH` | remplacer / modifier |
| `DELETE` | supprimer |

| Code | Sens |
|---|---|
| 200 / 201 / 204 | succès / créé / sans contenu |
| 301 / 302 | redirection |
| 400 / 401 / 403 / 404 / 429 | requête invalide / non authentifié / interdit / introuvable / trop de requêtes |
| 500 / 502 / 503 | erreur serveur / passerelle / indisponible |

## Python (référence)
```python
import json, urllib.request

req = urllib.request.Request(
    "https://example.com/api",
    data=json.dumps({"nom": "Isac"}).encode("utf-8"),
    headers={"Content-Type": "application/json"},
    method="POST")
try:
    with urllib.request.urlopen(req, timeout=5) as rep:
        print(rep.status, rep.headers["Content-Type"])
        print(json.loads(rep.read()))
except urllib.error.HTTPError as e:
    print("Erreur HTTP", e.code)
```
Serveur minimal :
```python
from http.server import BaseHTTPRequestHandler, HTTPServer
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        corps = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)
HTTPServer(("127.0.0.1", 8000), H).serve_forever()
```

## JavaScript
```js
const rep = await fetch("https://example.com/api", {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({ nom: "Isac" }),
  signal: AbortSignal.timeout(5000),
});
if (!rep.ok) throw new Error("HTTP " + rep.status);   // fetch ne rejette PAS sur un 404
console.log(await rep.json());
```

## C++ (libcurl)
```cpp
#include <curl/curl.h>
CURL* c = curl_easy_init();
curl_easy_setopt(c, CURLOPT_URL, "https://example.com/api");
curl_easy_setopt(c, CURLOPT_TIMEOUT, 5L);
CURLcode r = curl_easy_perform(c);          // affiche le corps sur stdout par défaut
long code; curl_easy_getinfo(c, CURLINFO_RESPONSE_CODE, &code);
curl_easy_cleanup(c);
```
Compilation : `g++ prog.cpp -lcurl`.

## Web (HTML)
```html
<form action="/connexion" method="post">   <!-- POST : données dans le corps -->
  <input name="email" type="email" required>
  <button>Envoyer</button>
</form>
```
Un lien `<a href>` fait un `GET` ; un `GET` ne doit jamais modifier des données.

## Cookies et en-têtes importants
`Set-Cookie`, `Cookie`, `Authorization`, `Content-Type`, `Cache-Control`, `Location` (redirection). Les cookies donnent un **état** à un protocole sans état (README 13).

## Pièges à retenir
- Toujours définir un **timeout** et gérer les codes d'erreur.
- Ne jamais mettre un secret (mot de passe, jeton) dans l'URL : elle apparaît dans les journaux et l'historique.
- `fetch` ne lève une erreur que si le réseau échoue, pas sur un 404 ou un 500.
- HTTP seul est lisible par tous les intermédiaires : utiliser HTTPS.

## Exercices
1. Lance le serveur Python et appelle-le avec `curl -i http://127.0.0.1:8000`.
2. Ajoute une route `/bonjour` qui renvoie un 404 pour tout autre chemin.
3. Lis les en-têtes de réponse d'un site avec `curl -I`.
