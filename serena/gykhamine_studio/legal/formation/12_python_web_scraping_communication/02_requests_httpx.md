```text
========================================================================================
  BIBLE REQUESTS & HTTPX — RÉFÉRENCE EXHAUSTIVE
  LÉGENDE : [rq] = requests | [hx] = httpx | [r] = Response | [s] = Session
========================================================================================

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [rq]  Requêtes de base  —  requests                                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Envoyer des requêtes HTTP en une ligne. Bibliothèque standard du scraping.
  POURQUOI     : API simple, largement supportée, synchrone.
  CONTEXTE     : Scripts, scraping, appels API REST, automatisation.

  ── MÉTHODES HTTP ─────────────────────────────────────────────────────────────────
    requests.get(url)                            Requête GET
    requests.post(url)                           Requête POST
    requests.put(url)                            Requête PUT
    requests.patch(url)                          Requête PATCH
    requests.delete(url)                         Requête DELETE
    requests.head(url)                           Requête HEAD (headers seulement)
    requests.options(url)                        Requête OPTIONS
    requests.request("GET", url)                 Méthode générique

  ── PARAMÈTRES COMMUNS ────────────────────────────────────────────────────────────
    requests.get(url, params={"q": "python"})    Query string → ?q=python
    requests.get(url, params={"a": 1, "b": 2})   → ?a=1&b=2
    requests.get(url, params=[("a",1),("a",2)])  → ?a=1&a=2 (clé répétée)
    requests.get(url, headers={"X-Api-Key":"x"}) Headers personnalisés
    requests.get(url, timeout=5)                 Timeout en secondes
    requests.get(url, timeout=(3.05, 27))        Timeout (connexion, lecture)
    requests.get(url, timeout=None)              Pas de timeout (déconseillé)
    requests.get(url, verify=True)               Vérifie le certificat SSL (défaut)
    requests.get(url, verify=False)              Désactive la vérification SSL
    requests.get(url, verify="/chemin/ca.pem")   CA bundle personnalisé
    requests.get(url, cert=("client.crt","key")) Certificat client
    requests.get(url, allow_redirects=True)      Suit les redirections (défaut GET)
    requests.get(url, allow_redirects=False)     Ne suit pas les redirections
    requests.get(url, proxies={"https":"http://proxy:8080"}) Proxy
    requests.get(url, stream=True)               Téléchargement en streaming
    requests.get(url, cookies={"session":"abc"}) Cookies

  ── CORPS DE REQUÊTE ──────────────────────────────────────────────────────────────
    requests.post(url, data={"k": "v"})          Form-encoded (application/x-www-form-urlencoded)
    requests.post(url, data="texte brut")        Corps texte brut
    requests.post(url, data=b"bytes")            Corps bytes
    requests.post(url, json={"k": "v"})          JSON auto-encodé + Content-Type
    requests.post(url, files={"f": open("f","rb")}) Upload fichier
    requests.post(url, files={"f": ("nom.txt",   Upload avec nom et type
                               open("f","rb"),
                               "text/plain")})
    requests.post(url, files={"f": b"contenu"})  Upload depuis bytes

  EXEMPLES     :
    import requests
    r = requests.get("https://api.example.com/data", params={"page": 1}, timeout=10)
    r.raise_for_status()
    data = r.json()

    r = requests.post("https://api.example.com/items",
                      json={"nom": "article", "prix": 9.99},
                      headers={"Authorization": "Bearer TOKEN"},
                      timeout=10)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [r]  Objet Response  —  requests.Response                                        │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : L'objet retourné par chaque requête requests.
  POURQUOI     : Accéder au statut, au corps, aux headers, aux cookies.

  STATUT :
    r.status_code                                Code HTTP (200, 404, 500…)
    r.ok                                         True si status_code < 400
    r.raise_for_status()                         Lève HTTPError si >= 400
    r.reason                                     Texte du statut ("OK", "Not Found"…)

  CORPS :
    r.text                                       Corps décodé en str
    r.content                                    Corps en bytes
    r.json()                                     Corps parsé en dict/liste
    r.json(strict=False)                         JSON sans vérification stricte
    r.encoding                                   Encodage détecté
    r.encoding = "utf-8"                         Forcer l'encodage avant r.text
    r.apparent_encoding                          Encodage détecté par chardet

  HEADERS ET COOKIES :
    r.headers                                    Dict des headers de réponse (insensible à la casse)
    r.headers["Content-Type"]                    Un header spécifique
    r.headers.get("X-Rate-Limit")                Header ou None
    r.cookies                                    Cookies de la réponse (RequestsCookieJar)
    r.cookies["session"]                         Un cookie spécifique
    dict(r.cookies)                              Convertir en dict

  URL ET REDIRECTIONS :
    r.url                                        URL finale (après redirections)
    r.history                                    Liste des réponses intermédiaires
    r.request                                    Objet PreparedRequest envoyé
    r.request.url                                URL envoyée
    r.request.headers                            Headers envoyés
    r.request.body                               Corps envoyé
    r.elapsed                                    Durée de la requête (timedelta)
    r.elapsed.total_seconds()                    En secondes

  STREAMING :
    r = requests.get(url, stream=True)
    r.iter_content(chunk_size=8192)              Itère par chunks (bytes)
    r.iter_lines()                               Itère ligne par ligne
    r.iter_lines(decode_unicode=True)            Lignes décodées en str
    with r:                                      Ferme la connexion automatiquement
        for chunk in r.iter_content(8192):
            fichier.write(chunk)

  EXEMPLES     :
    # Télécharger un fichier
    r = requests.get(url, stream=True, timeout=30)
    r.raise_for_status()
    with open("fichier.zip", "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)

    # Vérifier le type de contenu
    ct = r.headers.get("Content-Type", "")
    if "application/json" in ct:
        data = r.json()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [s]  Sessions  —  requests.Session                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Réutiliser les connexions TCP, persister cookies et headers.
  POURQUOI     : Performance (keep-alive), authentification persistante, cookies.
  CONTEXTE     : Scraping multi-pages, API avec login, longues sessions.

  ── CRÉATION ET UTILISATION ───────────────────────────────────────────────────────
    s = requests.Session()                       Crée une session
    s.get(url)                                   Requête GET via la session
    s.post(url, json=data)                       Requête POST via la session
    with requests.Session() as s:                Ferme automatiquement
        r = s.get(url)

  ── CONFIGURATION PERSISTANTE ─────────────────────────────────────────────────────
    s.headers.update({"User-Agent": "MonBot"})   Headers ajoutés à toutes les requêtes
    s.headers["Authorization"] = "Bearer TOKEN"  Header d'authentification
    s.cookies.set("session", "abc")              Cookie persistant
    s.cookies.update({"a": "1", "b": "2"})       Plusieurs cookies
    s.proxies = {"https": "http://proxy:8080"}   Proxy pour toutes les requêtes
    s.verify = False                             Désactive SSL pour toutes
    s.cert = ("client.crt", "client.key")        Certificat client
    s.max_redirects = 10                         Limite de redirections
    s.timeout = 10                               Timeout par défaut (non natif, voir note)

  ── ADAPTERS ──────────────────────────────────────────────────────────────────────
    from requests.adapters import HTTPAdapter
    from urllib3.util.retry import Retry

    retry = Retry(
        total=3,                                 Nombre total de tentatives
        backoff_factor=0.5,                      Délai exponentiel entre retry
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET", "POST"],
    )
    adapter = HTTPAdapter(
        max_retries=retry,
        pool_connections=10,                     Connexions dans le pool
        pool_maxsize=20,                         Taille max du pool
    )
    s.mount("https://", adapter)                 Monte l'adapter pour HTTPS
    s.mount("http://", adapter)                  Monte l'adapter pour HTTP

  EXEMPLES     :
    with requests.Session() as s:
        s.headers.update({
            "User-Agent": "Mozilla/5.0",
            "Accept": "application/json",
        })
        # Login
        s.post("https://site.com/login",
               data={"user": "x", "pass": "y"})
        # Requêtes authentifiées (cookies auto)
        r1 = s.get("https://site.com/profil")
        r2 = s.get("https://site.com/data")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [rq]  Authentification  —  auth                                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Mécanismes d'authentification HTTP intégrés et personnalisés.

  FONCTIONS PRINCIPALES :
    from requests.auth import HTTPBasicAuth, HTTPDigestAuth

    requests.get(url, auth=("user", "pass"))     Basic Auth (tuple = sucre syntaxique)
    requests.get(url, auth=HTTPBasicAuth("u","p")) Basic Auth explicite
    requests.get(url, auth=HTTPDigestAuth("u","p")) Digest Auth
    s.auth = ("user", "pass")                    Basic Auth sur toute la session
    s.headers["Authorization"] = "Bearer TOKEN"  Token Bearer
    s.headers["Authorization"] = "Token abc123"  Token API

  AUTH PERSONNALISÉE :
    from requests.auth import AuthBase

    class TokenAuth(AuthBase):
        def __init__(self, token):
            self.token = token
        def __call__(self, r):
            r.headers["Authorization"] = f"Bearer {self.token}"
            return r

    requests.get(url, auth=TokenAuth("mon_token"))

  EXEMPLES     :
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {os.getenv('API_TOKEN')}"
    r = s.get("https://api.example.com/protected")


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [rq]  Gestion des erreurs  —  exceptions requests                                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Hiérarchie des exceptions et patterns de gestion d'erreur.

  HIÉRARCHIE :
    requests.exceptions.RequestException        Base de toutes les exceptions
    ├── ConnectionError                          Erreur réseau / DNS
    │   ├── ProxyError                           Problème de proxy
    │   └── SSLError                             Erreur certificat SSL
    ├── Timeout                                  Délai dépassé
    │   ├── ConnectTimeout                       Timeout de connexion
    │   └── ReadTimeout                          Timeout de lecture
    ├── HTTPError                                Réponse HTTP d'erreur (raise_for_status)
    ├── URLRequired                              URL invalide
    ├── TooManyRedirects                         Redirections en boucle
    ├── MissingSchema                            URL sans http://
    └── InvalidURL                              URL malformée

  PATTERNS :
    r.raise_for_status()                         Lève HTTPError si 4xx ou 5xx
    r.raise_for_status()                         + r.status_code dans e.response

    try:
        r = requests.get(url, timeout=10)
        r.raise_for_status()
        data = r.json()
    except requests.exceptions.ConnectTimeout:
        print("Timeout de connexion")
    except requests.exceptions.ReadTimeout:
        print("Timeout de lecture")
    except requests.exceptions.HTTPError as e:
        print(f"Erreur HTTP {e.response.status_code}")
    except requests.exceptions.ConnectionError:
        print("Erreur réseau")
    except requests.exceptions.RequestException as e:
        print(f"Erreur générique : {e}")

  EXEMPLES     :
    # Pattern robuste avec retry manuel
    import time
    for tentative in range(3):
        try:
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            break
        except requests.exceptions.RequestException:
            if tentative == 2:
                raise
            time.sleep(2 ** tentative)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hx]  HTTPX — version moderne et async                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Successeur moderne de requests. API compatible + support async + HTTP/2.
  POURQUOI     : Async natif, HTTP/2, timeouts structurés, meilleure performance.
  CONTEXTE     : Applications async, scraping concurrent, APIs modernes.
  INSTALL      : pip install httpx   |   pip install httpx[http2]

  ── API SYNCHRONE (COMPATIBLE REQUESTS) ──────────────────────────────────────────
    import httpx

    httpx.get(url)                               GET synchrone
    httpx.post(url, json=data)                   POST JSON
    httpx.put(url, content=b"bytes")             PUT bytes
    httpx.delete(url)                            DELETE
    httpx.head(url)                              HEAD
    httpx.patch(url, json=data)                  PATCH
    httpx.request("GET", url)                    Méthode générique

  ── PARAMÈTRES ────────────────────────────────────────────────────────────────────
    httpx.get(url, params={"q": "python"})       Query string
    httpx.get(url, headers={"X-Key": "val"})     Headers
    httpx.get(url, timeout=10.0)                 Timeout global
    httpx.get(url, timeout=httpx.Timeout(        Timeout structuré
        connect=5.0,
        read=10.0,
        write=5.0,
        pool=5.0))
    httpx.get(url, timeout=None)                 Pas de timeout
    httpx.get(url, follow_redirects=True)        Suit les redirections (False par défaut !)
    httpx.get(url, verify=False)                 Désactive SSL
    httpx.get(url, verify="/chemin/ca.pem")      CA bundle
    httpx.get(url, cert=("c.crt","k.key"))       Certificat client
    httpx.get(url, auth=("user","pass"))          Basic auth
    httpx.get(url, auth=httpx.DigestAuth("u","p")) Digest auth
    httpx.get(url, cookies={"k":"v"})            Cookies
    httpx.get(url, content=b"bytes")             Corps bytes bruts
    httpx.get(url, data={"k":"v"})               Form-encoded
    httpx.get(url, json={"k":"v"})               JSON
    httpx.get(url, files={"f": open("f","rb")})  Upload fichier

  ── DIFFÉRENCES CLÉS AVEC REQUESTS ──────────────────────────────────────────────
    follow_redirects=False par défaut            ⚠️ requests suit par défaut, pas httpx
    timeout=5.0 par défaut                       ⚠️ requests n'a pas de timeout par défaut
    content= au lieu de data= pour bytes         Nommage différent
    httpx.Timeout() structuré                    Plus précis que requests
    r.text  →  identique
    r.json() →  identique
    r.content → identique
    r.status_code → identique
    r.headers → identique


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hx]  Client httpx  —  httpx.Client (synchrone)                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Équivalent de requests.Session, réutilise les connexions.
  POURQUOI     : Keep-alive, headers et cookies persistants, configuration centralisée.

  ── CRÉATION ET CONFIGURATION ─────────────────────────────────────────────────────
    client = httpx.Client()                      Client synchrone
    with httpx.Client() as client:               Ferme automatiquement (recommandé)
        r = client.get(url)

    httpx.Client(
        base_url="https://api.example.com",      Préfixe d'URL
        headers={"Authorization": "Bearer TOKEN"}, Headers permanents
        cookies={"session": "abc"},              Cookies permanents
        timeout=10.0,                            Timeout par défaut
        follow_redirects=True,                   Suit les redirections
        verify=True,                             SSL
        http2=True,                              Active HTTP/2 (pip install httpx[http2])
        proxies={"https://": "http://proxy:8080"}, Proxy
        limits=httpx.Limits(                     Limites de connexion
            max_connections=100,
            max_keepalive_connections=20,
            keepalive_expiry=30.0),
        auth=("user", "pass"),                   Auth par défaut
        event_hooks={                            Hooks sur requêtes/réponses
            "request": [log_request],
            "response": [log_response]},
    )

  ── MÉTHODES DU CLIENT ────────────────────────────────────────────────────────────
    client.get(url)
    client.post(url, json=data)
    client.put(url, content=b"...")
    client.delete(url)
    client.head(url)
    client.patch(url, json=data)
    client.request("GET", url)
    client.send(request)                         Envoie un Request préparé
    client.build_request("GET", url)             Construit un Request sans l'envoyer
    client.close()                               Ferme les connexions

  EXEMPLES     :
    with httpx.Client(
        base_url="https://api.example.com",
        headers={"Authorization": f"Bearer {TOKEN}"},
        timeout=10.0,
        follow_redirects=True,
    ) as client:
        users = client.get("/users").json()
        client.post("/users", json={"name": "Alice"}).raise_for_status()


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hx]  Client asynchrone  —  httpx.AsyncClient                                    │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Client HTTP entièrement async, compatible asyncio.
  POURQUOI     : Requêtes parallèles sans threads, très haute performance.
  CONTEXTE     : APIs async, FastAPI, scraping concurrent, Python 3.7+.

  ── APPELS SIMPLES ────────────────────────────────────────────────────────────────
    import httpx, asyncio

    async def main():
        async with httpx.AsyncClient() as client:
            r = await client.get("https://example.com")
            print(r.status_code)

    asyncio.run(main())

  ── TOUTES LES MÉTHODES ───────────────────────────────────────────────────────────
    await client.get(url)
    await client.post(url, json=data)
    await client.put(url, content=b"...")
    await client.delete(url)
    await client.head(url)
    await client.patch(url, json=data)
    await client.request("GET", url)
    await client.send(request)

  ── REQUÊTES PARALLÈLES ───────────────────────────────────────────────────────────
    async def fetch_all(urls):
        async with httpx.AsyncClient(timeout=10.0) as client:
            taches = [client.get(url) for url in urls]
            reponses = await asyncio.gather(*taches)
            return [r.json() for r in reponses]

    resultats = asyncio.run(fetch_all([
        "https://api.example.com/1",
        "https://api.example.com/2",
        "https://api.example.com/3",
    ]))

  ── STREAMING ASYNC ───────────────────────────────────────────────────────────────
    async with client.stream("GET", url) as r:
        async for chunk in r.aiter_bytes(8192):
            fichier.write(chunk)

    async with client.stream("GET", url) as r:
        async for ligne in r.aiter_lines():
            print(ligne)

    async with client.stream("GET", url) as r:
        async for texte in r.aiter_text():
            traiter(texte)

  ── CONFIGURATION ASYNC CLIENT ───────────────────────────────────────────────────
    httpx.AsyncClient(
        base_url="https://api.example.com",
        headers={"Authorization": "Bearer TOKEN"},
        timeout=httpx.Timeout(connect=5.0, read=30.0),
        follow_redirects=True,
        http2=True,
        limits=httpx.Limits(max_connections=50),
    )

  EXEMPLES     :
    # Pagination concurrente
    async def scraper():
        async with httpx.AsyncClient(
            base_url="https://api.example.com",
            follow_redirects=True,
            timeout=10.0
        ) as client:
            # Récupérer le nombre de pages
            meta = (await client.get("/articles?page=1")).json()
            nb_pages = meta["total_pages"]

            # Télécharger toutes les pages en parallèle
            pages = await asyncio.gather(*[
                client.get(f"/articles?page={i}")
                for i in range(1, nb_pages + 1)
            ])
            articles = [a for p in pages for a in p.json()["items"]]
            return articles


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hx]  Objet Response httpx  —  attributs et méthodes                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : L'objet réponse httpx (très similaire à requests).

  ATTRIBUTS :
    r.status_code                                Code HTTP
    r.headers                                    Headers (insensible à la casse)
    r.text                                       Corps en str
    r.content                                    Corps en bytes
    r.json()                                     Corps parsé en dict/liste
    r.encoding                                   Encodage
    r.url                                        URL finale
    r.history                                    Redirections
    r.cookies                                    Cookies (httpx.Cookies)
    r.elapsed                                    Durée (timedelta)
    r.request                                    Objet Request
    r.is_success                                 True si 2xx
    r.is_redirect                                True si 3xx
    r.is_client_error                            True si 4xx
    r.is_server_error                            True si 5xx
    r.is_error                                   True si 4xx ou 5xx
    r.raise_for_status()                         Lève HTTPStatusError si erreur
    r.num_bytes_downloaded                       Octets téléchargés (streaming)
    r.http_version                               "HTTP/1.1" ou "HTTP/2"

  ERREURS httpx :
    httpx.HTTPStatusError                        Erreur HTTP (raise_for_status)
    httpx.ConnectTimeout                         Timeout connexion
    httpx.ReadTimeout                            Timeout lecture
    httpx.WriteTimeout                           Timeout écriture
    httpx.PoolTimeout                            Timeout pool de connexions
    httpx.TimeoutException                       Base timeout
    httpx.ConnectError                           Erreur de connexion
    httpx.RemoteProtocolError                    Erreur protocole serveur
    httpx.RequestError                           Base de toutes les erreurs


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hx]  Fonctionnalités avancées httpx  —  hooks / transport / retry               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Fonctionnalités avancées et extensibilité de httpx.

  ── EVENT HOOKS ───────────────────────────────────────────────────────────────────
    def log_request(request):
        print(f"→ {request.method} {request.url}")

    def log_response(response):
        print(f"← {response.status_code} {response.url}")

    client = httpx.Client(event_hooks={
        "request":  [log_request],
        "response": [log_response],
    })

    # Async hooks
    async def raise_on_4xx(response):
        response.raise_for_status()

    async_client = httpx.AsyncClient(event_hooks={
        "response": [raise_on_4xx]
    })

  ── TRANSPORT PERSONNALISÉ ────────────────────────────────────────────────────────
    # Mock pour les tests
    transport = httpx.MockTransport(handler=mon_handler)
    client = httpx.Client(transport=transport)

    # Transport WSGI (tester une app Flask/Django sans serveur)
    transport = httpx.WSGITransport(app=flask_app)
    client = httpx.Client(transport=transport, base_url="http://test")

    # Transport ASGI (tester FastAPI/Starlette)
    transport = httpx.ASGITransport(app=fastapi_app)
    async_client = httpx.AsyncClient(transport=transport, base_url="http://test")

  ── RETRY AVEC TENACITY ───────────────────────────────────────────────────────────
    from tenacity import retry, stop_after_attempt, wait_exponential

    @retry(stop=stop_after_attempt(3),
           wait=wait_exponential(multiplier=1, min=1, max=10))
    def appel_api(url):
        r = httpx.get(url, timeout=10)
        r.raise_for_status()
        return r.json()

  ── LIMITES ET POOLS ──────────────────────────────────────────────────────────────
    limits = httpx.Limits(
        max_connections=100,                     Max connexions totales
        max_keepalive_connections=20,            Max connexions keep-alive
        keepalive_expiry=30.0,                   Expiration keep-alive (s)
    )
    client = httpx.Client(limits=limits)

  ── AUTH PERSONNALISÉE HTTPX ─────────────────────────────────────────────────────
    class MonAuth(httpx.Auth):
        def __init__(self, token):
            self.token = token
        def auth_flow(self, request):
            request.headers["Authorization"] = f"Bearer {self.token}"
            response = yield request
            if response.status_code == 401:
                # Refresh token et retry
                nouveau_token = rafraichir_token()
                request.headers["Authorization"] = f"Bearer {nouveau_token}"
                yield request

    client = httpx.Client(auth=MonAuth("mon_token"))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [rq/hx]  Patterns avancés communs  —  recettes prêtes à l'emploi                │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Recettes courantes pour requests et httpx.

  ── PAGINATION ────────────────────────────────────────────────────────────────────
    # requests — pagination par offset
    def paginer(base_url, headers):
        page, items = 1, []
        with requests.Session() as s:
            s.headers.update(headers)
            while True:
                r = s.get(base_url, params={"page": page}, timeout=10)
                r.raise_for_status()
                data = r.json()
                if not data["items"]:
                    break
                items.extend(data["items"])
                page += 1
        return items

    # httpx async — pagination concurrente
    async def paginer_async(base_url, nb_pages):
        async with httpx.AsyncClient(follow_redirects=True) as c:
            pages = await asyncio.gather(*[
                c.get(base_url, params={"page": i})
                for i in range(1, nb_pages + 1)
            ])
        return [item for p in pages for item in p.json()["items"]]

  ── UPLOAD MULTIPART ──────────────────────────────────────────────────────────────
    # requests
    with open("image.jpg", "rb") as f:
        r = requests.post(url, files={"image": ("image.jpg", f, "image/jpeg")},
                          data={"titre": "Ma photo"})

    # httpx
    with open("image.jpg", "rb") as f:
        r = httpx.post(url, files={"image": ("image.jpg", f, "image/jpeg")},
                       data={"titre": "Ma photo"})

  ── SERVER-SENT EVENTS (SSE) ──────────────────────────────────────────────────────
    # httpx streaming SSE
    async with httpx.AsyncClient() as client:
        async with client.stream("GET", sse_url) as r:
            async for ligne in r.aiter_lines():
                if ligne.startswith("data:"):
                    print(json.loads(ligne[5:]))

  ── TÉLÉCHARGEMENT AVEC PROGRESSION ─────────────────────────────────────────────
    # requests
    r = requests.get(url, stream=True, timeout=30)
    taille = int(r.headers.get("Content-Length", 0))
    telechargé = 0
    with open("fichier", "wb") as f:
        for chunk in r.iter_content(8192):
            f.write(chunk)
            telechargé += len(chunk)
            print(f"\r{telechargé}/{taille}", end="")

    # httpx async
    async with httpx.AsyncClient() as client:
        async with client.stream("GET", url) as r:
            taille = int(r.headers.get("Content-Length", 0))
            with open("fichier", "wb") as f:
                async for chunk in r.aiter_bytes(8192):
                    f.write(chunk)

  ── PROXY ROTATIF ─────────────────────────────────────────────────────────────────
    PROXIES = [
        "http://proxy1:8080",
        "http://proxy2:8080",
        "http://proxy3:8080",
    ]

    # requests
    import random
    proxy = random.choice(PROXIES)
    r = requests.get(url, proxies={"http": proxy, "https": proxy}, timeout=10)

    # httpx
    r = httpx.get(url, proxies={"https://": random.choice(PROXIES)}, timeout=10)


========================================================================================
  RÉCAPITULATIF REQUESTS vs HTTPX
========================================================================================

  FONCTIONNALITÉ             REQUESTS                   HTTPX
  ─────────────────────────────────────────────────────────────────────────────────
  Installation               pip install requests        pip install httpx
  Support async              ❌ Non                      ✅ AsyncClient
  HTTP/2                     ❌ Non                      ✅ (pip install httpx[http2])
  Timeout par défaut         ❌ Aucun (risque blocage)   ✅ 5s par défaut
  Timeout structuré          ❌ Tuple seulement          ✅ httpx.Timeout()
  Redirections par défaut    ✅ Suivies (GET)             ⚠️ Non suivies par défaut
  API Session                requests.Session            httpx.Client
  Retry intégré              ✅ Via HTTPAdapter/Retry     ❌ Via tenacity/manuel
  Event hooks                ❌ Non                      ✅ event_hooks={}
  Transport personnalisé     ❌ Non                      ✅ WSGI/ASGI/Mock
  Test d'app sans serveur    ❌ Non                      ✅ WSGITransport/ASGITransport
  Compatibilité API          ─ (référence)               ✅ Quasi-identique à requests
  Maturité / écosystème      ✅✅ Très mature              ✅ Stable, en croissance
  Streaming sync             ✅ iter_content/lines        ✅ stream()
  Streaming async            ❌                          ✅ aiter_bytes/lines/text
  is_success / is_error      ❌ Utiliser r.ok             ✅ Propriétés booléennes
  http_version               ❌                          ✅ r.http_version

  ── QUAND UTILISER QUOI ──────────────────────────────────────────────────────────
  CONTEXTE                                       RECOMMANDATION
  ─────────────────────────────────────────────────────────────────────────────────
  Script simple, usage ponctuel                  requests (plus universel)
  Application async (FastAPI, asyncio)           httpx.AsyncClient
  Requêtes parallèles haute performance          httpx.AsyncClient + asyncio.gather
  Tests d'API (Flask, FastAPI sans serveur)      httpx (WSGITransport / ASGITransport)
  HTTP/2 requis                                  httpx[http2]
  Scraping avec Scrapy                           requests ou Scrapy natif
  Retry avancé                                   requests + urllib3.Retry ou tenacity
  Long polling / SSE                             httpx streaming async

========================================================================================
```
