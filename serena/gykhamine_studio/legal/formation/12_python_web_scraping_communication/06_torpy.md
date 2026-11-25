```text
========================================================================================
  BIBLE TORPY — RÉFÉRENCE EXHAUSTIVE DU MODULE PYTHON
  LÉGENDE : [tc] = TorClient | [circ] = Circuit | [st] = Stream
             [http] = HTTP adapters | [hs] = Hidden Services | [cli] = Command Line
========================================================================================

  ⚠  NOTE LÉGALE : Torpy est un outil de recherche et d'anonymat réseau.
     Son usage doit respecter les lois en vigueur dans votre pays.
     Ce produit est indépendant du logiciel Tor® officiel (The Tor Project).

┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Installation et imports                                                   │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Client Tor pur Python — aucun binaire Tor requis
  POURQUOI     : Communiquer anonymement via le réseau Tor sans dépendance au daemon Tor.
  CONTEXTE     : Anonymat réseau, accès aux services .onion, scraping anonyme, recherche.

  INSTALLATION :
    pip3 install torpy                           Installation de base
    pip3 install torpy[requests]                 Avec support de la bibliothèque requests
    pip3 install torpy[full]                     Installation complète

  IMPORTS PRINCIPAUX :
    from torpy import TorClient                              Client Tor principal
    from torpy.http.adapter import TorHttpAdapter            Adaptateur HTTP pour requests
    from torpy.http.requests import tor_requests_session     Session requests via Tor
    from torpy.http.requests import TorRequests              Gestionnaire de requêtes
    from torpy.http.requests import do_request as req_request  Requête one-shot (requests)
    from torpy.http.urlopener import tor_opener              Ouvreur urllib via Tor
    from torpy.http.urlopener import do_request as url_request  Requête one-shot (urllib)
    from torpy.hiddenservice import HiddenService            Services cachés avec auth

  INFORMATIONS :
    # Version : 1.1.6 (dernière version stable)
    # Python requis : 3.6, 3.7, 3.8, 3.9
    # Dépendances : cryptography, dataclasses (Python <3.7), requests (optionnel)
    # Licence : Apache 2.0
    # Source : https://github.com/torpyorg/torpy
    # ⚠ Support des services .onion v3 non encore implémenté (v2 uniquement)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [tc]  TorClient  —  torpy.TorClient                                               │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Objet principal gérant la connexion au réseau Tor
  POURQUOI     : Point d'entrée de toutes les communications via Tor.
  CONTEXTE     : Initialisation de la connexion, gestion du guard node, création de circuits.

  FONCTIONS PRINCIPALES :
    from torpy import TorClient

    TorClient()                                  Crée un client Tor (guard node aléatoire)
    TorClient(auth_data=None)                    Sans données d'authentification
    TorClient(auth_data={"host.onion": "clé"})   Avec clé d'auth pour hidden service

  ── GESTION DU GUARD NODE ─────────────────────────────────────────────────────────
    tor.get_guard()                              Context manager → objet Guard
    with tor.get_guard() as guard:               Connexion au guard node
        ...                                      Utiliser le guard pour créer circuits/adapters

  ── CRÉATION DE CIRCUITS ──────────────────────────────────────────────────────────
    tor.create_circuit(hops_count)               Context manager → objet Circuit
    tor.create_circuit(3)                        Circuit standard à 3 sauts (recommandé)
    tor.create_circuit(1)                        Circuit à 1 saut (moins anonyme, plus rapide)
    with tor.create_circuit(3) as circuit:       Ouvre le circuit
        ...                                      Utiliser le circuit pour créer des streams

  ── CONTEXT MANAGER ───────────────────────────────────────────────────────────────
    with TorClient() as tor:                     Ouvre le client (✅ toujours utiliser)
        ...                                      Fermeture et nettoyage automatiques

  EXEMPLES :
    from torpy import TorClient

    # Connexion basique
    with TorClient() as tor:
        with tor.create_circuit(3) as circuit:
            with circuit.create_stream(("ifconfig.me", 80)) as stream:
                stream.send(b"GET / HTTP/1.0\r\nHost: ifconfig.me\r\n\r\n")
                data = stream.recv(1024)
                print(data.decode())

    # Via guard node explicite
    with TorClient() as tor:
        with tor.get_guard() as guard:
            # Utiliser le guard avec TorHttpAdapter
            pass


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [circ]  Circuit  —  tor.create_circuit                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Chemin chiffré à travers N nœuds relais du réseau Tor
  POURQUOI     : Tout le trafic transite par ce circuit pour assurer l'anonymat.
  CONTEXTE     : Chaque circuit peut supporter plusieurs streams simultanés.

  FONCTIONS PRINCIPALES :
    with tor.create_circuit(3) as circuit:       Circuit à 3 sauts (guard + middle + exit)
    with tor.create_circuit(1) as circuit:       Circuit direct (guard uniquement)
    with tor.create_circuit(2) as circuit:       Circuit à 2 sauts

  ── CRÉATION DE STREAMS ───────────────────────────────────────────────────────────
    circuit.create_stream((host, port))          Context manager → objet Stream
    circuit.create_stream(("exemple.com", 80))   Stream HTTP
    circuit.create_stream(("exemple.com", 443))  Stream HTTPS
    circuit.create_stream(("service.onion", 80)) Stream vers service caché (.onion)

  ── PROPRIÉTÉS ────────────────────────────────────────────────────────────────────
    # Un circuit peut gérer plusieurs streams simultanément
    # Le circuit est automatiquement détruit à la sortie du context manager
    # Chaque circuit est identifié par un ID numérique (#80000001, #80000002...)

  EXEMPLES :
    from torpy import TorClient

    # Plusieurs streams sur le même circuit
    with TorClient() as tor:
        with tor.create_circuit(3) as circuit:
            # Premier stream
            with circuit.create_stream(("exemple.com", 80)) as s1:
                s1.send(b"GET / HTTP/1.0\r\nHost: exemple.com\r\n\r\n")
                print(s1.recv(4096))

            # Deuxième stream (réutilise le même circuit)
            with circuit.create_stream(("autre.com", 80)) as s2:
                s2.send(b"GET / HTTP/1.0\r\nHost: autre.com\r\n\r\n")
                print(s2.recv(4096))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [st]  Stream  —  circuit.create_stream                                            │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Canal de communication bidirectionnel vers un hôte via le circuit Tor
  POURQUOI     : Envoyer et recevoir des données vers l'hôte de destination.
  CONTEXTE     : Requêtes HTTP brutes, protocoles personnalisés, communication socket-like.

  FONCTIONS PRINCIPALES :
    with circuit.create_stream((hostname, port)) as stream:

  ── ENVOI DE DONNÉES ──────────────────────────────────────────────────────────────
    stream.send(data)                            Envoie des bytes vers l'hôte
    stream.send(b"GET / HTTP/1.0\r\n\r\n")      Requête HTTP brute
    stream.send(b"DATA")                         Données brutes quelconques

  ── RÉCEPTION DE DONNÉES ──────────────────────────────────────────────────────────
    stream.recv(size)                            Reçoit au maximum N bytes
    stream.recv(1024)                            Reçoit jusqu'à 1024 bytes
    stream.recv(4096)                            Buffer standard

  ── RÉCEPTION COMPLÈTE ────────────────────────────────────────────────────────────
    def recv_all(stream, chunk=4096):            Reçoit toutes les données disponibles
        data = b""
        while True:
            chunk_data = stream.recv(chunk)
            if not chunk_data:
                break
            data += chunk_data
        return data

  EXEMPLES :
    from torpy import TorClient

    # Requête HTTP/1.0 brute (clearnet)
    with TorClient() as tor:
        with tor.create_circuit(3) as circuit:
            with circuit.create_stream(("ifconfig.me", 80)) as stream:
                stream.send(b"GET / HTTP/1.0\r\nHost: ifconfig.me\r\n\r\n")
                reponse = stream.recv(4096)
                print(reponse.decode("utf-8", errors="replace"))

    # Requête vers service .onion
    with TorClient() as tor:
        with tor.create_circuit(3) as circuit:
            with circuit.create_stream(("nzxj65x32vh2fkhk.onion", 80)) as stream:
                stream.send(b"GET / HTTP/1.0\r\nHost: nzxj65x32vh2fkhk.onion\r\n\r\n")
                data = b""
                while True:
                    chunk = stream.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                print(data.decode())


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [http]  TorHttpAdapter  —  torpy.http.adapter.TorHttpAdapter                     │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Adaptateur HTTP pour la bibliothèque requests — utilise Tor comme transport
  POURQUOI     : Intégrer Tor dans n'importe quelle session requests existante.
  CONTEXTE     : Scraping anonyme, APIs HTTP/HTTPS, requêtes multi-threads via Tor.

  INSTALLATION REQUISE :
    pip3 install torpy[requests]                 Installe requests + urllib3 + adaptateur

  FONCTIONS PRINCIPALES :
    from torpy.http.adapter import TorHttpAdapter

    TorHttpAdapter(guard, hops_count)            Crée l'adaptateur
    TorHttpAdapter(guard, hops_count=3)          3 sauts (recommandé)
    TorHttpAdapter(guard, hops_count=3, retries=0)  Nombre de retry (défaut 0)
    TorHttpAdapter(guard, 1)                     1 saut (moins anonyme)

  ── MONTAGE SUR UNE SESSION REQUESTS ─────────────────────────────────────────────
    import requests
    s = requests.Session()
    s.mount("http://", adapter)                  Toutes les requêtes HTTP passent par Tor
    s.mount("https://", adapter)                 Toutes les requêtes HTTPS passent par Tor

  ── UTILISATION COMPLÈTE ──────────────────────────────────────────────────────────
    with TorClient() as tor:
        with tor.get_guard() as guard:
            adapter = TorHttpAdapter(guard, 3)
            with requests.Session() as s:
                s.mount("http://", adapter)
                s.mount("https://", adapter)
                r = s.get("https://exemple.com")
                r = s.post("https://exemple.com/api", json={"key": "val"})

  EXEMPLES :
    from torpy import TorClient
    from torpy.http.adapter import TorHttpAdapter
    import requests

    # Session complète avec headers personnalisés
    with TorClient() as tor:
        with tor.get_guard() as guard:
            adapter = TorHttpAdapter(guard, hops_count=3)
            with requests.Session() as s:
                s.headers.update({"User-Agent": "Mozilla/5.0"})
                s.mount("http://", adapter)
                s.mount("https://", adapter)

                r = s.get("https://httpbin.org/ip", timeout=30)
                print(r.json())                  # IP de sortie Tor

                r = s.get("https://httpbin.org/headers")
                print(r.json())                  # Headers envoyés


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [http]  tor_requests_session  —  torpy.http.requests                             │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : API haut niveau pour les sessions requests via Tor
  POURQUOI     : Interface simplifiée — gère automatiquement le TorClient et le guard.
  CONTEXTE     : Requêtes HTTP(S) simples, multi-threads, services .onion.

  FONCTIONS PRINCIPALES :
    from torpy.http.requests import tor_requests_session
    from torpy.http.requests import TorRequests
    from torpy.http.requests import do_request

  ── TOR_REQUESTS_SESSION ─────────────────────────────────────────────────────────
    tor_requests_session()                       Context manager → requests.Session() via Tor
    tor_requests_session(hops_count=3)           Nombre de sauts (défaut 3)
    tor_requests_session(auth_data=None)         Sans authentification
    with tor_requests_session() as s:            s est un requests.Session() standard
        s.get(url)
        s.post(url, data=...)
        s.headers.update({...})

  ── TORREQUESTS ───────────────────────────────────────────────────────────────────
    TorRequests()                                Gestionnaire de requêtes Tor
    TorRequests(hops_count=3)                    Nombre de sauts
    with TorRequests() as tor_req:
        with tor_req.get_session() as s:         Récupère une session requests
            s.get(url)

  ── DO_REQUEST (one-shot) ─────────────────────────────────────────────────────────
    do_request(url)                              Requête GET one-shot
    do_request(url, method="GET")               GET explicite
    do_request(url, method="POST")              POST
    do_request(url, headers=[("K","V")])        Avec headers
    do_request(url, hops_count=3)               Nombre de sauts
    do_request(url, verbose=1)                  Mode verbeux

  EXEMPLES :
    from torpy.http.requests import tor_requests_session, do_request
    from multiprocessing.pool import ThreadPool

    # Session simple
    with tor_requests_session() as s:
        r = s.get("https://httpbin.org/ip")
        print(r.json())

    # Multi-threads sur la même session
    with tor_requests_session() as s:
        urls = ["http://nzxj65x32vh2fkhk.onion",
                "http://facebookcorewwwi.onion"] * 2
        with ThreadPool(3) as pool:
            reponses = pool.map(s.get, urls)

    # Requête one-shot
    data = do_request("https://httpbin.org/ip", hops_count=3)
    print(data)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [http]  tor_opener / urllib  —  torpy.http.urlopener                              │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Ouvreur urllib pour les requêtes HTTP sans dépendance requests
  POURQUOI     : Alternative à requests — utilise uniquement la stdlib Python.
  CONTEXTE     : Environnements minimalistes, sans requests installé.

  FONCTIONS PRINCIPALES :
    from torpy.http.urlopener import tor_opener
    from torpy.http.urlopener import do_request
    from torpy.http.urlopener import build_tor_opener

  ── TOR_OPENER ────────────────────────────────────────────────────────────────────
    tor_opener()                                 Context manager → OpenerDirector urllib
    tor_opener(hops_count=3)                     Nombre de sauts
    tor_opener(debuglevel=0)                     Niveau de débogage (0=silencieux)
    tor_opener(debuglevel=1)                     Débogage HTTP activé
    tor_opener(auth_data=None)                   Sans authentification hidden service
    with tor_opener() as opener:
        opener.open(url)                         Ouvre une URL
        opener.open(url, timeout=30)             Avec timeout
        response = opener.open(url)
        data = response.read()                   Lit la réponse
        status = response.status                 Code HTTP
        headers = response.headers               En-têtes de réponse

  ── BUILD_TOR_OPENER ──────────────────────────────────────────────────────────────
    build_tor_opener(guard, hops_count=3)        Construit un opener depuis un guard existant
    build_tor_opener(guard, hops_count=3, debuglevel=0)

  ── DO_REQUEST (one-shot urllib) ─────────────────────────────────────────────────
    do_request(url)                              Requête GET one-shot via urllib
    do_request(url, headers=[("User-Agent", "curl/7")])  Avec headers
    do_request(url, hops_count=3)               Nombre de sauts
    do_request(url, verbose=1)                  Mode verbeux

  EXEMPLES :
    from torpy.http.urlopener import tor_opener, do_request

    # Via context manager
    with tor_opener(hops_count=3) as opener:
        resp = opener.open("https://httpbin.org/ip")
        print(resp.read().decode())

    # One-shot sans dépendances
    data = do_request(
        "https://httpbin.org/headers",
        headers=[("User-Agent", "Mozilla/5.0")],
        verbose=1
    )
    print(data)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [hs]  Hidden Services  —  torpy.hiddenservice.HiddenService                      │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Accès aux services cachés Tor (.onion) avec authentification
  POURQUOI     : Certains services .onion nécessitent une clé d'autorisation.
  CONTEXTE     : Services .onion protégés par Basic ou Stealth authorization.

  TYPES D'AUTHENTIFICATION :
    Basic authorization                          Clé partagée simple (plusieurs clients)
    Stealth authorization                        Clé unique par client (plus sécurisé)

  FONCTIONS PRINCIPALES :
    from torpy.hiddenservice import HiddenService
    from torpy import TorClient

  ── AVEC AUTH_DATA ────────────────────────────────────────────────────────────────
    auth_data = {
        "monservice.onion": "MaCleBase16=="      Clé d'autorisation Base16 ou Base32
    }
    TorClient(auth_data=auth_data)               Passe auth_data au client

  ── VARIABLES D'ENVIRONNEMENT ─────────────────────────────────────────────────────
    HS_BASIC_HOST = os.getenv("HS_BASIC_HOST")   Hôte .onion avec auth Basic
    HS_BASIC_AUTH = os.getenv("HS_BASIC_AUTH")   Clé d'auth Basic
    HS_STEALTH_HOST = os.getenv("HS_STEALTH_HOST") Hôte .onion avec auth Stealth
    HS_STEALTH_AUTH = os.getenv("HS_STEALTH_AUTH") Clé d'auth Stealth

  EXEMPLES :
    import os
    from torpy import TorClient
    from torpy.http.requests import tor_requests_session

    # Connexion à un hidden service avec Basic auth
    auth_data = {os.getenv("HS_BASIC_HOST"): os.getenv("HS_BASIC_AUTH")}
    with tor_requests_session(auth_data=auth_data) as s:
        r = s.get(f"http://{os.getenv('HS_BASIC_HOST')}")
        print(r.status_code)

    # Connexion brute avec auth
    auth = {"service.onion": "CleAuthorisation=="}
    with TorClient(auth_data=auth) as tor:
        with tor.create_circuit(3) as circuit:
            with circuit.create_stream(("service.onion", 80)) as stream:
                stream.send(b"GET / HTTP/1.0\r\nHost: service.onion\r\n\r\n")
                data = stream.recv(4096)


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [cli]  Interface en ligne de commande  —  torpy_cli / torpy_socks                 │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Outils CLI fournis avec torpy pour tester et utiliser le réseau Tor
  POURQUOI     : Tester rapidement une connexion Tor sans écrire de code.
  CONTEXTE     : Tests de connectivité, proxy SOCKS5 local, téléchargement de pages.

  ── TORPY_CLI ─────────────────────────────────────────────────────────────────────
    torpy_cli --url URL                          Requête HTTP vers une URL
    torpy_cli --url https://ifconfig.me          Vérifie l'IP de sortie Tor
    torpy_cli --url URL --to-file fichier.html   Sauvegarde la réponse dans un fichier
    torpy_cli --url URL --header "Clé" "Valeur"  Ajoute un header HTTP
    torpy_cli --url URL --header "User-Agent" "curl/7.37.0"
    python3 -m torpy --url URL                   Équivalent via module Python

  ── TORPY_SOCKS ───────────────────────────────────────────────────────────────────
    torpy_socks                                  Démarre un proxy SOCKS5 local (port 1050)
    torpy_socks -p 1050                          Port spécifique (défaut: 1050)
    torpy_socks -p 1050 --hops 3                Nombre de sauts (défaut: 3)
    torpy_socks -p 9150 --hops 3                Port alternatif

  ── UTILISATION DU PROXY SOCKS5 ──────────────────────────────────────────────────
    # Après avoir démarré torpy_socks -p 1050 :
    # Configurer curl :
    curl --socks5 127.0.0.1:1050 https://ifconfig.me

    # Configurer requests Python :
    import requests
    proxies = {"http": "socks5://127.0.0.1:1050",
               "https": "socks5://127.0.0.1:1050"}
    r = requests.get("https://ifconfig.me", proxies=proxies)

    # Configurer le navigateur :
    # → SOCKS5 : 127.0.0.1 : 1050

  EXEMPLES :
    # Vérifier l'IP de sortie
    $ torpy_cli --url https://ifconfig.me --header "User-Agent" "curl/7.37.0"

    # Télécharger une page .onion
    $ python3 -m torpy --url http://nzxj65x32vh2fkhk.onion --to-file page.html

    # Proxy SOCKS5 à 3 sauts
    $ torpy_socks -p 1050 --hops 3


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Logging et débogage                                                       │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Contrôle les logs de torpy pour le débogage
  POURQUOI     : Diagnostiquer les problèmes de connexion, surveiller les circuits.
  CONTEXTE     : Débogage, monitoring, compréhension du protocole Tor.

  FONCTIONS PRINCIPALES :
    import logging

    logging.basicConfig(level=logging.DEBUG)     Tous les logs (très verbeux)
    logging.basicConfig(level=logging.INFO)      Logs informatifs
    logging.basicConfig(level=logging.WARNING)   Avertissements uniquement
    logging.basicConfig(level=logging.ERROR)     Erreurs uniquement

  ── FORMAT RECOMMANDÉ ─────────────────────────────────────────────────────────────
    logging.basicConfig(
        format="[%(asctime)s] [%(threadName)-16s] %(message)s",
        level=logging.DEBUG
    )

  ── FILTRAGE PAR MODULE ────────────────────────────────────────────────────────────
    logging.getLogger("requests").setLevel(logging.CRITICAL)   Silencer requests
    logging.getLogger("urllib3").setLevel(logging.CRITICAL)    Silencer urllib3
    logging.getLogger("torpy").setLevel(logging.INFO)          Garder torpy visible

  EXEMPLES :
    import logging
    from torpy import TorClient

    logging.basicConfig(
        format="[%(asctime)s] %(message)s",
        level=logging.INFO
    )
    logging.getLogger("requests").setLevel(logging.CRITICAL)

    with TorClient() as tor:
        with tor.create_circuit(3) as circuit:
            with circuit.create_stream(("ifconfig.me", 80)) as stream:
                stream.send(b"GET / HTTP/1.0\r\nHost: ifconfig.me\r\n\r\n")
                print(stream.recv(1024))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Patterns avancés et cas d'usage complets                                  │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Patterns de code robustes pour les usages courants
  POURQUOI     : Le réseau Tor est instable — les retry et timeouts sont essentiels.
  CONTEXTE     : Production, scraping fiable, gestion des erreurs réseau.

  ── RETRY PATTERN ─────────────────────────────────────────────────────────────────
    def avec_retry(func, tentatives=3, exceptions=(TimeoutError, ConnectionError)):
        for i in range(tentatives):
            try:
                return func()
            except exceptions as e:
                if i == tentatives - 1:
                    raise
                print(f"Tentative {i+1}/{tentatives} échouée: {e}")

  ── REQUÊTES HTTP MULTIPLES SUR UN SEUL CIRCUIT ──────────────────────────────────
    from torpy import TorClient
    from torpy.http.adapter import TorHttpAdapter
    import requests

    with TorClient() as tor:
        with tor.get_guard() as guard:
            adapter = TorHttpAdapter(guard, hops_count=3)
            with requests.Session() as s:
                s.headers.update({"User-Agent": "Mozilla/5.0"})
                s.mount("http://", adapter)
                s.mount("https://", adapter)
                urls = ["https://httpbin.org/ip",
                        "https://httpbin.org/headers",
                        "https://httpbin.org/user-agent"]
                for url in urls:
                    try:
                        r = s.get(url, timeout=30)
                        print(f"{url} → {r.status_code}")
                    except Exception as e:
                        print(f"Erreur : {e}")

  ── REQUÊTES MULTI-THREADS ────────────────────────────────────────────────────────
    from torpy.http.requests import tor_requests_session
    from multiprocessing.pool import ThreadPool

    with tor_requests_session() as s:
        urls = ["https://httpbin.org/ip"] * 5
        with ThreadPool(3) as pool:
            reponses = pool.map(s.get, urls)
        for r in reponses:
            print(r.status_code, r.json())

  ── VÉRIFICATION DE L'IP DE SORTIE ───────────────────────────────────────────────
    from torpy.http.requests import do_request
    import json

    data = do_request("https://httpbin.org/ip")
    ip_tor = json.loads(data)["origin"]
    print(f"IP de sortie Tor : {ip_tor}")

  ── TÉLÉCHARGEMENT DE FICHIER VIA TOR ────────────────────────────────────────────
    from torpy.http.requests import tor_requests_session

    with tor_requests_session() as s:
        r = s.get("https://exemple.com/fichier.pdf", timeout=60, stream=True)
        with open("fichier.pdf", "wb") as f:
            for chunk in r.iter_content(chunk_size=8192):
                f.write(chunk)

  ── ACCÈS À UN SERVICE .onion ────────────────────────────────────────────────────
    from torpy import TorClient

    with TorClient() as tor:
        with tor.create_circuit(3) as circuit:
            with circuit.create_stream(("nzxj65x32vh2fkhk.onion", 80)) as stream:
                req = b"GET / HTTP/1.0\r\nHost: nzxj65x32vh2fkhk.onion\r\n\r\n"
                stream.send(req)
                data = b""
                while True:
                    chunk = stream.recv(4096)
                    if not chunk:
                        break
                    data += chunk
                print(data.decode("utf-8", errors="replace"))


┌────────────────────────────────────────────────────────────────────────────────────┐
│  [util]  Exceptions et erreurs courantes                                           │
└────────────────────────────────────────────────────────────────────────────────────┘
  DESCRIPTION  : Erreurs fréquentes lors de l'utilisation de torpy
  POURQUOI     : Le réseau Tor est instable par nature — gérer les erreurs est crucial.
  CONTEXTE     : Timeouts, nœuds non disponibles, circuits qui tombent.

  EXCEPTIONS COURANTES :
    TimeoutError                                 Connexion ou réponse trop longue
    ConnectionError                              Impossible de joindre le guard node
    ConnectionRefusedError                       Guard node refuse la connexion
    OSError                                      Erreur réseau bas niveau
    Exception("Descriptor not found")           Descripteur du service .onion introuvable
    Exception("Circuit destroyed")              Circuit détruit pendant l'utilisation

  ── CAUSES ET SOLUTIONS ───────────────────────────────────────────────────────────
    TimeoutError          → Retry, choisir un autre guard, réduire hops_count
    ConnectionError       → Réseau indisponible, firewall, guard node surchargé
    Descriptor not found  → Service .onion v3 non supporté, service hors ligne
    Circuit destroyed     → Circuit expiré (normal) — recréer le circuit

  EXEMPLES :
    from torpy import TorClient

    def requete_robuste(url, max_tentatives=3):
        for tentative in range(max_tentatives):
            try:
                with TorClient() as tor:
                    with tor.create_circuit(3) as circuit:
                        host = url.split("/")[2]
                        with circuit.create_stream((host, 80)) as stream:
                            req = f"GET / HTTP/1.0\r\nHost: {host}\r\n\r\n"
                            stream.send(req.encode())
                            return stream.recv(4096)
            except (TimeoutError, ConnectionError) as e:
                print(f"Tentative {tentative+1} échouée : {e}")
                if tentative == max_tentatives - 1:
                    raise
        return None


========================================================================================
  RÉCAPITULATIF DES IMPORTS
========================================================================================

  ── INSTALLATION ──────────────────────────────────────────────────────────────────
  pip3 install torpy                             Base
  pip3 install torpy[requests]                   Avec requests/TorHttpAdapter

  ── IMPORTS ───────────────────────────────────────────────────────────────────────
  from torpy import TorClient                              Client principal

  from torpy.http.adapter import TorHttpAdapter            Adaptateur requests bas niveau
  from torpy.http.requests import tor_requests_session     Session requests haut niveau ✅
  from torpy.http.requests import TorRequests              Gestionnaire sessions
  from torpy.http.requests import do_request               Requête one-shot requests

  from torpy.http.urlopener import tor_opener              Ouvreur urllib (sans requests)
  from torpy.http.urlopener import do_request              Requête one-shot urllib
  from torpy.http.urlopener import build_tor_opener        Builder bas niveau

  from torpy.hiddenservice import HiddenService            Services .onion avec auth

  ── GUIDE DE DÉCISION RAPIDE ──────────────────────────────────────────────────────
  Requête HTTP simple       → do_request (torpy.http.requests)
  Session HTTP persistante  → tor_requests_session()
  Multi-threads             → tor_requests_session() + ThreadPool
  Sans bibliothèque requests → tor_opener() ou do_request (torpy.http.urlopener)
  Protocole brut (non-HTTP) → TorClient → create_circuit → create_stream
  Service .onion avec auth  → TorClient(auth_data={...})
  Proxy SOCKS5 local        → CLI : torpy_socks -p 1050 --hops 3

========================================================================================
```
